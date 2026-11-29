import AppKit

// HEJO-BUTTON-HOVER acceptance tests (AT-BH-01 ... AT-BH-11).
// Run: .build/app-tests --button-hover <output directory>
//   HEJO_BH_RECORD=<dir>        write settled reference PNGs (baseline recording)
//   HEJO_BH_BASELINE_DIR=<dir>  compare settled reference pixels to recorded baseline PNGs (AT-BH-05)
// Build with -D HEJO_BH_BASELINE to compile against the pre-change HejoButton.
#if HEJO_BH_BASELINE
extension HejoButton {
    var reduceMotion:()->Bool {get {{false}} set {}}
    var transitionRunning:Bool {false}
}
#endif

struct BHPixels {
    let width:Int, height:Int, scale:CGFloat, data:[UInt8]
    init(_ rep:NSBitmapImageRep, scale:CGFloat) {
        let image=rep.cgImage!,w=image.width,h=image.height
        width=w;height=h;self.scale=scale
        var bytes=[UInt8](repeating:0,count:w*h*4)
        bytes.withUnsafeMutableBytes {
            let context=CGContext(data:$0.baseAddress,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                space:CGColorSpace(name:CGColorSpace.sRGB)!,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
        }
        data=bytes
    }
    /// Average sRGB (0...255) of a 3x3 pixel block centered on a canvas point (points, origin bottom-left).
    func average(_ point:CGPoint,canvasHeight:CGFloat)->[Double] {
        let cx=Int(point.x*scale),cy=Int((canvasHeight-point.y)*scale)
        var sum=[0.0,0.0,0.0]
        for dy in -1...1 {for dx in -1...1 {
            let x=min(max(cx+dx,0),width-1),y=min(max(cy+dy,0),height-1),i=(y*width+x)*4
            for c in 0..<3 {sum[c]+=Double(data[i+c])}
        }}
        return sum.map{$0/9}
    }
    /// Largest channel difference inside a canvas-point rectangle (nil = everything).
    func maxDifference(_ other:BHPixels,in rect:CGRect?=nil,canvasHeight:CGFloat)->Int {
        guard width==other.width,height==other.height else {return 255}
        var x0=0,x1=width,y0=0,y1=height
        if let rect {
            x0=max(0,Int(floor(rect.minX*scale)));x1=min(width,Int(ceil(rect.maxX*scale)))
            y0=max(0,Int(floor((canvasHeight-rect.maxY)*scale)));y1=min(height,Int(ceil((canvasHeight-rect.minY)*scale)))
        }
        var worst=0
        for y in y0..<y1 {for x in x0..<x1 {
            let i=(y*width+x)*4
            for c in 0..<4 {worst=max(worst,abs(Int(data[i+c])-Int(other.data[i+c])))}
        }}
        return worst
    }
}
func bhDistance(_ a:[Double],_ b:[Double])->Double {sqrt(zip(a,b).map{($0-$1)*($0-$1)}.reduce(0,+))}
func bhMaxChannel(_ a:[Double],_ b:[Double])->Double {zip(a,b).map{abs($0-$1)}.max() ?? 0}

struct BHSample {
    let time:Double, pixels:BHPixels, background:[[Double]]
}

/// Stand-in for AppKit tracking: walks every tracking area under the row and sends the owner the
/// same enter/exit events AppKit would, with the pointer location in window coordinates.
@MainActor final class BHRig {
    let window:NSWindow, canvas:NSView, controls:QuestionControls, buttons:[HejoButton]
    let appearance:NSAppearance, theme:NSAppearance.Name, circles:Bool
    var scale:CGFloat=2
    private var eventNumber=0
    private var inside=[ObjectIdentifier:Bool]()
    private(set) var pointer:NSPoint?
    var savedFrames:URL?, frameLabel=""
    private var framesToSave=[NSBitmapImageRep]()
    var canvasHeight:CGFloat {canvas.bounds.height}
    static func descendants(_ root:NSView)->[NSView] {[root]+root.subviews.flatMap(descendants)}
    init(theme:NSAppearance.Name,circles:Bool,controller:ConversationController,key:ConversationKey,row:QuestionRow,enabled:Bool=true) {
        self.theme=theme;self.circles=circles
        appearance=NSAppearance(named:theme)!
        window=NSWindow(contentRect:NSRect(x:0,y:0,width:310,height:60),styleMask:.borderless,backing:.buffered,defer:false)
        window.isReleasedWhenClosed=false
        canvas=NSView(frame:window.frame);window.contentView=canvas
        window.appearance=appearance;canvas.appearance=appearance
        window.isOpaque=true;canvas.wantsLayer=true
        window.backgroundColor=NSColor(white:theme == .darkAqua ? 0.14:0.97,alpha:1)
        canvas.layer?.backgroundColor=window.backgroundColor.cgColor
        controls=QuestionControls(row,key:key,controller:controller,circles:circles,onEdit:{_ in},choose:{_,_ in})
        canvas.addSubview(controls);controls.frame=CGRect(origin:CGPoint(x:8,y:8),size:controls.fittingSize);controls.layoutSubtreeIfNeeded()
        buttons=controls.line.arrangedSubviews.compactMap{$0 as? HejoButton}
        for button in buttons {button.isEnabled=enabled}
        refreshTracking()
        scale=CGFloat(capture().width)/canvas.bounds.width
    }
    deinit {
        MainActor.assumeIsolated {
            window.orderOut(nil)
            if let savedFrames {
                for (index, rep) in framesToSave.enumerated() {
                    let name="\(frameLabel)-\(String(format:"%03d",index+1)).png"
                    try? rep.representation(using:.png,properties:[:])?.write(to:savedFrames.appendingPathComponent(name))
                }
            }
        }
    }
    func refreshTracking() {
        controls.layoutSubtreeIfNeeded()
        for view in Self.descendants(controls) {view.updateTrackingAreas()}
    }
    // MARK: geometry (canvas coordinates == window coordinates)
    func frame(_ i:Int)->CGRect {buttons[i].convert(buttons[i].bounds,to:canvas)}
    var rowRect:CGRect {buttons.map{$0.convert($0.bounds,to:canvas)}.reduce(CGRect.null){$0.union($1)}}
    func center(_ i:Int)->NSPoint {NSPoint(x:frame(i).midX,y:frame(i).midY)}
    func gap(_ i:Int)->NSPoint {NSPoint(x:(frame(i).maxX+frame(i+1).minX)/2,y:frame(i).midY)}
    func above(_ x:CGFloat? = nil)->NSPoint {NSPoint(x:x ?? rowRect.midX,y:rowRect.maxY+10)}
    // MARK: pointer replay
    private func area(_ area:NSTrackingArea,of view:NSView)->NSRect {
        area.options.contains(.inVisibleRect) ? view.convert(clipped(view),to:nil):view.convert(area.rect,to:nil)
    }
    /// The view's bounds clipped by its ancestors. `visibleRect` is not meaningful in a window that is not on screen.
    private func clipped(_ view:NSView)->NSRect {
        var rect=view.bounds,current=view
        while let parent=current.superview {rect=current.convert(rect,to:parent).intersection(parent.bounds);current=parent}
        return view.convert(rect,from:current)
    }
    private func send(_ type:NSEvent.EventType,_ trackingArea:NSTrackingArea,at point:NSPoint) {
        eventNumber+=1
        let event=NSEvent.enterExitEvent(with:type,location:point,modifierFlags:[],timestamp:ProcessInfo.processInfo.systemUptime,
            windowNumber:window.windowNumber,context:nil,eventNumber:eventNumber,trackingNumber:0,
            userData:Unmanaged.passUnretained(trackingArea).toOpaque())!
        guard let owner=trackingArea.owner as? NSResponder else {return}
        if type == .mouseEntered {owner.mouseEntered(with:event)} else {owner.mouseExited(with:event)}
    }
    func move(to point:NSPoint) {
        var exits:[NSTrackingArea]=[],enters:[NSTrackingArea]=[],next=[ObjectIdentifier:Bool]()
        for view in Self.descendants(controls) {
            for tracking in view.trackingAreas where tracking.options.contains(.mouseEnteredAndExited) {
                let now=area(tracking,of:view).contains(point),was=inside[ObjectIdentifier(tracking)] ?? false
                next[ObjectIdentifier(tracking)]=now
                if was && !now {exits.append(tracking)} else if !was && now {enters.append(tracking)}
            }
        }
        inside=next;pointer=point
        for tracking in exits {send(.mouseExited,tracking,at:point)}
        for tracking in enters {send(.mouseEntered,tracking,at:point)}
    }
    // MARK: sampling
    private func captureFrame()->(time:Double, image:NSBitmapImageRep) {
        let rep=canvas.bitmapImageRepForCachingDisplay(in:canvas.bounds)!
        var time=0.0
        appearance.performAsCurrentDrawingAppearance {
            time=ProcessInfo.processInfo.systemUptime
            canvas.cacheDisplay(in:canvas.bounds,to:rep)
        }
        return (time,rep)
    }
    func captureRep()->NSBitmapImageRep {captureFrame().image}
    private func pixels(_ rep:NSBitmapImageRep)->BHPixels {
        // Save the actual bitmap after this rig has finished recording its transitions.
        if savedFrames != nil {framesToSave.append(rep)}
        return BHPixels(rep,scale:CGFloat(rep.pixelsWide)/canvas.bounds.width)
    }
    func capture()->BHPixels {pixels(captureRep())}
    /// Plain background of a button: inner left edge on the horizontal midline, away from text and icon.
    func background(_ pixels:BHPixels,_ i:Int)->[Double] {
        pixels.average(CGPoint(x:frame(i).minX+3.5,y:frame(i).midY),canvasHeight:canvasHeight)
    }
    func settle(_ seconds:Double=0.5) async {await pause(seconds)}
    /// Capture on the same run loop as the button's animation timer. A late tick
    /// produces one real frame with its render time. Due actions run before capture.
    func record(_ seconds:Double,from start:Double,actions:[(Double,()->Void)]=[]) async->[BHSample] {
        await withCheckedContinuation { done in
            var pending=actions.sorted{$0.0<$1.0},out=[BHSample]()
            let takeFrame: @MainActor (Timer)->Void = { [self] timer in
                while let next=pending.first,ProcessInfo.processInfo.systemUptime-start>=next.0 {
                    pending.removeFirst()
                    next.1()
                }
                let frame=captureFrame(),time=frame.time-start
                let pixels=pixels(frame.image)
                out.append(BHSample(time:time,pixels:pixels,background:buttons.indices.map{background(pixels,$0)}))
                if time>=seconds && pending.isEmpty {
                    timer.invalidate()
                    done.resume(returning:out)
                }
            }
            let timer=Timer(timeInterval:1.0/60,repeats:true) { timer in
                MainActor.assumeIsolated {takeFrame(timer)}
            }
            timer.fire()
            if timer.isValid {RunLoop.main.add(timer,forMode:.common)}
        }
    }
    func tones()->[HejoButton.Tone] {buttons.map(\.tone)}
}

@MainActor private var bhResults=[(String,String?)]()
@MainActor private func bhTest(_ id:String,_ body:() async throws->Void) async {
    if let only=ProcessInfo.processInfo.environment["HEJO_BH_ONLY"],!only.split(separator:",").contains(where:{$0 == id}) {return}
    do {try await body();bhResults.append((id,nil));print("\(id) PASS")}
    catch {bhResults.append((id,"\(error)"));print("\(id) FAIL: \(error)")}
    fflush(stdout)
}
private func bhFail(_ message:String)->TestFailure {TestFailure.assertion(message)}

@MainActor private struct BHConfig {
    let theme:NSAppearance.Name, circles:Bool
    var key:String {"\(theme == .darkAqua ? "dark":"light")-\(circles ? "circle":"pill")"}
}

@MainActor private final class BHRefs {
    var pixels=[String:BHPixels]()
    var rig:BHRig
    init(rig:BHRig) {self.rig=rig}
    func background(_ state:String,_ i:Int)->[Double] {rig.background(pixels[state]!,i)}
}

@MainActor func buttonHoverTests(_ args:[String]) async throws {
    let env=ProcessInfo.processInfo.environment
    let output=URL(fileURLWithPath:args[2]);let frames=output.appendingPathComponent("frames")
    try FileManager.default.createDirectory(at:frames,withIntermediateDirectories:true)
    let directory=FileManager.default.temporaryDirectory.appendingPathComponent("hejo-bh-"+UUID().uuidString)
    defer {try? FileManager.default.removeItem(at:directory)}
    let store=try LocalStore(directory:directory,historyMode:true)
    let client=GateClient(store:store,credentials:MemoryCredentials()),controller=try testConversation(client:client)
    defer {controller.stop();client.stop()}
    let json="""
    {"msg_id":"bh-q","text":"질문","buttons":[
     {"id":"std:approve","label":"승인","kind":"reply","style":"primary","role":"approve","icon":"circle","primary":true,"accent":"green"},
     {"id":"std:reject","label":"거절","kind":"reply","style":"default","role":"reject","icon":"xmark","primary":false,"accent":"blue"},
     {"id":"std:comment","label":"의견","kind":"reply","style":"default","role":"comment","icon":"pencil","primary":false,"accent":"blue"},
     {"id":"std:confirm","label":"확인","kind":"reply","style":"default","role":"confirm","icon":"checkmark","primary":false,"accent":"blue"}]}
    """
    let row=try JSONDecoder().decode(QuestionRow.self,from:Data(json.utf8))
    let key=ConversationKey(employee:"fixture",thread:"bh-thread")
    let configs=[NSAppearance.Name.aqua,.darkAqua].flatMap{theme in [false,true].map{BHConfig(theme:theme,circles:$0)}}
    func rig(_ config:BHConfig,enabled:Bool=true)->BHRig {
        BHRig(theme:config.theme,circles:config.circles,controller:controller,key:key,row:row,enabled:enabled)
    }
    let recordDirectory=env["HEJO_BH_RECORD"].map{URL(fileURLWithPath:$0)}
    if let recordDirectory {try FileManager.default.createDirectory(at:recordDirectory,withIntermediateDirectories:true)}
    let canvasHeight:CGFloat=60
    // Settled reference states, taken after 0.5 s of waiting in the code under test.
    var refCache=[String:BHRefs]()
    func refs(_ config:BHConfig) async->BHRefs {
        if let cached=refCache[config.key] {return cached}
        let r=rig(config),result=BHRefs(rig:r)
        func take(_ name:String) {
            let rep=r.captureRep()
            result.pixels[name]=BHPixels(rep,scale:CGFloat(rep.pixelsWide)/r.canvas.bounds.width)
            if let recordDirectory,["idle","approve","reject","comment","confirm"].contains(name) {
                try? rep.representation(using:.png,properties:[:])?.write(to:recordDirectory.appendingPathComponent("\(config.theme == .darkAqua ? "darkAqua":"aqua")-\(config.circles ? "circle":"pill")-\(name).png"))
            }
        }
        take("idle")
        for (i,name) in ["approve","reject","comment","confirm"].enumerated() {
            r.move(to:r.center(i));await r.settle();take(name)
        }
        r.move(to:r.above());await r.settle();take("idle-again")
        r.move(to:r.gap(0));await r.settle();take("gap")
        r.move(to:r.above());await r.settle()
        refCache[config.key]=result
        return result
    }
    /// Blue-fill sample: moved more than 4/255 from the outline look toward the blue look.
    func blueFill(_ sample:[Double],outline:[Double],blue:[Double])->Bool {
        let axis=zip(blue,outline).map{$0-$1},length=max(1,sqrt(axis.map{$0*$0}.reduce(0,+)))
        let along=zip(zip(sample,outline).map{$0-$1},axis).map{$0*$1}.reduce(0,+)/length
        return along>4
    }
    /// The settled moment lies between the last unsettled sample and the first settled one (the run loop
    /// does not give exact 1/60 s spacing). The region leaves out a 5 pt side strip where the neighbor's
    /// fading shadow overlaps.
    func settleWindow(_ samples:[BHSample],_ rig:BHRig,button i:Int,final:BHPixels)->(after:Double,at:Double)? {
        let region=rig.frame(i).insetBy(dx:5,dy:1)
        guard let index=samples.firstIndex(where:{$0.pixels.maxDifference(final,in:region,canvasHeight:canvasHeight)<=2}) else {return nil}
        return (index>0 ? samples[index-1].time:0,samples[index].time)
    }
    func settles(_ window:(after:Double,at:Double)?,within range:ClosedRange<Double>)->Bool {
        guard let window else {return false}
        return window.at>=range.lowerBound && window.after<=range.upperBound
    }
    func text(_ window:(after:Double,at:Double)?)->String {window.map{String(format:"%.3f-%.3f",$0.after,$0.at)} ?? "never"}
    func monotonic(_ values:[[Double]],from start:[Double],to final:[Double])->Bool {
        let axis=zip(final,start).map{$0-$1},length=max(1,sqrt(axis.map{$0*$0}.reduce(0,+)))
        let along=values.map{zip(zip($0,start).map{$0-$1},axis).map{$0*$1}.reduce(0,+)/length}
        return zip(along.dropFirst(),along).allSatisfy{$0>=$1-2}
    }
    func note(_ message:String) {print("  \(message)");fflush(stdout)}

    // AT-BH-01 stepping through the gap never re-lights the primary button.
    await bhTest("AT-BH-01") {
        for config in configs {
            let ref=await refs(config)
            for hold in [0.0,0.1,0.5] {
                let r=rig(config)
                if config.key == "dark-pill" && hold == 0.1 {r.savedFrames=frames;r.frameLabel="AT-BH-01-dark-pill"}
                r.move(to:r.center(1));await r.settle()
                let base=r.background(r.capture(),0),outline=ref.background("reject",0),blue=ref.background("idle",0)
                let start=ProcessInfo.processInfo.systemUptime
                r.move(to:r.gap(1))
                var samples=await r.record(hold,from:start)
                let second=ProcessInfo.processInfo.systemUptime
                r.move(to:r.center(2))
                samples+=await r.record(0.6,from:second)
                let worst=samples.map{bhMaxChannel($0.background[0],base)}.max() ?? 0
                let fills=samples.filter{blueFill($0.background[0],outline:outline,blue:blue)}.count
                try check(worst<=2 && fills==0,"\(config.key) hold \(hold): primary background moved \(worst)/255, blue-fill samples \(fills)")
                try check(samples.last!.pixels.maxDifference(ref.pixels["comment"]!,canvasHeight:canvasHeight)<=2,"\(config.key) hold \(hold): comment settled pixels")
            }
        }
    }
    // AT-BH-02 leaving the row from a button or from the gap restores the primary blue.
    await bhTest("AT-BH-02") {
        for config in configs {
            let ref=await refs(config),outlineBackground=ref.background("reject",0),blueBackground=ref.background("idle",0)
            for viaGap in [false,true] {
                let r=rig(config)
                r.move(to:r.center(1));await r.settle()
                var fills=0
                if viaGap {
                    r.move(to:r.gap(1))
                    let samples=await r.record(0.2,from:ProcessInfo.processInfo.systemUptime)
                    fills=samples.filter{blueFill($0.background[0],outline:outlineBackground,blue:blueBackground)}.count
                    r.move(to:r.above(r.gap(1).x))
                } else {r.move(to:r.above(r.center(1).x))}
                await r.settle(1.0)
                try check(r.buttons[0].tone == .blue,"\(config.key) via gap \(viaGap): primary tone \(r.buttons[0].tone)")
                try check(fills==0,"\(config.key): \(fills) blue-fill samples while in gap")
                try check(r.capture().maxDifference(ref.pixels["idle"]!,canvasHeight:canvasHeight)<=2,"\(config.key) via gap \(viaGap): restored pixels")
            }
        }
    }
    // AT-BH-03 entering the gap from outside shows the outline; entering a button never fills the primary.
    await bhTest("AT-BH-03") {
        for config in configs {
            let ref=await refs(config),outlineBackground=ref.background("reject",0),blueBackground=ref.background("idle",0)
            let r=rig(config)
            r.move(to:r.above(r.gap(0).x));await r.settle(0.1)
            let start=ProcessInfo.processInfo.systemUptime
            r.move(to:r.gap(0))
            let tonesInGap=r.tones()
            try check(tonesInGap == [.outline,.neutral,.neutral,.neutral],"\(config.key) tones in gap \(tonesInGap)")
            _=start
            await r.settle()
            let second=ProcessInfo.processInfo.systemUptime
            r.move(to:r.center(1))
            let samples=await r.record(0.6,from:second)
            let fills=samples.filter{blueFill($0.background[0],outline:outlineBackground,blue:blueBackground)}.count
            try check(fills==0,"\(config.key): \(fills) blue-fill samples")
        }
    }
    // AT-BH-04 leaving the green approve button fades to outline and never turns blue.
    await bhTest("AT-BH-04") {
        for config in configs {
            let ref=await refs(config)
            let outline=ref.background("reject",0),limit=outline[2]-outline[1]+8
            let r=rig(config)
            r.move(to:r.center(0));await r.settle()
            let start=ProcessInfo.processInfo.systemUptime
            r.move(to:r.gap(0))
            var samples=await r.record(0.6,from:start)
            let second=ProcessInfo.processInfo.systemUptime
            r.move(to:r.center(1))
            samples+=await r.record(0.6,from:second)
            let worst=samples.map{$0.background[0][2]-$0.background[0][1]}.max() ?? 0
            try check(worst<=limit,"\(config.key): blue-green \(worst) above outline limit \(limit)")
            try check(samples.last!.pixels.maxDifference(ref.pixels["reject"]!,canvasHeight:canvasHeight)<=2,"\(config.key): reject settled pixels")
        }
    }
    // AT-BH-05 settled pixels equal the baseline recording (existing AT-HB-31/33/38 run in ButtonsTests).
    await bhTest("AT-BH-05") {
        guard let baselineDirectory=env["HEJO_BH_BASELINE_DIR"].map({URL(fileURLWithPath:$0)}) else {note("no HEJO_BH_BASELINE_DIR: settled-vs-baseline comparison skipped");return}
        for config in configs {
            let ref=await refs(config)
            for name in ["idle","approve","reject","comment","confirm"] {
                let url=baselineDirectory.appendingPathComponent("\(config.theme == .darkAqua ? "darkAqua":"aqua")-\(config.circles ? "circle":"pill")-\(name).png")
                guard let data=try? Data(contentsOf:url),let rep=NSBitmapImageRep(data:data) else {throw bhFail("missing baseline \(url.lastPathComponent)")}
                let baseline=BHPixels(rep,scale:CGFloat(rep.pixelsWide)/310)
                let worst=ref.pixels[name]!.maxDifference(baseline,canvasHeight:canvasHeight)
                try check(worst<=2,"\(config.key) \(name): settled differs from baseline by \(worst)/255")
            }
        }
    }
    // AT-BH-06 turning on takes 0.15 s, turning off 0.35 s, both monotonic.
    await bhTest("AT-BH-06") {
        for config in configs {
            let ref=await refs(config),r=rig(config)
            if config.key == "dark-pill" {r.savedFrames=frames;r.frameLabel="AT-BH-06-dark-pill"}
            let idle=r.capture(),startReject=r.background(idle,1),startApprove=r.background(idle,0)
            let finalReject=ref.background("reject",1),finalApprove=ref.background("reject",0)
            let start=ProcessInfo.processInfo.systemUptime
            r.move(to:r.center(1))
            let samples=await r.record(0.7,from:start)
            try check(monotonic(samples.map{$0.background[1]},from:startReject,to:finalReject),"\(config.key): reject background not monotonic")
            try check(monotonic(samples.map{$0.background[0]},from:startApprove,to:finalApprove),"\(config.key): approve background not monotonic")
            // Around 0.05 s the color is between the two ends (every sample in 0.04...0.12 s, and at least one).
            let early=samples.filter{(0.04...0.12).contains($0.time)}
            if env["HEJO_BH_TIMES"] != nil {
                note("\(config.key) render times "+samples.map{String(format:"%.6f",$0.time)}.joined(separator:" "))
                note("\(config.key) intermediate samples \(early.count)")
            }
            try check(!early.isEmpty && early.allSatisfy{bhMaxChannel($0.background[1],startReject)>8 && bhMaxChannel($0.background[1],finalReject)>8},"\(config.key): samples around 0.05 s not intermediate (\(early.count) samples)")
            let on=settleWindow(samples,r,button:1,final:ref.pixels["reject"]!),off=settleWindow(samples,r,button:0,final:ref.pixels["reject"]!)
            note("\(config.key) on-settle \(text(on)) off-settle \(text(off))")
            try check(settles(on,within:0.10...0.20),"\(config.key): turn-on settled at \(text(on))")
            try check(settles(off,within:0.28...0.42),"\(config.key): primary turn-off settled at \(text(off))")
        }
    }
    // AT-BH-07 leaving the row: the button turns off in 0.35 s, the primary turns back on in 0.15 s.
    await bhTest("AT-BH-07") {
        for config in configs {
            let ref=await refs(config),r=rig(config)
            if config.key == "dark-pill" {r.savedFrames=frames;r.frameLabel="AT-BH-07-dark-pill"}
            r.move(to:r.center(1));await r.settle()
            let hovered=r.capture(),startReject=r.background(hovered,1),startApprove=r.background(hovered,0)
            let finalReject=ref.background("idle",1),finalApprove=ref.background("idle",0)
            let start=ProcessInfo.processInfo.systemUptime
            r.move(to:r.above(r.center(1).x))
            let samples=await r.record(0.7,from:start)
            try check(monotonic(samples.map{$0.background[1]},from:startReject,to:finalReject),"\(config.key): reject background not monotonic")
            try check(monotonic(samples.map{$0.background[0]},from:startApprove,to:finalApprove),"\(config.key): approve background not monotonic")
            let early=samples.filter{(0.07...0.25).contains($0.time)}
            try check(!early.isEmpty && early.allSatisfy{bhMaxChannel($0.background[1],startReject)>8 && bhMaxChannel($0.background[1],finalReject)>8},"\(config.key): samples around 0.10 s not intermediate (\(early.count) samples)")
            let off=settleWindow(samples,r,button:1,final:ref.pixels["idle"]!),on=settleWindow(samples,r,button:0,final:ref.pixels["idle"]!)
            note("\(config.key) off-settle \(text(off)) primary on-settle \(text(on))")
            try check(settles(off,within:0.28...0.42),"\(config.key): reject turn-off settled at \(text(off))")
            try check(settles(on,within:0.10...0.20),"\(config.key): primary turn-on settled at \(text(on))")
        }
    }
    // AT-BH-08 reversing in mid fade continues from the current color.
    await bhTest("AT-BH-08") {
        for config in configs {
            let ref=await refs(config),r=rig(config)
            let full=bhDistance(ref.background("idle",1),ref.background("reject",1))
            let start=ProcessInfo.processInfo.systemUptime
            r.move(to:r.center(1))
            let out=r.above(r.center(1).x)
            let samples=await r.record(1.0,from:start,actions:[(0.07,{r.move(to:out)})])
            // 25% per 1/60 s; samples that the run loop spaced further apart get the allowance for their spacing.
            let steps=zip(samples.dropFirst(),samples).map{bhDistance($0.background[1],$1.background[1])/max(1,($0.time-$1.time)*60)}
            let worst=steps.max() ?? 0
            try check(worst<=full*0.25,"\(config.key): step \(worst) above 25% of \(full) per 1/60 s")
            try check(samples.last!.pixels.maxDifference(ref.pixels["idle"]!,canvasHeight:canvasHeight)<=2,"\(config.key): restored pixels")
        }
    }
    // AT-BH-09 reduce motion: settled from the first sample.
    await bhTest("AT-BH-09") {
        for config in configs {
            let ref=await refs(config),r=rig(config)
            for button in r.buttons {button.reduceMotion={true}}
            r.move(to:r.center(1))
            try check(r.capture().maxDifference(ref.pixels["reject"]!,canvasHeight:canvasHeight)<=2,"\(config.key): reduce-motion entry not immediate")
            r.move(to:r.above(r.center(1).x))
            try check(r.capture().maxDifference(ref.pixels["idle"]!,canvasHeight:canvasHeight)<=2,"\(config.key): reduce-motion exit not immediate")
        }
    }
    // AT-BH-10 disabled rows and result buttons do not react.
    await bhTest("AT-BH-10") {
        for config in configs {
            let r=rig(config,enabled:false)
            let idle=r.capture(),idleTones=r.tones()
            var worst=0
            for point in [r.above(r.gap(0).x),r.gap(0),r.center(1),r.gap(1),r.center(0),r.center(3),r.above()] {
                r.move(to:point)
                let samples=await r.record(0.4,from:ProcessInfo.processInfo.systemUptime)
                worst=max(worst,samples.map{$0.pixels.maxDifference(idle,canvasHeight:canvasHeight)}.max() ?? 0)
                try check(worst<=2 && r.tones() == idleTones,"\(config.key): disabled row changed at \(point) (\(worst)/255, \(r.tones()))")
            }
        }
        // Result button with the 5 s countdown pie: same drawing with or without hovering.
        let config=configs[2]
        let window=NSWindow(contentRect:NSRect(x:0,y:0,width:120,height:44),styleMask:.borderless,backing:.buffered,defer:false)
        window.isReleasedWhenClosed=false
        let canvas=NSView(frame:window.frame);window.contentView=canvas
        window.appearance=NSAppearance(named:config.theme);canvas.appearance=window.appearance;canvas.wantsLayer=true
        var fraction=0.6
        let button=HejoButton(frame:.zero)
        button.configure("승인함",primary:true,green:true){}
        button.result=true;button.remaining={fraction}
        canvas.addSubview(button);button.frame=CGRect(origin:CGPoint(x:8,y:8),size:button.intrinsicContentSize)
        button.updateTrackingAreas()
        func snap()->BHPixels {
            let rep=canvas.bitmapImageRepForCachingDisplay(in:canvas.bounds)!
            window.appearance!.performAsCurrentDrawingAppearance {canvas.cacheDisplay(in:canvas.bounds,to:rep)}
            return BHPixels(rep,scale:CGFloat(rep.pixelsWide)/canvas.bounds.width)
        }
        let before=snap(),tone=button.tone
        let event=NSEvent.enterExitEvent(with:.mouseEntered,location:NSPoint(x:20,y:20),modifierFlags:[],timestamp:0,windowNumber:window.windowNumber,context:nil,eventNumber:1,trackingNumber:0,userData:nil)!
        button.mouseEntered(with:event)
        var worst=0
        for _ in 0..<12 {await pause(1.0/60);worst=max(worst,snap().maxDifference(before,canvasHeight:44))}
        try check(button.tone == tone && worst<=2,"result button changed on hover (\(worst)/255)")
        button.mouseExited(with:event)
        for _ in 0..<12 {await pause(1.0/60);worst=max(worst,snap().maxDifference(before,canvasHeight:44))}
        try check(worst<=2,"result button changed on leave (\(worst)/255)")
        fraction=0.5
        let hoveredPie=snap()
        let fresh=HejoButton(frame:.zero)
        fresh.configure("승인함",primary:true,green:true){}
        fresh.result=true;fresh.remaining={0.5}
        button.removeFromSuperview();canvas.addSubview(fresh);fresh.frame=CGRect(origin:CGPoint(x:8,y:8),size:fresh.intrinsicContentSize)
        try check(hoveredPie.maxDifference(snap(),canvasHeight:44)<=2,"countdown pie not drawn directly at the new fraction")
        window.orderOut(nil)
    }
    // AT-BH-11 nothing keeps redrawing after the fade is done.
    await bhTest("AT-BH-11") {
        for config in configs.prefix(2) {
            let r=rig(config)
            r.move(to:r.center(1));await r.settle(0.7)
            _=r.capture()
            for button in r.buttons {button.needsDisplay=false}
            await pause(1.0)
            let redrawing=r.buttons.filter{$0.needsDisplay || $0.transitionRunning}.count
            try check(redrawing==0,"\(config.key): \(redrawing) buttons still scheduling redraws after settling")
        }
    }
    let failures=bhResults.filter{$0.1 != nil}
    print("BUTTON_HOVER_RESULT passed=\(bhResults.count-failures.count) failed=\(failures.count) failing=\(failures.map(\.0).joined(separator:","))")
    if !failures.isEmpty {throw TestFailure.assertion("AT-BH failures: "+failures.map(\.0).joined(separator:", "))}
    print("AT-BH-01...11 PASS")
}
