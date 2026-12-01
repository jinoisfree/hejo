import AppKit

@MainActor final class RoomPhotoView: NSImageView, NSUserInterfaceValidations {
    var onPaste: (() -> Void)?
    var canPaste = false

    override var acceptsFirstResponder: Bool { true }
    override var focusRingMaskBounds: NSRect { bounds }
    override func drawFocusRingMask() { NSBezierPath(rect: bounds).fill() }
    override func mouseDown(with event: NSEvent) { window?.makeFirstResponder(self) }

    override func performKeyEquivalent(with event: NSEvent) -> Bool {
        guard hasPasteFocus, PetPanel.editAction(for: event) == #selector(NSText.paste(_:)) else {
            return super.performKeyEquivalent(with: event)
        }
        paste(nil)
        return true
    }

    @objc func paste(_ sender: Any?) {
        if hasPasteFocus { onPaste?() }
    }

    func validateUserInterfaceItem(_ item: NSValidatedUserInterfaceItem) -> Bool {
        item.action == #selector(paste(_:)) && hasPasteFocus
    }

    private var hasPasteFocus: Bool {
        canPaste && !isHiddenOrHasHiddenAncestor && window?.firstResponder === self
    }
}

/// A projection of the selected gate room and the existing member layout.
@MainActor final class RoomSettingsActions: NSView, NSMenuDelegate {
    override var isFlipped: Bool { true }

    let picture = RoomPhotoView()
    let state = NSTextField(labelWithString: "")
    let editBasics = NSButton(title: "이름·역할…", target: nil, action: nil)
    let choosePhoto = NSButton(title: "사진 고르기…", target: nil, action: nil)
    let letterPhoto = NSButton(title: "색과 글자로 만들기…", target: nil, action: nil)
    let removePhoto = NSButton(title: "사진 지우기", target: nil, action: nil)
    let mute = NSButton(title: "알림 끄기", target: nil, action: nil)
    let visibility = NSButton(title: "목록에서 빼기", target: nil, action: nil)
    let archive = NSButton(title: "보관…", target: nil, action: nil)
    let pin = NSPopUpButton(frame: .zero, pullsDown: false)
    let pastePhoto = NSButton(title: "사진 붙여넣기", target: nil, action: nil)
    let homeRoom = NSButton(title: "홈 고정 방으로 지정", target: nil, action: nil)
    let roster = NSPopUpButton(frame: .zero, pullsDown: true)
    let deleteRoom = NSButton(title: "방 삭제…", target: nil, action: nil)
    let pasteNotice = NSTextField(wrappingLabelWithString: "")

    weak var view: ConversationView?
    var photoPasteboard: NSPasteboard = .general
    private var selectedID: String?
    private var selectionRevision = 0
    private var pasting = false

    init() {
        super.init(frame: NSRect(x: 0, y: 0, width: 420, height: 215))
        picture.imageScaling = .scaleProportionallyUpOrDown
        picture.focusRingType = .exterior
        picture.setAccessibilityLabel("방 사진")
        picture.setAccessibilityHelp("사진에 포커스를 둔 뒤 ⌘V로 붙여넣을 수 있어요.")
        picture.onPaste = { [weak self] in self?.pastePicture() }
        state.textColor = .secondaryLabelColor
        let pinLabel = NSTextField(labelWithString: "목록 고정")
        pin.setAccessibilityLabel(pinLabel.stringValue)
        pin.addItems(withTitles: ["고정 안 함"] + (1...5).map(RoomDialogs.pinTitle))
        pin.target = self
        pin.action = #selector(changePin)
        roster.addItem(withTitle: "참여 에이전트…")
        roster.setAccessibilityLabel("참여 에이전트")
        roster.menu?.autoenablesItems = false
        roster.menu?.delegate = self
        picture.frame = NSRect(x: 0, y: 0, width: 50, height: 50)
        state.frame = NSRect(x: 60, y: 3, width: 360, height: 20)
        pinLabel.frame = NSRect(x: 0, y: 109, width: 58, height: 22)
        pin.frame = NSRect(x: 65, y: 104, width: 188, height: 30)
        roster.frame = NSRect(x: 187, y: 143, width: 133, height: 30)
        pasteNotice.frame = NSRect(x: 0, y: 182, width: 420, height: 32)
        pasteNotice.textColor = .secondaryLabelColor
        pasteNotice.setAccessibilityLabel("사진 붙여넣기 결과")
        for item in [picture, state, pinLabel, pin, roster, pasteNotice] as [NSView] { addSubview(item) }

        for (button, action, x, y, width) in [
            (editBasics, #selector(editBasicInformation), 58, 27, 104),
            (choosePhoto, #selector(changePhoto), 164, 27, 103),
            (letterPhoto, #selector(makePhoto), 269, 27, 151),
            (removePhoto, #selector(clearPhoto), 0, 65, 98),
            (mute, #selector(changeMute), 106, 65, 88),
            (visibility, #selector(changeVisibility), 202, 65, 116),
            (archive, #selector(changeArchive), 326, 65, 94),
            (pastePhoto, #selector(pastePicture), 271, 104, 149),
            (homeRoom, #selector(changeHome), 0, 143, 181),
            (deleteRoom, #selector(confirmDeletion), 326, 143, 94),
        ] as [(NSButton, Selector, CGFloat, CGFloat, CGFloat)] {
            button.frame = NSRect(x: x, y: y, width: width, height: 30)
            button.bezelStyle = .rounded
            button.target = self
            button.action = action
            addSubview(button)
        }
        refresh(nil, connected: false)
    }

    required init?(coder: NSCoder) { fatalError() }

    func refresh(_ room: Room?, connected: Bool) {
        if selectedID != room?.id {
            pasteNotice.stringValue = ""
            selectionRevision += 1
        }
        selectedID = room?.id
        let model = view?.controller.model
        let archived = room?.archived == true
        let hidden = room.map { model?.hidden.contains($0.id) == true } ?? false
        let home = room != nil && room?.id == model?.homeChannel?.id
        let muted = home ? model?.home.settings.muted == true :
            room.map { model?.muted.contains($0.id) == true } ?? false
        let active = room != nil && view != nil && !archived
        let available = active && connected
        let slot = room.flatMap { model?.sidebar.pins[$0.id] } ?? 0

        picture.image = view?.controller.pictures.image(room?.picture) ?? NSImage(
            systemSymbolName: "person.2", accessibilityDescription: "기본 방 사진"
        )
        if room == nil { state.stringValue = "" }
        else if view?.controller.notice == ConversationController.roomEditUpdateNotice {
            state.stringValue = ConversationController.roomEditUpdateNotice
        }
        else if archived { state.stringValue = "보관된 방" }
        else if hidden { state.stringValue = "목록에서 뺀 방" }
        else if home { state.stringValue = "홈에 표시 중" }
        else { state.stringValue = "" }

        editBasics.isEnabled = available
        choosePhoto.isEnabled = available
        letterPhoto.isEnabled = available
        removePhoto.isEnabled = available && room?.picture != nil
        mute.title = muted ? "알림 켜기" : "알림 끄기"
        mute.isEnabled = active
        visibility.title = hidden ? "목록에 다시 넣기" : "목록에서 빼기"
        visibility.isEnabled = active && !home
        archive.title = archived ? "보관 해제" : "보관…"
        archive.isEnabled = room != nil && view != nil && connected
        pin.selectItem(at: slot)
        pin.isEnabled = active && !hidden && !home
        pastePhoto.isEnabled = available && !pasting
        picture.canPaste = pastePhoto.isEnabled
        homeRoom.title = home ? "홈 고정 해제" : "홈 고정 방으로 지정"
        homeRoom.isEnabled = active
        roster.isEnabled = available
        deleteRoom.isEnabled = room != nil && view != nil && connected
    }

    private var current: (ConversationView, Room)? {
        guard let view, let selectedID, let room = view.controller.model.groups[selectedID] else { return nil }
        return (view, room)
    }

    private func currentSelection() -> () -> Bool {
        let revision = selectionRevision
        return { [weak self] in self?.selectionRevision == revision }
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        guard menu === roster.menu else { return }
        while menu.numberOfItems > 1 { menu.removeItem(at: menu.numberOfItems - 1) }
        guard roster.isEnabled, let (view, room) = current else { return }
        let isCurrent = currentSelection()
        menu.addItem(view.roomInviteItem(room, isCurrent: isCurrent))
        menu.addItem(view.roomLeadItem(room, isCurrent: isCurrent))
        let remove = NSMenuItem(title: "이 방에서 빼기", action: nil, keyEquivalent: "")
        let employees = NSMenu()
        employees.autoenablesItems = false
        for id in room.members {
            employees.addItem(view.roomRemoveItem(room, employee: id, title: view.controller.model.name(id),
                                                  isCurrent: isCurrent))
        }
        remove.submenu = employees
        menu.addItem(remove)
    }

    @objc private func editBasicInformation() {
        guard editBasics.isEnabled, let (view, room) = current else { return }
        view.editGroupHeader(room.id, isCurrent: currentSelection())
    }
    @objc private func changePhoto() {
        guard choosePhoto.isEnabled, let (view, room) = current else { return }
        view.choosePicture(kind: "room", id: room.id)
    }
    @objc private func makePhoto() {
        guard letterPhoto.isEnabled, let (view, room) = current else { return }
        view.chooseLetterPicture(kind: "room", id: room.id, name: room.title)
    }
    @objc private func clearPhoto() {
        guard removePhoto.isEnabled, let (view, room) = current else { return }
        view.clearGroupPicture(room.id)
    }
    @objc private func changeMute() {
        guard mute.isEnabled, let (view, room) = current else { return }
        let model = view.controller.model
        model.toggleMute(model.homeChannel?.id == room.id ? HomeRoom.id : room.id)
    }
    @objc private func changeVisibility() {
        guard visibility.isEnabled, let (view, room) = current else { return }
        let model = view.controller.model
        if model.hidden.contains(room.id) { model.restore(room.id) }
        else { model.hide(room.id) }
    }
    @objc private func changeArchive() {
        guard archive.isEnabled, let (view, room) = current else { return }
        view.setGroupArchived(room.id, archived: room.archived != true)
    }
    @objc private func changePin() {
        guard pin.isEnabled, let (view, room) = current, pin.indexOfSelectedItem >= 0 else { return }
        let slot = pin.indexOfSelectedItem
        view.controller.model.pin(room.id, slot: slot == 0 ? nil : slot)
    }

    @objc private func pastePicture() {
        guard pastePhoto.isEnabled, let (view, room) = current, view.controller.canSend, room.archived != true else { return }
        guard let type = photoPasteboard.availableType(from: [.png, .tiff]),
              let data = photoPasteboard.data(forType: type), !data.isEmpty else {
            pasteNotice.stringValue = "클립보드에 붙여넣을 사진이 없어요."
            return
        }
        guard data.count <= GateHTTP.maxFileBytes else {
            pasteNotice.stringValue = "50 MiB보다 큰 사진은 붙여넣을 수 없어요."
            return
        }
        let controller = view.controller
        let epoch = controller.client.connectionEpoch
        let isCurrent = currentSelection()
        pasting = true
        pastePhoto.isEnabled = false
        picture.canPaste = false
        pasteNotice.stringValue = "사진을 확인하는 중이에요."
        Task { [weak self] in
            // A pasted photo keeps the automatic centered square (zoom 1); no crop window is opened for it.
            let png = try? await Task.detached {
                let image = try PictureCodec.decode(data)
                return try PictureCodec.png(image, crop: PictureCrop(imageSize: CGSize(width: image.width, height: image.height)))
            }.value
            guard let self else { return }
            defer {
                self.pasting = false
                let selected = self.selectedID.flatMap { controller.model.groups[$0] }
                self.refresh(selected, connected: controller.canSend)
            }
            guard isCurrent() else { return }
            self.pasteNotice.stringValue = ""
            guard let target = self.pasteTarget(room.id, controller: controller, epoch: epoch) else { return }
            guard let png else {
                self.pasteNotice.stringValue = "사진을 붙여넣지 못했어요."
                return
            }
            guard RoomDialogs.confirmPastedPicture(png, in: target),
                  self.pasteTarget(room.id, controller: controller, epoch: epoch) != nil else { return }
            let uploaded = await controller.changePicture(kind: "room", id: room.id, png: png)
            guard self.selectedID == room.id, controller.client.connectionEpoch == epoch else { return }
            self.pasteNotice.stringValue = uploaded == nil ? "사진을 붙여넣지 못했어요." : "사진을 바꿨어요."
        }
    }

    private func pasteTarget(_ id: String, controller: ConversationController, epoch: Int) -> Room? {
        guard controller.canSend, controller.client.connectionEpoch == epoch,
              let room = controller.model.groups[id], room.archived != true else { return nil }
        return room
    }

    @objc private func changeHome() {
        guard homeRoom.isEnabled, let (view, room) = current, room.archived != true else { return }
        view.changeHomeChannel(view.controller.model.homeChannel?.id == room.id ? nil : room.id)
    }

    @objc private func confirmDeletion() {
        guard deleteRoom.isEnabled, let (view, room) = current else { return }
        view.deleteGroupRoom(room.id)
    }
}
