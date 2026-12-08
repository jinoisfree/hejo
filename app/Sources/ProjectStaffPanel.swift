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
        var workArea = CGRect.zero
        override func draw(_ dirtyRect: NSRect) {
            guard !workArea.isEmpty else { return }
            let path = NSBezierPath(roundedRect:workArea.insetBy(dx:0.5,dy:0.5),xRadius:8,yRadius:8)
            NSColor.labelColor.withAlphaComponent(0.03).setFill()
            path.fill()
            NSColor.separatorColor.setStroke()
            path.stroke()
        }
        override var isFlipped: Bool { true }
    }

    final class WorkRoute: NSView {
        var received = false
        override var isFlipped: Bool { true }

        override func draw(_ dirtyRect: NSRect) {
            guard received else {
                NSColor.gray.setFill()
                bounds.fill()
                return
            }
            NSColor.controlAccentColor.setStroke()
            let arrow = NSBezierPath()
            let x = bounds.midX, end = bounds.maxY - 1
            arrow.move(to: CGPoint(x: x, y: 0))
            arrow.line(to: CGPoint(x: x, y: end))
            arrow.move(to: CGPoint(x: x - 3, y: end - 3))
            arrow.line(to: CGPoint(x: x, y: end))
            arrow.line(to: CGPoint(x: x + 3, y: end - 3))
            arrow.lineWidth = 1.5
            arrow.lineCapStyle = .round
            arrow.lineJoinStyle = .round
            arrow.stroke()
        }

        override func hitTest(_ point: NSPoint) -> NSView? { nil }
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
    let deliveryView = ProjectDeliveryView()
    private let workRoute = WorkRoute()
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
    private var directReceiptAttempt: UUID?
    private var receiptTimeout: Task<Void, Never>?
    private var expanded = false
    private var scope: String?
    private var keyOrderChanged = true
    private let inset: CGFloat = 3
    private let tile: CGFloat = 20
    private let portraitSize: CGFloat = 17
    private let gap: CGFloat = 1

    var expandedPresentation = false {
        didSet { if expandedPresentation != oldValue { needsLayout = true; deliveryView.spread = expandedPresentation } }
    }
    private let waitingLabel = NSTextField(labelWithString: "대기 직원")
    private let ownerLabel = NSTextField(labelWithString: "사용자")
    var onHeightChange: (() -> Void)?
    var onPreview: ((String?) -> Void)?
    var previewedEmployee: String? { selected }
    private var waiting: [Portrait] { roster.filter { person in person.id != selected && deliveryView.delivery?.nodes.contains(.employee(person.id)) != true } }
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
        workRoute.wantsLayer = true
        workRoute.setAccessibilityElement(false)
        workRoute.isHidden = true
        ownerImage.contentTintColor = .secondaryLabelColor
        describe(ownerImage, "사용자")
        describe(cancel, "미리보기 취소")
        let cancelSymbol = NSImage(systemSymbolName: "xmark", accessibilityDescription: nil)
        cancel.image = cancelSymbol?.withSymbolConfiguration(.init(pointSize: 9, weight: .semibold))
        more.panel = self
        cancel.panel = self
        more.invoke = { [weak self] in self?.toggleExpansion() }
        cancel.invoke = { [weak self] in _ = self?.cancelPreview() }
        for label in [waitingLabel, ownerLabel] {
            label.font = .systemFont(ofSize: 9)
            label.textColor = .secondaryLabelColor
            label.alignment = .center
            surface.addSubview(label)
        }
        deliveryView.isHidden = true
        deliveryView.wantsLayer = true
        deliveryView.setAccessibilityElement(true)
        deliveryView.setAccessibilityRole(.image)
        for view in [workRoute, deliveryView, chiefImage, chiefLabel, previewLabel, ownerImage, staffImage, cancel, more] {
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
        if changedScope || !roster.contains(where: { $0.id == selected }) {
            selected = nil
            clearDirectReceipt()
        }
        if changedScope { expanded = false; scrollToTop() }
        if chief != self.chief {
            self.chief = chief
            chiefImage.image = chief?.image(size: portraitSize)
            describe(chiefImage, chief.map { "비서실장 · " + $0.name } ?? "")
        }
        updateControls()
    }

    @discardableResult func cancelPreview(notify: Bool = true) -> Bool {
        guard let previous = selected else { return false }
        let restoreFocus = (window?.firstResponder as? NSView)?.isDescendant(of: self) == true
        selected = nil
        clearDirectReceipt()
        updateControls()
        layoutSubtreeIfNeeded()
        if restoreFocus { window?.makeFirstResponder(buttons[previous] ?? more) }
        if notify { onPreview?(nil) }
        return true
    }

    func showDelivery(_ flow: ProjectDelivery?, reducedMotion: Bool) {
        let people = roster + [chief].compactMap { $0 }
        let displayed = flow.flatMap { candidate in
            candidate.nodes.allSatisfy { node in
                if case .employee(let id) = node { return people.contains { $0.id == id } }
                return true
            } ? candidate : nil
        }
        let changed = deliveryView.delivery != displayed
        deliveryView.update(displayed, portraits: people, reducedMotion: reducedMotion)
        if changed {
            deliveryView.isHidden = displayed == nil
            updateControls()
        }
    }

    func restorePreview(_ id: String) {
        guard roster.contains(where: { $0.id == id }) else { return }
        clearDirectReceipt()
        selected = id
        updateControls()
        scrollToTop()
    }

    func beginDirectReceipt(for employee: String) -> UUID? {
        guard selected == employee else { return nil }
        clearDirectReceipt()
        let attempt = UUID()
        directReceiptAttempt = attempt
        return attempt
    }

    func showDirectReceipt(_ attempt: UUID, reducedMotion: Bool) {
        guard directReceiptAttempt == attempt else { return }
        directReceiptAttempt = nil
        workRoute.received = true
        previewLabel.stringValue = "요청 접수"
        needsLayout = true
        workRoute.needsDisplay = true
        if !reducedMotion {
            let fadeIn = CABasicAnimation(keyPath: "opacity")
            fadeIn.fromValue = 0.45
            fadeIn.toValue = 1
            fadeIn.duration = 0.22
            workRoute.layer?.add(fadeIn, forKey: "direct-receipt")
        }
        receiptTimeout = Task { [weak self] in
            try? await Task.sleep(for: .seconds(2))
            guard !Task.isCancelled else { return }
            self?.clearDirectReceipt()
        }
    }

    func clearDirectReceipt() {
        directReceiptAttempt = nil
        receiptTimeout?.cancel()
        receiptTimeout = nil
        guard workRoute.received else { return }
        workRoute.received = false
        workRoute.layer?.removeAnimation(forKey: "direct-receipt")
        previewLabel.stringValue = "미리보기"
        needsLayout = true
        workRoute.needsDisplay = true
    }

    private func select(_ id: String) {
        restorePreview(id)
        onPreview?(id)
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
        ownerImage.isHidden = scope == nil
        for view in [previewLabel, staffImage, cancel] { view.isHidden = selected == nil }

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
        let columns = expandedPresentation ? 4 : max(1, Int((max(0, width - inset * 2) + gap) / (tile + gap)))
        let controls = queueButtons
        let baseCount = Self.limit + 1  // Seven portraits and the overflow control.
        func rows(_ buttons: ArraySlice<PreviewButton>) -> [ArraySlice<PreviewButton>] {
            stride(from: buttons.startIndex, to: buttons.endIndex, by: columns).map {
                buttons[$0..<min($0 + columns, buttons.endIndex)]
            }
        }
        return rows(controls.prefix(baseCount)) + rows(controls.dropFirst(baseCount))
    }

    private var workHeight: CGFloat {
        guard scope != nil else { return 0 }
        if deliveryView.delivery != nil { return deliveryView.diagramHeight }
        if selected != nil { return 62 }
        return chief == nil ? 22 : 48
    }
    private func contentHeight(rowCount: Int) -> CGFloat {
        guard rowCount > 0 || workHeight > 0 else { return 0 }
        return inset * 2 + workHeight + (expandedPresentation && rowCount > 0 ? 22 : 0) + CGFloat(rowCount) * (expandedPresentation ? 27 : tile + gap)
    }

    func fittingHeight(width: CGFloat) -> CGFloat {
        contentHeight(rowCount: queueRows(width: width).count)
    }

    private func layoutWorkArea(width: CGFloat) {
        waitingLabel.isHidden = !expandedPresentation || queueButtons.isEmpty
        waitingLabel.frame = CGRect(x:2,y:inset+workHeight+3,width:44,height:14)
        ownerLabel.isHidden = true
        if deliveryView.delivery != nil {
            for view in [chiefImage, chiefLabel, ownerImage, staffImage, previewLabel, workRoute, cancel] { view.isHidden = true }
            deliveryView.frame = CGRect(x: 0, y: inset, width: width, height: workHeight)
            return
        }
        let preview = selected != nil
        let faceSize: CGFloat = 18
        let faceX = (width - faceSize) / 2
        previewLabel.frame = CGRect(x: 0, y: inset, width: width, height: 14)
        cancel.frame = CGRect(x: max(0, width - 17), y: inset, width: 15, height: 15)
        ownerImage.frame = CGRect(x: faceX, y: inset + (preview ? 14 : 0), width: faceSize, height: faceSize)
        let targetY = ownerImage.frame.maxY + 8
        staffImage.frame = CGRect(x: faceX, y: targetY, width: faceSize, height: faceSize)
        // Keep the chief's portrait available at the side of a direct preview.
        chiefImage.frame = CGRect(x: preview ? inset + 1 : (width - portraitSize) / 2,
                                  y: preview ? ownerImage.frame.minY : targetY,
                                  width: portraitSize, height: portraitSize)
        let labelX = chiefImage.frame.maxX + 3
        let labelLimit = (preview ? ownerImage.frame.minX : width) - inset
        let labelWidth = max(0, labelLimit - labelX)
        chiefLabel.frame = CGRect(x: labelX, y: chiefImage.frame.minY + 2, width: labelWidth, height: 15)
        chiefLabel.isHidden = chief == nil || (preview && labelWidth < 22)

        if expandedPresentation && !preview {
            ownerImage.frame.origin = CGPoint(x: width*0.25-faceSize/2,y:7)
            chiefImage.frame.origin = CGPoint(x:width*0.75-portraitSize/2,y:7)
            ownerLabel.isHidden = false
            ownerLabel.frame = CGRect(x:ownerImage.frame.midX-24,y:27,width:48,height:14)
            chiefLabel.frame = CGRect(x:chiefImage.frame.midX-24,y:27,width:48,height:14)
            chiefLabel.alignment = .center
            workRoute.isHidden = chief == nil
            workRoute.frame = CGRect(x:ownerImage.frame.maxX+2,y:ownerImage.frame.midY,width:max(1,chiefImage.frame.minX-ownerImage.frame.maxX-4),height:1)
            return
        }
        let target = preview ? staffImage : chiefImage
        workRoute.isHidden = scope == nil || target.isHidden
        let routeWidth: CGFloat = workRoute.received ? 9 : 1
        workRoute.frame = workRoute.isHidden ? .zero : CGRect(
            x: ownerImage.frame.midX - routeWidth / 2, y: ownerImage.frame.maxY,
            width: routeWidth, height: target.frame.minY - ownerImage.frame.maxY)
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
        let area = expandedPresentation ? CGRect(x:0,y:0,width:width,height:workHeight+3) : .zero
        if surface.workArea != area { surface.workArea = area; surface.needsDisplay = true }
        layoutWorkArea(width: width)

        for (row, buttons) in rows.enumerated() {
            let y = inset + workHeight + (expandedPresentation ? 22 : 0) + CGFloat(row) * (expandedPresentation ? 27 : tile + gap)
            for (column, button) in buttons.enumerated() {
                let x = expandedPresentation ? (CGFloat(column)+0.5)*width/4-tile/2 : inset + CGFloat(column) * (tile + gap)
                button.frame = CGRect(x: x, y: y, width: tile, height: tile)
            }
        }
        if keyOrderChanged {
            keyOrderChanged = false
            window?.recalculateKeyViewLoop()
        }
    }
}
