#if HEJO_HISTORY_TRANSPORT_TEST
import AppKit

@MainActor enum HistoryChatEntryHarness {
    struct Fixture: Decodable {
        let threads: [String]
        let reply: String
        let roots: [String]
        let endReplies: [String]
        let beta: [String]
        let port: Int
        let evidence: String
    }

    private static func measuredEdges(evidence: URL) async throws {
        let list = NativeThreadList(frame:NSRect(x:0,y:0,width:800,height:1000))
        let window = NSWindow(contentRect:list.frame,styleMask:[],backing:.buffered,defer:false)
        window.contentView = list
        window.orderFrontRegardless()
        defer { window.orderOut(nil) }
        list.reduceMotion = { true }
        list.automaticallyTicks = false
        list.table.intercellSpacing = .zero

        func row(_ index: Int, height: CGFloat) -> NativeThreadCard.Content {
            .init(id:"row-\(index)",top:[.accessory(id:"height-\(index)",height:height,view:{ NSView() })],
                  replies:nil,rail:nil,actions:[],deleting:nil,style:.init(inset:0,fill:0,stroke:nil,lineWidth:0),
                  bell:nil,onBell:{},clickCard:{},quiet:.secondaryLabelColor,expanded:false)
        }
        func require(_ value: @autoclosure () -> Bool, _ label: String) throws {
            guard value() else { throw HistoryFailure.server(label,retryable:false) }
        }
        let keys = (0..<123).map { ConversationKey(employee:"fixture",thread:String($0)) }
        var visible = ThreadWindow()
        var loaded = Array(visible.visibleKeys(keys,target:nil))
        while list.needsMoreRows(loaded.map{ row(Int($0.thread)!,height:40) }) {
            try require(visible.extend(keys,older:true) == 0,"tall viewport ran out of fixture rows")
            loaded = Array(visible.visibleKeys(keys,target:nil))
        }
        try require(loaded.count == 30 && list.contentView.bounds.size == CGSize(width:800,height:1000),
                    "40pt cards did not fill a 1000pt clip in display-sized steps")
        for _ in 0..<9 { try require(visible.extend(keys,older:true) == 0,"short intermediate step") }
        try require(visible.extend(keys,older:true) == 7 && visible.first == keys.first,
                    "the last extension did not show exactly three rows")

        window.setContentSize(NSSize(width:800,height:600))
        list.layoutSubtreeIfNeeded()
        var rows = (0..<30).map { row($0,height:120) }
        let post = NativeThreadCard.Post(id:"fixture-visible-reply",mine:false,text:NSAttributedString(string:"Fixture reply"),
                                        speaker:"Fixture",time:"",avatar:ProfileAvatar(),nameColor:.labelColor,openLink:{ _ in })
        rows[15].replies = [.post(post)]
        list.show(Array(rows[10...]),identity:"fixture-room",historyMode:true)
        list.layoutSubtreeIfNeeded()
        func replyFrame() throws -> CGRect {
            guard let rect = list.frame(for:"row-15",message:post.id,requiresMessage:true) else {
                throw HistoryFailure.server("missing visible post geometry",retryable:false)
            }
            return rect
        }
        list.readerInput(wheel:false)
        list.contentView.scroll(to:NSPoint(x:0,y:try replyFrame().minY + 12))
        list.reflectScrolledClipView(list.contentView)
        let reference = try replyFrame().minY - list.contentView.bounds.minY
        var samples: [[String:Any]] = []
        for tick in 0..<16 {
            if tick == 1 { list.show(rows,identity:"fixture-room",historyMode:true) }
            if tick == 5 {
                // The image arrives after its card already acquired a measured row.
                rows[14].top = [.accessory(id:"fixture-attachment",height:280,view:{
                    let attached = NSImage(size:NSSize(width:200,height:280),flipped:false) { box in
                        NSColor.systemGray.setFill()
                        NSBezierPath(rect:box).fill()
                        return true
                    }
                    return NSImageView(image:attached)
                })]
                list.show(rows,identity:"fixture-room",historyMode:true)
            }
            list.layoutSubtreeIfNeeded()
            let actual = try replyFrame().minY - list.contentView.bounds.minY
            samples.append(["frame":tick,"replyID":post.id,"replyY":actual,"origin":list.contentView.bounds.minY])
            try require(abs(actual-reference) <= 1,"delayed AppKit attachment moved the reply")
            try await Task.sleep(nanoseconds:16_666_667)
        }
        try JSONSerialization.data(withJSONObject:samples,options:[.prettyPrinted,.sortedKeys])
            .write(to:evidence.appendingPathComponent("geometry.json"))
    }

    static func run(client: GateClient, args: [String]) async throws {
        let fixture = try JSONDecoder().decode(Fixture.self,from:Data(contentsOf:URL(fileURLWithPath:args[6])))
        let home = URL(fileURLWithPath:args[3])
        let controller = try ConversationController(client:client,downloads:home.appendingPathComponent("downloads"))
        defer { controller.stop() }
        let model = controller.model
        _ = NSApplication.shared
        let view = ConversationView(controller:controller,clipboardArea:home.appendingPathComponent("clipboard"))
        view.reduceMotion = { true }
        let window = NSWindow(contentRect:NSRect(x:0,y:0,width:1040,height:760),styleMask:[.titled],backing:.buffered,defer:false)
        window.contentView = view
        window.orderFrontRegardless()
        defer { window.orderOut(nil) }
        view.layoutSubtreeIfNeeded()
        let list = view.history
        let initial = list.contentView.bounds.size
        window.setContentSize(.init(width:view.bounds.width + 800 - initial.width,
                                    height:view.bounds.height + 638 - initial.height))
        view.layoutSubtreeIfNeeded()
        let target = ConversationKey(employee:"alpha",thread:fixture.threads[9])
        let draft = ConversationKey(employee:"alpha",thread:fixture.threads[129])
        let endpoint = URL(string:"http://127.0.0.1:\(fixture.port)/control")!
        let evidence = URL(fileURLWithPath:fixture.evidence)
        let frameURL = evidence.appendingPathComponent("frames.jsonl")
        _ = FileManager.default.createFile(atPath:frameURL.path,contents:nil)
        let frames = try FileHandle(forWritingTo:frameURL)
        defer { try? frames.close() }
        var frameNumber = 0

        func require(_ result: @autoclosure () -> Bool, _ reason: String) throws {
            guard result() else { throw HistoryFailure.server(reason,retryable:false) }
        }
        func sample(_ stage: String) throws {
            view.layoutSubtreeIfNeeded()
            let bounds = list.contentView.bounds
            let location = list.readingLocation(in:Set(list.contents.map(\.id)))
            let rect = list.frame(for:target.thread,message:fixture.reply,requiresMessage:true)
            let frame: [String:Any] = [
                "stage":stage,"frame":frameNumber,"y":bounds.minY,"size":[bounds.width,bounds.height],
                "replyY":rect.map{ $0.minY-bounds.minY } as Any? ?? NSNull(),
                "replyVisible":rect?.intersects(bounds) ?? false,
                "firstVisible":location?.message as Any? ?? NSNull(),"threads":cards(),"room":model.selectionIdentity,
            ]
            try frames.write(contentsOf:JSONSerialization.data(withJSONObject:frame,options:[.sortedKeys]) + Data([10]))
            frameNumber += 1
        }
        func wait(_ reason: String, _ condition: () -> Bool) async throws {
            for _ in 0..<360 {
                try sample(reason)
                if condition() { return }
                try await Task.sleep(nanoseconds:16_666_667)
            }
            throw HistoryFailure.server("chat_entry_\(reason) cards=\(cards()) failure=\(String(describing:controller.historyLoading.failure))",retryable:false)
        }
        func snapshot(_ name: String) throws {
            if let bitmap = list.bitmapImageRepForCachingDisplay(in:list.bounds) {
                list.cacheDisplay(in:list.bounds,to:bitmap)
                try bitmap.representation(using:.png,properties:[:])?.write(to:evidence.appendingPathComponent(name + ".png"))
            }
        }
        @discardableResult func control(_ action: String) async throws -> Data {
            var request = URLRequest(url:endpoint.appendingPathComponent(action))
            request.httpMethod = "POST"
            let (data,response) = try await URLSession.shared.data(for:request)
            try require((response as? HTTPURLResponse)?.statusCode == 200,"fixture control "+action)
            return data
        }
        func cards() -> [String] {
            if model.isHome {
                return list.contents.map(\.id).filter{ $0.hasPrefix("5:alpha") || $0.hasPrefix("4:beta") }
            }
            return list.contents.map(\.id).filter{ fixture.threads.contains($0) || fixture.beta.contains($0) }
        }
        func waitForHeldRequest(_ reason: String) async throws {
            for _ in 0..<90 {
                if try JSONDecoder().decode(Bool.self,from:try await control("held")) { return }
                try await Task.sleep(nanoseconds:16_666_667)
            }
            throw HistoryFailure.server(reason,retryable:false)
        }
        func positionReply() throws -> CGFloat {
            list.readerInput(wheel:false)
            guard let rect = list.frame(for:target.thread,message:fixture.reply,requiresMessage:true) else {
                throw HistoryFailure.server("missing long reply",retryable:false)
            }
            list.contentView.scroll(to:NSPoint(x:0,y:rect.minY+12))
            list.reflectScrolledClipView(list.contentView)
            return rect.minY-list.contentView.bounds.minY
        }
        func replyOffset() -> CGFloat? {
            list.frame(for:target.thread,message:fixture.reply,requiresMessage:true).map{ $0.minY-list.contentView.bounds.minY }
        }
        func captureFirst(_ stage: String, expected: [String]) async throws {
            try await wait(stage){ !cards().isEmpty }
            try require(cards() == expected,"wrong first range "+stage)
        }
        try client.pair(address:args[1],code:args[2],device:"Fixture chat entry")
        try await wait("connected"){ client.isConnected && !controller.historyLoading.busy && !model.history.refreshing }
        view.chooseEmployee("alpha")
        try await captureFirst("latest",expected:Array(fixture.threads.suffix(10)))
        try snapshot("latest")
        if args.last == "restart" {
            print("CHAT ENTRY RESTART PASS")
            return
        }
        view.chooseEmployee("beta")
        try await captureFirst("short-room",expected:fixture.beta)
        model.setVisible(true)
        view.revealHistorySearch(target,id:fixture.reply)
        try await captureFirst("cold-anchor",expected:Array(fixture.threads[5..<15]))
        try await wait("cold-reply"){ replyOffset() != nil }
        let y = try positionReply()
        try sample("before-leaving")
        controller.composeKey = draft
        controller.setText("fixture draft",for:draft)
        view.chooseEmployee("beta")
        try await captureFirst("leave-for-beta",expected:fixture.beta)
        try await control("hold-alpha")
        view.chooseEmployee("alpha")
        try await captureFirst("warm-first",expected:Array(fixture.threads[5..<15]))
        try require(replyOffset().map{ abs($0-y) <= 1 } == true,"warm reader y changed")
        try require(controller.composeKey == draft && controller.draft.text == "fixture draft","draft target changed")
        try snapshot("warm-first")
        try await waitForHeldRequest("warm refresh never reached the fixture barrier")
        try sample("warm-before-release")
        try await control("release")
        try await wait("after-warm-release"){ !controller.historyLoading.busy }

        view.performUpdates { view.folded(); model.setVisible(false) }
        view.performUpdates({ view.unfolded(); model.setVisible(true) },opening:true)
        view.finishOpeningEntry()
        try await captureFirst("after-fold",expected:Array(fixture.threads[5..<15]))
        try require(replyOffset().map{abs($0-y) <= 1} == true,"fold/unfold reader y changed")

        let selectedBeforeEdges = model.selected
        let memberBeforeEdges = model.memberState.items
        list.onOlder?()
        try await captureFirst("older",expected:Array(fixture.threads.prefix(15)))
        try require(replyOffset().map{abs($0-y) <= 1} == true,"prepend reader y changed")
        list.onNewer?()
        try await wait("newer"){ cards().count == 25 }
        try require(Set(cards()).count == cards().count,"duplicate thread card")
        try require(cards() == Array(fixture.threads.prefix(25)),"newer range has gaps")
        try require(model.selected == selectedBeforeEdges && model.memberState.items == memberBeforeEdges,
                    "edge loading changed selection or read state")
        try snapshot("expanded")

        try await control("hold-anchor")
        view.chooseEmployee("beta")
        try await captureFirst("before-stale",expected:fixture.beta)
        view.revealHistorySearch(.init(employee:"alpha",thread:fixture.threads[2]),id:fixture.roots[2])
        try await waitForHeldRequest("old request never reached the fixture barrier")
        view.chooseEmployee("beta")
        try await captureFirst("after-cancel",expected:fixture.beta)
        try await wait("beta-stable-before-stale-release") { !controller.historyLoading.busy && !model.history.refreshing }
        let beforeRelease = list.contentView.bounds.minY
        let beforeSelection = model.selected
        try await control("release")
        try await wait("after-stale-release"){ !controller.historyLoading.busy }
        try require(cards() == fixture.beta && model.selected == beforeSelection && abs(beforeRelease-list.contentView.bounds.minY) <= 1,
                    "old room response repositioned the current room")

        view.chooseEmployee("alpha")
        try await wait("return-before-reconnect"){ replyOffset() != nil }
        _ = try positionReply()
        try await control("hold-alpha")
        controller.historyLoading.liveChanged()
        try await waitForHeldRequest("old connection request never reached the fixture barrier")
        let epoch = client.connectionEpoch
        try await control("reconnect")
        try await wait("reconnect"){ client.connectionEpoch > epoch && replyOffset() != nil && !controller.historyLoading.busy }
        try require(replyOffset().map { abs($0-y) <= 1 } == true,"reconnect moved reading position")
        try await control("release")
        for _ in 0..<10 {
            try sample("after-reconnect-release")
            try require(replyOffset().map { abs($0-y) <= 1 } == true,"stale response moved reading position")
            try await Task.sleep(nanoseconds:16_666_667)
        }
        try await client.signOut()
        view.refresh()
        let secondPair = try JSONDecoder().decode(String.self,from:try await control("allow-pair"))
        try client.pair(address:args[1],code:secondPair,device:"Fixture second login")
        try await wait("second-login"){ client.isConnected }
        view.chooseEmployee("alpha")
        try await captureFirst("after-logout",expected:Array(fixture.threads.suffix(10)))

        let endKey = ConversationKey(employee:"alpha",thread:fixture.threads[125])
        let middle = fixture.endReplies[2]
        let last = fixture.endReplies[63]
        let trace = evidence.appendingPathComponent("layout.jsonl")
        var directFrames: [[String:Any]] = []
        model.setVisible(false)
        func scrollCommands() throws -> Int {
            try String(contentsOf:trace,encoding:.utf8).split(separator:"\n").filter{
                $0.contains("\"input\":\"scroll_to\"")
            }.count
        }
        func endCard(_ key: ConversationKey) throws -> NativeThreadCard.Content {
            guard let card = list.contents.first(where:{ $0.id == key.thread }) else {
                throw HistoryFailure.server("missing end fixture card",retryable:false)
            }
            return card
        }
        func endBounds(_ id: String) -> CGRect? {
            list.frame(for:endKey.thread,message:id,requiresMessage:true)
        }
        func lastAtBottom() -> Bool {
            guard let rect = endBounds(last),let card = try? endCard(endKey),card.expanded else { return false }
            let viewport = list.contentView.bounds
            return rect.height > viewport.height && abs(rect.maxY-viewport.maxY) <= 1
        }
        func prepareMiddle() async throws {
            try await wait("before-middle-page"){ !controller.historyLoading.busy && model.history.context != nil }
            let current = try endCard(endKey)
            if current.expanded {
                guard let fold = current.actions.first(where:{ $0.identifier == "fold-"+endKey.thread }) else {
                    throw HistoryFailure.server("fixture could not close the expanded card",retryable:false)
                }
                fold.invoke()
            }
            try await wait("middle-context"){ !controller.historyLoading.busy && model.history.context != nil &&
                (try? endCard(endKey).expanded) == false }
            guard let context = model.history.context else { throw HistoryFailure.changed }
            let cached = try await control("middle")
            guard let page = try JSONSerialization.jsonObject(with:cached) as? [String:Any] else {
                throw HistoryFailure.invalidResponse
            }
            try model.applyHistoryMessages(page,key:endKey,context:context,generation:model.history.generation,anchor:middle)
            try require(model.hasUnloadedNewerReplies(endKey) && model.historyEndMessage(in:endKey) == nil,"fixture did not hold only middle replies")
            view.refresh()
            view.layoutSubtreeIfNeeded()
        }
        func beginDirect(pile: Bool) async throws -> Int {
            try await prepareMiddle()
            try await control("hold-end")
            let before = try scrollCommands()
            let card = try endCard(endKey)
            if pile {
                guard let stack = card.replies?.compactMap({ piece -> (() -> Void)? in
                    if case .stack(_,_,let toggle,_) = piece { return toggle }
                    return nil
                }).first else { throw HistoryFailure.server("missing reply stack",retryable:false) }
                stack()
            } else {
                card.clickCard()
            }
            try await waitForHeldRequest("direct open never requested recent replies")
            let unfolded = try endCard(endKey).expanded
            try require((try? scrollCommands()) == before && !unfolded,
                        "direct open showed or moved to middle replies before the recent page")
            return before
        }
        func captureDirectFrame(_ stage: String, _ rect: CGRect, id: String) {
            let clip = list.contentView.bounds
            directFrames.append(["stage":stage,"message":id,"frame":frameNumber-1,
                                 "messageBottom":rect.maxY,"viewportBottom":clip.maxY,
                                 "messageHeight":rect.height,"viewportHeight":clip.height])
        }
        func observeDirect(_ stage: String, before: Int) async throws {
            try await control("release")
            // Stop sampling on the first frame that actually unfolds this card.
            try await wait(stage){ (try? endCard(endKey).expanded) == true }
            try snapshot(stage)
            try require(lastAtBottom(),"first unfolded frame did not show the long final reply's end")
            if let rect = endBounds(last) { captureDirectFrame(stage,rect,id:last) }
            try await wait(stage + "-settled"){ !controller.historyLoading.busy && (try? scrollCommands()) == before + 1 }
            try require((try? scrollCommands()) == before + 1 && lastAtBottom(),"direct open did not place exactly once")
        }

        try await observeDirect("direct-card-first",before:try await beginDirect(pile:false))
        try await observeDirect("direct-pile-first",before:try await beginDirect(pile:true))
        let beforeInput = try await beginDirect(pile:false)
        list.readerInput(wheel:true)
        try await control("release")
        try await wait("direct-input-cancel"){ !controller.historyLoading.busy }
        try require((try? scrollCommands()) == beforeInput && (try? endCard(endKey).expanded) == false,
                    "reader input did not cancel the pending unfold and placement")
        let beforeExit = try await beginDirect(pile:true)
        view.chooseEmployee("beta")
        try await captureFirst("direct-room-cancel",expected:fixture.beta)
        try await control("release")
        try await wait("direct-room-released"){ !controller.historyLoading.busy }
        try require((try? scrollCommands()) == beforeExit,"direct placement crossed into another room")

        view.chooseEmployee("alpha")
        let rootKey = ConversationKey(employee:"alpha",thread:fixture.threads[129])
        try await wait("root-ready"){ !controller.historyLoading.busy && (try? endCard(rootKey)) != nil }
        let beforeRoot = try scrollCommands()
        try endCard(rootKey).clickCard()
        try await wait("direct-root-first"){ (try? endCard(rootKey).expanded) == true }
        let rootFrame = list.frame(for:rootKey.thread,message:fixture.roots[129],requiresMessage:true)
        try require(rootFrame.map{ abs($0.maxY-list.contentView.bounds.maxY) <= 1 } == true,
                    "root-only thread did not show its root end")
        if let rootFrame { captureDirectFrame("direct-root-first",rootFrame,id:fixture.roots[129]) }
        try snapshot("direct-root-first")
        try await wait("root-placement-trace"){ (try? scrollCommands()) == beforeRoot + 1 }
        try JSONSerialization.data(withJSONObject:directFrames,options:[.prettyPrinted,.sortedKeys])
            .write(to:evidence.appendingPathComponent("direct-frames.json"))

        try model.memberState.join(member:"fixture-a",hub:"fixture-hub",legacy:[:])
        view.revealHistorySearch(endKey,id:middle)
        try await wait("explicit-middle"){ endBounds(middle)?.intersects(list.contentView.bounds) == true && !controller.historyLoading.busy }
        try require(!lastAtBottom(),"search yielded to thread-end placement")
        guard let middleFrame = endBounds(middle) else { throw HistoryFailure.invalidResponse }
        list.readerInput(wheel:false)
        list.contentView.scroll(to:NSPoint(x:0,y:middleFrame.minY+12))
        list.reflectScrolledClipView(list.contentView)
        view.chooseEmployee("beta")
        try await captureFirst("account-a-leave",expected:fixture.beta)
        view.chooseEmployee("alpha")
        try await wait("restore-explicit-middle"){ endBounds(middle)?.intersects(list.contentView.bounds) == true }
        try require(endBounds(middle).map{abs($0.minY-list.contentView.bounds.minY+12) <= 1} == true && !lastAtBottom(),
                    "saved reply yielded to thread-end placement")
        view.chooseEmployee("beta")
        try await captureFirst("account-switch-before",expected:fixture.beta)
        let loginBeforeSwitch = client.loginEpoch
        try model.memberState.join(member:"fixture-b",hub:"fixture-hub",legacy:[:])
        view.chooseEmployee("alpha")
        try await captureFirst("account-switch-first",expected:Array(fixture.threads.suffix(10)))
        try require(client.loginEpoch == loginBeforeSwitch && model.memberState.account.hasSuffix("/fixture-b") &&
                    endBounds(middle)?.intersects(list.contentView.bounds) != true,"account switch reused another account's reader position")
        try snapshot("account-switch-first")
        try client.store.update { $0.stateAccount = nil }

        // Both rooms contain this thread ID, but only the alpha root is the destination.
        view.chooseHome()
        try await wait("home-ready"){ model.isHome && !controller.historyLoading.busy && !cards().isEmpty }
        view.openFromBubble(target,direct:false,inHome:true)
        let homeID = "5:alpha" + target.thread
        try await wait("home-duplicate-lookup"){
            list.frame(for:homeID,message:fixture.roots[9],requiresMessage:true) != nil && !controller.historyLoading.busy
        }
        let root = try homeFrame()
        list.readerInput(wheel:false)
        list.contentView.scroll(to:NSPoint(x:0,y:root.minY+3))
        list.reflectScrolledClipView(list.contentView)
        view.chooseEmployee("beta")
        try await captureFirst("before-delete",expected:fixture.beta)
        try await control("delete")
        try await wait("confirmed-delete"){ model.history.deletedThreads[target] != nil }
        view.chooseHome()
        try await wait("after-delete"){ model.isHome && !cards().isEmpty && !controller.historyLoading.busy }
        try require(!cards().contains(homeID) && cards().contains("4:beta" + target.thread),"deleted location did not fall back to latest")
        try snapshot("home-after-delete")
        try await measuredEdges(evidence:evidence)
        print("CHAT ENTRY PASS")

        func homeFrame() throws -> CGRect {
            guard let frame = list.frame(for:homeID,message:fixture.roots[9],requiresMessage:true) else {
                throw HistoryFailure.server("missing home target",retryable:false)
            }
            return frame
        }

    }
}
#endif
