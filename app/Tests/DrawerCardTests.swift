import AppKit

// HEJO-DRAWER-CARD acceptance tests (AT-DW-01 ... AT-DW-10).
// Run: .build/app-tests --drawer-card <output directory>
//   HEJO_DW_RECORD=<dir>        write the per-card reference PNGs (baseline recording)
//   HEJO_DW_BASELINE_DIR=<dir>  compare the per-card pixels to recorded PNGs (AT-DW-08)
//   HEJO_DW_RAIL_RECORD=<dir>   write the bar/header geometry of the drawer (AT-DW-14 reference, taken before REQ-DW-03)
//   HEJO_DW_RAIL_BASELINE_DIR=<dir>  compare that geometry (AT-DW-14)
//   HEJO_DW_NO_FAIL=1           print every verdict but never fail the run (baseline run on the unchanged code)
// Real TodoDrawerView + real history-mode ConversationController; the selection source is the same
// value ConversationView keeps (`drawerSelectedID`), set here the way `selectDrawerCard` sets it.

private func dwButtons(_ id:String)->[[String:Any]] {
    [["id":"std:approve","label":"승인","kind":"reply","style":"primary","role":"approve","icon":"circle","primary":true,"accent":"green"],
     ["id":"std:reject","label":"거절","kind":"reply","style":"default","role":"reject","icon":"xmark","primary":false,"accent":"blue"]]
}

private struct DWQuestion {
    var rows=1, waiting:Int?=nil, answered=0
}

@MainActor private final class DWRig {
    let home:URL, store:LocalStore, client:GateClient, controller:ConversationController
    let window:NSWindow, drawer:TodoDrawerView, scroll:NSScrollView
    private(set) var theme:NSAppearance.Name
    var selectedID:String?
    var onSelected:(()->Void)?
    var background:NSColor {NSColor(white:theme == .darkAqua ? 0.14:0.97,alpha:1)}
    var appearance:NSAppearance {NSAppearance(named:theme)!}

    init(theme:NSAppearance.Name,height:CGFloat=700,questions:[DWQuestion],deadline:Bool=true) throws {
        self.theme=theme
        home=FileManager.default.temporaryDirectory.appendingPathComponent("hejo-dw-"+UUID().uuidString)
        store=try LocalStore(directory:home,historyMode:true)
        client=GateClient(store:store,credentials:MemoryCredentials())
        controller=try testConversation(client:client)
        controller.deadlineSender={_ in}
        controller.clock={ThreadTools.date("2026-11-22T10:00:00+09:00")}
        controller.receive(["type":"roster","employees":[["id":"alpha","name":"직원 A","aliases":[]]]])
        drawer=TodoDrawerView(frame:CGRect(x:0,y:0,width:PetController.drawerWidth,height:height))
        drawer.controller=controller
        window=NSWindow(contentRect:drawer.frame,styleMask:.borderless,backing:.buffered,defer:false)
        window.isReleasedWhenClosed=false
        window.contentView=drawer
        window.appearance=NSAppearance(named:theme)
        window.isOpaque=true
        window.backgroundColor=NSColor(white:theme == .darkAqua ? 0.14:0.97,alpha:1)
        drawer.layer?.backgroundColor=window.backgroundColor.cgColor
        scroll=Mirror(reflecting:drawer).children.first{$0.label == "scroll"}!.value as! NSScrollView
        drawer.onSelect={ [weak self] card in self?.select(card) }
        drawer.onCard={ [weak self] card in self?.select(card) }
        // Production order: the drawer exists and has been laid out (empty) before the cards arrive.
        try install(questions:[],deadline:false)
        try install(questions:questions,deadline:deadline)
    }
    func close() {window.orderOut(nil);controller.stop();client.stop();try? FileManager.default.removeItem(at:home)}

    func install(questions:[DWQuestion],deadline:Bool) throws {
        var notices=[[String:Any]](),rows=[[String:Any]]()
        for (i,q) in questions.enumerated() {
            let id="q\(i+1)",preview=(0..<q.rows).map{["msg_id":"\(id)-r\($0+1)","text":"승인 요청 \(i+1)-\($0+1)","buttons":dwButtons(id)] as [String:Any]}
            notices.append(["id":id,"group":"question:alpha","title":"직원 A 질문","speaker":"alpha",
                "timestamp":"2026-11-22T09:\(String(format:"%02d",10+i)):00+09:00","preview":"질문 카드 \(i+1)",
                "key":["room":"alpha","thread":"t\(i+1)"],"questions":true,"asksPreview":preview,
                "asksWaiting":q.waiting ?? q.rows,"asksAnswered":q.answered,"revision":1])
            rows.append(["group":"question:alpha","id":id,"title":"직원 A 질문","questions":true])
        }
        controller.model.history.noticeRows=rows.isEmpty ? [:]:["alpha":rows]
        controller.model.history.notices=try JSONDecoder().decode([HistoryNotice].self,from:JSONSerialization.data(withJSONObject:notices))
        controller.todoDrawer.receive(deadline
            ? ["available":true,"items":[["employee":"alpha","id":"notion:past","title":"마감 카드","due":"2026-11-21"]],"failed":[]]
            : ["available":false])
        show()
    }
    /// What ConversationView.showDrawer does.
    func show() {
        drawer.show(controller.drawerSnapshot,filter:controller.drawerFilter,selected:selectedID)
        settle()
    }
    func select(_ card:TodoDrawerModel.Card) {
        selectedID=card.kind == .alert ? nil:card.id
        show();onSelected?()
    }
    func settle() {
        for _ in 0..<2 {drawer.needsLayout=true;drawer.layoutSubtreeIfNeeded();window.contentView?.layoutSubtreeIfNeeded()}
    }
    func resize(height:CGFloat) {
        window.setContentSize(NSSize(width:PetController.drawerWidth,height:height))
        drawer.setFrameSize(NSSize(width:PetController.drawerWidth,height:height));settle()
    }
    func setTheme(_ name:NSAppearance.Name) {
        theme=name;window.appearance=NSAppearance(named:name)
        window.backgroundColor=background;drawer.layer?.backgroundColor=background.cgColor;settle()
    }
    // MARK: geometry (drawer coordinates, origin bottom-left)
    func rect(_ view:NSView)->CGRect {view.convert(view.bounds,to:drawer)}
    var listRect:CGRect {scroll.frame}
    var cards:[TodoDrawerCardView] {drawer.cardViews}
    var questionCards:[TodoDrawerCardView] {cards.filter{$0.card.asksPreview != nil}}
    var groups:[NSView] {questionCards.map{$0.superview!}}
    var items:[NSView] {cards.map{$0.card.asksPreview != nil ? $0.superview!:$0}}
    func natural(_ item:NSView)->CGFloat {item is TodoDrawerCardView ? 52:item.fittingSize.height}
    func scrollTop() {
        let clip=scroll.contentView,doc=scroll.documentView!
        clip.scroll(to:NSPoint(x:0,y:doc.isFlipped ? 0:max(0,doc.frame.height-clip.bounds.height)));scroll.reflectScrolledClipView(clip);settle()
    }
    func scrollBottom() {
        let clip=scroll.contentView,doc=scroll.documentView!
        clip.scroll(to:NSPoint(x:0,y:doc.isFlipped ? max(0,doc.frame.height-clip.bounds.height):0));scroll.reflectScrolledClipView(clip);settle()
    }
    // MARK: input
    func click(_ view:TodoDrawerCardView) {
        let point=view.convert(CGPoint(x:100,y:26),to:nil)
        let event=NSEvent.mouseEvent(with:.leftMouseDown,location:point,modifierFlags:[],timestamp:0,windowNumber:window.windowNumber,
            context:nil,eventNumber:0,clickCount:1,pressure:1)!
        view.mouseDown(with:event)
    }
    func hover(_ view:TodoDrawerCardView) {
        let event=NSEvent.enterExitEvent(with:.mouseEntered,location:view.convert(CGPoint(x:100,y:26),to:nil),modifierFlags:[],timestamp:0,
            windowNumber:window.windowNumber,context:nil,eventNumber:0,trackingNumber:0,userData:nil)!
        view.mouseEntered(with:event)
    }
    func focusDrawer() {_=window.makeFirstResponder(drawer)}
    // MARK: pixels
    func captureRep(_ view:NSView? = nil)->NSBitmapImageRep {
        settle()
        let target=view ?? drawer
        let rep=target.bitmapImageRepForCachingDisplay(in:target.bounds)!
        appearance.performAsCurrentDrawingAppearance {target.cacheDisplay(in:target.bounds,to:rep)}
        return rep
    }
    /// cacheDisplay draws every NSView.draw(_:) but leaves out the CALayer border of the question groups (their layers are
    /// not attached to the root layer in an unshown window), so the group layers are rendered over it at their frames.
    func drawerRep()->NSBitmapImageRep {
        let rep=captureRep()
        let scale=CGFloat(rep.pixelsWide)/drawer.bounds.width
        let gc=NSGraphicsContext(bitmapImageRep:rep)!
        let ctx=gc.cgContext
        appearance.performAsCurrentDrawingAppearance {
            for group in groups {
                guard let layer=group.layer else {continue}
                ctx.saveGState();ctx.scaleBy(x:scale,y:scale)
                let frame=rect(group);ctx.translateBy(x:frame.minX,y:frame.minY)
                layer.render(in:ctx);ctx.restoreGState()
            }
        }
        return rep
    }
    func capture()->BHPixels {let rep=drawerRep();return BHPixels(rep,scale:CGFloat(rep.pixelsWide)/drawer.bounds.width)}
    func backgroundColorBytes(_ px:BHPixels)->[Int] {px.average(CGPoint(x:2,y:listRect.midY),canvasHeight:drawer.bounds.height).map{Int($0.rounded())}}
}

private func dwFind(_ root:NSView,_ matches:(NSView)->Bool)->NSView? {
    if matches(root) {return root}
    for child in root.subviews {if let found=dwFind(child,matches) {return found}}
    return nil
}

private struct DWLine {let top:CGFloat, bottom:CGFloat, color:[Int]; var thickness:CGFloat {top-bottom}}

/// Horizontal uniform lines (>= 95% of the band within 3/255 of the row's median color, median >= threshold away from the background).
private func dwLines(_ px:BHPixels,canvasHeight:CGFloat,x0:CGFloat,x1:CGFloat,y0:CGFloat,y1:CGFloat,bg:[Int],threshold:Int=14)->[DWLine] {
    let s=px.scale
    let r0=max(0,Int(floor((canvasHeight-y1)*s))),r1=min(px.height-1,Int(ceil((canvasHeight-y0)*s))-1)
    let c0=max(0,Int(x0*s)),c1=min(px.width,Int(x1*s))
    guard r0<=r1,c0<c1 else {return []}
    var hits=[(row:Int,color:[Int])]()
    for row in r0...r1 {
        var channels=[[Int]](repeating:[],count:3)
        for x in c0..<c1 {let i=(row*px.width+x)*4;for c in 0..<3 {channels[c].append(Int(px.data[i+c]))}}
        let median=channels.map{$0.sorted()[$0.count/2]}
        let near=(0..<(c1-c0)).filter{k in (0..<3).allSatisfy{abs(channels[$0][k]-median[$0])<=3}}.count
        guard Double(near)>=0.95*Double(c1-c0),(0..<3).map({abs(median[$0]-bg[$0])}).max()! >= threshold else {continue}
        hits.append((row,median))
    }
    var lines=[DWLine]()
    var start=0
    while start<hits.count {
        var end=start
        while end+1<hits.count && hits[end+1].row==hits[end].row+1 {end+=1}
        let mid=hits[(start+end)/2]
        lines.append(DWLine(top:canvasHeight-CGFloat(hits[start].row)/s,bottom:canvasHeight-CGFloat(hits[end].row+1)/s,color:mid.color))
        start=end+1
    }
    return lines
}

private func dwResolved(_ theme:NSAppearance.Name,_ color:NSColor)->[CGFloat] {
    var out=[CGFloat]()
    NSAppearance(named:theme)!.performAsCurrentDrawingAppearance {
        let c=color.usingColorSpace(.sRGB)!;out=[c.redComponent,c.greenComponent,c.blueComponent,c.alphaComponent]
    }
    return out
}
private func dwLayerColor(_ cg:CGColor?)->[CGFloat]? {
    guard let cg,let c=NSColor(cgColor:cg)?.usingColorSpace(.sRGB) else {return nil}
    return [c.redComponent,c.greenComponent,c.blueComponent,c.alphaComponent]
}
private func dwSame(_ a:[CGFloat]?,_ b:[CGFloat],tolerance:CGFloat=1.5/255)->Bool {
    guard let a,a.count==b.count else {return false}
    return zip(a,b).allSatisfy{abs($0-$1)<=tolerance}
}

private func dwAll(_ root:NSView,_ matches:(NSView)->Bool)->[NSView] {
    (matches(root) ? [root]:[])+root.subviews.flatMap{dwAll($0,matches)}
}

/// The red attention bar of a card, found in the card's own bitmap on its middle row (left 14 pt only): left edge, width, height.
private func dwDetectRail(_ rep:NSBitmapImageRep,_ view:NSView)->(x:CGFloat,width:CGFloat,height:CGFloat)? {
    let scale=CGFloat(rep.pixelsWide)/view.bounds.width,px=BHPixels(rep,scale:scale)
    func isRail(_ x:Int,_ y:Int)->Bool {
        guard x>=0,x<px.width,y>=0,y<px.height else {return false}
        let i=(y*px.width+x)*4
        return px.data[i+3]>200 && abs(Int(px.data[i])-224)+abs(Int(px.data[i+1])-30)+abs(Int(px.data[i+2])-90)<=24
    }
    let mid=Int(view.bounds.height/2*scale)
    guard let first=(0..<Int(14*scale)).first(where:{isRail($0,mid)}) else {return nil}
    var width=0;while isRail(first+width,mid) {width+=1}
    let column=first+width/2
    var top=mid;while isRail(column,top-1) {top-=1}
    var bottom=mid;while isRail(column,bottom+1) {bottom+=1}
    return (CGFloat(first)/scale,CGFloat(width)/scale,CGFloat(bottom-top+1)/scale)
}

private func dwWritePNG(_ rep:NSBitmapImageRep,_ url:URL) {
    try? FileManager.default.createDirectory(at:url.deletingLastPathComponent(),withIntermediateDirectories:true)
    try? rep.representation(using:.png,properties:[:])?.write(to:url)
}

private struct DWIndeterminate:Error, CustomStringConvertible {let description:String}
/// A precondition that only the new selection border can satisfy. On the unchanged code (HEJO_DW_NO_FAIL) this is
/// reported as INDETERMINATE (there is nothing to compare); otherwise it is an ordinary failure.
private func dwPrecondition(_ condition:Bool,_ message:String) throws {
    guard condition else {
        if ProcessInfo.processInfo.environment["HEJO_DW_NO_FAIL"] == "1" {throw DWIndeterminate(description:message)}
        throw TestFailure.assertion(message)
    }
}

@MainActor private var dwResults=[(String,String?)]()
@MainActor private func dwTest(_ id:String,_ body:@MainActor () async throws->Void) async {
    do {try await body();dwResults.append((id,nil));print("\(id) PASS")}
    catch let error as DWIndeterminate {dwResults.append((id,nil));print("\(id) INDETERMINATE: \(error)")}
    catch {dwResults.append((id,"\(error)"));print("\(id) FAIL: \(error)")}
    fflush(stdout)
}
private func dwNote(_ message:String) {print("  \(message)");fflush(stdout)}

@MainActor private func dwCheckLayout(_ r:DWRig,_ label:String) throws {
    r.settle();r.scrollTop()
    let items=r.items,list=r.listRect
    try check(!items.isEmpty,"\(label): no items")
    var total:CGFloat=12
    for (i,item) in items.enumerated() {
        let natural=r.natural(item),height=r.rect(item).height
        try check(abs(height-natural)<=1,"\(label): item \(i) height \(height) natural \(natural)")
        total+=natural+(i>0 ? 7:0)
    }
    try check(abs(r.rect(items[0]).maxY-(list.maxY-6))<=1,"\(label): first item top \(r.rect(items[0]).maxY) expected \(list.maxY-6)")
    for i in 1..<max(1,items.count) {
        let gap=r.rect(items[i-1]).minY-r.rect(items[i]).maxY
        try check(abs(gap-7)<=1,"\(label): gap \(i) is \(gap)")
    }
    if total<list.height-2 {
        let below=r.rect(items.last!).minY-list.minY
        try check(abs(below-(list.height-total+6))<=1.5,"\(label): spare space below last item \(below) expected \(list.height-total+6)")
    } else {
        r.scrollBottom()
        let below=r.rect(items.last!).minY-list.minY
        try check(abs(below-6)<=1,"\(label): bottom of list shows last item (gap \(below))")
        r.scrollTop()
    }
}

@MainActor func drawerCardTests(_ args:[String]) async throws {
    let env=ProcessInfo.processInfo.environment
    let output=URL(fileURLWithPath:args[2]).appendingPathComponent("evidence")
    try FileManager.default.createDirectory(at:output,withIntermediateDirectories:true)
    let recordDirectory=env["HEJO_DW_RECORD"].map{URL(fileURLWithPath:$0)}
    let baselineDirectory=env["HEJO_DW_BASELINE_DIR"].map{URL(fileURLWithPath:$0)}
    let themes:[NSAppearance.Name]=[.darkAqua,.aqua]
    func themeName(_ t:NSAppearance.Name)->String {t == .darkAqua ? "dark":"light"}
    let standard=[DWQuestion(rows:2),DWQuestion(rows:1)]
    func rig(_ theme:NSAppearance.Name,height:CGFloat=700,questions:[DWQuestion]? = nil,deadline:Bool=true) throws->DWRig {
        try DWRig(theme:theme,height:height,questions:questions ?? standard,deadline:deadline)
    }

    // AT-DW-01 each item takes only its natural height, sits at the top, and the spare space is blank below.
    await dwTest("AT-DW-01") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            try check(r.cards.count==3 && r.questionCards.count==2,"fixture shape \(r.cards.count)")
            try dwCheckLayout(r,"AT-DW-01 \(themeName(theme))")
            try check(abs(r.rect(r.items.first{$0 is TodoDrawerCardView}!).height-52)<=0.5,"AT-DW-01 deadline card is 52")
        }
    }
    // AT-DW-02 the first group's border lines sit one natural height apart; nothing is drawn below the list.
    await dwTest("AT-DW-02") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            r.scrollTop()
            let rep=r.drawerRep();dwWritePNG(rep,output.appendingPathComponent("\(themeName(theme))-layout.png"))
            let px=BHPixels(rep,scale:CGFloat(rep.pixelsWide)/r.drawer.bounds.width),bg=r.backgroundColorBytes(px),list=r.listRect,g=r.groups[0],gr=r.rect(g)
            let lines=dwLines(px,canvasHeight:r.drawer.bounds.height,x0:gr.minX+14,x1:gr.minX+120,y0:gr.minY-4,y1:gr.maxY+4,bg:bg)
            try check(lines.count==2,"AT-DW-02 \(themeName(theme)): \(lines.count) border lines near the first group (group \(gr), lines \(lines.map{"\($0.top)..\($0.bottom) \($0.color)"}), background \(bg))")
            let natural=g.fittingSize.height
            try check(abs((lines[0].top-lines[1].bottom)-natural)<=1.5,"AT-DW-02 \(themeName(theme)): border lines \(lines[0].top-lines[1].bottom) apart, natural \(natural)")
            let last=r.rect(r.items.last!)
            let blank=dwLines(px,canvasHeight:r.drawer.bounds.height,x0:2,x1:r.drawer.bounds.width-2,y0:list.minY,y1:last.minY-2,bg:bg,threshold:3)
            try check(last.minY-list.minY>20 && blank.isEmpty,"AT-DW-02 \(themeName(theme)): blank space below the last item (\(last.minY-list.minY)pt, \(blank.count) lines)")
        }
    }
    // AT-DW-03 content taller than the list: same item heights, scrolls to both ends.
    await dwTest("AT-DW-03") {
        let r=try rig(.aqua,questions:Array(repeating:DWQuestion(rows:1),count:8),deadline:false);defer{r.close()}
        let total=r.items.map{r.natural($0)}.reduce(0,+)+12+7*CGFloat(r.items.count-1)
        try check(total>r.listRect.height,"AT-DW-03 fixture is taller than the list (\(total) vs \(r.listRect.height))")
        try dwCheckLayout(r,"AT-DW-03")
        r.scrollTop();try check(r.rect(r.items.first!).maxY<=r.listRect.maxY+0.5 && r.rect(r.items.first!).minY>=r.listRect.minY,"AT-DW-03 first item visible at the top")
        r.scrollBottom();try check(r.rect(r.items.last!).minY>=r.listRect.minY-0.5 && r.rect(r.items.last!).maxY<=r.listRect.maxY+0.5,"AT-DW-03 last item visible at the bottom")
    }
    // AT-DW-04 one card; filter round trip; expand/collapse; window height changes.
    await dwTest("AT-DW-04") {
        let r=try rig(.aqua,questions:[DWQuestion(rows:1)],deadline:false);defer{r.close()}
        try dwCheckLayout(r,"AT-DW-04 (a) one card")
        try r.install(questions:[DWQuestion(rows:2),DWQuestion(rows:1,waiting:3,answered:2)],deadline:true)
        try dwCheckLayout(r,"AT-DW-04 baseline set")
        r.controller.drawerFilter = .question;r.show();try dwCheckLayout(r,"AT-DW-04 (b) question filter")
        r.controller.drawerFilter = .all;r.show();try dwCheckLayout(r,"AT-DW-04 (b) all again")
        @MainActor func button(_ prefix:String)->HejoButton? {dwFind(r.drawer){($0 as? HejoButton)?.title.hasPrefix(prefix) == true} as? HejoButton}
        guard let more=button("질문 ") else {throw TestFailure.assertion("AT-DW-04 (c) no more-questions button")}
        more.performClick(nil);r.settle();try dwCheckLayout(r,"AT-DW-04 (c) more questions")
        guard let fold=button("▸ 답한 질문") else {throw TestFailure.assertion("AT-DW-04 (c) no fold button")}
        fold.performClick(nil);r.settle();try dwCheckLayout(r,"AT-DW-04 (c) answered expanded")
        guard let unfold=button("▾ 답한 질문") else {throw TestFailure.assertion("AT-DW-04 (c) no unfold button")}
        unfold.performClick(nil);r.settle();try dwCheckLayout(r,"AT-DW-04 (c) answered collapsed")
        for height:CGFloat in [400,900,700] {r.resize(height:height);try dwCheckLayout(r,"AT-DW-04 (d) height \(height)")}
    }
    // AT-DW-05 selecting a question card: its group border becomes the accent color, 2 pt; the background stays.
    await dwTest("AT-DW-05") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            r.scrollTop()
            let before=r.capture(),bg=r.backgroundColorBytes(before)
            let first=r.questionCards[0]
            r.click(first);r.scrollTop()
            let g0=r.groups[0],g1=r.groups[1]   // the click rebuilt the groups
            let after=r.capture(),name=themeName(theme)
            try check(r.selectedID==first.card.id,"AT-DW-05 \(name): drawer selection is the clicked card")
            try check(g0.layer?.borderWidth==2 && dwSame(dwLayerColor(g0.layer?.borderColor),dwResolved(theme,.controlAccentColor)),"AT-DW-05 \(name): first group border \(String(describing:g0.layer?.borderWidth)) accent")
            try check(g1.layer?.borderWidth==1 && dwSame(dwLayerColor(g1.layer?.borderColor),dwResolved(theme,.separatorColor)),"AT-DW-05 \(name): second group border stays separator 1pt")
            let rect0=r.rect(g0),rect1=r.rect(g1),canvas=r.drawer.bounds.height
            let top=dwLines(after,canvasHeight:canvas,x0:rect0.minX+14,x1:rect0.minX+120,y0:rect0.maxY-3,y1:rect0.maxY+1,bg:bg)
            let accent=dwResolved(theme,.controlAccentColor).prefix(3).map{Int(($0*255).rounded())}
            try check(top.count==1 && abs(top[0].thickness-2)<=0.6 && zip(top[0].color,accent).allSatisfy{abs($0-$1)<=8},"AT-DW-05 \(name): bitmap top border \(top.map{"\($0.thickness)pt \($0.color)"}) vs accent \(accent)")
            try check(after.maxDifference(before,in:rect0.insetBy(dx:6,dy:6),canvasHeight:canvas)<=2,"AT-DW-05 \(name): first group inside unchanged")
            try check(after.maxDifference(before,in:rect1,canvasHeight:canvas)<=2,"AT-DW-05 \(name): second group unchanged")
            dwWritePNG(r.drawerRep(),output.appendingPathComponent("\(name)-selected.png"))
            r.selectedID=nil;r.show()
            dwWritePNG(r.drawerRep(),output.appendingPathComponent("\(name)-plain.png"))
        }
    }
    // AT-DW-06 arrow keys: exactly one accent group, always the card that drawerSelectedID names.
    await dwTest("AT-DW-06") {
        let r=try rig(.aqua);defer{r.close()}
        r.focusDrawer()
        try check(r.window.firstResponder===r.drawer,"AT-DW-06 drawer is first responder")
        @MainActor func verify(_ step:String,expect:Int) throws {
            let cards=r.cards,id=cards[expect].card.id
            try check(r.selectedID==id,"AT-DW-06 \(step): selection \(String(describing:r.selectedID)) expected \(id)")
            let accent=r.questionCards.filter{$0.superview?.layer?.borderWidth==2}
            try check(accent.count==1 && accent[0].card.id==id,"AT-DW-06 \(step): \(accent.count) accent groups \(accent.map(\.card.id))")
            let others=r.questionCards.filter{$0.card.id != id}
            try check(others.allSatisfy{$0.superview?.layer?.borderWidth==1 && dwSame(dwLayerColor($0.superview?.layer?.borderColor),dwResolved(.aqua,.separatorColor))},"AT-DW-06 \(step): previous group back to the normal border")
        }
        // Order is deadline, q1, q2. Start with a question card as the selected one.
        r.click(r.questionCards[0]);r.focusDrawer()
        r.drawer.moveDown(nil);try verify("down to second",expect:2)
        r.drawer.moveUp(nil);try verify("up to first",expect:1)
        r.drawer.moveDown(nil);try verify("down again",expect:2)
    }
    // AT-DW-07 clearing the selection returns every group to the normal border.
    await dwTest("AT-DW-07") {
        let r=try rig(.darkAqua);defer{r.close()}
        r.scrollTop()
        let before=r.capture()
        r.click(r.questionCards[0])
        try dwPrecondition(r.groups.contains{$0.layer?.borderWidth==2},"AT-DW-07 selection draws an accent group first (nothing to clear)")
        r.selectedID=nil;r.show();r.scrollTop()
        try check(r.groups.allSatisfy{$0.layer?.borderWidth==1 && dwSame(dwLayerColor($0.layer?.borderColor),dwResolved(.darkAqua,.separatorColor))},"AT-DW-07 no accent group without a selection")
        try check(r.capture().maxDifference(before,canvasHeight:r.drawer.bounds.height)<=2,"AT-DW-07 bitmap equals the unselected one")
    }
    // AT-DW-08 deadline cards and unselected question heads draw exactly as before.
    await dwTest("AT-DW-08") {
        var compared=0
        for theme in themes {
            let name=themeName(theme)
            for state in ["plain","selected","hover"] {
                let r=try rig(theme);defer{r.close()}
                @MainActor func target(_ kind:String)->TodoDrawerCardView {kind == "deadline" ? r.cards.first{$0.card.asksPreview==nil}!:r.questionCards[0]}
                for kind in ["deadline","question-head"] {
                    r.selectedID=nil;r.show()
                    let view0=target(kind == "deadline" ? "deadline":"question")
                    if state == "selected" {r.click(view0)} else if state == "hover" {r.hover(view0)}
                    let view=target(kind == "deadline" ? "deadline":"question")
                    if state == "hover" && view !== view0 {r.hover(view)}
                    let rep=r.captureRep(view),file="\(name)-\(kind)-\(state).png"
                    if let recordDirectory {dwWritePNG(rep,recordDirectory.appendingPathComponent(file))}
                    if kind == "question-head" {
                        guard let bar=dwDetectRail(rep,view) else {throw TestFailure.assertion("AT-DW-08 \(file): no attention bar")}
                        try check(abs(bar.width-3)<=0.5 && abs(bar.height-(view.bounds.height-20))<=1.5,"AT-DW-08 \(file): bar \(bar.width)x\(bar.height) expected 3x\(view.bounds.height-20)")
                    }
                    if let baselineDirectory {
                        let data=try Data(contentsOf:baselineDirectory.appendingPathComponent(file))
                        guard let old=NSBitmapImageRep(data:data) else {throw TestFailure.assertion("AT-DW-08 unreadable baseline \(file)")}
                        let scale=CGFloat(rep.pixelsWide)/view.bounds.width
                        // The bars move with REQ-DW-03, so a question head is compared right of the bar column (x >= 12);
                        // the bar itself is checked below for color, width and height.
                        let region:CGRect?=kind == "question-head" ? CGRect(x:12,y:0,width:view.bounds.width-12,height:view.bounds.height):nil
                        let difference=BHPixels(rep,scale:scale).maxDifference(BHPixels(old,scale:scale),in:region,canvasHeight:view.bounds.height)
                        try check(difference<=2,"AT-DW-08 \(file) differs from the recorded pixels by \(difference)/255")
                        compared+=1
                    }
                }
            }
        }
        dwNote(baselineDirectory == nil ? "AT-DW-08 pixel comparison skipped (no HEJO_DW_BASELINE_DIR)":"AT-DW-08 compared \(compared) card renders")
    }
    // AT-DW-09 the accent follows dark -> light -> dark.
    await dwTest("AT-DW-09") {
        let r=try rig(.darkAqua);defer{r.close()}
        r.click(r.questionCards[0])
        for theme:NSAppearance.Name in [.darkAqua,.aqua,.darkAqua] {
            r.setTheme(theme);await pause(0.05);r.settle()
            let layer=r.groups[0].layer
            try dwPrecondition(layer?.borderWidth==2,"AT-DW-09 \(themeName(theme)): selected group border width \(String(describing:layer?.borderWidth)) (no accent border to follow the mode)")
            try check(dwSame(dwLayerColor(layer?.borderColor),dwResolved(theme,.controlAccentColor)),"AT-DW-09 \(themeName(theme)): border color \(String(describing:dwLayerColor(layer?.borderColor))) accent \(dwResolved(theme,.controlAccentColor))")
            try check(dwSame(dwLayerColor(r.groups[1].layer?.borderColor),dwResolved(theme,.separatorColor)),"AT-DW-09 \(themeName(theme)): other group follows separator")
        }
    }
    // AT-DW-10 only the selected card view reports itself as selected to assistive technology.
    await dwTest("AT-DW-10") {
        let r=try rig(.aqua);defer{r.close()}
        r.click(r.questionCards[0])
        @MainActor func selectedIDs()->[String] {r.cards.filter{$0.isAccessibilitySelected()}.map(\.card.id)}
        try check(selectedIDs()==[r.questionCards[0].card.id],"AT-DW-10 question card selected: \(selectedIDs())")
        let deadline=r.cards.first{$0.card.asksPreview==nil}!
        r.click(deadline)
        try check(selectedIDs()==[deadline.card.id] || selectedIDs()==[r.cards.first{$0.card.asksPreview==nil}!.card.id],"AT-DW-10 deadline card selected: \(selectedIDs())")
        r.selectedID=nil;r.show()
        try check(selectedIDs().isEmpty,"AT-DW-10 nothing selected: \(selectedIDs())")
    }

    // AT-DW-12/13/14: every vertical bar starts 6 pt inside its card's or group's border (x = 12 in drawer coordinates).
    struct Measure {var name:String,x:CGFloat,width:CGFloat?,expect:CGFloat}
    @MainActor func measure(_ r:DWRig)->[Measure] {
        var out=[Measure]()
        for card in r.cards where card.card.urgent {
            let local=dwDetectRail(r.captureRep(card),card)
            out.append(Measure(name:"bar of \(card.card.id)",x:local.map{r.rect(card).minX+$0.x} ?? -1,width:local?.width,expect:12))
        }
        let lines=dwAll(r.drawer){String(describing:type(of:$0)).hasSuffix("DrawerQuestionLine")}
        for (i,line) in lines.enumerated() {
            let rail=line.subviews[0],label=line.subviews[1]
            out.append(Measure(name:"question line \(i) bar",x:r.rect(rail).minX,width:r.rect(rail).width,expect:12))
            out.append(Measure(name:"question line \(i) text",x:r.rect(label).minX,width:nil,expect:19))
        }
        for (i,progress) in dwAll(r.drawer,{($0 as? NSTextField)?.stringValue.hasPrefix("━") == true}).enumerated() {
            out.append(Measure(name:"remaining count \(i)",x:r.rect(progress).minX,width:nil,expect:12))
        }
        return out
    }
    @MainActor func verifyBars(_ r:DWRig,_ label:String) throws {
        let values=measure(r)
        try check(values.filter{$0.name.hasPrefix("bar of")}.count==3 && values.filter{$0.name.hasSuffix(" bar")}.count==3
                  && values.filter{$0.name.hasPrefix("remaining")}.count==2,"\(label): fixture shape \(values.map(\.name))")
        for m in values {
            try check(abs(m.x-m.expect)<=0.5 && (m.width.map{abs($0-3)<=0.5} ?? true),"\(label): \(m.name) starts at x=\(m.x) width \(String(describing:m.width)), expected x=\(m.expect) width 3")
        }
        // Bitmap: the pixel column just left of each bar differs from the one just inside it.
        let px=r.capture(),canvas=r.drawer.bounds.height
        for m in values where m.width != nil {
            let item:CGRect
            if m.name.hasPrefix("bar of") {item=r.rect(r.cards.first{"bar of \($0.card.id)" == m.name}!)}
            else {item=r.rect(dwAll(r.drawer){String(describing:type(of:$0)).hasSuffix("DrawerQuestionLine")}[Int(m.name.split(separator:" ")[2])!])}
            let y=item.midY,left=px.average(CGPoint(x:m.x-1,y:y),canvasHeight:canvas),right=px.average(CGPoint(x:m.x+1.5,y:y),canvasHeight:canvas)
            try check(bhMaxChannel(left,right)>=20,"\(label): \(m.name) bitmap edge at x=\(m.x): left \(left) right \(right)")
        }
    }
    var railValues=[String:[CGFloat]]()
    await dwTest("AT-DW-12") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            r.scrollTop()
            try verifyBars(r,"AT-DW-12 \(themeName(theme))")
            railValues[themeName(theme)]=measure(r).map(\.x)
        }
    }
    await dwTest("AT-DW-13") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            r.scrollTop()
            let before=measure(r).map(\.x)
            r.click(r.questionCards[0]);r.scrollTop()
            try check(r.groups.contains{$0.layer?.borderWidth==2},"AT-DW-13 \(themeName(theme)): first group selected")
            try verifyBars(r,"AT-DW-13 \(themeName(theme)) selected")
            try check(measure(r).map(\.x)==before,"AT-DW-13 \(themeName(theme)): bars did not move with the 2 pt border")
        }
    }
    // AT-DW-14 header photo/status/time frames, group frames, row buttons, deadline card unchanged against the pre-REQ-DW-03 record.
    await dwTest("AT-DW-14") {
        for theme in themes {
            let r=try rig(theme);defer{r.close()}
            r.scrollTop()
            var geometry=[String:[CGFloat]]()
            func box(_ rect:CGRect)->[CGFloat] {[rect.minX,rect.minY,rect.width,rect.height]}
            for (i,card) in r.questionCards.enumerated() {
                geometry["group \(i)"]=box(r.rect(card.superview!))
                geometry["head \(i) photo"]=box(card.convert(card.avatarRect,to:r.drawer))
                geometry["head \(i) status"]=box(card.convert(card.statusTextRect,to:r.drawer))
                geometry["head \(i) card"]=box(r.rect(card))
                if let trailing=card.trailingTextRect {geometry["head \(i) time"]=box(card.convert(trailing,to:r.drawer))}
            }
            geometry["deadline card"]=box(r.rect(r.cards.first{$0.card.asksPreview==nil}!))
            for (i,line) in dwAll(r.drawer,{String(describing:type(of:$0)).hasSuffix("DrawerQuestionLine")}).enumerated() {
                geometry["row \(i) buttons"]=box(r.rect(line.subviews[2]));geometry["row \(i)"]=box(r.rect(line))
            }
            let file="geometry-\(themeName(theme)).json"
            if let railRecord=env["HEJO_DW_RAIL_RECORD"].map({URL(fileURLWithPath:$0)}) {
                try FileManager.default.createDirectory(at:railRecord,withIntermediateDirectories:true)
                try JSONSerialization.data(withJSONObject:geometry.mapValues{$0.map{Double($0)}},options:[.sortedKeys,.prettyPrinted]).write(to:railRecord.appendingPathComponent(file))
                dwWritePNG(r.drawerRep(),railRecord.appendingPathComponent("\(themeName(theme))-drawer.png"))
            }
            if let railBaseline=env["HEJO_DW_RAIL_BASELINE_DIR"].map({URL(fileURLWithPath:$0)}) {
                let old=try JSONSerialization.jsonObject(with:Data(contentsOf:railBaseline.appendingPathComponent(file))) as! [String:[Double]]
                try check(Set(old.keys)==Set(geometry.keys),"AT-DW-14 \(themeName(theme)): same set of frames (\(Set(old.keys).symmetricDifference(Set(geometry.keys))))")
                for (name,values) in geometry {
                    try check(zip(old[name]!,values).allSatisfy{abs($0-Double($1))<=0.5},"AT-DW-14 \(themeName(theme)): \(name) is \(values), recorded \(old[name]!)")
                }
            } else {dwNote("AT-DW-14 \(themeName(theme)) geometry comparison skipped (no HEJO_DW_RAIL_BASELINE_DIR)")}
        }
    }

    let failures=dwResults.filter{$0.1 != nil}
    print("AT-DW SUMMARY \(dwResults.count-failures.count)/\(dwResults.count) PASS"+(failures.isEmpty ? "":" FAIL: "+failures.map(\.0).joined(separator:",")))
    if env["HEJO_DW_NO_FAIL"] != "1" && !failures.isEmpty {
        throw TestFailure.assertion("drawer card acceptance failed: "+failures.map{"\($0.0): \($0.1 ?? "")"}.joined(separator:"; "))
    }
}
