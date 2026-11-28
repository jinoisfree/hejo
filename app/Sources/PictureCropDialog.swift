import AppKit

/// The picture with a movable square on it. Dragging moves the square; the view only draws and reports.
@MainActor final class PictureCropStage: NSView {
    static let side: CGFloat = 288
    let image: NSImage
    var crop: PictureCrop { didSet { needsDisplay = true } }
    var onMove: ((CGFloat, CGFloat) -> Void)?
    private var last: CGPoint?
    override var isFlipped: Bool { true }
    override var mouseDownCanMoveWindow: Bool { false }
    init(cgImage: CGImage, crop: PictureCrop) {
        image = NSImage(cgImage: cgImage, size: CGSize(width: cgImage.width, height: cgImage.height))
        self.crop = crop
        super.init(frame: CGRect(x: 0, y: 0, width: Self.side, height: Self.side))
        setAccessibilityRole(.image);setAccessibilityLabel("사진 자르기 미리보기")
    }
    required init?(coder: NSCoder) { nil }
    /// View points per picture pixel: the picture is shown whole, fitted inside the stage.
    var scale: CGFloat { min(bounds.width / crop.imageSize.width, bounds.height / crop.imageSize.height) }
    var imageFrame: CGRect {
        let size = CGSize(width: crop.imageSize.width * scale, height: crop.imageSize.height * scale)
        return CGRect(x: (bounds.width - size.width) / 2, y: (bounds.height - size.height) / 2, width: size.width, height: size.height)
    }
    var frameOfSquare: CGRect {
        let origin = imageFrame.origin, s = scale
        return CGRect(x: origin.x + crop.rect.minX * s, y: origin.y + crop.rect.minY * s, width: crop.rect.width * s, height: crop.rect.height * s)
    }
    override func draw(_ dirtyRect: NSRect) {
        NSColor.windowBackgroundColor.setFill();bounds.fill()
        image.draw(in: imageFrame, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: [.interpolation: NSImageInterpolation.high.rawValue])
        let square = frameOfSquare, dim = NSBezierPath(rect: imageFrame)
        dim.append(NSBezierPath(rect: square));dim.windingRule = .evenOdd
        NSColor.black.withAlphaComponent(0.55).setFill();dim.fill()
        NSColor.black.withAlphaComponent(0.6).setStroke()
        let outer = NSBezierPath(rect: square.insetBy(dx: -1, dy: -1));outer.lineWidth = 1;outer.stroke()
        NSColor.white.setStroke()
        let inner = NSBezierPath(rect: square.insetBy(dx: 0.5, dy: 0.5));inner.lineWidth = 2;inner.stroke()
    }
    override func mouseDown(with event: NSEvent) { last = convert(event.locationInWindow, from: nil) }
    override func mouseDragged(with event: NSEvent) {
        let point = convert(event.locationInWindow, from: nil)
        guard let last else { return }
        self.last = point
        onMove?((point.x - last.x) / scale, (point.y - last.y) / scale)
    }
    override func mouseUp(with event: NSEvent) { last = nil }
}

/// Accessory view of the crop window: the stage, the zoom bar and the one-line guide.
@MainActor final class PictureCropControls: NSView {
    static let guideText = "네모 안이 사진이 돼요. 끌어서 옮기고 막대로 키워요."
    let image: CGImage
    let stage: PictureCropStage
    let zoom = NSSlider(value: 1, minValue: Double(PictureCrop.zoomRange.lowerBound), maxValue: Double(PictureCrop.zoomRange.upperBound), target: nil, action: nil)
    let guide = NSTextField(labelWithString: PictureCropControls.guideText)
    private(set) var crop: PictureCrop
    init(image: CGImage) {
        self.image = image
        crop = PictureCrop(imageSize: CGSize(width: image.width, height: image.height))
        stage = PictureCropStage(cgImage: image, crop: crop)
        let width = PictureCropStage.side + 32
        super.init(frame: CGRect(x: 0, y: 0, width: width, height: PictureCropStage.side + 88))
        stage.frame.origin = CGPoint(x: 16, y: 80)
        stage.onMove = { [weak self] dx, dy in self?.move(dx: dx, dy: dy) }
        zoom.frame = CGRect(x: 16, y: 48, width: PictureCropStage.side, height: 20)
        zoom.target = self;zoom.action = #selector(zoomChanged);zoom.setAccessibilityLabel("확대")
        guide.frame = CGRect(x: 16, y: 6, width: PictureCropStage.side, height: 34)
        guide.font = .systemFont(ofSize: 12);guide.textColor = .secondaryLabelColor;guide.alignment = .center
        guide.lineBreakMode = .byWordWrapping;guide.maximumNumberOfLines = 2;guide.cell?.wraps = true
        addSubview(stage);addSubview(zoom);addSubview(guide)
    }
    required init?(coder: NSCoder) { nil }
    @objc private func zoomChanged() { setZoom(CGFloat(zoom.doubleValue)) }
    func setZoom(_ value: CGFloat) {
        crop.setZoom(value);zoom.doubleValue = Double(crop.zoom);stage.crop = crop
    }
    /// Distances are in picture pixels.
    func move(dx: CGFloat, dy: CGFloat) { crop.move(dx: dx, dy: dy);stage.crop = crop }
    func png() throws -> Data { try PictureCodec.png(image, crop: crop) }
}

@MainActor enum PictureCropDialog {
    static var present: (NSAlert) -> NSApplication.ModalResponse = { OptionWindows.runModal($0) }
    /// nil when the owner cancels; otherwise the 256×256 PNG of the chosen square.
    static func choose(image: CGImage) throws -> Data? {
        let controls = PictureCropControls(image: image), alert = NSAlert()
        alert.messageText = "사진 자르기"
        alert.accessoryView = controls;alert.addButton(withTitle: "넣기");alert.addButton(withTitle: "취소")
        guard present(alert) == .alertFirstButtonReturn else { return nil }
        return try controls.png()
    }
    /// Reads the file off the main thread, then asks. Not an image → `FileTransferFailure.invalidFile`, no window.
    static func choose(url: URL) async throws -> Data? {
        let image = try await Task.detached { try PictureCodec.decode(Data(contentsOf: url)) }.value
        return try choose(image: image)
    }
}
