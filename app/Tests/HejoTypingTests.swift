import AppKit

/// AT-HT-01/04: reuse the performance workload and measure real editor actions,
/// counting synchronous full refreshes separately from explicitly injected receives.
@MainActor func hejoTypingSample(view: ConversationView, controller: ConversationController,
    run: Int, mode: String, sequence: Int, message: String, output: URL) async throws -> [String: Any] {
    let baseline = ProcessInfo.processInfo.environment["HEJO_TYPING_BASELINE"] == "1"
    var rows = [[String: Any]](), refreshes = 0
    view.onUnread = { _ in refreshes += 1 }
    defer { view.onUnread = nil }
    let editor = view.editor.editor
    let operations = ["insert", "insert-korean", "replace", "delete", "multiline", "clear"]
    var failures = [String]()
    for (index, action) in operations.enumerated() {
        let submitted = ProcessInfo.processInfo.systemUptime
        print("HEJO_PERF_STAGE time=\(submitted) run=\(run) frame=\(index) name=input-submit-\(action)"); fflush(stdout)
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            DispatchQueue.main.async {
                if mode.hasSuffix("-receive") {
                    controller.receive(["v": 1, "type": "edit", "seq": sequence + index + 1,
                        "msg_id": message, "text": "수신 \(index)", "final": true])
                }
                continuation.resume()
            }
        }
        let began = ProcessInfo.processInfo.systemUptime
        print("HEJO_PERF_STAGE time=\(began) run=\(run) frame=\(index) name=input-start-\(action)"); fflush(stdout)
        let before = refreshes
        switch action {
        case "insert": editor.insertText("a", replacementRange: NSRange(location: NSNotFound, length: 0))
        case "insert-korean": editor.insertText("한", replacementRange: NSRange(location: NSNotFound, length: 0))
        case "replace": editor.insertText("b", replacementRange: NSRange(location: 0, length: 1))
        case "delete": editor.deleteBackward(nil)
        case "multiline": editor.insertText("line\nnext", replacementRange: NSRange(location: NSNotFound, length: 0))
        default: editor.insertText("", replacementRange: NSRange(location: 0, length: (editor.string as NSString).length))
        }
        let ended = ProcessInfo.processInfo.systemUptime
        let count = refreshes - before
        if count != (baseline && mode.contains("home") ? 1 : 0) { failures.append("\(action): full refresh count \(count)") }
        if controller.draft.text != MessageFormat.serialize(editor.attributedString(), baseSize: ChatMetrics.bodyFont) { failures.append("\(action): draft mismatch") }
        let row: [String: Any] = ["action": action, "queue_seconds": began - submitted,
            "handler_seconds": ended - began, "total_seconds": ended - submitted, "full_refreshes": count]
        rows.append(row)
        let data = try JSONSerialization.data(withJSONObject: ["run": run, "warm_up": run == 0, "events": rows, "failures": failures], options: [.prettyPrinted, .sortedKeys])
        try data.write(to: output.appendingPathComponent("typing-run-\(run).json"), options: .atomic)
        print("HEJO_PERF_STAGE time=\(ended) run=\(run) frame=\(index) name=input-complete-\(action)"); fflush(stdout)
    }
    try check(failures.isEmpty, "AT-HT-01: \(failures.joined(separator: "; "))")
    if !baseline && run > 0 {
        for key in ["queue_seconds", "handler_seconds", "total_seconds"] {
            let values = rows.map { $0[key] as! Double }.sorted()
            let median = (values[2] + values[3]) / 2
            try check(median <= 0.25 && values.last! <= 0.5, "AT-HT-04 \(key) budget")
        }
    }
    return ["run": run, "warm_up": run == 0, "events": rows, "mode": mode]
}
