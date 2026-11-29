import AppKit
import EventKit

// EventKit objects stay on the service's serial queue. Only value snapshots reach the UI.
enum CalendarAccess: Equatable { case unknown, allowed, denied }
protocol CalendarSource: AnyObject {
    var access: CalendarAccess { get }
    func requestAccess(_ completion: @escaping () -> Void)
    func events(from: Date, to: Date) -> [CalendarEntry]
}
final class EventKitCalendarSource: CalendarSource {
    private lazy var store = EKEventStore()
    var access: CalendarAccess {
        let status = EKEventStore.authorizationStatus(for: .event)
        if #available(macOS 14.0, *) {
            if status == .fullAccess { return .allowed }
            if status == .writeOnly { return .unknown }
        } else if status == .authorized { return .allowed }
        return status == .notDetermined ? .unknown : .denied
    }
    func requestAccess(_ completion: @escaping () -> Void) {
        if #available(macOS 14.0, *) { store.requestFullAccessToEvents { _, _ in completion() } }
        else { store.requestAccess(to: .event) { _, _ in completion() } }
    }
    func events(from: Date, to: Date) -> [CalendarEntry] {
        guard access == .allowed else { return [] }
        return store.events(matching: store.predicateForEvents(withStart: from, end: to, calendars: nil)).compactMap { event in
            guard event.status != .canceled, let identifier = event.eventIdentifier, let start = event.startDate, let end = event.endDate else { return nil }
            return CalendarEntry(identifier: identifier, calendarID: event.calendar.calendarIdentifier,
                                 title: event.title ?? "제목 없는 일정", start: start, end: end, allDay: event.isAllDay,
                                 calendar: event.calendar.title, location: event.location ?? "", notes: event.notes ?? "")
        }
    }
}

final class MacCalendar {
    private(set) var events: [CalendarEntry] = []
    private(set) var access: CalendarAccess = .unknown
    private(set) var loading = false
    var showsProgress: Bool { loading && (refreshInForeground || foregroundReloadWanted || lastRead == .distantPast) }
    private(set) var selected: CalendarEntry?
    private(set) var notice: String?
    var query = "" { didSet { onPresentation?() } }
    private(set) var month = Calendar.current.dateInterval(of: .month, for: Date())!.start
    private(set) var relatedIDs: Set<String>?
    var onChange: (([CalendarEntry]) -> Void)?
    var onPresentation: (() -> Void)?
    private let source: CalendarSource
    private let queue = DispatchQueue(label: "hejo.calendar", qos: .userInitiated)
    private let clock: () -> Date
    private var lastRead = Date.distantPast
    private var refreshInForeground = false
    private var foregroundReloadWanted = false
    private static let checkingNotice = "일정을 확인하는 중…"
    private var reloadWanted = false
    private var accessRequestWanted = false
    private var generation = 0
    private var observer: NSObjectProtocol?
    init(source: CalendarSource = EventKitCalendarSource(), observe: Bool = true, clock: @escaping () -> Date = Date.init) {
        self.source = source
        self.clock = clock
        if observe {
            observer = NotificationCenter.default.addObserver(forName: .EKEventStoreChanged, object: nil, queue: .main) { [weak self] _ in
                self?.calendarChanged()
            }
        }
    }
    deinit { if let observer { NotificationCenter.default.removeObserver(observer) } }
    private func calendarChanged() {
        generation += 1
        let status = source.access
        if notice == Self.checkingNotice { notice = nil }
        if status != .allowed {
            let hadReadAccess = access == .allowed
            access = status
            events = []
            selected = nil
            notice = nil
            if hadReadAccess { onChange?([]) }
        }
        if loading { onPresentation?() }
        refresh(force: true)
    }
    /// No EventKit access from smoke tests: those inject a synthetic CalendarSource instead.
    func refresh(force: Bool = false, requestAccess: Bool = false, userInitiated: Bool = false) {
        guard !loading else {
            if force { reloadWanted = true }
            accessRequestWanted = accessRequestWanted || requestAccess
            if userInitiated && !foregroundReloadWanted {
                foregroundReloadWanted = true
                onPresentation?()
            }
            return
        }
        guard force || clock().timeIntervalSince(lastRead) >= 60 else { return }
        refreshInForeground = userInitiated
        loading = true
        onPresentation?()
        let revision = generation, browseMonth = month
        queue.async { [self] in
            if requestAccess && source.access == .unknown {
                source.requestAccess { [weak self] in
                    guard let self else { return }
                    self.queue.async { self.read(revision: revision, month: browseMonth) }
                }
            } else { read(revision: revision, month: browseMonth) }
        }
    }
    private func read(revision: Int, month: Date) {
        let status = source.access, calendar = Calendar.current, now = Date()
        var loaded: [CalendarEntry] = []
        if status == .allowed {
            // Related replies use recent/upcoming events; the browser can separately load any month.
            let start = calendar.date(byAdding: .day, value: -30, to: calendar.startOfDay(for: now))!
            let end = calendar.date(byAdding: .day, value: 181, to: now)!
            loaded = source.events(from: start, to: end)
            let monthEnd = calendar.date(byAdding: .month, value: 1, to: month)!
            if month < start || monthEnd > end { loaded += source.events(from: month, to: monthEnd) }
        }
        var seen = Set<String>()
        let values = loaded.filter { seen.insert($0.id).inserted }.sorted { $0.start == $1.start ? $0.id < $1.id : $0.start < $1.start }
        DispatchQueue.main.async { [self] in
            defer { onPresentation?() }
            loading = false
            if generation == revision {
                let publish = status == .allowed || access != status || lastRead == .distantPast
                access = status; events = status == .allowed ? values : []; lastRead = clock()
                if let selected { self.selected = events.first { $0.id == selected.id } }
                if status != .allowed { selected = nil }
                if publish { onChange?(events) }
            }
            if reloadWanted || generation != revision || accessRequestWanted || foregroundReloadWanted {
                let request = accessRequestWanted, foreground = foregroundReloadWanted
                reloadWanted = false; accessRequestWanted = false; foregroundReloadWanted = false
                refresh(force: true, requestAccess: request, userInitiated: foreground)
            }
        }
    }
    func browse() { generation += 1; relatedIDs = nil; selected = nil; notice = nil; query = ""; refresh(force: true, requestAccess: true, userInitiated: true) }
    func moveMonth(_ offset: Int) {
        defer { onPresentation?() }
        generation += 1
        month = Calendar.current.date(byAdding: .month, value: offset, to: month)!
        selected = nil; notice = nil; refresh(force: true, userInitiated: true)
    }
    var visibleEvents: [CalendarEntry] {
        let end = Calendar.current.date(byAdding: .month, value: 1, to: month)!
        return events.filter { event in
            let included = relatedIDs.map { $0.contains(event.id) } ?? (event.start < end && event.end > month)
            return included && (query.isEmpty || (event.title + " " + event.location).localizedCaseInsensitiveContains(query))
        }
    }
    func showRelated(_ references: [CalendarEntry]) {
        generation += 1
        relatedIDs = Set(references.map(\.id)); selected = nil; notice = nil; query = ""
        if references.count == 1, let reference = references.first { select(reference) }
        else { refresh(force: true, userInitiated: true) }
    }
    /// Re-read the exact occurrence on every click. Deleted/moved occurrences cannot open a different event.
    func select(_ reference: CalendarEntry) {
        defer { onPresentation?() }
        generation += 1
        let revision = generation
        selected = nil; notice = Self.checkingNotice
        queue.async { [self] in
            let status = source.access
            let candidates = status == .allowed ? source.events(from: reference.start.addingTimeInterval(-1), to: max(reference.end, reference.start.addingTimeInterval(1))) : []
            let found = candidates.first { $0.id == reference.id }
            DispatchQueue.main.async { [self] in
                defer { onPresentation?() }
                guard generation == revision else { return }
                access = status; selected = found
                if status != .allowed { events = []; onChange?([]) }
                else if found == nil { events.removeAll { $0.id == reference.id }; onChange?(events) }
                notice = found != nil ? nil : (status == .allowed ? "이 일정이 삭제되거나 변경됐어요. 새로고침해 주세요." : "캘린더 접근 권한을 허용해 주세요.")
            }
        }
    }
    func openSettings() {
        if let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Calendars") { NSWorkspace.shared.open(url) }
    }
}
