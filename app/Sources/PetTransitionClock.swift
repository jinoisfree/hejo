import AppKit
import CoreVideo
import QuartzCore

/// Drives one genie transition. Its owner replaces the clock on reversal or completion.
final class PetTransitionClock {
    private let tick: (PetTransitionClock) -> Void
    private var invalidateDisplayLink: (() -> Void)?
    private var legacyLink: CVDisplayLink?
    private var screenObserver: NSObjectProtocol?
    private var fallback: Timer?
    private var active = false
    private(set) var route = ""

    init(tick: @escaping (PetTransitionClock) -> Void) {
        self.tick = tick
    }

    deinit { stop() }

    func start(for panel: NSWindow) {
        active = true
        let screen = panel.screen
        if #available(macOS 14.0, *), screen != nil {
            let target = DisplayTarget(self)
            // A window display link follows the window across displays.
            let link = panel.displayLink(target: target, selector: #selector(DisplayTarget.update(_:)))
            invalidateDisplayLink = { link.invalidate() }
            record("window_display_link")
            link.add(to: .main, forMode: .common)
        } else if let screen, startLegacy(on: screen) {
            record("cv_display_link")
        } else {
            startFallback()
        }
        screenObserver = NotificationCenter.default.addObserver(forName: NSWindow.didChangeScreenNotification,
                                                                object: panel, queue: .main) { [weak self, weak panel] _ in
            guard let self, let panel, self.active, self.fallback == nil else { return }
            guard let screen = panel.screen else { self.startFallback(); return }
            if let link = self.legacyLink,
               !Self.selectDisplay(for: link, screen: screen) {
                self.startFallback()
            }
        }
    }

    func fire() {
        guard active else { return }
        tick(self)
    }

    func stop() {
        active = false
        stopDisplay()
        fallback?.invalidate()
        fallback = nil
        if let screenObserver { NotificationCenter.default.removeObserver(screenObserver) }
        screenObserver = nil
    }

    private func stopDisplay() {
        invalidateDisplayLink?()
        invalidateDisplayLink = nil
        if let legacyLink { CVDisplayLinkStop(legacyLink) }
        legacyLink = nil
    }

    private func record(_ route: String) {
        self.route = route
        ThreeTapDiagnostics.transitionDriver(route)
        #if HEJO_PERF_TESTING
        HejoSmoothProbe.transitionPath = route
        #endif
    }

    private func startFallback() {
        stopDisplay()
        record("timer_fallback")
        let timer = Timer(timeInterval: 1.0 / 60, repeats: true) { [weak self] _ in self?.fire() }
        fallback = timer
        RunLoop.main.add(timer, forMode: .common)
    }

    private static func selectDisplay(for link: CVDisplayLink, screen: NSScreen) -> Bool {
        guard let number = screen.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber else { return false }
        return CVDisplayLinkSetCurrentCGDisplay(link, number.uint32Value) == kCVReturnSuccess
    }

    private func startLegacy(on screen: NSScreen) -> Bool {
        var created: CVDisplayLink?
        guard CVDisplayLinkCreateWithActiveCGDisplays(&created) == kCVReturnSuccess,
              let link = created, Self.selectDisplay(for: link, screen: screen) else { return false }
        let pending = PendingTick(self)
        // CoreVideo owns the handler and its box. The box never retains the clock.
        guard CVDisplayLinkSetOutputHandler(link, { _, _, _, _, _ in
            pending.enqueue()
            return kCVReturnSuccess
        }) == kCVReturnSuccess, CVDisplayLinkStart(link) == kCVReturnSuccess else { return false }
        legacyLink = link
        return true
    }

    @available(macOS 14.0, *)
    private final class DisplayTarget: NSObject {
        weak var clock: PetTransitionClock?
        init(_ clock: PetTransitionClock) { self.clock = clock }
        @objc func update(_ link: CADisplayLink) {
            guard clock?.route == "window_display_link" else { return }
            clock?.fire()
        }
    }

    private final class PendingTick {
        weak var clock: PetTransitionClock?
        private let lock = NSLock()
        private var queued = false

        init(_ clock: PetTransitionClock) { self.clock = clock }

        func enqueue() {
            lock.lock()
            guard !queued else { lock.unlock(); return }
            queued = true
            lock.unlock()
            DispatchQueue.main.async { [self] in
                defer {
                    lock.lock()
                    queued = false
                    lock.unlock()
                }
                guard clock?.route == "cv_display_link" else { return }
                clock?.fire()
            }
        }
    }
}
