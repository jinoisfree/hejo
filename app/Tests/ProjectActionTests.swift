import AppKit

/// AT-PD-03C with the real gate journal and a real member state on loopback.
@MainActor func projectActionTests(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2]), hub = HubClient(address: args[3]), gate = args[4]
    let output = URL(fileURLWithPath: args[5])
    let bytes = try Data(contentsOf: directory.appendingPathComponent("fixture.json"))
    let fixture = try homeRequire(JSONSerialization.jsonObject(with: bytes) as? [String: String], "action fixture")
    func id(_ name: String) throws -> String { try homeRequire(fixture[name], name) }
    let room = try id("room"), credential = try id("first"), account = try id("name")
    let draftA = try id("draft_a"), draftB = try id("draft_b"), rejected = try id("reject_draft")
    let opinion = try id("opinion_draft"), closed = try id("close_draft"), open = try id("open_draft")
    let prior = try id("prior_draft"), mail = try id("mail_draft"), checklist = try id("check_draft")
    let dm = try id("dm_draft"), dmThread = try id("dm")

    func makeDevice(_ folder: String, token: String) async throws -> (ConversationController, ConversationView) {
        let store = try LocalStore(directory: directory.appendingPathComponent(folder))
        let client = GateClient(store: store, credentials: MemoryCredentials())
        let controller = try testConversation(client: client)
        let view = ConversationView(controller: controller, clipboardArea: store.directory.appendingPathComponent("clipboard"))
        view.reduceMotion = { true }
        try await client.adopt(address: gate, device: "fixture app", token: token, memberScope: hub.address + "/" + account)
        let memberState = controller.model.memberState
        try memberState.join(member: account, hub: hub.address, legacy: [:])
        memberState.configure(hub: hub, token: token)
        try await waitFor { controller.canSend && controller.model.projectRoomAllowed(room) }
        try check(client.supportsProjectReply, "new gate negotiated project reply targeting")
        return (controller, view)
    }

    let (controller, view) = try await makeDevice("first", token: credential)
    defer { controller.model.memberState.disconnect(); controller.client.stop() }
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 620),
                          styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.contentView = view
    window.orderFrontRegardless()
    defer { window.orderOut(nil) }

    func counts() async throws -> [String: Int] {
        try homeRequire(try await hub.send(hub.request("GET", "/fixture/counts")) as? [String: Int], "gate observations")
    }
    func select(_ name: String, in view: ConversationView, employee: String? = nil) throws -> ConversationKey {
        let destination = employee ?? room
        let key = ConversationKey(employee: destination, thread: try id(name))
        view.chooseEmployee(destination)
        view.chooseThread(key)
        view.layoutSubtreeIfNeeded()
        try check(view.history.contents.contains { $0.id == key.thread }, "selected thread materializes")
        return key
    }
    func place(_ key: ConversationKey, in view: ConversationView) throws -> NativeThreadCard.Layout {
        view.layoutSubtreeIfNeeded()
        return try homeRequire(view.history.layouts.first { $0.content.id == key.thread }, "native thread layout")
    }
    func controls(_ label: String, in view: ConversationView) throws -> [FileChip] {
        view.layoutSubtreeIfNeeded()
        _ = view.threadTable.view(atColumn: 0, row: 0, makeIfNecessary: true)
        view.history.layoutSubtreeIfNeeded()
        let container = try homeRequire(homeDescendants(view.history, MessageAccessory.self).first {
            $0.accessibilityIdentifier() == label + ":project-actions"
        }, "materialized action row")
        container.layoutSubtreeIfNeeded()
        let column = try homeRequire(container.content as? NSStackView, "grouped action buttons")
        let buttons = column.arrangedSubviews.compactMap { $0 as? NSStackView }
            .flatMap { $0.arrangedSubviews.compactMap { $0 as? FileChip } }
        try check(buttons.map(\.title) == ["승인", "거절", "의견", "종결"]
                  && buttons.map { $0.accessibilityLabel() ?? "" } == buttons.map(\.title),
                  "four buttons appear in order with their accessibility labels")
        try check(buttons.allSatisfy { container.bounds.contains($0.convert($0.bounds, to: container)) },
                  "all native button frames fit inside the row")
        return buttons
    }
    func post(_ name: String, in layout: NativeThreadCard.Layout) throws -> (NativeThreadCard.Post, NSRect) {
        for item in layout.placed {
            if case let .post(post) = item.piece, post.id == name { return (post, item.frame) }
        }
        throw TestFailure.assertion("missing post part")
    }
    func type(_ text: String, in view: ConversationView) {
        let editor = view.editor.editor
        editor.insertText(text, replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
    }
    func showApprovalActions(_ key: ConversationKey) async throws {
        let identifier = draftA + ":project-actions"
        view.history.scrollTo(key.thread, message: identifier)
        try await waitFor {
            guard let row = view.history.frame(for: key.thread, message: identifier) else { return false }
            let viewport = view.history.contentView.bounds
            return row.minY >= viewport.minY && row.maxY <= viewport.maxY
        }
    }
    func capture(_ name: String) throws {
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        view.layoutSubtreeIfNeeded()
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "capture")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        let source = NSImage(size: view.bounds.size); source.addRepresentation(bitmap)
        let flat = NSImage(size: view.bounds.size, flipped: false) { rect in
            NSColor.white.setFill(); rect.fill()
            source.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1)
            return true
        }
        let tiff = try homeRequire(flat.tiffRepresentation, "capture TIFF")
        let png = try homeRequire(NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]), "PNG")
        try png.write(to: output.appendingPathComponent(name))
    }

    let approvalThread = try select("approve", in: view)
    var approvalLayout = try place(approvalThread, in: view)
    let detailID = draftA + ":detail"
    let detail = try post(detailID, in: approvalLayout).0
    if detail.foldTitle == "더 보기" {
        detail.fold()
        approvalLayout = try place(approvalThread, in: view)
    }
    let (fullDetail, detailFrame) = try post(detailID, in: approvalLayout)
    let actions = try homeRequire(approvalLayout.anchors[draftA + ":project-actions"], "action frame")
    try check(fullDetail.text.string.contains("초안 전문 마지막") && detailFrame.maxY < actions.minY,
              "actions are a sibling below the complete last section of the long post")
    try check(controller.model.pendingProjectDraft(draftA) != nil && controller.model.pendingProjectDraft(draftB) != nil,
              "both pending drafts have their own action row")
    try await showApprovalActions(approvalThread)
    _ = try controls(draftA, in: view)
    try capture("project-actions.png")

    window.setContentSize(NSSize(width: PetLayout.minimumChatSize.width, height: 430))
    approvalLayout = try place(approvalThread, in: view)
    let narrowActions = try homeRequire(approvalLayout.anchors[draftA + ":project-actions"], "narrow action frame")
    try check(narrowActions.height > actions.height, "minimum width lays out two rows instead of clipping")
    try await showApprovalActions(approvalThread)
    _ = try controls(draftA, in: view)
    try capture("minimum-actions.png")

    let approve = try controls(draftA, in: view)[0]
    try check(approve.isEnabled, "approve is enabled on the supported gate")
    approve.performClick(nil)
    try await waitFor { controller.model.timeline(approvalThread).contains { $0.answerTo == draftA } }
    try check(controller.model.pendingProjectDraft(draftA) == nil && controller.model.pendingProjectDraft(draftB) != nil,
              "approval answers only the selected request")
    window.setContentSize(NSSize(width: 900, height: 620))
    let rejectionThread = try select("reject", in: view)
    try controls(rejected, in: view)[1].performClick(nil)
    try await waitFor { controller.model.timeline(rejectionThread).contains { $0.answerTo == rejected } }

    let opinionThread = try select("opinion", in: view)
    let beforeOpinion = try await counts()
    try controls(opinion, in: view)[2].performClick(nil)
    try check(controller.draft.answerTo == opinion && view.sendTarget == opinionThread && view.replyMode,
              "opinion enters the existing reply editor on the selected draft")
    type("취소할 의견", in: view)
    let escape = try homeRequire(NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: [], timestamp: 0,
                                                 windowNumber: window.windowNumber, context: nil,
                                                 characters: "\u{1b}", charactersIgnoringModifiers: "\u{1b}",
                                                 isARepeat: false, keyCode: 53), "escape key")
    try check(view.handleWorkspaceKey(escape) && controller.draft.answerTo == nil, "Escape cancels the opinion target")
    let afterCancel = try await counts()
    try check(afterCancel == beforeOpinion && controller.model.pendingProjectDraft(opinion) != nil, "opinion and cancel send zero frames")
    try controls(opinion, in: view)[2].performClick(nil)
    type("검토 의견", in: view)
    view.send()
    try await waitFor { controller.model.timeline(opinionThread).contains { $0.answerTo == opinion && $0.text == "검토 의견" } }

    let closeThread = try select("close", in: view)
    let beforeClose = try await counts()
    try controls(closed, in: view)[3].performClick(nil)
    try check(controller.model.confirmed(closed) && controller.model.pendingProjectDraft(closed) == nil
              && controller.model.pendingProjectDraft(open) != nil && controller.model.selected == closeThread
              && controller.model.assessment(closeThread).pending?.id == open,
              "close clears this request alone and keeps the thread")
    let afterClose = try await counts()
    try check(afterClose == beforeClose && controller.model.messages[closed]?.replyState == "asked",
              "close writes member state without a workflow callback or message")
    type("종결 뒤 일반 답글", in: view)
    view.send()
    try await waitFor { controller.model.timeline(closeThread).contains { $0.text == "종결 뒤 일반 답글" && $0.answerTo == nil } }
    let afterReply = try place(closeThread, in: view)
    try check(controller.model.pendingProjectDraft(open) != nil && afterReply.anchors[open + ":project-actions"] != nil,
              "ordinary project reply leaves the other request and its buttons actionable")
    await controller.model.memberState.sync()
    controller.client.stop()
    let (reopened, second) = try await makeDevice("second", token: id("second"))
    defer { reopened.client.stop(); reopened.model.memberState.disconnect() }
    window.contentView = second
    try await waitFor { reopened.model.confirmed(closed) }
    _ = try select("close", in: second)
    try check(reopened.model.pendingProjectDraft(closed) == nil && reopened.model.pendingProjectDraft(open) != nil
              && reopened.model.timeline(closeThread).contains { $0.id == closed && $0.replyState == "asked" }
              && reopened.model.confirmed(prior) && reopened.model.pendingProjectDraft(prior) == nil,
              "separate device replay has the same close and existing confirmation")
    try check(reopened.model.timeline(closeThread).contains { $0.text == "종결 뒤 일반 답글" && $0.answerTo == nil },
              "ordinary reply is present after reconnect")
    let remainingApproval = try controls(open, in: second)[0]
    try check(remainingApproval.isEnabled, "remaining approval is actionable after reconnect")
    remainingApproval.performClick(nil)
    try await waitFor { reopened.model.timeline(closeThread).contains { $0.answerTo == open && $0.text == "승인" } }
    try check(reopened.model.pendingProjectDraft(open) == nil && reopened.model.confirmed(closed),
              "selecting the remaining request addresses that request alone")

    let mailThread = try select("mail", in: second)
    let workflowButtons = homeDescendants(second.history, FileChip.self).filter { ["메모", "메모+노션", "확인"].contains($0.title) }
    try check(workflowButtons.map(\.title) == ["메모", "메모+노션", "확인"]
              && reopened.model.pendingProjectDraft(mail) == nil, "issued mail buttons are unchanged")
    let confirm = try homeRequire(workflowButtons.first { $0.title == "확인" }, "issued confirmation")
    try check(confirm.isEnabled, "an issued mail confirmation keeps its action")
    confirm.performClick(nil)
    let deadline = Date().addingTimeInterval(5)
    var observed = try await counts()
    while observed["clicks"] != 1 && Date() < deadline {
        await pause(0.025)
        observed = try await counts()
    }
    try check(observed["clicks"] == 1, "issued confirmation reaches its existing callback")
    type("업무 메일 일반 답글", in: second)
    second.send()
    try await waitFor { reopened.model.timeline(mailThread).contains { $0.text == "업무 메일 일반 답글" && $0.answerTo == nil } }
    try check(!reopened.model.assessment(mailThread).buttons.contains(mail),
              "ordinary reply still answers an issued request under the existing workflow policy")
    _ = try select("check", in: second)
    try check(!homeDescendants(second.history, ReplyChecklistView.self).isEmpty
              && reopened.model.pendingProjectDraft(checklist) == nil, "issued checklist is unchanged")
    let direct = try select("dm", in: second, employee: "alpha")
    let directLayout = try place(direct, in: second)
    try check(direct.thread == dmThread && directLayout.anchors[dm + ":buttons"] != nil
              && directLayout.anchors[dm + ":project-actions"] == nil, "ordinary DM keeps the legacy confirm row")
    type("기존 DM 답글", in: second)
    second.send()
    try await waitFor { reopened.model.timeline(direct).contains { $0.text == "기존 DM 답글" && $0.answerTo == nil } }
    try check(!reopened.model.assessment(direct).buttons.contains(dm), "ordinary DM reply keeps its legacy assessment")
    print("AT-PD-03C APPKIT PASS scoped_decisions_opinion_replay_body_order ordinary_reply_keeps_request")
}
