import AppKit

/// The line under the chat input (AC-PD-03D): model, effort and working-folder icons, then permission and context.
/// No microphone. Permission, context and working folder have no source, so they always read "미확인"; model and
/// effort show the brain document's values for the employee the input goes to, "미확인" otherwise.
/// Every value takes one line; a value too long for its place is shortened in the middle with "…" and its whole
/// text is the help tag and accessibility name (2026-12-08 decision). The number of lines depends only on the width,
/// never on the values, so the line's height is fixed for a window size. A short window uses the compact metrics.
final class ComposerFactsRow: NSView {
    struct Item { let key: String; let symbol: String?; let name: String }
    static let items = [Item(key: "model", symbol: "cpu", name: "모델"), Item(key: "effort", symbol: "brain", name: "추론"),
                        Item(key: "folder", symbol: "folder", name: "작업 폴더"), Item(key: "permission", symbol: nil, name: "권한"),
                        Item(key: "context", symbol: nil, name: "컨텍스트")]
    struct Metrics { let font: NSFont; let line: CGFloat, gap: CGFloat, icon: CGFloat, iconGap: CGFloat, lineGap: CGFloat }
    static let regular = Metrics(font: .systemFont(ofSize: 11), line: 16, gap: 12, icon: 13, iconGap: 3, lineGap: 2)
    static let compactMetrics = Metrics(font: .systemFont(ofSize: 10), line: 13, gap: 8, icon: 11, iconGap: 2, lineGap: 1)
    var compact = false { didSet { if compact != oldValue { applyMetrics(); needsLayout = true } } }
    private var metrics: Metrics { compact ? Self.compactMetrics : Self.regular }
    /// The body height a short window keeps (the existing RoomThreadList minimum).
    static let bodyMinimum: CGFloat = 30
    /// Model and effort come from the wire; their places are shared and never smaller than these label widths.
    static let modelMinimum: CGFloat = 60, effortMinimum: CGFloat = 36
    private(set) var icons: [String: NSImageView] = [:]
    private(set) var labels: [String: NSTextField] = [:]
    override var isFlipped: Bool { true }

    var facts = ComposerFacts() { didSet { if facts != oldValue { update(); needsLayout = true } } }

    override init(frame: NSRect) {
        super.init(frame: frame)
        setAccessibilityElement(true); setAccessibilityRole(.group); setAccessibilityLabel("입력 정보")
        for item in Self.items {
            if let symbol = item.symbol {
                let icon = NSImageView(image: NSImage(systemSymbolName: symbol, accessibilityDescription: item.name) ?? NSImage())
                icon.contentTintColor = .secondaryLabelColor
                icon.toolTip = item.name
                icons[item.key] = icon; addSubview(icon)
            }
            let label = NSTextField(labelWithString: "")
            label.textColor = .secondaryLabelColor
            label.maximumNumberOfLines = 1; label.lineBreakMode = .byTruncatingMiddle
            label.cell?.usesSingleLineMode = true; label.cell?.lineBreakMode = .byTruncatingMiddle
            labels[item.key] = label; addSubview(label)
        }
        applyMetrics()
        update()
    }
    required init?(coder: NSCoder) { fatalError() }
    private func applyMetrics() {
        for label in labels.values { label.font = metrics.font }
        for icon in icons.values { icon.symbolConfiguration = .init(pointSize: metrics.font.pointSize, weight: .regular) }
    }

    func value(_ key: String) -> String {
        switch key {
        case "model": return facts.model
        case "effort": return facts.effort
        case "folder": return facts.folder
        case "permission": return facts.permission
        default: return facts.context
        }
    }
    /// What the line reads, item by item ("권한 미확인" …), for tests and accessibility.
    var readings: [String] { Self.items.map { $0.name + " " + value($0.key) } }

    private func update() {
        for item in Self.items {
            let shown = item.symbol == nil ? item.name + " " + value(item.key) : value(item.key)
            labels[item.key]?.stringValue = shown
            labels[item.key]?.toolTip = item.name + ": " + value(item.key)
            labels[item.key]?.setAccessibilityLabel(item.name + ": " + value(item.key))
        }
    }

    /// Places for one width. Line 1 holds model and effort (they share what is left); permission, context and the
    /// working folder never come from the wire ("미확인"), so their widths are constant. They join line 1 when
    /// everything fits, otherwise they flow onto the following lines. Only the width decides the lines.
    private func frames(width: CGFloat) -> [(String, CGRect?, CGRect)] {
        let m = metrics, available = max(1, width)
        func iconWidth(_ item: Item) -> CGFloat { item.symbol == nil ? 0 : m.icon + m.iconGap }
        func natural(_ key: String) -> CGFloat {
            ceil(((labels[key]?.stringValue ?? "") as NSString).size(withAttributes: [.font: m.font]).width) + 4
        }
        let model = Self.items[0], effort = Self.items[1], fixed = Array(Self.items[2...])
        let fixedWidths = fixed.map { iconWidth($0) + natural($0.key) }
        let fixedTotal = fixedWidths.reduce(0, +) + m.gap * CGFloat(fixed.count - 1)
        let flexMinimum = iconWidth(model) + Self.modelMinimum + m.gap + iconWidth(effort) + Self.effortMinimum
        let oneLine = flexMinimum + m.gap + fixedTotal <= available
        let flexWidth = oneLine ? available - fixedTotal - m.gap : available
        // Model and effort: each keeps its natural width when both fit, otherwise the space is shared.
        let space = max(2, flexWidth - iconWidth(model) - iconWidth(effort) - m.gap)
        var effortWidth = min(natural(effort.key), max(Self.effortMinimum, floor(space * 0.35)))
        let modelWidth = min(natural(model.key), max(1, space - effortWidth))
        effortWidth = min(natural(effort.key), max(1, space - modelWidth))
        var result: [(String, CGRect?, CGRect)] = []
        func place(_ item: Item, x: CGFloat, y: CGFloat, label: CGFloat) {
            let icon = item.symbol == nil ? nil : CGRect(x: x, y: y + (m.line - m.icon) / 2, width: m.icon, height: m.icon)
            result.append((item.key, icon, CGRect(x: x + iconWidth(item), y: y, width: label, height: m.line)))
        }
        place(model, x: 0, y: 0, label: modelWidth)
        place(effort, x: iconWidth(model) + modelWidth + m.gap, y: 0, label: effortWidth)
        var x = oneLine ? flexWidth + m.gap : 0, y: CGFloat = oneLine ? 0 : m.line + m.lineGap
        for (item, itemWidth) in zip(fixed, fixedWidths) {
            if !oneLine && x > 0 && x + itemWidth > available { x = 0; y += m.line + m.lineGap }
            place(item, x: x, y: y, label: min(itemWidth, available) - iconWidth(item))
            x += itemWidth + m.gap
        }
        return result
    }
    func height(forWidth width: CGFloat) -> CGFloat {
        frames(width: width).map { $0.2.maxY }.max() ?? metrics.line
    }
    override func layout() {
        super.layout()
        for (key, icon, label) in frames(width: bounds.width) {
            if let icon { icons[key]?.frame = icon }
            labels[key]?.frame = label
        }
    }
}
