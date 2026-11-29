#if HEJO_HISTORY_TRANSPORT_TEST
import AppKit

@MainActor enum HistoryChatEntryHarness {
    struct Fixture: Decodable {
        let threads: [String]
        let reply: String
        let roots: [String]
        let beta: [String]
        let port: Int
        let evidence: String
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
