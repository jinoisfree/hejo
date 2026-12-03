import AppKit

struct ConversationDraft {
    var text = ""
    var attachments: [URL] = []
    var picks = Set<String>()
    var isEmpty: Bool { text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty && attachments.isEmpty && picks.isEmpty }
}
struct ConversationFailedSend: Identifiable {
    var id = UUID()
    var key: ConversationKey
    var draft: ConversationDraft
    var newPost: Bool
    var reason: String
    var workspace = ""
    var shown = ""
    var place:ConversationKey? = nil
}
@MainActor final class ConversationController {
    let todoDrawer = TodoDrawerModel()
    var drawerFilter = TodoDrawerModel.Filter.all
    private(set) var drawerOpen = false
    private var drawerChatExpanded = false
    var drawerVisible: Bool { drawerOpen && drawerChatExpanded }
    private var deadlineRequestedAt: Date?
    /// List requests carry an increasing number; responses older than the last applied one are dropped.
    private var deadlineRefs=[String:Int](), listSeq=0, lastAppliedSeq=0
    /// The plain-words guidebook and tool lists; windows share this one in-memory copy.
    lazy var shelf: ShelfModel = {
        let model=ShelfModel()
        model.isConnected={[weak self] in self?.client.isConnected ?? false}
        model.send={[weak self] frame in
            guard let self else{throw GateFailure.notConnected}
            if let sender=self.shelfSender {try await sender(frame)}else{try await self.client.send(frame)}
        }
        return model
    }()
    var shelfSender: (([String:Any]) async throws -> Void)?
    func shelfPeople(open:@escaping(String)->Void)->ShelfPeople {
        ShelfPeople(name:{[weak self] in self?.model.person(matching:$0)?.name ?? $0},aliases:{[weak self] in self?.model.person(matching:$0)?.aliases ?? []},
                    avatar:{[weak self] in self?.avatar($0) ?? ProfileAvatar()},open:open)
    }
    var deadlineSender: (([String:Any]) async throws -> Void)?
    struct PendingClose {
        enum Action {
            case deadline(TodoDrawerModel.DeadlineRef, outcome: String)

            var kind: TodoDrawerModel.Filter {
                switch self {
                case .deadline: return .deadline
                }
            }
        }
        let cardID: String, title: String, action: Action, sendAt: Date
    }
    private struct InFlightClose { let id: String, employee: String, timeoutAt: Date }
    static let closeUndoSeconds: TimeInterval=5, closeResponseSeconds: TimeInterval=75
    private(set) var pendingClose: PendingClose?
    private var closesInFlight=[String:InFlightClose]()          // card id -> request
    private var closesConfirming=[String:(seq:Int,employee:String)]()
    private(set) var closeFailed=false

    private var hiddenCards: Set<String> {
        var hidden = Set(closesInFlight.keys).union(closesConfirming.keys)
        if let pendingClose { hidden.insert(pendingClose.cardID) }
        return hidden
    }
    var drawerSnapshot: TodoDrawerModel.Snapshot {
        var value=todoDrawer.snapshot(model,filter:drawerFilter,now:model.renderTime,hidden:hiddenCards,gateStatus:client.status)
        value.completable = Set((value.urgent + value.rest).filter(canCompleteCard).map(\.id))
        value.undoTitle = pendingClose?.title
        value.undoKind = pendingClose?.action.kind
        value.closeFailed = closeFailed
        return value
    }
    func canCompleteCard(_ card: TodoDrawerModel.Card) -> Bool {
        guard pendingClose?.cardID != card.id else { return false }
        switch card.kind {
        case .deadline:
            return card.deadlineRef != nil && closesInFlight[card.id] == nil && closesConfirming[card.id] == nil
        case .question:
            return false
        case .alert:
            return card.key != nil
        case .all:
            return false
        }
    }
    func completeCard(_ card: TodoDrawerModel.Card) {
        guard canCompleteCard(card) else { return }
        switch card.kind {
        case .deadline:
            closeDeadline(card, outcome: "done")
        case .question:
            return
        case .alert:
            if let key = card.key { model.markNoticeRead(key) }
        case .all:
            break
        }
    }
    func setDrawerState(open: Bool, chatExpanded: Bool) {
        guard drawerOpen != open || drawerChatExpanded != chatExpanded else{return}
        let wasVisible=drawerVisible
        drawerOpen=open;drawerChatExpanded=chatExpanded
        if drawerVisible && !wasVisible { closeFailed=false;requestDeadlines() }
        notifyChange()
    }
    func pollDeadlines() {
        pollDeadlineCloses()
        guard drawerVisible else{return}
        if deadlineRequestedAt.map({clock().timeIntervalSince($0)>=300}) ?? true {requestDeadlines()}
    }
    /// `force` is the confirmation read after a close: it is asked even while the drawer is folded.
    func requestDeadlines(force:Bool=false) {
        guard drawerVisible || force else{return}
        deadlineRequestedAt=clock()
        let ref=UUID().uuidString.lowercased();listSeq+=1;deadlineRefs[ref]=listSeq
        let frame:[String:Any]=["v":1,"type":"deadlines","id":ref]
        Task { [weak self] in
            guard let self else{return}
            guard self.drawerVisible || force else {self.deadlineRefs[ref]=nil;return}
            do {if let sender=self.deadlineSender {try await sender(frame)}else{try await self.client.send(frame)}}
            catch {self.deadlineRefs[ref]=nil;self.todoDrawer.receive(["available":true,"reason":"command_failed"]);self.notifyChange()}
        }
    }
    func closeDeadline(_ card:TodoDrawerModel.Card,outcome:String) {
        guard card.kind == .deadline, let ref = card.deadlineRef, canCompleteCard(card) else { return }
        queueClose(card, action: .deadline(ref, outcome: outcome))
    }
    private func queueClose(_ card: TodoDrawerModel.Card, action: PendingClose.Action) {
        if let earlier = pendingClose { executeClose(earlier) }
        pendingClose = PendingClose(cardID: card.id, title: card.title, action: action,
                                    sendAt: clock().addingTimeInterval(Self.closeUndoSeconds))
        notifyChange()
    }
    func undoClose() {
        guard pendingClose != nil else{return}
        pendingClose=nil;notifyChange()
    }
    /// Runs on the controller's half-second tick whether or not the drawer is visible.
    func pollDeadlineCloses() {
        let now=clock()
        if let waiting = pendingClose, now >= waiting.sendAt {
            pendingClose = nil
            executeClose(waiting)
            notifyChange()
        }
        let lost=closesInFlight.filter{now>=$0.value.timeoutAt}.map(\.key)
        for card in lost {failClose(card)}

    }
    private func executeClose(_ close: PendingClose) {
        if case .deadline(let ref,let outcome)=close.action {sendClose(close.cardID,ref:ref,outcome:outcome)}
    }
    private func sendClose(_ card: String, ref: TodoDrawerModel.DeadlineRef, outcome: String) {
        let id=UUID().uuidString.lowercased()
        closesInFlight[card]=InFlightClose(id:id,employee:ref.employee,timeoutAt:clock().addingTimeInterval(Self.closeResponseSeconds))
        let frame:[String:Any]=["v":1,"type":"deadline_close","id":id,"employee":ref.employee,"deadline":ref.id,"outcome":outcome]
        Task { [weak self] in
            guard let self else{return}
            do {if let sender=self.deadlineSender {try await sender(frame)}else{try await self.client.send(frame)}}
            catch {if self.closesInFlight[card]?.id==id {self.failClose(card)}}
        }
    }
    private func failClose(_ card:String) {
        guard closesInFlight.removeValue(forKey:card) != nil else{return}
        closeFailed=true;notifyChange()
    }
    private func card(forCloseRef ref:String)->String? {closesInFlight.first{$0.value.id==ref}?.key}
    private func receiveClose(_ frame:[String:Any]) {
        guard let ref=frame["ref"] as? String,let card=card(forCloseRef:ref),let sent=closesInFlight[card] else{return}
        guard frame["type"] as? String=="deadline_close_status",frame["ok"] as? Bool==true else{failClose(card);return}
        closesInFlight[card]=nil;closeFailed=false
        // The confirming list is the next one asked: nothing asked earlier may release this card.
        closesConfirming[card]=(listSeq+1,sent.employee)
        requestDeadlines(force:true)
        notifyChange()
    }
    private func receiveDeadlineList(_ frame:[String:Any],number:Int) {
        guard number>lastAppliedSeq else{return}   // an older answer arriving late never overrides a newer one
        lastAppliedSeq=number
        todoDrawer.receive(frame)
        guard frame["type"] as? String != "error",frame["available"] as? Bool==true,frame["reason"]==nil else{return}
        let failed=Set(frame["failed"] as? [String] ?? [])
        for (card,wait) in closesConfirming where wait.seq<=number && !failed.contains(wait.employee) {closesConfirming[card]=nil}
    }
    /// App shutdown: a close still waiting for its five seconds is dropped, never sent.
    func stop() {
        resetCloses()
        timer?.invalidate();timer=nil
        if client.store.historyMode { historyLoading.stop() }
    }
    private func resetCloses() {
        pendingClose=nil;closesInFlight=[:];closesConfirming=[:];closeFailed=false
    }
    let client: GateClient
    let model: ConversationModel
    lazy var historyLoading: HistoryCoordinator = {
        let loader = HistoryCoordinator(client:client,model:model)
        loader.onChange = { [weak self] in self?.notifyChange() }
        loader.pendingReceipts = { [weak self] in
            guard let self else { return [] }
            return self.pending.filter{$0.value.workspace == self.replicaAddress}.map{($0.key,$0.value.key.employee)}
        }
        loader.onReceipts = { [weak self] rows in self?.acceptHistoryReceipts(rows) }
        return loader
    }()
    private func acceptHistoryReceipts(_ rows: [[String:Any]]) {
        for row in rows {
            guard let id = row["client_msg_id"] as? String, let entry = pending[id], entry.workspace == replicaAddress else { continue }
            if row["status"] as? String == "accepted" || row["status"] as? String == "deleted" {
                pending[id] = nil; reconnectPending.remove(id)
                if newPostIDs.remove(id) != nil, entry.revision == composeRevision { followup = entry.key }
                if row["status"] as? String == "accepted" { model.markThreadRead(entry.key) }
                if !entry.draft.attachments.isEmpty { Task { await files.keepSent(entry.draft.attachments,date:entry.at) } }
            }
            // not_found is an ambiguous send outcome. Keep pending; never resend or fail it automatically.
        }
        notifyChange()
    }
    let files: GateHTTP
    var calendarEvents: [CalendarEntry] = [] { didSet {
        if oldValue != calendarEvents {
            calendarValues=[:];calendarOrder=[]
        }
        notifyChange()
    } }
    private struct CalendarInput:Equatable {
        var text:String, timestamp:String, role:String
        var pending:Bool
        var calendar:Calendar
    }
    private struct CalendarValue {let input:CalendarInput;let result:[BubbleReveal.Action]}
    private static let calendarCapacity=2048
    private var calendarValues:[String:CalendarValue]=[:]
    private var calendarOrder:[String]=[]
    #if HEJO_PERF_TESTING
    var smoothCalendarKeys:Set<String> {Set(calendarValues.keys)}
    var smoothCalendarCapacity:Int {Self.calendarCapacity}
    /// Exercise the real optimistic projection and acknowledgement path without a socket/send.
    func smoothStagePending(_ key:ConversationKey,text:String)->String {
        let id=UUID().uuidString.lowercased()
        pending[id]=PendingSend(key:key,draft:ConversationDraft(text:text),bubble:false,workspace:replicaAddress,shown:model.selectionIdentity,newPost:false,at:clock(),revision:composeRevision,place:key)
        notifyChange();return id
    }
    #endif
    func calendarActions(for message: ConversationMessage) -> [BubbleReveal.Action] {
        let input=CalendarInput(text:message.text,timestamp:message.timestamp,role:message.role,pending:message.pending,calendar:.current)
        if let cached=calendarValues[message.id],input==cached.input {return cached.result}
        #if HEJO_PERF_TESTING
        HejoSmoothProbe.calendars[message.id,default:0]+=1
        #endif
        let result:[BubbleReveal.Action]
        if message.role == "owner" || message.pending || calendarEvents.isEmpty {
            result = []
        } else {
            // Cards only show the calendar action. Link discovery belongs to the notification bubble.
            let events = CalendarMatch.related(to: message.text, at: ThreadTools.date(message.timestamp),
                                               events: calendarEvents, calendar: input.calendar)
            result = events.isEmpty ? [] : [.calendar(events)]
        }
        if calendarValues[message.id]==nil {
            if calendarOrder.count>=Self.calendarCapacity {calendarValues[calendarOrder.removeFirst()]=nil}
            calendarOrder.append(message.id)
        }
        calendarValues[message.id]=CalendarValue(input:input,result:result)
        return result
    }
    lazy var pictures: PictureCache = { let cache=PictureCache(http:files);cache.onChange={ [weak self] in self?.notifyChange() };return cache }()
    func avatar(_ employee:String) -> ProfileAvatar {
        let person=model.person(matching:employee)
        return ProfileAvatar(color:PictureCodec.color(name:person?.name ?? employee,hex:person?.color),image:pictures.image(person?.avatar))
    }
    func ownerAvatar() -> ProfileAvatar {
        ProfileAvatar(color:PictureCodec.color(name:model.ownerName,hex:nil),image:pictures.image(model.owner?.avatar))
    }
    private var profileConnection: (String, Int, String?) {
        (client.store.settings.address, client.connectionEpoch, client.bearer)
    }
    func setOwnerName(_ input: String) async -> String? {
        let connection = profileConnection
        let revision = model.ownerRevision
        do {
            let name = try OwnerProfile.normalized(input)
            guard client.isConnected else { throw GateFailure.notConnected }
            let profile = try await files.setOwnerName(name)
            guard connection == profileConnection && client.isConnected else { throw GateFailure.notConnected }
            // A later roster wins even when an older HTTP response is still in flight.
            if revision == model.ownerRevision { model.setOwner(profile) }
            return nil
        } catch OwnerProfileFailure.invalidName {
            return "이름은 줄바꿈이나 제어 문자 없이 20자까지 쓸 수 있어요."
        } catch FileTransferFailure.unauthorized {
            return "출입증을 확인하지 못했어요. 다시 연결해 주세요."
        } catch OwnerProfileFailure.unsupported {
            return Self.gateTooOld
        } catch {
            return "이름을 저장하지 못했어요. 연결을 확인해 주세요."
        }
    }
    func palette(_ employee:String,dark:Bool)->CharacterPalette {
        let colors=model.employees.sorted{$0.name==$1.name ? $0.id<$1.id:$0.name<$1.name}.compactMap { person -> (id:String,color:NSColor)? in
            guard let hex=person.color,let color=MessageFormat.color(hex) else{return nil};return (person.id,color)
        }
        return CharacterPalette.make(hue:CharacterPalette.hues(colors:colors)[employee],dark:dark)
    }
    var pictureSender: ((String,String,Data?) async throws -> String?)?
    static let gateTooOld = "서버의 hejo 문이 아직 이 기능을 몰라요. 서버 문을 갱신해 주세요."
    /// Lets the owner crop a chosen image file. nil: cancelled, or the failure was already shown.
    func croppedPicture(from url:URL,onFailure:((String)->Void)?=nil) async -> Data? {
        let connection = profileConnection
        do { return try await PictureCropDialog.choose(url:url) }
        catch { show(Self.pictureProblem(error),connection:connection,onFailure:onFailure);return nil }
    }
    /// `png` is the final 256×256 picture; nil deletes the picture.
    func changePicture(kind:String,id:String,png data:Data?,onFailure:((String)->Void)?=nil) async -> String? {
        let connection = profileConnection
        let revision = model.ownerRevision
        do {
            guard kind != "owner" || client.isConnected else { throw FileTransferFailure.changed }
            let response: GateHTTP.PictureResponse
            if let pictureSender {
                response = .init(picture:try await pictureSender(kind,id,data),owner:nil)
            } else {
                response = try await files.writePicture(kind:kind,id:id,data:data)
            }
            guard connection == profileConnection, kind != "owner" || client.isConnected else { throw FileTransferFailure.changed }
            if kind == "owner", let owner = response.owner, revision == model.ownerRevision { model.setOwner(owner) }
            return response.picture
        } catch {
            show(Self.pictureProblem(error),connection:connection,onFailure:onFailure)
            return nil
        }
    }
    private static func pictureProblem(_ error:Error)->String {
        switch error {
        case FileTransferFailure.invalidFile: return "이미지 파일만 쓸 수 있어요"
        case FileTransferFailure.tooLarge: return "사진은 512 KiB까지 쓸 수 있어요"
        case FileTransferFailure.unauthorized: return "출입증을 확인하지 못했어요. 다시 연결해 주세요."
        case OwnerProfileFailure.unsupported: return gateTooOld
        default: return "사진을 바꾸지 못했어요. 연결을 확인해 주세요."
        }
    }
    private func show(_ problem:String,connection:(String,Int,String?),onFailure:((String)->Void)?) {
        if let onFailure { onFailure(problem) }
        else if connection == profileConnection { notice=problem }
    }
    private var makingRoom=false
    private var reopeningRoom:String?
    func sendFields(_ key:ConversationKey,recipient:String?=nil)->[String:Any] {
        if let room=model.groups[key.employee] {var fields:[String:Any]=["employee":recipient ?? room.lead ?? room.members.first ?? "","room":room.id];if recipient != nil {fields["targeted"]=true};return fields}
        return ["employee":key.employee]
    }
    func roomCommand(_ kind:String,room:Room?=nil,title:String?=nil,description:String?=nil,members:[String]?=nil,lead:String?=nil,archived:Bool?=nil) async {
        guard canSend else {notice="서버에 연결된 뒤 다시 해 주세요.";return}
        var frame:[String:Any]=["v":1,"type":kind]
        if let room {
            frame["id"]=room.id
            if client.canEditRoomMembers {
                guard let revision = room.revision else { notice="방을 다시 열고 시도해 주세요."; return }
                frame["expected_revision"] = revision
            }
        }
        if kind == "room_save" {
            frame["title"] = title ?? room?.title ?? ""
            // A gate that does not announce room_description_preserve would read a missing role as empty, so it gets
            // the role the app holds; one that does announce it keeps the saved role when the field is left out.
            if let description { frame["description"] = description }
            else if client.roomDescriptionSaveMode != .preserveOnOmission { frame["description"] = room?.description ?? "" }
            guard let selected = members ?? room?.members, let first = selected.first else {
                notice = "방에는 에이전트가 한 명 이상 있어야 해요."
                return
            }
            frame["members"] = selected
            frame["lead"] = lead ?? room?.lead ?? first
        }
        if let archived {frame["archived"]=archived}
        makingRoom = kind=="room_save" && room==nil
        if kind=="room_archive",archived==false {reopeningRoom=room?.id}
        do {try await client.send(frame)} catch {makingRoom=false;transferFailed(error)}
    }
    private(set) var drafts: [ConversationKey: ConversationDraft] = [:]
    /// The current composer's auto/new/thread place; bubbles use their real thread directly.
    var composeKey:ConversationKey?
    private var newPostPlaces=Set<ConversationKey>()
    func registerNewPlace(_ key:ConversationKey){newPostPlaces.insert(key)}
    private var draftAddress:String
    func prepareDraftAddress(){
        let address=client.store.settings.address;guard address != draftAddress else{return}
        draftBanks[draftAddress]=drafts;drafts=draftBanks[address] ?? [:];draftAddress=address;composeKey=nil
    }
    func savedDraft(_ key:ConversationKey,address:String)->ConversationDraft {
        address==draftAddress ? drafts[key] ?? ConversationDraft():draftBanks[address]?[key] ?? ConversationDraft()
    }
    private var draftBanks:[String:[ConversationKey:ConversationDraft]]=[:]
    func moveDraft(from:ConversationKey?,to:ConversationKey,carry:Bool) {
        if carry,let from,from != to,draft(for:to).isEmpty,let words=drafts.removeValue(forKey:from) {drafts[to]=words}
        composeKey=to
    }
    func folded() {if let key=composeKey ?? model.selected {drafts[key]?.picks=[]};notifyChange()}
    private var reconnectPending = Set<String>()
    private struct PendingSend {var key:ConversationKey;var draft:ConversationDraft;var bubble=false;var workspace:String;var shown:String;var newPost:Bool;var at:Date;var revision:Int;var place:ConversationKey}
    func timeline(_ key:ConversationKey)->[ConversationMessage] {
        let echoes=pending.sorted{$0.value.at<$1.value.at}.filter{$0.value.key==key && $0.value.workspace==replicaAddress}.map{id,item in
            var message=ConversationMessage(id:"pending:"+id,key:key,role:"owner",text:item.draft.text,files:item.draft.attachments.map{MessageFile(fileID:$0.absoluteString,name:$0.lastPathComponent,mime:"application/octet-stream",size:0)},buttons:[],replyState:nil,seq:Int.max,latestSeq:Int.max,timestamp:ISO8601DateFormatter().string(from:item.at),clientMessageID:id)
            message.pending=true;return message
        }
        return model.timeline(key)+echoes
    }
    func includingPending(_ threads:[ConversationThread],scope:[String])->[ConversationThread] {
        var result=threads;var seen=Set(threads.map(\.key))
        for entry in pending.values.sorted(by:{$0.at<$1.at}) where entry.workspace==replicaAddress && scope.contains(entry.key.employee) && seen.insert(entry.key).inserted {
            result.append(ConversationThread(key:entry.key,title:String(entry.draft.text.prefix(48)),preview:entry.draft.text,latestSeq:Int.max))
        }
        return result
    }
    private var pending:[String:PendingSend]=[:]
    private(set) var bubbleProblems:[ConversationKey:String]=[:]
    func draft(for key:ConversationKey)->ConversationDraft {prepareDraftAddress();return drafts[key] ?? ConversationDraft()}
    func bubblePending(_ key:ConversationKey)->Bool {pending.values.contains{$0.key==key}}
    private func failPending(_ entry:PendingSend,reason:String){
        if entry.bubble,entry.workspace != draftAddress {
            let current=draftBanks[entry.workspace]?[entry.key]?.text ?? ""
            draftBanks[entry.workspace,default:[:]][entry.key,default:ConversationDraft()].text=[entry.draft.text,current].filter{!$0.isEmpty}.joined(separator:"\n")
        } else if entry.bubble {
            let current=drafts[entry.key]?.text ?? ""
            drafts[entry.key,default:ConversationDraft()].text=[entry.draft.text,current].filter{!$0.isEmpty}.joined(separator:"\n")
            bubbleProblems[entry.key]=reason
        } else {saveFailure(entry.key,draft:entry.draft,reason:reason,workspace:entry.workspace,shown:entry.shown,newPost:entry.newPost,place:entry.place)}
    }
    /// Text-only use of the same send/pending/confirmation path. Main-composer attachments stay in their draft.
    @discardableResult func sendBubbleReply(_ key:ConversationKey) async ->Bool {
        let words=draft(for:key).text
        guard !words.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty,!bubblePending(key) else{return false}
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        guard (client.store.historyMode || !model.timeline(key).isEmpty),canSend else {bubbleProblems[key]="연결과 스레드를 확인해 주세요.";notifyChange();return false}
#else
        guard canSend else {bubbleProblems[key]="연결과 스레드를 확인해 주세요.";notifyChange();return false}
#endif
        guard words.utf8.count<=65_536 else {bubbleProblems[key]="너무 큼 · 글은 64 KiB까지 보낼 수 있어요.";notifyChange();return false}
        bubbleProblems[key]=nil;drafts[key,default:ConversationDraft()].text=""
        return await transmit(key,draft:ConversationDraft(text:words),bubble:true)
    }
    private(set) var failures:[ConversationFailedSend]=[]
    private var newPostIDs=Set<String>()
    private var composeRevision=0
    private var followup:ConversationKey?
    var notice = "" { didSet { notifyChange() } }
    var onChange: (() -> Void)?
    private var updateDepth = 0
    private var changePending = false
    private var historyChangePending = false
    var isUpdating: Bool { updateDepth > 0 }
    /// History frames can defer only their presentation. Explicit transactions and all
    /// other callers still deliver synchronously, including model/member-state effects.
    func performUpdates(deferringHistory: Bool = false, _ updates: () -> Void) {
        updateDepth += 1
        updates()
        updateDepth -= 1
        if updateDepth == 0 && (changePending || historyChangePending) {
            changePending = false
            if deferringHistory { historyChangePending = true } else { notifyChange() }
        }
    }
    func notifyChange() {
        if !calendarValues.isEmpty {
            calendarValues=calendarValues.filter { key,_ in
                key.hasPrefix("pending:") ? pending[String(key.dropFirst(8))] != nil:model.messages[key] != nil
            }
            calendarOrder.removeAll{calendarValues[$0]==nil}
        }
        if paused && client.store.historyMode { changePending = true; return }
        if isUpdating { changePending = true } else { historyChangePending = false; onChange?() }
    }
    var onConnectionsFrame: (([String:Any])->Void)?
    var onConnectionOpinion: ((String, String, ConversationKey) -> Bool)?
    var onLocalPost: ((ConversationKey,String) -> Void)?
    var onRevealThread: ((ConversationKey, Bool) -> Void)?
    @discardableResult private func revealThread(_ key: ConversationKey, direct: Bool = false) -> Bool {
        guard !paused || !client.store.historyMode, let onRevealThread else { return false }
        onRevealThread(key, direct)
        return true
    }
    private var stoppedTargets:[ConversationKey:String]=[:]
    var stopped:Set<ConversationKey> {Set(stoppedTargets.keys)}
    private func controlRecipient(_ key:ConversationKey,working:Bool=false)->String {
        if working,let writer=model.typingPeople[key]?.keys.sorted().first {return writer}
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if !client.store.historyMode {return stoppedTargets[key] ?? model.timeline(key).last(where:{$0.role != "owner"})?.speaker ?? key.employee}
#endif
        return stoppedTargets[key] ?? model.history.summaries[key]?.activity.lastSpeaker ?? key.employee
    }
    private(set) var interruptions: [ConversationKey:Date] = [:]
    private(set) var branchClickTimes: [ConversationKey:Date] = [:]
    private final class BranchRequest {
        let parent: ConversationKey
        let epoch: Int
        let id = UUID().uuidString.lowercased()
        var frame: [String:Any] {
            ["v":1,"type":"thread_branch","id":id,"room":parent.employee,"thread":parent.thread,"client_msg_id":id]
        }
        init(parent:ConversationKey, epoch:Int) { self.parent=parent; self.epoch=epoch }
        // Public gates broadcast creation, but send an idempotent repeat only to its requester.
        var candidates: [Int:ConversationKey] = [:]
        var checking = false
        var receipts = Set<Int>()
        var repeatedCheck = false
    }
    private var branchRequest: BranchRequest?
    func cancelBranchNavigation() { branchRequest=nil }
    private(set) var deleting = Set<ConversationKey>()
    private(set) var confirmingDelete: [ConversationKey:Date] = [:]
    private var checklistSelections:[String:(ReplyChecklist,Set<String>)]=[:]
    func checklistSelection(_ message:ConversationMessage)->ReplyChecklist? {
        guard model.messages[message.id] != nil,var data=message.checklist else{return nil}
        if let stored=checklistSelections[message.id],stored.0==data {data.selected=data.items.filter{stored.1.contains($0)}}
        return data
    }
    func selectChecklist(_ message:ConversationMessage,selected:Set<String>) {
        if model.messages[message.id] != nil,let data=message.checklist {checklistSelections[message.id]=(data,selected)}
    }
    var clock:()->Date = Date.init
    func working(_ key:ConversationKey)->Bool {
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if !client.store.historyMode {return model.typing[key] != nil || model.timeline(key).contains{$0.role != "owner" && ($0.streaming || (!$0.finalized && ThreadTools.thinking($0.text)))}}
#endif
        return model.typing[key] != nil || model.history.summaries[key]?.activity.working == true
    }
    private func employeeReplied(_ key:ConversationKey,after date:Date)->Bool {
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if !client.store.historyMode {return model.timeline(key).contains{$0.role=="employee" && ThreadTools.date($0.timestamp)>date}}
#endif
        return model.history.summaries[key]?.activity.latestEmployeeTime.map{$0 > date.timeIntervalSince1970} ?? false
    }
    func canInterrupt(_ key:ConversationKey)->Bool {
        guard let writer=model.typingPeople[key]?.keys.sorted().first else{return false}
        return model.employees.first{$0.id==writer}?.queued != true
    }
    @discardableResult func openAttachmentLink(_ url: URL) -> Bool {
        guard let endpoint = try? GateClient.endpoint(client.store.settings.address), url.host == endpoint.host, url.port == endpoint.port,
              url.path.hasPrefix("/v1/files/") else { return false }
        let parts = url.pathComponents
        guard parts.count == 5 else {return false}
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if !client.store.historyMode {
            guard let message = model.messages.values.first(where: { $0.speaker == parts[3] && $0.files.contains(where: { $0.fileID == parts[4] }) }),
                  let file = message.files.first(where: { $0.fileID == parts[4] }) else { transferFailed(FileTransferFailure.unavailable); return true }
            Task { [speaker=message.speaker,date=ThreadTools.date(message.timestamp)] in await open(file, employee:speaker,date:date) }
            return true
        }
#endif
        Task {
            do {
                let metadata=try await files.attachmentMetadata(employee:parts[3],id:parts[4])
                await open(metadata.file,employee:parts[3],date:metadata.date)
            } catch {transferFailed(error);notifyChange()}
        }
        return true
    }

    func openLink(_ url:URL) {
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        guard let key=ThreadTools.destination(url),client.store.historyMode || !model.timeline(key).isEmpty else { notice="그 스레드를 불러오지 못했어요";return }
#else
        guard let key=ThreadTools.destination(url) else {notice="그 스레드를 불러오지 못했어요";return}
#endif
        if !revealThread(key, direct: true) { model.select(key) }
        if client.store.historyMode {historyLoading.open(key)}
    }
    func branch(_ key:ConversationKey) async {
        guard model.groups[key.employee]?.isEmptyArchive != true else { return }
        if let at=branchClickTimes[key],clock().timeIntervalSince(at)<6 {return}
        guard canSend else {transferFailed(GateFailure.notConnected);return}
        branchClickTimes[key]=clock()
        if branchRequest?.parent == key {notifyChange();return}
        let request=BranchRequest(parent:key,epoch:client.connectionEpoch)
        branchRequest=request
        notifyChange()
        do { try await client.send(request.frame) }
        catch { branchSendFailed(error,request:request) }
    }
    private func branchSendFailed(_ error:Error,request:BranchRequest) {
        guard branchRequest === request else {return}
        branchRequest = nil
        branchClickTimes[request.parent] = nil
        transferFailed(error)
    }
    private func openBranch(_ key:ConversationKey) {
        branchRequest=nil
        model.select(key)
        revealThread(key)
    }
    private func branchCreated(_ frame:[String:Any],key:ConversationKey,parent:String) {
        guard let request=branchRequest,canSend,request.epoch == client.connectionEpoch,
              request.parent == ConversationKey(employee:key.employee,thread:parent) else {return}
        if let id=frame["client_msg_id"] as? String {
            if id==request.id {openBranch(key)}
            return
        }
        guard !request.checking, let seq=frame["seq"] as? Int else {return}
        let first=request.candidates.isEmpty
        request.candidates[seq]=key
        if first {
            Task { await sendBranchCheck(request, repeatRequest:false) }
        }
    }
    private func sendBranchCheck(_ request:BranchRequest,repeatRequest:Bool) async {
        guard branchRequest === request, canSend, request.epoch==client.connectionEpoch else {return}
        do {
            if repeatRequest {
                try await client.send(request.frame)
                guard branchRequest === request, canSend, request.epoch==client.connectionEpoch else {return}
            }
            let ref=request.id+(repeatRequest ? "-end":"-start")
            try await client.send(["v":1,"type":"roster","id":ref])
        } catch { branchSendFailed(error,request:request) }
    }
    private func branchBoundary(_ frame:[String:Any]) {
        guard let request=branchRequest,let ref=frame["ref"] as? String,
              canSend,request.epoch==client.connectionEpoch else {return}
        // The public gate processes commands on one socket in order. Its first roster
        // reply fences off creation/errors. The second fences off the private receipt.
        if ref==request.id+"-start" {
            request.checking=true
            Task { await sendBranchCheck(request,repeatRequest:true) }
        } else if ref==request.id+"-end", request.checking {
            if request.receipts.count==1,let seq=request.receipts.first,let child=request.candidates[seq] {
                openBranch(child)
            } else if request.receipts.count>1 && !request.repeatedCheck {
                request.repeatedCheck = true
                request.receipts.removeAll()
                Task { await sendBranchCheck(request,repeatRequest:true) }
            } else {
                branchRequest=nil
            }
        }
    }
    private func branchReceipt(_ frame:[String:Any],seq:Int) {
        guard let request=branchRequest,request.checking,canSend,request.epoch==client.connectionEpoch else {return}
        // Include redacted or unrelated repeats as ambiguous evidence. Never apply them to the model.
        request.receipts.insert(seq)
        if frame["type"] as? String != "message" ||
            (frame["branch_from"] as? [String:Any])?["thread"] as? String != request.parent.thread ||
            frame["thread"] as? String != request.candidates[seq]?.thread {
            request.candidates[seq]=nil
        }
    }
    func deleteThread(_ key:ConversationKey) async {
        guard model.groups[key.employee]?.isEmptyArchive != true else { return }
        guard !deleting.contains(key) else{return}
        guard let at=confirmingDelete[key],clock().timeIntervalSince(at)<4 else {confirmingDelete=[key:clock()];notifyChange();return}
        guard canSend else {transferFailed(GateFailure.notConnected);return}
        confirmingDelete[key]=nil;deleting.insert(key);notifyChange()
        do { try await client.send(["v":1,"type":"thread_delete","id":UUID().uuidString.lowercased(),"room":key.employee,"thread":key.thread]) }
        catch {deleting.remove(key);transferFailed(error)}
    }
    @discardableResult func sendText(_ text:String,key:ConversationKey,recipient:String?=nil) async -> Bool {
        guard canSend else {transferFailed(GateFailure.notConnected);return false}
        if client.store.historyMode {
            do {try await confirmReplyTarget(key)} catch {transferFailed(error);return false}
        }
        let target=recipient ?? controlRecipient(key,working:text=="/stop")
        if let room=model.groups[key.employee],!room.members.contains(target) {transferFailed(GateFailure.notConnected);return false}
        if text != "/stop" {return await transmit(key,draft:ConversationDraft(text:text),recipient:target)}
        let id=UUID().uuidString.lowercased()
        do {try await client.send(["v":1,"type":"send","id":id,"thread":key.thread,"client_msg_id":id,"text":text].merging(sendFields(key,recipient:target)){$1})}
        catch {transferFailed(error);return false}
        notifyChange();return true
    }

    func stop(_ key:ConversationKey) async {
        guard !stopped.contains(key),canSend else{return}
        if client.store.historyMode {
            do {try await confirmReplyTarget(key)} catch {transferFailed(error);return}
        }
        stoppedTargets[key]=controlRecipient(key,working:true);if !(await sendText("/stop",key:key,recipient:stoppedTargets[key])) {stoppedTargets.removeValue(forKey:key)}
    }
    private(set) var transferFailure: IslandFailure? { didSet { notifyChange() } }
    private(set) var stateFailure: IslandFailure? { didSet { notifyChange() } }
    private var activeUploads:[ConversationKey:String]=[:]
    private(set) var uploads: [ConversationKey: IslandUpload] = [:] { didSet { notifyChange() } }
    var islandInput: IslandModel.Input {
        var input=IslandModel.Input(messages:Array(model.messages.values).map { var message=$0;if model.confirmed(message.id) {message.replyState=nil};return message },typing:model.typing,
            names:Dictionary(uniqueKeysWithValues:model.employees.map { ($0.id,$0.name) }),
            unread:model.visibleUnreadTotal,selected:model.selected,
            status:client.status,failure:transferFailure ?? stateFailure,uploads:uploads,muted:model.petMuted)
        if client.store.historyMode {
            input.historyQuestions=model.history.questions.map(IslandModel.Question.init)
            input.historyThrough=client.liveSequence
            input.historyReady=client.isConnected && model.history.context != nil && !model.history.refreshing
        }
        return input
    }
    var onOpenFile: (URL) -> Void = { NSWorkspace.shared.open($0) }
    private(set) var paused = false
    // Presentation delivery pauses, while the gate keeps its authenticated socket and durable replay cache.
    private var pausedFrames: [[String: Any]] = []
    func setPaused(_ value: Bool) {
        guard paused != value else { return }
        performUpdates {
            paused = value
            if !value { let frames = pausedFrames; pausedFrames = []; for frame in frames { receive(frame) } }
            notifyChange()
        }
    }
    private var replicaAddress: String
    private var timer: Timer?
    init(client: GateClient, downloads:URL?=nil, residentBudget:HistoryResidentBudget = HistoryResidentBudget()) throws {
        self.client = client; replicaAddress = client.store.settings.address;draftAddress=replicaAddress; model = try ConversationModel(store: client.store,residentBudget:residentBudget); files = GateHTTP(client: client,downloads:downloads)
        model.noticeClock={ [weak self] in self?.clock() ?? Date() }
        model.onChange = { [weak self] in
            guard let self else{return}
            let span = ThreeTapDiagnostics.startSpan()
            defer { ThreeTapDiagnostics.endSpan("model_change", span) }
            if self.client.replayComplete {self.model.clearArchivedPins();self.model.clearHomeChannelFlags()}
            if self.client.store.historyMode { self.historyLoading.inputsChanged() }
            self.client.discord.layoutChanged()
            self.notifyChange()
        }
        model.memberState.onFailure = { [weak self] failed in
            self?.stateFailure = failed ? IslandFailure(message: "화면 상태를 맞추지 못했어요", firstWords: "") : nil
        }
        model.memberState.deferTransportAllowed = { [weak client] in
            client?.isConnected == true && client?.historyDeferSupported == true
        }
        model.memberState.onDeferFailure = { [weak self] in
            self?.notice = "보류를 저장하지 못했어요. 이 요청에서 결정을 다시 선택할 수 있어요."
        }
        model.memberState.onUnpinned = { [weak self] count in self?.notice = "고정 자리 5개를 넘어 \(count)개의 고정을 풀었어요." }
        client.discord.onChange = { [weak self] in self?.notifyChange() }
        client.discord.layoutSource = { [weak self] in
            guard let self, self.client.replayComplete else { return nil }
            let state = self.model.memberState
            guard state.store.settings.stateAccount == nil || (state.connected && state.hasFetched) else { return nil }
            return self.model.sidebar.discordLayout(rooms: self.model.rooms, hidden: self.model.hidden)
        }
        client.onRepeatedSequence = { [weak self] frame,seq in self?.branchReceipt(frame,seq:seq) }
        client.onFrame = { [weak self] frame in self?.receive(frame) }
        if client.store.historyMode {
            model.history.readIntent = { [weak self] action,room,key in self?.historyLoading.read(action:action,room:room,key:key) }
            client.onHistoryFrame = { [weak self] frame in
                guard let self else { throw HistoryFailure.changed }
                try self.model.apply(frame)
                self.receive(frame,modelApplied:true)
                if ConversationModel.affectsHistoryAggregates(frame) { self.historyLoading.liveChanged() }
            }
        }
        client.onCleanup = { [weak self] profiles in
            guard let self else { return }
            self.cancelBranchNavigation()
            self.drafts = self.drafts.filter { !profiles.contains($0.key.employee) }
            self.pending = self.pending.filter { !profiles.contains($0.value.key.employee) }
            self.failures.removeAll { profiles.contains($0.key.employee) }
            self.followup = nil
            self.pictures.invalidate()
            self.historyLoading.stop()
            self.model.beginHistorySession(through: 0)
            self.model.resetReplica()
            self.replyRequests.removeAll()
            self.replyUpdates.removeAll()
            self.commentDrafts.removeAll()
            self.editingComments.removeAll()
            self.checklistSelections.removeAll()
            self.bubbleProblems = self.bubbleProblems.filter { !profiles.contains($0.key.employee) }
            self.refreshFileCache()
        }
        timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in
            Task { @MainActor in
                self?.pollUpdates()
            }
        }
    }
    deinit { timer?.invalidate() }
    private func refreshFileCache() {
        do {try files.refreshFileCache()}
        catch {transferFailure=IslandFailure(message:"임시 첨부 파일을 정리하지 못했어요",firstWords:"")}
    }
    /// The existing half-second tick also delivers history when arrivals stall.
    func pollUpdates() {
        refreshFileCache()
        guard !paused else{return}
        if client.store.historyMode { historyLoading.tick() }
        undoDeadlines=undoDeadlines.filter{$0.value.end.addingTimeInterval(6)>clock()}
        for request in replyRequests.values {
            if request.kind=="click", canSend, clock().timeIntervalSince(request.sentAt)>=10 {
                replyRequests[request.id]=nil
                if request.opinionKey == nil {refreshReply(request,reconnecting:true)}
                else {notice="전송을 확인하지 못했어요. 같은 의견을 다시 보낼 수 있어요."}
                replyChanged()
            } else if request.epoch != client.connectionEpoch {
                if request.opinionKey != nil {
                    replyRequests[request.id]=nil
                    notice="연결이 복구됐어요. 같은 의견을 다시 보낼 수 있어요."
                    replyChanged()
                } else {
                    refreshReply(request,reconnecting:true)
                }
            }
        }
        pollDeadlines()
        let old=(confirmingDelete.count,interruptions.count,branchClickTimes.count)
        model.expireTyping()
        let now=clock();confirmingDelete=confirmingDelete.filter{now.timeIntervalSince($0.value)<4}
        interruptions=interruptions.filter{key,at in working(key) && !employeeReplied(key,after:at)}
        branchClickTimes=branchClickTimes.filter{now.timeIntervalSince($0.value)<6}
        if !canSend {branchRequest=nil}
        if historyChangePending || old != (confirmingDelete.count,interruptions.count,branchClickTimes.count) {notifyChange()}
    }
    func receive(_ frame: [String: Any], modelApplied: Bool = false) {
        performUpdates(deferringHistory: frame["seq"] is Int && client.hasPendingHistory) { receiveFrame(frame, modelApplied:modelApplied) }
    }
    private func receiveFrame(_ frame:[String:Any], modelApplied:Bool) {
        refreshFileCache()
        let kind=frame["type"] as? String
        // Older gates close their button with durable state and never send a click_ack.
        if kind=="state",let id=frame["msg_id"] as? String,let state=frame["reply_state"] as? String,state != "asked",
           let old=replyRequests.values.first(where:{$0.question==id && $0.kind=="click" && $0.button?.role==nil}) {
            replyRequests[old.id]=nil;replyVersion+=1
        }
        if receiveReply(frame) {return}
        if kind=="deadline_close_status" || (kind=="error" && (frame["ref"] as? String).map{card(forCloseRef:$0) != nil} == true) {
            receiveClose(frame);return
        }
        if kind=="shelf_status" {shelf.receive(frame);return}
        if kind=="error",shelf.receive(frame) {return}
        if kind=="deadlines_status" || (kind=="error" && (frame["ref"] as? String).map{deadlineRefs[$0] != nil} == true) {
            guard let ref=frame["ref"] as? String,let number=deadlineRefs.removeValue(forKey:ref) else{return}
            receiveDeadlineList(frame,number:number);notifyChange();return
        }

        if ["connections_status","connection_result"].contains(frame["type"] as? String ?? "") {onConnectionsFrame?(frame);return}
        if paused && !client.store.historyMode { pausedFrames.append(frame); return }
        if ["welcome","roster"].contains(frame["type"] as? String ?? "") { pictures.invalidate() }
        if frame["type"] as? String == "welcome" { reconnectPending = Set(pending.keys) }
        if frame["type"] as? String == "sync_done", frame["more"] as? Bool == false {
            let unconfirmed = reconnectPending.intersection(pending.keys)
            reconnectPending = []
            if let id=unconfirmed.sorted().first(where:{pending[$0]?.workspace==replicaAddress}), let entry=pending[id] {
                transferFailure=IslandFailure(message:"전송 확인이 없어요. 내용을 확인하고 다시 보내 주세요.",firstWords:IslandModel.firstLine(entry.draft.text),retryKey:entry.key,isSend:true)
            }
            for id in unconfirmed {
                if let entry = pending.removeValue(forKey: id) {
                    failPending(entry, reason: "전송 확인이 없어요. 내용을 확인하고 다시 보내 주세요.")
                }
                newPostIDs.remove(id)
            }
        }
        if frame["type"] as? String == "welcome", replicaAddress != client.store.settings.address {
            replyRequests.removeAll();replyUpdates.removeAll();lastClick.removeAll();editingComments.removeAll();commentDrafts.removeAll();opinionAttempts.removeAll();commentSelections.removeAll();commentFocus=nil;undoDeadlines.removeAll();batchFailures.removeAll();branchTarget=nil
            todoDrawer.receive(["available":false]);resetCloses();prepareDraftAddress();model.resetReplica();newPostIDs=[];followup=nil;transferFailure=nil;bubbleProblems=[:];uploads=[:];activeUploads=[:];stoppedTargets=[:];interruptions=[:];deleting=[];confirmingDelete=[:];checklistSelections=[:];replicaAddress = client.store.settings.address
        }
        if kind=="welcome" {
            branchRequest=nil;branchClickTimes=[:]
            deadlineRefs=[:]
            // Requests that were waiting on the old connection are lost; their answers will never come.
            for card in Array(closesInFlight.keys) {failClose(card)}
            requestDeadlines()
        }
        let previousRooms=Set(model.groups.keys)
        do { if !modelApplied { try model.apply(frame) } } catch { notice = "대화 기록을 읽지 못했어요. 다시 연결해 주세요." }
        if frame["type"] as? String=="welcome",frame["rooms"] != nil {model.clearArchivedPins()}
        if frame["type"] as? String=="room",let data=frame["room"] as? [String:Any],let id=data["id"] as? String,let room=model.groups[id],client.replayComplete {
            if makingRoom && !previousRooms.contains(id) {makingRoom=false;model.select(employee:id)}
            if reopeningRoom==id,room.archived != true {reopeningRoom=nil;model.restore(id);model.select(employee:id);revealThread(model.selected!)}
            if room.archived==true,model.selected?.employee==id {model.selectHome()}
        }
        if frame["type"] as? String=="room_deleted",let room=frame["id"] as? String {
            drafts=drafts.filter{$0.key.employee != room};pending=pending.filter{$0.value.workspace != replicaAddress || $0.value.key.employee != room};failures.removeAll{$0.workspace==replicaAddress && $0.key.employee==room};bubbleProblems=bubbleProblems.filter{$0.key.employee != room};if followup?.employee==room {followup=nil}
        }
        if let employee=(frame["room"] ?? frame["employee"]) as? String,let thread=frame["thread"] as? String {
            let key=ConversationKey(employee:employee,thread:thread)
            if kind=="message",let parent=(frame["branch_from"] as? [String:Any])?["thread"] as? String {
                branchCreated(frame,key:key,parent:parent)
            }
            if frame["role"] as? String == "owner",frame["text"] as? String != "/stop" { stoppedTargets.removeValue(forKey:key) }
            if frame["role"] as? String == "employee" { interruptions[key]=nil }
            if frame["role"] as? String == "employee",followup==key,!ThreadTools.thinking(frame["text"] as? String ?? "") {
                followup=nil
                if (model.selected?.employee==key.employee || model.isHome && model.homeScope.contains(key.employee)),draft.isEmpty {let home=model.isHome;model.select(key,notify:false,inHome:home);revealThread(key)}
            }
            if !working(key) { interruptions[key]=nil }
        }
        if frame["scope"] as? String == "thread",let room=frame["room"] as? String,let thread=frame["thread"] as? String {
            let key=ConversationKey(employee:room,thread:thread)
            for (id, entry) in pending where entry.workspace == replicaAddress && entry.key == key {
                pending[id] = nil
            }
            bubbleProblems[key]=nil;deleting.remove(key);stoppedTargets.removeValue(forKey:key);interruptions[key]=nil
            if followup==key {followup=nil}
            checklistSelections=checklistSelections.filter{model.messages[$0.key] != nil}
        }
        if let id = frame["client_msg_id"] as? String, let entry = pending.removeValue(forKey: id) {
            if newPostIDs.remove(id) != nil,entry.revision==composeRevision {followup=entry.key}
            model.markThreadRead(entry.key)
            transferFailure=nil;notice=""
            if !entry.draft.attachments.isEmpty {Task {await files.keepSent(entry.draft.attachments,date:entry.at)}}
        }
        if kind=="roster" {branchBoundary(frame)}
        if frame["type"] as? String == "error" {
            if let request=branchRequest,let ref=frame["ref"] as? String,
               [request.id,request.id+"-start",request.id+"-end"].contains(ref) {
                branchRequest=nil;branchClickTimes[request.parent]=nil
            }
            deleting=[];makingRoom=false
            if let ref=frame["ref"] as? String {newPostIDs.remove(ref)}
            let entry=(frame["ref"] as? String).flatMap { pending.removeValue(forKey:$0) }
            let message:String
            switch frame["code"] as? String {
            case "room_deleted":message="이미 삭제한 방이에요."
            case "room_not_found":message="방을 찾지 못했어요."
            case "invalid_room":message="방 이름, 구성원 수, 대표 에이전트를 확인해 주세요."
            case "unknown_employee":message="에이전트 명부를 확인해 주세요."
            case "room_conflict":message="다른 기기에서 방을 바꿨어요. 구성원을 다시 확인해 주세요."
            case "room_writes_disabled":message="이 서버에서는 구성원을 바꿀 수 없어요."
            case "room_read_only":message="보관된 방의 대화는 읽을 수만 있어요."
            case "update_required":message=ConnectionStatus.appUpdateRequired.text
            case "journal_write_failed":message="서버에 저장하지 못했어요. 다시 시도해 주세요."
            case "unknown_file": message = "첨부를 찾지 못했어요. 파일을 다시 첨부해 주세요."
            case "too_large": message = "너무 큼 · 글이나 첨부 크기를 줄여 주세요."
            case "button_expired": message = "만료된 버튼이에요. 새 답장을 확인해 주세요."
            default: message = "요청을 처리하지 못했어요. 다시 시도해 주세요."
            }
            let repair=["unknown_file","too_large","button_expired"].contains(frame["code"] as? String ?? "")
            transferFailure=IslandFailure(message:message,firstWords:entry.map { IslandModel.firstLine($0.draft.text) } ?? "",retryKey:repair ? nil : entry?.key,isSend:entry != nil)
            if let entry {
                failPending(entry, reason: message)
            }
        }
        notifyChange()
    }
    var draft: ConversationDraft {prepareDraftAddress();return (composeKey ?? model.selected).flatMap { drafts[$0] } ?? ConversationDraft() }
    var canSend: Bool { client.isConnected && client.replayComplete }
    var sending: Bool { pending.values.contains { $0.workspace == replicaAddress } }
    func setText(_ text: String, for destination: ConversationKey? = nil) {prepareDraftAddress();if let key = destination ?? composeKey ?? model.selected { drafts[key, default: ConversationDraft()].text = text } }
    func mention(_ employee:String) {
        guard let key=composeKey ?? model.selected else{return}
        let name=model.name(employee)
        drafts[key,default:ConversationDraft()].text=WorkspaceMention.toggle(draft.text,name:name)
        if drafts[key]!.picks.contains(employee) {drafts[key]!.picks.remove(employee)} else {drafts[key]!.picks.insert(employee)}
        notifyChange()
    }
    func pickHome(_ employee:String) {
        guard model.homeRecipients.members.contains(where:{$0.id==employee}) else{return}
        cancelFollowup()
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if let key=model.selected,client.store.historyMode ? !newPostPlaces.contains(key) && key.employee != HomeRoom.id : !model.timeline(key).isEmpty {model.selectHome()}
#else
        if let key=model.selected,!newPostPlaces.contains(key),key.employee != HomeRoom.id {model.selectHome()}
#endif
        guard let key=composeKey ?? model.selected else{return}
        let selected=drafts[key]?.picks.contains(employee)==true
        drafts[key,default:ConversationDraft()].picks=selected ? []:[employee]
        notifyChange()
    }
    func cancelFollowup() {composeRevision+=1;followup=nil;cancelBranchNavigation()}
    private func saveFailure(_ key:ConversationKey,draft:ConversationDraft,reason:String,workspace:String?=nil,shown:String?=nil,newPost:Bool,place draftPlace:ConversationKey?=nil) {
        let address=workspace ?? replicaAddress,place=shown ?? model.selectionIdentity,destinationPlace=draftPlace
        failures.append(.init(key:key,draft:draft,newPost:newPost,reason:reason,workspace:address,shown:place,place:destinationPlace))
        if address==replicaAddress {notice=reason+" · 보내지 못한 글은 "+(place==model.selectionIdentity ? "입력창 위":"보낸 방의 입력창 위")+" ‘되살리기’로 다시 쓸 수 있어요."}
    }
    var currentFailures:[ConversationFailedSend] {failures.filter{$0.workspace==replicaAddress}}
    var shownFailures:[ConversationFailedSend] {currentFailures.filter{$0.shown==model.selectionIdentity}}
    var elsewhereFailures:[ConversationFailedSend] {currentFailures.filter{$0.shown != model.selectionIdentity}}
    var onRestoreDraft:((ConversationKey,Bool,Bool)->Void)?
    var onShowFailure:((ConversationFailedSend)->Void)?

    func discardFailure(_ id:UUID) {
        guard failures.contains(where:{$0.id==id}) else{return}
        failures.removeAll{$0.id==id};if failures.isEmpty {transferFailure=nil};notice="";notifyChange()
    }
    func restoreFailure(_ id:UUID) {
        guard let failure=failures.first(where:{$0.id==id}) else{return}
        guard failure.workspace==replicaAddress else{return}
        if failure.shown != model.selectionIdentity {onShowFailure?(failure);return}
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        if !client.store.historyMode && !failure.newPost && model.timeline(failure.key).isEmpty {notice="그 스레드를 아직 불러오지 못했어요. 잠시 뒤 다시 눌러 주세요.";return}
        let available = (!client.store.historyMode && !model.timeline(failure.key).isEmpty) || model.rooms.contains(where:{$0.id==failure.key.employee})
#else
        let available = model.rooms.contains(where:{$0.id==failure.key.employee})
#endif
        if available {
            let inHome=failure.shown==HomeRoom.id
            let key=failure.newPost ? failure.place ?? failure.key:failure.key
            moveDraft(from:composeKey,to:key,carry:model.selected==failure.key)
            let current=drafts[key] ?? ConversationDraft()
            var files=failure.draft.attachments
            for file in current.attachments where !files.contains(file) {files.append(file)}
            guard files.count<=10 else {notice="첨부가 10개를 넘어 되살리지 못했어요. 지금 첨부를 줄인 뒤 다시 눌러 주세요.";return}
            drafts[key]=ConversationDraft(text:[failure.draft.text,current.text].filter{!$0.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty}.joined(separator:"\n"),attachments:files,picks:current.picks.isEmpty ? failure.draft.picks:current.picks)
            failures.removeAll{$0.id==id};model.select(key,notify:false,inHome:inHome)
            onRestoreDraft?(key,failure.newPost,inHome)
            if onRestoreDraft==nil && !failure.newPost {revealThread(key)}
            notice="";transferFailure=nil;notifyChange()
        }
    }

    func retrySaved(_ key:ConversationKey) async {
        if drafts[key]?.isEmpty != false,let item=failures.first(where:{$0.key==key}) {
            restoreFailure(item.id)
            guard !failures.contains(where:{$0.id==item.id}) else{return}
            if item.newPost {await sendCurrent();return}
        }
        await sendCurrent(for:key)
    }
    func addAttachments(_ urls: [URL]) {
        guard let key = composeKey ?? model.selected else { return }
        let existing = drafts[key]?.attachments ?? []
        let result = ClipboardAttachments.validate(urls.filter { !existing.contains($0) }, available: max(0,10-existing.count))
        drafts[key, default: ConversationDraft()].attachments += result.files
        if let message = result.notice { notice = message }; notifyChange()
    }
    func removeAttachment(_ url: URL) { if let key = composeKey ?? model.selected { drafts[key]?.attachments.removeAll { $0 == url }; notifyChange() } }
    func sendCurrent(for destination:ConversationKey?=nil,homeNew:Bool=false,draftFrom:ConversationKey?=nil) async {
        guard let key=destination ?? model.selected else{return}
        guard model.groups[key.employee]?.isEmptyArchive != true else { return }
        let source=draftFrom ?? (destination==nil ? composeKey:nil) ?? key
        let draft=drafts[source] ?? ConversationDraft()
        if let branch=branchTarget,branch.key==key {
            guard draft.attachments.isEmpty else {notice="갈래 의견에는 첨부를 보낼 수 없어요.";return}
            let comment=MessageButton(id:"std:comment",label:"의견",kind:"reply",style:"secondary",role:"comment")
            await click(comment,messageID:branch.id,key:key,buttons:[],text:draft.text)
            return
        }
        let home=key.employee==HomeRoom.id || homeNew
        let channel=home ? model.homeChannel:nil,picked=draft.picks.first
        var outgoing=draft,target=key
        if channel != nil {outgoing.text=model.home.channelPost(draft.text,picked:picked)}
        guard !outgoing.text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty || !outgoing.attachments.isEmpty else{return}
        if home {
            let employee:String
            if let channel {employee=channel.id}
            else {switch model.home.destination(text:outgoing.text,picked:picked) {
                case .refused(let reason):notice=reason;notifyChange();return
                case .employee(let id):employee=id
            }}
            target=ConversationKey(employee:employee,thread:UUID().uuidString.lowercased())
        } else if key==source,newPostPlaces.contains(source) {target=ConversationKey(employee:key.employee,thread:UUID().uuidString.lowercased())}
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        let newPost = client.store.historyMode ? target != key : model.timeline(target).isEmpty
#else
        let newPost = target != key
#endif
        guard canSend else {
            let reason=transferMessage(GateFailure.notConnected)
            transferFailure=IslandFailure(message:reason,firstWords:IslandModel.firstLine(outgoing.text),retryKey:target,isSend:true)
            saveFailure(target,draft:outgoing,reason:reason,newPost:newPost,place:source);drafts[source]=ConversationDraft();notifyChange();return
        }
        guard outgoing.text.utf8.count<=65_536 else {
            let reason="너무 큼 · 글은 64 KiB까지 보낼 수 있어요."
            transferFailure=IslandFailure(message:reason,firstWords:IslandModel.firstLine(outgoing.text),isSend:true)
            saveFailure(target,draft:outgoing,reason:reason,newPost:newPost,place:source);drafts[source]=ConversationDraft();notifyChange();return
        }
        drafts[source]=ConversationDraft()
        _=await transmit(target,draft:outgoing,place:source,newPost:newPost)
    }
    /// Existing-thread intent is independent of resident bodies. This bounded query
    /// authenticates the destination without adding its body to the display cache.
    private func confirmReplyTarget(_ key:ConversationKey) async throws {
        guard canSend,let context=model.history.context,let session=client.historySession else {throw GateFailure.notConnected}
        let epoch=client.connectionEpoch,through=client.liveSequence
        let page=try await client.history.query(context:context,kind:"resolve",scope:key.employee,
            fields:["target":["room":key.employee,"thread":key.thread],"limit":1])
        guard canSend,client.historySession==session,client.connectionEpoch==epoch,
              model.history.context==context,client.liveSequence==through,
              HistoryHTTP.integer(page["through"])==through else {throw HistoryFailure.changed}
        guard let root=page["root"] as? [String:Any] else {throw HistoryFailure.invalidResponse}
        let summary=try JSONDecoder().decode(HistoryThreadSummary.self,from:JSONSerialization.data(withJSONObject:root))
        guard summary.conversationKey==key,summary.revision>(model.history.deletedThreads[key] ?? 0) else {throw HistoryFailure.changed}
        model.history.summaries[key]=summary
    }
    private func transmit(_ key:ConversationKey,draft:ConversationDraft,bubble:Bool=false,place:ConversationKey?=nil,recipient:String?=nil,newPost:Bool=false) async ->Bool {
        guard model.groups[key.employee]?.isEmptyArchive != true else { return false }
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
        let newPost = client.store.historyMode ? newPost : model.timeline(key).isEmpty
#endif
        let id = UUID().uuidString.lowercased()
        let address = client.store.settings.address, epoch = client.connectionEpoch
        if newPost && !client.store.historyMode {composeRevision+=1;followup=nil;newPostIDs.insert(id)}
        let attempt=PendingSend(key:key,draft:draft,bubble:bubble,workspace:replicaAddress,shown:model.selectionIdentity,newPost:newPost,at:clock(),revision:composeRevision,place:place ?? key)
        performUpdates {
            pending[id] = attempt
            if newPost && client.store.historyMode && !bubble { onLocalPost?(key,id) }
            notice = ""
        }
        if !draft.attachments.isEmpty {activeUploads[key]=id;uploads[key]=IslandUpload(completed:0,total:draft.attachments.count) }
        defer {if activeUploads[key]==id,address==replicaAddress {uploads[key]=nil;activeUploads[key]=nil}}
        var sendStarted = false
        do {
            if client.store.historyMode && !newPost {
                try await historyLoading.prepareReply(key,pendingID:id)
                try await confirmReplyTarget(key)
            }
            let destination=sendFields(key,recipient:recipient ?? (bubble ? controlRecipient(key,working:true):nil))
            var uploaded: [MessageFile] = []
            let sizes=try GateHTTP.prepareUploads(draft.attachments)
            for (index,url) in draft.attachments.enumerated() {
                uploaded.append(try await files.upload(url, employee: destination["employee"] as! String,expectedSize:sizes[index]))
                guard address==client.store.settings.address,epoch==client.connectionEpoch,canSend else{throw GateFailure.notConnected}
                if activeUploads[key]==id {uploads[key]=IslandUpload(completed:uploaded.count,total:draft.attachments.count)}
            }
            guard address == client.store.settings.address, epoch == client.connectionEpoch, canSend else { throw GateFailure.notConnected }
            if client.store.historyMode && !newPost && !draft.attachments.isEmpty {try await confirmReplyTarget(key)}
            sendStarted = true
            try await client.send(["v":1, "type":"send", "id":id, "thread":key.thread,
                                   "text":draft.text.trimmingCharacters(in:.whitespacesAndNewlines), "client_msg_id":id, "files":uploaded.map(\.fileID)].merging(destination){$1})
#if HEJO_LEGACY_REFERENCE || HEJO_HISTORY_BASELINE || HEJO_THREE_TAP_DIAGNOSTIC
            if !client.store.historyMode { model.markThreadRead(key) }
#endif
            stoppedTargets.removeValue(forKey:key);if canInterrupt(key) {interruptions[key]=clock()}
        } catch {
            if client.store.historyMode && sendStarted && !(error is GateFailure) {
                // A write error after starting the WebSocket send cannot prove non-delivery.
                // Retain the same client message ID until receipt lookup resolves it.
                notice = "전송 결과를 확인하고 있어요."
                historyLoading.liveChanged(); notifyChange(); return true
            }
            pending[id] = nil;newPostIDs.remove(id)
            let reason=transferMessage(error)
            failPending(attempt,reason:reason)
            if attempt.workspace==replicaAddress {transferFailure=IslandFailure(message:reason,firstWords:IslandModel.firstLine(draft.text),retryKey:key,isSend:true)}
            notifyChange();return false
        }
        notifyChange();return true
    }
    struct ReplyRequest {
        let id: String, question: String, key: ConversationKey, kind: String
        let button: MessageButton?, answerID: String?, epoch: Int
        let text: String?, sentAt:Date, batch:Bool, opinionKey:String?
    }
    private(set) var batchFailures=[String:String]()
    func clearBatchFailures() {batchFailures.removeAll()}
    private(set) var replyRequests: [String:ReplyRequest] = [:]
    struct ReplyUpdate { let answer: QuestionAnswer?; let through: Int }
    private var replyUpdates: [String:ReplyUpdate] = [:]
    private struct UndoWindow {let end:Date, seconds:TimeInterval, epoch:Int}
    private var undoDeadlines=[String:UndoWindow]()
    func undoEnd(_ answer:QuestionAnswer)->Date {
        if let window=undoDeadlines[answer.answerID], window.epoch==client.connectionEpoch {return window.end}
        guard let until=answer.undoUntil else{return .distantPast}
        return model.date(until).addingTimeInterval(-client.history.gateClockOffset)
    }
    func undoDuration(_ answer:QuestionAnswer)->TimeInterval {
        if let seconds=undoDeadlines[answer.answerID]?.seconds {return max(1,seconds)}
        if let until=answer.undoUntil, let at=answer.at {
            return max(1,model.date(until).timeIntervalSince(model.date(at)))
        }
        return 5 // Legacy history without the answer timestamp.
    }
    private var resolvingReplies = Set<String>()
    var branchTarget: (key:ConversationKey,id:String,title:String)?
    var commentDrafts = [String:String](), editingComments = [String:MessageButton]()
    private struct OpinionAttempt {
        let buttonID: String, text: String, key: String
    }
    private var opinionAttempts = [String:OpinionAttempt]()
    var commentSelections = [String:NSRange]()
    var commentFocus: (question:String, drawer:Bool)?
    func isEditingOpinion(_ question:String, drawer:Bool) -> Bool {
        commentFocus?.question == question && commentFocus?.drawer == drawer
    }
    func awaitingOpinion(_ question:String) -> Bool {
        opinionAttempts[question] != nil
    }
    func clearOpinion(_ question:String) {
        editingComments[question]=nil;commentDrafts[question]=nil;commentSelections[question]=nil
        opinionAttempts[question]=nil
        if commentFocus?.question==question {commentFocus=nil}
    }
    var lastClick=[String:String]()
    var replyVersion = 0
    func replyChanged() { replyVersion += 1; notifyChange() }
    func currentAnswer(_ id:String, history:QuestionAnswer?, revision:Int) -> QuestionAnswer? {
        if let update=replyUpdates[id], update.through >= revision { return update.answer }
        return history
    }
    func selectBranch(_ row:QuestionRow,key:ConversationKey) {
        branchTarget=(key,row.messageID,String((row.text.components(separatedBy:.newlines).first ?? "").prefix(30)))
        if !revealThread(key,direct:true) {model.select(key)}
        replyChanged()
    }
    func clearBranch() {branchTarget=nil;replyChanged()}
    func click(_ button: MessageButton, messageID:String,key:ConversationKey,buttons:[MessageButton],text:String?=nil,batch:Bool=false) async {
        guard buttons.contains(button) || (button.id=="std:comment" && text != nil) else { return }
        if button.deferOnly {
            do { try model.memberState.set(["defer:" + messageID: "1"]) }
            catch { model.memberState.onDeferFailure?() }
            return
        }
        if button.id == "std:confirm", !client.historyDeferSupported, model.memberState.hasFetched,
           let message = model.messages[messageID] {
            model.confirm(message)
            return
        }
        if button.acceptsComment && text==nil {
            if !revealThread(key,direct:true) {model.select(key)}
            editingComments[messageID]=button;commentFocus=(messageID,false);replyChanged();return
        }
        if button.acceptsComment, let text, buttons.contains(where: \.deferOnly),
           ["이에이전트에게도구를연결해줘", "이직원에게도구를연결해줘"].contains(text.filter({ !$0.isWhitespace })) {
            guard canSend, let message = model.messages[messageID], message.key == key,
                  message.role == "employee", message.buttons.contains(button),
                  message.buttons.contains(where: \.deferOnly),
                  currentAnswer(messageID, history:message.answer, revision:message.latestSeq) == nil,
                  model.employees.contains(where: { $0.id == message.speaker }) else {
                notice = "이 요청을 다시 열어 에이전트와 결정 상태를 확인해 주세요."
                return
            }
            commentDrafts[messageID] = text
            if onConnectionOpinion?(message.speaker, messageID, key) != true {
                notice = "열려 있는 연결 작업을 마친 뒤 다시 연결해 주세요."
            }
            return
        }
        await requestReply("click",question:messageID,key:key,button:button,text:text,batch:batch)
    }
    func resumeConnectionDecision(_ id: String, key: ConversationKey, notice: String) {
        self.notice = notice
        if let message = model.messages[id], message.key != key { return }
        if !revealThread(key,direct:true) { model.select(key) }
        replyChanged()
    }
    func requestReply(_ kind:String,question:String,key:ConversationKey,button:MessageButton?=nil,text:String?=nil,answerID:String?=nil,batch:Bool=false) async {
        batchFailures[question]=nil
        guard canSend else {
            if batch {batchFailures[question]="연결이 복구된 뒤 다시 보내 주세요.";replyChanged()}
            else {notice="연결이 복구된 뒤 다시 보내 주세요."}
            return
        }
        guard !replyRequests.values.contains(where:{$0.question==question}) else {return}
        let id=UUID().uuidString.lowercased()
        var frame:[String:Any]=["v":1,"id":id,"type":kind]
        if let button {frame["msg_id"]=question;frame["button_id"]=button.id}
        var opinionKey: String?
        if let text,kind=="click" {
            guard !text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty,text.unicodeScalars.count<=4000 else {notice="의견은 1~4000자로 입력해 주세요.";return}
            frame["text"]=text
            if let button,button.acceptsComment {
                if client.questionOpinionSupported {
                    let key: String
                    if let previous=opinionAttempts[question],previous.text==text,previous.buttonID==button.id {
                        key=previous.key
                    } else {
                        key=id
                    }
                    opinionAttempts[question]=OpinionAttempt(buttonID:button.id,text:text,key:key)
                    opinionKey=key;frame["client_msg_id"]=key
                } else if awaitingOpinion(question) {
                    notice="같은 의견을 안전하게 다시 보내려면 문의 연결을 확인해 주세요."
                    replyChanged();return
                }
            }
        }
        if let answerID {frame["answer_id"]=answerID}
        replyRequests[id]=ReplyRequest(id:id,question:question,key:key,kind:kind,button:button,answerID:answerID,epoch:client.connectionEpoch,text:text,sentAt:clock(),batch:batch,opinionKey:opinionKey)
        replyChanged()
        do { try await client.send(frame) }
        catch {
            // A socket error leaves the outcome unknown. Keep the opinion key for the next attempt.
            if opinionKey != nil,replyRequests.removeValue(forKey:id) != nil {
                notice="전송을 확인하지 못했어요. 같은 의견을 다시 보낼 수 있어요."
            }
            replyChanged()
        }
    }
    private func receiveReply(_ frame:[String:Any]) -> Bool {
        let type=frame["type"] as? String
        let request:ReplyRequest?
        switch type {
        case "error": request=(frame["ref"] as? String).flatMap{replyRequests[$0]}
        case "click_ack":
            if let id=frame["id"] as? String,let matched=replyRequests[id] {
                request=matched
            } else {
                request=replyRequests.values.first{$0.opinionKey==nil && $0.question==frame["msg_id"] as? String
                    && ($0.button?.id==frame["button_id"] as? String || $0.kind=="redeliver" && $0.answerID==frame["answer_id"] as? String)}
            }
        case "retract_ack": request=replyRequests.values.first{$0.kind=="retract" && $0.answerID==frame["answer_id"] as? String}
        default: return false
        }
        guard let r=request else{return false}
        replyRequests[r.id]=nil
        let revision=client.store.historyMode ? client.liveSequence:client.store.settings.applied
        if type=="error" {
            if r.kind=="retract" {notice="지금은 취소할 수 없어요"}
            else {
                let reason:String
                switch frame["code"] as? String {
                case "button_expired": reason="이미 처리된 질문이에요."
                case "already_sent": reason="이미 전달한 답이에요."
                case "invalid_text": reason="의견은 1~4000자로 입력해 주세요."
                case "client_msg_id_conflict": reason="이 의견의 전송 내용을 확인해 주세요."
                case "delivery_failed": reason="의견은 저장됐지만 에이전트에게 전달되지 않았어요."
                case "delivery_unconfirmed": reason="의견은 저장됐어요. 에이전트에게 갔는지 확인하지 못했어요."
                default: reason="답을 보내지 못했어요."
                }
                if r.batch {batchFailures[r.question]=reason} else {notice=reason}
            }
            if r.kind != "retract" { refreshReply(r) }
        } else if type=="retract_ack" {
            if replyUpdates[r.question]?.answer?.answerID==r.answerID || replyUpdates[r.question]==nil {
                replyUpdates[r.question]=ReplyUpdate(answer:nil,through:revision)
            }
            if lastClick[r.question]==r.answerID {lastClick[r.question]=nil}
            notice="취소했어요 · 에이전트가 이미 처리했다면 되돌려지지 않아요"
            refreshReply(r)
        } else if let answerID=frame["answer_id"] as? String {
            if r.kind=="click" {lastClick[r.question]=answerID}
            if r.kind=="click",let seconds=frame["undo_seconds"] as? Int {undoDeadlines[answerID]=UndoWindow(end:clock().addingTimeInterval(TimeInterval(seconds)),seconds:TimeInterval(seconds),epoch:client.connectionEpoch)}
            let existing=currentAnswer(r.question,history:model.messages[r.question]?.answer,revision:revision)
            let recoveredOpinion=r.kind=="redeliver" && r.answerID==answerID && r.text != nil
            let role=recoveredOpinion ? "comment":r.button?.role ?? existing?.role ?? "other"
            let label=r.button?.label ?? existing?.label ?? (recoveredOpinion ? "의견":nil)
            let result=existing?.answerID==answerID ? existing?.result:label
            let answer=QuestionAnswer(answerID:answerID,label:label,role:role,result:result,text:r.text,at:nil,undoUntil:frame["undo_until"] as? String,delivery:"sent")
            replyUpdates[r.question]=ReplyUpdate(answer:answer,through:revision)
            if recoveredOpinion {
                lastClick[r.question]=answerID
                notice=""
            }
            let draft=commentDrafts[r.question]
            if draft==nil || draft==r.text {clearOpinion(r.question)}
            else {opinionAttempts[r.question]=nil}
            if branchTarget?.id==r.question {
                if r.button?.id=="std:comment" {
                    if drafts[r.key]?.text==r.text {drafts[r.key]?.text=""}
                    branchTarget=nil
                } else if recoveredOpinion,drafts[r.key]?.text==r.text {
                    drafts[r.key]?.text="";branchTarget=nil
                }
            }
            refreshReply(r)
        }
        replyChanged();return true
    }
    private func refreshReply(_ r:ReplyRequest,reconnecting:Bool=false) {
        guard canSend,let context=model.history.context,resolvingReplies.insert(r.id).inserted else{return}
        let epoch=client.connectionEpoch, previous=replyUpdates[r.question]?.answer?.answerID
        Task {
            defer {resolvingReplies.remove(r.id)}
            do {
                let cancelled=reconnecting && r.kind=="retract" ? r.answerID:nil
                let targets=[r.question]+(cancelled.map{[$0]} ?? [])
                let page=try await client.history.query(context:context,kind:"resolve",scope:r.key.employee,fields:["target":targets])
                guard let items=page["items"] as? [[String:Any]], items.count==targets.count,
                      var row=items.first,row["msg_id"] as? String==r.question else{return}
                let original=cancelled.flatMap{id in items.first{$0["msg_id"] as? String==id}}
                let stillPresent=original.map{$0["deleted"] as? Bool != true && $0["missing"] as? Bool != true} ?? false
                if let ref=row["contentRef"] as? String,let rev=row["revision"] as? Int {row=try await client.history.content(reference:ref,id:r.question,revision:rev)}
                guard client.connectionEpoch==epoch,model.history.context==context,let through=page["through"] as? Int else{return}
                let answer=try (row["answer"] as? [String:Any]).map{try JSONDecoder().decode(QuestionAnswer.self,from:JSONSerialization.data(withJSONObject:$0))}
                guard previous==replyUpdates[r.question]?.answer?.answerID else{return}
                if through >= (replyUpdates[r.question]?.through ?? 0) {replyUpdates[r.question]=ReplyUpdate(answer:answer,through:through)}
                if reconnecting,r.kind=="click" {lastClick[r.question]=answer?.answerID}
                if reconnecting,replyRequests.removeValue(forKey:r.id) != nil,r.kind=="retract" {
                    notice=stillPresent ? "취소되지 않았어요":"취소했어요"
                }
                replyChanged()
            } catch { /* Reconnect reconciliation retries on the next connected tick. */ }
        }
    }
    private var openingFiles=Set<String>()
    @discardableResult func open(_ file: MessageFile, employee: String, date:Date) async ->Bool {
        guard openingFiles.insert(file.fileID).inserted else{return true}
        defer {openingFiles.remove(file.fileID)}
        notice=""
        do {
            let result=try await files.openedFile(file,employee:employee,date:date)
            onOpenFile(result.url);transferFailure=nil
            if let problem=result.problem {notice=problem;notifyChange()}
            return true
        }
        catch {transferFailed(error);return false}
    }
    private func transferMessage(_ error:Error)->String {
        if let error=error as? OutgoingFileProblem {return error.message}
        switch error {
        case GateFailure.notConnected:return "연결이 복구된 뒤 다시 보내 주세요."
        case FileTransferFailure.tooLarge,GateFailure.tooLarge:return "너무 큼 · 첨부는 50 MiB까지 보낼 수 있어요."
        case FileTransferFailure.unauthorized:return "출입증을 확인하지 못했어요. 다시 연결해 주세요."
        default:return "파일을 처리하지 못했어요. 파일과 연결을 확인해 주세요."
        }
    }
    private func transferFailed(_ error:Error) {
        let message:String
        if case FileTransferFailure.changed=error {message="파일이 바뀌었어요. 다시 첨부해 주세요."}
        else {message=transferMessage(error)}
        transferFailure=IslandFailure(message:message,firstWords:"")
    }
}
