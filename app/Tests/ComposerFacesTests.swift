import AppKit

@MainActor func composerFacesNetwork(_ args: [String]) async throws {
    let store = try LocalStore(directory: URL(fileURLWithPath: args[2]), historyMode: true)
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let view = ConversationView(controller: controller)
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 900, height: 660),
                          styleMask: [.titled], backing: .buffered, defer: false)
    window.contentView = view
    window.makeKeyAndOrderFront(nil)
    defer { window.orderOut(nil); client.stop() }
    try client.pair(address: args[3], code: args[4], device: "fixture")
    try await waitFor { controller.canSend }
    let directoryLoader = args.contains("--directory-loader")
    let expectedFaces = directoryLoader ? 2 : 6
    let people = controller.model.employees
    try check(people.count == expectedFaces, "fixture employee count")
    let ids = people.map(\.id)
    await controller.roomCommand("room_save", title: "시험 방", members: ids, lead: "beta")
    try await waitFor { controller.model.groups.count == 1 }
    let room = controller.model.groups.values.first!.id
    let faces = try homeRequire(homeDescendants(view, ComposerFaces.self).first, "composer face row")
    func click(_ name: String) async throws {
        view.layoutSubtreeIfNeeded()
        let button = try homeRequire(faces.buttons.first { $0.name == name }, "visible button " + name)
        let point = button.convert(CGPoint(x: button.bounds.midX, y: button.bounds.midY), to: nil)
        try check(view.hitTest(view.superview!.convert(point, from: nil)) === button, "actual button hit at center")
        func mouse(_ type: NSEvent.EventType) -> NSEvent {
            NSEvent.mouseEvent(with: type, location: point, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime,
                               windowNumber: window.windowNumber, context: nil, eventNumber: 1, clickCount: 1, pressure: 1)!
        }
        NSApp.postEvent(mouse(.leftMouseDown), atStart: false)
        NSApp.postEvent(mouse(.leftMouseUp), atStart: false)
        await pause(0.12)
        view.refresh()
    }
    func photos(_ mode: String) async throws {
        try await waitFor { faces.buttons.count == expectedFaces && faces.buttons.allSatisfy { $0.imageView.avatar.image != nil } }
        view.layoutSubtreeIfNeeded()
        window.displayIfNeeded()
        for button in faces.buttons {
            let reference = try homeRequire(NSImage(contentsOf: store.directory.appendingPathComponent(button.name + ".png")), "reference")
            func pixel(_ image: NSImage) throws -> NSColor {
                let rep = try homeRequire(image.tiffRepresentation.flatMap(NSBitmapImageRep.init(data:)), "bitmap")
                return try homeRequire(rep.colorAt(x: 0, y: 0)?.usingColorSpace(.sRGB), "pixel")
            }
            let surface = button.imageView
            try check(!surface.isHiddenOrHasHiddenAncestor && surface.bounds.width == 24 && surface.visibleRect.contains(surface.bounds), "visible photo area " + mode + " " + button.name)
            let rendered = try homeRequire(surface.bitmapImageRepForCachingDisplay(in: surface.bounds), "photo render")
            surface.cacheDisplay(in: surface.bounds, to: rendered)
            let center = try homeRequire(rendered.colorAt(x: rendered.pixelsWide / 2, y: rendered.pixelsHigh / 2)?.usingColorSpace(.sRGB), "rendered center")
            let actual = center.redComponent
            let expected = try pixel(reference).redComponent
            try check(abs(actual - expected) < 0.01, "wrong picture for " + button.name + " actual=\(actual) expected=\(expected)")
        }
        if let output = ProcessInfo.processInfo.environment["HEJO_COMPOSER_FACE_EVIDENCE"] {
            let row = try homeRequire(faces.bitmapImageRepForCachingDisplay(in: faces.bounds), "face row")
            faces.cacheDisplay(in: faces.bounds, to: row)
            let png = try homeRequire(row.representation(using: .png, properties: [:]), "row image")
            try png.write(to: URL(fileURLWithPath: output).appendingPathComponent(mode + ".png"))
        }
        print("\(expectedFaces) matching pictures", mode)
    }
    let marker = { homeDescendants(view, NSTextField.self).first { $0.identifier?.rawValue == "composer-recipient" && !$0.isHidden }?.stringValue }
    if directoryLoader {
        let employee = try homeRequire(people.first { $0.id == "beta" }, "fixture forwarder")
        let applyHistory = try homeRequire(client.onHistoryFrame, "production history consumer")
        var livePosts: [[String: Any]] = []
        client.onHistoryFrame = { frame in
            try applyHistory(frame)
            if frame["type"] as? String == "message" { livePosts.append(frame) }
        }
        view.chooseHome(); view.createThread()
        try await photos("home")
        controller.model.configureHome { $0.channel = room }
        view.chooseHome(); view.createThread()
        try await photos("pinned")

        func post(_ phase: String, replies: Bool) async throws {
            view.createThread()
            try await click(employee.name)
            try check(marker() == "@" + employee.name && controller.draft.picks == ["beta"],
                      "pinned face inserts the forwarder's mention")
            controller.setText("Fixture " + phase)
            let before = client.liveSequence
            view.send()
            let expected = before + (replies ? 2 : 1)
            do {
                try await waitFor { client.liveSequence >= expected && !controller.sending }
            } catch {
                throw TestFailure.assertion("directory composer \(phase): expected sequence \(expected), got \(client.liveSequence), sending=\(controller.sending), status=\(client.status)")
            }
            let owner = try homeRequire(livePosts.first { $0["text"] as? String == "@" + employee.name + " Fixture " + phase },
                                        "app received the stored owner message")
            let responses = livePosts.filter {
                $0["thread"] as? String == owner["thread"] as? String && $0["role"] as? String == "employee"
            }
            try check(owner["room"] as? String == room && responses.count == (replies ? 1 : 0),
                      "app received the expected room and thread outcome")
            if replies {
                try check(responses[0]["employee"] as? String == "beta" &&
                          responses[0]["text"] as? String == "Fixture employee reply",
                          "app received the selected employee's reply")
            } else {
                try await waitFor {
                    view.notice.stringValue == "글은 저장됐지만 연결되지 않은 직원에게는 전달하지 못했어요."
                }
                view.layoutSubtreeIfNeeded()
                try check(view.notice.frame.height > 0 && !view.notice.isHiddenOrHasHiddenAncestor &&
                          controller.currentFailures.isEmpty && controller.draft.isEmpty,
                          "the visible saved-but-undelivered notice has no retry draft")
            }
            try Data().write(to: store.directory.appendingPathComponent(phase + ".observed"))
            print("DIRECTORY_COMPOSER " + phase)
        }

        try await post("connected", replies: true)
        try await waitFor { FileManager.default.fileExists(atPath: store.directory.appendingPathComponent("offline.ready").path) }
        try await post("offline", replies: false)
        try await waitFor(25) { FileManager.default.fileExists(atPath: store.directory.appendingPathComponent("restored.ready").path) }
        try await post("restored", replies: true)
        return
    }
    view.chooseEmployee(room)
    try await photos("group")
    try await click("직원 B")
    try check(controller.draft.text.contains("@직원 B"), "group click inserts mention")
    view.chooseHome(); view.createThread()
    try await photos("home")
    controller.model.configureHome { $0.channel = room }
    view.chooseHome(); view.createThread()
    try await photos("pinned")
    let roster = try JSONSerialization.jsonObject(with: JSONEncoder().encode(people)) as! [[String: Any]]
    func applyRoster(_ rows: [[String: Any]]) {
        controller.receive(["type": "roster", "employees": rows])
        view.refresh()
    }
    applyRoster(roster.filter { $0["id"] as? String == "alpha" })
    print("pinned visible buttons with one active:", faces.buttons.count)
    let onlyActive = faces.buttons.count == 1
    applyRoster(roster)
    try await photos("late roster")
    var withoutPhoto = roster
    let beta = try homeRequire(withoutPhoto.firstIndex { $0["id"] as? String == "beta" }, "fixture employee")
    withoutPhoto[beta]["avatar"] = NSNull()
    applyRoster(withoutPhoto)
    try await click("직원 B")
    try check(faces.buttons.first { $0.name == "직원 B" }?.imageView.avatar.image == nil &&
              controller.draft.picks == ["beta"], "employee without photo can be selected")
    try await click("직원 B")
    applyRoster(roster)
    let epoch = client.connectionEpoch
    client.resume()
    try await waitFor { client.connectionEpoch != epoch && controller.canSend }
    try await photos("reconnected pinned")
    controller.model.configureHome { $0.channel = nil }
    view.chooseHome(); view.createThread()
    try await photos("reconnected home")
    try await click("직원 B")
    print("click selected:", controller.draft.picks == ["beta"], "inline marker:", marker() ?? "absent")
    try check(onlyActive && marker() == "@직원 B" && window.firstResponder === view.editor.editor, "active rows and inline recipient after mouse click")
    let keepFile = store.directory.appendingPathComponent("fixture.txt")
    try Data("fixture".utf8).write(to: keepFile)
    controller.setText("직접 쓴 @B 본문")
    controller.addAttachments([keepFile])
    try await click("직원 A")
    try check(marker() == "@직원 A" && controller.draft.picks == ["alpha"], "replace only the automatic mention")
    try await click("직원 A")
    try check(controller.draft.picks.isEmpty && marker() == nil && window.firstResponder === view.editor.editor &&
              controller.draft.text == "직접 쓴 @B 본문" && controller.draft.attachments == [keepFile],
              "release preserves manual text, file and focus")
    controller.removeAttachment(keepFile)
    controller.setText("")
    for pinned in [false, true] {
        controller.model.configureHome { $0.channel = pinned ? room : nil }
        view.chooseHome(); view.createThread()
        for text in pinned ? ["질문", "@직원 A 질문", "@직원 B 질문", "@B 질문"] : ["질문", "face @B"] {
            view.createThread(); try await click("직원 A")
            controller.setText(text); view.refresh()
            if pinned && text.hasPrefix("@") { try check(marker() == nil && faces.ring, "manual mention keeps picked ring") }
            let count = client.liveSequence
            view.send()
            try await waitFor { client.liveSequence == count + 2 }
        }
        view.createThread(); try await click("직원 A")
        let count = client.liveSequence
        await controller.sendCurrent(homeNew: true)
        try check(controller.draft.picks == ["alpha"] && client.liveSequence == count, "empty Return preserves pick")
        controller.setText("재선택")
        applyRoster(roster.filter { $0["id"] as? String != "alpha" })
        await controller.sendCurrent(homeNew: true)
        try check(controller.draft.text == "재선택" && controller.draft.picks == ["alpha"], "lost recipient preserves draft")
        try await click("직원 B")
        view.send()
        try await waitFor { client.liveSequence == count + 2 }
        applyRoster(roster)
        view.createThread(); try await click("직원 A")
        controller.addAttachments([keepFile]); view.send()
        try await waitFor { client.liveSequence == count + 4 }
    }
    view.createThread()
    try await click("직원 A")
    controller.setText("복구")
    view.send()
    try await waitFor { controller.currentFailures.count == 1 }
    let failure = controller.currentFailures[0]
    controller.restoreFailure(failure.id)
    try check(controller.draft.text == "복구" && marker() == "@직원 A", "restore user text separately from pinned prefix")
    try await click("직원 B")
    try check(controller.draft.text == "복구" && marker() == "@직원 B", "retarget restored draft")

    for scenario in ["local", "gate"] {
        applyRoster(roster)
        view.createThread()
        if controller.draft.picks != ["alpha"] { try await click("직원 A") }
        let file = store.directory.appendingPathComponent(scenario + ".txt")
        try Data("fixture".utf8).write(to: file)
        controller.setText(scenario)
        controller.addAttachments([file])
        view.send()
        let waiting = store.directory.appendingPathComponent(scenario + ".waiting")
        try await waitFor { FileManager.default.fileExists(atPath: waiting.path) }
        if scenario == "local" {
            applyRoster(roster.filter { $0["id"] as? String != "alpha" })
        }
        try Data().write(to: store.directory.appendingPathComponent(scenario + ".release"))
        try await waitFor { controller.currentFailures.count == 1 }
        let failed = controller.currentFailures[0]
        let expectedReason = scenario == "local" ? "선택한 에이전트가 방에 없어요. 다시 선택해 주세요." : "에이전트 명부를 확인해 주세요."
        try check(failed.reason == expectedReason, "rejected by the intended membership check")
        controller.restoreFailure(failed.id)
        try check(controller.draft.text == scenario && controller.draft.attachments == [file] &&
                  controller.draft.picks == ["alpha"], "restore delayed upload draft and attachment")
        try await click("직원 B")
        try check(marker() == "@직원 B" && controller.draft.text == scenario &&
                  controller.draft.attachments == [file], "retarget delayed upload draft")
        controller.removeAttachment(file)
    }

}
