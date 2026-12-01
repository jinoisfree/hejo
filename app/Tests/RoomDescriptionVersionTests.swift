import AppKit

/// C-1: the save mode follows the welcome's feature list; the gate's version string means nothing.
func roomDescriptionSaveModeTests() throws {
    let rooms: [[String: Any]] = []
    func mode(_ welcome: [String: Any]) -> RoomDescriptionSaveMode { RoomDescriptionSaveMode(welcome: welcome) }
    try check(mode(["rooms": rooms, "features": ["room_description_preserve"], "gate_version": "1.0.0"]) == .preserveOnOmission,
              "the feature alone makes a gate preserve, whatever its version")
    try check(mode(["rooms": rooms, "features": ["room_description_preserve", "room_membership"], "gate_version": "9.9.9"]) == .preserveOnOmission,
              "other features and a newer version change nothing")
    try check(mode(["rooms": rooms, "features": ["room_membership"], "gate_version": "1.0.1"]) == .unverified,
              "no feature, no preservation, even with the version a previous build looked for")
    try check(mode(["rooms": rooms, "gate_version": "1.0.1"]) == .unverified && mode(["features": ["room_description_preserve"]]) == .unverified,
              "no feature list, or no room list, stays unverified")
}

@MainActor func roomDescriptionVersionsNetwork(_ args: [String]) async throws {
    let directory = URL(fileURLWithPath: args[2])
    let legacyAddress = args[3], currentAddress = args[6]
    let client = GateClient(store: try LocalStore(directory: directory.appendingPathComponent("app")), credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller)
    let settings = PetSettingsWindow()
    settings.roomPermissions.bind(view)
    defer { client.stop() }

    func exercise(_ airport: String, address: String, secondToken: String, permitsSave: Bool) async throws -> [Room] {
        let titles = ["이름 시험 방", "참여자 시험 방"]
        let originalRole = "첫 기기가 읽은 역할"
        let updatedRole = "두 번째 기기의 새 역할"
        let firstMembers = ["alpha", "beta"], addedMembers = firstMembers + ["gamma"]
        for title in titles {
            await controller.roomCommand("room_save", title: title, description: originalRole,
                                         members: firstMembers, lead: "alpha")
            try await waitFor { model.groups.values.contains { $0.title == title } }
        }
        let rooms = try titles.map { title in
            try homeRequire(model.groups.values.first { $0.title == title }, "room before role changes")
        }
        let second = GateClient(store: try LocalStore(directory: directory.appendingPathComponent("app-" + airport)),
                                credentials: MemoryCredentials())
        defer { second.stop() }
        let other = try testConversation(client: second)
        try await second.adopt(address: address, device: "isolated second device", token: secondToken)
        try await waitFor { other.canSend && rooms.allSatisfy { other.model.groups[$0.id]?.description == originalRole } }

        let before = client.store.settings.applied
        for room in rooms {
            let current = try homeRequire(other.model.groups[room.id], "second device room")
            await other.roomCommand("room_save", room: current, description: updatedRole)
            try await waitFor { other.model.groups[room.id]?.description == updatedRole }
        }
        let sync = directory.appendingPathComponent(airport)
        let held = sync.appendingPathComponent("fixture-notices-held")
        try await waitFor { FileManager.default.fileExists(atPath: held.path) }
        try check(controller.canSend && client.store.settings.applied == before && model.applied == before &&
                  rooms.allSatisfy { model.groups[$0.id]?.description == originalRole },
                  "first device remains connected with matching local cursors and an undelivered role change")

        let renamed = "이름 변경 성공"
        await controller.roomCommand("room_save", room: rooms[0], title: renamed)
        if permitsSave {
            try await waitFor { other.model.groups[rooms[0].id]?.title == renamed }
        } else {
            settings.roomPermissions.refresh(from: controller)
            try check(controller.notice == ConversationController.roomEditUpdateNotice &&
                      settings.roomPermissions.roomActions.state.stringValue == controller.notice,
                      "legacy rename displays the update notice before sending")
        }

        controller.notice = ""
        await controller.roomCommand("room_save", room: rooms[1], members: addedMembers)
        if permitsSave {
            try await waitFor { other.model.groups[rooms[1].id]?.members == addedMembers }
        } else {
            try check(controller.notice == ConversationController.roomEditUpdateNotice,
                      "legacy participant edit separately displays the update notice")
        }
        try check(rooms.allSatisfy { other.model.groups[$0.id]?.description == updatedRole } &&
                  rooms.allSatisfy { model.groups[$0.id]?.description == originalRole },
                  "the second device keeps both updated roles while the first device has received neither")

        try Data().write(to: sync.appendingPathComponent("fixture-release-notices"))
        try await waitFor {
            rooms.allSatisfy { model.groups[$0.id]?.description == updatedRole } &&
                model.groups[rooms[0].id]?.title == (permitsSave ? renamed : titles[0]) &&
                model.groups[rooms[1].id]?.members == (permitsSave ? addedMembers : firstMembers)
        }
        return rooms
    }

    try client.pair(address: legacyAddress, code: args[4], device: "isolated legacy app")
    try await waitFor { controller.canSend }
    try check(client.roomDescriptionSaveMode == .unverified, "previous gate cannot preserve on omission")
    let legacyToken = try homeRequire(client.bearer, "legacy token")
    let legacyRooms = try await exercise("legacy", address: legacyAddress, secondToken: args[5], permitsSave: false)

    let legacyEpoch = client.connectionEpoch
    try client.pair(address: currentAddress, code: args[7], device: "isolated current app")
    try await waitFor { controller.canSend && client.connectionEpoch > legacyEpoch }
    try check(client.roomDescriptionSaveMode == .preserveOnOmission && controller.notice.isEmpty,
              "new welcome replaces the legacy save mode and notice")
    let currentRooms = try await exercise("current", address: currentAddress, secondToken: args[8], permitsSave: true)
    let clear = try homeRequire(model.groups[currentRooms[0].id], "new gate room before explicit clear")
    await controller.roomCommand("room_save", room: clear, description: "")
    try await waitFor { model.groups[clear.id]?.description == "" }

    let currentEpoch = client.connectionEpoch
    try await client.adopt(address: legacyAddress, device: "isolated legacy reconnect", token: legacyToken)
    try await waitFor { controller.canSend && client.connectionEpoch > currentEpoch }
    try check(client.roomDescriptionSaveMode == .unverified &&
              legacyRooms.allSatisfy { model.groups[$0.id]?.description == "두 번째 기기의 새 역할" },
              "reconnect to the previous gate reloads both persisted roles and resets the save mode")
    print("ROOM_DESCRIPTION_DELAYED_GATE_APP_PASS")
}
