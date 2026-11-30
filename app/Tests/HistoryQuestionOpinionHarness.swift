#if HEJO_HISTORY_TRANSPORT_TEST
import AppKit

@MainActor enum HistoryQuestionOpinionHarness {
    struct Fixture: Decodable {
        let first: String
        let second: String
        let port: Int
        let evidence: String
        let legacy: Bool
        let deliveryFailed: Bool
    }

    private static func check(_ condition: @autoclosure () -> Bool, _ label: String) throws {
        guard condition() else {throw HistoryFailure.server(label,retryable:false)}
    }

    private static func wait(_ label: String, _ condition: () -> Bool) async throws {
        for _ in 0..<500 {
            if condition() {return}
            try await Task.sleep(nanoseconds:20_000_000)
        }
        throw HistoryFailure.server(label,retryable:false)
    }

    private static func descendants<T:NSView>(_ root:NSView, _ type:T.Type) -> [T] {
        (root as? T).map{[$0]} ?? root.subviews.flatMap{descendants($0,type)}
    }

    static func run(client:GateClient,args:[String]) async throws {
        let fixture=try JSONDecoder().decode(Fixture.self,from:Data(contentsOf:URL(fileURLWithPath:args[6])))
        let home=URL(fileURLWithPath:args[3])
        let key=ConversationKey(employee:"alpha",thread:args[4])
        let controller=try ConversationController(client:client,downloads:home.appendingPathComponent("downloads"))
        let model=controller.model
        let view=ConversationView(controller:controller,clipboardArea:home.appendingPathComponent("clipboard"))
        view.reduceMotion={true}
        let window=NSWindow(contentRect:NSRect(x:0,y:0,width:1040,height:760),styleMask:[.titled],backing:.buffered,defer:false)
        window.contentView=view;window.makeKeyAndOrderFront(nil)
        defer {controller.stop();window.orderOut(nil)}

        func control(_ action:String) async throws -> [String:Any] {
            let url=URL(string:"http://127.0.0.1:\(fixture.port)/\(action)")!
            var request=URLRequest(url:url);request.httpMethod="POST"
            let (data,response)=try await URLSession.shared.data(for:request)
            try check((response as? HTTPURLResponse)?.statusCode==200,"fixture \(action)")
            return try JSONSerialization.jsonObject(with:data) as? [String:Any] ?? [:]
        }
        func controls(_ id:String) -> QuestionControls? {
            view.layoutSubtreeIfNeeded()
            let list=view.history
            for (index,layout) in list.layouts.enumerated() {
                guard let item=layout.placed.first(where:{
                    if case .accessory(let identifier,_,_) = $0.piece {return identifier==id+":buttons"}
                    return false
                }),let card=list.table.view(atColumn:0,row:index,makeIfNecessary:false) as? NativeThreadCard else{continue}
                card.layoutSubtreeIfNeeded()
                for child in card.subviews where child.frame.equalTo(item.frame.offsetBy(dx:ChatMetrics.horizontalInset,dy:0)) {
                    if let accessory=child as? MessageAccessory,let scroll=accessory.content as? NSScrollView,
                       let controls=scroll.documentView as? QuestionControls {return controls}
                }
            }
            return nil
        }
        func button(_ id:String) -> FileChip? {
            controls(id)?.line.arrangedSubviews.compactMap{$0 as? FileChip}.first{$0.replyWord?.contains("의견")==true}
        }
        func field(_ id:String) -> NSTextField? {
            controls(id).flatMap{descendants($0,NSTextField.self).first{$0.placeholderString=="의견"}}
        }
        func send(_ id:String) -> HejoButton? {
            controls(id).flatMap{descendants($0,HejoButton.self).first{$0.title=="보내기"}}
        }
        func editor(_ id:String) -> NSTextView? {
            guard let editor=field(id)?.currentEditor() as? NSTextView,window.firstResponder===editor else{return nil}
            return editor
        }
        func capture(_ name:String) throws {
            view.displayIfNeeded()
            guard let image=view.bitmapImageRepForCachingDisplay(in:view.bounds) else {throw HistoryFailure.invalidResponse}
            view.cacheDisplay(in:view.bounds,to:image)
            guard let png=image.representation(using:.png,properties:[:]) else {throw HistoryFailure.invalidResponse}
            try png.write(to:URL(fileURLWithPath:fixture.evidence).appendingPathComponent(name))
        }

        try client.pair(address:args[1],code:args[2],device:"Opinion fixture")
        try await wait("gate connection") {client.isConnected && model.history.summaries[key] != nil}
        try check(client.questionOpinionSupported != fixture.legacy,"unexpected gate capability")
        view.chooseEmployee("alpha");view.chooseThread(key)
        try await wait("both opinion buttons are visible") {button(fixture.first)?.isEnabled==true && button(fixture.second)?.isEnabled==true}
        button(fixture.second)?.performClick(nil)
        try await wait("explicit opinion focused") {editor(fixture.second) != nil}
        editor(fixture.second)?.insertText("둘째 초안",replacementRange:NSRange(location:NSNotFound,length:0))
        button(fixture.first)?.performClick(nil)
        try await wait("default opinion focused") {editor(fixture.first) != nil}
        editor(fixture.first)?.insertText("   ",replacementRange:NSRange(location:NSNotFound,length:0))
        send(fixture.first)?.performClick(nil)
        let unsent=try await control("count")
        try check(unsent["clicks"] as? Int==0,"opinion open or whitespace sent a click")

        guard let firstEditor=editor(fixture.first) else {throw HistoryFailure.invalidResponse}
        firstEditor.insertText("첫째 의견",replacementRange:NSRange(location:0,length:3))
        if fixture.legacy {
            send(fixture.first)?.performClick(nil)
            try await wait("old gate accepted ordinary click") {controller.lastClick[fixture.first] != nil}
            let stats=try await control("count")
            try check(stats["clicks"] as? Int==1 && stats["keys"] as? Int==0,"old gate received new click fields")
            print("AC4 · app used the original click contract on an unnegotiated connection")
            return
        }
        firstEditor.selectedRange=NSRange(location:2,length:0)
        let oldField=field(fixture.first)
        let incoming=try await control("arrive")
        guard let third=incoming["id"] as? String else {throw HistoryFailure.invalidResponse}
        try await wait("third question caused a new card") {
            model.messages[third] != nil && field(fixture.first) !== oldField
        }
        try await wait("first opinion regained focus after card reconstruction") {editor(fixture.first) != nil}
        try check(editor(fixture.first)?.selectedRange==NSRange(location:2,length:0),"caret changed on card rebuild")
        try check(editor(fixture.first)?.string=="첫째 의견","first draft changed on card rebuild")
        editor(fixture.first)?.insertText("의",replacementRange:NSRange(location:NSNotFound,length:0))
        let opinion="첫째의 의견"
        try check(editor(fixture.first)?.string==opinion,"could not keep typing after card rebuild")
        try check(controller.commentDrafts[fixture.second]=="둘째 초안","the other question lost its draft")
        try capture("opinion-composer.png")

        let epoch=client.connectionEpoch
        send(fixture.first)?.performClick(nil)
        try await wait("gate reconnected after losing the acknowledgement") {
            controller.pollUpdates()
            return client.connectionEpoch>epoch && client.isConnected && client.questionOpinionSupported
                && controller.replyRequests.isEmpty && send(fixture.first)?.isEnabled==true
        }
        try check(controller.commentDrafts[fixture.first]==opinion,"disconnected opinion draft lost")
        send(fixture.first)?.performClick(nil)
        var unconfirmedID: String?
        if fixture.deliveryFailed {
            try await wait("saved opinion still has an unconfirmed delivery") {
                let labels=controls(fixture.first).map{descendants($0,NSTextField.self)} ?? []
                return controller.replyRequests.isEmpty
                    && labels.contains{$0.stringValue=="에이전트에게 갔는지 확인 못 했어요"}
                    && controller.notice=="의견은 저장됐어요. 에이전트에게 갔는지 확인하지 못했어요."
            }
            try check(controller.commentDrafts[fixture.first]==opinion,"unconfirmed result cleared the draft")
            let stats=try await control("count")
            unconfirmedID=stats["answer"] as? String
            try check(unconfirmedID != nil && stats["turns"] as? Int==0 && stats["clicks"] as? Int==2,
                      "same-key retry attempted delivery or lost the recorded answer")
            try capture("opinion-unconfirmed.png")
            let recovery=controls(fixture.first).flatMap{descendants($0,HejoButton.self).first{$0.title=="다시 보내기"}}
            guard let recovery else {throw HistoryFailure.invalidResponse}
            recovery.performClick(nil)
            try await wait("redelivery confirmation is shown") {window.attachedSheet != nil}
            guard let sheet=window.attachedSheet,let content=sheet.contentView,
                  let confirm=descendants(content,NSButton.self).first(where:{$0.title=="다시 보내기"}) else {
                throw HistoryFailure.invalidResponse
            }
            confirm.performClick(nil)
        }
        try await wait("retry acknowledged and only the sent draft cleared") {
            controller.lastClick[fixture.first] != nil && controller.commentDrafts[fixture.first]==nil
        }
        try check(controller.commentDrafts[fixture.second]=="둘째 초안","acknowledgement cleared the wrong draft")
        let stats=try await control("count")
        guard let answer=controller.lastClick[fixture.first] else {throw HistoryFailure.invalidResponse}
        if fixture.deliveryFailed {
            try check(answer==unconfirmedID && stats["turns"] as? Int==1,"explicit redelivery changed the answer ID or sent twice")
            print("AC3 · unconfirmed delivery kept the draft and original answer; explicit resend delivered once")
        }
        try check(stats["clicks"] as? Int==2 && stats["keys"] as? Int==1,"retry did not reuse its original key")
        try await wait("only one reply below the correct question") {
            let posts=view.history.layouts.flatMap(\.placed).compactMap{ item -> NativeThreadCard.Post? in
                if case .post(let post)=item.piece {return post}
                return nil
            }
            let actual=posts.filter{$0.id==answer}
            guard let parent=posts.firstIndex(where:{$0.id==fixture.first}),
                  let child=posts.firstIndex(where:{$0.id==answer}) else {return false}
            return actual.count==1 && actual.first?.branch==fixture.first && child==parent+1
                && model.messages[answer]?.answerTo==fixture.first
        }
        try capture("opinion-history.png")
        print("AC1 · default/explicit opinion, keyboard focus, blank blocked")
        print("AC2–3 · preserved caret and draft, retried with one key, reply below its original question")
    }
}
#endif
