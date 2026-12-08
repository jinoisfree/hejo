import AppKit

/// AT-PD-01B: exercise the real dialog, receive path and room selection over a temporary socket.
@MainActor func projectRoomCreationTests(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2])
    let client = GateClient(store: try LocalStore(directory: directory), credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("Clipboard"))
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 850, height: 620),
                          styleMask: [.titled], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.contentView = view
    defer { window.orderOut(nil); client.stop() }

    try client.pair(address: args[3], code: "test_code-12", device: "fixture project creation")
    try await waitFor { controller.canSend && model.employees.count == 2 }
    try await seedProjectLayout(model, room: "11111111-1111-4111-8111-111111111111")
    try check(client.supportsRoomCreateID, "initial welcome enables creation")
    view.chooseHome()
    func observed(_ step: String) async throws {
        try await client.send(["v": 1, "type": "roster", "id": step])
    }

    func openForm() throws -> (NSAlert, RoomDialogs.Picks, NSTextField, NSPopUpButton) {
        let menu = view.addMenu()
        let item = try homeRequire(menu.items.first { $0.title == "새 방 만들기…" } as? RoomActionItem,
                                   "project action uses existing add menu")
        item.trigger()
        let dialog = try homeRequire(view.roomCreationDialog, "creation form opens")
        let alert = dialog.alert
        let accessory = try homeRequire(alert.accessoryView, "creation controls")
        let picks = try homeRequire(homeDescendants(accessory, RoomDialogs.Picks.self).first, "employee choices")
        let name = try homeRequire(homeDescendants(accessory, NSTextField.self).first { $0.isEditable }, "room name")
        let lead = try homeRequire(homeDescendants(accessory, NSPopUpButton.self).first, "room lead")
        return (alert, picks, name, lead)
    }

    let (first, picks, name, lead) = try openForm()
    name.stringValue = "동일 프로젝트"
    picks.boxes[0].1.state = .on
    lead.selectItem(at: 0)
    first.buttons[0].performClick(nil)
    try check(first.informativeText.contains("2명 이상") && name.stringValue == "동일 프로젝트"
              && picks.chosen.count == 1 && lead.indexOfSelectedItem == 0 && model.groups.isEmpty,
              "local validation retains name, selection and lead without creating a room")

    picks.boxes[1].1.state = .on
    first.buttons[0].performClick(nil)
    try await waitFor { model.groups.count == 1 }
    try check(model.isHome && !first.buttons[0].isEnabled && view.roomCreationDialog?.alert === first,
              "unrelated error and another device's same-title room do not settle creation")
    try await observed("rejection-wait")
    try await waitFor { first.informativeText.contains("명부") }
    try check(first.buttons[0].isEnabled && name.stringValue == "동일 프로젝트" && picks.chosen.count == 2
              && lead.indexOfSelectedItem == 0 && model.groups.count == 1,
              "gate rejection retains the original form and adds no room")

    first.buttons[0].performClick(nil)
    try await waitFor { model.groups.count == 2 }
    try check(model.isHome && view.roomCreationDialog?.alert === first && !first.buttons[0].isEnabled,
              "ref-less invalid_frame cannot release the form before its own success")
    let competingIDs = Set(model.groups.keys)
    try await observed("success-wait")
    try await waitFor { view.roomCreationDialog == nil && model.groups.count == 3 }
    let selected = try homeRequire(model.selected?.employee, "successful room selection")
    try check(!model.isHome && !competingIDs.contains(selected) && model.groups[selected]?.title == "동일 프로젝트"
              && view.roomThreadList.rows.isEmpty, "only the saved request UUID selects the empty room")
    view.roomThreadList.newThread.performClick(nil)
    try check(controller.composeKey?.employee == selected && view.sendTarget?.employee == selected,
              "new thread targets the created room")

    let (second, nextPicks, nextName, nextLead) = try openForm()
    nextName.stringValue = "취소 검사"
    for (_, box) in nextPicks.boxes { box.state = .on }
    nextLead.selectItem(at: 0)
    second.buttons[0].performClick(nil)
    try await waitFor { model.groups.count == 4 }
    try check(!second.buttons[0].isEnabled, "creation waits after competing broadcast")
    second.buttons[1].performClick(nil)
    try await observed("cancelled")
    try await waitFor { model.groups.count == 5 }
    try check(view.roomCreationDialog == nil && model.selected?.employee == selected,
              "cancelled request's late broadcast updates the list without taking selection")

    let (third, lastPicks, lastName, lastLead) = try openForm()
    lastName.stringValue = "연결 끊김 검사"
    for (_, box) in lastPicks.boxes { box.state = .on }
    lastLead.selectItem(at: 0)
    let epoch = client.connectionEpoch
    third.buttons[0].performClick(nil)
    try await waitFor { third.informativeText.contains("저장됐는지") && third.buttons[0].isEnabled }
    try await waitFor { client.connectionEpoch > epoch && controller.canSend && model.groups.count == 6 }
    try check(!client.supportsRoomCreateID && view.roomCreationDialog?.alert === third
              && lastName.stringValue == "연결 끊김 검사" && lastPicks.chosen.count == 2
              && model.selected?.employee == selected,
              "disconnect resets support and replay does not select the uncertain room")

    third.buttons[0].performClick(nil)
    try await waitFor { third.informativeText.contains("서버 버전") }
    try check(third.buttons[0].isEnabled && third.buttons[1].isEnabled && lastName.stringValue == "연결 끊김 검사"
              && lastPicks.chosen.count == 2 && lastLead.indexOfSelectedItem == 0 && model.groups.count == 6,
              "unadvertised creation keeps inputs and cancellation available")
    // The fixture requires this read request to be the first command after the old welcome.
    try await observed("legacy-no-create")
    try await waitFor { model.employees.first?.name == "구판 확인" }
    third.buttons[1].performClick(nil)
    try check(view.roomCreationDialog == nil && model.selected?.employee == selected,
              "the unsupported form can be cancelled without a room switch")

    let legacyEpoch = client.connectionEpoch
    client.resume()
    try await waitFor { client.connectionEpoch > legacyEpoch && controller.canSend && client.supportsRoomCreateID }
    let (fourth, newPicks, newName, newLead) = try openForm()
    newName.stringValue = "다시 선택한 새 방"
    for (_, box) in newPicks.boxes { box.state = .on }
    newLead.selectItem(at: 0)
    fourth.buttons[0].performClick(nil)
    try await waitFor { view.roomCreationDialog == nil && model.groups.count == 7 }
    try check((model.selected?.employee).flatMap { model.groups[$0] }?.title == "다시 선택한 새 방",
              "an upgraded connection accepts a new explicit request")
    print("AT-PD-01B APPKIT PASS")
}
