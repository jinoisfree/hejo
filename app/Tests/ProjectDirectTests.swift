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
    let chief = controller.projectRequestDraftKey, chiefText = "실장 요청 초안"
    controller.setText(chiefText, for: chief)
    view.chooseThread(key)
    let reply = "방 답글 초안"
    let chiefFile = directory.appendingPathComponent("chief.txt")
    try Data("fixture chief".utf8).write(to: chiefFile)
    controller.addAttachments([chiefFile], for: chief)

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
    func button(_ title: String) throws -> ComposerButton {
        try homeRequire(view.subviews.compactMap { $0 as? ComposerButton }.first { $0.title == title }, title)
    }
    let send = try button("보내기"), attachButton = try button("첨부")
    let replyButton = try button("답글"), chiefButton = try button("비서실장 요청")
    let drop = try homeRequire(homeDescendants(view, AttachmentDropView.self).first, "attachment drop view")
    let attemptedFile = directory.appendingPathComponent("preview-only.txt")
    try Data("never attached".utf8).write(to: attemptedFile)
    var pickerCalls = 0
    view.chooseFiles = { _, completion in pickerCalls += 1; completion(.cancel) }

    func attachmentRemoval(_ filename: String) throws -> FileChip {
        try homeRequire(homeDescendants(view, AttachmentChip.self).first { $0.name == filename }?.remove, "attachment removal")
    }
    func attemptPreviewEdits(staleRemoval: FileChip) throws {
        view.layoutSubtreeIfNeeded()
        let editor = view.editor.editor
        try check(controller.composeKey == nil && view.sendTarget == nil && !editor.isEditable && editor.string.isEmpty
                  && !attachButton.isEnabled && !send.isEnabled, "preview has no writable key or draft content")
        type("미리보기에서 입력")
        editor.setMarkedText("한글 조합", selectedRange: NSRange(location: 0, length: 0),
                             replacementRange: NSRange(location: 0, length: 0))
        try check(!editor.hasMarkedText(), "preview rejects marked text")
        editor.unmarkText()
        let board = NSPasteboard.withUniqueName()
        defer { board.releaseGlobally() }
        board.setString("미리보기 붙여넣기", forType: .string)
        editor.pastePlain(from: board)
        board.clearContents()
        board.writeObjects([attemptedFile as NSURL])
        let point = drop.convert(NSPoint(x: drop.bounds.midX, y: drop.bounds.midY), to: nil)
        try check(drop.updateDrag(from: board, at: point) == [] && !drop.drop(from: board, at: point)
                  && drop.onPaste?(board) == false, "preview refuses attachment drag, drop, and paste")
        attachButton.invoke?()
        staleRemoval.invoke?()
        view.send()
        try check(pickerCalls == 0 && editor.string.isEmpty && controller.composeKey == nil,
                  "blocked input and attachment actions leave the preview and source drafts alone")
    }
    func checkRestored(_ composeKey: ConversationKey, text: String, attachments: [URL]) throws {
        try check(controller.composeKey == composeKey && view.editor.editor.isEditable
                  && view.editor.editor.string == text && controller.draft.attachments == attachments,
                  "quitting the preview restores the exact prior composer")
    }
    let replyFile = try attach("reply.txt")
    func checkContext() throws {
        try check(model.selected == key && view.history.contents.map(\.id) == [key.thread]
                  && controller.draft(for: key).text == reply && controller.draft(for: key).attachments == [replyFile]
                  && controller.draft(for: chief).text == chiefText && controller.draft(for: chief).attachments == [chiefFile],
                  "room, body, reply and chief drafts remain selected or independently stored")
    }

    type(reply)
    let replyRemoval = try attachmentRemoval("reply.txt")
    try pick("시험 직원 B")
    let direct = try homeRequire(view.sendTarget, "eligible direct recipient")
    try check(direct.employee == "beta" && direct != key && view.notice.stringValue.contains("시험 직원 B"), "explicit direct recipient is visible")
    type("직접 요청 본문")
    let attachment = try attach("direct.txt")
    try pick("시험 직원 A")
    try attemptPreviewEdits(staleRemoval: replyRemoval)
    try checkContext()
    try dismiss()
    try checkRestored(key, text: reply, attachments: [replyFile])

    chiefButton.performClick(nil)
    let chiefRemoval = try attachmentRemoval("chief.txt")
    try pick("시험 직원 A")
    try attemptPreviewEdits(staleRemoval: chiefRemoval)
    _ = try await counts("allow")
    try await waitFor { model.employees.contains { $0.id == "alpha" } && view.projectStaff.previewedEmployee == "alpha" }
    try check(controller.composeKey == nil, "roster refresh does not resume the prior draft while preview remains")
    _ = try await counts("remove-excluded")
    try await waitFor { !model.employees.contains { $0.id == "alpha" } }
    try checkRestored(chief, text: chiefText, attachments: [chiefFile])
    _ = try await counts("restore-excluded")
    try await waitFor { model.employees.contains { $0.id == "alpha" } }
    try pick("시험 직원 A")
    try attemptPreviewEdits(staleRemoval: chiefRemoval)
    replyButton.performClick(nil)
    try checkRestored(key, text: reply, attachments: [replyFile])
    try checkContext()
    try await expectCounts(0, 0, 0, "selection and blocked edit attempts never send or upload")
    print("AT-PD-15 APPKIT PREVIEW modern_reply_and_chief protected roster_removal_and_modes restored sends=0 uploads=0")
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
    try checkRestored(direct, text: "늦게 거절된 직접 초안", attachments: [deniedFile])
    replyButton.performClick(nil)
    try checkRestored(key, text: reply, attachments: [replyFile])
    try pick("시험 직원 B")
    try attemptPreviewEdits(staleRemoval: replyRemoval)
    try dismiss()
    try checkRestored(key, text: reply, attachments: [replyFile])

    chiefButton.performClick(nil)
    try pick("시험 직원 B")
    try attemptPreviewEdits(staleRemoval: chiefRemoval)
    try dismiss()
    try checkRestored(chief, text: chiefText, attachments: [chiefFile])
    try checkContext()
    try check(controller.draft(for: direct).text == "늦게 거절된 직접 초안"
              && controller.draft(for: direct).attachments == [deniedFile],
              "unavailable direct draft remains bound to the original employee under a legacy connection")
    try await expectCounts(2, 2, 1, "legacy edit attempts add zero sends or uploads")
    print("AT-PD-15 APPKIT PREVIEW legacy_reply_and_chief protected direct_recipient preserved extra_sends=0 extra_uploads=0")
    print("AT-PD-14 APPKIT PASS isolated_recipient explicit_send revoke_before_upload rejection_restore no_fallback")
}
