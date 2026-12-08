import AppKit

@MainActor func projectEntryTests(_ args: [String]) async throws {
    let root = URL(fileURLWithPath: args[2])
    try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
    let atlas = try SpriteAtlas(resourceDirectory: URL(fileURLWithPath: args[3]))
    for stage in ["menu", "pet", "minimum", "home", "legacy", "room", "direct"] {
        let store = try LocalStore(directory: root.appendingPathComponent(UUID().uuidString))
        if stage == "minimum" {
            try store.update { $0.chatWidth = 360; $0.chatHeight = 219; $0.todoDrawerOpen = true }
        }
        let controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
        let room = UUID().uuidString.lowercased()
        let thread = UUID().uuidString.lowercased()
        let member = "fixture-worker"
        if ["home", "legacy", "room", "direct"].contains(stage) {
            if stage != "legacy" { try await seedProjectLayout(controller.model, room: room) }
            try store.update {
                $0.lastRoom = stage == "room" ? room : stage == "direct" ? member : HomeRoom.id
                $0.todoDrawerOpen = stage == "home"
            }
            let record: [String: Any] = ["id":room,"title":"시험 프로젝트","description":"","lead":member,"members":[member],"archived":false]
            try await controller.client.receive(["v":1,"type":"welcome","employees":[["id":member,"name":"시험 직원","aliases":[]]], "rooms":[record]])
            for (index, scope) in [room, member].enumerated() {
                var post: [String: Any] = ["type":"message","seq":index+1,"msg_id":UUID().uuidString.lowercased(),"employee":member,"thread":thread,"text":"기존 채팅","role":"employee","files":[],"buttons":[],"ts":"2026-01-01T00:00:00Z"]
                if scope == room { post["room"] = room }
                try store.append(post)
                controller.receive(post)
            }
        }
        let priorCount = store.records.count
        let priorGroups = controller.model.groups.count
        let pet = PetController(store: store, atlas: atlas)
        let screen = CGRect(x: 0, y: 0, width: 1800, height: 1200)
        pet.displays = { [PetDisplay(frame: screen, visible: screen)] }
        pet.reducedMotion = { true }
        let view = ConversationView(controller: controller, clipboardArea: store.directory.appendingPathComponent("clipboard"))
        pet.installProjectConversation(view)
        pet.placePet(at: CGPoint(x: 780, y: 900))
        if stage == "pet" { pet.pet.onClick?() }
        else {
            let menu = NSMenu()
            menu.addItem(pet.openChatMenuItem())
            menu.performActionForItem(at: 0)
        }
        pet.stepPlacement()
        view.refresh()
        view.layoutSubtreeIfNeeded()
        let image = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "entry bitmap")
        view.cacheDisplay(in: view.bounds, to: image)
        let png = try homeRequire(image.representation(using: .png, properties: [:]), "entry PNG")
        try png.write(to: root.appendingPathComponent(stage + ".png"))
        let settings = view.subviews.compactMap { $0 as? NSButton }.first { $0.title == "설정" && !$0.isHidden }
        print("ENTRY", stage, "size", view.bounds.size, "settings", settings != nil, "home", controller.model.isHome)
        try check(pet.chatExpanded && settings != nil, "ordinary open shows v1 settings")
        var openedSettings = false
        view.onProjectSettings = { openedSettings = true }
        settings?.performClick(nil)
        try check(openedSettings, "settings action available")
        try check(view.bounds.size == (stage == "minimum" ? CGSize(width: 360, height: 219) : CGSize(width: 1188, height: 829)), "entry dimensions")
        try check(!pet.drawerOpen && store.records.count == priorCount && controller.model.groups.count == priorGroups, "open preserves records and groups")
        if stage == "direct" {
            try check(controller.model.selectionIdentity == member && view.sendTarget?.employee == member, "restored DM recipient")
            let key = ConversationKey(employee: member, thread: thread)
            controller.setText("독립 초안", for: key)
            controller.openLink(ThreadTools.link(key))
            try check(view.sendTarget == key && controller.draft(for: key).text == "독립 초안", "explicit thread link keeps recipient and draft")
        } else if stage == "room" {
            try check(controller.model.selectionIdentity == room && view.roomThreadList.rows.map(\.key.thread) == [thread], "restored project list")
        } else {
            try check(view.subviews.compactMap { $0 as? NSButton }.contains { !$0.isHidden && $0.title == "비서실장" }, "waiting title")
            try check(view.sendTarget == nil, "no fallback to home recipient")
            try check(view.roomThreadList.rows.count == (stage == "home" ? 1 : 0), "only accessible project threads")
        }
        if stage == "home" {
            pet.toggleDrawer()
            try check(pet.drawerOpen, "explicit drawer open")
        }
        pet.panel.orderOut(nil)
    }
}
