import AppKit

/// The line under the chat input (AC-PD-03D): model, effort and working-folder icons, then permission and context.
/// No microphone. Permission, context and working folder have no source, so they always read "미확인"; model and
/// effort show the brain document's values for the employee the input goes to, "미확인" otherwise.
/// Items flow onto more lines when the window is narrow, so nothing is cut off or overlaps. A short project window
/// uses the compact metrics so the existing body minimum keeps its room.
final class ComposerFactsRow: NSView {
    struct Item { let key: String; let symbol: String?; let name: String }
    static let items = [Item(key: "model", symbol: "cpu", name: "모델"), Item(key: "effort", symbol: "brain", name: "추론"),
                        Item(key: "folder", symbol: "folder", name: "작업 폴더"), Item(key: "permission", symbol: nil, name: "권한"),
                        Item(key: "context", symbol: nil, name: "컨텍스트")]
    struct Metrics { let font: NSFont; let line: CGFloat, gap: CGFloat, icon: CGFloat, iconGap: CGFloat, lineGap: CGFloat }
    static let regular = Metrics(font: .systemFont(ofSize: 11), line: 16, gap: 12, icon: 13, iconGap: 3, lineGap: 2)
    static let compactMetrics = Metrics(font: .systemFont(ofSize: 10), line: 12, gap: 8, icon: 11, iconGap: 2, lineGap: 1)
    var compact = false { didSet { if compact != oldValue { applyMetrics(); needsLayout = true } } }
    private var metrics: Metrics { compact ? Self.compactMetrics : Self.regular }
    /// The body height a short project window keeps (the existing RoomThreadList minimum).
    static let bodyMinimum: CGFloat = 30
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
            let label = NSTextField(wrappingLabelWithString: "")
            label.textColor = .secondaryLabelColor
            label.maximumNumberOfLines = 0; label.lineBreakMode = .byCharWrapping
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

    private func frames(width: CGFloat) -> [(String, CGRect?, CGRect)] {
        var result: [(String, CGRect?, CGRect)] = []
        var x: CGFloat = 0, y: CGFloat = 0, line: CGFloat = 0
        let available = max(1, width), m = metrics
        for item in Self.items {
            guard let label = labels[item.key] else { continue }
            let iconWidth = item.symbol == nil ? 0 : m.icon + m.iconGap
            let natural = ceil((label.stringValue as NSString).size(withAttributes: [.font: m.font]).width) + 4
            var labelWidth = natural
            if iconWidth + labelWidth > available { labelWidth = max(1, available - iconWidth) }
            let height = max(m.line, ceil(label.cell?.cellSize(forBounds: NSRect(x: 0, y: 0, width: labelWidth, height: .greatestFiniteMagnitude)).height ?? m.line))
            let width = iconWidth + labelWidth
            if x > 0 && x + width > available { x = 0; y += line + m.lineGap; line = 0 }
            let icon = item.symbol == nil ? nil : CGRect(x: x, y: y + (m.line - m.icon) / 2, width: m.icon, height: m.icon)
            result.append((item.key, icon, CGRect(x: x + iconWidth, y: y, width: labelWidth, height: height)))
            line = max(line, height)
            x += width + m.gap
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
