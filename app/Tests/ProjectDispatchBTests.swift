import AppKit

/// AC-PD-03D·03E·03F·03G (B 화면). Fake roster, fake shelf lists and a fake brain document only.
/// `projectDispatchBUnitTests` runs offline with injected frames; `projectDispatchBNetwork` drives the real gate
/// started by Tests/project_dispatch_b_fixture.py (a fake `hermes-shelf` and a fake brain service stand in).

@MainActor private func pdbViews(_ root: NSView) -> [NSView] { [root] + root.subviews.flatMap(pdbViews) }
@MainActor private func pdbStrings(_ root: NSView) -> [String] {
    pdbViews(root).compactMap { ($0 as? NSTextField)?.stringValue }.filter { !$0.isEmpty }
}
@MainActor private func pdbMenuTitles(_ menu: NSMenu) -> [String] {
    menu.items.flatMap { [$0.title] + ($0.submenu.map(pdbMenuTitles) ?? []) }
}
private func pdbMark(_ text: String) { FileHandle.standardError.write(Data(("PDB-MARK " + text + "\n").utf8)) }

private let pdbForbiddenScreens = ["가이드북·도구", "가이드북", "작업실", "방 권한", "권한 프롬프트", "위임", "선반 고정", "고정한 선반"]

/// The composer facts line: values, then nothing cut off, nothing overlapping, inside the composer and the view.
@MainActor func pdbCheckComposerFacts(_ view: ConversationView, model expectedModel: String, effort expectedEffort: String, _ label: String) throws {
    view.layoutSubtreeIfNeeded()
    let row = view.composerFacts
    row.layoutSubtreeIfNeeded()
    try check(!row.isHidden, "03D \(label): facts line is shown")
    try check(view.history.frame.height >= ComposerFactsRow.bodyMinimum, "03D \(label): the body keeps its minimum \(view.history.frame)")
    try check(row.facts.permission == "미확인" && row.facts.context == "미확인" && row.facts.folder == "미확인",
              "03D \(label): permission, context and folder are 미확인 \(row.readings)")
    try check(row.facts.model == expectedModel && row.facts.effort == expectedEffort,
              "03D \(label): model/effort \(row.facts.model)/\(row.facts.effort) expected \(expectedModel)/\(expectedEffort)")
    let all = pdbStrings(view).joined(separator: "\n")
    for guess in ["Full access", "Full Access", "전체 접근", "읽기 전용", "Read only", "Workspace write"] {
        try check(!all.contains(guess), "03D \(label): no guessed permission value '\(guess)'")
    }
    try check(!pdbViews(view).contains { ($0 as? ComposerButton)?.symbol?.contains("mic") == true || $0.accessibilityLabel()?.contains("마이크") == true },
              "03D \(label): no microphone")
    try check(row.frame.width > 0 && row.frame.height > 0 && view.bounds.insetBy(dx: -0.5, dy: -0.5).contains(row.frame),
              "03D \(label): facts line inside the window \(row.frame) in \(view.bounds)")
    var boxes: [(String, CGRect)] = []
    for item in ComposerFactsRow.items {
        let field = try homeRequire(row.labels[item.key], "label \(item.key)")
        let needed = field.cell?.cellSize(forBounds: NSRect(x: 0, y: 0, width: field.frame.width, height: .greatestFiniteMagnitude)).height ?? 0
        try check(field.frame.height + 0.5 >= needed && field.frame.width > 0, "03D \(label): '\(field.stringValue.prefix(24))' cut off \(field.frame) needs \(needed)")
        try check(field.maximumNumberOfLines == 1 && field.lineBreakMode == .byTruncatingMiddle && field.cell?.usesSingleLineMode == true,
                  "03D \(label): \(item.key) is one line shortened in the middle")
        let whole = item.name + ": " + row.value(item.key)
        try check(field.toolTip == whole && field.accessibilityLabel() == whole, "03D \(label): \(item.key) help and accessibility name carry the whole value")
        try check(row.bounds.insetBy(dx: -0.5, dy: -0.5).contains(field.frame), "03D \(label): '\(field.stringValue)' leaves the line \(field.frame) \(row.bounds)")
        boxes.append((item.key, field.frame))
        if let icon = row.icons[item.key] { boxes.append((item.key + "-icon", icon.frame)) }
    }
    for (index, first) in boxes.enumerated() {
        for second in boxes[(index + 1)...] {
            try check(!first.1.insetBy(dx: 0.5, dy: 0.5).intersects(second.1.insetBy(dx: 0.5, dy: 0.5)), "03D \(label): \(first.0) overlaps \(second.0)")
        }
    }
    let controls = view.subviews.compactMap { $0 as? ComposerButton }.filter { !$0.isHidden && $0.frame.width > 0 }.map(\.frame) + [view.editor.frame]
    for frame in controls where frame.width > 0 && frame.height > 0 {
        try check(!frame.insetBy(dx: 0.5, dy: 0.5).intersects(row.frame.insetBy(dx: 0.5, dy: 0.5)), "03D \(label): facts line overlaps a composer control \(frame) \(row.frame)")
    }
}

private func pdbShelfDocument() -> [String: Any] {
    func entry(_ id: String, _ title: String) -> [String: Any] { ["id": id, "easy": true, "title": title, "what": title + " 설명", "when": "필요할 때요."] }
    return [
        "version": 1,
        "cells": [entry("cell-a", "가짜 칸 A").merging(["kind": "pack", "tools": ["tool-a"], "toolsets": []]) { $1 },
                  entry("cell-b", "가짜 칸 B").merging(["kind": "pack", "tools": ["tool-b"], "toolsets": []]) { $1 }],
        "tools": [entry("tool-a", "가짜 도구 A").merging(["cell": "cell-a"]) { $1 }, entry("tool-b", "가짜 도구 B").merging(["cell": "cell-b"]) { $1 }],
        "toolsets": [entry("core-a", "가짜 기본 도구 A")],
        "guidebooks": [entry("skill-a", "가짜 스킬 A").merging(["origin": "shelf"]) { $1 }, entry("skill-b", "가짜 스킬 B").merging(["origin": "staff"]) { $1 }],
        "employees": [["id": "alpha", "access": ["cell-a"], "guidebooks": ["skill-a"], "tools": ["tool-a"], "toolsets": ["core-a"]],
                      ["id": "beta", "access": ["cell-b"], "guidebooks": ["skill-b"], "tools": ["tool-b"], "toolsets": []]],
    ]
}

/// What one staff settings window shows for alpha; none of beta's entries.
@MainActor func pdbCheckAlphaCard(_ card: StaffCardWindow, _ label: String) throws {
    let text = pdbStrings(card.window.contentView!)
    try check(text.contains(StaffCardWindow.skillsHeading) && text.contains(StaffCardWindow.toolsHeading), "03E \(label): 스킬·도구 headings \(text)")
    try check(text.contains("가짜 스킬 A") && text.contains("가짜 도구 A") && text.contains("가짜 기본 도구 A"), "03E \(label): alpha's skill and tools \(text)")
    try check(!text.contains { $0.contains("가짜 스킬 B") || $0.contains("가짜 도구 B") || $0.contains("가짜 칸 B") }, "03E \(label): no other employee's entries")
    try check(!text.contains { $0.contains("가이드북") }, "03E \(label): the screen says 스킬, never 가이드북")
    for origin in ShelfModel.origins.values {
        try check(!text.contains(origin), "03E \(label): no source shelf label '\(origin)'")
    }
}

@MainActor func projectDispatchBUnitTests(resourceDirectory: URL? = nil) async throws {
    let directory = FileManager.default.temporaryDirectory.appendingPathComponent("pdb-" + UUID().uuidString)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    defer { try? FileManager.default.removeItem(at: directory) }
    let store = try LocalStore(directory: directory), controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
    defer { controller.client.stop() }
    controller.receive(["type": "roster", "employees": [
        ["id": "alpha", "name": "가짜 직원 A", "aliases": ["가짜"], "avatar_custom": false],
        ["id": "beta", "name": "가짜 직원 B", "aliases": [], "avatar_custom": false],
        ["id": "gamma", "name": "가짜 직원 C", "aliases": [], "avatar_custom": false]]])
    controller.model.toggleSection(nil)

    pdbMark("03D unit")
    try check(ComposerFacts() == ComposerFacts(brain: nil) && ComposerFacts().model == "미확인" && ComposerFacts().effort == "미확인",
              "03D no brain → 미확인")
    let known = ComposerFacts(brain: AgentBrain(provider: "fake", model: "fake-model-1", effort: "high"))
    try check(known.model == "fake-model-1" && known.effort == "high" && known.permission == "미확인" && known.context == "미확인" && known.folder == "미확인",
              "03D brain → model/effort only")
    try check(ComposerFacts(brain: AgentBrain(provider: "fake", model: "fake-model-2", effort: nil)).effort == "미확인", "03D no effort → 미확인")
    try check(GateClient.readFeatures == ["shelf", "agent_management"] && !GateClient.features.contains("shelf"),
              "03D/03E read-only features requested next to the existing list")
    try check(controller.composerFacts(for: "alpha") == ComposerFacts(), "03D before any document everything is 미확인")
    let longBrain = AgentBrain(provider: "fake", model: String(repeating: "W", count: 180), effort: String(repeating: "W", count: 32))
    for compact in [true, false] {
        for width: CGFloat in [171, 272, 450, 700] {
            let heights = Set([nil, AgentBrain(provider: "fake", model: "fake-model-1", effort: "high"), longBrain].map { brain -> CGFloat in
                let row = ComposerFactsRow(frame: .zero); row.compact = compact; row.facts = ComposerFacts(brain: brain)
                return row.height(forWidth: width)
            })
            try check(heights.count == 1, "03D facts height at \(width) compact=\(compact) is the same for every value \(heights)")
        }
    }
    let long = ComposerFactsRow(frame: NSRect(x: 0, y: 0, width: 171, height: 40)); long.compact = true
    long.facts = ComposerFacts(brain: longBrain); long.layout()
    try check(long.labels["model"]?.toolTip == "모델: " + longBrain.model && long.labels["effort"]?.accessibilityLabel() == "추론: " + longBrain.effort!
              && (long.labels["model"]?.frame.width ?? 999) <= 171 && long.labels["model"]?.lineBreakMode == .byTruncatingMiddle,
              "03D a 180-character model is shortened in the middle and kept whole in help and accessibility")
    pdbMark("03D minimum window")
    try check(PetLayout.minimumChatSize == CGSize(width: 360, height: 219), "03D new fixed minimum window 360×219")
    try check(PetLayout.restoredHeight(190) == 219 && PetLayout.restoredHeight(300) == 300 && PetLayout.restoredHeight(100) == nil
              && PetLayout.preferredSize(width: 360, height: 190) == CGSize(width: 360, height: 219), "03D smaller saved heights rise to the minimum")
    if let resourceDirectory {
        let saved = try LocalStore(directory: directory.appendingPathComponent("saved-size"))
        try saved.update { $0.chatWidth = 360; $0.chatHeight = 190 }
        let pet = PetController(store: saved, atlas: try SpriteAtlas(resourceDirectory: resourceDirectory))
        try check(pet.preferredChatSize == CGSize(width: 360, height: 219), "03D a saved 360×190 chat window opens at 360×219 \(pet.preferredChatSize)")
        pet.panel.orderOut(nil)
    }

    pdbMark("03E unit")
    let shelf = controller.shelf
    var frames: [[String: Any]] = []
    controller.shelfSender = { frames.append($0) }
    let people = controller.shelfPeople { _ in }
    func answer(_ document: [String: Any]? = nil, ok: Bool = true, reason: String? = nil) throws {
        guard let ref = frames.last?["id"] as? String else { throw TestFailure.assertion("03E no request to answer") }
        var frame: [String: Any] = ["v": 1, "type": "shelf_status", "ref": ref, "ok": ok]
        if let document { frame["document"] = document }
        if let reason { frame["reason"] = reason }
        controller.receive(frame)
    }
    let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"))
    var opened: [String] = []
    view.onStaffSettings = { opened.append($0) }
    let menu = view.employeeMenu(row: try homeRequire(view.rowIndex(for: "alpha"), "alpha row"))
    try check(menu.items.first?.title == "직원 설정…", "03E right-click starts with 직원 설정… \(menu.items.map(\.title))")
    (menu.items.first as? RoomActionItem)?.trigger()
    try check(opened == ["alpha"], "03E menu opens alpha's settings")
    let cards = StaffCards(model: shelf, people: { people })
    let card = cards.show("alpha")
    try await waitFor(2) { frames.count == 1 }
    try check(frames.allSatisfy { $0["type"] as? String == "shelf" && $0.count == 3 }, "03E only one read frame")
    try answer(pdbShelfDocument())
    try pdbCheckAlphaCard(card, "unit")
    let reasons: [(String, String)] = [
        ("unavailable", "이 서버에는 도구·스킬 목록 명령(hermes-shelf)이 없어요."),
        ("failed", "도구·스킬 목록 명령이 실패했어요. 잠시 뒤 다시 열어 주세요."),
        ("timeout", "도구·스킬 목록 명령이 제시간에 답하지 않았어요. 잠시 뒤 다시 열어 주세요."),
        ("invalid_response", "도구·스킬 목록의 형식이 올바르지 않아 보여 줄 수 없어요."),
    ]
    for (reason, words) in reasons {
        let count = frames.count
        shelf.refresh(); try await waitFor(2) { frames.count == count + 1 }
        try answer(ok: false, reason: reason)
        let text = pdbStrings(card.window.contentView!)
        try check(text.contains(words) && !text.contains("가짜 스킬 A") && !card.column.items.contains { $0 is ShelfRowView },
                  "03E \(reason): reason shown, no list \(text)")
    }
    let asked = frames.count
    shelf.refresh(); try await waitFor(2) { frames.count == asked + 1 }
    try answer(["version": 2])
    try check(shelf.state == .invalidResponse, "03E a document the app cannot read")
    // An old gate that did not advertise the feature is never sent the frame.
    controller.shelfSender = nil
    let before = frames.count
    shelf.refresh()
    try check(shelf.state == .outdatedGate && frames.count == before && shelf.message?.contains("갱신") == true, "03E old gate: no frame, update notice")
    card.window.close(); shelf.forget()

    pdbMark("03F unit")
    try check(RoomDialogs.membershipProblem(members: ["alpha"], lead: "alpha") != nil, "03F one member refused locally")
    try check(RoomDialogs.membershipProblem(members: ["alpha", "alpha"], lead: "alpha") != nil, "03F duplicate refused locally")
    try check(RoomDialogs.membershipProblem(members: ["alpha", "beta"], lead: "gamma") != nil, "03F lead outside refused locally")
    try check(RoomDialogs.membershipProblem(members: ["alpha", "beta"], lead: "beta") == nil, "03F two members and a lead pass")
    let room = Room(id: "11111111-1111-4111-8111-111111111111", title: "가짜 프로젝트", members: ["alpha", "beta"], lead: "beta", description: "기존 지침")
    let group = view.groupMenu(room)
    let titles = group.items.map(\.title)
    try check(titles.first == "프로젝트 설정…" && titles.contains("직원 추가…") && titles.contains("대표 직원 바꾸기") && titles.contains("이름 바꾸기…"),
              "03F project settings joins the existing menu items \(titles)")
    let form = RoomDialogs.ProjectSettings(room: room, people: controller.model.employees, controller: controller) {}
    try check(form.chosenMembers == ["alpha", "beta"] && form.chosenLead == "beta" && form.instructions.string == "기존 지침", "03F form starts from the room record")
    form.boxes.first { $0.0 == "beta" }?.1.state = .off
    form.save()
    try check(form.message == RoomDialogs.membershipRule && !form.waiting, "03F one member: form stays with the reason")
    form.boxes.first { $0.0 == "beta" }?.1.state = .on
    form.lead.selectItem(at: 2)
    form.save()
    try check(form.chosenLead == "gamma" && form.message == RoomDialogs.membershipRule && !form.waiting, "03F lead outside: form stays with the reason")
    try check(Set(form.boxes.map(\.0)).count == form.boxes.count, "03F the form cannot pick one employee twice (one box each)")
    form.cancel()

    pdbMark("03G unit")
    let status = pdbMenuTitles(AppDelegate().makeStatusMenu())
    let settings = PetSettingsWindow()
    let tabs = settings.tabs.tabViewItems.map(\.label)
    let sidebar = pdbMenuTitles(view.employeeMenu(row: view.rowIndex(for: "alpha")!)) + pdbMenuTitles(group) + pdbMenuTitles(view.addMenu()) + pdbMenuTitles(view.headerMenu())
    for title in status + tabs + sidebar {
        for word in pdbForbiddenScreens { try check(!title.contains(word), "03G '\(title)' must not offer \(word)") }
    }
    try check(!tabs.isEmpty && !status.isEmpty, "03G menus enumerated")
    print("PDB_UNIT_PASS status=\(status.count) tabs=\(tabs) sidebar=\(sidebar.count)")
}

/// The real gate: `--pd-b-network <app home> <address> <pair code> <server home> <output> <brains|nobrains>`.
@MainActor func projectDispatchBNetwork(_ args: [String]) async throws {
    let serverHome = URL(fileURLWithPath: args[5]), output = URL(fileURLWithPath: args[6]), mode = args[7]
    try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
    let store = try LocalStore(directory: URL(fileURLWithPath: args[2]))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: URL(fileURLWithPath: args[2]).appendingPathComponent("clipboard"))
    view.reduceMotion = { true }
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 620), styleMask: [.borderless], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false; window.contentView = view; window.appearance = NSAppearance(named: .aqua); window.orderFrontRegardless()
    defer { window.orderOut(nil); client.stop(); model.memberState.disconnect() }
    var seen: [[String: Any]] = []
    let forward = client.onFrame
    client.onFrame = { frame in seen.append(frame); forward?(frame) }
    try client.pair(address: args[3], code: args[4], device: "fake B app")
    try await waitFor { controller.canSend }
    try check(client.supportsShelf && client.supportsAgentManagement, "welcome advertises shelf and agent_management")
    let layoutRoom = "11111111-1111-4111-8111-111111111111", existing = model.groups.keys.first
    try await seedProjectLayout(model, room: layoutRoom, more: existing.map { [$0] } ?? [])
    if existing == nil { await controller.roomCommand("room_save", title: "가짜 프로젝트", members: ["alpha", "beta"], lead: "beta") }
    try await waitFor { model.groups.count == 1 }
    let room = try homeRequire(model.groups.values.first?.id, "room")
    try await waitFor { model.projectRoomAllowed(room) }

    func capture(_ name: String) throws {
        view.layoutSubtreeIfNeeded(); view.display()
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "capture")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        try homeRequire(bitmap.representation(using: .png, properties: [:]), "png").write(to: output.appendingPathComponent(name))
    }
    func size(_ short: Bool) {
        window.setContentSize(short ? PetLayout.minimumChatSize : NSSize(width: 900, height: 620))
        view.layoutSubtreeIfNeeded()
    }

    pdbMark("03D network \(mode)")
    if mode == "brains" { try await waitFor { controller.agentBrains != nil } } else { await pause(1) }
    let brains = mode == "brains"
    try check(brains ? controller.agentBrains?["alpha"]?.model == "fake-model-1" && controller.agentBrains?["beta"] == nil
                       && controller.agentBrains?["gamma"]?.model.count == 180
                     : (controller.agentBrains ?? [:]).isEmpty, "03D brain document \(String(describing: controller.agentBrains))")
    var observed: [String] = []
    let longModel = String(repeating: "W", count: 180), longEffort = String(repeating: "W", count: 32)
    let known: [String: (String, String)] = ["alpha": ("fake-model-1", "high"), "default": ("fake-model-chief", "medium"),
                                             "gamma": (longModel, longEffort)]
    let file = URL(fileURLWithPath: args[2]).appendingPathComponent("pdb-attachment.txt")
    try Data("가짜 첨부".utf8).write(to: file)
    for short in [true, false] {
        size(short)
        let tag = short ? "short" : "normal"
        var heights: [String: Set<CGFloat>] = [:]
        for place in ["alpha", "beta", "gamma", room] {
            view.chooseEmployee(place); view.refresh(); view.layoutSubtreeIfNeeded()
            let kind = place == room ? "project" : "dm"
            let target = view.composerBrainEmployee
            let expected = brains ? target.flatMap { known[$0] } : nil
            for attached in [false, true] {
                if attached { controller.addAttachments([file]) }
                view.refresh(); view.layoutSubtreeIfNeeded()
                let name = "\(kind) \(target ?? "-") \(tag) \(attached ? "attached" : "plain") \(mode)"
                try pdbCheckComposerFacts(view, model: expected?.0 ?? "미확인", effort: expected?.1 ?? "미확인", name)
                heights[kind + (attached ? "+a" : ""), default: []].insert(view.composerFacts.frame.height)
                if place == "alpha" || place == room || place == "gamma" {
                    try capture("03d-\(kind)-\(target ?? "-")-\(tag)\(attached ? "-attached" : "")-\(mode).png")
                }
                if attached { controller.removeAttachment(file); view.refresh() }
            }
            observed.append("\(kind)-\(target ?? "-")-\(tag)=" + view.composerFacts.readings.map { $0.count > 40 ? String($0.prefix(12)) + "…(\($0.count)자)" : $0 }.joined(separator: "|"))
        }
        for (key, values) in heights {
            try check(values.count == 1, "03D \(tag) \(key): facts line height does not depend on the values \(values)")
        }
        observed.append("heights-\(tag)=" + heights.keys.sorted().map { "\($0):\(heights[$0]!.first!)" }.joined(separator: ","))
        if short { observed.append("short-body=\(view.history.frame.height) window=\(view.bounds.size)") }
    }
    if brains {
        // Phase 2 (대역): the fake brain service now gives the project target (default) the longest values.
        try Data("long".utf8).write(to: serverHome.appendingPathComponent("brains-long"))
        controller.refreshAgentBrains()
        try await waitFor { controller.agentBrains?["default"]?.model.count == 180 }
        for short in [true, false] {
            size(short)
            let tag = short ? "short" : "normal"
            view.chooseEmployee(room)
            for attached in [false, true] {
                if attached { controller.addAttachments([file]) }
                view.refresh(); view.layoutSubtreeIfNeeded()
                try check(view.composerBrainEmployee == "default", "03D project target is the chief")
                try pdbCheckComposerFacts(view, model: longModel, effort: longEffort, "project default-long \(tag) \(attached ? "attached" : "plain")")
                try capture("03d-project-default-long-\(tag)\(attached ? "-attached" : "").png")
                observed.append("project-long-\(tag)-\(attached ? "attached" : "plain") height=\(view.composerFacts.frame.height) body=\(view.history.frame.height)")
                if attached { controller.removeAttachment(file); view.refresh() }
            }
        }
        try FileManager.default.removeItem(at: serverHome.appendingPathComponent("brains-long"))
        controller.refreshAgentBrains()
        try await waitFor { controller.agentBrains?["default"]?.model == "fake-model-chief" }
    }
    print("PDB_03D " + mode + " " + observed.joined(separator: " ; "))
    guard brains else { print("PDB_NETWORK_PASS nobrains"); return }

    pdbMark("03E network")
    size(false)
    let cards = StaffCards(model: controller.shelf, people: { controller.shelfPeople { _ in } })
    view.onStaffSettings = { cards.show($0) }
    view.refresh()
    if view.rowIndex(for: "alpha") == nil { model.toggleSection(nil); view.refresh() }
    let entry = try homeRequire(view.employeeMenu(row: try homeRequire(view.rowIndex(for: "alpha"), "alpha row")).items.first as? RoomActionItem, "직원 설정…")
    try check(entry.title == "직원 설정…", "03E menu entry")
    entry.trigger()
    let card = try homeRequire(cards.windows["alpha"], "alpha settings window")
    try await waitFor { controller.shelf.state == .ready }
    try pdbCheckAlphaCard(card, "network")
    if let content = card.window.contentView, let bitmap = content.bitmapImageRepForCachingDisplay(in: content.bounds) {
        content.cacheDisplay(in: content.bounds, to: bitmap)
        try bitmap.representation(using: .png, properties: [:])?.write(to: output.appendingPathComponent("03e-staff-settings.png"))
    }
    let command = serverHome.appendingPathComponent("bin/hermes-shelf"), parked = serverHome.appendingPathComponent("hermes-shelf.parked")
    let failures: [(String, String, () throws -> Void)] = [
        ("missing", "이 서버에는 도구·스킬 목록 명령(hermes-shelf)이 없어요.", { try FileManager.default.moveItem(at: command, to: parked) }),
        ("exit", "도구·스킬 목록 명령이 실패했어요. 잠시 뒤 다시 열어 주세요.", {
            try FileManager.default.moveItem(at: parked, to: command)
            try Data("exit".utf8).write(to: serverHome.appendingPathComponent("shelf-mode")) }),
        ("badjson", "도구·스킬 목록의 형식이 올바르지 않아 보여 줄 수 없어요.", {
            try Data("badjson".utf8).write(to: serverHome.appendingPathComponent("shelf-mode")) }),
    ]
    for (name, words, prepare) in failures {
        try prepare()
        cards.show("alpha")
        try await waitFor { controller.shelf.state != .loading && controller.shelf.state != .ready }
        let text = pdbStrings(card.window.contentView!)
        try check(text.contains(words) && !card.column.items.contains { $0 is ShelfRowView } && !text.contains { $0.contains("가짜 스킬") },
                  "03E \(name): reason, no list \(text)")
        print("PDB_03E \(name) state=\(controller.shelf.state)")
    }
    try FileManager.default.removeItem(at: serverHome.appendingPathComponent("shelf-mode"))
    card.window.close()

    pdbMark("03F network")
    func current() throws -> Room { try homeRequire(model.groups[room], "room record") }
    let original = try current(), appliedBefore = model.applied
    let menuItem = try homeRequire(view.groupMenu(original).items.first as? RoomActionItem, "프로젝트 설정…")
    try check(menuItem.title == "프로젝트 설정…", "03F menu entry")
    menuItem.trigger()
    let form = try homeRequire(view.projectSettingsDialog, "project settings form")
    form.boxes.first { $0.0 == "beta" }?.1.state = .off
    form.save()
    try check(form.message == RoomDialogs.membershipRule && view.projectSettingsDialog === form, "03F ① form keeps one-member choice with reason")
    form.boxes.first { $0.0 == "beta" }?.1.state = .on
    form.lead.selectItem(at: try homeRequire(model.employees.firstIndex { $0.id == "default" }, "outside employee"))
    form.save()
    try check(form.message == RoomDialogs.membershipRule && view.projectSettingsDialog === form, "03F ③ form keeps outside lead with reason")
    await pause(0.5)
    try check(try current() == original && model.applied == appliedBefore, "03F form refusals changed nothing")
    var gate: [String: String] = [:]
    for (name, members, lead) in [("one_member", ["alpha"], "alpha"), ("duplicate_member", ["alpha", "alpha"], "alpha"), ("lead_outside", ["alpha", "beta"], "default")] {
        let mark = seen.count
        try await client.send(["v": 1, "type": "room_save", "id": room, "title": original.title, "description": "바뀌면 안 되는 지침",
                               "members": members, "lead": lead])
        try await waitFor { seen[mark...].contains { $0["type"] as? String == "error" && $0["ref"] as? String == room } }
        gate[name] = seen[mark...].first { $0["type"] as? String == "error" }?["code"] as? String
        try check(try current() == original && model.applied == appliedBefore, "03F \(name): gate refusal changed nothing")
    }
    // ④ While this form waits, another connection renames the same room; that room frame arrives first. The form
    // must stay open, and the later refusal of its own save must show as a failure. (The test boundary turns the
    // sent lead into an outside employee so the gate refuses it.)
    form.lead.selectItem(at: try homeRequire(model.employees.firstIndex { $0.id == "alpha" }, "alpha"))
    form.instructions.string = "④ 대기 중 지침"
    var sawOtherChangeWhileWaiting = false
    controller.roomSaveSender = { frame in
        try Data("rename".utf8).write(to: serverHome.appendingPathComponent("rename-request"))
        try await waitFor { model.groups[room]?.title == "다른 연결 이름" }
        sawOtherChangeWhileWaiting = view.projectSettingsDialog === form && form.waiting
        var refused = frame; refused["lead"] = "default"
        try await client.send(refused)
    }
    form.save()
    try await waitFor { !form.waiting }
    controller.roomSaveSender = nil
    try check(sawOtherChangeWhileWaiting, "03F ④ another change of the same room arrived first and the form kept waiting")
    try check(view.projectSettingsDialog === form && form.message == RoomDialogs.membershipRule, "03F ④ own refusal shown, form kept: \(form.message)")
    let renamed = try current()
    try check(renamed.members == original.members && renamed.lead == original.lead && renamed.description == original.description,
              "03F ④ the refused save changed nothing but the other connection's rename")
    print("PDB_03F_OTHER_CHANGE waiting_kept=true own_refusal=shown title=\(renamed.title)")
    print("PDB_03F_FORM one_member=blocked_with_reason duplicate_member=not_selectable lead_outside=blocked_with_reason")
    print("PDB_03F_GATE " + gate.keys.sorted().map { "\($0)=\(gate[$0]!)" }.joined(separator: " "))
    form.lead.selectItem(at: try homeRequire(model.employees.firstIndex { $0.id == "alpha" }, "alpha"))
    form.instructions.string = "가짜 지침: 결과는 표로 정리"
    form.save()
    try await waitFor { view.projectSettingsDialog == nil }
    let saved = try current()
    try check(saved.members == ["alpha", "beta"] && saved.lead == "alpha" && saved.description == "가짜 지침: 결과는 표로 정리"
              && saved.title == "다른 연결 이름", "03F saved record keeps the newer title \(saved)")
    print("PDB_03F_SAVE success=closed_on_matching_record")
    let thread = ConversationKey(employee: room, thread: UUID().uuidString.lowercased())
    func post(_ text: String) async throws {
        let answers = model.timeline(thread).filter { $0.role == "employee" }.count
        controller.setText(text, for: thread)
        await controller.sendCurrent(for: thread, draftFrom: thread)
        try await waitFor { model.timeline(thread).filter { $0.role == "employee" }.count == answers + 1 }
    }
    try await post("지침 확인 요청 하나")
    view.openProjectSettings(saved)
    let again = try homeRequire(view.projectSettingsDialog, "second form")
    try check(again.instructions.string == "가짜 지침: 결과는 표로 정리", "03F form shows the saved instructions")
    again.instructions.string = ""
    again.save()
    try await waitFor { view.projectSettingsDialog == nil && model.groups[room]?.description == "" }
    try await post("지침 없는 요청 둘")
    print("PDB_NETWORK_PASS brains")
}
