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

    try await seedProjectLayout(model, room: firstRoom, more: [otherRoom])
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
    let attachment = temporary.appendingPathComponent("검증.txt")
    try Data("격리 시험 파일".utf8).write(to: attachment)
    let buttons = view.subviews.compactMap { $0 as? ComposerButton }
    let attach = try homeRequire(buttons.first { $0.title == "첨부" }, "attach button")
    let send = try homeRequire(buttons.first { $0.title == "보내기" }, "send button")
    let mode = try homeRequire(view.subviews.compactMap { $0 as? ComposerModeTrack }.first, "composer modes")
    let faces = try homeRequire(homeDescendants(view, ComposerFaces.self).first?.enclosingScrollView, "mentions scroll")

    func resize(_ width: CGFloat, _ height: CGFloat, drawer: Bool) {
        let drawerWidth = drawer ? PetController.drawerWidth : 0
        window.setContentSize(CGSize(width: width + drawerWidth, height: height))
        view.drawerShownWidth = drawerWidth
        view.setDrawerState(open: drawer, chatExpanded: true)
        layout()
    }
    func checkLayout(_ label: String, attached: Bool, failure: Bool = false) throws {
        let body = view.history.frame
        try check(list.frame.maxX == body.minX && list.frame.maxY == view.bounds.maxY,
                  "\(label): separate list extends the full height of its own column")
        try check(list.frame.width >= 80 && body.width >= 160 && body.height >= 30 && view.editor.frame.width >= 70,
                  "\(label): both columns are usable")
        let composerFrames = [mode.frame, faces.frame, attach.frame, view.editor.frame, send.frame]
        try check(composerFrames.allSatisfy {
            $0.width >= 0 && $0.height >= 0 && $0.minX >= body.minX && $0.maxX <= body.maxX
                && $0.minY >= body.maxY && $0.maxY <= view.bounds.maxY
        }, "\(label): composer frames stay within and below the body column")
        try check(attach.frame.maxX <= view.editor.frame.minX && view.editor.frame.maxX <= send.frame.minX
                  && mode.frame.maxX <= faces.frame.minX, "\(label): input controls do not overlap")
        try check(view.drawerShownWidth == 0 || view.todoDrawer.frame.maxX == list.frame.minX,
                  "\(label): drawer ends at the list column")
        if attached {
            let chip = try homeRequire(homeDescendants(view, AttachmentChip.self).first, "attachment chip")
            let scroll = try homeRequire(chip.enclosingScrollView, "attachment scroll")
            try check(scroll.frame.minX >= body.minX && scroll.frame.maxX <= body.maxX
                      && scroll.frame.height >= 25 && scroll.frame.minY >= mode.frame.maxY
                      && scroll.frame.maxY <= min(attach.frame.minY, send.frame.minY),
                      "\(label): attachment fits between modes and editor")
        }
        if failure {
            let scroll = try homeRequire(view.failureBar.enclosingScrollView, "failure scroll")
            try check(!view.notice.stringValue.isEmpty && !scroll.isHidden && scroll.frame.height >= 28,
                      "\(label): failure and status are visible")
            try check(view.notice.frame.minX >= body.minX && view.notice.frame.maxX <= body.maxX
                      && view.notice.frame.minY >= body.maxY && view.notice.frame.maxY <= mode.frame.minY
                      && scroll.frame.minX >= body.minX && scroll.frame.maxX <= body.maxX
                      && scroll.frame.minY >= mode.frame.maxY && scroll.frame.maxY <= view.editor.frame.minY,
                      "\(label): status and failure use the body column without overlap")
        }
        try check(model.selected == key(1) && view.history.contents.map(\.id) == [key(1).thread]
                  && controller.draft.text == "분리된 답글 초안",
                  "\(label): resize preserves the selection and draft")
        print("TASK-02c layout \(label): list=\(list.frame) body=\(body) editor=\(view.editor.frame)")
    }

    view.setSidebarWidth(ConversationSidebar.expandedWidth)
    for width in [CGFloat(900), PetLayout.minimumChatSize.width] {
        for drawer in [false, true] {
            resize(width, 620, drawer: drawer)
            try checkLayout("\(Int(width)) drawer=\(drawer) plain", attached: false)
            controller.addAttachments([attachment])
            layout()
            try checkLayout("\(Int(width)) drawer=\(drawer) attached", attached: true)
            if drawer { try capture("room-layout-\(Int(width))-drawer.png") }
            controller.removeAttachment(attachment)
        }
    }
    resize(PetLayout.minimumChatSize.width, PetLayout.minimumChatSize.height, drawer: true)
    controller.addAttachments([attachment])
    layout()
    try checkLayout("minimum height with drawer and attachment", attached: true)
    try capture("room-layout-minimum.png")
    controller.removeAttachment(attachment)

    controller.setText(String(repeating: "x", count: 66_000))
    await controller.sendCurrent()
    try check(controller.shownFailures.count == 1, "local validation failure populates the real failure view")
    controller.setText("분리된 답글 초안")
    controller.addAttachments([attachment])
    resize(PetLayout.minimumChatSize.width, 620, drawer: true)
    try checkLayout("minimum width with status, failure and attachment", attached: true, failure: true)
    try capture("room-layout-failure.png")

    view.chooseEmployee("alpha")
    layout()
    try check(list.isHidden && mode.frame.minX == view.history.frame.minX + 10 &&
              view.editor.frame.minX == view.history.frame.minX + 70, "DM keeps its unsplit composer offsets")
    view.chooseHome()
    layout()
    try check(list.isHidden && mode.frame.minX == view.history.frame.minX + 10 &&
              view.editor.frame.minX == view.history.frame.minX + 70, "home keeps its unsplit composer offsets")
    print("AT-PD-01C APPKIT PASS: rooms=2 uniqueThreads=1000 duplicateTitles=2 selectedKey=matched emptyResults=0")
}
