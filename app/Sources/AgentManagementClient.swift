import Foundation

struct AgentBrain: Codable, Equatable {
    let provider: String
    let model: String
    let effort: String?

    var label: String { [provider, model, effort].compactMap { $0 }.joined(separator: " · ") }

    var wire: [String: Any] {
        ["provider": provider, "model": model, "effort": effort.map { $0 as Any } ?? NSNull()]
    }
}

struct AgentManagementDocument: Decodable {
    struct Entry: Decodable {
        let id: String
        let revision: String
        let brain: AgentBrain?
    }

    let canCreate: Bool
    let canDelete: Bool?
    let agents: [Entry]
    let models: [AgentBrain]

    private enum CodingKeys: String, CodingKey {
        case canCreate = "can_create"
        case canDelete = "can_delete"
        case agents, models
    }
}

struct AgentChange: Codable, Equatable {
    let id: String
    let profile: String?
    let revision: String?
    let name: String
    let brain: AgentBrain?
    var deletion: String? = nil

    var fields: [String: Any] {
        if let deletion, let profile, let revision {
            return ["action": "delete", "profile": profile, "revision": revision, "mode": deletion]
        }
        var fields: [String: Any] = ["action": profile == nil ? "create" : "edit",
                                     "name": name, "brain": brain.map { $0.wire as Any } ?? NSNull()]
        if let profile, let revision {
            fields["profile"] = profile
            fields["revision"] = revision
        }
        return fields
    }
}

struct AgentManagementReply: Decodable {
    let status: String
    let profile: String?
    let document: AgentManagementDocument?
}

@MainActor final class AgentManagementClient {
    private struct Waiter {
        let generation: UUID
        let continuation: CheckedContinuation<AgentManagementReply, Error>
        let timeout: Task<Void, Never>
    }

    private let send: ([String: Any]) async throws -> Void
    private var waiters: [String: Waiter] = [:]

    init(send: @escaping ([String: Any]) async throws -> Void) { self.send = send }

    func request(_ fields: [String: Any], id: String = UUID().uuidString.lowercased()) async throws -> AgentManagementReply {
        guard waiters[id] == nil else { throw GateFailure.alreadyRunning }
        return try await withCheckedThrowingContinuation { continuation in
            let generation = UUID()
            let timeout = Task { [weak self] in
                do { try await Task.sleep(nanoseconds: 15_000_000_000) } catch { return }
                guard self?.waiters[id]?.generation == generation else { return }
                self?.finish(id, .failure(GateFailure.notConnected))
            }
            waiters[id] = Waiter(generation: generation, continuation: continuation, timeout: timeout)
            let frame = fields.merging(["v": 1, "type": "agent_manage", "id": id]) { _, value in value }
            Task {
                guard waiters[id]?.generation == generation else { return }
                do { try await send(frame) }
                catch {
                    if waiters[id]?.generation == generation { finish(id, .failure(error)) }
                }
            }
        }
    }

    func receive(_ frame: [String: Any]) {
        guard let id = frame["ref"] as? String, waiters[id] != nil else { return }
        do {
            let json = try JSONSerialization.data(withJSONObject: frame)
            finish(id, .success(try JSONDecoder().decode(AgentManagementReply.self, from: json)))
        } catch {
            finish(id, .failure(error))
        }
    }

    func disconnected() {
        for id in Array(waiters.keys) { finish(id, .failure(GateFailure.notConnected)) }
    }

    private func finish(_ id: String, _ result: Result<AgentManagementReply, Error>) {
        guard let waiter = waiters.removeValue(forKey: id) else { return }
        waiter.timeout.cancel()
        waiter.continuation.resume(with: result)
    }
}
