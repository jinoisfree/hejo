import Foundation
import CoreFoundation

enum GateFailure: Error {
    case tooLarge, protocolError, storage, alreadyRunning, badAddress, badCode, notConnected, projectDirectUnavailable, projectFollowupUnavailable, projectChiefUnavailable
}
enum ConnectionStatus: Equatable {
    case disconnected(Int), connecting, connected, wrongCode, revoked, tooLarge, storageError
    var text: String {
        switch self {
        case .disconnected(let n): return "서버와 연결이 끊겼어요 · \(n)초 뒤 다시 연결"
        case .connecting: return "서버에 연결 중"
        case .connected: return "서버에 연결됨"
        case .wrongCode: return "로그인하지 못했어요 · 다시 로그인해 주세요"
        case .revoked: return "이 기기가 로그아웃됐어요 · 다시 로그인해 주세요"
        case .tooLarge: return "너무 큼 · 보낼 내용을 줄여 주세요"
        case .storageError: return "연결 정보를 저장하지 못했어요 · 다시 시도해 주세요"
        }
    }
}
struct ReconnectDelay {
    private var attempt = 0
    mutating func next() -> Int { defer { attempt = min(5, attempt + 1) }; return min(30, 1 << attempt) }
    mutating func reset() { attempt = 0 }
}
@MainActor final class GateClient {
    private static let roomCreateIDFeature = "room_create_id"
    private static let projectReplyFeature = "project_reply_to"
    private static let projectDirectFeature = "project_direct_dm"
    private static let projectReportFollowFeature = "project_report_follow"
    private static let projectFollowupFeature = "project_followup_for"
    private static let projectChiefFeature = "project_chief_request"
    static let features = ["rooms", "telegram", roomCreateIDFeature, projectReplyFeature, projectDirectFeature,
                           projectReportFollowFeature, projectFollowupFeature, projectChiefFeature, "project_assignment_follow", "project_delivery"]
    private(set) var supportsProjectDirectDM = false
    private(set) var supportsProjectReportFollow = false
    private(set) var supportsProjectFollowup = false
    private(set) var supportsProjectDelivery = false
    private(set) var supportsAssignmentFollow = false
    private(set) var supportsProjectChiefRequest = false
    private(set) var projectDirectProfiles = Set<String>()
    private var projectRosterWaiters: [String: CheckedContinuation<Bool, Never>] = [:]

    private func updateProjectDirectProfiles(_ frame: [String: Any]) {
        projectDirectProfiles = Set((frame["project_direct_profiles"] as? [String]) ?? [])
    }

    func refreshProjectDirectProfiles() async -> Bool {
        guard isConnected, supportsProjectDirectDM else { return false }
        let id = UUID().uuidString.lowercased()
        return await withCheckedContinuation { continuation in
            projectRosterWaiters[id] = continuation
            Task { [weak self] in
                guard let self, self.projectRosterWaiters[id] != nil else { return }
                do { try await self.send(["v": 1, "type": "roster", "id": id]) }
                catch { self.projectRosterWaiters.removeValue(forKey: id)?.resume(returning: false) }
            }
            Task { [weak self] in
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                self?.projectRosterWaiters.removeValue(forKey: id)?.resume(returning: false)
            }
        }
    }
    lazy var telegram = TelegramState { [weak self] frame in
        guard let self else { throw GateFailure.notConnected }
        try await self.send(frame)
    }
    static let maxFrameBytes = 1_048_576
    let store: LocalStore
    private let credentials: GateCredentialStore
    private var worker: Task<Void, Never>?
    private var socket: URLSessionWebSocketTask?
    private var generation = 0
    private var token: String?
    private var pairCode: String?
    /// One-shot sign-in fields for the next hello (`login`, `google` or `local`); cleared on welcome or rejection.
    private var signInFields: [String: Any]?
    private(set) var rejection: String?
    private var backoff = ReconnectDelay()
    private var syncing = false
    private(set) var supportsRoomCreateID = false
    private(set) var supportsProjectReply = false
    static let shelfFeature = "shelf"
    static let agentManagementFeature = "agent_management"
    /// Read-only features asked for in hello next to `features`: the shelf list (`shelf`) and the brain document
    /// (`agent_manage` inspect). They are used only when the gate advertised them on this connection.
    static let readFeatures = [shelfFeature, agentManagementFeature]
    private(set) var supportsShelf = false
    private(set) var supportsAgentManagement = false
    lazy var agentManagement = AgentManagementClient { [weak self] frame in
        guard let self else { throw GateFailure.notConnected }
        try await self.send(frame)
    }
    private var welcomed = false {
        didSet {
            if !welcomed {
                supportsRoomCreateID = false
                supportsProjectReply = false
                supportsProjectDirectDM = false
                supportsProjectReportFollow = false
                supportsProjectFollowup = false
                supportsProjectDelivery = false
                supportsAssignmentFollow = false
                supportsProjectChiefRequest = false
                supportsShelf = false
                supportsAgentManagement = false
                agentManagement.disconnected()
                projectDirectProfiles = []
                let waiters = projectRosterWaiters
                projectRosterWaiters.removeAll()
                for continuation in waiters.values { continuation.resume(returning: false) }
                if oldValue { onDisconnected?() }
            }
        }
    }
    private(set) var replayComplete = false
    private(set) var connectionEpoch = 0
    private(set) var status = ConnectionStatus.disconnected(0) { didSet { onStatus?(status) } }
    var isConnected: Bool { welcomed && socket?.state == .running }
    var onDisconnected: (() -> Void)?
    var onReplicaChanged: (() -> Void)?
    var onStatus: ((ConnectionStatus) -> Void)?
    var onFrame: (([String: Any]) -> Void)?
    var onRetry: ((Int) -> Void)?
    init(store: LocalStore, credentials: GateCredentialStore = GateKeychain()) { self.store = store; self.credentials = credentials }
    static func endpoint(_ address: String) throws -> URL {
        let raw = address.trimmingCharacters(in: .whitespacesAndNewlines)
        guard var parts = URLComponents(string: raw.contains("://") ? raw : "ws://" + raw),
              ["ws", "wss"].contains(parts.scheme ?? ""), parts.host?.isEmpty == false,
              parts.user == nil, parts.password == nil, parts.query == nil, parts.fragment == nil,
              parts.path.isEmpty || parts.path == "/" || parts.path == "/v1/ws" else { throw GateFailure.badAddress }
        parts.path = "/v1/ws"; guard let url = parts.url else { throw GateFailure.badAddress }; return url
    }
    static func encoded(_ frame: [String: Any]) throws -> String {
        let data = try JSONSerialization.data(withJSONObject: frame, options: .sortedKeys)
        guard data.count <= maxFrameBytes else { throw GateFailure.tooLarge }
        return String(decoding: data, as: UTF8.self)
    }
    func pair(address: String, code: String, device: String) throws {
        _ = try Self.endpoint(address)
        guard code.range(of: "^[A-Za-z0-9_-]{12}$", options: .regularExpression) != nil else { throw GateFailure.badCode }
        stop(); try selectReplica(address: address, device: device)
        pairCode = code; token = nil; launch()
    }
    /// Owner sign-in: `["login": [...]]`, `["google": [...]]` or `["local": [...]]` (airport Mac only).
    func signIn(address: String, device: String, fields: [String: Any]) throws {
        _ = try Self.endpoint(address)
        stop(); try selectReplica(address: address, device: device)
        signInFields = fields; rejection = nil; token = nil; launch()
    }
    /// A token issued by the hub for this member: keep it in the Keychain and open the member's gate with it.
    func adopt(address: String, device: String, token issued: String, memberScope: String? = nil) async throws {
        _ = try Self.endpoint(address)
        stop(); try selectReplica(address: address, device: device, memberScope: memberScope)
        let keychain = credentials, account = store.settings.credentialAccount
        guard await Task.detached(operation: { keychain.save(issued, account: account) }).value else { status = .storageError; throw GateFailure.storage }
        rejection = nil; token = issued; launch()
    }
    private func selectReplica(address: String, device: String, memberScope: String? = nil) throws {
        let previous = store.settings.credentialAccount
        defer { if store.settings.credentialAccount != previous { onReplicaChanged?() } }
        try store.select(address: address, device: String(device.prefix(100)), memberScope: memberScope)
    }
    /// Sign out on this Mac: forget the token (Keychain) and disconnect. The hub still lists the device until revoked.
    func signOut() async {
        stop()
        let keychain = credentials, account = store.settings.credentialAccount
        await Task.detached { keychain.delete(account: account) }.value
        status = .revoked
    }
    /// The signed-in token for hub requests (settings); nil when signed out.
    var bearer: String? { token }
    func resume() { stop(); pairCode = nil; token = nil; launch() }
    private func launch() {
        generation += 1; let run = generation
        worker = Task { [weak self] in await self?.connectLoop(run: run) }
    }
    func stop() {
        generation += 1; worker?.cancel(); worker = nil
        socket?.cancel(with: .goingAway, reason: nil); socket = nil; pairCode = nil; signInFields = nil; token = nil
        telegram.reset()
        backoff.reset(); welcomed = false; syncing = false; replayComplete = false
    }
    private func connectLoop(run: Int) async {
        if pairCode == nil && signInFields == nil {
            let account = store.settings.credentialAccount
            let keychain = credentials
            token = await Task.detached { keychain.read(account: account) }.value
        }
        guard run == generation else { return }
        guard pairCode != nil || signInFields != nil || token != nil else { status = .revoked; return }
        while !Task.isCancelled && run == generation {
            status = .connecting; welcomed = false; syncing = false; replayComplete = false
            do {
                let url = try Self.endpoint(store.settings.address)
                var request = URLRequest(url: url); request.timeoutInterval = 5
                let ws = URLSession.shared.webSocketTask(with: request); socket = ws; ws.maximumMessageSize = Self.maxFrameBytes; ws.resume()
                let deadline = Task { [weak self, weak ws] in
                    do { try await Task.sleep(nanoseconds: 5_000_000_000) } catch { return }
                    guard let self, let ws, self.generation == run, self.socket === ws, !self.welcomed else { return }
                    ws.cancel(with: .goingAway, reason: nil)
                }
                defer { deadline.cancel() }
                var hello: [String: Any] = ["v": 1, "type": "hello", "device_name": store.settings.deviceName, "app_version": AppIdentity.version, "since": store.settings.applied, "features":Self.features + Self.readFeatures]
                if let pairCode { hello["pair_code"] = pairCode } else if let signInFields { hello.merge(signInFields) { $1 } } else { hello["token"] = token! }
                try await ws.send(.string(Self.encoded(hello)))
                while !Task.isCancelled && run == generation {
                    let message = try await ws.receive()
                    guard run == generation else { return }
                    let data: Data
                    switch message { case .string(let s): data = Data(s.utf8); case .data(let d): data = d; @unknown default: throw GateFailure.protocolError }
                    guard data.count <= Self.maxFrameBytes, let frame = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { throw GateFailure.protocolError }
                    if try await receive(frame, run: run) == false { ws.cancel(with: .normalClosure, reason: nil); return }
                }
            } catch {
                guard run == generation, !Task.isCancelled else { return }
                welcomed = false; telegram.reset()
                if socket?.closeCode.rawValue == 1009 { status = .tooLarge }
                if error is GateFailure { // Durable storage/protocol failures must not spin on reconnect.
                    if case GateFailure.storage = error { status = .storageError; return }
                }
            }
            guard run == generation, !Task.isCancelled else { return }
            socket?.cancel(with: .goingAway, reason: nil)
            // A one-time pairing code cannot safely be retried after an ambiguous welcome.
            if pairCode != nil || signInFields != nil { pairCode = nil; signInFields = nil; status = .wrongCode; return }
            let seconds = backoff.next(); if status != .tooLarge { status = .disconnected(seconds) }; onRetry?(seconds)
            do { try await Task.sleep(nanoseconds: UInt64(seconds) * 1_000_000_000) } catch { return }
        }
    }
    @discardableResult func receive(_ incoming: [String: Any], run: Int? = nil) async throws -> Bool {
        var frame = incoming
        guard frame["v"] as? Int == 1, let type = frame["type"] as? String else { throw GateFailure.protocolError }
        if !welcomed {
            guard type == "welcome" || type == "pair_rejected" || type == "auth_rejected" else { throw GateFailure.protocolError }
        }
        // The live report hint never becomes part of local history.
        let assignmentFor = frame.removeValue(forKey: "project_assignment_for") as? String
        let assignee = frame.removeValue(forKey: "project_assignee") as? String
        let assignmentID = frame.removeValue(forKey: "project_assignment_id") as? String
        let reportValue = frame["project_report_for"]
        if reportValue != nil { frame["project_report_for"] = nil }
        switch type {
        case "welcome":
            if let issued = frame["token"] as? String {
                let keychain = credentials, account = store.settings.credentialAccount
                let saved = await Task.detached { keychain.save(issued, account: account) }.value
                if let run, run != generation { return false }
                guard saved else { status = .storageError; return false }
                token = issued; pairCode = nil; signInFields = nil
            }
            func advertised(_ name: String) -> Bool {
                guard let value = frame[name] as? NSNumber else { return false }
                return CFGetTypeID(value) == CFBooleanGetTypeID() && value.boolValue
            }
            supportsRoomCreateID = advertised(Self.roomCreateIDFeature)
            supportsProjectReply = advertised(Self.projectReplyFeature)
            supportsShelf = advertised(Self.shelfFeature)
            supportsAgentManagement = advertised(Self.agentManagementFeature)
            supportsProjectDirectDM = frame["project_direct_profiles"] is [String]
            supportsProjectReportFollow = advertised(Self.projectReportFollowFeature)
            supportsProjectFollowup = supportsProjectReportFollow && advertised(Self.projectFollowupFeature)
            supportsProjectChiefRequest = advertised(Self.projectChiefFeature)
            supportsAssignmentFollow = supportsProjectChiefRequest && supportsProjectFollowup && advertised("project_assignment_follow")
            supportsProjectDelivery = supportsAssignmentFollow && advertised("project_delivery")
            updateProjectDirectProfiles(frame)
            welcomed = true; connectionEpoch += 1; replayComplete = false; backoff.reset(); status = .connected
        case "pair_rejected": pairCode = nil; signInFields = nil; rejection = frame["reason"] as? String; status = .wrongCode; return false
        case "auth_rejected":
            guard frame["reason"] as? String == "revoked" else {throw GateFailure.protocolError}
            let keychain = credentials, account = store.settings.credentialAccount
            await Task.detached { keychain.delete(account: account) }.value
            if let run, run != generation { return false }
            token = nil; welcomed = false; status = .revoked; return false
        case "message", "edit", "delete", "state":
            guard let seq = frame["seq"] as? Int, seq > 0 else { throw GateFailure.protocolError }
            if seq <= store.settings.applied { return true }
            if seq > store.settings.applied + 1 { replayComplete = false; if !syncing { syncing = true; try await sync() }; return true }
            do { try store.append(frame) } catch { throw GateFailure.storage }
        case "sync_done":
            guard let through = frame["through"] as? Int, let more = frame["more"] as? Bool else { throw GateFailure.protocolError }
            syncing = false; replayComplete = !more && through <= store.settings.applied
            if more || through > store.settings.applied { syncing = true; try await sync() }
        case "roster":
            if supportsProjectDirectDM { updateProjectDirectProfiles(frame) }
        case "project_delivery":
            guard supportsProjectDelivery, replayComplete, frame["seq"] == nil else { return true }
        case "ping": try await send(["v": 1, "type": "pong"])
        case "agent_manage_result": agentManagement.receive(frame); return true
        case "error":
            if frame["code"] as? String == "too_large" { status = .tooLarge }
            if agentManagement.receive(frame) { return true }
        default:
            if let seq=frame["seq"] as? Int {
                guard seq>0 else { throw GateFailure.protocolError }
                if seq<=store.settings.applied { return true }
                if seq>store.settings.applied+1 { replayComplete=false;if !syncing { syncing=true;try await sync() };return true }
                do { try store.append(frame) } catch { throw GateFailure.storage }
            }
        }
        if type == "welcome" {
            telegram.reset()
            if socket != nil { Task { await telegram.query() } }
        } else if telegram.receive(frame) { return true }
        if type == "message", supportsProjectReportFollow, replayComplete, frame["role"] as? String == "employee",
           frame["room"] is String, let reportSource = reportValue as? String, UUID(uuidString: reportSource) != nil {
            frame["project_report_for"] = reportSource
            if supportsAssignmentFollow { frame["project_assignment_id"] = assignmentID }
        }
        if type == "message", supportsAssignmentFollow, replayComplete, frame["room"] == nil,
           frame["role"] as? String == "employee", frame["employee"] as? String == "default",
           let assignmentFor, UUID(uuidString: assignmentFor) != nil, let assignee {
            frame["project_assignment_for"] = assignmentFor
            frame["project_assignee"] = assignee
        }
        onFrame?(frame)
        if let ref = frame["ref"] as? String, type == "roster" || type == "error" {
            projectRosterWaiters.removeValue(forKey: ref)?.resume(returning: type == "roster" && supportsProjectDirectDM)
        }
        return true
    }
    func authorizedRequest(components: [String], query: [URLQueryItem] = []) throws -> URLRequest {
        guard let token else { throw GateFailure.notConnected }
        var parts = URLComponents(url: try Self.endpoint(store.settings.address), resolvingAgainstBaseURL: false)!
        parts.scheme = parts.scheme == "wss" ? "https" : "http"
        let safe = CharacterSet.alphanumerics.union(CharacterSet(charactersIn: "_-"))
        parts.percentEncodedPath = "/" + components.map { $0.addingPercentEncoding(withAllowedCharacters: safe)! }.joined(separator: "/")
        parts.queryItems = query.isEmpty ? nil : query
        var request = URLRequest(url: parts.url!); request.timeoutInterval = 30
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        return request
    }
    private func sync() async throws { try await send(["v": 1, "type": "sync", "id": UUID().uuidString.lowercased(), "since": store.settings.applied]) }
    func send(_ frame: [String: Any]) async throws {
        let string: String
        do { string = try Self.encoded(frame) } catch { status = .tooLarge; throw error }
        guard let socket else { throw GateFailure.notConnected }; try await socket.send(.string(string))
    }
}
