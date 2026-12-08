import AppKit

/// AT-PD-03A drives the actual composer buttons, drafts, uploads and WebSocket sends.
@MainActor func projectComposerTests(_ args: [String]) async throws {
    let root = URL(fileURLWithPath: args[2]), address = args[3]
    let output = URL(fileURLWithPath: args[4])
    let data = try Data(contentsOf: root.appendingPathComponent("fixture.json"))
    let ids = try homeRequire(try JSONSerialization.jsonObject(with: data) as? [String: String], "fixture IDs")
    let room = try homeRequire(ids["room"], "room"), other = try homeRequire(ids["other"], "other room")
    let first = ConversationKey(employee: room, thread: try homeRequire(ids["a"], "first thread"))
    let second = ConversationKey(employee: room, thread: try homeRequire(ids["b"], "second thread"))
    let client = GateClient(store: try LocalStore(directory: root.appendingPathComponent("app")), credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: root.appendingPathComponent("clipboard"))
    view.projectWindow = ids["entry"] == "1"
    view.reduceMotion = { true }
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 620),
                          styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.contentView = view
    window.orderFrontRegardless()
    defer { window.orderOut(nil); client.stop(); model.memberState.disconnect() }

    try client.pair(address: address, code: "test_code-12", device: "project composer fixture")
    try await waitFor { controller.canSend && model.groups.count == 2 }
    if ids["entry"] != "1" { try await seedProjectLayout(model, room: room, more: [other]) }
    try check(model.employees.map(\.id) == ["alpha", "beta", "default"], "default is last in roster")

    func metric(_ step: String = "counts") async throws -> [String: Int] {
        let url = try homeRequire(URL(string: "http://" + address + "/fixture/" + step), "checkpoint URL")
        let (data, _) = try await URLSession.shared.data(from: url)
        return try homeRequire(JSONSerialization.jsonObject(with: data) as? [String: Int], "checkpoint counts")
    }
    func button(_ name: String) throws -> ComposerButton {
        try homeRequire(view.subviews.compactMap { $0 as? ComposerButton }.first { $0.title == name }, name)
    }
    func type(_ words: String) {
        let editor = view.editor.editor
        editor.insertText(words, replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
    }
    func attachment(_ name: String, text: String) throws -> URL {
        let url = root.appendingPathComponent(name)
        try Data(text.utf8).write(to: url)
        controller.addAttachments([url])
        return url
    }
    func select(_ key: ConversationKey) throws {
        let row = try homeRequire(view.roomThreadList.rows.firstIndex { $0.key == key }, "project thread row")
        view.roomThreadList.table.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
        try check(model.selected == key && view.history.contents.map(\.id) == [key.thread], "selected thread body follows row")
    }
    func bodyIs(_ key: ConversationKey) -> Bool {
        model.selected == key && view.history.contents.map(\.id) == [key.thread]
            && view.roomThreadList.rows.firstIndex(where: { $0.key == key }) == view.roomThreadList.table.selectedRow
    }

    func capture(_ name: String) throws {
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "native screenshot")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        let source = NSImage(size: view.bounds.size)
        source.addRepresentation(bitmap)
        let flattened = NSImage(size: view.bounds.size, flipped: false) { rect in
            NSColor.white.setFill(); rect.fill()
            source.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1)
            return true
        }
        let tiff = try homeRequire(flattened.tiffRepresentation, "native TIFF")
        let png = try homeRequire(NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]), "native PNG")
        try png.write(to: output.appendingPathComponent(name))
    }

    if ids["entry"] == "1" {
        view.refresh()
        let before = try await metric()
        try check(model.isHome && view.roomThreadList.rows.isEmpty && before == ["sends":0,"uploads":0], "connected home opens without writes")
        try check(view.sendTarget == nil, "no implicit project for a home request")
        type("첫 화면 실장 요청")
        view.send()
        let unopened = try await metric()
        try check(unopened == before, "no fallback send")

        if ids["legacy"] == "1" {
            try check(view.sendTarget == nil && view.notice.stringValue.contains("업데이트"), "legacy home refuses unsupported request")
            view.send()
            await pause(0.15)
        } else {
            try await seedProjectLayout(model, room: room)
            view.chooseEmployee(room)
            try check(view.sendTarget == controller.projectRequestDraftKey && view.editor.editor.string == "첫 화면 실장 요청", "explicit project keeps chief draft")
            try button("보내기").performClick(nil)
            try await waitFor { model.messages.values.contains { $0.text == "첫 화면 실장 요청" } }
        }
        return
    }
    view.chooseEmployee(room)
    let chief = try button("비서실장 요청"), reply = try button("답글"), send = try button("보내기")
    if ids["legacy"] == "1" {
        try check(chief.chosen && !client.supportsProjectChiefRequest && view.sendTarget == nil
                  && view.notice.stringValue.contains("서버를 업데이트"), "legacy gate explains unsupported assignment")
        type("구판 실장 의뢰 초안")
        let file = try attachment("legacy.txt", text: "never uploaded")
        view.editor.editor.onSubmit?()
        await pause(0.15)
        let counts = try await metric()
        try check(counts == ["sends": 0, "uploads": 0] && controller.draft.text == "구판 실장 의뢰 초안"
                  && controller.draft.attachments == [file], "legacy gate preserves draft and never falls back to DM")
        print("PROJECT_COMPOSER_LEGACY_PASS sends=0 uploads=0")
        return
    }
    try check(chief.chosen && !reply.isEnabled && view.sendTarget?.employee == "default"
              && view.history.contents.map(\.id) == ["line:room-thread-empty"], "room entry defaults to chief")
    type("@비서실장 요청 원문")
    let chiefFile = try attachment("chief.txt", text: "chief")
    view.chooseEmployee(other)
    try check(chief.chosen && controller.draft.text == "@비서실장 요청 원문" && controller.draft.attachments == [chiefFile],
              "the workspace's chief draft stays its own across project rooms")
    view.chooseEmployee(room)

    try select(first)
    try check(reply.chosen && view.sendTarget == first && controller.draft.isEmpty,
              "choosing a real thread selects a separate reply draft")
    type("첫 답글 초안")
    let replyFile = try attachment("reply.txt", text: "reply")
    try select(second)
    type("둘째 답글 초안")
    let secondFile = try attachment("second.txt", text: "second")
    chief.performClick(nil)
    try check(chief.chosen && bodyIs(second) && controller.draft.text == "@비서실장 요청 원문"
              && controller.draft.attachments == [chiefFile], "chief mode retains selected body and restores its own draft")
    reply.performClick(nil)
    try check(reply.chosen && bodyIs(second) && controller.draft.text == "둘째 답글 초안"
              && controller.draft.attachments == [secondFile], "reply mode restores current thread without borrowing attachments")
    try select(first)
    try check(controller.draft.text == "첫 답글 초안" && controller.draft.attachments == [replyFile], "another thread keeps its own draft")
    chief.performClick(nil)
    let before = try await metric()
    try check(before == ["sends": 0, "uploads": 0], "mode switches never send or upload")

    window.setContentSize(NSSize(width: PetLayout.minimumChatSize.width, height: PetLayout.minimumChatSize.height))
    view.layoutSubtreeIfNeeded()
    let controls = [chief.frame, reply.frame, send.frame, view.editor.frame]
    try check(controls.allSatisfy { $0.width > 0 && $0.height > 0 && view.bounds.contains($0) }
              && reply.frame.maxX <= chief.frame.minX && view.editor.frame.maxX <= send.frame.minX
              && bodyIs(first), "minimum window shows nonoverlapping mode, editor and send controls without replacing the body")
    reply.performClick(nil)
    try check(reply.chosen && view.editor.editor.isEditable && bodyIs(first), "reply remains usable at minimum size")
    chief.performClick(nil)
    try check(chief.chosen && send.isEnabled && controller.draft.attachments == [chiefFile],
              "chief selection and send remain usable at minimum size")
    try capture("minimum-chief.png")

    send.performClick(nil)
    try await waitFor { model.messages.values.contains { $0.role == "owner" && $0.text == "@비서실장 요청 원문" } }
    try check(bodyIs(first) && chief.chosen && controller.draft.isEmpty,
              "chief send keeps the selected project and thread")
    window.setContentSize(NSSize(width: 900, height: 620))
    view.layoutSubtreeIfNeeded()
    try capture("project-chief.png")
    reply.performClick(nil)
    try check(controller.draft.text == "첫 답글 초안" && controller.draft.attachments == [replyFile], "chief send leaves reply intact")
    send.performClick(nil)
    try await waitFor { model.timeline(first).contains { $0.text == "첫 답글 초안" } }
    try check(bodyIs(first) && controller.draft.isEmpty && controller.draft(for: second).attachments == [secondFile],
              "reply send keeps the other thread's draft")

    chief.performClick(nil)
    type("실장 실패 시험")
    let retryFile = try attachment("retry.txt", text: "retry")
    send.performClick(nil)
    try await waitFor { controller.sending && controller.draft.isEmpty }
    reply.performClick(nil)
    type("실패 응답을 기다리는 답글")
    let deadline = Date().addingTimeInterval(5)
    var started = try await metric()
    while started["sends"] != 3 && Date() < deadline { await pause(0.05); started = try await metric() }
    try check(started["sends"] == 3, "failed request reached socket")
    _ = try await metric("reject")
    try await waitFor { controller.failures.count == 1 }
    try check(bodyIs(first) && reply.chosen && controller.draft.text == "실패 응답을 기다리는 답글",
              "a late request failure leaves the reply body and editing state intact")
    let restore = try homeRequire(homeDescendants(view.failureBar, FileChip.self).first { $0.title == "되살리기" }, "restore failed chief request")
    restore.performClick(nil)
    try check(chief.chosen && bodyIs(first) && controller.draft.text == "실장 실패 시험"
              && controller.draft.attachments == [retryFile], "restore returns to chief without selecting a DM")
    let restored = try await metric()
    try check(restored["sends"] == 3, "restoring does not retry")
    send.performClick(nil)
    try await waitFor { model.messages.values.contains { $0.text == "실장 실패 시험" } && controller.failures.isEmpty }
    try check(bodyIs(first) && chief.chosen && controller.draft.isEmpty, "explicit retry stays in the project body")
    reply.performClick(nil)
    try check(controller.draft.text == "실패 응답을 기다리는 답글", "reply survives request repair")

    _ = try await metric("no-chief")
    try await waitFor { !controller.projectChiefAvailable }
    chief.performClick(nil)
    type("기본 프로필 부재 초안")
    let missing = try attachment("missing.txt", text: "never uploaded")
    try check(!send.isEnabled && view.sendTarget == nil && view.notice.stringValue.contains("기본 프로필"),
              "missing default has an explanation, with send disabled")
    view.editor.editor.onSubmit?()
    await pause(0.15)
    let blocked = try await metric()
    try check(blocked == ["sends": 4, "uploads": 4] && bodyIs(first)
              && controller.draft.text == "기본 프로필 부재 초안" && controller.draft.attachments == [missing],
              "keyboard submission with missing default does not fall back or consume draft and attachment")

    view.roomThreadList.newThread.performClick(nil)
    try check(view.sendTarget?.employee == room && controller.draft.isEmpty,
              "new thread button keeps the explicit room-writing path")
    type("방의 새 글")
    send.performClick(nil)
    try await waitFor { model.messages.values.contains { $0.key.employee == room && $0.text == "방의 새 글" } }
    chief.performClick(nil)
    try check(controller.draft.text == "기본 프로필 부재 초안" && controller.draft.attachments == [missing],
              "explicit room writing never uses the blocked request draft")
    print("AT-PD-03A APPKIT PASS body_and_drafts=preserved mode_only=0 missing_default=0")
}
