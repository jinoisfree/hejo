import AppKit

@MainActor func agentDeletionNetwork(_ args: [String]) async throws {
    let folder = URL(fileURLWithPath: args[2])
    let store = try LocalStore(directory: folder.appendingPathComponent("online"))
    let peerStore = try LocalStore(directory: folder.appendingPathComponent("offline"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let peer = GateClient(store: peerStore, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let other = try testConversation(client: peer)
    let view = ConversationView(controller: controller)
    let peerView = ConversationView(controller: other)
    let card = view.agentCard
    other.onChange = { [weak peerView] in peerView?.refresh() }
    defer { client.stop(); peer.stop() }

    try client.pair(address: args[3], code: args[4], device: "fixture delete app")
    try await peer.adopt(address: args[3], device: "fixture offline app", token: args[5])
    try await waitFor { controller.canSend && other.canSend }
    let alpha = ConversationKey(employee: "alpha", thread: UUID().uuidString.lowercased())
    let beta = ConversationKey(employee: "beta", thread: UUID().uuidString.lowercased())
    for (key, text) in [(alpha, "preserve fixture text"), (beta, "permanent fixture text")] {
        controller.model.select(key)
        controller.setText(text, for: key)
        await controller.sendCurrent(for: key)
        try await waitFor { controller.model.timeline(key).count == 2 && other.model.timeline(key).count == 2 }
    }

    var sawDefault = false
    func deletion(permanent: Bool) -> (NSAlert) -> NSApplication.ModalResponse {
        { alert in
            if alert.messageText == "에이전트 카드",
               let index = alert.buttons.firstIndex(where: { $0.title == "에이전트 삭제…" }) {
                return NSApplication.ModalResponse(rawValue: NSApplication.ModalResponse.alertFirstButtonReturn.rawValue + index)
            }
            if alert.messageText == "개인 대화와 기억을 영구 삭제할까요?" { return .alertSecondButtonReturn }
            sawDefault = alert.suppressionButton?.state == .off
            alert.suppressionButton?.state = permanent ? .on : .off
            return .alertFirstButtonReturn
        }
    }
    card.confirmDeletion = { false }
    card.present = deletion(permanent: false)
    await card.show(profile: "alpha")
    try check(sawDefault && controller.model.employees.contains { $0.id == "alpha" } &&
              store.settings.pendingAgentChanges?.isEmpty != false, "cancelled authentication does not retire the agent")
    card.confirmDeletion = { true }
    await card.show(profile: "alpha")
    try await waitFor { !controller.model.employees.contains { $0.id == "alpha" } }
    try check(sawDefault && controller.model.timeline(alpha).count == 2 && controller.notice.contains("보존했어요"),
              "the default deletion preserves personal history")

    let cacheFile = peerStore.directory.appendingPathComponent("cache/files/fixture/attachment.txt")
    try FileManager.default.createDirectory(at: cacheFile.deletingLastPathComponent(), withIntermediateDirectories: true)
    try Data("fixture attachment".utf8).write(to: cacheFile)
    peer.stop()
    let stale = StateEntry(v: "1", at: 1, dev: "fixture")
    try peerStore.update { $0.pendingState = ["": ["read:beta": stale, "read:alpha": stale],
                                               "another-airport": ["read:beta": stale]] }
    card.present = deletion(permanent: true)
    await card.show(profile: "beta")
    try await waitFor { controller.canSend && store.settings.cleanupGeneration == 1 }
    try check(!controller.model.employees.contains { $0.id == "beta" } && controller.model.timeline(beta).isEmpty,
              "authenticated cleanup discards the purged thread on the online device")
    try check(controller.notice.contains("오프라인 기기는 다음 연결 때 정리"), "the result explains when offline caches will be cleaned")
    try check(controller.model.timeline(alpha).count == 2 && (try? String(contentsOf: peerStore.cacheURL))?.contains("permanent fixture text") == true,
              "preserved history still replays and the offline copy awaits reconnection")

    let original = peer.onCleanup
    var cleanedBeforeWelcome = false
    peer.onCleanup = { profiles in
        original?(profiles)
        cleanedBeforeWelcome = peerStore.records.isEmpty && other.model.messages.isEmpty
            && !FileManager.default.fileExists(atPath: cacheFile.path)
    }
    peer.resume()
    try await waitFor { other.canSend && peerStore.settings.cleanupGeneration == 1 }
    try check(cleanedBeforeWelcome && other.model.timeline(beta).isEmpty &&
              other.model.timeline(alpha).count == 2, "offline legacy device purges the attachment and journal caches before replay")
    try check(peerStore.settings.pendingState?[""]?["read:beta"] == nil &&
              peerStore.settings.pendingState?[""]?["read:alpha"]?.v == "1" &&
              peerStore.settings.pendingState?["another-airport"]?["read:beta"]?.v == "1",
              "pending entries for unrelated scopes remain intact")
    try await pagedCleanupAfterInterruption(folder.appendingPathComponent("large"))
    print("AGENT_DELETION_APP_PASS")
}

@MainActor private func pagedCleanupAfterInterruption(_ folder: URL) async throws {
    let store = try LocalStore(directory: folder)
    let ids = (0..<14_000).map { String(format: "fixture-message-%05d", $0) }
    let entry = StateEntry(v: "1", at: 1, dev: "fixture")
    try store.update {
        $0.cleanupGeneration = 1
        $0.cleanupProfiles = ["previous"]
        $0.cleanupMessages = ["previous-message"]
        $0.pendingState = ["": ["confirm:" + ids.last!: entry, "read:unrelated": entry]]
    }
    try store.append(["v": 1, "type": "message", "seq": 1, "msg_id": ids[0], "text": "private fixture"])
    let header: [String: Any] = ["v": 1, "type": "welcome", "cleanup_generation": 2, "cleanup_paged": true]
    func page(index: Int, profile: [String], messages: [String], last: Bool = false) -> [String: Any] {
        ["v": 1, "type": "cleanup_page", "generation": 2, "page": index, "purged_profiles": profile,
         "purged_messages": messages, "last": last]
    }

    let interrupted = GateClient(store: store, credentials: MemoryCredentials())
    var welcomeCount = 0
    interrupted.onFrame = { _ in welcomeCount += 1 }
    try await interrupted.receive(header)
    try await interrupted.receive(page(index: 0, profile: ["retired"], messages: Array(ids.prefix(128))))
    do {
        try await interrupted.receive(page(index: 2, profile: [], messages: [], last: true))
        throw TestFailure.assertion("an out-of-order terminator cannot commit a cleanup")
    } catch GateFailure.protocolError {}
    interrupted.stop()
    let recovered = try LocalStore(directory: folder)
    try check(recovered.settings.cleanupGeneration == 1 && recovered.records.isEmpty && welcomeCount == 0,
              "an interrupted page transfer clears the cache without advancing the generation")
    let resumed = GateClient(store: recovered, credentials: MemoryCredentials())
    resumed.onFrame = { _ in welcomeCount += 1 }
    try await resumed.receive(header)
    var number = 0
    for offset in stride(from: 0, to: ids.count, by: 128) {
        let messages = Array(ids[offset..<min(offset + 128, ids.count)])
        try await resumed.receive(page(index: number, profile: number == 0 ? ["retired"] : [], messages: messages))
        number += 1
    }
    try check(recovered.settings.cleanupGeneration == 1 && welcomeCount == 0, "welcome stays deferred until all pages finish")
    try await resumed.receive(page(index: number, profile: [], messages: [], last: true))
    try check(welcomeCount == 1 && recovered.settings.cleanupGeneration == 2 &&
              recovered.settings.cleanupProfiles == ["previous", "retired"] &&
              recovered.settings.cleanupMessages == Set(ids + ["previous-message"]),
              "a completed cleanup includes prior tombstones and all new pages")
    try check(recovered.settings.pendingState?[""] == ["read:unrelated": entry],
              "a tombstone from the last page clears only its stale outbox entry")
    print("AGENT_CLEANUP_PAGES_APP_PASS")
}
