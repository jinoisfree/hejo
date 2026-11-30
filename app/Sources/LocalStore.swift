import Foundation
import Darwin

enum AppIdentity {
    static let name = "hejo"
    static let bundleID = "io.github.hermes-hejo.hejo"
    static let version = "0.2.0"
    static var support: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent(name)
    }
}
struct LocalSettings: Codable, Equatable {
    var address = ""
    var deviceName = "이 Mac"
    var credentialAccount = UUID().uuidString.lowercased()
    var applied = 0
    var cleanupGeneration: Int?
    var cleanupProfiles: Set<String>?
    var cleanupMessages: Set<String>?
    var readSeq: [String: Int]? = [:] // Read only until the first member-state migration.
    var memberStates: [String: StateDocument]?
    var pendingState: [String: [String: StateEntry]]?
    /// A pending operation for an authenticated device. The server owns the outcome and all agent data.
    var pendingAgentChanges: [String: AgentChange]?
    var stateJoined: [String: Bool]?
    var stateAccount: String?
    var stateDevice: String?
    var petName = PetIdentity.defaultName
    var petX: Double?
    var petY: Double?
    /// Mac-specific window geometry; a nil value uses the current native default.
    var chatWidth: Double?
    var chatHeight: Double?
    var todoDrawerOpen: Bool?
    var webPaneWidth: Double?
    var webPaneHeight: Double?
    var chatTheme: String?
    var chatOpacity: Double?
    var chatBodyFontSize: Double?
    var chatUserBubbleColor: String?
    var lastRoom: String?
    /// Offline presentation copies of the member's hub settings.
    var petScalePercent: Double?
    var bubbleAlwaysShown: Bool?
    var bubbleReplyEnabled: Bool?
    var reminders: [String:Double]?
    /// Trackpad hardware and maintenance notices belong to this Mac.
    var threeTapEnabled: Bool?
    var threeTapCheckedOS: String?
    var threeTapFailures: [String]?
    var threeTapPendingUpdate: Bool?
    var threeTapLookupExplained: Bool?
    /// Offline mirrors of the member's room-list preferences.
    var pinnedEmployees: [String]?
    var mutedEmployees: [String]?
    var hiddenEmployees: [String]?
    /// The Mac's hejo hub (host:port) this member signed in at; nil before the first sign-in.
    var hubAddress: String?
    /// Sign-in conveniences (nil = default). The password itself lives only in the Keychain.
    var rememberedAccount: String?
    var rememberAccount: Bool?
    var rememberPassword: Bool?
    var autoLogin: Bool?
    var keepsAccount: Bool { rememberAccount ?? true }
    var keepsPassword: Bool { rememberPassword ?? false }
    var signsInAutomatically: Bool { autoLogin ?? true }
}
/// A query replica, never a second conversation authority. Recover applied from the durable cache.
final class LocalStore {
    let directory: URL
    let historyMode: Bool
    /// In-memory invalidation token for derived member-state queries; never persisted.
    private(set) var memberStateRevision: UInt64 = 0
    private(set) var settings: LocalSettings { didSet {
        let oldAccount=oldValue.stateAccount ?? "", account=settings.stateAccount ?? ""
        if oldAccount != account || oldValue.memberStates?[oldAccount]?.items != settings.memberStates?[account]?.items || oldValue.pendingState?[oldAccount] != settings.pendingState?[account] {
            memberStateRevision &+= 1
        }
    } }
    // Legacy projection exists only in reference/rollback test builds.
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
    static let defaultHistoryMode = false
    private(set) var records: [[String: Any]] = []
#else
    static let defaultHistoryMode = true
#endif
    var settingsURL: URL { directory.appendingPathComponent("hejo-local.json") }
    var cacheURL: URL { directory.appendingPathComponent("cache/frames.jsonl") }
    init(directory: URL = AppIdentity.support, historyMode: Bool = LocalStore.defaultHistoryMode) throws {
#if !HEJO_LEGACY_REFERENCE && !HEJO_HISTORY_BASELINE && !HEJO_THREE_TAP_DIAGNOSTIC
        guard historyMode else { throw GateFailure.protocolError }
#endif
        self.directory = directory; self.historyMode = historyMode
        try FileManager.default.createDirectory(at: directory.appendingPathComponent("cache"), withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
        settings = (try? JSONDecoder().decode(LocalSettings.self, from: Data(contentsOf: directory.appendingPathComponent("hejo-local.json")))) ?? LocalSettings()
        // History mode never opens, repairs or scans the legacy event log.
        if historyMode { return }
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        let data = (try? Data(contentsOf: cacheURL)) ?? Data()
        var valid = Data(); var seq = 0
        for line in data.split(separator: 10, omittingEmptySubsequences: false).dropLast() {
            guard let object = try? JSONSerialization.jsonObject(with: Data(line)) as? [String: Any],
                  let n = object["seq"] as? Int, n == seq + 1 else { break }
            records.append(object); seq += 1; valid.append(contentsOf: line); valid.append(10)
        }
        if valid != data { try valid.write(to: cacheURL, options: .atomic) }
        settings.applied = seq
        // Repair an older cache that committed a scope marker before it could be compacted.
        for frame in records where frame["scope"] as? String == "thread" || frame["type"] as? String == "room_deleted" { try redactThread(frame) }
        try save()
#endif
    }
    /// Open only after authentication/member selection. A hub account and a
    /// local paired identity never share partial history files.
    func historyCache() throws -> HistoryCache {
        guard historyMode else { throw CocoaError(.coderInvalidValue) }
        return try HistoryCache(directory: directory, account: historyIdentity)
    }
    var historyIdentity: String { settings.address + "\n" + (settings.stateAccount ?? settings.credentialAccount) }
    func update(_ change: (inout LocalSettings) -> Void) throws {
        var next = settings; change(&next)
        try save(next); settings = next
    }
    func select(address: String, device: String) throws {
        if address != settings.address {
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
            if !historyMode { try Data().write(to: cacheURL, options: .atomic) }
            records = []
#endif
            settings.applied = 0; settings.stateAccount = nil
            settings.cleanupGeneration = nil; settings.cleanupProfiles = nil; settings.cleanupMessages = nil
            settings.credentialAccount = UUID().uuidString.lowercased()
        }
        settings.address = address; settings.deviceName = device; try save()
    }
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
    func append(_ frame: [String: Any]) throws {
        guard !historyMode else { throw GateFailure.protocolError }
        guard let seq = frame["seq"] as? Int, seq == settings.applied + 1 else { throw GateFailure.protocolError }
        if frame["type"] as? String == "room_deleted" || (frame["type"] as? String == "delete" && frame["scope"] as? String == "thread") {
            let next = records + [frame]
            let redacted = Self.redacting(next, point: frame)
            try rewrite(redacted)
            settings.applied = seq; return
        }
        var data = try JSONSerialization.data(withJSONObject: frame, options: .sortedKeys); data.append(10)
        if !FileManager.default.fileExists(atPath: cacheURL.path) { try Data().write(to: cacheURL) }
        let file = try FileHandle(forWritingTo: cacheURL); defer { try? file.close() }
        try file.seekToEnd(); try file.write(contentsOf: data); try file.synchronize()
        // On reopen the cursor is recovered from the durable frames, so a replay page
        // need not rewrite settings and all its retirement IDs for each row.
        records.append(frame); settings.applied = seq
    }

    func checkpointReplay() throws { try save() }
#endif

    static func cleanState(_ entries: [String: StateEntry], profiles: Set<String>, messages: Set<String>) -> [String: StateEntry] {
        var result = entries.filter { key, _ in
            let parts = key.split(separator: ":", maxSplits: 1).map(String.init)
            guard parts.count == 2 else { return true }
            let kind = parts[0], target = parts[1]
            if ["read", "pin", "zone", "hide", "mute", "title"].contains(kind) { return !profiles.contains(target) }
            if ["thread", "bell"].contains(kind) {
                return !profiles.contains(String(target.split(separator: "/", maxSplits: 1).first ?? ""))
            }
            if ["confirm", "check", "defer", "remind"].contains(kind) {
                return !messages.contains(String(target.split(separator: ":", maxSplits: 1).first ?? ""))
            }
            return true
        }
        if var entry = result["layout:home"], let value = entry.v,
           var home = try? JSONSerialization.jsonObject(with: Data(value.utf8)) as? [String: Any] {
            let before = home as NSDictionary
            if let members = home["members"] as? [String] { home["members"] = members.filter { !profiles.contains($0) } }
            if let recipient = home["recipient"] as? String, profiles.contains(recipient) { home.removeValue(forKey: "recipient") }
            if before != home as NSDictionary, let data = try? JSONSerialization.data(withJSONObject: home) {
                entry.v = String(decoding: data, as: UTF8.self)
                result["layout:home"] = entry
            }
        }
        return result
    }

    func beginCleanup() throws {
        let prefix = settings.address + "\n"
        let accounts = Set([historyIdentity, prefix + settings.credentialAccount]
                           + (settings.memberStates?.keys.map { prefix + $0 } ?? []))
        for account in accounts { try HistoryCache.removeAccount(directory: directory, account: account) }
        for name in ["cache/history-files", "cache/files", "cache/frames.jsonl"] {
            let cached = directory.appendingPathComponent(name)
            if FileManager.default.fileExists(atPath: cached.path) { try FileManager.default.removeItem(at: cached) }
        }
        for (folder, marker) in [(directory, ".settings-"), (cacheURL.deletingLastPathComponent(), ".frames-")] {
            for file in try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil)
                where file.lastPathComponent.hasPrefix(marker) {
                try FileManager.default.removeItem(at: file)
            }
        }
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        records = []
#endif
        try update { $0.applied = 0 }
    }

    func finishCleanup(generation: Int, profiles: Set<String>, messages: Set<String>) throws {
        let account = settings.stateAccount ?? ""
        try update {
            $0.cleanupGeneration = generation
            $0.cleanupProfiles = profiles
            $0.cleanupMessages = messages
            $0.readSeq = $0.readSeq?.filter { key, _ in
                !profiles.contains(String(key.split(separator: ":", maxSplits: 1).first ?? ""))
            }
            $0.pinnedEmployees = $0.pinnedEmployees?.filter { !profiles.contains($0) }
            $0.hiddenEmployees = $0.hiddenEmployees?.filter { !profiles.contains($0) }
            $0.mutedEmployees = $0.mutedEmployees?.filter { !profiles.contains($0) }
            if let document = $0.memberStates?[account] {
                $0.memberStates?[account]?.items = Self.cleanState(document.items, profiles: profiles, messages: messages)
            }
            if let pending = $0.pendingState?[account] {
                $0.pendingState?[account] = Self.cleanState(pending, profiles: profiles, messages: messages)
            }
        }
    }
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
    private static func redacting(_ rows: [[String: Any]], point: [String: Any]) -> [[String: Any]] {
        let whole=point["type"] as? String == "room_deleted"
        guard let room = (whole ? point["id"]:point["room"]) as? String else {return rows}
        let thread=point["thread"] as? String
        let ids = Set(rows.filter { ($0["room"] as? String ?? $0["employee"] as? String) == room && (whole || $0["thread"] as? String == thread) && $0["type"] as? String == "message" }.compactMap { $0["msg_id"] as? String })
        return rows.map { row in
            if whole,row["type"] as? String == "room",let data=row["room"] as? [String:Any],data["id"] as? String==room {return ["v":1,"type":"room","seq":row["seq"]!,"room":["id":room,"deleted":true]]}
            guard ["message","edit","state"].contains(row["type"] as? String ?? ""),let id=row["msg_id"] as? String,ids.contains(id) else { return row }
            return ["v":1,"type":"delete","seq":row["seq"]!,"msg_id":id]
        }
    }
    private func rewrite(_ rows: [[String: Any]]) throws {
        var bytes=Data()
        for row in rows { bytes.append(try JSONSerialization.data(withJSONObject:row,options:.sortedKeys));bytes.append(10) }
        let fresh=cacheURL.deletingLastPathComponent().appendingPathComponent(".frames-"+UUID().uuidString)
        defer {try? FileManager.default.removeItem(at:fresh)}
        guard FileManager.default.createFile(atPath:fresh.path,contents:bytes,attributes:[.posixPermissions:0o600]) else {throw GateFailure.storage}
        let handle=try FileHandle(forWritingTo:fresh);defer {try? handle.close()};try handle.synchronize()
        guard rename(fresh.path,cacheURL.path)==0 else {throw GateFailure.storage}
        records=rows
        let files=directory.appendingPathComponent("cache/files",isDirectory:true)
        for item in (try? FileManager.default.contentsOfDirectory(at:files,includingPropertiesForKeys:nil)) ?? [] where !hasFile(item.lastPathComponent) {
            try FileManager.default.removeItem(at:item)
        }
    }
    func hasFile(_ id:String)->Bool {records.contains { row in (row["files"] as? [[String:Any]] ?? []).contains{$0["file_id"] as? String==id} }}
    private func redactThread(_ point:[String:Any]) throws { try rewrite(Self.redacting(records,point:point)) }
#endif
    private func save(_ value: LocalSettings? = nil) throws {
        let data = try JSONEncoder().encode(value ?? settings)
        let fresh = directory.appendingPathComponent(".settings-" + UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: fresh) }
        guard FileManager.default.createFile(atPath: fresh.path, contents: data, attributes: [.posixPermissions: 0o600]) else { throw GateFailure.storage }
        let handle = try FileHandle(forWritingTo: fresh); defer { try? handle.close() }
        try handle.synchronize()
        guard rename(fresh.path, settingsURL.path) == 0 else { throw GateFailure.storage }
    }
}
final class InstanceLock {
    private let fd: Int32
    init(directory: URL) throws {
        fd = open(directory.appendingPathComponent(".instance.lock").path, O_CREAT | O_RDWR | O_NOFOLLOW, 0o600)
        guard fd >= 0 else { throw GateFailure.storage }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { close(fd); throw GateFailure.alreadyRunning }
    }
    deinit { flock(fd, LOCK_UN); close(fd) }
}
