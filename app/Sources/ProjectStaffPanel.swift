import AppKit

/// Local preview above the room sidebar. All portraits come from the current roster.
@MainActor final class ProjectStaffPanel: NSScrollView {
    struct Portrait: Equatable {
        let id: String
        let name: String
        let avatar: ProfileAvatar

        func image(size: CGFloat) -> NSImage {
            NSImage(size: CGSize(width: size, height: size), flipped: true) { rect in
                avatar.draw(in: rect, name: name)
                return true
            }
        }
    }

    private final class Document: NSView {
        override var isFlipped: Bool { true }
    }

    private final class PreviewButton: NSButton {
        var invoke: (() -> Void)?
        weak var panel: ProjectStaffPanel?

        init() {
            super.init(frame: .zero)
            isBordered = false
            title = ""
            imagePosition = .imageOnly
            target = self
            action = #selector(pressed)
        }

        required init?(coder: NSCoder) { fatalError() }
        override var acceptsFirstResponder: Bool { !isHiddenOrHasHiddenAncestor && isEnabled }
        override var canBecomeKeyView: Bool { acceptsFirstResponder }
        override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

        override func becomeFirstResponder() -> Bool {
            if acceptsFirstResponder { scrollToVisible(bounds); return true }
            return false
        }

        override func keyDown(with event: NSEvent) {
            if event.keyCode == 48, panel?.moveFocus(from: self, backward: event.modifierFlags.contains(.shift)) == true {
                return
            }
            if [36, 49, 76].contains(event.keyCode) { performClick(nil) }
            else { super.keyDown(with: event) }
        }

        @objc private func pressed() { invoke?() }
    }

    private static let limit = 7
    private let surface = Document()
    private let chiefImage = NSImageView()
    private let chiefLabel = NSTextField(labelWithString: "실장")
    private let previewLabel = NSTextField(labelWithString: "미리보기")
    private let ownerImage = NSImageView()
    private let staffImage = NSImageView()
    private let more = PreviewButton()
    private let cancel = PreviewButton()
    private var buttons: [String: PreviewButton] = [:]
    private var roster: [Portrait] = []
    private var chief: Portrait?
    private var selected: String?
    private var expanded = false
    private var scope: String?
    private var keyOrderChanged = true
    private let inset: CGFloat = 3
    private let tile: CGFloat = 20
    private let portraitSize: CGFloat = 17
    private let gap: CGFloat = 1

    var onHeightChange: (() -> Void)?
    private var waiting: [Portrait] { roster.filter { $0.id != selected } }
    private var visible: ArraySlice<Portrait> {
        let people = waiting
        return people.prefix(expanded ? people.count : Self.limit)
    }
    private var canExpand: Bool { waiting.count > Self.limit }

    override init(frame: NSRect) {
        super.init(frame: frame)
        drawsBackground = false
        borderType = .noBorder
        hasVerticalScroller = true
        autohidesScrollers = true
        scrollerStyle = .overlay
        documentView = surface
        setAccessibilityLabel("프로젝트 직원")
        for label in [chiefLabel, previewLabel] {
            label.font = .systemFont(ofSize: 10, weight: .medium)
            label.textColor = .secondaryLabelColor
            label.lineBreakMode = .byTruncatingTail
        }
        previewLabel.alignment = .center
        let ownerSymbol = NSImage(systemSymbolName: "person.crop.circle.fill", accessibilityDescription: nil)
        ownerImage.image = ownerSymbol?.withSymbolConfiguration(.init(pointSize: 18, weight: .regular))
        for image in [chiefImage, ownerImage, staffImage] { image.setAccessibilityElement(true) }
        chiefLabel.setAccessibilityElement(false)
        ownerImage.contentTintColor = .secondaryLabelColor
        describe(ownerImage, "사용자")
        describe(cancel, "미리보기 취소")
        let cancelSymbol = NSImage(systemSymbolName: "xmark", accessibilityDescription: nil)
        cancel.image = cancelSymbol?.withSymbolConfiguration(.init(pointSize: 9, weight: .semibold))
        more.panel = self
        cancel.panel = self
        more.invoke = { [weak self] in self?.toggleExpansion() }
        cancel.invoke = { [weak self] in _ = self?.cancelPreview() }
        for view in [chiefImage, chiefLabel, previewLabel, ownerImage, staffImage, cancel, more] {
            surface.addSubview(view)
        }
    }

    required init?(coder: NSCoder) { fatalError() }

    private func describe(_ view: NSView, _ name: String) {
        view.toolTip = name
        view.setAccessibilityLabel(name)
    }

    func show(scope: String?, portraits: [Portrait], chief: Portrait?) {
        let changedScope = scope != self.scope
        guard changedScope || portraits != roster || chief != self.chief else { return }
        self.scope = scope
        roster = portraits
        if changedScope || !roster.contains(where: { $0.id == selected }) { selected = nil }
        if changedScope { expanded = false; scrollToTop() }
        if chief != self.chief {
            self.chief = chief
            chiefImage.image = chief?.image(size: portraitSize)
            describe(chiefImage, chief.map { "비서실장 · " + $0.name } ?? "")
        }
        updateControls()
    }

    @discardableResult func cancelPreview() -> Bool {
        guard let previous = selected else { return false }
        let restoreFocus = (window?.firstResponder as? NSView)?.isDescendant(of: self) == true
        selected = nil
        updateControls()
        layoutSubtreeIfNeeded()
        if restoreFocus { window?.makeFirstResponder(buttons[previous] ?? more) }
        return true
    }

    private func select(_ id: String) {
        selected = id
        updateControls()
        scrollToTop()
        layoutSubtreeIfNeeded()
        window?.makeFirstResponder(cancel)
    }

    private func toggleExpansion() {
        expanded.toggle()
        updateControls()
        layoutSubtreeIfNeeded()
        // The toggle stays before the extra portraits in the key loop.
        more.scrollToVisible(more.bounds)
    }

    private func scrollToTop() {
        contentView.scroll(to: .zero)
        reflectScrolledClipView(contentView)
    }

    private func updateControls() {
        if !canExpand { expanded = false }
        if let active = roster.first(where: { $0.id == selected }) {
            staffImage.image = active.image(size: 18)
            describe(staffImage, active.name)
        }
        chiefImage.isHidden = chief == nil
        chiefLabel.isHidden = chief == nil
        for view in [previewLabel, ownerImage, staffImage, cancel] { view.isHidden = selected == nil }

        let shown = Set(visible.map(\.id))
        for id in Set(buttons.keys).subtracting(shown) { buttons.removeValue(forKey: id)?.removeFromSuperview() }
        for portrait in visible {
            let button = buttons[portrait.id] ?? PreviewButton()
            if button.superview == nil {
                button.panel = self
                button.invoke = { [weak self] in self?.select(portrait.id) }
                buttons[portrait.id] = button
                surface.addSubview(button)
            }
            button.image = portrait.image(size: portraitSize)
            describe(button, portrait.name)
        }
        more.isHidden = !canExpand
        describe(more, expanded ? "대기 직원 접기" : "대기 직원 더보기")
        more.image = overflowTile()
        keyOrderChanged = true
        needsLayout = true
        onHeightChange?()
    }

    private func overflowTile() -> NSImage {
        let symbol = expanded ? "chevron.up" : "ellipsis"
        return NSImage(size: CGSize(width: portraitSize, height: portraitSize), flipped: true) { rect in
            let square = NSBezierPath(roundedRect: rect.insetBy(dx: 0.5, dy: 0.5), xRadius: 3, yRadius: 3)
            SidebarTone.primary(0.10).setFill()
            square.fill()
            SidebarTone.primary(0.24).setStroke()
            square.lineWidth = 1
            square.stroke()
            FileTile.symbol(symbol, point: 10, at: CGPoint(x: rect.midX, y: rect.midY),
                            color: .secondaryLabelColor, weight: .semibold)
            return true
        }
    }

    private var queueButtons: [PreviewButton] {
        var queue = visible.compactMap { buttons[$0.id] }
        if canExpand { queue.insert(more, at: Self.limit) }
        return queue
    }

    private func moveFocus(from button: PreviewButton, backward: Bool) -> Bool {
        let order = (selected == nil ? [] : [cancel]) + queueButtons
        guard let current = order.firstIndex(of: button) else { return false }
        let next = current + (backward ? -1 : 1)
        guard order.indices.contains(next) else { return false }
        return window?.makeFirstResponder(order[next]) == true
    }

    private func queueRows(width: CGFloat) -> [ArraySlice<PreviewButton>] {
        let columns = max(1, Int((max(0, width - inset * 2) + gap) / (tile + gap)))
        let controls = queueButtons
        let baseCount = Self.limit + 1  // Seven portraits and the overflow control.
        func rows(_ buttons: ArraySlice<PreviewButton>) -> [ArraySlice<PreviewButton>] {
            stride(from: buttons.startIndex, to: buttons.endIndex, by: columns).map {
                buttons[$0..<min($0 + columns, buttons.endIndex)]
            }
        }
        return rows(controls.prefix(baseCount)) + rows(controls.dropFirst(baseCount))
    }

    private var headerHeight: CGFloat { (chief == nil ? 0 : 22) + (selected == nil ? 0 : 62) }
    private func contentHeight(rowCount: Int) -> CGFloat {
        guard rowCount > 0 || headerHeight > 0 else { return 0 }
        return inset * 2 + headerHeight + CGFloat(rowCount) * (tile + gap)
    }

    func fittingHeight(width: CGFloat) -> CGFloat {
        contentHeight(rowCount: queueRows(width: width).count)
    }

    override func layout() {
        super.layout()
        let width = contentSize.width
        let rows = queueRows(width: width)
        let height = contentHeight(rowCount: rows.count)
        if surface.frame.size != CGSize(width: width, height: height) {
            surface.setFrameSize(CGSize(width: width, height: height))
            keyOrderChanged = true
        }
        chiefImage.frame = CGRect(x: inset + 1, y: inset + 1, width: portraitSize, height: portraitSize)
        chiefLabel.frame = CGRect(x: inset + 22, y: inset + 3, width: max(0, width - 26), height: 15)
        let previewY = inset + (chief == nil ? 0 : 22)
        previewLabel.frame = CGRect(x: 0, y: previewY, width: width, height: 14)
        cancel.frame = CGRect(x: max(0, width - 17), y: previewY, width: 15, height: 15)
        ownerImage.frame = CGRect(x: (width - 18) / 2, y: previewY + 16, width: 18, height: 18)
        staffImage.frame = CGRect(x: (width - 18) / 2, y: previewY + 38, width: 18, height: 18)

        for (row, buttons) in rows.enumerated() {
            let y = inset + headerHeight + CGFloat(row) * (tile + gap)
            for (column, button) in buttons.enumerated() {
                let x = inset + CGFloat(column) * (tile + gap)
                button.frame = CGRect(x: x, y: y, width: tile, height: tile)
            }
        }
        if keyOrderChanged {
            keyOrderChanged = false
            window?.recalculateKeyViewLoop()
        }
    }
}
