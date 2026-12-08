import AppKit

/// One employee's settings: photo, name, and the skills and tools that employee may use, in plain words.
/// Read only: the list comes from the gate's `hermes-shelf` run for this request and is not kept.
/// Ported from the public line (1be6812b) app/Sources/StaffCardWindow.swift; the screen says "스킬" for the
/// wire's guidebooks, and only this employee's entries are drawn (AC-PD-03E).
@MainActor final class StaffCardWindow: NSObject, NSWindowDelegate {
    static let skillsHeading = "스킬"
    static let toolsHeading = "도구"
    let window: NSWindow
    let employee: String
    private let model: ShelfModel
    private let people: ShelfPeople
    let column = ShelfColumn(frame: .zero)
    private let header = NSView()
    var onClose: (() -> Void)?

    init(employee: String, model: ShelfModel, people: ShelfPeople) {
        self.employee = employee; self.model = model; self.people = people
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 520, height: 620), styleMask: [.titled, .closable, .resizable], backing: .buffered, defer: false)
        super.init()
        window.title = "직원 설정 · " + people.name(employee); window.isReleasedWhenClosed = false; window.minSize = NSSize(width: 440, height: 420)
        window.delegate = self
        let root = ShelfBackground()
        header.translatesAutoresizingMaskIntoConstraints = false
        column.translatesAutoresizingMaskIntoConstraints = false
        let separator = NSBox(); separator.boxType = .separator; separator.translatesAutoresizingMaskIntoConstraints = false
        root.addSubview(header); root.addSubview(separator); root.addSubview(column)
        window.contentView = root
        NSLayoutConstraint.activate([
            header.topAnchor.constraint(equalTo: root.topAnchor, constant: 16), header.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 18),
            header.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -18),
            separator.topAnchor.constraint(equalTo: header.bottomAnchor, constant: 12), separator.leadingAnchor.constraint(equalTo: root.leadingAnchor), separator.trailingAnchor.constraint(equalTo: root.trailingAnchor),
            column.topAnchor.constraint(equalTo: separator.bottomAnchor), column.leadingAnchor.constraint(equalTo: root.leadingAnchor),
            column.trailingAnchor.constraint(equalTo: root.trailingAnchor), column.bottomAnchor.constraint(equalTo: root.bottomAnchor),
        ])
        buildHeader()
        model.observe(self) { [weak self] in self?.rebuild() }
        rebuild()
    }
    func show() {
        model.refresh()
        OptionWindows.show(window)
    }
    func windowWillClose(_ notification: Notification) { onClose?() }

    private func buildHeader() {
        let photo = ShelfAvatarButton(employee: employee, size: 56, people: ShelfPeople(name: people.name, aliases: people.aliases, avatar: people.avatar, open: { _ in }))
        let name = NSTextField(labelWithString: people.name(employee))
        name.font = .systemFont(ofSize: 20, weight: .bold); name.textColor = .labelColor
        var labels: [NSView] = [name]
        let aliases = people.aliases(employee)
        if !aliases.isEmpty {
            let nick = NSTextField(labelWithString: "별칭 · " + aliases.joined(separator: ", "))
            nick.font = .systemFont(ofSize: 12); nick.textColor = .secondaryLabelColor
            labels.append(nick)
        }
        let text = NSStackView(views: labels); text.orientation = .vertical; text.alignment = .leading; text.spacing = 3
        let row = NSStackView(views: [photo, text]); row.orientation = .horizontal; row.alignment = .centerY; row.spacing = 14
        row.translatesAutoresizingMaskIntoConstraints = false
        header.addSubview(row)
        NSLayoutConstraint.activate([row.leadingAnchor.constraint(equalTo: header.leadingAnchor), row.trailingAnchor.constraint(lessThanOrEqualTo: header.trailingAnchor),
                                     row.topAnchor.constraint(equalTo: header.topAnchor), row.bottomAnchor.constraint(equalTo: header.bottomAnchor)])
    }

    private func rebuild() {
        if let message = model.message { column.replace(with: [ShelfColumn.note(message)]); return }
        if model.state != .ready { column.replace(with: [ShelfColumn.note("불러오는 중이에요…")]); return }
        guard model.knows(employee) else { column.replace(with: [ShelfColumn.note(ShelfModel.missingEmployee)]); return }
        var views: [NSView] = [ShelfColumn.heading(Self.skillsHeading)]
        let skills = model.guidebooks(for: employee)
        views += skills.isEmpty ? [ShelfColumn.note("쓸 수 있는 스킬이 없어요.")] : skills.map { ShelfRowView(withoutPeople($0), people: people) }
        views.append(ShelfColumn.heading(Self.toolsHeading))
        var tools: [NSView] = []
        for section in model.tools(for: employee) {
            if let title = section.title { tools.append(ShelfColumn.heading(title)) }
            tools += section.rows.map { ShelfRowView(withoutPeople($0), people: people) }
        }
        views += tools.isEmpty ? [ShelfColumn.note("꺼낼 수 있는 도구가 없어요.")] : tools
        views.append(ShelfColumn.note(ShelfModel.cardNote))
        column.replace(with: views)
    }
    /// In one employee's settings the employee is the only person, so the row's photo strip is left out, and the
    /// source shelf labels ("우리 선반" …) are not shown (2026-12-08 decision); the plain-words notice stays.
    private func withoutPeople(_ row: ShelfRow) -> ShelfRow {
        var plain = row; plain.people = []
        plain.badges = row.badges.filter { !ShelfModel.origins.values.contains($0) }
        return plain
    }
}

/// The open settings windows, one per employee: opening an open one brings it forward.
@MainActor final class StaffCards {
    private(set) var windows: [String: StaffCardWindow] = [:]
    private let model: ShelfModel
    private let people: () -> ShelfPeople
    var appearance: () -> NSAppearance? = { nil }
    var onClosed: () -> Void = {}
    init(model: ShelfModel, people: @escaping () -> ShelfPeople) { self.model = model; self.people = people }
    @discardableResult func show(_ employee: String) -> StaffCardWindow {
        let card = windows[employee] ?? {
            let made = StaffCardWindow(employee: employee, model: model, people: people())
            made.onClose = { [weak self, weak made] in
                guard let self, let made else { return }
                self.model.stopObserving(made); self.windows[employee] = nil; self.onClosed()
            }
            windows[employee] = made
            return made
        }()
        card.window.appearance = appearance()
        card.show()
        return card
    }
    var anyVisible: Bool { windows.values.contains { $0.window.isVisible } }
}
