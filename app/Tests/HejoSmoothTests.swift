import AppKit
import CryptoKit

#if HEJO_PERF_TESTING
private func smoothUUID(_ value: Int) -> String { String(format: "00000000-0000-4000-8000-%012d", value) }
private func smoothThread(_ room: Int, _ thread: Int) -> ConversationKey {
    ConversationKey(employee: "fixture-\(room)", thread: smoothUUID(1 + room * 100 + thread))
}
private func smoothMessage(_ room: Int, _ thread: Int, _ post: Int) -> String {
    smoothUUID(10_001 + room * 400 + thread * 4 + post)
}
private func smoothWrite(_ value: Any, _ url: URL) throws {
    var data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
    data.append(10); try data.write(to: url, options: .atomic)
}
private func smoothFrames() -> [[String: Any]] {
    let now = Date(timeIntervalSince1970: 1_767_225_600), formatter = ISO8601DateFormatter()
    var result: [[String: Any]] = [["v": 1, "type": "welcome", "head_seq": 3200,
        "employees": (0..<8).map { ["id": "fixture-\($0)", "name": "시험 직원 \($0)", "aliases": []] as [String: Any] }]]
    for room in 0..<8 { for thread in 0..<100 { for post in 0..<4 {
        let length = [200, 800, 3000][thread % 3]
        let prefix = "시험 \(room)-\(thread)-\(post)\n- 목록 항목\n☐ 확인 항목\n```swift\nlet value = 42\n```\n[시험 링크](https://example.invalid/fixture)\n"
        let padding = String(repeating: "합성 문장으로 화면 배치를 확인합니다. ", count: length)
        let text = prefix + String(padding.prefix(length - prefix.count))
        let seq = 1 + room * 400 + thread * 4 + post
        result.append(["v": 1, "type": "message", "seq": seq, "msg_id": smoothMessage(room, thread, post),
            "employee": "fixture-\(room)", "thread": smoothThread(room, thread).thread,
            "role": post == 0 && thread % 2 == 0 ? "owner" : "employee", "text": text,
            "files": [], "buttons": [], "reply_state": "closed", "ts": formatter.string(from: now.addingTimeInterval(Double(seq)))])
    } } }
    result.append(["v": 1, "type": "sync_done", "through": 3200, "more": false])
    return result
}

@MainActor private final class SmoothFixture {
    let directory: URL, store: LocalStore, controller: ConversationController, view: ConversationView, window: NSWindow
    var sequence = 3200
    var time = 10.0
    init(_ frames: [[String: Any]]) throws {
        directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        store = try LocalStore(directory: directory)
        controller = try testConversation(client: GateClient(store: store, credentials: MemoryCredentials()))
        controller.stop(); controller.clock = { Date(timeIntervalSince1970: 1_767_232_800) }
        for frame in frames { if frame["seq"] is Int { try store.append(frame) }; controller.receive(frame) }
        controller.model.select(smoothThread(0, 99), notify: false, markRead: false)
        view = ConversationView(controller: controller, clipboardArea: directory.appendingPathComponent("clipboard"),
            islandModel: IslandModel(clock: { Date(timeIntervalSince1970: 1_767_232_800) }))
        window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 840, height: 760), styleMask: [.titled], backing: .buffered, defer: false)
        window.contentView = view; view.frame = CGRect(x: 0, y: 0, width: 840, height: 760)
        view.reduceMotion = { true }; view.motionTime = { [weak self] in self?.time ?? 10 }
        view.history.automaticallyTicks = false; view.history.clock = { [weak self] in self?.time ?? 10 }
        view.chooseEmployee("fixture-0"); layout()
    }
    func layout() { view.layoutSubtreeIfNeeded(); view.history.layoutSubtreeIfNeeded() }
    func edit(_ id: String, _ text: String, final: Bool) throws {
        sequence += 1
        let frame: [String: Any] = ["v": 1, "type": "edit", "seq": sequence, "msg_id": id, "text": text, "final": final]
        try store.append(frame); controller.receive(frame); layout()
    }
    func dispose() {
        controller.onChange = nil; controller.onRevealThread = nil; controller.stop(); controller.client.stop()
        view.removeFromSuperview(); window.contentView = nil; window.orderOut(nil)
        try? FileManager.default.removeItem(at: directory)
    }
}
@MainActor private func smoothPosts(_ view: ConversationView) -> [NativeThreadCard.Post] {
    view.history.contents.flatMap { $0.top + ($0.replies ?? []) }.compactMap { if case .post(let post) = $0 { return post }; return nil }
}
@MainActor private func smoothPile(_ view: ConversationView, thread: String) throws -> () -> Void {
    guard let card = view.history.contents.first(where: { $0.id == thread }) else { throw TestFailure.assertion("SM missing thread") }
    for piece in card.top + (card.replies ?? []) { if case .stack(_, _, let toggle, _) = piece { return toggle } }
    if let action = card.actions.first(where: { $0.identifier == "fold-" + thread }) { return action.invoke }
    throw TestFailure.assertion("SM missing pile action")
}

/// Same workload, actual AppKit handlers and synchronous layout; independent stores for all six runs.
@MainActor private func smoothMeasure(_ frames: [[String: Any]], output: URL) throws -> [[String: Any]] {
    var runs: [[String: Any]] = []
    for run in 0...5 {
        print("SM_STAGE measurement run=\(run)"); fflush(stdout)
        let f = try SmoothFixture(frames); defer { f.dispose() }
        var times: [String: Double] = [:], counters: [String: Any] = [:]
        func measure(_ name: String, _ action: () throws -> Void) rethrows {
            HejoSmoothProbe.reset()
            let start = ProcessInfo.processInfo.systemUptime
            try action(); f.layout()
            times[name] = ProcessInfo.processInfo.systemUptime - start
            counters[name] = ["bodies": HejoSmoothProbe.bodies, "heights": HejoSmoothProbe.heights, "refreshes": HejoSmoothProbe.refreshes, "phases": HejoSmoothProbe.phases]
        }
        measure("select") { f.view.chooseThread(smoothThread(0, 95)) }
        try measure("pile_open") { try smoothPile(f.view, thread: smoothThread(0, 94).thread)() }
        try measure("pile_close") { try smoothPile(f.view, thread: smoothThread(0, 94).thread)() }
        measure("new_post") { f.view.createThread() }
        f.view.chooseEmployee("fixture-1"); f.layout()
        measure("room_revisit") { f.view.chooseEmployee("fixture-0") }
        measure("room_first") { f.view.chooseEmployee("fixture-2") }
        f.view.chooseEmployee("fixture-0"); f.layout()
        try measure("receive") { try f.edit(smoothMessage(0, 99, 3), String(repeating: "흘러오는 합성 답변 ", count: 40), final: false) }
        measure("notification_prepare") {
            f.view.performUpdates { f.view.openFromBubble(smoothThread(0, 60)); f.controller.model.setVisible(true) }
        }
        f.view.chooseEmployee("fixture-0"); f.layout()
        var scroll: [Double] = []
        f.view.history.enter(nil)
        var y = f.view.history.contentView.bounds.minY
        while y > 0 {
            y = max(0, y - 60)
            let start = ProcessInfo.processInfo.systemUptime
            f.view.history.readerInput(wheel: true)
            f.view.history.contentView.scroll(to: CGPoint(x: 0, y: y)); f.view.history.reflectScrolledClipView(f.view.history.contentView)
            f.layout(); f.view.history.displayIfNeeded()
            scroll.append(ProcessInfo.processInfo.systemUptime - start)
        }
        runs.append(["run": run, "warm_up": run == 0, "seconds": times, "counts": counters, "scroll_seconds": scroll])
        try smoothWrite(runs, output.appendingPathComponent("performance.json"))
    }
    return runs
}

/// AT-SM-03 observes actual rendered prefixes and every explicitly clocked follow position.
@MainActor private func smoothStream(_ frames: [[String: Any]], output: URL, checking: Bool) throws {
    let f = try SmoothFixture(frames); defer { f.dispose() }
    f.view.reduceMotion = { false }; f.view.history.reduceMotion = { false }
    f.view.history.enter(nil); f.view.history.readerInput(wheel: false)
    let id = smoothMessage(0, 99, 3)
    var observations: [[String: Any]] = []
    for frame in 0..<4 {
        HejoSmoothProbe.reset()
        try f.edit(id, String(repeating: "합성 스트리밍 답변 \(frame)\n", count: 8 + frame * 8), final: frame == 3)
        for tick in 0..<31 {
            if tick > 0 { f.time += 1.0 / 30; HejoSmoothProbe.reset(); f.view.refresh(); f.layout() }
            if checking {
                try check(HejoSmoothProbe.bodies.keys.allSatisfy { $0 == id } && HejoSmoothProbe.heights.keys.allSatisfy { $0 == id }, "AT-SM-03 unchanged post rebuilt")
            }
            f.view.history.advanceFollow()
            let text = smoothPosts(f.view).first { $0.id == id }?.text.string ?? "<missing>"
            observations.append(["frame": frame, "tick": tick, "text": text, "y": Double(f.view.history.contentView.bounds.minY)])
        }
    }
    for _ in 0..<120 { f.time += 1.0 / 60; f.view.history.advanceFollow() }
    let gap = f.view.history.table.bounds.maxY - f.view.history.contentView.bounds.maxY
    try check(abs(gap) < 1, "AT-SM-03 settled follow reaches bottom")
    try smoothWrite(["observations": observations, "settled_gap": Double(gap)], output.appendingPathComponent("stream.json"))
}

/// AT-SM-04/06: real PetController snapshot order, actual run loop and all transition timestamps.
@MainActor private func smoothTransitions(_ frames: [[String: Any]], output: URL, resources: URL, checking: Bool) async throws {
    var results: [[String: Any]] = []
    for run in 0...5 {
        print("SM_STAGE transition run=\(run)"); fflush(stdout)
        let f = try SmoothFixture(frames)
        let pet = PetController(store: f.store, atlas: try SpriteAtlas(resourceDirectory: resources))
        pet.displays = { [PetDisplay(frame: CGRect(x: 0, y: 0, width: 2400, height: 2200), visible: CGRect(x: 0, y: 40, width: 2400, height: 2100))] }
        pet.preferredChatSize = CGSize(width: 840, height: 760)
        pet.pet.installConversation(f.view); pet.installDrawer(f.view)
        pet.onExpansionChanged = { f.controller.model.setVisible($0) }
        pet.reducedMotion = { false }; f.view.reduceMotion = { true }; f.view.history.reduceMotion = { false }
        f.view.history.clock = { ProcessInfo.processInfo.systemUptime }
        let target = smoothThread(run == 2 ? 1 : 0, run == 4 ? 10 : run == 3 ? 99 : 60)
        if run == 1 { f.view.chooseHome(); f.controller.model.select(target, notify: false, inHome: true, markRead: false) }
        var snapshotY = Double.nan, snapshotExpected = Double.nan, before = 0, duringRefresh = 0, duringScroll = 0
        HejoSmoothProbe.snapshot = {
            f.layout(); snapshotY = Double(f.view.history.contentView.bounds.minY)
            if let rect = f.view.history.frame(for: target.thread) {
                snapshotExpected = Double(min(max(0, rect.midY - f.view.history.contentView.bounds.height / 2), max(0, f.view.history.table.bounds.height - f.view.history.contentView.bounds.height)))
            }
        }
        HejoSmoothProbe.started = { before = HejoSmoothProbe.refreshes; HejoSmoothProbe.reset() }
        HejoSmoothProbe.reset()
        pet.showChat { f.view.openFromBubble(target) }
        let deadline = ProcessInfo.processInfo.systemUptime + 1
        while HejoSmoothProbe.transitionEnd == nil && ProcessInfo.processInfo.systemUptime < deadline { await pause(0.005) }
        duringRefresh = HejoSmoothProbe.refreshes; duringScroll = HejoSmoothProbe.scrollStarts
        let start = HejoSmoothProbe.transitionStart, steps = HejoSmoothProbe.transitionSteps, end = HejoSmoothProbe.transitionEnd
        await pause(0.8)
        let finalY = Double(f.view.history.contentView.bounds.minY)
        let gaps = zip([start ?? .nan] + steps, steps).map { $1 - $0 }
        let valid = start != nil && end != nil && steps.count >= 6 && gaps.count == steps.count && gaps.allSatisfy { $0 >= 0 && $0 <= 0.050 } && end! - start! <= 0.350
        let placement = snapshotY.isFinite && snapshotExpected.isFinite && abs(snapshotY - snapshotExpected) < 1
        results.append(["run": run, "warm_up": run == 0, "start": start as Any? ?? NSNull(), "steps": steps, "end": end as Any? ?? NSNull(), "gaps": gaps,
            "frame_pass": valid, "snapshot_y": snapshotY.isFinite ? snapshotY : -1, "expected_y": snapshotExpected.isFinite ? snapshotExpected : -1,
            "final_y": finalY, "placement_pass": placement, "before_refreshes": before, "during_refreshes": duringRefresh, "during_scroll_starts": duringScroll])
        try smoothWrite(results, output.appendingPathComponent("transitions.json"))
        HejoSmoothProbe.snapshot = nil; HejoSmoothProbe.started = nil
        disposeDrawerFixture(pet, f.controller, f.view); f.dispose()
        if checking && run > 0 {
            try check(valid, "AT-SM-06 transition sample \(run) fails (missing/late/insufficient frames)")
            try check(before <= 1 && placement && duringRefresh == 0 && duringScroll == 0, "AT-SM-04 snapshot placement or transition overlap \(run)")
        }
    }
}

@MainActor func hejoSmooth(mode: String, output: URL, resources: URL) async throws {
    guard ProcessInfo.processInfo.environment["HERMES_HOME"]?.contains("hejo-sm-") == true else { throw TestFailure.assertion("SM requires isolated HERMES_HOME") }
    NSApp.appearance = NSAppearance(named: .aqua)
    try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
    let frames = smoothFrames(), data = try JSONSerialization.data(withJSONObject: frames, options: [.sortedKeys])
    try data.write(to: output.appendingPathComponent("workload-frames.json"))
    try smoothWrite(["sha256": SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(), "rooms": 8, "threads_per_room": 100, "posts_per_thread": 4, "lengths": [200,800,3000]], output.appendingPathComponent("workload.json"))
    _ = try smoothMeasure(frames, output: output)
    try smoothStream(frames, output: output, checking: mode != "baseline")
    try await smoothTransitions(frames, output: output, resources: resources, checking: mode != "baseline")
    print("HEJO_SMOOTH_\(mode.uppercased())_RECORDED"); fflush(stdout)
}
#endif
