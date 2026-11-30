import AppKit

@MainActor func agentManagementNetwork(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2])
    let store = try LocalStore(directory: directory)
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let model = controller.model
    let view = ConversationView(controller: controller)
    let card = view.agentCard
    let showCrop = PictureCropDialog.present
    PictureCropDialog.present = { _ in .alertFirstButtonReturn }
    defer { PictureCropDialog.present = showCrop; client.stop() }
    try client.pair(address: args[3], code: args[4], device: "fixture agent app")
    try await waitFor { controller.canSend && client.supportsAgentManagement }

    func children(_ view: NSView) -> [NSView] { [view] + view.subviews.flatMap(children) }
    func form(_ alert: NSAlert) -> (NSTextField?, NSPopUpButton?) {
        let contents = alert.accessoryView.map(children) ?? []
        return (contents.compactMap { $0 as? NSTextField }.first { $0.accessibilityLabel() == "에이전트 이름" },
                contents.compactMap { $0 as? NSPopUpButton }.first)
    }
    var cardTitle = ""
    if args.contains("--unsupported") {
        var readOnly = false
        card.present = { alert in
            cardTitle = alert.messageText
            let (name, brain) = form(alert)
            readOnly = name?.isEditable == false && brain?.isEnabled == false
            return .alertFirstButtonReturn
        }
        await card.show(profile: "alpha")
        try check(cardTitle == "에이전트 카드" && readOnly && model.employees.contains { $0.id == "alpha" },
                  "unsupported provisioner retains read-only roster and disables save")
        print("AGENT_MANAGEMENT_UNSUPPORTED_APP_PASS")
        return
    }

    let create = try homeRequire(view.addMenu().items.first { $0.title == "에이전트 만들기…" } as? RoomActionItem,
                                 "AppKit add menu offers agent creation")
    card.present = { alert in
        cardTitle = alert.messageText
        let (name, brain) = form(alert)
        name?.stringValue = "Fixture New"
        brain?.selectItem(at: 1)
        return .alertFirstButtonReturn
    }
    card.confirmCreation = { false }
    create.trigger()
    try await waitFor { controller.notice == "에이전트 만들기를 취소했어요." }
    try check(cardTitle == "에이전트 만들기" && !model.employees.contains { $0.name == "Fixture New" } &&
              store.settings.pendingAgentChanges?.isEmpty != false, "authentication cancellation has no side effects")

    let fixtureForm = card.present
    card.present = { alert in
        _ = fixtureForm(alert)
        form(alert).0?.stringValue = String(repeating: "e\u{301}", count: 60)
        return .alertFirstButtonReturn
    }
    await card.show()
    try check(controller.notice == "에이전트 이름을 1~100자로 입력해 주세요." &&
              store.settings.pendingAgentChanges?.isEmpty != false, "the card rejects names above the wire limit before sending")
    card.present = fixtureForm

    var confirmations = 0
    card.confirmCreation = { confirmations += 1; return true }
    create.trigger()
    create.trigger()
    try await waitFor { controller.notice.contains("다시 확인") && store.settings.pendingAgentChanges?.count == 1 }
    let first = try homeRequire(store.settings.pendingAgentChanges?.values.first, "pending create has a durable request ID")
    let reopened = try LocalStore(directory: directory)
    try check(reopened.settings.pendingAgentChanges?.values.first == first && confirmations == 1,
              "double press is coalesced and a lost reply preserves the same operation")
    client.resume()
    try await waitFor { controller.canSend && client.connectionEpoch >= 2 }
    card.present = { alert in cardTitle = alert.messageText; return .alertFirstButtonReturn }
    await card.show()
    try check(store.settings.pendingAgentChanges?.values.first == first,
              "unsupported on a retry preserves the previously uncertain request")
    var couldOpen = false
    card.present = { alert in
        couldOpen = alert.messageText == "에이전트 카드" &&
            alert.buttons.contains { $0.title == "사진 바꾸기…" } &&
            alert.buttons.contains { $0.title == "이전 요청 다시 확인" }
        return .alertSecondButtonReturn
    }
    card.pickPicture = { URL(fileURLWithPath: args[6]) }
    await card.show(profile: "alpha")
    try check(couldOpen, "an uncertain request allows viewing and independent pictures")
    try await waitFor { model.employees.first { $0.id == "alpha" }?.avatar?.contains("?v=") == true }
    try check(store.settings.pendingAgentChanges?.values.first == first, "changing a picture leaves the uncertain request intact")
    card.present = { alert in cardTitle = alert.messageText; return .alertFirstButtonReturn }
    await card.show()
    try check(cardTitle == "이전 에이전트 요청 확인" && store.settings.pendingAgentChanges?.isEmpty != false,
              "retry consults the same request after reconnect")
    let created = try homeRequire(model.employees.first { $0.name == "Fixture New" }, "roster updates before the success reply")
    let profile = created.id

    let oldRoomPresent = RoomDialogs.present
    defer { RoomDialogs.present = oldRoomPresent }
    RoomDialogs.present = { alert in
        let contents = alert.accessoryView.map(children) ?? []
        contents.compactMap { $0 as? NSTextField }.first { $0.placeholderString != nil }?.stringValue = "Fixture room"
        contents.compactMap { $0 as? RoomDialogs.Picks }.first?.boxes.first(where: { $0.0 == profile })?.1.state = .on
        return .alertFirstButtonReturn
    }
    view.createRoom()
    try await waitFor { model.groups.values.contains { $0.members == [profile] } }
    let room = try homeRequire(model.groups.values.first, "new agent joins a one-member room in the same app")

    func send(_ key: ConversationKey, text: String, expecting reply: String) async throws {
        model.select(key)
        controller.setText(text, for: key)
        let before = model.timeline(key).count
        await controller.sendCurrent(for: key)
        try await waitFor { model.timeline(key).count == before + 2 }
        try check(model.timeline(key).last?.text == reply, "selected agent replies with the fixture's selected brain")
    }
    let group = ConversationKey(employee: room.id, thread: UUID().uuidString.lowercased())
    try await send(group, text: "fixture first room reply", expecting: "fixture high")
    let direct = ConversationKey(employee: profile, thread: UUID().uuidString.lowercased())
    try await send(direct, text: "fixture before rename", expecting: "fixture high")

    func edit(_ profile: String, name: String, from prior: Int, to next: Int) async throws {
        var selected = -1
        card.present = { alert in
            let (field, popup) = form(alert)
            selected = popup?.indexOfSelectedItem ?? -1
            field?.stringValue = name
            popup?.selectItem(at: next)
            return .alertFirstButtonReturn
        }
        await card.show(profile: profile)
        try check(selected == prior && controller.notice == "에이전트 설정을 저장했어요.", "card saves selected brain from loaded state")
    }
    try await edit(profile, name: "Fixture Renamed", from: 1, to: 0)
    try await send(direct, text: "fixture after rename", expecting: "fixture default")
    let existing = ConversationKey(employee: "alpha", thread: UUID().uuidString.lowercased())
    try await edit("alpha", name: "Fixture Existing", from: 0, to: 1)
    try await send(existing, text: "fixture existing override", expecting: "fixture high")
    try await edit("alpha", name: "Fixture Existing", from: 1, to: 0)
    try await send(existing, text: "fixture existing default", expecting: "fixture default")

    card.present = { _ in .alertThirdButtonReturn }
    card.pickPicture = { URL(fileURLWithPath: args[5]) }
    await card.show(profile: profile)
    try check(model.employees.first { $0.id == profile }?.avatar == nil &&
              controller.notice == "이미지 파일만 쓸 수 있어요", "invalid picture leaves the prior picture untouched")
    card.pickPicture = { URL(fileURLWithPath: args[6]) }
    await card.show(profile: profile)
    try await waitFor { model.employees.first { $0.id == profile }?.avatar?.contains("?v=") == true }
    let picture = model.employees.first { $0.id == profile }?.avatar
    client.resume()
    try await waitFor { controller.canSend && client.connectionEpoch >= 3 }
    try check(model.employees.first { $0.id == profile }?.name == "Fixture Renamed" &&
              model.employees.first { $0.id == profile }?.avatar == picture &&
              model.timeline(direct).count == 4, "renamed profile and new picture preserve the same direct thread after reconnect")
    card.present = { alert in
        form(alert).0?.stringValue = "Fixture Unsupported"
        return .alertFirstButtonReturn
    }
    await card.show()
    try check(controller.notice == "이 서버에서 에이전트를 관리할 수 없어요." &&
              store.settings.pendingAgentChanges?.isEmpty != false,
              "a first write rejected before execution clears the draft")
    print("AGENT_MANAGEMENT_APP_PASS")
}
