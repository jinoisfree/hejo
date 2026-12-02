import AppKit

/// AT-SV-20..28: the guidebook-and-tool window and the employee card. Fake roster and fake lists only.
private func entry(_ id: String, _ title: String, _ what: String, _ when: String, easy: Bool = true) -> [String: Any] {
    ["id": id, "easy": easy, "title": title, "what": what, "when": when]
}
private func sampleDocument() -> [String: Any] {
    func cell(_ id: String, _ kind: String, _ title: String, _ what: String, _ when: String, tools: [String], sets: [String]) -> [String: Any] {
        entry(id, title, what, when).merging(["kind": kind, "tools": tools, "toolsets": sets]) { $1 }
    }
    func tool(_ id: String, _ cell: String, _ title: String, _ what: String, easy: Bool = true) -> [String: Any] {
        entry(id, title, what, easy ? "필요할 때 꺼내요." : "", easy: easy).merging(["cell": cell]) { $1 }
    }
    func book(_ id: String, _ origin: String, _ title: String, _ what: String, _ when: String, easy: Bool = true) -> [String: Any] {
        entry(id, title, what, when, easy: easy).merging(["origin": origin]) { $1 }
    }
    return [
        "version": 1,
        "cells": [
            cell("cell-a", "pack", "달력 칸", "달력을 다뤄요.", "일정이 필요할 때요.", tools: ["tool-1", "tool-2"], sets: ["core-x"]),
            cell("cell-b", "pack", "편지 칸", "편지를 다뤄요.", "편지가 필요할 때요.", tools: ["tool-3"], sets: []),
            cell("cell-g", "guide", "개인 칸", "개인 일을 도와요.", "개인 일을 맡길 때요.", tools: [], sets: ["core-x"]),
        ],
        "tools": [tool("tool-1", "cell-a", "일정 보기", "일정을 찾아 읽어요."),
                  tool("tool-2", "cell-a", "tool-2", "Original tool words.", easy: false),
                  tool("tool-3", "cell-b", "편지 읽기", "받은 편지를 읽어요.")],
        "toolsets": [entry("core-x", "기억 노트", "배운 것을 기억해 두어요.", "나중에도 기억해야 할 때요.")],
        "guidebooks": [book("book-ours", "shelf", "회사 편지 다루기", "회사 편지를 읽고 답장을 써요.", "편지를 읽을 때요."),
                       book("book-hermes", "hermes", "표 다루기", "표를 읽고 고쳐요.", "표를 다룰 때요."),
                       book("book-staff", "staff", "book-staff", "Original staff words.", "", easy: false)],
        "employees": [
            ["id": "alpha", "access": ["cell-a", "cell-g"], "guidebooks": ["book-ours", "book-hermes"], "tools": ["tool-1", "tool-2"], "toolsets": ["core-x"]],
            ["id": "beta", "access": ["cell-b"], "guidebooks": ["book-ours", "book-staff"], "tools": ["tool-3"], "toolsets": []],
        ],
    ]
}
@MainActor private func allViews(_ root: NSView) -> [NSView] { [root] + root.subviews.flatMap(allViews) }
@MainActor private func fields(_ root: NSView) -> [NSTextField] { allViews(root).compactMap { $0 as? NSTextField } }
@MainActor private func strings(_ root: NSView) -> [String] { fields(root).map(\.stringValue).filter { !$0.isEmpty } }
@MainActor private func rows(_ root: NSView) -> [ShelfRowView] { allViews(root).compactMap { $0 as? ShelfRowView } }
@MainActor private func row(_ root: NSView, titled title: String) throws -> ShelfRowView {
    guard let found = rows(root).first(where: { strings($0).first == title }) else { throw TestFailure.assertion("AT-SV row \(title) missing in \(strings(root))") }
    return found
}
@MainActor private func headings(_ column: ShelfColumn) -> [String] {
    column.items.filter { !($0 is ShelfRowView) }.compactMap { strings($0).first }
}
@MainActor private func directoryState(_ url: URL) -> [String] {
    let names = (FileManager.default.enumerator(at: url, includingPropertiesForKeys: [.contentModificationDateKey])?.allObjects as? [URL] ?? [])
    return names.map { $0.path + String(describing: (try? $0.resourceValues(forKeys: [.contentModificationDateKey]))?.contentModificationDate) }.sorted()
}
/// No label may be taller than its box, nor stick out of the window.
@MainActor private func assertNoClipping(_ window: NSWindow, _ label: String) throws {
    guard let content = window.contentView else { return }
    content.layoutSubtreeIfNeeded()
    for field in fields(content) where !field.stringValue.isEmpty {
        let needed = field.cell?.cellSize(forBounds: NSRect(x: 0, y: 0, width: field.frame.width, height: .greatestFiniteMagnitude)).height ?? 0
        try check(field.frame.height + 1 >= needed, "AT-SV-28 \(label): '\(field.stringValue.prefix(24))' is cut off (\(field.frame.height) < \(needed))")
        let corner = field.convert(NSPoint(x: field.bounds.maxX, y: 0), to: content).x
        try check(corner <= content.bounds.width + 1, "AT-SV-28 \(label): '\(field.stringValue.prefix(24))' leaves the window")
    }
}
@MainActor private func capture(_ window: NSWindow, to url: URL, dark: Bool) async throws {
    window.appearance = NSAppearance(named: dark ? .darkAqua : .aqua)
    window.orderFrontRegardless()
    await pause(0.4)
    guard let view = window.contentView, let bitmap = view.bitmapImageRepForCachingDisplay(in: view.bounds) else { throw TestFailure.assertion("AT-SV-28 bitmap unavailable") }
    view.layoutSubtreeIfNeeded(); view.cacheDisplay(in: view.bounds, to: bitmap)
    try bitmap.representation(using: .png, properties: [:])!.write(to: url)
    window.orderOut(nil)
}

private func mark(_ text: String) { FileHandle.standardError.write(Data(("SHELF-MARK "+text+"\n").utf8)) }
@MainActor func shelfTests(outputDirectory: URL? = nil) async throws {
    let directory = FileManager.default.temporaryDirectory.appendingPathComponent("sv-" + UUID().uuidString)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    defer { try? FileManager.default.removeItem(at: directory) }
    let store = try LocalStore(directory: directory), controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
    defer { controller.client.stop() }
    controller.receive(["type": "roster", "employees": [
        ["id": "alpha", "name": "가짜 직원", "aliases": ["가짜", "첫째"], "avatar_custom": false],
        ["id": "beta", "name": "다른 직원", "aliases": [], "avatar_custom": false],
        ["id": "gamma", "name": "문서에 없는 직원", "aliases": [], "avatar_custom": false]]])
    controller.model.toggleSection(nil)
    let shelf = controller.shelf
    var frames: [[String: Any]] = []
    controller.shelfSender = { frames.append($0) }
    var opened: [String] = []
    let people = controller.shelfPeople { opened.append($0) }
    func answer(_ document: [String: Any]? = nil, ok: Bool = true, reason: String? = nil) throws {
        guard let ref = frames.last?["id"] as? String else { throw TestFailure.assertion("AT-SV no request to answer") }
        var frame: [String: Any] = ["v": 1, "type": "shelf_status", "ref": ref, "ok": ok]
        if let document { frame["document"] = document }
        if let reason { frame["reason"] = reason }
        controller.receive(frame)
    }
    let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"))
    let before = directoryState(directory)
    func ask() async throws { let count = frames.count; shelf.refresh(); try await waitFor(2) { frames.count == count + 1 } }

    mark("AT-SV-20")
    // AT-SV-20: the menu entry sits right below "내 캘린더"; opening asks once, "새로 고침" asks once more.
    let menu = AppDelegate().makeStatusMenu(), titles = menu.items.map(\.title)
    let calendarAt = titles.firstIndex(of: "내 캘린더")!
    try check(titles[calendarAt + 1] == "가이드북·도구" && menu.items[calendarAt + 1].action == #selector(AppDelegate.showShelf), "AT-SV-20 menu entry below 내 캘린더")
    let window = ShelfWindow(model: shelf, people: people)
    window.show()
    try await waitFor(2) { frames.count == 1 }
    try check(frames.count == 1 && frames[0]["type"] as? String == "shelf" && frames[0]["v"] as? Int == 1, "AT-SV-20 opening sends one shelf frame")
    let refresh = allViews(window.window.contentView!).compactMap { $0 as? NSButton }.first { $0.title == "새로 고침" }
    try check(refresh?.isEnabled == false, "AT-SV-20 refresh waits while loading")
    try answer(sampleDocument())
    try check(refresh?.isEnabled == true, "AT-SV-20 refresh is available after the answer")
    refresh?.performClick(nil)
    try await waitFor(2) { frames.count == 2 }
    try check(frames.count == 2 && frames[1]["type"] as? String == "shelf", "AT-SV-20 refresh sends one more shelf frame")
    try answer(sampleDocument())

    mark("AT-SV-21")
    // AT-SV-21: intro line, one row per guidebook with plain words, original name, where it comes from.
    let content = window.window.contentView!
    try check(strings(content).contains("에이전트는 일이 생기면 가이드북을 펴고, 창고에서 도구를 꺼내 써요."), "AT-SV-21 intro line")
    let picker = allViews(content).compactMap { $0 as? NSPopUpButton }.first
    try check(picker?.itemTitles == ["모든 에이전트", "가짜 직원", "다른 직원"], "AT-SV-21 employee choices \(picker?.itemTitles ?? [])")
    let ours = try row(content, titled: "회사 편지 다루기")
    try check(strings(ours) == ["회사 편지 다루기", "우리 선반", "회사 편지를 읽고 답장을 써요.", "언제? 편지를 읽을 때요.", "원래 이름 · book-ours"], "AT-SV-21 plain guidebook row \(strings(ours))")
    try check(strings(try row(content, titled: "표 다루기")).contains("Hermes 기본"), "AT-SV-21 Hermes origin")
    let staff = try row(content, titled: "book-staff")
    try check(strings(staff) == ["book-staff", "에이전트가 만든", "쉬운 설명 준비 중", "Original staff words."], "AT-SV-21 not-ready guidebook row keeps the original words \(strings(staff))")
    window.choose(tab: .tools)
    try check(headings(window.column) == ["달력 칸", "편지 칸", "Hermes 기본 도구"], "AT-SV-21 tools grouped by cell, Hermes tools last \(headings(window.column))")
    try check(strings(try row(window.window.contentView!, titled: "tool-2")).contains("쉬운 설명 준비 중"), "AT-SV-21 not-ready tool")

    mark("AT-SV-22")
    // AT-SV-22: choosing an employee keeps only what they can use; a photo opens that employee's card.
    window.choose(tab: .guidebooks); window.choose(employee: "alpha")
    try check(rows(window.window.contentView!).compactMap { strings($0).first } == ["표 다루기", "회사 편지 다루기"], "AT-SV-22 alpha guidebooks only \(rows(window.window.contentView!).compactMap { strings($0).first })")
    window.choose(tab: .tools)
    try check(headings(window.column) == ["달력 칸", "Hermes 기본 도구"], "AT-SV-22 alpha tools only")
    window.choose(employee: nil); window.choose(tab: .guidebooks)
    let photos = allViews(try row(window.window.contentView!, titled: "회사 편지 다루기")).compactMap { $0 as? ShelfAvatarButton }
    try check(photos.map(\.employee) == ["alpha", "beta"], "AT-SV-22 who can use it")
    photos[1].activate()
    try check(opened == ["beta"], "AT-SV-22 pressing a photo opens that card")

    mark("AT-SV-23")
    // AT-SV-23: the right-click menu starts with the card; one window per employee.
    var cardRequests: [String] = []
    view.onStaffCard = { cardRequests.append($0) }
    let menuItems = view.employeeMenu(row: view.rowIndex(for: "alpha")!).items
    try check(menuItems.first?.title == "에이전트 노트…", "AT-SV-23 first item")
    (menuItems.first as? RoomActionItem)?.trigger()
    try check(cardRequests == ["alpha"], "AT-SV-23 menu opens alpha's card")
    let cards = StaffCards(model: shelf, people: { people })
    let first = cards.show("alpha"), second = cards.show("alpha")
    try await waitFor(2) { frames.count == 4 }
    try check(first === second && cards.windows.count == 1, "AT-SV-23 one card window per employee")
    try check(frames.count == 4 && frames.allSatisfy { $0["type"] as? String == "shelf" }, "AT-SV-26 only shelf frames so far \(frames.count)")
    try answer(sampleDocument())
    let card = first.window.contentView!
    try check(strings(card).starts(with: ["가짜 직원", "별칭 · 가짜, 첫째", "들어갈 수 있는 창고 칸"]), "AT-SV-23 card head \(strings(card).prefix(4))")
    try check(headings(first.column) == ["들어갈 수 있는 창고 칸", "펼칠 수 있는 가이드북", "꺼낼 수 있는 도구", "달력 칸", "Hermes 기본 도구", "대화에 따라 더 적게 꺼낼 수도 있어요."],
              "AT-SV-23 three sections, tool groups, closing line \(headings(first.column))")
    try check(strings(card).contains("대화에 따라 더 적게 꺼낼 수도 있어요."), "AT-SV-23 closing line")
    try check(strings(card).contains("개인 칸") && strings(card).contains("달력 칸") && !strings(card).contains("편지 칸"), "AT-SV-23 alpha's cells")

    mark("AT-SV-24")
    // AT-SV-24: an employee the document does not know.
    let stranger = cards.show("gamma")
    try await waitFor(2) { frames.count == 5 }
    try answer(sampleDocument())
    try check(strings(stranger.window.contentView!) == ["문서에 없는 직원", "아직 이 에이전트의 정보가 없어요."], "AT-SV-24 unknown employee \(strings(stranger.window.contentView!))")

    mark("AT-SV-25")
    // AT-SV-25: the four states say exactly what the owner should read.
    shelf.forget()
    controller.shelfSender = nil
    shelf.refresh()
    try await waitFor(2) { shelf.state == .noConnection }
    try check(shelf.message == "서버와 연결되면 보여 줄게요." && strings(window.window.contentView!).contains("서버와 연결되면 보여 줄게요."), "AT-SV-25 no connection")
    controller.shelfSender = { frames.append($0) }
    try await ask()
    try answer(ok: false, reason: "unavailable")
    try check(shelf.message == "이 공항에는 아직 가이드북 목록이 없어요.", "AT-SV-25 unavailable")
    for reason in ["failed", "timeout", "invalid_response"] {
        try await ask()
        try answer(ok: false, reason: reason)
        try check(shelf.message == "목록을 가져오지 못했어요. 새로 고침을 눌러 주세요.", "AT-SV-25 \(reason)")
    }
    try await ask()
    controller.receive(["v": 1, "type": "error", "code": "unexpected_frame", "ref": frames.last?["id"] as? String as Any])
    try check(shelf.message == "서버의 hejo 문이 아직 이 기능을 몰라요. 서버 문을 갱신해 주세요.", "AT-SV-25 gate does not know the frame")
    try await ask()
    try answer(["version": 2])
    try check(shelf.message == "목록을 가져오지 못했어요. 새로 고침을 눌러 주세요.", "AT-SV-25 a document the app cannot read")
    try await ask()
    let stale = frames.last?["id"] as? String
    try await ask()
    controller.receive(["v": 1, "type": "shelf_status", "ref": stale as Any, "ok": true, "document": sampleDocument()])
    try check(shelf.state == .loading, "AT-SV-25 an older answer is ignored")
    try answer(sampleDocument())

    mark("AT-SV-26")
    // AT-SV-26: nothing but shelf frames, nothing written, nothing kept once the windows are closed.
    try check(frames.allSatisfy { $0["type"] as? String == "shelf" }, "AT-SV-26 only shelf frames")
    window.window.close(); first.window.close(); stranger.window.close()
    shelf.forget()
    try check(shelf.document == nil && shelf.state == .idle, "AT-SV-26 lists are forgotten")
    let after = directoryState(directory).filter { !$0.contains("/clipboard") }, kept = before.filter { !$0.contains("/clipboard") }
    try check(after == kept, "AT-SV-26 nothing written under the app folder; changed: \(Set(after).symmetricDifference(Set(kept)).sorted())")

    mark("AT-SV-27")
    // AT-SV-27
    let plist = try PropertyListSerialization.propertyList(from: Data(contentsOf: URL(fileURLWithPath: "Resources/Info.plist")), format: nil) as? [String: Any]
    try check(plist?["CFBundleShortVersionString"] as? String == "0.2.16" && plist?["CFBundleVersion"] as? String == "18", "AT-SV-27 version 0.2.16 build 18")

    mark("AT-SV-28")
    // AT-SV-28: captures, light and dark, with nothing cut off.
    let showcase = ShelfWindow(model: shelf, people: people), alpha = StaffCards(model: shelf, people: { people })
    try await ask()
    try answer(sampleDocument())
    let asked = frames.count
    let card2 = alpha.show("alpha")
    try await waitFor(2) { frames.count == asked + 1 }
    try answer(sampleDocument())
    for (window, name) in [(showcase.window, "shelf"), (card2.window, "card")] {
        for dark in [false, true] {
            window.appearance = NSAppearance(named: dark ? .darkAqua : .aqua)
            try assertNoClipping(window, "\(name) \(dark ? "dark" : "light")")
            if let outputDirectory {
                try FileManager.default.createDirectory(at: outputDirectory, withIntermediateDirectories: true)
                try await capture(window, to: outputDirectory.appendingPathComponent("\(name)-\(dark ? "dark" : "light").png"), dark: dark)
            }
        }
    }
    showcase.window.close(); card2.window.close()
    print("AT-SV-20..28 SHELF PASS")
}
