import AppKit

@MainActor private struct DrawerLayoutFixture {
    let window: NSWindow
    let drawer: TodoDrawerView
    let scroll: NSScrollView
    let list: NSStackView

    init(controller: ConversationController, in view: ConversationView? = nil) throws {
        window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: view == nil ? PetController.drawerWidth : 720, height: 700),
                          styleMask: .borderless, backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        if let view {
            window.contentView = view
            view.drawerShownWidth = PetController.drawerWidth
            drawer = view.todoDrawer
        } else {
            drawer = TodoDrawerView(frame: window.contentView!.bounds)
            window.contentView = drawer
            drawer.controller = controller
        }
        guard let scroll = drawer.subviews.compactMap({ $0 as? NSScrollView }).first,
              let list = scroll.documentView as? NSStackView else {
            throw TestFailure.assertion("drawer scroll and list are required")
        }
        self.scroll = scroll
        self.list = list
        settle()
    }

    func settle() {
        window.contentView?.layoutSubtreeIfNeeded()
        drawer.layoutSubtreeIfNeeded()
    }

    func show(_ snapshot: TodoDrawerModel.Snapshot) {
        drawer.show(snapshot, filter: .all, selected: nil)
        settle()
    }

    func frame(_ view: NSView) -> CGRect { view.convert(view.bounds, to: drawer) }

    var groups: [NSView] {
        drawer.cardViews.filter { $0.card.asksPreview != nil }.compactMap(\.superview)
    }

    func report(_ label: String) {
        print("\(label) viewport=\(scroll.frame) list=\(list.frame) " +
              list.arrangedSubviews.map { "frame=\(frame($0)) fitting=\($0.fittingSize.height)" }.joined(separator: " | "))
        fflush(stdout)
    }

    func scroll(toTop: Bool) {
        let clip = scroll.contentView
        let end = max(0, list.frame.height - clip.bounds.height)
        clip.scroll(to: NSPoint(x: 0, y: toTop == list.isFlipped ? 0 : end))
        scroll.reflectScrolledClipView(clip)
        settle()
    }
}

@MainActor private func drawerChildren(_ view: NSView) -> [NSView] {
    view.subviews + view.subviews.flatMap(drawerChildren)
}

@MainActor private func drawerLayoutSnapshot(_ rowCounts: [Int], deadline: Bool = false) throws -> TodoDrawerModel.Snapshot {
    var snapshot = TodoDrawerModel.Snapshot()
    let date = Date(timeIntervalSince1970: 0)
    for (index, count) in rowCounts.enumerated() {
        let id = "question-\(index)"
        let rows: [[String: Any]] = (0..<count).map { row in
            ["msg_id": "\(id)-\(row)", "text": "승인 요청", "buttons": [
                ["id": "std:approve", "label": "승인", "kind": "reply", "style": "primary"],
                ["id": "std:reject", "label": "거절", "kind": "reply", "style": "default"]
            ]]
        }
        let preview = try JSONDecoder().decode([QuestionRow].self, from: JSONSerialization.data(withJSONObject: rows))
        snapshot.urgent.append(.init(id: id, kind: .question, title: "시험 질문", employee: "fixture", name: "시험 직원",
            status: "답을 기다려요", statusUrgent: true, trailing: "", key: .init(employee: "fixture", thread: id),
            order: date, urgent: true, asksPreview: preview, asksWaiting: count, asksAnswered: 0, revision: 1))
    }
    if deadline {
        snapshot.urgent.insert(.init(id: "deadline", kind: .deadline, title: "마감 카드", employee: "fixture",
            name: "시험 직원", status: "오늘 마감", statusUrgent: true, trailing: "", order: date, urgent: true), at: 0)
    }
    return snapshot
}

@MainActor func drawerApprovalHeightTests(_ args: [String]) async throws {
    let home = URL(fileURLWithPath: args[2])
    let address = args[3]
    let store = try LocalStore(directory: home, historyMode: true)
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    defer { controller.stop(); client.stop() }
    controller.deadlineSender = { _ in }
    let chat = ConversationView(controller: controller, clipboardArea: home.appendingPathComponent("clipboard"))
    chat.reduceMotion = { true }
    let rig = try DrawerLayoutFixture(controller: controller, in: chat)
    defer { rig.window.close() }
    chat.setDrawerState(open: true, chatExpanded: true)

    var failures: [String] = []
    func run(_ id: String, _ body: () async throws -> Void) async {
        do {
            try await body()
            print("\(id) PASS")
        } catch {
            failures.append(id)
            print("\(id) FAIL: \(error)")
        }
        fflush(stdout)
    }
    func near(_ first: CGFloat, _ second: CGFloat) -> Bool { abs(first - second) <= 1 }
    func natural(_ items: [NSView], in fixture: DrawerLayoutFixture) -> Bool {
        items.allSatisfy { near(fixture.frame($0).height, $0 is TodoDrawerCardView ? 52 : $0.fittingSize.height) }
    }
    func aligned(_ items: [NSView], in fixture: DrawerLayoutFixture) throws {
        try check(near(fixture.frame(items[0]).maxY, fixture.scroll.frame.maxY - 6), "first item top inset")
        try check(zip(items, items.dropFirst()).allSatisfy {
            near(fixture.frame($0).minY - fixture.frame($1).maxY, 7)
        }, "item spacing")
    }

    await run("AT-DW-01") {
        rig.show(try drawerLayoutSnapshot([2, 1], deadline: true))
        let items = rig.list.arrangedSubviews
        rig.report("AT-DW-01")
        try check(items.count == 3 && rig.groups.count == 2, "two question groups and one deadline")
        try check(natural(items, in: rig), "group fitting heights and 52pt deadline")
        try aligned(items, in: rig)
        try check(rig.frame(items[2]).minY > rig.scroll.frame.minY + 6, "space below the last card")
    }

    await run("AT-DW-03") {
        rig.show(try drawerLayoutSnapshot(Array(repeating: 1, count: 8)))
        let items = rig.groups
        rig.scroll(toTop: true)
        rig.report("AT-DW-03 top")
        try check(items.count == 8 && rig.list.frame.height > 700 && natural(items, in: rig), "eight natural-height items exceed 700pt")
        try aligned(items, in: rig)
        rig.scroll(toTop: false)
        rig.report("AT-DW-03 bottom")
        try check(near(rig.frame(items[7]).minY, rig.scroll.frame.minY + 6), "last item visible at scroll bottom")
    }

    await run("AT-DW-01 (연속 승인)") {
        try client.pair(address: address, code: "fixture_rd12", device: "Drawer fixture")
        try await waitFor { controller.canSend && rig.groups.count == 4 }
        rig.settle()
        rig.report("연속 승인 시작")
        let initialFirst = rig.frame(rig.groups[0])
        var geometryMatches = natural(rig.groups, in: rig)

        for count in [4, 3] {
            let second = rig.groups[1]
            let nextTop = rig.frame(rig.groups[2]).maxY
            let questionIDs = rig.drawer.cardViews[1].card.asksPreview!.map(\.messageID)
            try check(questionIDs.count == 2, "second group has two unanswered questions")
            for (index, id) in questionIDs.enumerated() {
                let approve = drawerChildren(rig.groups[1]).compactMap { $0 as? FileChip }.filter { $0.title == "승인" }
                try check(approve.count == questionIDs.count - index && approve[0].isEnabled, "enabled approval button in second group")
                approve[0].performClick(nil)
                try await waitFor { controller.lastClick[id] != nil }
            }

            // Ask the loopback gate to publish the notice revision after both acknowledgements.
            var request = URLRequest(url: URL(string: "http://\(address)/fixture")!)
            request.httpMethod = "POST"
            request.httpBody = Data(#"{"behavior":"revision"}"#.utf8)
            let (_, response) = try await URLSession.shared.data(for: request)
            try check((response as? HTTPURLResponse)?.statusCode == 200, "fixture publishes revision")
            try await waitFor { rig.groups.count == count - 1 && second.superview == nil }
            rig.settle()
            rig.report("제거 직후 \(count)→\(count - 1)")
            // The existing completion checkmark expires before comparing with a freshly opened list.
            try await waitFor { rig.list.arrangedSubviews.count == count - 1 }
            rig.settle()
            rig.report("갱신 완료 \(count)→\(count - 1)")

            let fresh = try DrawerLayoutFixture(controller: controller)
            defer { fresh.window.close() }
            fresh.show(controller.drawerSnapshot)
            fresh.report("새로 연 목록 \(count - 1)")
            let groups = rig.groups
            let first = rig.frame(groups[0])
            let matches = fresh.groups.count == groups.count &&
                zip(groups, fresh.groups).allSatisfy {
                    let current = rig.frame($0), reopened = fresh.frame($1)
                    return near(current.maxY, reopened.maxY) && near(current.height, reopened.height)
                }
            geometryMatches = geometryMatches && matches && natural(groups, in: rig) &&
                near(initialFirst.maxY, first.maxY) && near(initialFirst.height, first.height) &&
                rig.frame(groups[1]).maxY > nextTop && rig.frame(groups.last!).minY > rig.scroll.frame.minY + 6
        }
        try check(geometryMatches, "first group stays fixed and remaining groups match a natural-height fresh list")
    }

    try check(failures.isEmpty, "drawer card failures: \(failures.joined(separator: ", "))")
}
