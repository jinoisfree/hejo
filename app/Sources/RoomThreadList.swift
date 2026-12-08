import AppKit

/// A room's thread summaries. The conversation model owns the room and its history.
final class RoomThreadList: NSView, NSTableViewDataSource, NSTableViewDelegate, NSSearchFieldDelegate {
    private final class RowView: NSTableRowView {
        override func drawSelection(in dirtyRect: NSRect) {
            NSColor.controlAccentColor.withAlphaComponent(0.18).setFill()
            NSBezierPath(roundedRect: bounds.insetBy(dx: 6, dy: 2), xRadius: 6, yRadius: 6).fill()
            NSColor.controlAccentColor.setFill()
            NSBezierPath(roundedRect: CGRect(x:6,y:4,width:2,height:bounds.height-8), xRadius:1,yRadius:1).fill()
        }
    }

    private var titleOnly = false
    var roomTitle = "채팅 목록" { didSet { title.stringValue = roomTitle; title.toolTip = roomTitle } }
    let search = NSSearchField()
    let table = NSTableView()
    private let scroll = NSScrollView()
    private let title = NSTextField(labelWithString: "채팅 목록")
    let newThread = FileChip(title: "")
    private var scope: String?
    private var updating = false
    private(set) var rows: [ConversationThread] = []
    var onSearch: (() -> Void)?
    var onChoose: ((ConversationKey) -> Void)?

    override var isFlipped: Bool { true }

    override init(frame: NSRect) {
        super.init(frame: frame)
        title.font = .systemFont(ofSize: 12, weight: .semibold)
        title.lineBreakMode = .byTruncatingTail
        search.placeholderString = "이 방에서 검색"
        search.setAccessibilityLabel("이 방에서 채팅 검색")
        search.controlSize = .regular
        search.delegate = self

        let column = NSTableColumn(identifier: .init("room-threads"))
        column.resizingMask = .autoresizingMask
        table.addTableColumn(column)
        table.columnAutoresizingStyle = .lastColumnOnlyAutoresizingStyle
        table.style = .inset
        table.headerView = nil
        table.rowHeight = 44
        table.intercellSpacing = .zero
        table.backgroundColor = .clear
        table.dataSource = self
        table.delegate = self
        table.target = self
        table.action = #selector(chooseClickedRow)
        table.setAccessibilityLabel("채팅 목록")

        scroll.documentView = table
        scroll.drawsBackground = false
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        addSubview(title)
        newThread.isBordered = false
        newThread.image = NSImage(systemSymbolName: "plus", accessibilityDescription: nil)
        newThread.imagePosition = .imageOnly
        newThread.toolTip = "이 방에 새 글"
        newThread.setAccessibilityLabel("이 방에 새 글")
        addSubview(newThread)
        addSubview(search)
        addSubview(scroll)
    }

    required init?(coder: NSCoder) { fatalError() }

    override func layout() {
        super.layout()
        let single = bounds.width >= 240
        if single != titleOnly { titleOnly = single; table.reloadData() }
        let inset = min(CGFloat(10), bounds.width / 8)
        let buttonWidth: CGFloat = 20
        title.frame = CGRect(x: inset, y: 7, width: max(0, bounds.width - inset * 2 - buttonWidth), height: 17)
        newThread.frame = CGRect(x: max(inset, bounds.width - inset - buttonWidth), y: 3, width: buttonWidth, height: 22)
        search.frame = CGRect(x: inset, y: 28, width: max(0, bounds.width - inset * 2), height: 22)
        if bounds.width >= 240 {
            search.frame = CGRect(x:12,y:15,width:bounds.width-24,height:32)
            title.frame = CGRect(x:12,y:67,width:bounds.width-92,height:19)
            newThread.title = "새 채팅"
            newThread.imagePosition = .imageLeading
            newThread.frame = CGRect(x:bounds.width-83,y:62,width:71,height:26)
            scroll.frame = CGRect(x:0,y:94,width:bounds.width,height:max(0,bounds.height-94))
            return
        }
        newThread.title = ""
        newThread.imagePosition = .imageOnly
        scroll.frame = CGRect(x: 0, y: 56, width: bounds.width, height: max(0, bounds.height - 56))
    }

    func setScope(_ value: String?) {
        guard value != scope else { return }
        scope = value
        search.stringValue = ""
        if value == nil { show([], selected: nil) }
        moveScroll(to: 0)
    }

    private func moveScroll(to y: CGFloat) {
        let clip = scroll.contentView
        let maximum = max(0, table.bounds.height - clip.bounds.height)
        clip.scroll(to: NSPoint(x: 0, y: min(max(0, y), maximum)))
        scroll.reflectScrolledClipView(clip)
    }

    func show(_ rows: [ConversationThread], selected: ConversationKey?) {
        let previous = self.rows.indices.contains(table.selectedRow) ? self.rows[table.selectedRow].key : nil
        updating = true
        defer { updating = false }
        if rows != self.rows {
            let visible = scroll.documentVisibleRect
            let first = table.rows(in: visible).location
            let anchor = self.rows.indices.contains(first) ? self.rows[first].key : nil
            let offset = anchor == nil ? 0 : visible.minY - table.rect(ofRow: first).minY
            self.rows = rows
            table.reloadData()
            if let anchor, let index = rows.firstIndex(where: { $0.key == anchor }) {
                moveScroll(to: table.rect(ofRow: index).minY + offset)
            }
        }
        guard let selected, let index = rows.firstIndex(where: { $0.key == selected }) else {
            if table.selectedRow >= 0 { table.deselectAll(nil) }
            return
        }
        if table.selectedRow != index {
            table.selectRowIndexes(IndexSet(integer: index), byExtendingSelection: false)
        }
        if previous != selected { table.scrollRowToVisible(index) }
    }

    func numberOfRows(in tableView: NSTableView) -> Int { rows.count }

    func tableView(_ tableView: NSTableView, rowViewForRow row: Int) -> NSTableRowView? {
        RowView()
    }

    func tableView(_ tableView: NSTableView, viewFor column: NSTableColumn?, row: Int) -> NSView? {
        let identifier = NSUserInterfaceItemIdentifier("room-thread")
        let label = tableView.makeView(withIdentifier: identifier, owner: nil) as? NSTextField
            ?? NSTextField(labelWithString: "")
        let thread = rows[row]
        let title = thread.title.isEmpty ? "대화" : MessageFormat.plain(thread.title)
        let preview = MessageFormat.plain(thread.preview).replacingOccurrences(of: "\n", with: " ")
        let content = NSMutableAttributedString(string: title, attributes: [
            .font: NSFont.systemFont(ofSize: 12, weight: .medium),
            .foregroundColor: NSColor.labelColor
        ])
        if !titleOnly && !preview.isEmpty, preview != title {
            content.append(NSAttributedString(string: "\n" + preview, attributes: [
                .font: NSFont.systemFont(ofSize: 11),
                .foregroundColor: NSColor.secondaryLabelColor
            ]))
        }
        label.identifier = identifier
        label.maximumNumberOfLines = titleOnly ? 1 : 2
        label.lineBreakMode = .byTruncatingTail
        label.attributedStringValue = content
        label.toolTip = preview.isEmpty || preview == title ? title : title + "\n" + preview
        return label
    }

    func tableViewSelectionDidChange(_ notification: Notification) {
        guard !updating, rows.indices.contains(table.selectedRow) else { return }
        onChoose?(rows[table.selectedRow].key)
    }

    @objc private func chooseClickedRow() {
        let row = table.clickedRow
        guard !updating, row == table.selectedRow, rows.indices.contains(row) else { return }
        onChoose?(rows[row].key)
    }

    func controlTextDidChange(_ notification: Notification) {
        moveScroll(to: 0)
        onSearch?()
    }

    func clearSearch() -> Bool {
        guard !search.stringValue.isEmpty else { return false }
        search.stringValue = ""
        onSearch?()
        return true
    }
}
