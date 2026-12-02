import AppKit

@MainActor func roomShelfLegacyNetwork(_ args: [String]) async throws {
    let client = GateClient(store: try LocalStore(directory: URL(fileURLWithPath: args[2])), credentials: MemoryCredentials())
    defer { client.stop() }
    let controller = try testConversation(client: client)
    let view = ConversationView(controller: controller)
    try client.pair(address: args[3], code: args[4], device: "isolated shelf app")
    try await waitFor { controller.canSend && controller.model.groups.count == 1 && controller.model.messages.count == 1 }
    let settings = PetSettingsWindow()
    let page = settings.roomPermissions
    page.bind(view)
    page.sections.selectedSegment = 1
    _ = page.sections.sendAction(page.sections.action, to: page.sections.target)
    try check(page.shelf.threads.numberOfItems == 2, "the actual previous gate supplied a saved thread")
    page.shelf.threads.selectItem(at: 1)
    _ = page.shelf.threads.sendAction(page.shelf.threads.action, to: page.shelf.threads.target)
    try await waitFor { page.shelf.status.stringValue.contains("지원하지 않아요") || !page.shelf.items.isEmpty }
    try check(page.shelf.status.stringValue.contains("지원하지 않아요") &&
              page.shelf.items.isEmpty && page.shelf.table.numberOfRows == 0,
              "a room-wide legacy listing must never appear as thread-scoped results")
    print("ROOM_SHELF_LEGACY_UNSUPPORTED_EMPTY_PASS")
}

@MainActor func roomShelfProcessNetwork(_ args: [String]) async throws {
    let fixture = URL(fileURLWithPath: args[2])
    let store = try LocalStore(directory: fixture.appendingPathComponent("app"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    defer { client.stop() }
    let controller = try testConversation(client: client)
    let view = ConversationView(controller: controller)
    try client.pair(address: args[3], code: args[4], device: "isolated process shelf")
    try await waitFor { controller.canSend && controller.model.groups.count == 1 && controller.model.messages.count == 2 }
    let settings = PetSettingsWindow()
    let page = settings.roomPermissions
    page.bind(view)
    page.sections.selectedSegment = 1
    _ = page.sections.sendAction(page.sections.action, to: page.sections.target)
    let shelf = page.shelf
    let head = store.settings.applied

    func use(_ mode: String) async throws {
        try Data().write(to: fixture.appendingPathComponent("use-" + mode))
        try await waitFor { FileManager.default.fileExists(atPath: fixture.appendingPathComponent("ready-" + mode).path) }
    }

    func selectThread(_ title: String) throws {
        let item = try homeRequire(shelf.threads.itemArray.first { $0.title == title }, title)
        shelf.threads.select(item)
        _ = shelf.threads.sendAction(shelf.threads.action, to: shelf.threads.target)
    }

    func waitForItems() async throws {
        try await waitFor { shelf.items.map(\.id) == ["sample-tool", "sample-guide"] }
        try check(shelf.table.numberOfRows == 2 && shelf.items.map(\.title) == ["시험 도구", "시험 가이드북"],
                  "the authenticated HTTP consumer displays the child response")
    }

    try await use("initial")
    try selectThread("첫 조회 스레드")
    try await waitForItems()
    for (mode, message) in [
        ("unsupported_version", "지원하지 않아요"), ("missing", "지원하지 않아요"),
        ("error", "조회하지 못했어요"), ("timeout", "조회하지 못했어요"),
    ] {
        try await use(mode)
        shelf.refreshButton.performClick(nil)
        try await waitFor { shelf.status.stringValue.contains(message) }
        try check(shelf.items.isEmpty && shelf.table.numberOfRows == 0,
                  "\(mode) clears the previously successful shelf")
        try await use("recover-" + mode)
        shelf.refreshButton.performClick(nil)
        try await waitForItems()
    }

    try await use("cancel")
    shelf.refreshButton.performClick(nil)
    let child = fixture.appendingPathComponent("cancel.pid")
    try await waitFor { FileManager.default.fileExists(atPath: child.path) }
    try await use("second")
    try selectThread("다음 조회 스레드")
    try await waitForItems()
    try await waitFor { FileManager.default.fileExists(atPath: fixture.appendingPathComponent("cancel-reaped").path) }
    try check(shelf.items.count == 2 && store.settings.applied == head,
              "cancelling the previous lookup preserves the selected list and journal sequence")
    print("ROOM_SHELF_PROCESS_APPKIT_PASS")
}

@MainActor func roomShelfNetworkTest(
    _ page: RoomPermissionSettings, controller: ConversationController, roomA: String, roomB: String
) async throws {
    let directory = controller.client.store.directory.deletingLastPathComponent()
    func signal(_ name: String) throws { try Data().write(to: directory.appendingPathComponent(name)) }
    func received(_ name: String) -> Bool {
        FileManager.default.fileExists(atPath: directory.appendingPathComponent(name).path)
    }
    func select(_ id: String, in picker: NSPopUpButton) throws {
        let item = try homeRequire(picker.itemArray.first { ($0.representedObject as? String) == id }, "shelf selector ID")
        picker.select(item)
        _ = picker.sendAction(picker.action, to: picker.target)
    }
    func showShelf(_ shown: Bool) {
        page.sections.selectedSegment = shown ? 1 : 0
        _ = page.sections.sendAction(page.sections.action, to: page.sections.target)
    }

    func thread(_ roomID: String, title: String) throws -> ConversationThread {
        let room = try homeRequire(controller.model.groups[roomID], "shelf room")
        return try homeRequire(controller.model.threads(room: room).first { $0.title == title }, title)
    }
    let aFirst = try thread(roomA, title: "ordinary")
    let aSecond = try thread(roomA, title: "@first single")
    let aDeleted = try thread(roomA, title: "@outside ignored")
    let bThread = try thread(roomB, title: "보존할 방")
    try signal("catalog-enable")
    try await waitFor { received("catalog-ready") }
    try select(roomA, in: page.rooms)
    showShelf(true)
    try select("alpha", in: page.shelf.members)
    try select(aFirst.id, in: page.shelf.threads)
    try await waitFor { received("catalog-held") }
    try select(aSecond.id, in: page.shelf.threads)
    try await waitFor { page.shelf.items.map(\.id) == ["guide-a"] }
    try signal("catalog-release")
    try await waitFor { received("catalog-finished") }
    await pause(0.05)
    try check(page.shelf.items.map(\.id) == ["guide-a"], "a previous thread cannot replace the selected thread list")
    try select(aFirst.id, in: page.shelf.threads)
    try await waitFor { page.shelf.items.map(\.id) == ["tool-a"] }
    try select(aDeleted.id, in: page.shelf.threads)
    try await waitFor { received("catalog-delete-held") }
    await controller.deleteThread(aDeleted.key)
    await controller.deleteThread(aDeleted.key)
    try await waitFor { page.shelf.status.stringValue.contains("스레드를 선택") }
    try signal("catalog-delete-release")
    try await waitFor { received("catalog-delete-finished") }
    try check(page.shelf.items.isEmpty && !page.shelf.refreshButton.isEnabled, "deleting the selected thread invalidates the shelf")
    try select(roomB, in: page.rooms)
    try check(page.shelf.items.isEmpty && !page.shelf.threads.itemArray.contains { $0.representedObject as? String == aFirst.id },
              "changing rooms lists only threads in the new room and starts without a selection")
    try select(bThread.id, in: page.shelf.threads)
    do {
        _ = try await controller.files.roomShelf(RoomShelfScope(roomID: roomB, employeeID: "default", threadID: bThread.id))
        throw TestFailure.assertion("the authenticated door must reject a known employee outside B")
    } catch FileTransferFailure.unavailable {}
    do {
        _ = try await controller.files.roomShelf(RoomShelfScope(roomID: roomB, employeeID: "alpha", threadID: aSecond.id))
        throw TestFailure.assertion("the authenticated door must reject another room's thread")
    } catch FileTransferFailure.unavailable {}
    let head = controller.client.store.settings.applied
    try select("beta", in: page.shelf.members)
    try await waitFor { page.shelf.items.map(\.id) == ["guide-b"] }
    try select("alpha", in: page.shelf.members)
    try await waitFor { page.shelf.items.map(\.id) == ["guide-b", "tool-b"] }
    try signal("catalog-revoke")
    page.shelf.refreshButton.performClick(nil)
    try await waitFor { page.shelf.items.map(\.id) == ["guide-b"] }
    let pinColumn = try homeRequire(page.shelf.table.tableColumns.first { $0.identifier.rawValue == "pin" },
                                    "shelf pin column")
    // The door now says whether each item is pinned (AC-W4-b): an unpinned item offers a pin button.
    let pinCell = try homeRequire(page.shelf.tableView(page.shelf.table, viewFor: pinColumn, row: 0) as? NSButton,
                                  "authenticated shelf pin button")
    try check(pinCell.title == "고정", "the authenticated catalog offers an unpinned item for pinning")
    try check(pinColumn.width >= pinCell.intrinsicContentSize.width, "the pin button fits in the shelf column")
    try check(page.shelf.items.allSatisfy { $0.pinned == false && $0.lastUsed == nil },
              "the catalog adds no usage data and nothing is pinned yet")
    print("ROOM_SHELF_UNKNOWN_PIN_AUTHENTICATED_PASS")
    let lastUsedColumn = try homeRequire(page.shelf.table.tableColumns.first { $0.identifier.rawValue == "lastUsed" },
                                         "shelf last used column")
    let lastUsedCell = try homeRequire(page.shelf.tableView(page.shelf.table, viewFor: lastUsedColumn, row: 0) as? NSTextField,
                                       "authenticated shelf last used cell")
    try check(lastUsedCell.stringValue == "확인되지 않음",
              "the authenticated catalog must display missing last used data as unknown")
    try check(lastUsedColumn.width >= lastUsedCell.intrinsicContentSize.width,
              "the unknown last used label fits in the shelf column")
    print("ROOM_SHELF_UNKNOWN_LAST_USED_AUTHENTICATED_PASS")
    try signal("catalog-error")
    page.shelf.refreshButton.performClick(nil)
    try await waitFor { page.shelf.status.stringValue.contains("조회하지 못했어요") }
    try check(page.shelf.table.numberOfRows == 0 && controller.client.store.settings.applied == head,
              "a provider failure discards the last successful list without writing")
    showShelf(false)
    print("ROOM_SHELF_AUTHENTICATED_LOOPBACK_PASS")
}

@MainActor func roomShelfSettingsTests(_ page: RoomPermissionSettings) async throws {
    let shelf = page.shelf
    let roomA = Room(id: "room-a", title: "같은 제목", members: ["alpha", "beta", "missing"], lead: "beta")
    let roomB = Room(id: "room-b", title: "같은 제목", members: ["gamma"], lead: "gamma")
    let archived = Room(id: "room-c", title: "보관한 방", members: ["beta"], lead: "beta", archived: true)
    let roster = [
        Employee(id: "alpha", name: "가 직원", aliases: []),
        Employee(id: "beta", name: "나 직원", aliases: []),
        Employee(id: "gamma", name: "다 직원", aliases: []),
        Employee(id: "outside", name: "다른 직원", aliases: []),
    ]
    func refresh(_ connected: Bool, epoch: Int) {
        page.refresh(rooms: [roomA, roomB, archived], connected: connected, employees: roster, connectionEpoch: epoch) { room in
            [ConversationThread(key: ConversationKey(employee: room.id, thread: "thread-" + room.id),
                                title: "시험 스레드", preview: "", latestSeq: 1)]
        }
    }
    func select(_ popup: NSPopUpButton, _ index: Int) {
        popup.selectItem(at: index)
        _ = popup.sendAction(popup.action, to: popup.target)
    }
    func section(_ index: Int) {
        page.sections.selectedSegment = index
        _ = page.sections.sendAction(page.sections.action, to: page.sections.target)
    }

    var calls: [RoomShelfScope] = []
    var pending: [Int: CheckedContinuation<RoomShelfLookup, Error>] = [:]
    shelf.query = { scope in
        let index = calls.count
        calls.append(scope)
        return try await withCheckedThrowingContinuation { pending[index] = $0 }
    }
    defer {
        section(0)
        shelf.query = nil
        for continuation in pending.values { continuation.resume(returning: .unsupported) }
    }
    func resolve(_ index: Int, _ result: RoomShelfLookup) {
        pending.removeValue(forKey: index)?.resume(returning: result)
    }
    func fail(_ index: Int) {
        pending.removeValue(forKey: index)?.resume(throwing: GateFailure.notConnected)
    }

    refresh(true, epoch: 1)
    select(page.rooms, 0)
    try check(shelf.isHidden && calls.isEmpty, "room appearance does not fetch a hidden shelf")
    section(1)
    try check(calls.isEmpty && !shelf.refreshButton.isEnabled, "no lookup runs without a selected thread")
    select(shelf.threads, 1)
    try await waitFor { pending[0] != nil }
    try check(!shelf.isHidden && page.roomActions.isHidden && shelf.members.itemTitles == ["가 직원", "나 직원"] &&
              calls[0] == RoomShelfScope(roomID: roomA.id, employeeID: "beta", threadID: "thread-room-a"),
              "the shelf scopes the query to the room lead and known members")
    select(shelf.members, 0)
    try await waitFor { pending[1] != nil }
    let stale = RoomShelfItem(id: "stale", kind: .tool, title: "예전 결과", pinned: true, lastUsed: nil)
    resolve(0, .items([stale]))
    await pause(0.03)
    try check(shelf.table.numberOfRows == 0 && shelf.status.stringValue.contains("조회하는 중"),
              "late reply for a different member is discarded")
    let timestamp = Date(timeIntervalSince1970: 1_780_000_000)
    let tool = RoomShelfItem(id: "tool", kind: .tool, title: "정리 도구", pinned: true, lastUsed: timestamp)
    let book = RoomShelfItem(id: "guide", kind: .guidebook, title: "작업 절차", pinned: false, lastUsed: nil)
    let unknown = RoomShelfItem(id: "unknown", kind: .tool, title: "새 항목", pinned: nil, lastUsed: nil)
    resolve(1, .items([tool, book, unknown]))
    try await waitFor { shelf.table.numberOfRows == 3 }
    let cells = (0..<3).map { row in
        shelf.table.tableColumns.map { shelf.tableView(shelf.table, viewFor: $0, row: row) as? NSTextField }
    }
    try check(calls[1] == RoomShelfScope(roomID: roomA.id, employeeID: "alpha", threadID: "thread-room-a") &&
              cells[0].compactMap { $0?.stringValue } == ["정리 도구", "도구", "고정", timestamp.formatted(date: .numeric, time: .shortened)] &&
              cells[1].compactMap { $0?.stringValue } == ["작업 절차", "가이드북", "미고정", "확인되지 않음"] &&
              cells[2].compactMap { $0?.stringValue } == ["새 항목", "도구", "확인되지 않음", "확인되지 않음"] &&
              cells.flatMap { $0 }.allSatisfy { $0?.isEditable == false }, "shelf displays projected read-only item attributes")
    print("ROOM_SHELF_PIN_STATES_APP_PASS")

    shelf.refreshButton.performClick(nil)
    try await waitFor { pending[2] != nil }
    select(page.rooms, 1)
    select(shelf.threads, 1)
    try await waitFor { pending[3] != nil }
    try check(shelf.members.itemTitles == ["다 직원"] &&
              calls[3] == RoomShelfScope(roomID: roomB.id, employeeID: "gamma", threadID: "thread-room-b"), "duplicate room titles keep distinct IDs")
    fail(2)
    await pause(0.03)
    try check(shelf.table.numberOfRows == 0 && shelf.status.stringValue.contains("조회하는 중"), "late failure from another room stays discarded")
    resolve(3, .unsupported)
    try await waitFor { shelf.status.stringValue.contains("지원하지 않아요") }
    try check(shelf.table.numberOfRows == 0, "unsupported result has no rows")

    shelf.refreshButton.performClick(nil)
    try await waitFor { pending[4] != nil }
    resolve(4, .items([]))
    try await waitFor { shelf.status.stringValue.contains("항목이 없어요") }
    shelf.refreshButton.performClick(nil)
    try await waitFor { pending[5] != nil }
    fail(5)
    try await waitFor { shelf.status.stringValue.contains("조회하지 못했어요") && shelf.refreshButton.isEnabled }

    shelf.refreshButton.performClick(nil)
    try await waitFor { pending[6] != nil }
    refresh(false, epoch: 1)
    try check(shelf.table.numberOfRows == 0 && !shelf.refreshButton.isEnabled && shelf.status.stringValue.contains("서버에 연결되지"),
              "disconnect clears rows and disables refreshing")
    refresh(true, epoch: 2)
    try await waitFor { pending[7] != nil }
    resolve(6, .items([stale]))
    await pause(0.03)
    try check(shelf.table.numberOfRows == 0 && shelf.status.stringValue.contains("조회하는 중"), "response from the prior connection is discarded")
    resolve(7, .items([book]))
    try await waitFor { shelf.table.numberOfRows == 1 }
    select(page.rooms, 2)
    try check(!shelf.members.isEnabled && !shelf.refreshButton.isEnabled && shelf.table.numberOfRows == 0 && calls.count == 8,
              "archived rooms never load an agent shelf")
    print("ROOM_SHELF_PROJECTION_APP_PASS")
}

/// AC-W4-d: the pin buttons of the room shelf, through the real table, the real gate and its journal.
@MainActor func roomShelfPinsNetwork(_ args: [String]) async throws {
    let fixture = URL(fileURLWithPath: args[2])
    let store = try LocalStore(directory: fixture.appendingPathComponent("app"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    defer { client.stop() }
    let controller = try testConversation(client: client)
    let view = ConversationView(controller: controller)
    try client.pair(address: args[3], code: args[4], device: "isolated pin shelf")
    try await waitFor { controller.canSend && controller.model.groups.count == 1 && controller.model.messages.count == 1 }
    let settings = PetSettingsWindow()
    let page = settings.roomPermissions
    page.bind(view)
    page.sections.selectedSegment = 1
    _ = page.sections.sendAction(page.sections.action, to: page.sections.target)
    let shelf = page.shelf

    func use(_ mode: String) async throws {
        try Data().write(to: fixture.appendingPathComponent("use-" + mode))
        try await waitFor { FileManager.default.fileExists(atPath: fixture.appendingPathComponent("ready-" + mode).path) }
    }
    func pinButtons() -> [NSButton] {
        let column = shelf.table.column(withIdentifier: NSUserInterfaceItemIdentifier("pin"))
        return (0..<shelf.table.numberOfRows).compactMap { shelf.table.view(atColumn: column, row: $0, makeIfNecessary: true) as? NSButton }
    }
    func titles() -> [String] { pinButtons().map(\.title) }

    try await use("initial")
    let thread = try homeRequire(shelf.threads.itemArray.first { $0.title == "첫 조회 스레드" }, "thread")
    shelf.threads.select(thread)
    _ = shelf.threads.sendAction(shelf.threads.action, to: shelf.threads.target)
    try await waitFor { shelf.items.map(\.id) == ["sample-tool", "sample-guide"] }
    try check(shelf.items.map(\.pinned) == [false, false] && titles() == ["고정", "고정"],
              "AC-W4-d every item the door lists shows an unpinned state and a pin button")

    // Pin the tool with the real button; the list is read again and shows the new state.
    pinButtons()[0].performClick(nil)
    try await waitFor { shelf.items.map(\.pinned) == [true, false] && shelf.status.stringValue.isEmpty }
    try check(titles() == ["고정 해제", "고정"], "AC-W4-d the list was read again after the pin")
    try await use("pinned-once")                                   // the gate side asserts: one PUT row, tool pinned

    // A failing door leaves the state as it was and says so.
    try await use("failing")
    pinButtons()[1].performClick(nil)
    try await waitFor { shelf.status.stringValue.contains("고정을 바꾸지 못했어요") }
    try check(shelf.items.map(\.pinned) == [true, false] && titles() == ["고정 해제", "고정"] && shelf.items.count == 2,
              "AC-W4-d a refused pin changes nothing on screen")
    try await use("recover")
    shelf.refreshButton.performClick(nil)
    try await waitFor { shelf.items.map(\.pinned) == [true, false] && shelf.status.stringValue.isEmpty }

    // Unpin the tool (DELETE) with the real button.
    pinButtons()[0].performClick(nil)
    try await waitFor { shelf.items.map(\.pinned) == [false, false] && shelf.status.stringValue.isEmpty }
    try await use("unpinned")                                      // the gate side asserts: the DELETE row, nothing pinned

    // A door that does not say whether items are pinned gets no buttons at all.
    let real = try homeRequire(shelf.query, "shelf query")
    shelf.query = { scope in
        guard case .items(let rows) = try await real(scope) else { return .unsupported }
        return .items(rows.map { RoomShelfItem(id: $0.id, kind: $0.kind, title: $0.title, pinned: nil, lastUsed: nil) })
    }
    try await waitFor { shelf.items.count == 2 && shelf.items.allSatisfy { $0.pinned == nil } }
    try check(pinButtons().isEmpty && shelf.table.numberOfRows == 2, "AC-W4-d no pinned field: zero pin buttons")
    shelf.query = real
    try await waitFor { shelf.items.map(\.pinned) == [false, false] }
    try await use("done")
    print("ROOM_SHELF_PINS_APPKIT_PASS")
}
