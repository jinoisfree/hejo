import AppKit
import ImageIO
import UniformTypeIdentifiers

private final class CropPickerFixture: NSOpenPanel {
    var chosen: URL?
    override var url: URL? { chosen }
}

private func solid(_ width: Int, _ height: Int, paint: (CGContext) -> Void) throws -> CGImage {
    guard let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0,
                                  space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
    else { throw TestFailure.assertion("AT-PF synthetic picture") }
    paint(context)
    guard let image = context.makeImage() else { throw TestFailure.assertion("AT-PF synthetic picture") }
    return image
}
private func fill(_ context: CGContext, _ color: NSColor, _ rect: CGRect) {
    context.setFillColor(color.cgColor);context.fill(rect)
}
private func encoded(_ image: CGImage) throws -> Data {
    guard let data = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]) else { throw TestFailure.assertion("AT-PF PNG encode") }
    return data
}
/// The previous automatic path, copied verbatim as the independent reference for AT-PF-10.
private func referencePNG(_ data: Data) throws -> Data {
    guard let source=CGImageSourceCreateWithData(data as CFData,nil), let image=CGImageSourceCreateThumbnailAtIndex(source,0,[kCGImageSourceCreateThumbnailFromImageAlways:true,kCGImageSourceCreateThumbnailWithTransform:true,kCGImageSourceThumbnailMaxPixelSize:2048] as CFDictionary) else { throw FileTransferFailure.invalidFile }
    let edge=min(image.width,image.height), rect=CGRect(x:(image.width-edge)/2,y:(image.height-edge)/2,width:edge,height:edge)
    guard let crop=image.cropping(to:rect), let context=CGContext(data:nil,width:256,height:256,bitsPerComponent:8,bytesPerRow:0,space:CGColorSpace(name:CGColorSpace.sRGB)!,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue) else { throw FileTransferFailure.invalidFile }
    context.interpolationQuality = .high; context.draw(crop,in:CGRect(x:0,y:0,width:256,height:256))
    let out=NSMutableData()
    guard let resized=context.makeImage(),let writer=CGImageDestinationCreateWithData(out,UTType.png.identifier as CFString,1,nil) else { throw FileTransferFailure.invalidFile }
    CGImageDestinationAddImage(writer,resized,nil)
    guard CGImageDestinationFinalize(writer) else { throw FileTransferFailure.invalidFile }
    return out as Data
}
/// What the owner gets by pressing "넣기" right away; shared by tests that only need a valid picture upload.
func defaultCroppedPNG(_ data: Data) throws -> Data {
    let image = try PictureCodec.decode(data)
    return try PictureCodec.png(image, crop: PictureCrop(imageSize: CGSize(width: image.width, height: image.height)))
}
private func bitmap(_ data: Data) throws -> NSBitmapImageRep {
    guard let image = NSBitmapImageRep(data: data) else { throw TestFailure.assertion("AT-PF PNG decode") }
    try check(image.pixelsWide == 256 && image.pixelsHigh == 256 && data.count <= PictureCodec.maximum, "AT-PF result is a 256x256 PNG within 512 KiB")
    return image
}
private func isColor(_ image: NSBitmapImageRep, x: Int, y: Int, _ r: CGFloat, _ g: CGFloat, _ b: CGFloat) -> Bool {
    guard let c = image.colorAt(x: x, y: y) else { return false }
    return abs(c.redComponent - r) < 0.12 && abs(c.greenComponent - g) < 0.12 && abs(c.blueComponent - b) < 0.12
}
private func inside(_ crop: PictureCrop) -> Bool {
    let r = crop.rect, s = crop.imageSize, p = crop.pixelRect
    return r.minX >= 0 && r.minY >= 0 && r.maxX <= s.width && r.maxY <= s.height &&
        p.minX >= 0 && p.minY >= 0 && p.maxX <= s.width && p.maxY <= s.height && p.width == p.height && p.width == p.width.rounded()
}

@MainActor func pictureCropTests() async throws {
    // AT-PF-10: pressing 넣기 at once gives byte-identical output to the former automatic center crop.
    for (width, height) in [(3000, 1000), (900, 2700), (500, 500)] {
        let source = try solid(width, height) { context in
            fill(context, .red, CGRect(x: 0, y: 0, width: width / 2, height: height / 2))
            fill(context, .green, CGRect(x: width / 2, y: 0, width: width - width / 2, height: height / 2))
            fill(context, .blue, CGRect(x: 0, y: height / 2, width: width / 2, height: height - height / 2))
            fill(context, .yellow, CGRect(x: width / 2, y: height / 2, width: width - width / 2, height: height - height / 2))
        }
        let data = try encoded(source), reference = try referencePNG(data), candidate = try defaultCroppedPNG(data)
        _ = try bitmap(candidate)
        try check(candidate == reference, "AT-PF-10 default crop equals the former automatic result for \(width)x\(height)")
    }
    // AT-PF-11: dragging stops at the picture edge.
    let wide = try solid(2000, 1000) { context in
        fill(context, .red, CGRect(x: 0, y: 0, width: 1000, height: 1000));fill(context, .blue, CGRect(x: 1000, y: 0, width: 1000, height: 1000))
    }
    var crop = PictureCrop(imageSize: CGSize(width: 2000, height: 1000))
    try check(crop.rect == CGRect(x: 500, y: 0, width: 1000, height: 1000), "AT-PF-10 initial square is the centered short side")
    crop.move(dx: 3000, dy: 0)
    try check(crop.rect.minX == 1000 && crop.rect.width == 1000, "AT-PF-11 square stops at the right edge")
    var image = try bitmap(PictureCodec.png(wide, crop: crop))
    try check(isColor(image, x: 128, y: 128, 0, 0, 1) && isColor(image, x: 0, y: 128, 0, 0, 1), "AT-PF-11 result is the right half")
    crop.move(dx: -9000, dy: 9000)
    try check(crop.rect == CGRect(x: 0, y: 0, width: 1000, height: 1000), "AT-PF-11 left edge, vertical movement has no room")
    // AT-PF-12: zoom keeps the center and clamps to 1...4.
    let target = try solid(1000, 1000) { context in
        fill(context, .gray, CGRect(x: 0, y: 0, width: 1000, height: 1000));fill(context, .green, CGRect(x: 450, y: 450, width: 100, height: 100))
    }
    crop = PictureCrop(imageSize: CGSize(width: 1000, height: 1000))
    crop.setZoom(4)
    try check(crop.rect == CGRect(x: 375, y: 375, width: 250, height: 250) && crop.zoom == 4, "AT-PF-12 4x square around the center")
    image = try bitmap(PictureCodec.png(target, crop: crop))
    try check(isColor(image, x: 128, y: 128, 0, 1, 0) && isColor(image, x: 20, y: 20, 0.5, 0.5, 0.5), "AT-PF-12 4x result shows the green center")
    crop.setZoom(0.5)
    try check(crop.zoom == 1 && crop.rect == CGRect(x: 0, y: 0, width: 1000, height: 1000), "AT-PF-12 0.5 snaps to 1x")
    crop.setZoom(5)
    try check(crop.zoom == 4 && crop.rect.width == 250, "AT-PF-12 5 snaps to 4x")
    // AT-PF-13: every step stays inside the picture, including odd sizes and fractional zoom.
    crop = PictureCrop(imageSize: CGSize(width: 1001, height: 503))
    var seed: UInt64 = 42
    func next() -> CGFloat { seed = seed &* 6364136223846793005 &+ 1442695040888963407;return CGFloat(Int64(bitPattern: seed >> 33) % 4001 - 2000) }
    crop.setZoom(4);crop.move(dx: -5000, dy: -5000)
    try check(inside(crop) && crop.rect.minX == 0 && crop.rect.minY == 0, "AT-PF-13 4x at the upper-left corner")
    crop.setZoom(1)
    try check(inside(crop) && crop.rect.width == 503, "AT-PF-13 back to 1x equals the short side")
    for _ in 0..<500 {
        if Int(abs(next())) % 3 == 0 { crop.setZoom(1 + abs(next()) / 2000 * 3.3 - 0.1) } else { crop.move(dx: next(), dy: next()) }
        try check(inside(crop), "AT-PF-13 random zoom/drag stays inside \(crop.rect)")
    }
    let tiny = PictureCrop(imageSize: CGSize(width: 1, height: 1))
    var tinyZoom = tiny;tinyZoom.setZoom(4)
    try check(inside(tinyZoom) && tinyZoom.pixelRect.width == 1, "AT-PF-13 a one-pixel picture still crops")
    // AT-PF-14: the same window opens from the employee, room and home entrances; cancel sends nothing.
    let directory = FileManager.default.temporaryDirectory.appendingPathComponent("pf-crop-" + UUID().uuidString)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    defer { try? FileManager.default.removeItem(at: directory) }
    let photo = directory.appendingPathComponent("photo.png"), text = directory.appendingPathComponent("note.png")
    try encoded(solid(600, 300) { context in
        fill(context, .red, CGRect(x: 0, y: 0, width: 600, height: 300));fill(context, .green, CGRect(x: 150, y: 0, width: 300, height: 300))
    }).write(to: photo)
    try Data("not an image".utf8).write(to: text)
    let store = try LocalStore(directory: directory), controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
    defer { controller.client.stop() }
    controller.receive(["type": "roster", "employees": [["id": "alpha", "name": "가짜 직원", "aliases": [], "avatar_custom": false]]])
    controller.model.toggleSection(nil)
    let view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"))
    let group = Room(id: "11111111-1111-4111-8111-111111111111", title: "가짜 방", members: ["alpha", "beta"], lead: "alpha", picture: nil, description: "", archived: false)
    let menus = [view.employeeMenu(row: view.rowIndex(for: "alpha")!), view.groupMenu(group), view.homeMenu()]
    let oldPresent = PictureCropDialog.present
    defer { PictureCropDialog.present = oldPresent }
    var windows = 0, response = NSApplication.ModalResponse.alertSecondButtonReturn, expected: Data?
    var uploads: [(String, String, Data?)] = []
    controller.pictureSender = { kind, id, png in uploads.append((kind, id, png)); return "/v1/pictures/" + kind + "/" + id + "?rev=fake" }
    PictureCropDialog.present = { alert in
        windows += 1
        guard let controls = alert.accessoryView as? PictureCropControls else { try! check(false, "AT-PF-14 crop window accessory"); return .abort }
        try! check(alert.buttons.map(\.title) == ["넣기", "취소"] && controls.guide.stringValue == "네모 안이 사진이 돼요. 끌어서 옮기고 막대로 키워요." &&
                   controls.zoom.minValue == 1 && controls.zoom.maxValue == 4, "AT-PF-01 window parts")
        controls.setZoom(2);controls.move(dx: 40, dy: 0)
        expected = try? controls.png()
        return response
    }
    func choose(_ menu: NSMenu, file: URL) {
        let picker = CropPickerFixture();picker.chosen = file
        view.picturePicker = { picker };view.choosePictureFile = { _, done in done(.OK) }
        let item = menu.items.first { $0.title == "사진 바꾸기…" }!.submenu!.items[0]
        if let action = item.action, let target = item.target { _ = NSApp.sendAction(action, to: target, from: item) }
    }
    for (index, menu) in menus.enumerated() {
        response = .alertSecondButtonReturn
        let before = uploads.count, shown = windows
        choose(menu, file: photo)
        try await waitFor { windows == shown + 1 }
        await pause(0.05)
        try check(uploads.count == before, "AT-PF-14 cancel sends nothing (menu \(index))")
        response = .alertFirstButtonReturn
        choose(menu, file: photo)
        try await waitFor { uploads.count == before + 1 }
        let sent = try bitmap(uploads.last!.2!)
        try check(uploads.last!.2 == expected && sent.pixelsWide == 256, "AT-PF-14 the window's PNG is what is sent (menu \(index))")
    }
    try check(uploads.map { $0.0 } == ["employee", "room", "room"] && uploads.map { $0.1 } == ["alpha", group.id, HomeRoom.pictureID], "AT-PF-14 each entrance uploads to its own target")
    // AT-PF-15: not an image — no window, no upload, the old message.
    let shown = windows, count = uploads.count
    choose(menus[0], file: text)
    try await waitFor { controller.notice == "이미지 파일만 쓸 수 있어요" }
    try check(windows == shown && uploads.count == count, "AT-PF-15 nonimage opens no window and sends nothing")
    // AT-PF-16: the only way a picture file reaches the gate is the crop window's PNG.
    let sources = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).appendingPathComponent("Sources")
    let names = try FileManager.default.contentsOfDirectory(atPath: sources.path).filter { $0.hasSuffix(".swift") }
    try check(!names.isEmpty, "AT-PF-16 sources are readable from the test directory")
    for name in names {
        let code = try String(contentsOf: sources.appendingPathComponent(name), encoding: .utf8)
        let old = try NSRegularExpression(pattern: #"changePicture\([^)]*\burl\s*:|PictureCodec\.png\(\s*Data\(contentsOf"#)
        try check(old.firstMatch(in: code, range: NSRange(code.startIndex..., in: code)) == nil, "AT-PF-16 old file-address picture path left in \(name)")
    }
    // AT-PF-18: this change shipped as 0.2.12 (build 14); the next release (HEJO-SHELF-VIEW) is 0.2.14 (build 16, AT-SV-27).
    let plist = try PropertyListSerialization.propertyList(from: Data(contentsOf: URL(fileURLWithPath: "Resources/Info.plist")), format: nil) as? [String: Any]
    try check(plist?["CFBundleShortVersionString"] as? String == "0.2.14" && plist?["CFBundleVersion"] as? String == "16", "AT-PF-18 / AT-SV-27 version 0.2.14 build 16")
    try pictureCropUITests()
    print("AT-PF-10..16,18 PICTURE CROP PASS")
}

/// AT-PF-19: the window as the owner sees it, light and dark, from a synthetic picture.
@MainActor func pictureCropCapture(to directory: URL) async throws {
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    let picture = try solid(1600, 900) { context in
        fill(context, NSColor(srgbRed: 0.35, green: 0.55, blue: 0.85, alpha: 1), CGRect(x: 0, y: 0, width: 1600, height: 900))
        fill(context, NSColor(srgbRed: 0.95, green: 0.75, blue: 0.2, alpha: 1), CGRect(x: 1000, y: 450, width: 400, height: 300))
        fill(context, NSColor(srgbRed: 0.2, green: 0.6, blue: 0.35, alpha: 1), CGRect(x: 100, y: 50, width: 700, height: 250))
    }
    for (name, appearance) in [("crop-light.png", NSAppearance.Name.aqua), ("crop-dark.png", .darkAqua)] {
        let controls = PictureCropControls(image: picture), alert = NSAlert()
        controls.setZoom(2);controls.move(dx: 150, dy: -20)
        alert.messageText = "사진 자르기";alert.accessoryView = controls;alert.addButton(withTitle: "넣기");alert.addButton(withTitle: "취소")
        alert.window.appearance = NSAppearance(named: appearance);alert.layout()
        // A shown window paints its own background material; an undisplayed alert would capture as bare text.
        alert.window.setFrameOrigin(CGPoint(x: 80, y: 80));alert.window.orderFrontRegardless();await pause(0.4)
        defer { alert.window.orderOut(nil) }
        let content = alert.window.contentView!.superview ?? alert.window.contentView!
        content.layoutSubtreeIfNeeded()
        guard let rep = content.bitmapImageRepForCachingDisplay(in: content.bounds) else { throw TestFailure.assertion("AT-PF-19 capture") }
        // cacheDisplay draws over what is there; start from the window background of this appearance.
        if let graphics = NSGraphicsContext(bitmapImageRep: rep) {
            NSGraphicsContext.saveGraphicsState();NSGraphicsContext.current = graphics
            NSAppearance(named: appearance)!.performAsCurrentDrawingAppearance { NSColor.windowBackgroundColor.setFill();CGRect(x: 0, y: 0, width: rep.pixelsWide, height: rep.pixelsHigh).fill() }
            NSGraphicsContext.restoreGraphicsState()
        }
        content.cacheDisplay(in: content.bounds, to: rep)
        try rep.representation(using: .png, properties: [:])!.write(to: directory.appendingPathComponent(name))
        try check(controls.guide.attributedStringValue.size().width <= controls.guide.frame.width * 2, "AT-PF-19 guide fits in two lines")
    }
    print("AT-PF-19 capture written")
}

/// AT-PF-17: the gate answers `status` to every owner/picture write; the app must explain 404/405 and nothing else.
@MainActor func ownerGateStatusTests(_ args: [String]) async throws {
    let status = Int(args[4])!
    let store = try LocalStore(directory: URL(fileURLWithPath: args[2])), client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    defer { client.stop() }
    try client.pair(address: args[3], code: "test_code-12", device: "status test")
    try await waitFor { client.isConnected }
    let png = try defaultCroppedPNG(encoded(solid(64, 64) { fill($0, .red, CGRect(x: 0, y: 0, width: 64, height: 64)) }))
    let unsupported = "서버의 hejo 문이 아직 이 기능을 몰라요. 서버 문을 갱신해 주세요."
    let nameProblem = await controller.setOwnerName("길동")
    var photoProblem: String?, removeProblem: String?, staffProblem: String?
    _ = await controller.changePicture(kind: "owner", id: "owner", png: png) { photoProblem = $0 }
    _ = await controller.changePicture(kind: "owner", id: "owner", png: nil) { removeProblem = $0 }
    _ = await controller.changePicture(kind: "employee", id: "alpha", png: png) { staffProblem = $0 }
    let oldName = status == 400 ? "이름은 줄바꿈이나 제어 문자 없이 20자까지 쓸 수 있어요." :
        status == 401 ? "출입증을 확인하지 못했어요. 다시 연결해 주세요." : "이름을 저장하지 못했어요. 연결을 확인해 주세요."
    let oldPhoto = status == 401 ? "출입증을 확인하지 못했어요. 다시 연결해 주세요." : "사진을 바꾸지 못했어요. 연결을 확인해 주세요."
    let moved = status == 404 || status == 405
    try check(nameProblem == (moved ? unsupported : oldName), "AT-PF-17 name message for HTTP \(status): \(nameProblem ?? "nil")")
    try check(photoProblem == (moved ? unsupported : oldPhoto) && removeProblem == (moved ? unsupported : oldPhoto), "AT-PF-17 owner photo message for HTTP \(status)")
    try check(staffProblem == oldPhoto, "AT-PF-17 staff photo message is unchanged for HTTP \(status)")
    print("AT-PF-17 \(status) PASS")
}

/// AT-PF-13 (UI path): real mouse events on the stage and the real slider action, not the model calls.
@MainActor private func pictureCropUITests() throws {
    let picture = try solid(1600, 900) { fill($0, .gray, CGRect(x: 0, y: 0, width: 1600, height: 900)) }
    let controls = PictureCropControls(image: picture)
    let window = NSWindow(contentRect: CGRect(x: -4000, y: -4000, width: controls.frame.width, height: controls.frame.height),
                          styleMask: [.titled], backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false;window.contentView = controls
    defer { window.close() }
    let stage = controls.stage, scale = stage.scale
    try check(abs(scale - 288.0 / 1600.0) < 1e-9, "AT-PF-13 UI the stage fits the whole picture")
    func event(_ type: NSEvent.EventType, _ point: CGPoint) throws -> NSEvent {
        guard let event = NSEvent.mouseEvent(with: type, location: stage.convert(point, to: nil), modifierFlags: [], timestamp: 0,
                                             windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)
        else { throw TestFailure.assertion("AT-PF-13 UI synthetic mouse event") }
        return event
    }
    func drag(dx: CGFloat, dy: CGFloat) throws {
        let start = CGPoint(x: 144, y: 144)
        stage.mouseDown(with: try event(.leftMouseDown, start))
        stage.mouseDragged(with: try event(.leftMouseDragged, CGPoint(x: start.x + dx, y: start.y + dy)))
        stage.mouseUp(with: try event(.leftMouseUp, CGPoint(x: start.x + dx, y: start.y + dy)))
    }
    let start = controls.crop.rect
    try drag(dx: 30, dy: 0)
    try check(abs(controls.crop.rect.minX - (start.minX + 30 / scale)) <= 1 && controls.crop.rect.minY == start.minY && controls.crop.rect.width == start.width,
              "AT-PF-13 UI dragging right 30 pt moves the square 30/scale pixels right (\(start) -> \(controls.crop.rect))")
    try check(stage.crop == controls.crop, "AT-PF-13 UI the stage shows the controls' crop")
    controls.zoom.doubleValue = 2
    try check(NSApp.sendAction(controls.zoom.action!, to: controls.zoom.target, from: controls.zoom), "AT-PF-13 UI slider action delivered")
    try check(controls.crop.zoom == 2 && controls.crop.rect.width == 450 && controls.crop.rect.height == 450, "AT-PF-13 UI slider 2 halves the square edge")
    let zoomed = controls.crop.rect
    try drag(dx: 0, dy: 30)
    try check(abs(controls.crop.rect.minY - (zoomed.minY + 30 / scale)) <= 1 && controls.crop.rect.minX == zoomed.minX,
              "AT-PF-13 UI dragging down 30 pt moves the square 30/scale pixels down (\(zoomed) -> \(controls.crop.rect))")
    print("AT-PF-13 UI mouse and slider PASS")
}
