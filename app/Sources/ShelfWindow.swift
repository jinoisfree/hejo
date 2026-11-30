import AppKit

/// Who an employee is, as the windows need it; the controller's roster answers.
struct ShelfPeople {
    var name: (String) -> String
    var aliases: (String) -> [String]
    var avatar: (String) -> ProfileAvatar
    var open: (String) -> Void
}

private final class FlippedView: NSView { override var isFlipped: Bool { true } }

/// The window's own background, drawn so that a snapshot of the content also shows the right colour.
final class ShelfBackground: NSView {
    override func draw(_ dirtyRect: NSRect) { NSColor.windowBackgroundColor.setFill(); bounds.fill() }
}

/// A small round-cornered label background that follows the window's appearance because it is drawn, not cached.
private final class ShelfBadge: NSView {
    let label: NSTextField
    init(_ text: String) {
        label = NSTextField(labelWithString: text)
        super.init(frame: .zero)
        label.font = .systemFont(ofSize: 10, weight: .medium)
        label.textColor = .secondaryLabelColor
        label.translatesAutoresizingMaskIntoConstraints = false
        addSubview(label)
        NSLayoutConstraint.activate([
            label.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 7), label.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -7),
            label.topAnchor.constraint(equalTo: topAnchor, constant: 2), label.bottomAnchor.constraint(equalTo: bottomAnchor, constant: -2),
        ])
        setContentHuggingPriority(.required, for: .horizontal)
        setContentCompressionResistancePriority(.required, for: .horizontal)
    }
    required init?(coder: NSCoder) { fatalError() }
    override func draw(_ dirtyRect: NSRect) {
        NSColor.quaternaryLabelColor.setFill()
        NSBezierPath(roundedRect: bounds, xRadius: bounds.height / 2, yRadius: bounds.height / 2).fill()
    }
}

/// An employee's photo; pressing it opens that employee's card.
final class ShelfAvatarButton: NSView {
    let employee: String
    private let avatar: ProfileAvatar, display: String, onOpen: (String) -> Void
    init(employee: String, size: CGFloat, people: ShelfPeople) {
        self.employee = employee; avatar = people.avatar(employee); display = people.name(employee); onOpen = people.open
        super.init(frame: NSRect(x: 0, y: 0, width: size, height: size))
        toolTip = display
        translatesAutoresizingMaskIntoConstraints = false
        widthAnchor.constraint(equalToConstant: size).isActive = true
        heightAnchor.constraint(equalToConstant: size).isActive = true
    }
    required init?(coder: NSCoder) { fatalError() }
    override func draw(_ dirtyRect: NSRect) { avatar.draw(in: bounds, name: display) }
    override func mouseDown(with event: NSEvent) { activate() }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    func activate() { onOpen(employee) }
}

/// One entry: plain title in bold, what it does, when to take it out, its original name, and who can use it.
final class ShelfRowView: NSView {
    init(_ row: ShelfRow, people: ShelfPeople) {
        super.init(frame: .zero)
        translatesAutoresizingMaskIntoConstraints = false
        func text(_ value: String, size: CGFloat, weight: NSFont.Weight = .regular, color: NSColor) -> NSTextField {
            let label = NSTextField(wrappingLabelWithString: value)
            label.font = .systemFont(ofSize: size, weight: weight); label.textColor = color
            label.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
            return label
        }
        let title = text(row.title, size: 14, weight: .bold, color: .labelColor)
        let spacer = NSView()
        spacer.setContentHuggingPriority(.init(1), for: .horizontal)
        title.setContentHuggingPriority(.defaultHigh, for: .horizontal)
        let head = NSStackView(views: [title, spacer])
        head.orientation = .horizontal; head.alignment = .centerY; head.spacing = 8
        for badge in row.badges { head.addArrangedSubview(ShelfBadge(badge)) }
        var lines: [NSView] = [head]
        if !row.what.isEmpty { lines.append(text(row.what, size: 13, color: .labelColor)) }
        if !row.when.isEmpty { lines.append(text("언제? " + row.when, size: 12, color: .secondaryLabelColor)) }
        let foot = NSStackView(); foot.orientation = .horizontal; foot.alignment = .centerY; foot.spacing = 4
        if let original = row.original { foot.addArrangedSubview(text("원래 이름 · " + original, size: 11, color: .tertiaryLabelColor)) }
        foot.addArrangedSubview(NSView())
        for id in row.people.prefix(8) { foot.addArrangedSubview(ShelfAvatarButton(employee: id, size: 22, people: people)) }
        if row.people.count > 8 { foot.addArrangedSubview(text("+\(row.people.count - 8)", size: 11, color: .tertiaryLabelColor)) }
        if foot.arrangedSubviews.count > 1 { lines.append(foot) }
        let stack = NSStackView(views: lines)
        stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 3
        stack.translatesAutoresizingMaskIntoConstraints = false
        addSubview(stack)
        let line = NSBox(); line.boxType = .separator; line.translatesAutoresizingMaskIntoConstraints = false
        addSubview(line)
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 18), stack.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -18),
            stack.topAnchor.constraint(equalTo: topAnchor, constant: 10), stack.bottomAnchor.constraint(equalTo: line.topAnchor, constant: -10),
            line.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 18), line.trailingAnchor.constraint(equalTo: trailingAnchor), line.bottomAnchor.constraint(equalTo: bottomAnchor),
        ])
        for view in lines { view.widthAnchor.constraint(equalTo: stack.widthAnchor).isActive = true }
    }
    required init?(coder: NSCoder) { fatalError() }
}

/// A scrolling column of headings, rows and one-line notes; the windows rebuild it whole.
final class ShelfColumn: NSScrollView {
    private let stack = NSStackView()
    private let content = FlippedView()
    override init(frame: NSRect) {
        super.init(frame: frame)
        hasVerticalScroller = true; drawsBackground = false; borderType = .noBorder
        stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 0
        stack.translatesAutoresizingMaskIntoConstraints = false
        content.translatesAutoresizingMaskIntoConstraints = false
        content.addSubview(stack)
        documentView = content
        NSLayoutConstraint.activate([
            stack.leadingAnchor.constraint(equalTo: content.leadingAnchor), stack.trailingAnchor.constraint(equalTo: content.trailingAnchor),
            stack.topAnchor.constraint(equalTo: content.topAnchor), stack.bottomAnchor.constraint(equalTo: content.bottomAnchor, constant: -8),
            content.widthAnchor.constraint(equalTo: contentView.widthAnchor),
        ])
    }
    required init?(coder: NSCoder) { fatalError() }
    var items: [NSView] { stack.arrangedSubviews }
    func replace(with views: [NSView]) {
        for view in stack.arrangedSubviews { stack.removeArrangedSubview(view); view.removeFromSuperview() }
        for view in views { stack.addArrangedSubview(view); view.widthAnchor.constraint(equalTo: stack.widthAnchor).isActive = true }
        contentView.scroll(to: .zero)
    }
    static func heading(_ value: String) -> NSView {
        let label = NSTextField(labelWithString: value)
        label.font = .systemFont(ofSize: 12, weight: .semibold); label.textColor = .secondaryLabelColor
        let box = NSView(); label.translatesAutoresizingMaskIntoConstraints = false; box.addSubview(label)
        NSLayoutConstraint.activate([label.leadingAnchor.constraint(equalTo: box.leadingAnchor, constant: 18), label.topAnchor.constraint(equalTo: box.topAnchor, constant: 14),
                                     label.bottomAnchor.constraint(equalTo: box.bottomAnchor, constant: -4), label.trailingAnchor.constraint(lessThanOrEqualTo: box.trailingAnchor, constant: -18)])
        return box
    }
    static func note(_ value: String, tone: NSColor = .secondaryLabelColor) -> NSView {
        let label = NSTextField(wrappingLabelWithString: value)
        label.font = .systemFont(ofSize: 13); label.textColor = tone
        let box = NSView(); label.translatesAutoresizingMaskIntoConstraints = false; box.addSubview(label)
        NSLayoutConstraint.activate([label.leadingAnchor.constraint(equalTo: box.leadingAnchor, constant: 18), label.trailingAnchor.constraint(equalTo: box.trailingAnchor, constant: -18),
                                     label.topAnchor.constraint(equalTo: box.topAnchor, constant: 12), label.bottomAnchor.constraint(equalTo: box.bottomAnchor, constant: -12)])
        return box
    }
}

/// The window listing every guidebook and tool in plain words; read only.
@MainActor final class ShelfWindow: NSObject, NSWindowDelegate {
    enum Tab: Int { case guidebooks, tools }
    let window: NSWindow
    private let model: ShelfModel
    private let people: ShelfPeople
    private let employeeChoice = NSPopUpButton(frame: .zero, pullsDown: false)
    private let tabs = NSSegmentedControl(labels: ["가이드북", "도구"], trackingMode: .selectOne, target: nil, action: nil)
    private let refreshButton = NSButton(title: "새로 고침", target: nil, action: nil)
    let column = ShelfColumn(frame: .zero)
    private(set) var employee: String?
    private(set) var tab = Tab.guidebooks
    private var choices: [String?] = [nil]

    init(model: ShelfModel, people: ShelfPeople) {
        self.model = model; self.people = people
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 560, height: 640), styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        super.init()
        window.title = "가이드북·도구 · hejo"; window.isReleasedWhenClosed = false; window.minSize = NSSize(width: 460, height: 420)
        window.delegate = self
        let intro = NSTextField(wrappingLabelWithString: ShelfModel.intro)
        intro.font = .systemFont(ofSize: 13); intro.textColor = .labelColor
        tabs.selectedSegment = 0; tabs.target = self; tabs.action = #selector(tabChanged)
        employeeChoice.target = self; employeeChoice.action = #selector(employeeChanged)
        refreshButton.target = self; refreshButton.action = #selector(refresh); refreshButton.bezelStyle = .rounded
        let controls = NSStackView(views: [employeeChoice, tabs, NSView(), refreshButton])
        controls.orientation = .horizontal; controls.spacing = 10; controls.alignment = .centerY
        let top = NSStackView(views: [intro, controls]); top.orientation = .vertical; top.alignment = .leading; top.spacing = 10
        top.translatesAutoresizingMaskIntoConstraints = false
        let separator = NSBox(); separator.boxType = .separator; separator.translatesAutoresizingMaskIntoConstraints = false
        column.translatesAutoresizingMaskIntoConstraints = false
        let root = ShelfBackground(); root.addSubview(top); root.addSubview(separator); root.addSubview(column)
        window.contentView = root
        NSLayoutConstraint.activate([
            top.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 18), top.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -18),
            top.topAnchor.constraint(equalTo: root.topAnchor, constant: 16), controls.widthAnchor.constraint(equalTo: top.widthAnchor), intro.widthAnchor.constraint(equalTo: top.widthAnchor),
            separator.topAnchor.constraint(equalTo: top.bottomAnchor, constant: 12), separator.leadingAnchor.constraint(equalTo: root.leadingAnchor), separator.trailingAnchor.constraint(equalTo: root.trailingAnchor),
            column.topAnchor.constraint(equalTo: separator.bottomAnchor), column.leadingAnchor.constraint(equalTo: root.leadingAnchor),
            column.trailingAnchor.constraint(equalTo: root.trailingAnchor), column.bottomAnchor.constraint(equalTo: root.bottomAnchor),
        ])
        model.observe(self) { [weak self] in self?.rebuild() }
        rebuild()
    }
    func show() {
        model.refresh()
        OptionWindows.show(window)
    }
    var onClose: (() -> Void)?
    func windowWillClose(_ notification: Notification) { onClose?() }
    @objc func refresh() { model.refresh() }
    @objc private func tabChanged() { tab = Tab(rawValue: tabs.selectedSegment) ?? .guidebooks; rebuild() }
    @objc private func employeeChanged() {
        let index = employeeChoice.indexOfSelectedItem
        employee = choices.indices.contains(index) ? choices[index] : nil
        rebuild()
    }
    /// Test and menu entry points that stand in for pressing the controls.
    func choose(employee id: String?) {
        guard let index = choices.firstIndex(where: { $0 == id }) else { return }
        employeeChoice.selectItem(at: index); employeeChanged()
    }
    func choose(tab value: Tab) { tabs.selectedSegment = value.rawValue; tabChanged() }

    private func rebuild() {
        let known = model.employeeIDs
        choices = [nil] + known.map { Optional($0) }
        employeeChoice.removeAllItems()
        employeeChoice.addItems(withTitles: ["모든 에이전트"] + known.map(people.name))
        if let employee, !known.contains(employee) { self.employee = nil }
        employeeChoice.selectItem(at: choices.firstIndex(where: { $0 == self.employee }) ?? 0)
        refreshButton.isEnabled = !model.loading
        if let message = model.message { column.replace(with: [ShelfColumn.note(message)]); return }
        if model.state != .ready { column.replace(with: [ShelfColumn.note("불러오는 중이에요…")]); return }
        var views: [NSView] = []
        switch tab {
        case .guidebooks:
            let rows = model.guidebooks(for: employee)
            views = rows.isEmpty ? [ShelfColumn.note("보여 줄 가이드북이 없어요.")] : rows.map { ShelfRowView($0, people: people) }
        case .tools:
            for section in model.tools(for: employee) {
                if let title = section.title { views.append(ShelfColumn.heading(title)) }
                views += section.rows.map { ShelfRowView($0, people: people) }
            }
            if views.isEmpty { views = [ShelfColumn.note("보여 줄 도구가 없어요.")] }
        }
        column.replace(with: views)
    }
}
