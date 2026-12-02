import AppKit

@MainActor private func testRoomField(_ field: NSTextField, in alert: NSAlert, text: String, pasteboard: NSPasteboard) throws {
    alert.layout()
    let window = alert.window
    window.orderFrontRegardless()
    defer { window.orderOut(nil) }
    window.makeFirstResponder(field)
    let editor = try homeRequire(field.currentEditor() as? NSTextView, "native room field editor")
    let replace = NSRange(location: 0, length: editor.string.utf16.count)
    editor.setMarkedText("한", selectedRange: NSRange(location: 1, length: 0), replacementRange: replace)
    try check(editor.hasMarkedText() && editor.string == "한", "room field keeps Korean composition")
    editor.insertText(text, replacementRange: NSRange(location: 0, length: editor.string.utf16.count))
    try check(editor.string == text && !editor.hasMarkedText(), "room field commits Korean composition")
    editor.setSelectedRange(NSRange(location: 0, length: editor.string.utf16.count))
    let type = try homeRequire(editor.writablePasteboardTypes.first, "native room field pasteboard format")
    try check(editor.writeSelection(to: pasteboard, types: [type]), "room field writes to the pasteboard")
    try check(pasteboard.string(forType: type) == text, "room field copies committed Korean text")
    editor.insertText("바꿀 글", replacementRange: editor.selectedRange())
    editor.setSelectedRange(NSRange(location: 0, length: editor.string.utf16.count))
    try check(editor.readSelection(from: pasteboard, type: type) && editor.string == text,
              "room field pastes committed Korean text")
    field.validateEditing()
    try check(field.stringValue == text, "room field sends the edited value")
}

@MainActor func roomSettingsCommandsTest(_ settings: PetSettingsWindow, view: ConversationView, room id: String, directory: URL) async throws {
    let page = settings.roomPermissions
    let actions = page.roomActions
    let controller = view.controller, model = controller.model, client = controller.client
    let oldDialog = RoomDialogs.present, oldLetter = LetterPictureDialog.present
    let oldAlert = OptionWindows.alertResponse
    let oldPicker = view.picturePicker, oldChoose = view.choosePictureFile
    let oldCrop = PictureCropDialog.present
    // A chosen file still goes through the public crop window; confirming it keeps the centered square (zoom 1).
    PictureCropDialog.present = { _ in .alertFirstButtonReturn }
    let pasteboard = NSPasteboard.withUniqueName()
    defer {
        RoomDialogs.present = oldDialog
        OptionWindows.alertResponse = oldAlert
        LetterPictureDialog.present = oldLetter
        view.picturePicker = oldPicker
        view.choosePictureFile = oldChoose
        PictureCropDialog.present = oldCrop
        pasteboard.clearContents()
    }

    func groupAction(_ title: String) throws -> RoomActionItem {
        let room = try homeRequire(model.groups[id], "current room")
        return try homeRequire(view.groupMenu(room).items.first { $0.title == title } as? RoomActionItem, title)
    }

    var inputFailure: Error?
    func nameResponse(_ text: String, response: NSApplication.ModalResponse, inSettings: Bool = true) {
        let answer: (NSAlert) -> NSApplication.ModalResponse = { alert in
            do {
                let editor = inSettings ? (alert.accessoryView as? NSStackView)?.arrangedSubviews.dropFirst().first : alert.accessoryView
                let field = try homeRequire(editor as? NSTextField, "room name field")
                try testRoomField(field, in: alert, text: text, pasteboard: pasteboard)
                return response
            } catch {
                inputFailure = error
                return .alertSecondButtonReturn
            }
        }
        if inSettings { OptionWindows.alertResponse = answer }
        else { RoomDialogs.present = answer }
    }

    let start = client.store.settings.applied
    nameResponse("취소할 이름", response: .alertSecondButtonReturn)
    actions.editBasics.performClick(nil)
    if let inputFailure { throw inputFailure }
    await pause(0.05)
    try check(model.groups[id]?.title == "함께" && client.store.settings.applied == start, "rename cancel does not write")
    nameResponse("새 작업실", response: .alertFirstButtonReturn)
    actions.editBasics.performClick(nil)
    if let inputFailure { throw inputFailure }
    try await waitFor { model.groups[id]?.title == "새 작업실" && page.rooms.titleOfSelectedItem == "새 작업실" }
    _ = try groupAction("이름 바꾸기…")
    nameResponse("함께 일하는 방", response: .alertFirstButtonReturn, inSettings: false)
    try groupAction("이름 바꾸기…").trigger()
    if let inputFailure { throw inputFailure }
    try await waitFor { page.rooms.titleOfSelectedItem == "함께 일하는 방" }

    try groupAction("알림 끄기").trigger()
    try check(actions.mute.title == "알림 켜기", "menu mute reaches settings")
    actions.mute.performClick(nil)
    _ = try groupAction("알림 끄기")
    actions.pin.selectItem(at: 4)
    _ = actions.pin.sendAction(actions.pin.action, to: actions.pin.target)
    _ = try groupAction("4번째 자리에 고정 ✓")
    try groupAction("2번째 자리에 고정").trigger()
    try check(actions.pin.indexOfSelectedItem == 2, "menu pin changes settings to the same slot")
    try groupAction("고정 해제").trigger()
    try check(actions.pin.indexOfSelectedItem == 0, "unpin clears the shared slot")

    actions.visibility.performClick(nil)
    try check(model.hidden.contains(id) && actions.visibility.title == "목록에 다시 넣기" && !actions.pin.isEnabled,
              "settings hide projects into the same sidebar layout")
    let hidden = try homeRequire(view.addMenu().items.first { $0.title == "#함께 일하는 방" } as? RoomActionItem, "menu restores hidden room")
    hidden.trigger()
    try check(!model.hidden.contains(id) && actions.visibility.title == "목록에서 빼기", "menu restore refreshes settings")
    try groupAction("목록에서 빼기").trigger()
    actions.visibility.performClick(nil)
    try check(!model.hidden.contains(id) && model.displayRooms.contains { $0.id == id }, "settings restore refreshes the sidebar")

    model.configureHome { $0.channel = id }
    actions.mute.performClick(nil)
    let homeMute = try homeRequire(view.homeMenu().items.first { $0.title == "알림 켜기" } as? RoomActionItem, "home room mute")
    try check(model.home.settings.muted == true && !actions.visibility.isEnabled && !actions.pin.isEnabled,
              "home room uses its existing notification and layout rules")
    homeMute.trigger()
    try check(actions.mute.title == "알림 끄기", "home menu and settings share notification state")
    model.configureHome { $0.channel = nil }

    LetterPictureDialog.present = { alert in
        do {
            let controls = try homeRequire(alert.accessoryView as? LetterPictureControls, "letter picture controls")
            try testRoomField(controls.text, in: alert, text: "공방", pasteboard: pasteboard)
            controls.setColor(.green)
            return .alertFirstButtonReturn
        } catch {
            inputFailure = error
            return .alertSecondButtonReturn
        }
    }
    actions.letterPhoto.performClick(nil)
    if let inputFailure { throw inputFailure }
    try await waitFor { model.groups[id]?.picture != nil && actions.removePhoto.isEnabled }
    try groupAction("사진 지우기").trigger()
    try await waitFor { model.groups[id]?.picture == nil && !actions.removePhoto.isEnabled }
    let path = directory.appendingPathComponent("room-fixture.png")
    try PictureCodec.letterPicture(color: .blue, text: "설정").write(to: path)
    let picker = PicturePickerFixture()
    picker.chosen = path
    view.picturePicker = { picker }
    view.choosePictureFile = { _, finish in finish(.cancel) }
    let beforePhoto = client.store.settings.applied
    actions.choosePhoto.performClick(nil)
    await pause(0.05)
    try check(model.groups[id]?.picture == nil && client.store.settings.applied == beforePhoto, "photo chooser cancel does not write")
    view.choosePictureFile = { _, finish in finish(.OK) }
    actions.choosePhoto.performClick(nil)
    try await waitFor { model.groups[id]?.picture != nil && actions.removePhoto.isEnabled }
    _ = try groupAction("사진 지우기")

    RoomDialogs.present = { _ in .alertSecondButtonReturn }
    let beforeArchive = client.store.settings.applied
    actions.archive.performClick(nil)
    await pause(0.05)
    try check(model.groups[id]?.archived == false && client.store.settings.applied == beforeArchive, "archive cancel does not write")
    RoomDialogs.present = { _ in .alertFirstButtonReturn }
    try groupAction("보관…").trigger()
    try await waitFor { actions.archive.title == "보관 해제" && page.rooms.titleOfSelectedItem == "함께 일하는 방 (보관)" }
    try check(!page.previewButton.isEnabled && !actions.editBasics.isEnabled && !actions.pin.isEnabled &&
              !actions.pastePhoto.isEnabled && !actions.homeRoom.isEnabled,
              "archived room remains selectable for restoration")

    let epoch = client.connectionEpoch
    client.resume()
    page.refresh(rooms: model.rooms, connected: controller.canSend)
    try check(!actions.archive.isEnabled, "restore is blocked before the connection has replayed")
    try await waitFor { client.connectionEpoch > epoch && actions.archive.isEnabled }
    try check(model.groups[id]?.archived == true && actions.archive.title == "보관 해제",
              "reconnect restores the canonical room state without overwriting it")
    actions.archive.performClick(nil)
    try await waitFor { model.groups[id]?.archived == false && actions.removePhoto.isEnabled }
    actions.removePhoto.performClick(nil)
    try await waitFor { model.groups[id]?.picture == nil && !actions.removePhoto.isEnabled }
    actions.archive.performClick(nil)
    try await waitFor { model.groups[id]?.archived == true && actions.archive.title == "보관 해제" }
    let restoreMenu = try homeRequire(view.addMenu().items.first { $0.title == "보관된 방 (1)" }?.submenu, "archived room menu")
    let restore = try homeRequire(restoreMenu.items.first as? RoomActionItem, "menu restores archived room")
    restore.trigger()
    try await waitFor { model.groups[id]?.archived == false && actions.editBasics.isEnabled }
    print("ROOM_SETTINGS_COMMANDS_GATE_APP_PASS")
}

@MainActor func roomSettingsBasicInformationTest(
    _ settings: PetSettingsWindow, view: ConversationView, active: String, chosen: String
) async throws {
    let page = settings.roomPermissions, controller = view.controller
    let model = controller.model, client = controller.client
    let initial = try homeRequire(model.groups[chosen], "chosen room before its basic information is edited")
    let originalActive = model.groups[active]
    let board = NSPasteboard.withUniqueName()
    let previous = OptionWindows.alertResponse
    defer {
        OptionWindows.alertResponse = previous
        board.clearContents()
        settings.window.orderOut(nil)
    }
    view.chooseEmployee(active)
    let tab = try homeRequire(settings.tabs.tabViewItems.first { $0.label == "작업실" }, "workroom settings tab")
    settings.tabs.selectTabViewItem(tab)
    OptionWindows.show(settings.window)

    func select(_ id: String) throws {
        let item = try homeRequire(page.rooms.itemArray.first { ($0.representedObject as? String) == id }, "room picker ID")
        page.rooms.select(item)
        _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    }
    try select(chosen)
    let before = client.store.settings.applied
    func edit(_ title: String, _ role: String, response: NSApplication.ModalResponse,
              duringDialog: @escaping () throws -> Void = {}) throws {
        var outcome: Result<Void, Error>?
        OptionWindows.alertResponse = { alert in
            outcome = Result {
                let fields = try homeRequire((alert.accessoryView as? NSStackView)?.arrangedSubviews, "basic information fields")
                try check(fields.count == 4 && alert.messageText == "방 이름과 업무 역할", "native basic information dialog")
                let heading = try homeRequire(fields[1] as? NSTextField, "room name input")
                let detail = try homeRequire(fields[3] as? NSTextField, "room role input")
                try check(heading.stringValue == initial.title && detail.stringValue == initial.description &&
                          detail.accessibilityLabel() == "업무 역할" && model.selectionIdentity == active,
                          "the dialog opens with B's stored information while A is the active conversation")
                try testRoomField(heading, in: alert, text: title, pasteboard: board)
                try testRoomField(detail, in: alert, text: role, pasteboard: board)
                try duringDialog()
            }
            return response
        }
        defer { OptionWindows.alertResponse = previous }
        page.roomActions.editBasics.performClick(nil)
        try homeRequire(outcome, "basic information settings button presents the room editor").get()
    }

    try edit("취소할 보조 방", "취소할 업무 역할", response: .alertSecondButtonReturn)
    try edit("선택 변경 중 이름", "선택 변경 중 역할", response: .alertFirstButtonReturn) {
        try select(active)
        try select(chosen)
    }
    await pause(0.05)
    try check(model.groups[chosen] == initial && model.groups[active] == originalActive &&
              client.store.settings.applied == before, "cancel and changing the settings selection leave both rooms unchanged")

    let epoch = client.connectionEpoch
    try edit("연결 변경 중 이름", "연결 변경 중 역할", response: .alertFirstButtonReturn) { client.resume() }
    try await waitFor { client.connectionEpoch > epoch && controller.canSend && page.roomActions.editBasics.isEnabled }
    try check(model.groups[chosen] == initial && client.store.settings.applied == before,
              "a changed connection leaves the room unchanged")
    view.chooseEmployee(active)
    try select(chosen)

    let permissionDraft = "가이드북 전체 수정 허용"
    page.editor.string = permissionDraft
    page.editor.didChangeText()
    let savedTitle = "새 보조 작업실"
    let savedRole = "완료한 항목을 한글로 정리한다."
    try edit(savedTitle, savedRole, response: .alertFirstButtonReturn)
    try await waitFor { model.groups[chosen]?.title == savedTitle && model.groups[chosen]?.description == savedRole }
    try check(model.groups[active] == originalActive && model.selectionIdentity == active &&
              page.rooms.titleOfSelectedItem == savedTitle && page.editor.string == permissionDraft,
              "only B is saved and the permission preview draft remains in its own editor")

    let savedEpoch = client.connectionEpoch
    client.resume()
    try await waitFor { client.connectionEpoch > savedEpoch && controller.canSend && page.roomActions.editBasics.isEnabled }
    let reloaded = try homeRequire(model.groups[chosen], "the saved room after authenticated reconnect")
    try check(reloaded.title.utf8.elementsEqual(savedTitle.utf8) &&
              reloaded.description?.utf8.elementsEqual(savedRole.utf8) == true && model.groups[active] == originalActive,
              "room name and role retain their exact UTF-8 after the server replay")

    var reopened: (String, String)?
    OptionWindows.alertResponse = { alert in
        if let fields = (alert.accessoryView as? NSStackView)?.arrangedSubviews,
           fields.count == 4, let name = fields[1] as? NSTextField, let role = fields[3] as? NSTextField {
            reopened = (name.stringValue, role.stringValue)
        }
        return .alertSecondButtonReturn
    }
    let reopenSeq = client.store.settings.applied
    page.roomActions.editBasics.performClick(nil)
    OptionWindows.alertResponse = previous
    let (reopenedTitle, reopenedRole) = try homeRequire(reopened, "basic information fields after reconnect")
    try check(reopenedTitle.utf8.elementsEqual(savedTitle.utf8) && reopenedRole.utf8.elementsEqual(savedRole.utf8),
              "reopened name and role match the exact original text")
    await pause(0.05)
    try check(client.store.settings.applied == reopenSeq && model.groups[chosen] == reloaded,
              "closing the reopened editor with Cancel does not write")
    print("AT_RW_01_SAVED_TEXT_RECONNECT_APPKIT_PASS")
    print("ROOM_SETTINGS_BASIC_INFORMATION_GATE_APP_PASS")
}

@MainActor func roomSettingsRosterTest(
    _ settings: PetSettingsWindow, view: ConversationView, active: String, chosen: String
) async throws {
    let page = settings.roomPermissions, controller = view.controller
    let model = controller.model, client = controller.client
    let originalActive = model.groups[active]
    let original = try homeRequire(model.groups[chosen], "chosen room before its roster is edited")
    let previous = OptionWindows.alertResponse
    defer {
        OptionWindows.alertResponse = previous
        settings.window.orderOut(nil)
    }
    OptionWindows.show(settings.window)
    try check(model.selectionIdentity == active && page.rooms.selectedItem?.representedObject as? String == chosen,
              "conversation A stays open while the settings roster targets B")

    func select(_ id: String) throws {
        let item = try homeRequire(page.rooms.itemArray.first { ($0.representedObject as? String) == id }, "room picker ID")
        page.rooms.select(item)
        _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    }
    func menu() throws -> NSMenu {
        try check(page.roomActions.roster.isEnabled, "settings roster is enabled for the connected room")
        let menu = try homeRequire(page.roomActions.roster.menu, "native roster menu")
        let dismiss = Timer(timeInterval: 0.05, repeats: false) { _ in menu.cancelTrackingWithoutAnimation() }
        RunLoop.main.add(dismiss, forMode: .eventTracking)
        defer { dismiss.invalidate() }
        page.roomActions.roster.performClick(nil)
        return menu
    }
    func action(_ name: String, in submenu: String) throws -> RoomActionItem {
        let commands = try homeRequire(try menu().item(withTitle: submenu)?.submenu, submenu)
        return try homeRequire(commands.item(withTitle: name) as? RoomActionItem, name)
    }
    func invite(_ response: NSApplication.ModalResponse, duringDialog: @escaping () throws -> Void = {}) throws {
        let commands = try menu()
        let invite = try homeRequire(commands.item(withTitle: "에이전트 추가…"), "settings invite menu item")
        var result: Result<Void, Error>?
        OptionWindows.alertResponse = { alert in
            result = Result {
                try check(alert.messageText == "#새 보조 작업실에 에이전트 추가", "the invite dialog names B")
                let scroll = (alert.accessoryView as? NSStackView)?.arrangedSubviews.first as? NSScrollView
                let picks = try homeRequire(scroll?.documentView as? RoomDialogs.Picks, "native invite choices")
                let add = try homeRequire(picks.boxes.first { $0.0 == "default" }?.1, "third employee")
                try check(add.isEnabled && picks.boxes.filter { $0.0 != "default" }.allSatisfy { !$0.1.isEnabled },
                          "B's two existing employees are dimmed")
                add.performClick(nil)
                try check(picks.chosen == ["default"], "only the third employee is selected for invitation")
                try duringDialog()
            }
            return response
        }
        defer { OptionWindows.alertResponse = previous }
        commands.performActionForItem(at: commands.index(of: invite))
        try homeRequire(result, "settings invite presents the native room dialog").get()
    }

    let head = client.store.settings.applied
    try invite(.alertSecondButtonReturn)
    try invite(.alertFirstButtonReturn) {
        try select(active)
        try select(chosen)
    }
    await pause(0.05)
    try check(model.groups[active] == originalActive && model.groups[chosen] == original && client.store.settings.applied == head,
              "invite cancel and settings selection changes send no roster write")
    let epoch = client.connectionEpoch
    try invite(.alertFirstButtonReturn) { client.resume() }
    try await waitFor { client.connectionEpoch > epoch && controller.canSend && page.roomActions.roster.isEnabled }
    try check(model.groups[active] == originalActive && model.groups[chosen] == original && client.store.settings.applied == head,
              "reconnecting with an invite open sends no roster write")
    view.chooseEmployee(active)
    try select(chosen)

    try invite(.alertFirstButtonReturn)
    try await waitFor { model.groups[chosen]?.members == ["alpha", "beta", "default"] }
    let staleRemove = try action("직원 C", in: "이 방에서 빼기")
    let originalLead = try action("직원 A", in: "이 방에서 빼기")
    try check(!originalLead.isEnabled && staleRemove.isEnabled, "the current representative cannot be removed")
    let nextLead = try action("직원 B", in: "대표 에이전트 바꾸기")
    nextLead.trigger()
    try await waitFor { model.groups[chosen]?.lead == "beta" }
    let afterLead = client.store.settings.applied
    staleRemove.trigger()
    await pause(0.05)
    try check(model.groups[chosen]?.members.count == 3 && client.store.settings.applied == afterLead,
              "an item from an older roster cannot remove a member after the representative changes")
    try check(try action("직원 B", in: "대표 에이전트 바꾸기").state == .on, "the new representative is checked in settings")
    try action("직원 C", in: "이 방에서 빼기").trigger()
    try await waitFor { model.groups[chosen]?.members == ["alpha", "beta"] }
    let blocked = try action("직원 A", in: "이 방에서 빼기")
    let finalHead = client.store.settings.applied
    try check(!blocked.isEnabled && blocked.toolTip == "에이전트는 2명 이상이어야 해요.", "the active two-person contract is shown")
    blocked.trigger()
    await pause(0.05)
    try check(model.groups[chosen]?.lead == "beta" && model.groups[chosen]?.description == original.description &&
              model.groups[active] == originalActive && model.selectionIdentity == active &&
              client.store.settings.applied == finalHead, "B keeps its new representative and role, with no write to A or below the floor")
    print("ROOM_SETTINGS_ROSTER_GATE_APP_PASS")
}

@MainActor func roomSettingsClipboardAndDeletionTest(
    _ settings: PetSettingsWindow, view: ConversationView, target: String, other: String
) async throws {
    let page = settings.roomPermissions
    let actions = page.roomActions, controller = view.controller
    let model = controller.model, store = controller.client.store
    let board = NSPasteboard.withUniqueName()
    let previousBoard = actions.photoPasteboard, previousDialog = RoomDialogs.present, previousCrop = PictureCropDialog.present
    let previousMenu = NSApp.mainMenu
    let editMenu = AppDelegate().makeEditMenu()
    NSApp.mainMenu = editMenu
    let tab = try homeRequire(settings.tabs.tabViewItems.first { $0.label == "작업실" }, "workroom settings tab")
    settings.tabs.selectTabViewItem(tab)
    OptionWindows.show(settings.window)
    actions.photoPasteboard = board
    defer {
        board.clearContents()
        actions.photoPasteboard = previousBoard
        RoomDialogs.present = previousDialog
        PictureCropDialog.present = previousCrop
        controller.pictureSender = nil
        settings.window.orderOut(nil)
        NSApp.mainMenu = previousMenu
    }

    func select(_ id: String) throws {
        let item = try homeRequire(page.rooms.itemArray.first { ($0.representedObject as? String) == id }, "room picker ID")
        page.rooms.select(item)
        _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    }
    func menuAction(_ title: String, room: String) throws -> RoomActionItem {
        let group = try homeRequire(model.groups[room], "room menu group")
        return try homeRequire(view.groupMenu(group).items.first { $0.title == title } as? RoomActionItem, title)
    }
    func pasteEvent(_ characters: String = "v") throws -> NSEvent {
        try homeRequire(NSEvent.keyEvent(
            with: .keyDown, location: .zero, modifierFlags: .command, timestamp: 0,
            windowNumber: settings.window.windowNumber, context: nil, characters: characters, charactersIgnoringModifiers: characters,
            isARepeat: false, keyCode: 9), "standard Command-V event")
    }
    func pasteShortcut(_ characters: String = "v") throws {
        try check(settings.window.performKeyEquivalent(with: pasteEvent(characters)), "settings window dispatches Command-V")
    }

    try select(target)
    try await waitFor { settings.window.isKeyWindow }
    let pasteAction = #selector(NSText.paste(_:))
    try check(settings.window.makeFirstResponder(page.editor) &&
              NSApp.target(forAction: pasteAction) as AnyObject? === page.editor, "text editor keeps standard paste target")
    let textType = try homeRequire(page.editor.readablePasteboardTypes.first {
        $0 == .string || $0.rawValue == "NSStringPboardType"
    }, "standard text pasteboard format")
    board.setString("붙여넣은 지침", forType: textType)
    try check(page.editor.readSelection(from: board, type: textType) && page.editor.string.contains("붙여넣은 지침"),
              "permission editor still accepts text")
    try check(!actions.picture.performKeyEquivalent(with: pasteEvent()), "photo ignores Command-V while the editor owns focus")
    actions.picture.paste(nil)
    try check(actions.pasteNotice.stringValue.isEmpty && actions.pastePhoto.isEnabled, "photo action does not run when text owns focus")
    page.resetDraft()
    board.clearContents()
    let beforePaste = store.settings.applied
    board.setString("사진이 아닌 글", forType: .string)
    actions.pastePhoto.performClick(nil)
    try check(actions.pasteNotice.stringValue.contains("사진이 없어요"), "text clipboard is rejected")
    board.clearContents()
    board.setData(Data("invalid image".utf8), forType: .png)
    actions.pastePhoto.performClick(nil)
    try await waitFor { actions.pasteNotice.stringValue.contains("붙여넣지 못했어요") }
    try check(store.settings.applied == beforePaste && model.groups[target]?.picture == nil,
              "invalid clipboard inputs leave the actual gate state unchanged")

    let firstImage = try PictureCodec.letterPicture(color: .green, text: "대상")
    board.clearContents()
    board.setData(firstImage, forType: .png)
    var photoPreviews = 0
    var nativePreview = false
    PictureCropDialog.present = { alert in
        photoPreviews += 1
        nativePreview = alert.accessoryView is PictureCropControls && alert.buttons.map(\.title) == ["넣기", "취소"]
        return .alertSecondButtonReturn
    }
    try check(settings.window.makeFirstResponder(actions.picture) &&
              NSApp.target(forAction: pasteAction) as AnyObject? === actions.picture, "focused photo owns standard paste")
    try pasteShortcut()
    try await waitFor { actions.pastePhoto.isEnabled && photoPreviews > 0 }
    try check(photoPreviews == 1 && nativePreview && store.settings.applied == beforePaste,
              "image preview cancel leaves the room untouched")

    try pasteShortcut("ㅍ")
    try select(other)
    try await waitFor { actions.pastePhoto.isEnabled }
    try check(photoPreviews == 1 && store.settings.applied == beforePaste, "switching before preview cancels the pending photo")

    try select(target)
    try pasteShortcut()
    try check(!actions.pastePhoto.isEnabled && actions.pasteNotice.stringValue == "사진을 확인하는 중이에요.",
              "photo conversion is pending before the room picker changes")
    try select(other)
    try select(target)
    try await waitFor { actions.pastePhoto.isEnabled }
    try check(photoPreviews == 1 && actions.pasteNotice.stringValue.isEmpty &&
              store.settings.applied == beforePaste && model.groups[target]?.picture == nil && model.groups[other]?.picture == nil,
              "returning to the original room before preview discards the old paste request")
    print("AT_RW_02_PASTE_SELECTION_ROUND_TRIP_APPKIT_PASS")

    var previewTarget: String?
    PictureCropDialog.present = { alert in
        previewTarget = alert.messageText
        do { try select(other) } catch { return .alertSecondButtonReturn }
        return .alertFirstButtonReturn
    }
    try pasteShortcut()
    try await waitFor { model.groups[target]?.picture != nil && actions.pastePhoto.isEnabled }
    try check(previewTarget == "사진 자르기" &&
              model.groups[other]?.picture == nil && actions.pasteNotice.stringValue.isEmpty,
              "switching rooms preserves the captured upload target and the new selection")
    _ = try menuAction("사진 지우기", room: target)

    let secondImage = try PictureCodec.letterPicture(color: .blue, text: "보존")
    let tiff = try homeRequire(NSBitmapImageRep(data: secondImage)?.tiffRepresentation, "TIFF clipboard fixture")
    board.clearContents()
    board.setData(tiff, forType: .tiff)
    PictureCropDialog.present = { _ in .alertFirstButtonReturn }
    actions.pastePhoto.performClick(nil)
    try await waitFor { actions.pasteNotice.stringValue == "사진을 바꿨어요." && model.groups[other]?.picture != nil }
    let otherPicture = try homeRequire(model.groups[other]?.picture, "other room photo")
    let preservedBytes = try await controller.files.picture(otherPicture)

    // AC-W1-b: a pasted photo goes through the same crop window as a chosen file. Cancel uploads nothing;
    // confirm uploads exactly the PNG of the square the owner chose, through the existing room picture path.
    let wide = try homeRequire(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 480, pixelsHigh: 240, bitsPerSample: 8, samplesPerPixel: 4,
        hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0), "wide fixture bitmap")
    for x in 0..<480 { for y in 0..<240 { wide.setColor(NSColor(calibratedRed: CGFloat(x) / 480, green: CGFloat(y) / 240, blue: 0.5, alpha: 1), atX: x, y: y) } }
    let widePNG = try homeRequire(wide.representation(using: .png, properties: [:]), "wide fixture PNG")
    var sends = [(kind: String, id: String, png: Data?)]()
    controller.pictureSender = { kind, id, png in
        sends.append((kind, id, png))
        return try await controller.files.writePicture(kind: kind, id: id, data: png).picture
    }
    try select(target)
    board.clearContents();board.setData(widePNG, forType: .png)
    var crops = 0
    PictureCropDialog.present = { _ in crops += 1;return .alertSecondButtonReturn }
    actions.pastePhoto.performClick(nil)
    try await waitFor { crops == 1 && actions.pastePhoto.isEnabled }
    try check(sends.isEmpty && actions.pasteNotice.stringValue.isEmpty, "AC-W1-b cancelling the crop window uploads nothing and shows no failure")
    var picked: Data?
    PictureCropDialog.present = { alert in
        guard let controls = alert.accessoryView as? PictureCropControls else { return .alertSecondButtonReturn }
        controls.setZoom(2);controls.move(dx: 40, dy: -12)
        picked = try? controls.png()
        return .alertFirstButtonReturn
    }
    actions.pastePhoto.performClick(nil)
    try await waitFor { sends.count == 1 && actions.pastePhoto.isEnabled && !actions.pasteNotice.stringValue.isEmpty }
    let centered = try PictureCodec.png(try PictureCodec.decode(widePNG), crop: PictureCrop(imageSize: CGSize(width: 480, height: 240)))
    try check(picked != nil && picked != centered, "AC-W1-b the fixture crop differs from the automatic centered square")
    try check(sends[0].kind == "room" && sends[0].id == target && sends[0].png == picked && actions.pasteNotice.stringValue == "사진을 바꿨어요.",
              "AC-W1-b confirming uploads the chosen crop's PNG once for the pasted room")
    controller.pictureSender = nil
    _ = try menuAction("사진 지우기", room: target)

    view.changeHomeChannel(nil)
    try select(target)
    actions.homeRoom.performClick(nil)
    try check(model.homeChannel?.id == target && actions.homeRoom.title == "홈 고정 해제", "settings assigns home")
    let homeReset = try homeRequire(
        view.homeMenu().items.first { $0.title == "기본 방으로 되돌리기" } as? RoomActionItem,
        "home menu reflects assignment"
    )
    homeReset.trigger()
    try check(model.homeChannel == nil && actions.homeRoom.title == "홈 고정 방으로 지정", "home menu clears settings assignment")
    try select(other)
    try menuAction("고정 방으로 지정", room: other).trigger()
    try check(model.homeChannel?.id == other && actions.homeRoom.title == "홈 고정 해제", "room menu assigns home in settings")
    actions.homeRoom.performClick(nil)
    _ = try menuAction("고정 방으로 지정", room: other)
    try check(model.homeChannel == nil, "settings clears home in the menu")
    actions.homeRoom.performClick(nil)

    try select(target)
    let beforeDelete = store.settings.applied
    let recordedMessages = model.messages.count
    var warnings = [String]()
    RoomDialogs.present = { alert in
        warnings.append(alert.messageText)
        if alert.buttons.map(\.title) != ["삭제", "취소"] || !alert.informativeText.contains("되돌릴 수 없어요") {
            warnings.append("missing confirmation")
        }
        return .alertSecondButtonReturn
    }
    actions.deleteRoom.performClick(nil)
    try menuAction("삭제…", room: other).trigger()
    await pause(0.05)
    let deletedTitle = try homeRequire(model.groups[target]?.title, "target room name")
    let otherTitle = try homeRequire(model.groups[other]?.title, "other room name")
    try check(warnings == ["#\(deletedTitle) 방을 삭제할까요?", "#\(otherTitle) 방을 삭제할까요?"],
              "both entry points use the existing irreversible deletion warning")
    try check(store.settings.applied == beforeDelete && model.messages.count == recordedMessages &&
              model.groups[target] != nil && model.groups[other] != nil, "cancellation preserves both rooms and their messages")

    var switched = false
    RoomDialogs.present = { _ in
        do { try select(other); switched = true } catch { return .alertSecondButtonReturn }
        return .alertFirstButtonReturn
    }
    actions.deleteRoom.performClick(nil)
    try check(switched, "change selection during confirmation")
    try await waitFor { model.groups[target] == nil }
    try check(model.groups[other]?.picture == otherPicture && model.homeChannel?.id == other &&
              model.messages.values.allSatisfy { $0.key.employee == other } && model.messages.count == 2 &&
              page.rooms.selectedItem?.representedObject as? String == other,
              "confirming deletes only the room named in the warning and retains the other room")
    let currentBytes = try await controller.files.picture(otherPicture)
    try check(currentBytes == preservedBytes, "other room photo survives deletion")
    print("ROOM_SETTINGS_CLIPBOARD_DELETE_GATE_APP_PASS")
}
