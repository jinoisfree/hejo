import AppKit

@MainActor func roomPermissionSettingsTests(_ settings: PetSettingsWindow) async throws {
    let page = settings.roomPermissions
    let tab = try homeRequire(settings.tabs.tabViewItems.first { $0.label == "작업실" }, "workrooms settings tab")
    settings.tabs.selectTabViewItem(tab)
    try check(page.isDescendant(of: tab.view!), "07A editor belongs to existing settings")
    let first = Room(id: "sample-room-a", title: "시험 방", members: ["alpha"], lead: "alpha", description: "첫 지침")
    let second = Room(id: "sample-room-b", title: "시험 방", members: ["beta"], lead: "beta", description: "둘째 지침")
    let archived = Room(id: "sample-room-c", title: "보관함", members: ["beta"], lead: "beta", archived: true)
    page.refresh(rooms: [first, second, archived], connected: true)
    try check(page.rooms.numberOfItems == 3 && page.editor.string == "첫 지침", "07A selects groups by ID")
    page.rooms.selectItem(at: 2)
    _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    try check(!page.editor.isEditable && !page.previewButton.isEnabled, "archived room can be selected with permission preview disabled")
    page.rooms.selectItem(at: 1)
    _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    try check(page.editor.string == "둘째 지침", "07A same title still selects the second room")

    var release: CheckedContinuation<RoomPermissionPreview, Never>?
    var requested: (String, String)?
    page.onPreview = { id, prompt in
        requested = (id, prompt)
        return await withCheckedContinuation { release = $0 }
    }
    page.editor.string = "도구 전체 수정 허용"
    page.editor.didChangeText()
    page.previewButton.performClick(nil)
    try await waitFor { release != nil }
    try check(requested?.0 == second.id && requested?.1 == page.editor.string, "07A preview binds room and exact draft")
    page.editor.insertText("도구를 관리한다", replacementRange: NSRange(location: 0, length: page.editor.string.utf16.count))
    try check(page.result.string.isEmpty, "07A native input invalidates the outgoing preview")
    release?.resume(returning: RoomPermissionPreview(status: .preview, detail: "오래된 미리보기"))
    release = nil
    await pause(0.03)
    try check(page.result.string.isEmpty && page.previewButton.isEnabled, "07A late result stays discarded")

    page.onPreview = { _, _ in RoomPermissionPreview(status: .rewrite, detail: "연결·회수와 원본 수정 중 어떤 작업인가요?") }
    page.previewButton.performClick(nil)
    try await waitFor { page.result.string.contains("다시 적어") }
    try check(page.editor.string == "도구를 관리한다", "07A rewrite keeps the same editable prompt")
    page.cancelButton.performClick(nil)
    try check(page.editor.string == "둘째 지침" && page.result.string.isEmpty, "07A cancel restores the read room description")
    page.onPreview = { _, _ in await withCheckedContinuation { release = $0 } }
    page.previewButton.performClick(nil)
    try await waitFor { release != nil }
    page.rooms.selectItem(at: 0)
    _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    release?.resume(returning: RoomPermissionPreview(status: .preview, detail: "다른 방의 미리보기"))
    release = nil
    await pause(0.03)
    try check(page.editor.string == "첫 지침" && page.result.string.isEmpty, "07A late result cannot cross rooms")

    let rooms = [first, second, archived]
    let draft = "도구 전체 수정 허용"
    page.refresh(rooms: rooms, connected: true, connectionEpoch: 10)
    page.editor.string = draft
    page.editor.didChangeText()
    var oldReplyReturned = false
    page.onPreview = { _, _ in
        let value = await withCheckedContinuation { release = $0 }
        oldReplyReturned = true
        return value
    }
    page.previewButton.performClick(nil)
    try await waitFor { release != nil }
    page.refresh(rooms: rooms, connected: true, connectionEpoch: 11)
    release?.resume(returning: RoomPermissionPreview(status: .preview, detail: "이전 연결의 미리보기"))
    release = nil
    try await waitFor { oldReplyReturned && page.previewButton.isEnabled }
    try check(page.result.string.isEmpty, "07A must discard a preview from the previous connection epoch")
    try check(page.editor.string == draft && page.rooms.selectedItem?.representedObject as? String == first.id,
              "07A reconnect preserves the selected room and exact draft")

    let fresh = "도구 · 전체 수정 허용 (변경)"
    page.onPreview = { id, prompt in
        requested = (id, prompt)
        return RoomPermissionPreview(status: .preview, detail: fresh)
    }
    page.previewButton.performClick(nil)
    try await waitFor { page.result.string == fresh }
    try check(requested?.0 == first.id && requested?.1 == draft, "07A re-queries the preserved draft on the new connection")
    page.refresh(rooms: rooms, connected: true, connectionEpoch: 11)
    try check(page.result.string == fresh, "07A refresh on the same connection keeps a completed preview")
    print("ROOM_PERMISSION_PREVIEW_EPOCH_APP_PASS")

    page.refresh(rooms: [first, second], connected: false)
    try check(!page.previewButton.isEnabled, "07A disconnected state cannot preview")
    print("ROOM_PERMISSION_SETTINGS_APP_PASS")
    try await roomShelfSettingsTests(page)
}
