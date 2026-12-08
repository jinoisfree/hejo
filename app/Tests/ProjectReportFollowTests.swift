import AppKit

@MainActor func projectReportFollowTests(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2])
    let address = args[3]
    let ids = try homeRequire(JSONSerialization.jsonObject(with: Data(contentsOf: directory.appendingPathComponent("fixture.json")))
                             as? [String: String], "fixture configuration")
    let scenario = try homeRequire(ids["scenario"], "scenario")
    let followup = ids["followup"]
    func key(_ name: String) throws -> ConversationKey {
        try ConversationKey(employee: homeRequire(ids[name + "Room"], name + " room"),
                            thread: homeRequire(ids[name + "Thread"], name + " thread"))
    }
    let source = try key("source"), other = try key("other")
    var target = try key("target")
    var reportID = try homeRequire(ids["report"], "report ID")
    let barrierID = try homeRequire(ids["barrier"], "barrier ID")

    func makeWindow(_ name: String) async throws -> (GateClient, ConversationController, ConversationView, NSWindow) {
        let store = try LocalStore(directory: directory.appendingPathComponent(name))
        let client = GateClient(store: store, credentials: MemoryCredentials())
        let controller = try testConversation(client: client), model = controller.model
        let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"))
        view.projectWindow = true
        view.reduceMotion = { true }
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 620), styleMask: [.titled],
                              backing: .buffered, defer: false)
        window.contentView = view
        window.makeKeyAndOrderFront(nil)
        if let token = ids[name + "Token"] {
            try await client.adopt(address: address, device: name, token: token)
        } else { try client.pair(address: address, code: "test_code-12", device: name) }
        try await waitFor { controller.canSend && client.supportsProjectDirectDM && model.messages.count == 3 }
        try check(client.supportsProjectReportFollow == (scenario != "legacy"), "follow negotiated as expected")
        try check(client.supportsProjectFollowup == (followup != nil && followup != "legacy"), "reply negotiated as expected")
        try await seedProjectLayout(model, room: source.employee, more: [target.employee, other.employee])
        view.chooseEmployee(source.employee)
        view.chooseThread(source)
        return (client, controller, view, window)
    }
    @discardableResult func step(_ name: String) async throws -> [String: String] {
        let url = try homeRequire(URL(string: "http://" + (ids["control"] ?? address) + "/fixture/" + name),
                                  "fixture endpoint")
        let (data, response) = try await URLSession.shared.data(from: url)
        try check((response as? HTTPURLResponse)?.statusCode == 200, name + " succeeded")
        return (try? JSONSerialization.jsonObject(with: data)) as? [String: String] ?? [:]
    }
    func saveDraft(_ name: String, for key: ConversationKey, in controller: ConversationController) throws -> URL {
        let file = directory.appendingPathComponent(name + ".txt")
        try Data(name.utf8).write(to: file)
        controller.setText(name, for: key)
        controller.addAttachments([file], for: key)
        return file
    }
    func expectDraft(_ name: String, file: URL, for key: ConversationKey, in controller: ConversationController) throws {
        let draft = controller.draft(for: key)
        try check(draft.text == name && draft.attachments == [file], name + " preserved with original attachment")
    }

    let (client, controller, view, window) = try await makeWindow("origin")
    let model = controller.model
    defer { client.stop(); model.memberState.disconnect(); window.orderOut(nil) }
    let observer = scenario == "other-device" ? try await makeWindow("observer") : nil
    defer { observer?.0.stop(); observer?.1.model.memberState.disconnect(); observer?.3.orderOut(nil) }
    let observerRevision = observer?.1.model.navigationRevision
    let observerDraft = try observer.map { try saveDraft("관찰 창 초안", for: source, in: $0.1) }
    let sourceFile = try saveDraft("출발 답글 초안", for: source, in: controller)
    let otherFile = try saveDraft("다른 채팅 초안", for: other, in: controller)
    let targetFile = ["new", "legacy"].contains(followup ?? "") ? nil
        : try saveDraft("도착 답글 초안", for: target, in: controller)
    view.layoutSubtreeIfNeeded()
    let chief = ids["chief"] == "1"
    if chief {
        let button = try homeRequire(view.subviews.compactMap { $0 as? ComposerButton }.first { $0.title == "비서실장 요청" }, "chief input")
        button.performClick(nil)
    } else {
        let portrait = try homeRequire(homeDescendants(view.projectStaff, NSButton.self).first {
            !$0.isHidden && $0.accessibilityLabel() == "시험 직원 B"
        }, "staff portrait")
        portrait.performClick(nil)
    }
    let inputKey = try homeRequire(controller.composeKey, "project input")
    try check(chief ? inputKey == controller.projectRequestDraftKey : controller.isProjectDirectDraft(inputKey),
              "project input is independently owned")
    let editor = view.editor.editor
    let requestText = chief ? "격리 실장 요청" : "격리 직접 요청"
    editor.insertText(requestText, replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
    view.send()
    try await waitFor { model.messages.values.contains { $0.role == "owner" && $0.text == requestText } }
    try check(model.selected == source && controller.composeKey == inputKey, "receipt alone keeps the source")
    if scenario == "offline-assignee" {
        // Inspect the chief's actual DM after its complete model response has arrived.
        try await waitFor { model.messages.values.contains { $0.text == "일반 직원 답변" } }
        let owner = try homeRequire(model.messages.values.first { $0.role == "owner" && $0.text == requestText }, "original request")
        view.chooseEmployee(owner.key.employee)
        view.chooseThread(owner.key)
        view.layoutSubtreeIfNeeded()
        let posts = view.history.contents.flatMap { $0.top + ($0.replies ?? []) }.compactMap { piece -> String? in
            if case .post(let post) = piece { return post.text.string }
            return nil
        }
        try check(posts.contains { $0.contains(requestText) }, "original request remains visible in chief DM")
        try check(posts.filter { $0.contains("offline") && $0.contains("배정하지 못") }.count == 1,
                  "chief DM shows the offline employee's assignment failure once")
        if let path = ids["capture"] {
            view.displayIfNeeded()
            let image = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "failure capture")
            view.cacheDisplay(in: view.bounds, to: image)
            try homeRequire(image.representation(using: .png, properties: [:]), "failure PNG")
                .write(to: URL(fileURLWithPath: path))
        }
        print("OFFLINE_ASSIGNMENT_APPKIT_PASS original_visible=1 failure_visible=1")
        return
    }
    try await step("ordinary")
    try await waitFor { model.messages.values.contains { $0.text == "일반 직원 답변" } }
    try check(model.selected == source && controller.composeKey == inputKey, "ordinary response does not follow")

    var staying = source
    if scenario == "manual" {
        view.chooseEmployee(other.employee); view.chooseThread(other)
        staying = other
    }
    if scenario == "hidden" { model.hide(target.employee) }
    if scenario == "new-request" {
        editor.insertText("새 격리 직접 요청", replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
        view.send()
        try await waitFor { model.messages.values.contains { $0.role == "owner" && $0.text == "새 격리 직접 요청" } }
    }
    let before = model.navigationRevision
    let beforeCompose = controller.composeKey
    if scenario == "replay" {
        let epoch = client.connectionEpoch
        client.stop()
        try await step("offline")
        client.resume()
        try await waitFor { client.connectionEpoch > epoch && client.replayComplete }
    }
    if scenario != "replay" {
        let result = try await step("report")
        if let generated = result["msg_id"] { reportID = generated }
        if followup == "new" {
            target = try ConversationKey(employee: target.employee, thread: homeRequire(result["thread_id"], "new thread"))
        }
    }
    if scenario == "deleted" {
        try await waitFor { model.messages[barrierID] != nil }
        try check(model.groups[target.employee] == nil && model.messages[reportID] == nil
                  && model.navigationRevision == before && model.selected == staying && controller.composeKey == beforeCompose,
                  "a deleted destination cannot move navigation")
    } else {
        try await waitFor { model.messages[reportID] != nil }
    }
    let follow = ["existing", "new", "other-device", "duplicate"].contains(scenario)
    if follow {
        try check(model.navigationRevision == before + 1 && model.selected == target
                  && controller.composeKey == target && view.sendTarget == target, "exact room and reply thread selected once")
        try await waitFor {
            guard let anchor = view.history.frame(for: target.thread, message: reportID),
                  let card = view.history.frame(for: target.thread) else { return false }
            return anchor != card && anchor.intersects(view.history.contentView.bounds)
        }
        if let path = ids["capture"] {
            view.layoutSubtreeIfNeeded()
            view.displayIfNeeded()
            let image = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "capture")
            view.cacheDisplay(in: view.bounds, to: image)
            try homeRequire(image.representation(using: .png, properties: [:]), "PNG")
                .write(to: URL(fileURLWithPath: path))
        }
    } else if scenario != "deleted" {
        try check(model.navigationRevision == before && model.selected == staying && controller.composeKey == beforeCompose,
                  "suppressed follow leaves selection and composer unchanged")
        view.chooseEmployee(target.employee); view.chooseThread(target)
        try check(model.selected == target && controller.model.timeline(target).contains { $0.id == reportID },
                  "report remains available by manual navigation")
    }
    if let observer, let observerDraft {
        try await waitFor { observer.1.model.messages[reportID] != nil }
        try check(observer.1.model.selected == source && observer.1.model.navigationRevision == observerRevision
                  && observer.1.composeKey == source, "observer device does not follow")
        try expectDraft("관찰 창 초안", file: observerDraft, for: source, in: observer.1)
        observer.2.chooseEmployee(target.employee); observer.2.chooseThread(target)
        try check(observer.1.model.selected == target, "observer can open the report by hand")
    }
    if scenario == "duplicate" {
        view.chooseEmployee(other.employee); view.chooseThread(other)
        let moved = model.navigationRevision
        try await step("duplicate")
        try await waitFor { model.messages[barrierID] != nil }
        try check(model.navigationRevision == moved && model.selected == other && controller.composeKey == other,
                  "a duplicate cannot reselect the report")
    }
    try expectDraft("출발 답글 초안", file: sourceFile, for: source, in: controller)
    try expectDraft("다른 채팅 초안", file: otherFile, for: other, in: controller)
    if scenario != "deleted", let targetFile { try expectDraft("도착 답글 초안", file: targetFile, for: target, in: controller) }
    let stored = try LocalStore(directory: client.store.directory)
    try check(!stored.records.contains { $0["project_report_for"] != nil || $0["project_assignment_for"] != nil || $0["project_assignee"] != nil || $0["project_assignment_id"] != nil }, "cache carries only ordinary room records")
    if scenario != "deleted" {
        try check(stored.records.contains { $0["msg_id"] as? String == reportID }, "ordinary report remains cached")
    }
    if let followup {
        if followup == "assigned" || followup == "existing" {
            window.setContentSize(PetLayout.minimumChatSize)
            view.layoutSubtreeIfNeeded()
            try check(view.sendTarget == target, "minimum window retains the report recipient")
        }
        func submit(_ text: String, in input: ConversationView) {
            let editor = input.editor.editor
            editor.insertText(text, replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
            let button = input.subviews.compactMap { $0 as? ComposerButton }.first { $0.symbol == "arrow.up" }
            button?.performClick(nil)
        }
        func waitForReply(_ text: String, in conversation: ConversationController) async throws {
            try await waitFor {
                conversation.model.timeline(target).contains { $0.role == "owner" && !$0.pending && $0.text == text }
            }
        }
        switch followup {
        case "assigned":
            submit("배정 직원 후속 답글", in: view)
            try await waitForReply("배정 직원 후속 답글", in: controller)
        case "manual-assigned":
            try check(controller.projectReportReply(in: target) == nil, "manual navigation keeps ordinary reply")
        case "existing", "new", "legacy":
            submit("후속 답글 하나", in: view)
            try await waitForReply("후속 답글 하나", in: controller)
            submit("후속 답글 둘", in: view)
            try await waitForReply("후속 답글 둘", in: controller)
            if followup == "existing", let observer {
                submit("두 번째 창 일반 답글", in: observer.2)
                try await waitForReply("두 번째 창 일반 답글", in: observer.1)
                submit("@시험 직원 A 명시 답글", in: view)
                try await waitForReply("@시험 직원 A 명시 답글", in: controller)
                view.chooseEmployee(other.employee); view.chooseThread(other)
                view.chooseEmployee(target.employee); view.chooseThread(target)
                submit("수동 이동 뒤 일반 답글", in: view)
                try await waitForReply("수동 이동 뒤 일반 답글", in: controller)
            }
        case "revoked", "deleted":
            try await step("refuse")
            if followup == "deleted" { try await waitFor { model.messages[reportID] == nil } }
            submit("되살릴 보고 답글", in: view)
            try await waitFor { controller.failures.count == 1 }
            let failure = try homeRequire(controller.failures.first, "follow-up failure")
            try check(failure.draft.projectFollowupFor == reportID && failure.draft.text == "되살릴 보고 답글"
                      && failure.draft.attachments == (targetFile.map { [$0] } ?? [])
                      && model.timeline(target).allSatisfy { $0.text != "되살릴 보고 답글" },
                      "rejected report reply keeps its text, file and destination")
            controller.restoreFailure(failure.id)
            try check(controller.draft(for: target).text == "되살릴 보고 답글"
                      && controller.draft(for: target).projectFollowupFor == reportID
                      && controller.draft(for: target).attachments == (targetFile.map { [$0] } ?? []),
                      "restore preserves a scoped draft without resending")
        default:
            try check(false, "unknown reply scenario")
        }
        print("PROJECT_FOLLOWUP_APPKIT_PASS \(followup)")
    }
    print("PROJECT_REPORT_FOLLOW_APPKIT_PASS \(scenario) origin_follow=\(follow ? 1 : 0) drafts=preserved")
}
