import AppKit

@MainActor func projectDirectTests(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2]), address = args[3]
    let ids = try homeRequire(JSONSerialization.jsonObject(with: Data(contentsOf: directory.appendingPathComponent("fixture.json")))
                             as? [String: String], "fixture IDs")
    let room = try homeRequire(ids["room"], "project room")
    let key = ConversationKey(employee: room, thread: try homeRequire(ids["thread"], "project thread"))
    let client = GateClient(store: try LocalStore(directory: directory.appendingPathComponent("app")), credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"))
    view.reduceMotion = { true }
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 620), styleMask: [.titled], backing: .buffered, defer: false)
    window.contentView = view
    window.makeKeyAndOrderFront(nil)
    defer { window.orderOut(nil); client.stop(); model.memberState.disconnect() }
    try client.pair(address: address, code: "test_code-12", device: "direct DM fixture")
    try await waitFor { controller.canSend && client.supportsProjectDirectDM && model.messages.count == 1 }
    try await seedProjectLayout(model, room: room)
    view.chooseEmployee(room)
    controller.setText("실장 요청 초안", for: controller.projectRequestDraftKey)
    view.chooseThread(key)
    let reply = "방 답글 초안"

    func counts(_ step: String = "counts") async throws -> [String: Int] {
        let url = try homeRequire(URL(string: "http://" + address + "/fixture/" + step), "fixture URL")
        let (bytes, _) = try await URLSession.shared.data(from: url)
        return try homeRequire(JSONSerialization.jsonObject(with: bytes) as? [String: Int], "fixture counts")
    }
    func expectCounts(_ sent: Int, _ uploaded: Int, _ accepted: Int, _ message: String) async throws {
        let actual = try await counts()
        try check(actual == ["sends": sent, "uploads": uploaded, "accepted": accepted], message)
    }
    func type(_ message: String) {
        let editor = view.editor.editor
        editor.insertText(message, replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
    }
    func pick(_ name: String) throws {
        view.layoutSubtreeIfNeeded()
        try homeRequire(homeDescendants(view.projectStaff, NSButton.self).first { !$0.isHidden && $0.accessibilityLabel() == name },
                        "waiting employee \(name)").performClick(nil)
    }
    func attach(_ filename: String) throws -> URL {
        let url = directory.appendingPathComponent(filename)
        try Data(filename.utf8).write(to: url)
        controller.addAttachments([url])
        return url
    }
    func dismiss() throws {
        try homeRequire(homeDescendants(view.projectStaff, NSButton.self).first { !$0.isHidden && $0.accessibilityLabel() == "미리보기 취소" },
                        "cancel preview").performClick(nil)
    }
    let send = try homeRequire(view.subviews.compactMap { $0 as? ComposerButton }.first { $0.title == "보내기" }, "send")
    func checkContext() throws {
        try check(model.selected == key && view.history.contents.map(\.id) == [key.thread]
                  && controller.draft(for: key).text == reply
                  && controller.draft(for: controller.projectRequestDraftKey).text == "실장 요청 초안",
                  "room, body, reply and chief drafts remain selected or independently stored")
    }

    type(reply)
    try pick("시험 직원 B")
    let direct = try homeRequire(view.sendTarget, "eligible direct recipient")
    try check(direct.employee == "beta" && direct != key && view.notice.stringValue.contains("시험 직원 B"), "explicit direct recipient is visible")
    type("직접 요청 본문")
    let attachment = try attach("direct.txt")
    try pick("시험 직원 A")
    view.send()
    try await expectCounts(0, 0, 0, "excluded preview and mere selection never send")
    try dismiss()
    try check(view.sendTarget == key && controller.draft.text == reply, "cancelling restores the previous reply mode")
    try checkContext()
    try pick("시험 직원 B")
    try check(view.sendTarget == direct && controller.draft.text == "직접 요청 본문" && controller.draft.attachments == [attachment],
              "each employee has an independent direct draft and files")
    window.setContentSize(PetLayout.minimumChatSize)
    view.layoutSubtreeIfNeeded()
    try check(send.isEnabled, "explicit send is reachable at minimum size")
    send.performClick(nil)
    try await waitFor { model.messages.values.contains { $0.role == "owner" && $0.text == "직접 요청 본문" } }
    try await expectCounts(1, 1, 1, "only the explicit direct send delivers")
    try checkContext()

    type("정책 철회 뒤 보존")
    let deniedFile = try attach("withdrawn.txt")
    _ = try await counts("withdraw")
    view.send()
    try await waitFor { controller.failures.count == 1 && client.projectDirectProfiles.isEmpty }
    try await expectCounts(1, 1, 1, "current roster is checked before any attachment upload")
    try dismiss()
    controller.restoreFailure(try homeRequire(controller.failures.first?.id, "withdrawn draft"))
    try check(view.sendTarget == nil && controller.draft.text == "정책 철회 뒤 보존"
              && controller.draft.attachments == [deniedFile], "restore retains original employee and file while unavailable")

    _ = try await counts("allow")
    try await waitFor { view.sendTarget == direct }
    type("늦게 거절된 직접 초안")
    _ = try await counts("race")
    view.send()
    try await waitFor { controller.sending && controller.draft.isEmpty }
    try dismiss()
    _ = try await counts("release")
    try await waitFor { controller.failures.count == 1 }
    try check(view.sendTarget == key && controller.draft.text == reply, "a late correlated error keeps the active reply")
    controller.restoreFailure(try homeRequire(controller.failures.first?.id, "late rejection"))
    try check(view.sendTarget == direct && controller.draft.text == "늦게 거절된 직접 초안"
              && controller.draft.attachments == [deniedFile], "late error restores the exact direct input")

    _ = try await counts("remove")
    try await waitFor { !model.employees.contains { $0.id == "beta" } }
    view.send()
    try check(view.sendTarget == nil && controller.draft.text == "늦게 거절된 직접 초안", "removed recipient does not move the draft")
    _ = try await counts("restore")
    try await waitFor { view.sendTarget == direct }
    _ = try await counts("legacy")
    let epoch = client.connectionEpoch
    client.resume()
    try await waitFor { controller.canSend && client.connectionEpoch > epoch && !client.supportsProjectDirectDM }
    view.send()
    try await expectCounts(2, 2, 1, "removal or old gate causes zero fallback sends")
    try check(view.sendTarget == nil && controller.draft.attachments == [deniedFile], "old connection cannot reuse the previous capability")
    try checkContext()
    print("AT-PD-14 APPKIT PASS isolated_recipient explicit_send revoke_before_upload rejection_restore no_fallback")
}
