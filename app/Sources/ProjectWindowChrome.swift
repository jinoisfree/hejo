import AppKit

/// Controls shared by the project title bar and navigation rail in the expanded layout.
@MainActor final class ProjectWindowChrome {
    let chat = FileChip(title: "채팅")
    let settings = FileChip(title: "설정")
    let chief = FileChip(title: "✦   비서실장")
    let agents = NSTextField(labelWithString: "에이전트")
    let projects = NSTextField(labelWithString: "프로젝트")
    let hint = NSTextField(labelWithString: "요청을 보내면 담당 비서가 주제방에서 보고합니다.")
    let title = FileChip(title: "")
    let context = NSTextField(labelWithString: "")
    let windowButtons = [NSWindow.ButtonType.closeButton, .miniaturizeButton, .zoomButton].compactMap {
        NSWindow.standardWindowButton($0, for: [.titled, .closable, .miniaturizable, .resizable])
    }
    var views: [NSView] { [chat, settings, chief, agents, projects, hint, title, context] + windowButtons }
    init() {
        for (button, symbol) in [(chat, "list.bullet"), (settings, "gearshape")] {
            button.image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil)
            button.imagePosition = .imageAbove
            button.isBordered = false
            button.font = .systemFont(ofSize: 12, weight: .medium)
        }
        chief.isBordered = false
        chief.alignment = .left
        chief.font = .systemFont(ofSize: 12, weight: .semibold)
        agents.font = .systemFont(ofSize: 11, weight: .bold)
        projects.font = .systemFont(ofSize: 14, weight: .bold)
        title.isBordered = false
        title.wantsLayer = true
        title.layer?.cornerRadius = 18
        title.layer?.backgroundColor = NSColor.black.withAlphaComponent(0.45).cgColor
        title.font = .systemFont(ofSize: 19, weight: .bold)
        hint.font = .systemFont(ofSize: 13)
        for label in [hint, context] {
            label.textColor = .secondaryLabelColor
            label.lineBreakMode = .byTruncatingTail
        }
        context.font = .systemFont(ofSize: 11, weight: .medium)
    }
}
