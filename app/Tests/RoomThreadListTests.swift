import AppKit

/// TASK-02c. Drive the native room and thread tables against an isolated conversation replica.
@MainActor func roomThreadListTests(outputDirectory: URL? = nil) async throws {
    let temporary = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: temporary) }
    let store = try LocalStore(directory: temporary)
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let model = controller.model
    let firstRoom = "11111111-1111-4111-8111-111111111111"
    let otherRoom = "22222222-2222-4222-8222-222222222222"
    let roster: [[String: Any]] = [
        ["id": "alpha", "name": "시험 직원 A", "aliases": []],
        ["id": "beta", "name": "시험 직원 B", "aliases": []]
    ]
    try await client.receive(["v": 1, "type": "welcome", "device_id": "fixture-device", "head_seq": 0,
                              "gate_version": "fixture", "employees": roster, "rooms": []])
    try await client.receive(["v": 1, "type": "sync_done", "ref": "fixture", "through": 0, "more": false])

    func apply(_ payload: [String: Any]) throws {
        let frame = payload.merging(["v": 1, "seq": store.settings.applied + 1]) { _, value in value }
        try store.append(frame)
        controller.receive(frame)
    }
    func key(_ index: Int, room: String = firstRoom) -> ConversationKey {
        let thread = String(format: "33333333-3333-4333-8333-%012d", index)
        return ConversationKey(employee: room, thread: thread)
    }
    func post(_ text: String, to key: ConversationKey, reply: Bool = false) throws {
        try apply(["type": "message", "msg_id": UUID().uuidString.lowercased(), "employee": "alpha",
                   "room": key.employee, "thread": key.thread, "role": reply ? "employee" : "owner",
                   "text": text, "files": [], "buttons": [], "ts": "2026-01-01T00:00:00Z"])
    }
    func load(_ indices: Range<Int>) throws {
        for index in indices {
            try post(index < 2 ? "같은 제목" : "시험 스레드 \(index)", to: key(index))
            if index < 2 { try post("목록검증 보고 \(index)", to: key(index), reply: true) }
        }
    }
    for (id, title) in [(firstRoom, "프로젝트 A"), (otherRoom, "프로젝트 B")] {
        try apply(["type": "room", "room": ["id": id, "title": title, "members": ["alpha", "beta"],
                                            "lead": "alpha", "archived": false]])
    }
    try post("목록검증 다른 방 전용", to: key(0, room: otherRoom))
    try load(0..<500)
    let section = model.sidebar.zone(firstRoom)
    if model.sidebar.sections.first(where: { $0.id == section })?.open != true {
        model.toggleSection(section)
    }

    let view = ConversationView(controller: controller, clipboardArea: temporary.appendingPathComponent("Clipboard"))
    view.reduceMotion = { true }
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 900, height: 620),
                          styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.backgroundColor = .windowBackgroundColor
    window.contentView = view
    if outputDirectory != nil { window.orderFrontRegardless() }
    defer { window.orderOut(nil); client.stop() }

    let list = view.roomThreadList
    func layout() { view.layoutSubtreeIfNeeded(); list.layoutSubtreeIfNeeded() }
    func roomRow(_ room: String) throws -> Int {
        try homeRequire(view.sidebarRows.firstIndex { $0.id == room }, "room must be in navigation")
    }
    func selectRoom(_ room: String) throws {
        view.employeeTable.selectRowIndexes(IndexSet(integer: try roomRow(room)), byExtendingSelection: false)
        layout()
        try check(model.selectionIdentity == room, "sidebar selection follows the room key")
    }
    func selectThread(_ key: ConversationKey) throws {
        let row = try homeRequire(list.rows.firstIndex { $0.key == key }, "thread row must be present")
        list.table.scrollRowToVisible(row)
        list.table.selectRowIndexes(IndexSet(integer: row), byExtendingSelection: false)
        layout()
        try check(model.selected == key && controller.composeKey == key, "selected row and composer use the thread key")
        try check(view.history.contents.map(\.id) == [key.thread], "only the selected thread appears in the body")
    }
    func query(_ value: String) {
        list.search.stringValue = value
        list.controlTextDidChange(Notification(name: NSControl.textDidChangeNotification, object: list.search))
        layout()
    }
    func capture(_ name: String) throws {
        guard let outputDirectory else { return }
        try FileManager.default.createDirectory(at: outputDirectory, withIntermediateDirectories: true)
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "capture window bitmap")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        let data = try homeRequire(bitmap.representation(using: .png, properties: [:]), "encode window PNG")
        try data.write(to: outputDirectory.appendingPathComponent(name))
    }

    try selectRoom(firstRoom)
    try check(list.table.numberOfRows == 500 && !list.isHidden && !view.history.isHidden,
              "room list and body are both visible before selection")
    try check(list.frame.maxX == view.history.frame.minX && view.history.frame.width > list.frame.width,
              "list and body are laid out side by side")
    try selectThread(key(0))
    let bodyTexts = view.history.contents.flatMap { $0.top + ($0.replies ?? []) }.compactMap { piece -> String? in
        if case .post(let post) = piece { return post.text.string }
        return nil
    }
    try check(bodyTexts.contains { $0.contains("목록검증 보고 0") }
              && !bodyTexts.contains { $0.contains("목록검증 보고 1") }, "body content matches the selected duplicate title")
    var batchError: Error?
    view.performUpdates {
        do { try load(500..<1000) } catch { batchError = error }
    }
    if let batchError { throw batchError }
    layout()
    let loadedKeys = list.rows.map(\.key)
    try check(list.table.numberOfRows == 1000 && Set(loadedKeys) == Set((0..<1000).map { key($0) }),
              "all 1,000 keys are present exactly once after additional frames")
    try check(list.rows.indices.contains(list.table.selectedRow) && list.rows[list.table.selectedRow].key == key(0) && model.selected == key(0),
              "additional frames preserve selection")
    let viewport = try homeRequire(list.table.enclosingScrollView, "native list scroll view")
    for target in stride(from: 0, to: loadedKeys.count, by: 40) {
        list.table.scrollRowToVisible(target)
        layout()
        try check(list.table.rows(in: viewport.documentVisibleRect).contains(target), "native scrolling reaches row \(target)")
        let cell = list.table.view(atColumn: 0, row: target, makeIfNecessary: true) as? NSTextField
        try check(cell?.stringValue.hasPrefix(list.rows[target].title) == true, "reused row has the correct title")
    }
    list.table.scrollRowToVisible(999)
    try check(list.table.rows(in: viewport.documentVisibleRect).contains(999), "last row reached")

    query("목록검증")
    try check(Set(list.rows.map(\.key)) == Set([key(0), key(1)]) && list.rows.allSatisfy { $0.title == "같은 제목" },
              "room search keeps both same-title keys and excludes the other room")
    try selectThread(key(1))
    try capture("room-search.png")
    try check(view.closeSearchIfOpen(), "search can be cleared through the workspace action")
    layout()
    try check(list.table.numberOfRows == 1000 && list.rows.indices.contains(list.table.selectedRow)
              && list.rows[list.table.selectedRow].key == key(1)
              && view.history.contents.map(\.id) == [key(1).thread], "clearing search keeps the selected row and body")
    try capture("room-list.png")
    query("없는 검색어")
    try check(list.table.numberOfRows == 0 && list.table.selectedRow == -1 && !list.isHidden && !view.history.isHidden,
              "no matches leave an empty list beside the current body")
    try capture("room-empty.png")

    controller.setText("분리된 답글 초안")
    try selectRoom(otherRoom)
    try check(list.search.stringValue.isEmpty && list.rows.map(\.key) == [key(0, room: otherRoom)] &&
              list.table.selectedRow == -1 && model.selected?.employee == otherRoom &&
              !view.history.contents.contains { $0.id == key(1).thread }, "room switch clears filter, old row and old body")
    try selectRoom(firstRoom)
    try check(list.table.selectedRow == -1 && !view.history.contents.contains { $0.id == key(1).thread },
              "returning to the room does not silently select the prior thread")
    try selectThread(key(1))
    try check(controller.draft.text == "분리된 답글 초안", "explicit selection finds the original reply draft")
    print("AT-PD-01C APPKIT PASS: rooms=2 uniqueThreads=1000 duplicateTitles=2 selectedKey=matched emptyResults=0")
}
