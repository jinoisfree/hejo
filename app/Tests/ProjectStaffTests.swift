import AppKit

@MainActor func projectStaffTests(_ args: [String]) async throws {
    let root = URL(fileURLWithPath: args[2]), address = args[3], output = URL(fileURLWithPath: args[4])
    let data = try Data(contentsOf: root.appendingPathComponent("fixture.json"))
    let ids = try homeRequire(JSONSerialization.jsonObject(with: data) as? [String: String], "fixture IDs")
    let room = try homeRequire(ids["room"], "project room"), other = try homeRequire(ids["other"], "other room")
    let key = ConversationKey(employee: room, thread: try homeRequire(ids["thread"], "selected thread"))
    let store = try LocalStore(directory: root.appendingPathComponent("app"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller, clipboardArea: root.appendingPathComponent("clipboard"))
    let panel = view.projectStaff
    var reducedMotion = true
    view.reduceMotion = { reducedMotion }
    let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 900, height: 620),
                          styleMask: [.titled], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.contentView = view
    window.makeKeyAndOrderFront(nil)
    defer { window.orderOut(nil); client.stop(); model.memberState.disconnect() }
    try client.pair(address: address, code: "test_code-12", device: "project staff fixture")
    try await waitFor { controller.canSend && model.groups.count == 2 && model.messages.count == 1 }
    try await seedProjectLayout(model, room: room, more: [other])
    view.setSidebarWidth(ConversationSidebar.expandedWidth)
    let section = model.sidebar.zone(room)
    if model.sidebar.sections.first(where: { $0.id == section })?.open != true { model.toggleSection(section) }
    let roomRow = try homeRequire(view.rowIndex(for: room), "existing project room row")
    view.employeeTable.selectRowIndexes(IndexSet(integer: roomRow), byExtendingSelection: false)
    let threadRow = try homeRequire(view.roomThreadList.rows.firstIndex { $0.key == key }, "existing project thread row")
    view.roomThreadList.table.selectRowIndexes(IndexSet(integer: threadRow), byExtendingSelection: false)

    func layout() {
        view.layoutSubtreeIfNeeded()
        panel.layoutSubtreeIfNeeded()
    }
    func names(_ range: ClosedRange<Int>) -> [String] { range.map { "시험 직원 \($0)" } }
    func queue() -> [NSButton] {
        layout()
        return homeDescendants(panel, NSButton.self).filter {
            !$0.isHidden && $0.accessibilityLabel()?.hasPrefix("시험 직원 ") == true
        }.sorted { $0.frame.minY == $1.frame.minY ? $0.frame.minX < $1.frame.minX : $0.frame.minY < $1.frame.minY }
    }
    func queueNames() -> [String] { queue().compactMap { $0.accessibilityLabel() } }
    func button(_ label: String) -> NSButton? {
        homeDescendants(panel, NSButton.self).first { !$0.isHidden && $0.accessibilityLabel() == label }
    }
    func figure(_ label: String) -> [NSImageView] {
        homeDescendants(panel, NSImageView.self).filter { !$0.isHidden && $0.isAccessibilityElement() && $0.accessibilityLabel() == label }
    }
    @discardableResult
    func checkRoute(to destination: String?) throws -> ProjectStaffPanel.WorkRoute {
        layout()
        let routes = homeDescendants(panel, ProjectStaffPanel.WorkRoute.self)
        let route = try homeRequire(routes.first, "static work route")
        let owners = figure("사용자")
        let owner = try homeRequire(owners.first, "single user")
        let document = try homeRequire(panel.documentView, "staff panel document")
        try check(routes.count == 1 && owners.count == 1 && owner.frame.midX == document.bounds.midX,
                  "work area has only one centered user and one static line view")
        if let destination {
            let targets = figure(destination)
            let target = try homeRequire(targets.first, "visible route destination")
            try check(targets.count == 1 && !route.isHidden && route.frame.width == 1
                      && route.frame.height > 0 && route.frame.midX == owner.frame.midX
                      && route.frame.midX == target.frame.midX
                      && route.frame.minY == owner.frame.maxY && route.frame.maxY == target.frame.minY,
                      "one vertical segment connects the exact user and destination portraits")
            try check(queue().allSatisfy { $0.frame.minY > route.frame.maxY }
                      && (route.layer?.animationKeys()?.isEmpty ?? true),
                      "the route is static and above every waiting portrait")
        } else {
            try check(route.isHidden && route.frame.isEmpty, "no default line without a chief")
        }
        return route
    }

    func controlsFit() -> Bool {
        let controls = homeDescendants(panel, NSButton.self).filter { !$0.isHidden }
        return controls.allSatisfy {
            let rect = $0.convert($0.bounds, to: panel.contentView)
            return panel.contentView.bounds.contains(rect) && $0.isEnabled
        }
    }
    func keyEvent(_ code: UInt16, _ characters: String, modifiers: NSEvent.ModifierFlags = []) throws -> NSEvent {
        try homeRequire(NSEvent.keyEvent(with: .keyDown, location: .zero, modifierFlags: modifiers, timestamp: 0,
                                         windowNumber: window.windowNumber, context: nil, characters: characters,
                                         charactersIgnoringModifiers: characters, isARepeat: false, keyCode: code),
                        "native key event")
    }
    func metric(_ step: String = "counts") async throws -> [String: Int] {
        let url = try homeRequire(URL(string: "http://" + address + "/fixture/" + step), "metric URL")
        let (data, _) = try await URLSession.shared.data(from: url)
        return try homeRequire(JSONSerialization.jsonObject(with: data) as? [String: Int], "fixture counts")
    }
    func capture(_ name: String) throws {
        layout()
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        let bitmap = try homeRequire(view.bitmapImageRepForCachingDisplay(in: view.bounds), "native capture")
        view.cacheDisplay(in: view.bounds, to: bitmap)
        let source = NSImage(size: view.bounds.size)
        source.addRepresentation(bitmap)
        let flat = NSImage(size: view.bounds.size, flipped: false) { rect in
            NSColor.white.setFill()
            rect.fill()
            source.draw(in: rect)
            return true
        }
        let tiff = try homeRequire(flat.tiffRepresentation, "capture TIFF")
        let png = try homeRequire(NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]), "PNG capture")
        try png.write(to: output.appendingPathComponent(name))
    }

    let replyDraft = "작성 중인 답글 초안", chiefDraft = "실장에게 쓸 별도 초안"
    view.editor.editor.insertText(replyDraft, replacementRange: NSRange(location: 0, length: 0))
    let file = root.appendingPathComponent("draft.txt")
    try Data("fixture attachment".utf8).write(to: file)
    controller.addAttachments([file])
    controller.setText(chiefDraft, for: controller.projectRequestDraftKey)
    func checkWorkspace(readOnly: Bool = false) throws {
        try check(model.selectionIdentity == room && model.selected == key
                  && view.rowIndex(for: room) == view.employeeTable.selectedRow
                  && view.sendTarget == (readOnly ? nil : key) && view.replyMode && view.history.contents.map(\.id) == [key.thread]
                  && view.roomThreadList.rows.firstIndex(where: { $0.key == key }) == view.roomThreadList.table.selectedRow,
                  "room, selected chat row, body, and reply destination stay unchanged")
        try check(controller.draft(for: key).text == replyDraft && view.editor.editor.string == (readOnly ? "" : replyDraft)
                  && view.editor.editor.isEditable == !readOnly && controller.draft(for: key).attachments == [file]
                  && controller.draft(for: controller.projectRequestDraftKey).text == chiefDraft, "both drafts and reply attachment stay unchanged")
    }

    try await waitFor { controller.avatar("alpha").image != nil }
    layout()
    let roomScroll = try homeRequire(view.employeeTable.enclosingScrollView, "room list scroll")
    try check(panel.frame.maxY <= roomScroll.frame.minY && panel.frame.minX == roomScroll.frame.minX
              && panel.frame.width == roomScroll.frame.width, "panel is above the existing room table in the same column")
    try check(queueNames() == names(1...1) && button("대기 직원 더보기") == nil, "one waiting employee has no overflow")
    let chiefLabel = "비서실장 · 시험 기본 프로필"
    let defaultRoute = try checkRoute(to: chiefLabel)
    let routeBitmap = try homeRequire(defaultRoute.bitmapImageRepForCachingDisplay(in: defaultRoute.bounds), "route bitmap")
    defaultRoute.cacheDisplay(in: defaultRoute.bounds, to: routeBitmap)
    let ink = try homeRequire(routeBitmap.colorAt(x: 0, y: routeBitmap.pixelsHigh / 2)?.usingColorSpace(.sRGB), "route ink")
    try check(ink.alphaComponent > 0.9 && abs(ink.redComponent - ink.greenComponent) < 0.02
              && abs(ink.greenComponent - ink.blueComponent) < 0.02 && (0.3...0.7).contains(ink.redComponent),
              "AppKit draws a visible neutral gray segment")
    try capture("default-route.png")
    try check(queue().allSatisfy { $0.title.isEmpty && $0.toolTip == $0.accessibilityLabel() },
              "waiting portraits expose names through tooltip and accessibility")
    let portraitData = try homeRequire(queue().first?.image?.tiffRepresentation, "rendered roster picture")
    let portraitBitmap = try homeRequire(NSBitmapImageRep(data: portraitData), "roster bitmap")
    let center = try homeRequire(portraitBitmap.colorAt(x: 8, y: 8)?.usingColorSpace(.sRGB), "picture color")
    try check(center.blueComponent > 0.65 && center.redComponent < 0.35, "panel renders the decoded server picture: \(center)")
    try capture("waiting-1.png")
    reducedMotion = false
    try homeRequire(queue().first, "only waiting portrait").performClick(nil)
    try check(queue().isEmpty && figure("사용자").count == 1 && figure("시험 직원 1").count == 1,
              "one waiting employee can be previewed with an empty queue")
    let normalMotionRoute = try checkRoute(to: "시험 직원 1").frame
    let chief = try homeRequire(figure(chiefLabel).first, "chief remains at the side")
    try check(!normalMotionRoute.intersects(chief.frame), "the direct path bypasses the chief portrait")
    reducedMotion = true
    view.refresh()
    try check(checkRoute(to: "시험 직원 1").frame == normalMotionRoute, "reduce motion uses the same static route")
    try capture("direct-route.png")
    try homeRequire(button("미리보기 취소"), "single-employee cancel").performClick(nil)
    try check(queueNames() == names(1...1), "single-employee cancellation restores the portrait")
    try checkRoute(to: chiefLabel)
    try checkWorkspace()

    _ = try await metric("7")
    try await waitFor { model.employees.count == 8 && controller.avatar("alpha").image != nil }
    try check(queueNames() == names(1...7) && button("대기 직원 더보기") == nil, "seven visible in roster order, without overflow")
    try capture("waiting-7.png")

    _ = try await metric("8")
    try await waitFor { model.employees.count == 9 && controller.avatar("alpha").image != nil }
    func checkOverflow(capturePrefix: String) throws -> NSButton {
        let base = queue()
        let more = try homeRequire(button("대기 직원 더보기"), "overflow button")
        let first = try homeRequire(base.first, "first waiting portrait")
        let firstImage = try homeRequire(first.image, "waiting portrait image")
        let tile = try homeRequire(more.image, "drawn overflow tile")
        let tileData = try homeRequire(tile.tiffRepresentation, "drawn overflow tile pixels")
        let bitmap = try homeRequire(NSBitmapImageRep(data: tileData), "overflow square bitmap")
        let edge = try homeRequire(bitmap.colorAt(x: bitmap.pixelsWide / 8, y: bitmap.pixelsHigh / 2), "tile edge")
        let corner = try homeRequire(bitmap.colorAt(x: 0, y: 0), "tile corner")
        try check(queueNames() == names(1...7) && more.frame.size == first.frame.size
                  && tile.size == firstImage.size && tile.size.width == tile.size.height
                  && edge.alphaComponent > corner.alphaComponent,
                  "more is a drawn square aligned with the seven waiting portraits")
        let baseFrames = base.map(\.frame), moreFrame = more.frame
        let document = try homeRequire(panel.documentView, "staff panel document")
        let collapsedHeight = panel.frame.height
        try check(document.frame.height == collapsedHeight && controlsFit(), "collapsed document fits the panel")
        try capture(capturePrefix + "waiting-8.png")

        try check(window.makeFirstResponder(more) && window.firstResponder === more, "overflow is keyboard focusable")
        try more.keyDown(with: keyEvent(49, " "))
        let visible = queue()
        let eighth = try homeRequire(visible.last, "expanded eighth employee")
        let extraFrame = eighth.frame
        let rowHeight = extraFrame.minY - moreFrame.minY
        let expandedHeight = panel.frame.height
        try check(queueNames() == names(1...8) && button("대기 직원 접기") === more
                  && visible.prefix(7).map(\.frame) == baseFrames && more.frame == moreFrame,
                  "expanded base slots and overflow stay in their original frames")
        try check(extraFrame.minX == first.frame.minX && extraFrame.minY >= moreFrame.maxY
                  && expandedHeight == collapsedHeight + rowHeight
                  && document.frame.height == expandedHeight && controlsFit(),
                  "the next row begins at the first column and contributes its full height")
        try more.keyDown(with: keyEvent(48, "\t"))
        try check(window.firstResponder === eighth, "Tab moves to the first portrait in the next row")
        try capture(capturePrefix + "waiting-expanded.png")

        try eighth.keyDown(with: keyEvent(48, "\t", modifiers: .shift))
        try check(window.firstResponder === more, "Shift-Tab returns to the overflow control")
        try more.keyDown(with: keyEvent(49, " "))
        let refolded = queue()
        try check(queueNames() == names(1...7) && button("대기 직원 더보기") === more
                  && refolded.map(\.frame) == baseFrames && more.frame == moreFrame
                  && document.frame.height == collapsedHeight && panel.frame.height == collapsedHeight,
                  "refolding restores the base frames and panel height")
        try capture(capturePrefix + "waiting-refolded.png")
        try checkWorkspace()
        print("AT-PD-04A OVERFLOW width=\(Int(view.bounds.width)) more=\(moreFrame) extra=\(extraFrame) panel=\(collapsedHeight)->\(expandedHeight)->\(panel.frame.height)")
        return more
    }

    let more = try checkOverflow(capturePrefix: "")
    try more.keyDown(with: keyEvent(49, " "))
    let eighth = try homeRequire(queue().last, "eighth employee for preview")
    try more.keyDown(with: keyEvent(48, "\t"))
    try eighth.keyDown(with: keyEvent(36, "\r"))
    try checkRoute(to: "시험 직원 8")
    let cancel = try homeRequire(button("미리보기 취소"), "cancel button")
    try cancel.keyDown(with: keyEvent(49, " "))
    try check(queueNames() == names(1...7) && button("대기 직원 더보기") != nil && figure("시험 직원 8").isEmpty,
              "cancelling the overflow choice restores the initial queue and more control")
    try checkRoute(to: chiefLabel)
    try checkWorkspace()

    window.setContentSize(NSSize(width: PetLayout.minimumChatSize.width, height: 430))
    try checkRoute(to: chiefLabel)
    try capture("minimum-default-route.png")
    _ = try checkOverflow(capturePrefix: "minimum-")
    let first = try homeRequire(queue().first, "first waiting portrait")
    let firstSlotX = first.frame.minX
    first.performClick(nil)
    try check(queueNames() == names(2...8) && queue().first?.frame.minX == firstSlotX
              && button("대기 직원 더보기") == nil && controlsFit(),
              "a promoted employee leaves a compact queue with the eighth person filling in")
    let user = try homeRequire(figure("사용자").first, "one user symbol")
    let preview = try homeRequire(figure("시험 직원 1").first, "chosen staff portrait")
    try check(figure("사용자").count == 1 && figure(chiefLabel).count == 1
                  && user.frame.midX == preview.frame.midX && user.frame.minY < preview.frame.minY,
              "preview centers one user above the selected staff, with a single chief slot")
    try checkRoute(to: "시험 직원 1")
    try checkWorkspace(readOnly: true)
    try capture("minimum-preview.png")

    window.setContentSize(PetLayout.minimumChatSize)
    layout()
    try check(view.bounds.contains(panel.frame) && roomScroll.frame.height >= 44
              && panel.frame.maxY <= roomScroll.frame.minY, "shortest window preserves a scrollable room list")
    let shortestRoute = try checkRoute(to: "시험 직원 1")
    let shortestNodes = figure("사용자") + figure("시험 직원 1")
    try check(([shortestRoute] + shortestNodes).allSatisfy {
        panel.contentView.bounds.contains($0.convert($0.bounds, to: panel.contentView))
    }, "both portraits and their connection fit in the shortest window")
    try capture("shortest-direct-route.png")
    let threadList = view.roomThreadList
    threadList.search.stringValue = "선택한"
    threadList.controlTextDidChange(Notification(name: NSControl.textDidChangeNotification, object: threadList.search))
    let last = try homeRequire(queue().last, "last visible queue button")
    try check(window.makeFirstResponder(last)
              && panel.contentView.bounds.contains(last.convert(last.bounds, to: panel.contentView)),
              "keyboard focus scrolls the queue into view in the shortest window")
    try check(view.handleWorkspaceKey(keyEvent(53, "\u{1b}")), "Escape cancels the preview")
    try check(queueNames() == names(1...7) && figure("시험 직원 1").isEmpty && threadList.search.stringValue == "선택한",
              "Escape restores the original roster order and leaves the thread search alone")
    try checkRoute(to: chiefLabel)
    try checkWorkspace()

    window.setContentSize(NSSize(width: PetLayout.minimumChatSize.width, height: 430))
    try homeRequire(queue().first, "employee to preview during a roster change").performClick(nil)
    _ = try await metric("no-chief")
    try await waitFor { !controller.projectChiefAvailable }
    try check(figure(chiefLabel).isEmpty, "a missing chief has no portrait")
    try checkRoute(to: "시험 직원 1")
    try homeRequire(button("미리보기 취소"), "cancel without a chief").performClick(nil)
    try checkRoute(to: nil)
    try capture("missing-chief.png")

    _ = try await metric("8")
    try await waitFor { controller.projectChiefAvailable }
    try checkRoute(to: chiefLabel)
    try homeRequire(button("대기 직원 더보기"), "more after roster restoration").performClick(nil)
    try homeRequire(queue().last, "employee to be removed").performClick(nil)
    try checkRoute(to: "시험 직원 8")
    _ = try await metric("7")
    try await waitFor { model.employees.count == 8 }
    try check(figure("시험 직원 8").isEmpty && button("미리보기 취소") == nil,
              "removed selected employee clears the stale preview")
    try checkRoute(to: chiefLabel)
    try checkWorkspace()
    print("AT-PD-04A STATIC ROUTE default=chief direct=selected cancel=default removed_chief=no_route removed_selected=default gray=verified")

    let counts = try await metric()
    try check(counts["sends"] == 0 && counts["uploads"] == 0 && (counts["pictures"] ?? 0) > 0,
              "staff UI reads a portrait without sending or uploading a draft")
    print("AT-PD-04A APPKIT PASS roster=1,7,8 minimum=360x180 focus_and_preview=preserved")
}
