import AppKit

@MainActor enum MemberSettingsRetryTests {
    private static let member = HubClient.Me(account: "fixture-member", google: false, gatePort: nil,
                                             settings: ["petName": "옛이름"])
    private static let other = HubClient.Me(account: "fixture-other", google: false, gatePort: nil,
                                            settings: ["petName": "새이름"])

    @MainActor private final class Fixture {
        let controller: ConversationController
        let holdStateWait: Bool
        let accountLabel = NSTextField(labelWithString: "로그인 전")
        var account = ""
        var joins = 0
        var connections = 0
        var remote = StateDocument(rev: 1, items: ["read:alpha": .init(v: "0", at: 1, dev: "fixture")])
        var pushes: [[String: StateEntry]] = []
        var failures: [Bool] = []
        var calls: [Double] = []
        var sleeps: [Double] = []
        var failureSamples: [Bool] = []
        var stateFetches: [Int?] = []
        var stateWaitStarted = false
        var time: Double = 0
        var bearerReadyAt: Double = 0

        var client: GateClient { controller.client }
        var state: MemberState { controller.model.memberState }
        var store: LocalStore { client.store }

        init(directory: URL, holdStateWait: Bool) throws {
            self.holdStateWait = holdStateWait
            let store = try LocalStore(directory: directory, historyMode: true)
            let client = GateClient(store: store, credentials: MemoryCredentials())
            controller = try testConversation(client: client)
            try state.join(member: "fixture-member", hub: "fixture", legacy: [:])
        }

        func stop() {
            state.disconnect()
            controller.stop()
            client.stop()
        }

        // Record the start path's success boundary, using the real local store and member state.
        func apply(_ me: HubClient.Me) {
            account = me.account
            accountLabel.stringValue = me.account
            do {
                try store.update { $0.petName = me.settings["petName"]! }
                try state.join(member: account, hub: "fixture", legacy: me.settings)
                joins += 1
                state.connect(fetch: { [unowned self] revision in
                    stateFetches.append(revision)
                    return remote
                }, push: { [unowned self] edits in
                    pushes.append(edits)
                    remote = StateDocument(rev: remote.rev + 1, items: MemberState.merge(remote.items, edits))
                    return remote
                }, wait: holdStateWait ? { [weak self] _ in
                    self?.stateWaitStarted = true
                    // A real long poll stays pending for the entire test (bounded to five seconds).
                    try await Task.sleep(nanoseconds: 60_000_000_000)
                    throw TestFailure.assertion("held state wait returned before test completion")
                } : nil, probe: holdStateWait ? { true } : nil)
                connections += 1
            } catch { preconditionFailure("fixture setup failed: \(error)") }
        }

        func start(
            sleep: ((Double) async throws -> Void)? = nil,
            me: @escaping () async throws -> HubClient.Me
        ) -> Task<Void, Never> {
            Task {
                await AppDelegate.syncMemberSettings(
                    fetch: {
                        self.failureSamples.append(self.controller.stateFailure != nil)
                        guard self.time >= self.bearerReadyAt else { return nil }
                        self.calls.append(self.time)
                        return try await me()
                    },
                    sleep: { delay in
                        self.sleeps.append(delay)
                        self.failureSamples.append(self.controller.stateFailure != nil)
                        if let sleep { try await sleep(delay) }
                        self.time += delay
                    },
                    onFailure: {
                        self.failures.append(true)
                        self.state.onFailure?(true)
                    },
                    apply: self.apply
                )
            }
        }
    }

    static func run(_ args: [String]) async throws {
        let scenario = args[2]
        let fixture = try Fixture(directory: URL(fileURLWithPath: args[3]),
                                  holdStateWait: scenario == "failure" || scenario == "healthy")
        defer { fixture.stop() }
        switch scenario {
        case "backoff":
            let task = fixture.start {
                if fixture.calls.count <= 8 { throw HubClient.Failure.unreachable }
                return member
            }
            await task.value
            let gaps = zip(fixture.calls.dropFirst(), fixture.calls).map { $0 - $1 }
            try check(gaps == [1, 2, 4, 8, 16, 30, 30, 30], "AT-SR-01 gaps: \(gaps)")
            print("AT-SR-01 gaps: \(gaps)")
            try await checkConnected(fixture, calls: 9)
        case "late-credential":
            fixture.bearerReadyAt = 15
            let task = fixture.start { member }
            await task.value
            try check(fixture.calls.count == 1 && (15...15.5).contains(fixture.calls[0]),
                      "AT-SR-02 first request must follow credential readiness")
            try check(fixture.sleeps == Array(repeating: 0.5, count: 30) && fixture.failures.isEmpty,
                      "AT-SR-02 quiet half-second credential checks")
            try await checkConnected(fixture, calls: 1)
        case "failure":
            var release: CheckedContinuation<Void, Never>?
            let task = fixture.start(sleep: { _ in await withCheckedContinuation { release = $0 } }) {
                if fixture.calls.count == 1 { throw HubClient.Failure.unreachable }
                return member
            }
            try await waitFor(1) { release != nil }
            let failure = fixture.controller.stateFailure?.message
            let modal = NSApp.modalWindow
            release?.resume()
            await task.value
            try check(failure == "화면 상태를 맞추지 못했어요" && modal == nil, "AT-SR-04 island failure")
            try await checkConnected(fixture, calls: 2)
            try check(fixture.controller.stateFailure == nil, "AT-SR-04 fetch clears failure")
        case "rejected":
            let task = fixture.start { throw HubClient.Failure.rejected("unauthorized") }
            await task.value
            fixture.time += 120
            await Task.yield()
            try check(fixture.calls == [0] && fixture.connections == 0, "AT-SR-05 rejected must stop")
            try check(fixture.failures == [true] && fixture.controller.stateFailure != nil, "AT-SR-05 failure")
        case "healthy":
            fixture.bearerReadyAt = 0.3
            let task = fixture.start { member }
            await task.value
            try check(fixture.calls.count == 1 && (0.3...0.5).contains(fixture.calls[0]),
                      "AT-SR-07 one request when briefly delayed credential is ready")
            try await checkConnected(fixture, calls: 1)
            try check(fixture.failures.isEmpty && !fixture.failureSamples.contains(true) &&
                      fixture.controller.stateFailure == nil, "AT-SR-07 healthy startup stays quiet")
        case "mixed-room":
            try await mixedRoom(fixture, args: args)
        default:
            try await cancel(fixture, scenario: scenario)
        }
    }

    private static func checkConnected(_ fixture: Fixture, calls: Int) async throws {
        try await waitFor(1) {
            fixture.state.hasFetched && fixture.controller.stateFailure == nil &&
            (!fixture.holdStateWait || fixture.stateWaitStarted)
        }
        if fixture.holdStateWait {
            try check(fixture.stateFetches == [nil], "first full state fetch while long poll is pending")
        }
        fixture.time += 120
        await Task.yield()
        try check(fixture.calls.count == calls && fixture.connections == 1 && fixture.joins == 1,
                  "one connection, no more startup requests")
    }

    private static func cancel(_ fixture: Fixture, scenario: String) async throws {
        var response: CheckedContinuation<HubClient.Me, Never>?
        var sleep: CheckedContinuation<Void, Never>?
        let inFlight = scenario.hasSuffix("-request")
        let task = fixture.start(sleep: { _ in await withCheckedContinuation { sleep = $0 } }) {
            if inFlight { return await withCheckedContinuation { response = $0 } }
            throw HubClient.Failure.unreachable
        }
        try await waitFor(1) { inFlight ? response != nil : sleep != nil }
        task.cancel()
        let signedIn = scenario.hasPrefix("login-")
        if signedIn { fixture.apply(other) }
        if scenario.hasPrefix("logout-") {
            fixture.state.disconnect()
            fixture.account = ""
            fixture.accountLabel.stringValue = "로그인 전"
        }
        let expectedAccount = fixture.account
        let expectedLabel = fixture.accountLabel.stringValue
        let expectedName = fixture.store.settings.petName
        let expectedStateAccount = fixture.state.account
        response?.resume(returning: member)
        sleep?.resume()
        await task.value
        fixture.time += 120
        await Task.yield()
        try check(fixture.calls == [0], "AT-SR-06 extra request: \(scenario)")
        try check(fixture.account == expectedAccount && fixture.accountLabel.stringValue == expectedLabel,
                  "AT-SR-06 stale account: \(scenario)")
        try check(fixture.store.settings.petName == expectedName && fixture.store.settings.petName != "옛이름",
                  "AT-SR-06 stale setting: \(scenario)")
        if signedIn { try check(expectedName == "새이름", "AT-SR-06 manual login setting") }
        let count = signedIn ? 1 : 0
        try check(fixture.joins == count && fixture.connections == count && fixture.state.account == expectedStateAccount,
                  "AT-SR-06 stale member connection: \(scenario)")
    }

    private static func mixedRoom(_ fixture: Fixture, args: [String]) async throws {
        let model = fixture.controller.model
        let normal = ConversationKey(employee: "alpha", thread: args[6])
        let alert = ConversationKey(employee: "alpha", thread: args[7])
        let question = ConversationKey(employee: "alpha", thread: args[8])
        let firstNotice = Int(args[9])!
        func noticeCards() -> [TodoDrawerModel.Card] {
            let snapshot = fixture.controller.drawerSnapshot
            return (snapshot.urgent + snapshot.rest).filter { $0.key == alert || $0.key == question }
        }

        try fixture.client.pair(address: args[4], code: args[5], device: "Fixture state retry")
        model.select(normal, markRead: false)
        model.setVisible(true)
        try await waitFor(3) {
            fixture.client.isConnected && !fixture.controller.historyLoading.busy && noticeCards().count == 2
        }
        let before = noticeCards()
        try check(before.contains { $0.key == alert && $0.kind == .alert } &&
                  before.contains { $0.key == question && $0.kind == .question }, "AT-SR-03 initial cards")
        var pushCountBeforeConnection = -1
        let task = fixture.start {
            if fixture.calls.count <= 8 { throw HubClient.Failure.unreachable }
            pushCountBeforeConnection = fixture.pushes.count
            return member
        }
        await task.value
        try await waitFor(1) {
            fixture.state.hasFetched && fixture.state.read("thread:alpha/" + normal.thread) > 0 &&
            !fixture.controller.historyLoading.busy && model.unread(normal) == 0
        }
        await fixture.state.sync()
        try await waitFor(0.5) { fixture.remote.items["thread:alpha/" + normal.thread] != nil }
        try check(pushCountBeforeConnection == 0, "AT-SR-03 preconnection push")
        let sent = Set(fixture.pushes.flatMap(\.keys))
        for key in [alert, question] {
            try check(!sent.contains("thread:alpha/" + key.thread) && !sent.contains("bell:alpha/" + key.thread),
                      "AT-SR-03 protected cursor")
        }
        try check(sent.contains("read:alpha") && fixture.state.read("read:alpha") < firstNotice,
                  "AT-SR-03 room watermark")
        try check(model.unread(normal) == 0 && model.unread(alert) == 1 && model.unread(question) == 1 &&
                  model.unread(employee: "alpha") == 2, "AT-SR-03 unread totals")
        try check(noticeCards() == before, "AT-SR-03 card retention")
    }
}
