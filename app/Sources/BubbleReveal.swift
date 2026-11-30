import AppKit

/// Only presentation state is retained here. A reminder stores an id and deadline, never a second message body.
@MainActor final class BubbleReveal {
    static let alertStay: TimeInterval = 12
    static let remindAfter: TimeInterval = 1800
    static let settingsKey = "bubbleAlwaysShown"
    enum Kind: String { case approval, failure, writing, reply, idle, update }
    struct Notice: Equatable {
        var kind: Kind
        var headline: String
        var detail: String
        var key: ConversationKey?
        var sender = ""
        var id: String?
        var body = ""
        var until: Date? = nil
        var held: Bool { kind == .approval && workState == nil }
        var workState: WorkState? = nil
        var date = Date.distantPast
        var calendarEvents: [CalendarEntry] = []
        var actions: [Action] { kind == .reply ? Action.bubble(body, events: calendarEvents, at: date) : [] }
        static func buttons(_ text: String) -> [Action] { Action.bubble(text) }
    }
    enum Action: Equatable {
        case link(URL), calendar([CalendarEntry]), openChat, remindLater
        var title: String { switch self {case .link:return "링크 열기";case .calendar(let events):return events.count == 1 ? "일정 보기":"관련 일정 \(events.count)개";case .openChat:return "대화 열기";case .remindLater:return "나중에 알려줘"} }
        var isCalendar: Bool { if case .calendar = self { return true }; return false }
        private static let detector = try? NSDataDetector(types: NSTextCheckingResult.CheckingType.link.rawValue)
        static func content(_ body: String, events: [CalendarEntry] = [], at date: Date = Date()) -> [Action] {
            let url = detector?.matches(in:body,range:NSRange(body.startIndex...,in:body)).compactMap(\.url).first { ["http","https"].contains($0.scheme?.lowercased() ?? "") }
            var result = url.map { [Action.link($0)] } ?? []
            let related = CalendarMatch.related(to: body, at: date, events: events)
            if !related.isEmpty { result.append(.calendar(related)) }
            return result
        }
        static func bubble(_ body: String, events: [CalendarEntry] = [], at date: Date = Date()) -> [Action] {
            let found = content(body, events: events, at: date)
            return Array((found.count == 2 ? found + [.remindLater] : found + [.openChat, .remindLater]).prefix(3))
        }
    }
    struct Input {
        var messages: [ConversationMessage] = []
        var calendarEvents: [CalendarEntry] = []
        var questions: Set<String> = []
        var typing: [ConversationKey:Date] = [:]
        var names: [String:String] = [:]
        var muted: Set<String> = []
        var readIDs: Set<String> = []
        var opened: ConversationKey?
        var chatOpen = false
        var paused = false
        var ready = false
        var tasks: [WorkItem] = []
        var selectedTask: String?
        var screenFocus: ScreenFocus?
        var failure: IslandFailure?
        /// Nil means the legacy input contains every body. History input is partial;
        /// absence must never authorize deleting a reminder or dismissing a reply.
        var history: HistoryInput?
    }
    struct HistoryInput {
        let baseline: Int
        let through: Int
        let deletedIDs: Set<String>
        var states: [String:HistoryMessageState] = [:]
        var deletedThreads: Set<ConversationKey> = []
    }
    var historyDismissalKey: String { openedQuestions.sorted().joined(separator:"\n") }
    func historyBodyCandidates(states:[String:HistoryMessageState],questions:Set<String>,muted:Set<String>,opened:ConversationKey?,now:Date) -> [String] {
        let eligible=states.values.filter{$0.status == "present" && $0.eligible == true && $0.conversationKey.map{!muted.contains($0.employee)} == true}
        var ids:[String]=[]
        if let question=eligible.filter({questions.contains($0.id) && !openedQuestions.contains($0.id) && $0.conversationKey != opened}).min(by:{$0.seq!<$1.seq!}) {ids.append(question.id)}
        if let reminder=eligible.filter({$0.read != true && reminders[$0.id].map{$0<=now.timeIntervalSince1970} == true}).min(by:{reminders[$0.id]!<reminders[$1.id]!}),!ids.contains(reminder.id) {ids.append(reminder.id)}
        return ids
    }
    private let store: LocalStore
    private var initialized = false, highSequence = 0
    private var openedQuestions = Set<String>()
    private var current: Notice?
    private var installedNotice: Notice?
    private(set) var notice = Notice(kind:.idle,headline:"",detail:"",key:nil)
    private(set) var persistenceFailed = false
    /// The member state that owns "remind me later" (`remind:<message id>`). Without it nothing can be scheduled.
    var memberState: MemberState?
    private var migrationTried = false
    var reminders: [String:Double] { memberState?.reminders ?? [:] }
    init(store:LocalStore,memberState:MemberState? = nil) { self.store=store;self.memberState=memberState }
    func showInstalled(_ text: String, now: Date) {
        installedNotice = Notice(kind: .update, headline: text, detail: "", key: nil, until: now.addingTimeInterval(10))
    }
    static func preview(_ text:String)->String {
        for raw in MessageFormat.plain(text).split(whereSeparator: \.isNewline) {
            var line=String(raw).trimmingCharacters(in:.whitespaces)
            while let first=line.first,"#•>".contains(first) {line.removeFirst();line=line.trimmingCharacters(in:.whitespaces)}
            if line.hasPrefix("- ") || line.hasPrefix("* ") {line=String(line.dropFirst(2))}
            if let value=try? AttributedString(markdown:line,options:.init(interpretedSyntax:.inlineOnlyPreservingWhitespace)) {line=String(value.characters)}
            if !line.isEmpty {return line}
        };return ""
    }
    private func save(_ next:[String:Double])->Bool {
        let current=reminders
        guard next != current else {return true}
        guard let memberState else {persistenceFailed=true;return false}
        do {
            try memberState.setReminders(schedule:next.filter{current[$0.key] != $0.value},clear:current.keys.filter{next[$0] == nil}.sorted())
            persistenceFailed=false;return true
        } catch {persistenceFailed=true;return false}
    }
    /// The old per-Mac list moves to member state once, after this Mac has received the member state. An id the
    /// member state already knows (even a cleared one) is not overwritten; on failure the old list stays for the next run.
    private func migrateLocalReminders() {
        guard !migrationTried,let memberState,memberState.account.isEmpty || memberState.hasFetched,let legacy=store.settings.reminders else {return}
        migrationTried=true
        var schedule:[String:Double]=[:]
        for (id,due) in legacy where MemberState.remindKey(id).map({memberState.items[$0] == nil}) == true && due.isFinite && due >= 0 && due <= 9_007_199_254_740_991 { schedule[id]=due.rounded(.up) }
        do {
            if !schedule.isEmpty {try memberState.setReminders(schedule:schedule)}
            try store.update{$0.reminders=nil}
        } catch {persistenceFailed=true}
    }
    /// Replay is a baseline, not a new-answer event. Opening a thread dismisses its request only on this Mac.
    @discardableResult func update(_ input:Input, now:Date)->Bool {
        migrateLocalReminders()
        let sorted=input.messages.sorted{$0.seq<$1.seq}, ids=Set(sorted.map(\.id))
        let eligible=sorted.filter{$0.role=="employee" && !input.muted.contains($0.key.employee) && !ThreadTools.thinking($0.text)}
        let questionIDs: Set<String>
        if let history=input.history {
            // A later resident question must not leap ahead of an unloaded earlier
            // question. Metadata chooses the candidate; the body only renders it.
            let first=history.states.values.filter{$0.status == "present" && input.questions.contains($0.id) && $0.eligible == true && !openedQuestions.contains($0.id) && $0.conversationKey.map{!input.muted.contains($0.employee)} == true}.min(by:{$0.seq!<$1.seq!})
            questionIDs=Set(first.map{[$0.id]} ?? [])
        } else {questionIDs=input.questions}
        let liveQuestions=eligible.filter{questionIDs.contains($0.id)}
        openedQuestions.formIntersection(input.history == nil ? Set(liveQuestions.map(\.id)) : input.questions)
        if input.chatOpen,let key=input.opened {
            openedQuestions.formUnion(liveQuestions.filter{$0.key==key}.map(\.id))
            if let history=input.history {openedQuestions.formUnion(history.states.values.filter{input.questions.contains($0.id) && $0.conversationKey==key}.map(\.id))}
        }
        let boundary=max(highSequence,input.history?.baseline ?? 0)
        let fresh=initialized && input.ready ? eligible.filter{$0.seq>boundary}:[]
        if input.ready {initialized=true}
        highSequence=max(highSequence,input.history?.through ?? sorted.map(\.seq).max() ?? 0)
        let acknowledged=input.readIDs.union(input.chatOpen ? Set(sorted.map(\.id)):[]).union(input.history?.states.values.filter{$0.read == true || input.chatOpen && $0.status == "present"}.map(\.id) ?? [])
        func removed(_ id: String) -> Bool {
            input.history.map { $0.deletedIDs.contains(id) || $0.states[id]?.status == "deleted" } ?? !ids.contains(id)
        }
        if input.ready {
            _=save(reminders.filter {!removed($0.key) && !acknowledged.contains($0.key)})
        }
        if input.ready,let history=input.history {
            _=save(reminders.filter { id,due in
                guard due<=now.timeIntervalSince1970,let state=history.states[id],state.status == "present" else {return true}
                return state.eligible == true && state.conversationKey.map{!input.muted.contains($0.employee)} == true
            })
        }
        if input.chatOpen || input.paused {current=nil}
        else if let newest=fresh.last {
            current=reply(newest,names:input.names,now:now,reminder:false)
        } else if input.ready,let due=reminders.filter({$0.value<=now.timeIntervalSince1970 && (input.history == nil || ids.contains($0.key))}).min(by:{$0.value<$1.value}) {
            var next=reminders;next[due.key]=nil
            if save(next),let message=eligible.first(where:{$0.id==due.key}) {current=reply(message,names:input.names,now:now,reminder:true)}
        }
        if let shown=current, shown.until!<=now || removed(shown.id ?? "") || shown.key.map({input.history?.deletedThreads.contains($0) == true}) == true || acknowledged.contains(shown.id ?? "") || shown.key.map({input.muted.contains($0.employee)}) == true {current=nil}
        if let installedNotice, installedNotice.until! <= now { self.installedNotice = nil }
        let urgent = input.tasks.first { $0.state == .waiting || ($0.state == .failed && now.timeIntervalSince($0.updatedAt) < 60) }
        if input.paused {notice=Notice(kind:.idle,headline:"쉬고 있어요",detail:"메뉴에서 다시 시작할 수 있어요",key:nil)}
        else if let question=liveQuestions.first(where:{!openedQuestions.contains($0.id)}) {
            notice=Notice(kind:.approval,headline:(input.names[question.speaker] ?? "에이전트")+" · 답변이 필요해요",detail:Self.preview(question.text).isEmpty ? "확인할 요청이 있어요 · 눌러서 스레드 보기":Self.preview(question.text),key:question.key,sender:input.names[question.speaker] ?? "에이전트",id:question.id)
        } else if let installedNotice { notice = installedNotice }
        else if let urgent { notice = task(urgent, tasks:input.tasks, urgent:true, now:now) }
        else if let key=input.typing.filter({$0.value>now && !input.muted.contains($0.key.employee)}).keys.sorted(by:{$0.readKey<$1.readKey}).first {
            let names=input.typing.filter{$0.value>now && !input.muted.contains($0.key.employee)}.keys.sorted{$0.readKey<$1.readKey}.map{input.names[$0.employee] ?? "에이전트"}
            notice=Notice(kind:.writing,headline:"답변을 생각하고 있어요",detail:Array(NSOrderedSet(array:names)) .compactMap{$0 as? String}.joined(separator:", ")+" 작성 중…",key:key)
        } else if let current {notice=current}
        else if let item = input.tasks.first(where:{$0.id == input.selectedTask}) ?? input.tasks.first(where:{$0.id == input.screenFocus?.taskID && $0.state == .running}) ?? input.tasks.first(where:{$0.state == .running || ($0.state == .responded && now.timeIntervalSince($0.updatedAt) < 20)}) {
            notice = task(item,tasks:input.tasks,urgent:false,now:now)
        } else {notice=Notice(kind:.idle,headline:input.tasks.contains{$0.state == .unknown} ? "헤이헤이 일끝났어":"",detail:"",key:nil)}
        notice.calendarEvents = input.calendarEvents
        return !fresh.isEmpty && !input.paused
    }
    private func task(_ item:WorkItem,tasks:[WorkItem],urgent:Bool,now:Date)->Notice {
        let active=tasks.filter{$0.state == .running}.count
        var state=PetTaskSummary.animationState(item,at:now)
        var headline="\(item.provider.name) · \(item.state.label)"
        var detail=active>1 ? "\(active)개 작업 진행 중 · 클릭하면 대화창":"\(item.project.isEmpty ? item.shortID:item.project) · 클릭하면 대화창"
        if !urgent,let summary=PetTaskSummary.runningHeadline(tasks) {headline=summary;state = .running}
        else if urgent,active>0 {detail="작업 중: \(PetTaskSummary.runningDetail(tasks))"}
        return Notice(kind:state == .waiting ? .approval:state == .failed ? .failure:state == .running ? .writing:.idle,headline:headline,detail:detail,key:nil,id:"task:\(item.id):\(item.state)",workState:state)
    }
    private func reply(_ message:ConversationMessage,names:[String:String],now:Date,reminder:Bool)->Notice {
        let name=names[message.speaker] ?? "에이전트"
        return Notice(kind:.reply,headline:name+" · "+(reminder ? "다시 알림":"새 메시지"),detail:Self.preview(message.text),key:message.key,sender:name,id:message.id,body:message.text,until:now.addingTimeInterval(Self.alertStay),date:ThreadTools.date(message.timestamp))
    }
    @discardableResult func remindLater(now:Date)->Bool {
        guard notice.kind == .reply,let id=notice.id else {return false}
        var next=reminders;next[id]=now.addingTimeInterval(Self.remindAfter).timeIntervalSince1970.rounded(.up)
        guard save(next) else {return false};current=nil;notice=Notice(kind:.idle,headline:"",detail:"",key:nil);return true
    }
    func dismiss() {current=nil;notice=Notice(kind:.idle,headline:"",detail:"",key:nil)}
}

final class FoldedBubbleView: NSView {
    var onOpen: (() -> Void)?
    var onHover: ((Bool) -> Void)?
    var onAction: ((BubbleReveal.Action) -> Void)?
    var headline = "" { didSet { needsDisplay = true;textSurface.needsDisplay=true } }
    var detail = "" { didSet { needsDisplay = true;textSurface.needsDisplay=true;needsLayout=true } }
    var avatar:ProfileAvatar? { didSet { needsDisplay=true;textSurface.needsDisplay=true } }
    var sender=""
    var unread=0 {didSet{needsDisplay=true;textSurface.needsDisplay=true}}
    var kind:BubbleReveal.Kind = .idle {didSet{needsDisplay=true;textSurface.needsDisplay=true}}
    var actions:[BubbleReveal.Action]=[] {didSet {if actions != oldValue {installButtons()}}}
    var reduceMotion:()->Bool={NSWorkspace.shared.accessibilityDisplayShouldReduceMotion}
    private let shimmer=ShimmerLayer(),dot=CALayer()
    var interrupted=false
    private let glass=BubbleGlassSurface(radius:20)
    private let textSurface=FoldedTextSurface()
    private(set) var buttons:[BubbleActionButton]=[]
    private var tracking: NSTrackingArea?
    var statusDotVisible:Bool { !dot.isHidden }
    var isShimmering:Bool { !shimmer.isHidden }
    override var isFlipped: Bool { true }
    override init(frame:NSRect) {super.init(frame:frame);wantsLayer=true;addSubview(glass);textSurface.wantsLayer=true;textSurface.onDraw={ [weak self] in self?.drawText() };addSubview(textSurface);textSurface.layer?.addSublayer(shimmer);dot.cornerRadius=3;textSurface.layer?.addSublayer(dot)}
    required init?(coder:NSCoder){fatalError()}
    private func installButtons() {
        buttons.forEach{$0.removeFromSuperview()}
        buttons=actions.map{action in let button=BubbleActionButton(title:action.title);button.font = .systemFont(ofSize:11,weight:.medium);button.setAccessibilityLabel(action.title);button.invoke={ [weak self] in self?.onAction?(action) };addSubview(button);return button}
        needsLayout=true
    }
    override func layout(){super.layout();glass.frame=bounds;textSurface.frame=bounds;glass.updateTint();let width=(bounds.width-24-CGFloat(max(0,buttons.count-1))*6)/CGFloat(max(1,buttons.count));for (i,b) in buttons.enumerated(){b.frame=CGRect(x:12+CGFloat(i)*(width+6),y:57,width:width,height:24)}
        shimmer.configure(text:detail,font:.systemFont(ofSize:11),frame:CGRect(x:16,y:30,width:max(0,bounds.width-32),height:16),scale:window?.backingScaleFactor ?? 2)
        dot.frame=CGRect(x:16,y:16,width:6,height:6)
    }
    func tick(at time:TimeInterval,paused:Bool){
        shimmer.update(time:floor(time*24)/24,running:interrupted && !reduceMotion() && !paused)
        CATransaction.begin();CATransaction.setDisableActions(true)
        dot.backgroundColor=(kind == .approval ? NSColor.systemOrange:kind == .failure ? .systemRed:kind == .writing ? .systemGreen:.systemTeal).cgColor
        dot.isHidden=avatar != nil || unread>0;dot.opacity=1;CATransaction.commit()
        if kind == .writing && !reduceMotion() && !paused && !dot.isHidden {
            if dot.animation(forKey:"workingStatusPulse")==nil {let pulse=CABasicAnimation(keyPath:"opacity");pulse.fromValue=1;pulse.toValue=0.35;pulse.duration=0.8;pulse.autoreverses=true;pulse.repeatCount = .infinity;pulse.timingFunction=CAMediaTimingFunction(name:.easeInEaseOut);dot.add(pulse,forKey:"workingStatusPulse")}
        } else {dot.removeAnimation(forKey:"workingStatusPulse")}
    }
    override func updateTrackingAreas() {
        super.updateTrackingAreas();if let tracking {removeTrackingArea(tracking)}
        tracking=NSTrackingArea(rect:bounds,options:[.activeAlways,.mouseEnteredAndExited,.inVisibleRect],owner:self,userInfo:nil);addTrackingArea(tracking!)
    }
    override func mouseEntered(with event:NSEvent){onHover?(true)}
    override func mouseExited(with event:NSEvent){onHover?(false)}
    override func mouseDown(with event:NSEvent){onOpen?()}
    override func acceptsFirstMouse(for event:NSEvent?)->Bool{true}
    private func drawText(){
        var x:CGFloat=30
        if unread>0 {let rect=CGRect(x:16,y:8,width:22,height:22);NSColor.systemBlue.setFill();NSBezierPath(ovalIn:rect).fill();let text=(unread>9 ? "9+":String(unread)) as NSString;let attrs:[NSAttributedString.Key:Any]=[.font:NSFont.boldSystemFont(ofSize:11),.foregroundColor:NSColor.white];let size=text.size(withAttributes:attrs);text.draw(at:CGPoint(x:rect.midX-size.width/2,y:rect.midY-size.height/2),withAttributes:attrs);x=46}
        if let avatar {avatar.draw(in:CGRect(x:x==30 ? 16:x,y:9,width:20,height:20),name:sender);x=(x==30 ? 16:x)+28}
        let paragraph=NSMutableParagraphStyle();paragraph.lineBreakMode = .byTruncatingTail
        (headline as NSString).draw(in:CGRect(x:x,y:9,width:max(0,bounds.width-x-16),height:19),withAttributes:[.font:NSFont.systemFont(ofSize:14,weight:.semibold),.foregroundColor:NSColor.labelColor,.paragraphStyle:paragraph])
        (detail as NSString).draw(in:CGRect(x:16,y:30,width:max(0,bounds.width-32),height:16),withAttributes:[.font:NSFont.systemFont(ofSize:11),.foregroundColor:NSColor.secondaryLabelColor,.paragraphStyle:paragraph])
    }
}

/// Non-interactive native thought-balloon trail. The hidden bubble leaves only the badge beside the head.
final class PetThoughtView:NSView {
    private let glass=BubbleGlassSurface(radius:8,tint:0.5)
    override init(frame:NSRect){super.init(frame:frame);addSubview(glass)}
    required init?(coder:NSCoder){fatalError()}
    override func layout(){super.layout();glass.frame=bounds;glass.radius=bounds.width/2;glass.updateTint()}
    override func hitTest(_ point:NSPoint)->NSView?{nil}
}

/// Same native glass as the conversation; the folded surface keeps the original 0.35 scrim.
final class BubbleGlassSurface:NSView {
    private let surface:NSView
    private let scrim=NSView()
    var radius:CGFloat
    let tint:CGFloat
    init(radius:CGFloat,tint:CGFloat=0.35){
        self.radius=radius;self.tint=tint
        if #available(macOS 26.0,*){let glass=PetGlassView();glass.style = .clear;glass.cornerRadius=radius;glass.contentView=scrim;surface=glass}
        else {let glass=PetVibrancyView();glass.material = .popover;glass.blendingMode = .behindWindow;glass.state = .active;glass.wantsLayer=true;glass.layer?.masksToBounds=true;glass.addSubview(scrim);surface=glass}
        super.init(frame:.zero);scrim.wantsLayer=true;addSubview(surface)
    }
    required init?(coder:NSCoder){fatalError()}
    override func hitTest(_ point:NSPoint)->NSView?{nil}
    override func layout(){super.layout();surface.frame=bounds;scrim.frame=bounds;updateTint()}
    override func viewDidChangeEffectiveAppearance(){super.viewDidChangeEffectiveAppearance();updateTint()}
    func updateTint(){
        let dark=effectiveAppearance.bestMatch(from:[.darkAqua,.aqua]) == .darkAqua
        scrim.layer?.backgroundColor=(dark ? NSColor.black:.white).withAlphaComponent(NSWorkspace.shared.accessibilityDisplayShouldReduceTransparency ? 1:tint).cgColor
        scrim.layer?.cornerRadius=radius;scrim.layer?.masksToBounds=true
        scrim.layer?.borderWidth=tint>0.35 ? 0.5:0
        scrim.layer?.borderColor=(dark ? NSColor.white:.black).withAlphaComponent(0.18).cgColor
        if #available(macOS 26.0,*),let glass=surface as? PetGlassView {glass.cornerRadius=radius}
        else {surface.layer?.cornerRadius=radius}
    }
}

private final class FoldedTextSurface:NSView {
    var onDraw:(()->Void)?
    override var isFlipped:Bool {true}
    override func hitTest(_ point:NSPoint)->NSView?{nil}
    override func draw(_ rect:NSRect){onDraw?()}
}

/// Native button event/AX handling with the original folded bubble's drawing and truncation.
final class BubbleActionButton: HejoButton {
    var invoke:(()->Void)?
    init(title:String){super.init(frame:.zero);truncatesTitle=true;configure(title){[weak self] in self?.invoke?()}}
    required init?(coder:NSCoder){fatalError()}
    override func acceptsFirstMouse(for event:NSEvent?)->Bool {true}
}
