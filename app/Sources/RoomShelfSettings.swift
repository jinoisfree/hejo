import AppKit

struct RoomShelfScope: Equatable {
    let roomID: String
    let employeeID: String
    let threadID: String
}

struct RoomShelfItem {
    enum Kind: String, Decodable {
        case tool, guidebook

        var title: String {
            switch self {
            case .tool: "도구"
            case .guidebook: "가이드북"
            }
        }
    }

    let id: String
    let kind: Kind
    let title: String
    let pinned: Bool?
    let lastUsed: Date?
}

enum RoomShelfLookup {
    case items([RoomShelfItem])
    case unsupported
}

/// Consumes a door-projected view for one member. Without a provider it shows no catalog data.
@MainActor final class RoomShelfSettings: NSView, NSTableViewDataSource, NSTableViewDelegate {
    typealias Query = @MainActor (RoomShelfScope) async throws -> RoomShelfLookup
    /// Pins (true) or unpins (false) one reference of the room. The door checks everything again.
    typealias PinChange = @MainActor (RoomShelfScope, RoomShelfItem.Kind, String, Bool) async throws -> Void

    private enum Column: String, CaseIterable {
        case title, kind, pin, lastUsed

        var title: String {
            switch self {
            case .title: "이름"
            case .kind: "종류"
            case .pin: "고정"
            case .lastUsed: "마지막 사용"
            }
        }
        var width: CGFloat {
            switch self {
            case .title: 121
            case .kind: 71
            case .pin: 92
            case .lastUsed: 122
            }
        }
    }

    private struct Choice: Equatable {
        let id: String
        let name: String
    }
    private struct Context: Equatable {
        let scope: RoomShelfScope
        let epoch: Int
    }

    override var isFlipped: Bool { true }
    let members = NSPopUpButton(frame: .zero, pullsDown: false)
    let threads = NSPopUpButton(frame: .zero, pullsDown: false)
    let refreshButton = NSButton(title: "새로 조회", target: nil, action: nil)
    let status = NSTextField(wrappingLabelWithString: "")
    let table = NSTableView()
    private(set) var items: [RoomShelfItem] = []
    var query: Query? { didSet { load() } }
    var pinChange: PinChange?

    private var options: [Choice] = []
    private var threadOptions: [Choice] = []
    private var roomID: String?
    private var epoch = 0
    private var connected = false
    private var visible = false
    private var context: Context?
    private var request: Task<Void, Never>?
    private var generation = 0
    private var pinning: Task<Void, Never>?

    init() {
        super.init(frame: NSRect(x: 0, y: 0, width: 420, height: 432))
        let label = NSTextField(labelWithString: "에이전트")
        label.frame = NSRect(x: 0, y: 7, width: 57, height: 21)
        members.frame = NSRect(x: 62, y: 0, width: 242, height: 30)
        members.setAccessibilityLabel(label.stringValue)
        members.menu?.autoenablesItems = false
        members.target = self
        members.action = #selector(selectScope)
        let threadLabel = NSTextField(labelWithString: "스레드")
        threadLabel.frame = NSRect(x: 0, y: 40, width: 57, height: 21)
        threads.frame = NSRect(x: 62, y: 33, width: 358, height: 30)
        threads.setAccessibilityLabel(threadLabel.stringValue)
        threads.menu?.autoenablesItems = false
        threads.target = self
        threads.action = #selector(selectScope)
        refreshButton.frame = NSRect(x: 313, y: 0, width: 107, height: 30)
        refreshButton.bezelStyle = .rounded
        refreshButton.target = self
        refreshButton.action = #selector(load)
        status.frame = NSRect(x: 0, y: 70, width: 420, height: 39)
        status.textColor = .secondaryLabelColor

        let scroll = NSScrollView(frame: NSRect(x: 0, y: 113, width: 420, height: 313))
        scroll.borderType = .bezelBorder
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        scroll.documentView = table
        table.headerView = NSTableHeaderView()
        table.allowsColumnReordering = false
        table.usesAlternatingRowBackgroundColors = true
        table.setAccessibilityLabel("방 선반의 도구와 가이드북")
        for column in Column.allCases {
            let view = NSTableColumn(identifier: NSUserInterfaceItemIdentifier(column.rawValue))
            view.title = column.title
            view.width = column.width
            table.addTableColumn(view)
        }
        table.dataSource = self
        table.delegate = self

        for view in [label, members, threadLabel, threads, refreshButton, status, scroll] as [NSView] { addSubview(view) }
        refresh(room: nil, employees: [], connected: false, epoch: 0, visible: false)
    }

    required init?(coder: NSCoder) { fatalError() }
    deinit { request?.cancel(); pinning?.cancel() }

    func refresh(room: Room?, employees: [Employee], threads availableThreads: [ConversationThread] = [],
                 connected: Bool, epoch: Int, visible: Bool) {
        let active = room?.archived == true ? nil : room
        let previousID = roomID == active?.id ? members.selectedItem?.representedObject as? String : nil
        let choices = (active?.members ?? []).compactMap { id in
            employees.first { $0.id == id }.map { Choice(id: id, name: $0.name) }
        }
        let availabilityChanged = self.visible != visible || self.connected != connected ||
            (roomID == nil) != (active == nil) || options.isEmpty != choices.isEmpty
        if choices != options || members.numberOfItems == 0 {
            options = choices
            members.removeAllItems()
            if choices.isEmpty { members.addItem(withTitle: "선택할 에이전트가 없어요") }
            for choice in choices {
                let item = NSMenuItem(title: choice.name, action: nil, keyEquivalent: "")
                item.representedObject = choice.id
                members.menu?.addItem(item)
            }
        }
        if let index = choices.firstIndex(where: { $0.id == previousID }) ??
            choices.firstIndex(where: { $0.id == active?.lead }) ?? choices.indices.first {
            members.selectItem(at: index)
        }
        let changedRoom = roomID != active?.id
        var threadAvailabilityChanged = false
        if visible || changedRoom {
            let choices = availableThreads.filter { $0.key.employee == active?.id }
                .map { Choice(id: $0.id, name: $0.title) }
            threadAvailabilityChanged = choices.isEmpty != threadOptions.isEmpty
            updateThreads(choices, changedRoom: changedRoom)
        }
        roomID = active?.id
        self.epoch = epoch
        self.connected = connected
        self.visible = visible
        isHidden = !visible
        members.isEnabled = !choices.isEmpty
        updateContext(force: availabilityChanged || threadAvailabilityChanged)
    }

    private func updateThreads(_ choices: [Choice], changedRoom: Bool) {
        guard changedRoom || choices != threadOptions || threads.numberOfItems == 0 else { return }
        let previous = changedRoom ? nil : threads.selectedItem?.representedObject as? String
        threadOptions = choices
        threads.removeAllItems()
        threads.addItem(withTitle: choices.isEmpty ? "조회할 스레드가 없어요" : "스레드 선택")
        for choice in choices {
            let item = NSMenuItem(title: choice.name, action: nil, keyEquivalent: "")
            item.representedObject = choice.id
            threads.menu?.addItem(item)
        }
        threads.selectItem(at: choices.firstIndex { $0.id == previous }.map { $0 + 1 } ?? 0)
        threads.isEnabled = !choices.isEmpty
    }

    @objc private func selectScope() { updateContext() }

    private func updateContext(force: Bool = false) {
        let scope: RoomShelfScope?
        if let roomID, let employeeID = members.selectedItem?.representedObject as? String,
           let threadID = threads.selectedItem?.representedObject as? String {
            scope = RoomShelfScope(roomID: roomID, employeeID: employeeID, threadID: threadID)
        } else { scope = nil }
        let next = visible && connected ? scope.map { Context(scope: $0, epoch: epoch) } : nil
        if context != next || force {
            context = next
            load()
        }
    }

    private func present(_ items: [RoomShelfItem], status: String) {
        self.items = items
        self.status.stringValue = status
        table.reloadData()
        refreshButton.isEnabled = context != nil && query != nil && request == nil && pinning == nil
    }

    @objc private func load() {
        generation += 1
        request?.cancel()
        request = nil
        guard visible else { present([], status: ""); return }
        guard roomID != nil, !options.isEmpty else {
            present([], status: "활성 방과 에이전트를 선택해 주세요.")
            return
        }
        guard let query else { present([], status: "방 선반 조회를 지원하는 연결이 아직 없어요."); return }
        guard connected else { present([], status: "서버에 연결되지 않았어요."); return }
        guard threads.selectedItem?.representedObject is String else {
            present([], status: threadOptions.isEmpty ? "조회할 스레드가 없어요." : "조회할 스레드를 선택해 주세요.")
            return
        }
        guard let context else { present([], status: "서버에 연결되지 않았어요."); return }
        let current = generation
        request = Task { [weak self] in
            do {
                let result = try await query(context.scope)
                guard let self, self.generation == current else { return }
                self.request = nil
                switch result {
                case .items(let items):
                    self.present(items, status: items.isEmpty ? "이 에이전트에게 표시할 방 선반 항목이 없어요." : "")
                case .unsupported:
                    self.present([], status: "이 서버에서는 방 선반 조회를 지원하지 않아요.")
                }
            } catch {
                guard let self, self.generation == current else { return }
                self.request = nil
                self.present([], status: "방 선반을 조회하지 못했어요. 다시 시도해 주세요.")
            }
        }
        present([], status: "방 선반을 조회하는 중이에요.")
    }

    @objc private func togglePin(_ sender: NSButton) {
        guard pinning == nil, items.indices.contains(sender.tag), let pinned = items[sender.tag].pinned,
              let pinChange, let context else { return }
        let item = items[sender.tag], scope = context.scope
        status.stringValue = pinned ? "고정을 해제하는 중이에요." : "고정하는 중이에요."
        pinning = Task { [weak self] in
            var failed = false
            do { try await pinChange(scope, item.kind, item.id, !pinned) } catch { failed = true }
            guard let self else { return }
            self.pinning = nil
            // Another agent or thread may have been chosen meanwhile; that choice already started its own lookup.
            guard self.context?.scope == scope else { self.table.reloadData(); return }
            if failed {
                self.status.stringValue = "고정을 바꾸지 못했어요. 다시 시도해 주세요."
                self.table.reloadData()
                self.refreshButton.isEnabled = self.request == nil
            } else {
                self.load()
            }
        }
        table.reloadData()
        refreshButton.isEnabled = false
    }

    func numberOfRows(in tableView: NSTableView) -> Int { items.count }

    func tableView(_ tableView: NSTableView, viewFor tableColumn: NSTableColumn?, row: Int) -> NSView? {
        guard let tableColumn, let column = Column(rawValue: tableColumn.identifier.rawValue),
              items.indices.contains(row) else { return nil }
        let item = items[row]
        let text: String
        switch column {
        case .title: text = item.title
        case .kind: text = item.kind.title
        case .pin:
            // The button exists only when the door says whether the item is pinned; an answer without `pinned` is a
            // door that cannot pin, and nothing is offered.
            guard let pinned = item.pinned, pinChange != nil else {
                let cell = NSTextField(labelWithString: item.pinned.map { $0 ? "고정" : "미고정" } ?? "확인되지 않음")
                cell.lineBreakMode = .byTruncatingTail
                return cell
            }
            let button = NSButton(title: pinned ? "고정 해제" : "고정", target: self, action: #selector(togglePin(_:)))
            button.bezelStyle = .rounded
            button.controlSize = .small
            button.tag = row
            button.isEnabled = pinning == nil && context != nil
            button.setAccessibilityLabel((pinned ? "고정 해제: " : "고정: ") + item.title)
            return button
        case .lastUsed:
            text = item.lastUsed.map { $0.formatted(date: .numeric, time: .shortened) } ?? "확인되지 않음"
        }
        let cell = NSTextField(labelWithString: text)
        cell.lineBreakMode = .byTruncatingTail
        return cell
    }
}
