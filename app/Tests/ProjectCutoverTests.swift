import AppKit

/// AT-PD-01A against real hub settings and gate replay using two AppKit clients.
@MainActor func projectCutoverTests(_ args: [String]) async throws {
    let temporary = URL(fileURLWithPath: args[2]), hub = HubClient(address: args[3]), gate = args[4]
    let output = URL(fileURLWithPath: args[5])
    let data = try Data(contentsOf: temporary.appendingPathComponent("fixture.json"))
    let fixture = try homeRequire(try JSONSerialization.jsonObject(with: data) as? [String: Any], "fixture")
    func id(_ name: String) throws -> String { try homeRequire(fixture[name] as? String, name) }
    let keep = try id("keep"), excluded = try id("excluded")
    let prior = ConversationKey(employee: keep, thread: try id("prior"))
    let fresh = ConversationKey(employee: keep, thread: try id("fresh"))
    let member = try id("name"), foreign = try id("foreign_name")
    let firstToken = try id("first"), secondToken = try id("second"), foreignToken = try id("foreign")
    let boundary = try homeRequire(fixture["boundary"] as? Int, "fixture boundary")
    let mode = try id("mode"), future = try id("future")
    let repairing = mode == "repair"

    let invalid = try homeRequire(fixture["invalid"] as? [String], "invalid v1 fixtures")
    try check(invalid.allSatisfy { ProjectCutover.setup(for: $0) == .invalid }
              && ProjectCutover.setup(for: future) == .unsupported, "AppKit and hub use the same v1 input cases")
    let maximum = "{\"seq\":\(Int.max),\"room\":\"\(keep)\",\"version\":1}"
    try check(ProjectCutover.setup(for: maximum) == .ready(.init(room: keep, seq: Int.max)),
              "maximum signed sequence is accepted")

    func checkpoint(_ step: String) async throws -> [String: Any] {
        try await hub.send(hub.request("POST", "/fixture/" + step))
    }

    func makeDevice(_ name: String) throws -> (ConversationController, ConversationView) {
        let store = try LocalStore(directory: temporary.appendingPathComponent(name))
        let controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
        let view = ConversationView(controller: controller, clipboardArea: store.directory.appendingPathComponent("Clipboard"))
        view.reduceMotion = { true }
        view.setSidebarWidth(ConversationSidebar.expandedWidth)
        return (controller, view)
    }

    func connect(_ controller: ConversationController, token: String, account: String) async throws {
        let state = controller.model.memberState
        try await controller.client.adopt(address: gate, device: "fixture", token: token,
                                         memberScope: hub.address + "/" + account)
        try state.join(member: account, hub: hub.address, legacy: [:])
        state.configure(hub: hub, token: token)
    }

    func groups(_ view: ConversationView) -> Set<String> {
        Set(view.sidebarRows.flatMap(\.items).filter { $0.kind == .group }.map(\.id))
    }

    let (first, firstView) = try makeDevice("first")
    let (second, secondView) = try makeDevice("second")
    defer {
        for controller in [first, second] {
            controller.model.memberState.disconnect()
            controller.client.stop()
        }
    }
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 940, height: 620),
                          styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.backgroundColor = .windowBackgroundColor
    window.contentView = firstView
    window.orderFrontRegardless()
    defer { window.orderOut(nil) }

    func capture(_ view: NSView, _ name: String) throws {
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        view.layoutSubtreeIfNeeded()
        let rep = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "native capture")
        view.cacheDisplay(in: view.bounds, to: rep)
        let frame = NSRect(origin: .zero, size: view.bounds.size)
        let source = NSImage(size: frame.size)
        source.addRepresentation(rep)
        let flattened = NSImage(size: frame.size, flipped: false) { rect in
            NSColor.white.setFill()
            rect.fill()
            source.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1)
            return true
        }
        let tiff = try homeRequire(flattened.tiffRepresentation, "native TIFF")
        let png = try homeRequire(NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]), "native PNG")
        try png.write(to: output.appendingPathComponent(name))
    }

    let state = first.model.memberState
    try await connect(first, token: firstToken, account: member)
    try check(first.model.projectSetup == .loading && groups(firstView).isEmpty,
              "member state loading suppresses all historical rooms")
    try await waitFor { first.canSend && state.fetchFailed }
    try check(first.model.projectSetup == .unavailable && groups(firstView).isEmpty,
              "initial hub outage cannot expose cached rooms")
    _ = try await checkpoint("release-initial")
    let initial: ProjectSetup = mode == "future" ? .unsupported : repairing ? .invalid : .unset
    try await waitFor { first.canSend && first.model.projectSetup == initial && first.model.applied == boundary }
    try check(groups(firstView).isEmpty, "no project is shown before a supported selection")

    let settings = PetSettingsWindow()
    settings.showProjectOptions()
    settings.refreshProjects(first)
    settings.onProjectSetup = { [weak settings] in settings?.chooseProjectRoom(first) }

    if mode != "repair" {
        await state.sync()
        let before = try await hub.state(token: firstToken)
        for malformed in invalid + [future] {
            do {
                _ = try await hub.patch(state: [
                    ProjectCutover.key: .init(v: malformed, at: 10, dev: "fixture"),
                    "layout:atomic-probe": .init(v: "should not persist", at: 10, dev: "fixture"),
                ], token: firstToken)
                throw TestFailure.assertion("hub accepted a malformed or unsupported incoming cutover")
            } catch HubClient.Failure.rejected("bad_state") { }
        }
        let after = try await hub.state(token: firstToken)
        try check(before == after, "invalid PATCH is atomic")
    }
    if mode == "future" {
        try check(first.canSend && !settings.projectButton.isEnabled && !first.canChooseProjectRoom,
                  "a replayed connection cannot open recovery for a future version")
        settings.chooseProjectRoom(first)
        try check(state.pending[ProjectCutover.key] == nil && state.document.items[ProjectCutover.key]?.v == future,
                  "future version is not queued for replacement")
        print("AT-PD-01A FUTURE APPKIT PASS")
        return
    }
    try check(first.canChooseProjectRoom && settings.projectButton.isEnabled,
              "explicit setup or recovery becomes available after replay")
    try await connect(second, token: secondToken, account: member)
    try await waitFor { second.canChooseProjectRoom && second.model.applied == boundary }

    let previousPresenter = RoomDialogs.present
    if repairing {
        let before = state.document.items[ProjectCutover.key]
        var recoveryShown = false
        RoomDialogs.present = { alert in
            recoveryShown = alert.messageText == "초기 프로젝트 설정 복구" && alert.buttons[0].title == "복구"
            return .alertSecondButtonReturn
        }
        settings.projectButton.performClick(nil)
        RoomDialogs.present = previousPresenter
        try check(recoveryShown && groups(firstView).isEmpty
                  && state.document.items[ProjectCutover.key] == before && state.pending[ProjectCutover.key] == nil,
                  "cancelling explicit recovery keeps the corrupt value and the list closed")
    }
    var pickerVerified = false
    var captureError: Error?
    RoomDialogs.present = { alert in
        guard let picker = alert.accessoryView as? NSPopUpButton else { return .alertSecondButtonReturn }
        let rows = picker.itemArray.compactMap { $0.representedObject as? String }
        pickerVerified = Set(rows) == Set([keep, excluded]) && Set(picker.itemTitles).count == 3
        picker.selectItem(at: picker.itemArray.firstIndex { $0.representedObject as? String == keep } ?? 0)
        do {
            alert.layout()
            let content = try homeRequire(alert.window.contentView, "settings dialog content")
            try capture(content, "project-setting.png")
        } catch { captureError = error }
        return .alertFirstButtonReturn
    }
    settings.projectButton.performClick(nil)
    RoomDialogs.present = previousPresenter
    if let captureError { throw captureError }
    try check(pickerVerified && first.model.projectSetup == .saving && groups(firstView).isEmpty,
              "settings select by UUID and await the hub's confirmed cutover")
    try await waitFor(12) { first.model.projectSetup == .ready(.init(room: keep, seq: boundary))
        && second.model.projectSetup == first.model.projectSetup }
    settings.refreshProjects(first)
    try check(!settings.projectButton.isEnabled && groups(firstView) == [keep] && groups(secondView) == [keep],
              "both devices see the exact initial project and cannot reset the boundary")

    _ = try await checkpoint("after-cutover")
    try await waitFor { first.model.groups[keep]?.title == "이름 바꾼 프로젝트" && first.model.messages["visible-root"] != nil }
    let roomRow = try homeRequire(firstView.rowIndex(for: keep), "chosen room row")
    firstView.employeeTable.selectRowIndexes(IndexSet(integer: roomRow), byExtendingSelection: false)
    let list = firstView.roomThreadList
    try check(list.rows.map(\.key) == [fresh], "rename, late reply and edit leave exactly the post-cutover thread")
    let row = try homeRequire(list.rows.firstIndex { $0.key == fresh }, "visible chat row")
    list.table.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
    try check(firstView.history.contents.map(\.id) == [fresh.thread], "selected project body is visible")
    try capture(firstView, "project-after-cutover.png")
    list.search.stringValue = "검색어"
    list.controlTextDidChange(Notification(name: NSControl.textDidChangeNotification, object: list.search))
    try check(list.rows.map(\.key) == [fresh], "room search excludes historical replies and the other room")
    first.openLink(ThreadTools.link(prior))
    firstView.openFromBubble(prior)
    firstView.chooseThread(prior)
    try check(first.model.selected == fresh && firstView.history.contents.map(\.id) == [fresh.thread],
              "URL, bubble and direct selection cannot reopen older content")
    firstView.chooseHome()
    firstView.openSearch()
    firstView.search.stringValue = "검색어"
    firstView.controlTextDidChange(Notification(name: NSControl.textDidChangeNotification, object: firstView.search))
    try await waitFor { !firstView.searchGroups.isEmpty }
    try check(firstView.searchGroups.flatMap(\.matches).map(\.key) == [fresh], "workspace search also filters by original seq and allowed room")
    _ = firstView.closeSearchIfOpen()

    func submit(_ view: ConversationView, title: String) throws {
        let add = try homeRequire(view.addMenu().items.first { $0.title == "새 방 만들기…" } as? RoomActionItem,
                                  "add project action")
        add.trigger()
        let alert = try homeRequire(view.roomCreationDialog?.alert, "create project form")
        let content = try homeRequire(alert.accessoryView, "form controls")
        let text = try homeRequire(homeDescendants(content, NSTextField.self).first(where: \.isEditable), "project title")
        let people = try homeRequire(homeDescendants(content, RoomDialogs.Picks.self).first, "project members")
        let lead = try homeRequire(homeDescendants(content, NSPopUpButton.self).first, "lead")
        text.stringValue = title
        for (_, box) in people.boxes { box.state = .on }
        lead.selectItem(at: 0)
        alert.buttons[0].performClick(nil)
    }

    try submit(firstView, title: "동시 추가 A")
    try submit(secondView, title: "동시 추가 B")
    try await waitFor { firstView.roomCreationDialog == nil && secondView.roomCreationDialog == nil && first.model.groups.count == 4 }
    let ownA = try homeRequire(first.model.selected?.employee, "first created room")
    let ownB = try homeRequire(second.model.selected?.employee, "second created room")
    let keyA = ProjectCutover.roomKey(ownA), keyB = ProjectCutover.roomKey(ownB)
    try check(ownA != ownB && state.pending[keyA]?.v == "1" && second.model.memberState.pending[keyB]?.v == "1"
              && first.model.groups[ownA]?.title == "동시 추가 A" && second.model.groups[ownB]?.title == "동시 추가 B",
              "offline hub preserves registration for the exact UUID saved on each device")
    await state.sync()
    let outage = try await checkpoint("registration-offline")
    try check((outage["rejected"] as? Int ?? 0) > 0 && state.pending[keyA]?.v == "1",
              "actual hub PATCH failure leaves durable registration pending")

    state.disconnect()
    first.client.stop()
    let (reopened, reopenedView) = try makeDevice("first")
    let reopenedState = reopened.model.memberState
    defer { reopenedState.disconnect(); reopened.client.stop() }
    try check(groups(reopenedView).isEmpty && reopenedState.pending[keyA]?.v == "1",
              "restart retains outbox without showing prior member settings before verification")
    try await connect(reopened, token: firstToken, account: member)
    try await waitFor { reopened.canSend && reopenedState.hasFetched && reopened.model.groups.count == 4 }
    try check(reopened.model.projectSetup == .ready(.init(room: keep, seq: boundary))
              && groups(reopenedView) == [keep, ownA] && reopened.model.projectThreads(keep).map(\.key) == [fresh],
              "replay keeps the initial boundary and the local outbox after restart")
    _ = try await checkpoint("release-registrations")
    try await waitFor(12) { reopenedState.pending[keyA] == nil && second.model.memberState.pending[keyB] == nil
        && groups(reopenedView) == [keep, ownA, ownB] && groups(secondView) == [keep, ownA, ownB] }

    try await connect(reopened, token: foreignToken, account: foreign)
    try check(reopened.model.groups.isEmpty && reopened.model.messages.isEmpty && groups(reopenedView).isEmpty,
              "switching members at the same gate address drops the previous replica")
    try await waitFor { reopened.model.projectSetup == .invalid }
    try check(groups(reopenedView).isEmpty && !reopened.canChooseProjectRoom && reopenedState.pending[keyA] == nil,
              "another member's malformed cutover never exposes or receives the original member's projects")
    try check(second.model.timeline(prior).count == 2 && second.model.groups[excluded] != nil,
              "the presentation filter leaves canonical history and rooms in the replica")
    print("AT-PD-01A APPKIT PASS mode=\(mode) cutover=\(boundary) registrations=2 replay_and_search=pass")
}
