import Foundation

// Ported from the public line (1be6812b) app/Sources/AgentManagementClient.swift: the brain value, the read
// document and the request/answer matching only. Creating, editing and deleting agents (AgentChange and the
// write actions of `agent_manage`) are not part of this app; the only action sent is "inspect".

struct AgentBrain: Codable, Equatable {
    let provider: String
    let model: String
    let effort: String?
}

struct AgentManagementDocument: Decodable {
    struct Entry: Decodable {
        let id: String
        let revision: String
        let brain: AgentBrain?
    }

    let agents: [Entry]

    private enum CodingKeys: String, CodingKey { case agents }
}

struct AgentManagementReply: Decodable {
    let status: String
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

    /// Reads the brain document once. The frame carries only the read action.
    func inspect(id: String = UUID().uuidString.lowercased()) async throws -> AgentManagementReply {
        guard waiters[id] == nil else { throw GateFailure.alreadyRunning }
        return try await withCheckedThrowingContinuation { continuation in
            let generation = UUID()
            let timeout = Task { [weak self] in
                do { try await Task.sleep(nanoseconds: 15_000_000_000) } catch { return }
                guard self?.waiters[id]?.generation == generation else { return }
                self?.finish(id, .failure(GateFailure.notConnected))
            }
            waiters[id] = Waiter(generation: generation, continuation: continuation, timeout: timeout)
            let frame: [String: Any] = ["v": 1, "type": "agent_manage", "id": id, "action": "inspect"]
            Task {
                guard waiters[id]?.generation == generation else { return }
                do { try await send(frame) }
                catch {
                    if waiters[id]?.generation == generation { finish(id, .failure(error)) }
                }
            }
        }
    }

    /// True when the frame answered a pending read (a result or an error naming it).
    @discardableResult func receive(_ frame: [String: Any]) -> Bool {
        guard let id = frame["ref"] as? String, waiters[id] != nil else { return false }
        if frame["type"] as? String == "error" { finish(id, .failure(GateFailure.protocolError)); return true }
        do {
            let json = try JSONSerialization.data(withJSONObject: frame)
            finish(id, .success(try JSONDecoder().decode(AgentManagementReply.self, from: json)))
        } catch {
            finish(id, .failure(error))
        }
        return true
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

/// What the composer shows under the input. Permission, context and working folder have no source on the wire,
/// so they are always "미확인" (2026-12-08 decision). Model and effort come only from the brain document.
struct ComposerFacts: Equatable {
    static let unknown = "미확인"
    var model = ComposerFacts.unknown
    var effort = ComposerFacts.unknown
    let folder = ComposerFacts.unknown
    let permission = ComposerFacts.unknown
    let context = ComposerFacts.unknown

    init(brain: AgentBrain? = nil) {
        guard let brain else { return }
        model = brain.model
        effort = brain.effort ?? ComposerFacts.unknown
    }
}
