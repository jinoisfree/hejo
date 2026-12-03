import Foundation

struct StateEntry: Codable, Equatable {
    var v: String?
    var at: Double
    var dev: String
    enum CodingKeys: String, CodingKey { case v, at, dev }
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        if let v { try c.encode(v, forKey: .v) } else { try c.encodeNil(forKey: .v) }
        try c.encode(at, forKey: .at); try c.encode(dev, forKey: .dev)
    }
}
struct StateDocument: Codable, Equatable {
    var rev = 0
    var items: [String: StateEntry] = [:]
}

/// A durable replica and outbox for the hub's member state. No credentials are stored here.
@MainActor final class MemberState {
    static let interval: TimeInterval = 30
    static let sendInterval: TimeInterval = 1.5
    let store: LocalStore
    var onChange: (() -> Void)?
    var onFailure: ((Bool) -> Void)?
    var onUnpinned: ((Int) -> Void)?
    var onDeferFailure: (() -> Void)?
    var deferTransportAllowed: () -> Bool = { false }
    private(set) var deferSupported = false
    private var checkingDefer = false
    var canDefer: Bool { deferSupported && hasFetched && deferTransportAllowed() }
    static func isDefer(_ key: String) -> Bool { key.hasPrefix("defer:") }
    private var sendable: [String: StateEntry] {
        pending.filter { !Self.isDefer($0.key) || canDefer }
    }
    var fetch: ((Int?) async throws -> StateDocument)?
    var push: (([String: StateEntry]) async throws -> StateDocument)?
    private(set) var timer: Timer?
    private var syncing = false
    private var needsReconcile = false
    private var sendTimer: Timer?
    private var receiver: Task<Void, Never>?
    private(set) var waitingSupported = false
    private var generation = 0
    private(set) var hasFetched = false
    private(set) var connected = false
    var account: String { store.settings.stateAccount ?? "" }
    var document: StateDocument { store.settings.memberStates?[account] ?? StateDocument() }
    var pending: [String: StateEntry] { store.settings.pendingState?[account] ?? [:] }
    private var mergedRevision: UInt64?
    private var mergedItems: [String: StateEntry] = [:]
    var items: [String: StateEntry] {
        if mergedRevision != store.memberStateRevision {
            mergedItems = Self.merge(document.items, pending)
            mergedRevision = store.memberStateRevision
            #if HEJO_PERF_TESTING
            HejoSmoothProbe.memberMerges += 1
            #endif
        }
        return mergedItems
    }
    init(store: LocalStore) { self.store = store }
    deinit { timer?.invalidate(); sendTimer?.invalidate(); receiver?.cancel() }
    static func isRead(_ key: String) -> Bool { ["read:", "thread:"].contains { key.hasPrefix($0) } }
    static func isLayout(_ key: String) -> Bool { ["layout:", "zone:", "pin:", "hide:", "mute:", "title:"].contains { key.hasPrefix($0) } }
    static func wins(_ key: String, _ new: StateEntry, _ old: StateEntry?) -> Bool {
        guard let old else { return true }
        if isRead(key) { return (Int(new.v ?? "") ?? 0) > (Int(old.v ?? "") ?? 0) }
        return new.at > old.at || (new.at == old.at && new.dev > old.dev)
    }
    static func merge(_ old: [String: StateEntry], _ changes: [String: StateEntry]) -> [String: StateEntry] {
        var result = old
        for (key, entry) in changes where wins(key, entry, result[key]) { result[key] = entry }
        return result
    }
    // "Remind me later" bubbles (REQ-HAF-02): `remind:<message id>` holds the due time in unix seconds (decimal string), nil = cleared.
    static let remindPrefix = "remind:"
    /// A key the hub accepts (200 bytes, one line); nil for an id that cannot be stored.
    static func remindKey(_ id: String) -> String? {
        let key = remindPrefix + id
        return id.isEmpty || id.contains("\n") || key.utf8.count > 200 ? nil : key
    }
    private var remindersRevision: UInt64?
    private var remindersCache: [String: Double] = [:]
    /// Due times of the pending reminders by message id. Cleared (nil) and malformed values do not appear.
    var reminders: [String: Double] {
        if remindersRevision != store.memberStateRevision {
            var result: [String: Double] = [:]
            for (key, entry) in items where key.hasPrefix(Self.remindPrefix) {
                guard let text = entry.v, text.count <= 16, text.utf8.allSatisfy({ (48...57).contains($0) }), let due = Int(text) else { continue }
                result[String(key.dropFirst(Self.remindPrefix.count))] = Double(due)
            }
            remindersCache = result; remindersRevision = store.memberStateRevision
        }
        return remindersCache
    }
    /// One queued write for several reminders. Throws (and queues nothing) when an id cannot be stored or the local write fails.
    func setReminders(schedule: [String: Double] = [:], clear: [String] = [], at: Double = Date().timeIntervalSince1970) throws {
        var values: [String: String?] = [:]
        for (id, due) in schedule {
            guard let key = Self.remindKey(id), due.isFinite, due >= 0, due <= 9_007_199_254_740_991 else { throw CocoaError(.coderInvalidValue) }
            values[key] = .some(String(Int64(due)))
        }
        for id in clear {
            guard let key = Self.remindKey(id) else { throw CocoaError(.coderInvalidValue) }
            values[key] = .some(nil)
        }
        try set(values, at: at)
    }
    func value(_ key: String) -> String? { items[key]?.v }
    func read(_ key: String) -> Int { Int(value(key) ?? "") ?? 0 }
    private func persist(document: StateDocument, pending: [String: StateEntry]) throws {
        let name = account
        try store.update {
            if $0.memberStates == nil { $0.memberStates = [:] }; $0.memberStates?[name] = document
            if $0.pendingState == nil { $0.pendingState = [:] }; $0.pendingState?[name] = pending
        }
        onChange?()
    }
    /// All migration effects, including the join marker, commit in the same atomic local write.
    func join(member: String, hub: String, legacy: [String: String]) throws {
        let name = hub + "/" + member
        let first = store.settings.stateJoined?[name] != true
        var outbox = store.settings.pendingState?[name] ?? [:]
        let dev = store.settings.stateDevice ?? UUID().uuidString.lowercased()
        var releasedPins = 0
        if first {
            func ids(_ key: String, _ fallback: [String]?) -> [String] {
                let list = legacy[key].map { $0.split(separator: ",").map(String.init) } ?? fallback ?? []
                var seen = Set<String>(); return list.filter { seen.insert($0).inserted }
            }
            var seed: [String: StateEntry] = [:]
            let pins = ids("pinned", store.settings.pinnedEmployees)
            for (slot, room) in pins.prefix(5).enumerated() { seed["pin:" + room] = StateEntry(v: String(slot+1), at: 1, dev: dev) }
            releasedPins = max(0, pins.count-5)
            for (old, prefix, fallback) in [("muted", "mute:", store.settings.mutedEmployees), ("hidden", "hide:", store.settings.hiddenEmployees)] {
                for room in ids(old, fallback) { seed[prefix + room] = StateEntry(v: "1", at: 1, dev: dev) }
            }
            for (key, seq) in store.settings.readSeq ?? [:] {
                guard let split = key.firstIndex(of: ":") else { continue }
                let room = key[..<split], thread = key[key.index(after: split)...]
                seed["thread:\(room)/\(thread)"] = StateEntry(v: String(seq), at: 1, dev: dev)
            }
            outbox = Self.merge(seed, outbox)
            outbox = Self.merge(outbox, store.settings.pendingState?[""] ?? [:])
        }
        let profiles = store.settings.cleanupProfiles ?? []
        let messages = store.settings.cleanupMessages ?? []
        outbox = LocalStore.cleanState(outbox, profiles: profiles, messages: messages)
        try store.update {
            $0.stateAccount = name; $0.stateDevice = dev
            if $0.stateJoined == nil { $0.stateJoined = [:] }; $0.stateJoined?[name] = true
            if $0.pendingState == nil { $0.pendingState = [:] }; $0.pendingState?[name] = outbox
            if let items = $0.memberStates?[name]?.items {
                $0.memberStates?[name]?.items = LocalStore.cleanState(items, profiles: profiles, messages: messages)
            }
            $0.pendingState?.removeValue(forKey: "")
            $0.readSeq = nil; $0.pinnedEmployees = nil; $0.mutedEmployees = nil; $0.hiddenEmployees = nil
        }
        hasFetched=false; generation += 1; onChange?()
        if releasedPins > 0 { onUnpinned?(releasedPins) }
    }
    func configure(hub: HubClient, token: String) {
        connect(fetch: { [weak self] in try await hub.state(since: $0, token: token, deferEnabled: self?.deferSupported == true) },
                push: { [weak self] in try await hub.patch(state: $0, token: token, deferEnabled: self?.deferSupported == true, cleanup: self?.store.settings.cleanupGeneration) },
                wait: { [weak self] in try await hub.waitState(revision: $0, token: token, deferEnabled: self?.deferSupported == true) },
                probe: { try await hub.supportsDefer(token: token) })
    }
    func connect(fetch: @escaping (Int?) async throws -> StateDocument,
                 push: @escaping ([String: StateEntry]) async throws -> StateDocument,
                 wait: ((Int) async throws -> (StateDocument, Bool))? = nil,
                 probe: (() async throws -> Bool)? = nil) {
        disconnect()
        self.fetch = fetch; self.push = push
        connected = true; generation += 1
        checkingDefer = probe != nil
        startFallbackTimer()
        if let wait {
            let epoch = generation
            receiver = Task { [weak self] in
                while !Task.isCancelled {
                    guard self?.generation == epoch else { return }
                    do {
                        if let probe, self?.checkingDefer == true {
                            let supported = try await probe()
                            guard self?.generation == epoch, !Task.isCancelled,
                                  let revision = self?.document.rev else { return }
                            self?.deferSupported = supported
                            let full = try await fetch(nil)
                            guard let state = self, state.generation == epoch, !Task.isCancelled else { return }
                            state.checkingDefer = false
                            try state.accept(full, requestedRevision: revision, complete: true)
                            state.onFailure?(false)
                            state.scheduleSend()
                        }
                        guard let revision = self?.document.rev else { return }
                        let (remote, supported) = try await wait(revision)
                        guard let self, self.generation == epoch, !Task.isCancelled else { return }
                        try self.accept(remote, requestedRevision:revision)
                        self.waitingSupported = supported
                        guard supported else { return } // Old hub: preserve thirty-second polling.
                        self.timer?.invalidate(); self.timer = nil
                        self.onFailure?(false)
                        try await Task.sleep(nanoseconds: 1_500_000_000)
                    } catch {
                        guard let self, self.generation == epoch, !Task.isCancelled else { return }
                        if let failure = error as? HubClient.Failure, failure == .rejected("defer_unsupported") {
                            self.resumeCapabilityCheck()
                        }
                        self.onFailure?(true)
                        do { try await Task.sleep(nanoseconds: 1_500_000_000) } catch { return }
                    }
                }
            }
        } else { activate() }
        scheduleSend()
    }
    private func startFallbackTimer() {
        timer = Timer.scheduledTimer(withTimeInterval: Self.interval, repeats: true) { [weak self] _ in
            Task { @MainActor in await self?.sync() }
        }
    }
    func disconnect() {
        hasFetched = false; connected = false; generation += 1; timer?.invalidate(); timer = nil
        sendTimer?.invalidate(); sendTimer = nil; receiver?.cancel(); receiver = nil
        waitingSupported = false; fetch = nil; push = nil
        deferSupported = false; checkingDefer = false
    }
    func activate() { if !waitingSupported { Task { await sync() } } }
    func scheduleSend() {
        guard connected, !checkingDefer, !sendable.isEmpty, sendTimer == nil else { return }
        sendTimer = Timer.scheduledTimer(withTimeInterval: Self.sendInterval, repeats: false) { [weak self] _ in
            Task { @MainActor in
                guard let self else { return }; self.sendTimer = nil
                await self.flush()
                self.scheduleSend()
            }
        }
    }
    func set(_ values: [String: String?], at: Double = Date().timeIntervalSince1970) throws {
        let dev = store.settings.stateDevice ?? UUID().uuidString.lowercased()
        var edits: [String: StateEntry] = [:]
        var rejected=false
        for (key, value) in values {
            if Self.isDefer(key) && !canDefer { throw HubClient.Failure.rejected("defer_unsupported") }
            let entry = StateEntry(v: value, at: at, dev: dev)
            if Self.wins(key, entry, items[key]) { edits[key] = entry }
            else if !Self.isRead(key),entry.v != items[key]?.v {rejected=true}
        }
        if rejected {needsReconcile=true;onFailure?(true);Task { [weak self] in await self?.sync() }}
        if let profiles = store.settings.cleanupProfiles, let messages = store.settings.cleanupMessages {
            edits = LocalStore.cleanState(edits, profiles: profiles, messages: messages)
        }
        guard !edits.isEmpty else { return }
        let queued = Self.merge(pending, edits)
        try store.update {
            $0.stateDevice = dev
            if $0.pendingState == nil { $0.pendingState = [:] }; $0.pendingState?[account] = queued
        }
        onChange?(); scheduleSend()
    }
    /// GET gives a complete snapshot on a changed revision, or no items at the same revision.
    private func accept(_ response: StateDocument, requestedRevision:Int, sent: [String: StateEntry] = [:],
                        complete: Bool = false) throws {
        var remote = response
        let first = !hasFetched;hasFetched=true
        if !deferSupported {
            remote.items.merge(document.items.filter { Self.isDefer($0.key) }) { _, local in local }
        }
        if let profiles = store.settings.cleanupProfiles, let messages = store.settings.cleanupMessages {
            remote.items = LocalStore.cleanState(remote.items, profiles: profiles, messages: messages)
        }
        var queue = pending
        for (key, entry) in sent where queue[key] == entry {
            queue[key] = nil
            if !Self.isRead(key),remote.items[key]?.v != entry.v { needsReconcile = true }
        }
        let useRemote = remote.rev > document.rev ||
            ((remote.rev < document.rev || complete) && requestedRevision == document.rev)
        let next = useRemote ? remote : document
        if next != document || queue != pending { try persist(document: next, pending: queue) } else if first {onChange?()}
    }
    private func resumeCapabilityCheck() {
        deferSupported = false; checkingDefer = true; hasFetched = false
        onChange?()
    }
    private func sendQueued(_ push: ([String: StateEntry]) async throws -> StateDocument, epoch: Int) async throws {
        let ordinary = sendable.filter { !Self.isDefer($0.key) }
        if !ordinary.isEmpty {
            let revision = document.rev
            let remote = try await push(ordinary)
            guard generation == epoch else { return }
            try accept(remote, requestedRevision: revision, sent: ordinary)
        }
        for key in sendable.keys.sorted() where Self.isDefer(key) {
            guard generation == epoch, canDefer, let entry = pending[key] else { return }
            let revision = document.rev
            do {
                let remote = try await push([key: entry])
                guard generation == epoch else { return }
                try accept(remote, requestedRevision: revision, sent: [key: entry])
            } catch HubClient.Failure.rejected("defer_unsupported") {
                guard generation == epoch else { return }
                resumeCapabilityCheck()
                return
            } catch HubClient.Failure.rejected(let reason) where reason == "defer_full" {
                guard generation == epoch else { return }
                var queue = pending
                if queue[key] == entry { queue[key] = nil; try persist(document: document, pending: queue) }
                onDeferFailure?()
            }
        }
    }
    func sync() async {
        guard !syncing, !checkingDefer, let fetch, let push else { return }
        syncing = true; let epoch = generation
        defer { syncing = false }
        do {
            let revision=document.rev
            let first = !hasFetched
            let remote = try await fetch(first ? nil : revision)
            guard epoch == generation else { return }
            try accept(remote,requestedRevision:revision,complete:first)
            while !sendable.isEmpty {
                try await sendQueued(push, epoch: epoch)
                guard epoch == generation else { return }
            }
            if needsReconcile {
                let revision=document.rev
                let fresh = try await fetch(nil)
                guard epoch == generation else { return }
                try accept(fresh,requestedRevision:revision); needsReconcile = false; onFailure?(true)
            } else { onFailure?(false) }
        } catch { if epoch == generation { onFailure?(true) } }
    }
    private func flush() async {
        guard !syncing, !checkingDefer, let push, !sendable.isEmpty else { return }
        syncing = true; let epoch = generation
        defer { syncing = false }
        do {
            try await sendQueued(push, epoch: epoch)
            guard epoch == generation else { return }
            if needsReconcile, let fetch {
                let revision=document.rev
                let fresh = try await fetch(nil)
                guard epoch == generation else { return }
                try accept(fresh,requestedRevision:revision); needsReconcile = false; onFailure?(true)
            } else { onFailure?(false) }
        } catch { if epoch == generation { onFailure?(true) } }
    }
    /// Capture this Mac before fetching other Mac keys; absent local layout keys become tombstones.
    func makeLayoutStandard() async throws {
        guard let fetch, !syncing else { throw HubClient.Failure.unreachable }
        syncing = true; let epoch = generation
        defer { syncing = false }
        let local = items.filter { Self.isLayout($0.key) }
        do {
            let revision=document.rev
            let remote = try await fetch(nil)
            guard epoch == generation else { throw HubClient.Failure.unreachable }
            try accept(remote,requestedRevision:revision)
            var values = Dictionary<String, String?>()
            for key in Set(remote.items.keys).union(local.keys) where Self.isLayout(key) { values[key] = .some(local[key]?.v) }
            try set(values)
        } catch { onFailure?(true); throw error }
        // The durable queue is retained if the subsequent request fails.
    }
}
