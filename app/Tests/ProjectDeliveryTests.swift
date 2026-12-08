import AppKit

@MainActor func projectDeliveryTests(_ args: [String]) async throws {
    let root = URL(fileURLWithPath: args[2])
    let ids = try homeRequire(JSONSerialization.jsonObject(with: Data(contentsOf: root.appendingPathComponent("fixture.json"))) as? [String: String], "fixture IDs")
    func key(_ kind: String) -> ConversationKey { ConversationKey(employee: ids[kind+"Room"]!, thread: ids[kind+"Thread"]!) }
    let source = key("source"), target = key("target"), scenario = ids["scenario"]!
    let store = try LocalStore(directory: root.appendingPathComponent("device"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: root.appendingPathComponent("clipboard"))
    view.projectWindow = true
    view.reduceMotion = { scenario != "direct" }
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 1188, height: 829), styleMask: [.titled], backing: .buffered, defer: false)
    window.appearance = NSAppearance(named: .darkAqua)
    window.contentView = view
    window.makeKeyAndOrderFront(nil)
    defer { client.stop(); model.memberState.disconnect(); window.orderOut(nil) }
    try await client.adopt(address: args[3], device: "fixture", token: ids["auth"]!)
    try await waitFor { controller.canSend && client.supportsProjectDelivery && client.replayComplete && !model.timeline(source).isEmpty && !model.timeline(target).isEmpty }
    try await seedProjectLayout(model, room: source.employee, more: [target.employee,key("other").employee])
    view.chooseEmployee(source.employee)
    view.chooseThread(source)
    let graph = view.projectStaff.deliveryView
    func capture(_ stage: String) throws {
        view.layoutSubtreeIfNeeded()
        view.displayIfNeeded()
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "bitmap")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        let path = URL(fileURLWithPath: ids["captures"]!).appendingPathComponent(scenario+"-"+stage+".png")
        try homeRequire(bitmap.representation(using: .png, properties: [:]), "PNG").write(to: path)
        try Data().write(to: root.appendingPathComponent("seen-"+stage))
        print("APPKIT", scenario, stage, graph.accessibilityLabel() ?? "")
    }
    view.layoutSubtreeIfNeeded()
    if scenario == "direct" {
        let button = try homeRequire(homeDescendants(view.projectStaff, NSButton.self).first { !$0.isHidden && $0.accessibilityLabel() == "beta" }, "selected employee")
        button.performClick(nil)
    } else {
        let button = try homeRequire(view.subviews.compactMap { $0 as? FileChip }.first { $0.title.contains("비서실장") }, "chief navigation")
        button.performClick(nil)
    }
    try check(graph.delivery == nil, "preview has no delivered edges")
    try capture("preview")
    view.editor.editor.insertText("토요일 단체 예약 일정 확인해 줘", replacementRange: NSRange(location: 0,length: 0))
    view.send()
    let user = ProjectDelivery.Node.user, chief = ProjectDelivery.Node.employee("default")
    let worker = ProjectDelivery.Node.employee("beta"), helper = ProjectDelivery.Node.employee("alpha")
    var expected: [ProjectDelivery.Edge] = []
    func expect(_ from: ProjectDelivery.Node, _ to: ProjectDelivery.Node, _ stage: String) async throws {
        expected.append(.init(from: from, to: to))
        try await waitFor(20) { graph.delivery?.edges == expected && !graph.isHidden }
        let nodes = try homeRequire(graph.delivery?.nodes, "visible participants")
        try check(Set(nodes) == Set(expected.flatMap { [$0.from,$0.to] }) && nodes.count == Set(nodes).count, "only participating portraits")
        for edge in expected {
            let points = graph.pathPoints(edge)
            try check(zip(points,points.dropFirst()).allSatisfy { $0.x == $1.x || $0.y == $1.y }, "orthogonal direction")
        }
        if view.reduceMotion() { try check(graph.layer?.animation(forKey: "delivery") == nil, "static arrows") }
        try capture(stage)
    }
    if scenario == "direct" {
        try await waitFor { homeDescendants(view.projectStaff, ProjectStaffPanel.WorkRoute.self).contains { $0.received && !$0.isHidden } }
        try capture("direct")
        expected.append(.init(from: user, to: worker))
    } else {
        try await expect(user, chief, "chief")
        try await expect(chief, worker, "assigned")
        if scenario == "normal" || scenario == "late-revoke" {
            try await expect(worker, helper, "assisting")
        }
        if scenario == "normal" {
            try await expect(helper, worker, "assisted")
        }
    }
    try await expect(worker, user, "reported")
    try check(model.selected == target, "original window opens reported thread")
    window.setContentSize(PetLayout.minimumChatSize)
    view.layoutSubtreeIfNeeded()
    view.editor.editor.insertText("답글 초안", replacementRange: NSRange(location: 0,length: 0))
    try check(model.selected == target && view.sendTarget == target, "narrow report reply target")
    try capture("minimum")
    let epoch = client.connectionEpoch
    client.stop()
    client.resume()
    try await waitFor { client.connectionEpoch != epoch && client.replayComplete && controller.canSend }
    try check(graph.delivery == nil, "replay has no delivery arrows")
    try capture("replay")
}

@MainActor func projectOpacityRestart(_ args: [String]) throws {
    let store = try LocalStore(directory: URL(fileURLWithPath: args[2]))
    ChatAppearance.bind(store)
    defer { ChatAppearance.bind(nil) }
    let settings = PetSettingsWindow()
    let slider = try homeRequire(settings.appearanceControls?.opacity, "opacity slider")
    let before = Double(args[3])!, after = Double(args[4])!
    try check(ChatAppearance.opacity == before && slider.doubleValue == before, "restarted opacity")
    slider.doubleValue = after
    _ = slider.sendAction(slider.action, to: slider.target)
    try check(ChatAppearance.opacity == after, "settings change persisted")
    print("OPACITY_PASS start", before, "selected", after)
}
