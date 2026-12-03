#if HEJO_HISTORY_TRANSPORT_TEST
import AppKit

@MainActor enum HistoryChatEntryHarness {
    struct Fixture: Decodable {
        let threads: [String]
        let reply: String
        let roots: [String]
        let endReplies: [String]
        let nearReply: String?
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
        var observedCard: String?
        let trace = evidence.appendingPathComponent("layout.jsonl")

        func require(_ result: @autoclosure () -> Bool, _ reason: String) throws {
            guard result() else { throw HistoryFailure.server(reason,retryable:false) }
        }
        func sample(_ stage: String) throws {
            view.layoutSubtreeIfNeeded()
            let bounds = list.contentView.bounds
            let location = list.readingLocation(in:Set(list.contents.map(\.id)))
            let rect = list.frame(for:target.thread,message:fixture.reply,requiresMessage:true)
            var frame: [String:Any] = [
                "stage":stage,"frame":frameNumber,"y":bounds.minY,"size":[bounds.width,bounds.height],
                "replyY":rect.map{ $0.minY-bounds.minY } as Any? ?? NSNull(),
                "replyVisible":rect?.intersects(bounds) ?? false,
                "firstVisible":location?.message as Any? ?? NSNull(),"threads":cards(),"room":model.selectionIdentity,
            ]
            if let id = observedCard {
                frame["selected"] = model.selected?.readKey
                frame["composer"] = controller.composeKey?.readKey
                frame["expanded"] = list.contents.filter(\.expanded).map(\.id)
                frame["clip"] = NSStringFromRect(bounds)
                frame["window"] = NSStringFromRect(window.frame)
                frame["card"] = list.frame(for:id).map(NSStringFromRect)
                frame["pieces"] = list.layouts.first{$0.content.id==id}?.placed.map{ NSStringFromRect($0.frame) }
            }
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
        if let scenario = ProcessInfo.processInfo.environment["THREAD_VIEW_CASE"] {
            if ProcessInfo.processInfo.environment["THREAD_VIEW_SMALL"] == "1" {
                window.setContentSize(.init(width:684,height:480))
                view.layoutSubtreeIfNeeded()
            }
            if scenario == "past" {
                view.chooseEmployee("beta")
                try await captureFirst("past-leave",expected:fixture.beta)
                model.setVisible(true)
                view.revealHistorySearch(target,id:fixture.reply)
                try await wait("past-ready"){ replyOffset() != nil && !controller.historyLoading.busy }
            } else if scenario == "home" {
                view.chooseHome()
                try await wait("home-ready"){ !cards().isEmpty && !controller.historyLoading.busy }
            } else {
                view.chooseThread(draft)
                try await wait("room-ready"){ !controller.historyLoading.busy }
            }
            if scenario == "branch", let mode=ProcessInfo.processInfo.environment["THREAD_VIEW_BRANCH_CASE"] {
                let reveal=controller.onRevealThread
                var opened: [ConversationKey]=[]
                controller.onRevealThread = { key,direct in opened.append(key); reveal?(key,direct) }
                observedCard=draft.thread
                let epoch=client.connectionEpoch
                guard let action=list.contents.first(where:{ $0.id==draft.thread })?.actions.first(where:{
                    $0.identifier=="branch-"+draft.thread && $0.enabled
                }) else { throw HistoryFailure.server("branch_button_missing",retryable:false) }
                action.invoke()
                action.invoke()
                try await control("branch-seen")
                if mode=="switch" { view.chooseEmployee("beta") }
                if mode=="navigate" { view.chooseThread(target) }
                let keepPlace=["switch","navigate","reconnect"].contains(mode)
                let selected=model.selected, composer=controller.composeKey
                if keepPlace { controller.setText("Fixture saved draft") }
                if mode=="reconnect" {
                    try await control("reconnect")
                    try await wait("branch-reconnected"){ client.connectionEpoch>epoch && controller.canSend }
                }
                if mode=="late" {
                    try await Task.sleep(nanoseconds:6_500_000_000)
                    controller.pollUpdates()
                    try require(controller.branchClickTimes[draft]==nil && opened.isEmpty,"cooldown and pending branch lifetime")
                    // A second click reaches the list monitor before the footer button.
                    let point=list.convert(CGPoint(x:list.bounds.midX,y:list.bounds.midY),to:nil)
                    guard let down=NSEvent.mouseEvent(with:.leftMouseDown,location:point,modifierFlags:[],
                        timestamp:0,windowNumber:window.windowNumber,context:nil,eventNumber:1,clickCount:1,pressure:1)
                    else { throw HistoryFailure.invalidResponse }
                    list.observeInput(down)
                    action.invoke()
                }
                if mode=="failure-retry" {
                    try await wait("branch-failed"){ controller.transferFailure != nil }
                    try require(opened.isEmpty,"failed request navigated")
                    await controller.branch(draft)
                }
                let child=try JSONDecoder().decode(String.self,from:try await control("branch-child"))
                let own=ConversationKey(employee:"alpha",thread:child)
                if mode != "reconnect" {
                    try await wait("branch-applied"){ model.messages.values.contains{ $0.key==own && $0.branchFrom==draft.thread } }
                }
                if !keepPlace {
                    try await wait("branch-confirmed"){ model.selected==own && controller.composeKey==own }
                }
                try await control("branch-replay")
                try await Task.sleep(nanoseconds:350_000_000)
                try sample("after-confirmed-branch")
                let observation:[String:Any]=["opened":opened.map(\.thread),"expectedChild":child,
                    "room":model.selectionIdentity,"selected":model.selected?.readKey as Any? ?? NSNull(),
                    "composer":controller.composeKey?.readKey as Any? ?? NSNull()]
                try JSONSerialization.data(withJSONObject:observation,options:.sortedKeys)
                    .write(to:evidence.appendingPathComponent("branch-navigation.json"))
                try require(opened == (keepPlace ? []:[own]),"wrong branch navigation: "+opened.map(\.thread).joined(separator:","))
                if keepPlace {
                    try require(model.selected==selected && controller.composeKey==composer &&
                                controller.draft.text=="Fixture saved draft","branch overwrote newer selection or draft")
                }
                print("THREAD VIEW PASS")
                return
            }
            view.createThread()
            if model.isHome { controller.pickHome("alpha") }
            if scenario == "reject" {
                let before = model.selected
                controller.setText(String(repeating:"x",count:65_537))
                view.send()
                try await wait("size-rejected"){ !controller.failures.isEmpty }
                try require(model.selected==before && !controller.sending,"rejected send opened a thread")
                print("THREAD VIEW PASS")
                return
            }
            let commandsBeforeSend = try scrollCommands()
            let words = scenario == "boundary" ? "First line\nSecond line\nThird line" : scenario == "long" ? String(repeating:"Fixture line\n",count:64) + "Tail" : "Fixture new post"
            controller.setText(words)
            if scenario == "failure" || scenario == "attachment" {
                let attachment = home.appendingPathComponent("fixture.png")
                let picture = NSImage(size:NSSize(width:240,height:180),flipped:false) { rect in
                    NSColor.systemGray.setFill()
                    rect.fill()
                    return true
                }
                guard let tiff = picture.tiffRepresentation, let image = NSBitmapImageRep(data:tiff),
                      let bytes = image.representation(using:.png,properties:[:]) else { throw HistoryFailure.invalidResponse }
                try bytes.write(to:attachment)
                controller.addAttachments([attachment])
            }
            view.refresh()
            try await control("hold-all")
            if scenario == "room" {
                guard let button = view.subviews.compactMap({ $0 as? ComposerButton }).first(where:{$0.title=="보내기"})
                else { throw HistoryFailure.invalidResponse }
                button.performClick(nil)
            } else {
                guard let event = NSEvent.keyEvent(with:.keyDown,location:.zero,modifierFlags:[],timestamp:0,
                    windowNumber:window.windowNumber,context:nil,characters:"\r",charactersIgnoringModifiers:"\r",
                    isARepeat:false,keyCode:36) else { throw HistoryFailure.invalidResponse }
                view.editor.editor.keyDown(with:event)
            }
            try await wait("send-accepted"){ !controller.includingPending([],scope:["alpha","beta"]).isEmpty || !controller.failures.isEmpty }
            guard let key = controller.includingPending([],scope:["alpha","beta"]).last?.key else { throw HistoryFailure.invalidResponse }
            let id = model.isHome ? "\(key.employee.utf8.count):\(key.employee)\(key.thread)" : key.thread
            observedCard = id
            func measure(_ stage:String) throws {
                view.layoutSubtreeIfNeeded()
                let rect = list.frame(for:id)
                let clip = list.contentView.bounds
                let card = list.contents.filter{$0.id==id}
                let layout = list.layouts.first{$0.content.id==id}
                let firstPost = layout?.content.top.compactMap { piece -> NativeThreadCard.Post? in
                    if case .post(let post) = piece { return post }
                    return nil
                }.first
                try require(firstPost?.text.string.trimmingCharacters(in:.whitespacesAndNewlines) == words &&
                            (stage != "pending" || firstPost?.pending == true),"missing first post")
                let pieces = layout?.placed.map{ NSStringFromRect($0.frame) } ?? []
                try require(layout?.placed.allSatisfy{$0.frame.minY >= 0 && $0.frame.maxY <= (rect?.height ?? 0)+1} == true,
                            "content exceeds card")
                let values:[String:Any] = ["stage":stage,"selected":model.selected == key,"composer":controller.composeKey == key,
                    "expanded":card.first?.expanded == true,"count":card.count,"clip":NSStringFromRect(clip),
                    "card":rect.map(NSStringFromRect) ?? "", "window":NSStringFromRect(window.frame),"pieces":pieces]
                try frames.write(contentsOf:JSONSerialization.data(withJSONObject:values) + Data([10]))
                try require(model.selected == key && controller.composeKey == key && card.count == 1 && card.first?.expanded == true,
                            "local card selection or composer missing")
                if let rect, rect.height > clip.height {
                    try require(abs(rect.minY-clip.minY)<=1,"long card top")
                    return
                }
                try require(rect.map{ clip.insetBy(dx:-1,dy:-1).contains($0) } == true,"new card clipped")
            }
            try measure("pending")
            try await control("release")
            if scenario == "boundary", let rect = list.frame(for:id) {
                window.setContentSize(.init(width:view.bounds.width,height:view.bounds.height+rect.height-list.contentView.bounds.height))
                view.layoutSubtreeIfNeeded()
                try measure("boundary")
            }
            if scenario == "background" || scenario == "past-background" {
                if scenario == "past-background" {
                    model.setVisible(true)
                    view.revealHistorySearch(target,id:fixture.reply)
                    try await wait("returned-past"){ replyOffset() != nil && !controller.historyLoading.busy }
                    _ = try positionReply()
                } else { view.chooseThread(draft) }
                controller.setText("Fixture draft")
                try await wait("returned"){ model.selected == (scenario == "past-background" ? target:draft) && !controller.historyLoading.busy }
                list.readerInput(wheel:false)
                if scenario == "background" {
                    let origin = list.table.bounds.maxY-list.contentView.bounds.height-80
                    list.contentView.scroll(to:NSPoint(x:0,y:origin))
                    list.reflectScrolledClipView(list.contentView)
                }
            } else { try await control("confirm") }
            if scenario == "failure" {
                try await wait("rejected"){ !controller.failures.isEmpty }
                try require(list.contents.allSatisfy{$0.id != id},"failed card remains")
                controller.restoreFailure(controller.failures[0].id)
                try require(controller.draft.text==words && controller.draft.attachments.count==1,"restore lost draft")
                view.send()
                try await wait("retried"){ model.selected != key && model.selected.flatMap{model.history.summaries[$0]}?.rootRole == "owner" }
                print("THREAD VIEW PASS")
                return
            }
            if scenario == "background" || scenario == "past-background" {
                let reading = scenario == "past-background" ? target:draft
                func anchorY() -> CGFloat? {
                    list.frame(for:reading.thread,message:scenario == "past-background" ? fixture.reply:fixture.nearReply,requiresMessage:true).map{$0.minY-list.contentView.bounds.minY}
                }
                guard let initial = anchorY() else { throw HistoryFailure.invalidResponse }
                if scenario == "background" {
                    try require((0...120).contains(list.table.bounds.maxY-list.contentView.bounds.maxY)
                                && (0...list.contentView.bounds.height).contains(initial),"near-end marker invisible")
                }
                try await control("confirm")
                async let received = control("background")
                for tick in 0..<60 {
                    try sample("background")
                    let actual = anchorY()
                    let row:[String:Any] = ["tick":tick,"anchor":actual as Any,"expected":initial,"stage":"reader","endGap":list.table.bounds.maxY-list.contentView.bounds.maxY]
                    try frames.write(contentsOf:JSONSerialization.data(withJSONObject:row) + Data([10]))
                    try require(actual.map{abs($0-initial)<=1} == true && model.selected==reading &&
                        controller.composeKey==reading && controller.draft.text=="Fixture draft","background moved reader")
                    try await Task.sleep(nanoseconds:16_666_667)
                }
                let delivered = try JSONDecoder().decode([String].self,from:try await received)
                let priorEpoch = client.connectionEpoch
                try await control("reconnect")
                try await wait("reader-reconnected"){ client.connectionEpoch > priorEpoch && client.replayComplete && !controller.historyLoading.busy }
                try require(model.selected==reading && controller.draft.text=="Fixture draft","replay reopened new post")
                for _ in 0..<35 {
                    list.readerInput(wheel:false)
                    list.contentView.scroll(to:.init(x:0,y:list.table.bounds.maxY-list.contentView.bounds.height))
                    list.reflectScrolledClipView(list.contentView)
                    if let card = list.frame(for:delivered[0]), card.intersects(list.contentView.bounds) { break }
                    list.onNewer?()
                    try await Task.sleep(nanoseconds:350_000_000)
                }
                try require(list.contents.filter{$0.id == delivered[0]}.count==1 &&
                            list.contents.filter{$0.id == id}.count==1,"manual reading lost or duplicated new cards")
                view.chooseThread(key)
                try await wait("manual-read-updates"){
                    guard let content = list.contents.first(where:{$0.id==id}) else { return false }
                    let posts = (content.top+(content.replies ?? [])).compactMap { piece -> String? in
                        if case .post(let post) = piece { return post.id }
                        return nil
                    }
                    return delivered.dropFirst().allSatisfy{ identifier in posts.filter{$0==identifier}.count==1 }
                }
                await controller.branch(reading)
                try await wait("direct-branch"){ model.selected.flatMap{model.timeline($0).first?.branchFrom} == reading.thread }
                print("THREAD VIEW PASS")
                return
            }
            try await wait("confirmed"){ !controller.bubblePending(key) }
            try measure("confirmed")
            for _ in 0..<30 {
                try sample("settling")
                try measure("settling")
                try await Task.sleep(nanoseconds:16_666_667)
            }
            try require((try? scrollCommands()) == commandsBeforeSend+1,"new post received another scroll command")
            if let rect = list.frame(for:id), rect.height > list.contentView.bounds.height {
                list.readerInput(wheel:true)
                list.contentView.scroll(to:.init(x:0,y:rect.maxY-list.contentView.bounds.height))
                list.reflectScrolledClipView(list.contentView)
                try await Task.sleep(nanoseconds:450_000_000)
                guard let settled = list.frame(for:id) else { throw HistoryFailure.invalidResponse }
                try require(abs(list.contentView.bounds.maxY-settled.maxY)<=1,"long card end or reader override")
                try sample("long-manual-end")
            }
            if scenario == "current" {
                let answer = try JSONDecoder().decode(String.self,from:try await control("answer"))
                try await wait("answer-ready"){ list.frame(for:id,message:answer,requiresMessage:true) != nil }
                list.readerInput(wheel:false)
                func endOffset() -> CGFloat? {
                    list.frame(for:id,message:answer,requiresMessage:true).map{ $0.maxY-list.contentView.bounds.minY }
                }
                list.scrollTo(id,message:answer,bottom:true,immediate:true)
                list.readerInput(wheel:false)
                guard let offset = endOffset() else { throw HistoryFailure.invalidResponse }
                let original = list.frame(for:id,message:answer)!.height
                try await control("grow")
                try await wait("answer-growth"){ (list.frame(for:id,message:answer)?.height ?? 0) > original+20 }
                try require(endOffset().map{abs($0-offset)<=1} == true,"current answer end shifted")
            }
            print("THREAD VIEW PASS")
            return
        }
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
