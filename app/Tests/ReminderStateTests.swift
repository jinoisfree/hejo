import AppKit

@MainActor private final class ReminderHub {
    var doc = StateDocument()
    func attach(_ state: MemberState) {
        state.fetch = { since in StateDocument(rev: self.doc.rev, items: since == self.doc.rev ? [:] : self.doc.items) }
        state.push = { changes in self.doc = StateDocument(rev: self.doc.rev + 1, items: MemberState.merge(self.doc.items, changes)); return self.doc }
    }
}

/// HEJO-ARCH-FIT REQ-HAF-02: "remind me later" lives in member state as `remind:<message id>` (decimal unix seconds, null = cleared).
@MainActor func reminderStateTests() async throws {
    let home = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: home) }
    let hub = ReminderHub()
    var now = Date(timeIntervalSince1970: 1_800_000_000)
    // Shipped input is history mode: a message that is not resident is not a deleted message.
    let live = BubbleReveal.HistoryInput(baseline: 0, through: 0, deletedIDs: [])
    let key = ConversationKey(employee: "alpha", thread: "thread-r")
    func message(_ id: String, _ seq: Int, employee: String = "alpha") -> ConversationMessage {
        ConversationMessage(id: id, key: ConversationKey(employee: employee, thread: key.thread), role: "employee", text: "답 \(id)", files: [], buttons: [], replyState: nil, streaming: false, seq: seq, latestSeq: seq, timestamp: ISO8601DateFormatter().string(from: now), clientMessageID: nil)
    }
    func device(_ name: String) throws -> (LocalStore, MemberState, BubbleReveal) {
        let store = try LocalStore(directory: home.appendingPathComponent(name)), state = MemberState(store: store)
        try state.join(member: "example-member", hub: "hub.test", legacy: [:])
        hub.attach(state)
        return (store, state, BubbleReveal(store: store, memberState: state))
    }

    // AC-01: schedule writes `remind:<id>` (decimal due), never the old local list; clearing writes null.
    let (aStore, a, aBubble) = try device("a")
    await a.sync()
    let first = message("m-first", 1), second = message("m-second", 2)
    var input = BubbleReveal.Input(messages: [first], names: ["alpha": "직원 A"], ready: true)
    _ = aBubble.update(input, now: now)
    input.messages.append(second); _ = aBubble.update(input, now: now)
    try check(aBubble.notice.kind == .reply && aBubble.remindLater(now: now), "HAF02 AC-01 schedule from the reply bubble")
    let due = String(Int(now.timeIntervalSince1970) + 1800)
    try check(a.pending["remind:m-second"]?.v == due && a.value("remind:m-second") == due && aBubble.reminders["m-second"] == Double(due), "HAF02 AC-01 due written as decimal seconds under remind:<id>")
    try check(aStore.settings.reminders == nil, "HAF02 AC-01 the old local list is never written")
    await a.sync()
    try check(hub.doc.items["remind:m-second"]?.v == due && a.pending.isEmpty, "HAF02 AC-01 hub-signed device sends it to the hub")

    // AC-02: another device receives the state and shows the due reminder under the same rules.
    let (_, b, bBubble) = try device("b")
    await b.sync()
    try check(bBubble.reminders["m-second"] == Double(due), "HAF02 AC-02 other device sees the reminder")
    var bInput = BubbleReveal.Input(messages: [first, second], names: ["alpha": "직원 A"], ready: true)
    now = now.addingTimeInterval(1799); _ = bBubble.update(bInput, now: now)
    try check(bBubble.notice.kind == .idle, "HAF02 AC-02 not early on the other device")
    now = now.addingTimeInterval(1); _ = bBubble.update(bInput, now: now)
    try check(bBubble.notice.headline == "직원 A · 다시 알림" && bBubble.notice.id == "m-second" && bBubble.reminders.isEmpty, "HAF02 AC-02 fires once on the other device and clears itself")
    try check(b.value("remind:m-second") == nil && b.pending["remind:m-second"]?.v == nil && b.pending["remind:m-second"] != nil, "HAF02 AC-01 clearing writes a null tombstone")
    await b.sync(); await a.sync()
    try check(aBubble.reminders.isEmpty && hub.doc.items["remind:m-second"]?.v == nil, "HAF02 AC-01 the clear reaches the first device through the hub")

    // AC-02/05: the unchanged filters still remove a reminder (read, deleted/absent body, muted room).
    now = Date(timeIntervalSince1970: 1_800_100_000)
    for (name, apply) in [("read", { (i: inout BubbleReveal.Input) in i.readIDs = ["m-x"] }), ("deleted", { (i: inout BubbleReveal.Input) in i.messages = [] }), ("muted", { (i: inout BubbleReveal.Input) in i.muted = ["alpha"] })] {
        let (_, state, bubble) = try device("filter-" + name)
        try state.setReminders(schedule: ["m-x": now.timeIntervalSince1970 - 5])
        var filtered = BubbleReveal.Input(messages: [message("m-x", 5)], names: ["alpha": "직원 A"], ready: true)
        apply(&filtered)
        _ = bubble.update(filtered, now: now); _ = bubble.update(filtered, now: now)
        try check(bubble.reminders.isEmpty && bubble.notice.kind != .reply, "HAF02 AC-05 \(name) message cannot show or keep a reminder")
    }

    // AC-03 migration: after the first member-state receive, once, not over an existing key, kept on failure.
    let (cStore, c, cBubble) = try device("c")
    hub.doc = StateDocument(rev: 40, items: ["remind:m-old": StateEntry(v: "999", at: 7, dev: "mac-other"), "remind:m-gone": StateEntry(v: nil, at: 7, dev: "mac-other")])
    try cStore.update { $0.reminders = ["m-new": 1_800_000_500, "m-old": 1_800_000_600, "m-gone": 1_800_000_700, "m-bad": -4] }
    var migrationInput = BubbleReveal.Input(messages: [], ready: true, history: live)
    _ = cBubble.update(migrationInput, now: now)
    try check(cStore.settings.reminders?.count == 4 && c.items.keys.allSatisfy { !$0.hasPrefix("remind:") }, "HAF02 AC-03 nothing moves before member state is received")
    await c.sync()
    _ = cBubble.update(migrationInput, now: now)
    try check(c.value("remind:m-new") == "1800000500" && c.value("remind:m-old") == "999" && c.items["remind:m-gone"] != nil && c.value("remind:m-gone") == nil && c.value("remind:m-bad") == nil, "HAF02 AC-03 moved once; existing and cleared keys are not overwritten")
    try check(cStore.settings.reminders == nil, "HAF02 AC-03 local reminders are nil after a successful move")
    try c.setReminders(clear: ["m-new"]); _ = cBubble.update(migrationInput, now: now)
    try check(c.value("remind:m-new") == nil, "HAF02 AC-03 never moved a second time")
    migrationInput.ready = false

    // AC-03 failure: the local list stays and the next run moves it.
    let (dStore, d, dBubble) = try device("d")
    await d.sync()
    try dStore.update { $0.reminders = ["m-keep": 1_800_000_900] }
    let dDirectory = dStore.directory, moved = home.appendingPathComponent("d-moved")
    try FileManager.default.moveItem(at: dDirectory, to: moved); try Data().write(to: dDirectory)
    _ = dBubble.update(BubbleReveal.Input(messages: [], ready: true, history: live), now: now)
    try check(dStore.settings.reminders == ["m-keep": 1_800_000_900] && dBubble.persistenceFailed && d.value("remind:m-keep") == nil, "HAF02 AC-03 failed move keeps the local value")
    try FileManager.default.removeItem(at: dDirectory); try FileManager.default.moveItem(at: moved, to: dDirectory)
    let nextStore = try LocalStore(directory: dDirectory), nextState = MemberState(store: nextStore), nextBubble = BubbleReveal(store: nextStore, memberState: nextState)
    try nextState.join(member: "example-member", hub: "hub.test", legacy: [:]); hub.attach(nextState); await nextState.sync()
    _ = nextBubble.update(BubbleReveal.Input(messages: [], ready: true, history: live), now: now)
    try check(nextState.value("remind:m-keep") == "1800000900" && nextStore.settings.reminders == nil, "HAF02 AC-03 the next run completes the move")

    // A device with no hub account uses the same local member-state road (its queue joins the hub account on sign-in).
    let eStore = try LocalStore(directory: home.appendingPathComponent("e")), e = MemberState(store: eStore), eBubble = BubbleReveal(store: eStore, memberState: e)
    try eStore.update { $0.reminders = ["m-solo": 1_800_001_000] }
    _ = eBubble.update(BubbleReveal.Input(messages: [], ready: true, history: live), now: now)
    try check(e.account.isEmpty && e.pending["remind:m-solo"]?.v == "1800001000" && eStore.settings.reminders == nil, "HAF02 AC-01 hubless device keeps it in local member state")

    // An id the hub would reject must not poison the queue.
    let long = String(repeating: "x", count: 250)
    try check((try? e.setReminders(schedule: [long: 1])) == nil && e.pending.keys.allSatisfy { $0.utf8.count <= 200 }, "HAF02 AC-04 over-long id is refused locally, queue stays valid")

    // AC-05: the history context sent to the gate carries no remind: key; gate-visible keys are unchanged.
    let model = try ConversationModel(store: try LocalStore(directory: home.appendingPathComponent("m")))
    try model.memberState.setReminders(schedule: ["m-ctx": 1_800_000_000]); try model.memberState.set(["confirm:m-ctx": "1"])
    let items = try model.historyContext(generation: 1)["items"] as? [String: Any] ?? [:]
    try check(items["confirm:m-ctx"] != nil && !items.keys.contains { $0.hasPrefix("remind:") }, "HAF02 AC-05 history context excludes remind:")
}
