import AppKit

/// Tracks the pointer over a row of sibling controls. Its owner receives enter/exit events for the whole row,
/// including the gaps between buttons, so the primary button does not flicker while the pointer crosses a gap.
private final class RowTracker: NSResponder {
    weak var leader: HejoButton?
    override func mouseEntered(with event:NSEvent) { leader?.rowPointer(inside:true) }
    override func mouseExited(with event:NSEvent) { leader?.rowPointer(inside:false) }
}

/// An RGBA color with premultiplied components: mixing two of them equals cross-fading the two
/// composited results over any backdrop, so every channel moves linearly.
private struct Paint {
    var r:CGFloat, g:CGFloat, b:CGFloat, a:CGFloat
    init(_ color:NSColor) {
        let c=color.usingColorSpace(.sRGB) ?? color
        a=c.alphaComponent;r=c.redComponent*a;g=c.greenComponent*a;b=c.blueComponent*a
    }
    private init(r:CGFloat,g:CGFloat,b:CGFloat,a:CGFloat) {self.r=r;self.g=g;self.b=b;self.a=a}
    var color: NSColor { a>0.0001 ? NSColor(srgbRed:r/a,green:g/a,blue:b/a,alpha:a):.clear }
    static func mix(_ x:Paint,_ y:Paint,_ t:CGFloat)->Paint {
        Paint(r:x.r+(y.r-x.r)*t,g:x.g+(y.g-x.g)*t,b:x.b+(y.b-x.b)*t,a:x.a+(y.a-x.a)*t)
    }
}
/// Everything about a reply button that changes with its tone.
private struct Look {
    var fill:NSColor, stroke:NSColor, ink:NSColor, icon:NSColor, shadow:NSColor, shadowOpacity:Float
    static func mix(_ x:Look,_ y:Look,_ t:CGFloat)->Look {
        func blend(_ a:NSColor,_ b:NSColor)->NSColor {Paint.mix(Paint(a),Paint(b),t).color}
        let shadowA=Paint.mix(Paint(x.shadow.withAlphaComponent(CGFloat(x.shadowOpacity))),Paint(y.shadow.withAlphaComponent(CGFloat(y.shadowOpacity))),t)
        let opaque=shadowA.a>0.0001 ? NSColor(srgbRed:shadowA.r/shadowA.a,green:shadowA.g/shadowA.a,blue:shadowA.b/shadowA.a,alpha:1):y.shadow
        return Look(fill:blend(x.fill,y.fill),stroke:blend(x.stroke,y.stroke),ink:blend(x.ink,y.ink),icon:blend(x.icon,y.icon),
                    shadow:opaque,shadowOpacity:Float(shadowA.a))
    }
}

/// One tracking area per control, plus one for the whole row. Siblings in the same row share hover emphasis.
class HejoButton: NSButton {
    static func pillPath(_ rect:NSRect)->NSBezierPath {NSBezierPath(roundedRect:rect,xRadius:rect.height/2,yRadius:rect.height/2)}
    enum Shape { case pill, circle, text }
    enum Tone { case neutral, blue, green, outline }
    /// The pointer is over this button.
    private(set) var hovered = false
    /// The pointer is inside the row area (over a button or in a gap), shared by every button of the row.
    private var rowInside = false
    private var area: NSTrackingArea?
    private var rowArea: NSTrackingArea?
    private var rowTracker: RowTracker?
    var shape: Shape = .pill, emphasized = false, greenAccent = false, result = false, blueResult = false
    var replyIcon: String?, usesReplyStyle = false
    var truncatesTitle=false
    var countdownCircle=false
    private var circular:Bool { shape == .circle || countdownCircle && (remaining?() ?? 0)>0 }
    var remaining: (() -> Double)?
    private var animation: Timer?
    var performAction: (() -> Void)?
    /// Hover light fades in over 0.15 s and out over 0.35 s; reduce motion switches instantly.
    var reduceMotion: () -> Bool = { NSWorkspace.shared.accessibilityDisplayShouldReduceMotion }
    var transitionClock: () -> TimeInterval = { ProcessInfo.processInfo.systemUptime }
    private var targetTone: Tone?
    private var transition: (from:Look, to:Tone, start:TimeInterval, duration:TimeInterval)?
    private var transitionTimer: Timer?
    /// True only while a fade is running; it is false once the fade has finished and its timer is gone.
    var transitionRunning: Bool { transitionTimer != nil }
    @objc private func activate() { performAction?() }
    func configure(_ label: String, icon: String? = nil, shape: Shape = .pill, primary: Bool = false,
                   green: Bool = false, action: @escaping () -> Void) {
        title=label; setAccessibilityLabel(label); toolTip=label; focusRingType = .exterior
        replyIcon=icon; self.shape=shape; emphasized=primary; greenAccent=green; usesReplyStyle=true
        wantsLayer=true;isBordered=false; target=self; self.action=#selector(activate); performAction=action
        invalidateIntrinsicContentSize(); needsDisplay=true
    }
    override var intrinsicContentSize: NSSize {
        guard usesReplyStyle else { return super.intrinsicContentSize }
        if circular { return NSSize(width:22,height:22) }
        let width=(title as NSString).size(withAttributes:[.font:NSFont.systemFont(ofSize:12,weight:.medium)]).width
        return NSSize(width:ceil(width)+16+(replyIcon == nil ? 0:17),height:26)
    }
    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        if let area { removeTrackingArea(area); self.area=nil }
        guard usesReplyStyle else { removeRowTracking(); return }
        let area=NSTrackingArea(rect:.zero,options:[.activeAlways,.inVisibleRect,.mouseEnteredAndExited],owner:self,userInfo:nil)
        addTrackingArea(area); self.area=area
        for button in rowButtons { button.refreshRowTracking() }
    }
    /// Reply-style buttons sharing this button's parent view: the row.
    private var rowButtons: [HejoButton] { superview?.subviews.compactMap { ($0 as? HejoButton).flatMap { $0.usesReplyStyle ? $0:nil } } ?? [] }
    private var rowRectInWindow: NSRect? {
        guard let superview, window != nil else { return nil }
        let frame=rowButtons.map(\.frame).reduce(NSRect.null) { $0.union($1) }
        return frame.isNull ? nil:superview.convert(frame,to:nil)
    }
    /// The first button of a row owns one tracking area on the parent view covering every button and gap.
    private func refreshRowTracking() {
        let row=rowButtons
        guard usesReplyStyle, row.count>1, row.first === self, let superview else { removeRowTracking(); return }
        let frame=row.map(\.frame).reduce(NSRect.null) { $0.union($1) }
        if let rowArea, rowArea.rect == frame, superview.trackingAreas.contains(rowArea) { return }
        removeRowTracking()
        let tracker=rowTracker ?? RowTracker()
        tracker.leader=self;rowTracker=tracker
        let area=NSTrackingArea(rect:frame,options:[.activeAlways,.mouseEnteredAndExited],owner:tracker,userInfo:nil)
        superview.addTrackingArea(area);rowArea=area
    }
    private func removeRowTracking() {
        if let rowArea {
            if let superview, superview.trackingAreas.contains(rowArea) { superview.removeTrackingArea(rowArea) }
            self.rowArea=nil
        }
    }
    override func viewWillMove(toSuperview newSuperview:NSView?) {
        removeRowTracking()
        super.viewWillMove(toSuperview:newSuperview)
    }
    fileprivate func rowPointer(inside:Bool) {
        let row=rowButtons.isEmpty ? [self]:rowButtons
        let before=row.map { $0.tone }
        for button in row { button.rowInside=inside; if !inside { button.hovered=false } }
        for (button,tone) in zip(row,before) { button.retarget(from:tone) }
    }
    private func hover(_ on:Bool,at location:NSPoint?) {
        let row=rowButtons.contains(where:{ $0 === self }) ? rowButtons:[self]
        let before=row.map { $0.tone }
        hovered=on
        if on {
            for button in row { button.rowInside=true; if button !== self { button.hovered=false } }
        } else if rowInside {
            // Leaving a button into a gap keeps the row lit; only a point outside the row area ends it.
            let stays=location.flatMap { point in rowRectInWindow?.contains(point) } ?? false
            if !stays { for button in row { button.rowInside=false } }
        }
        for (button,tone) in zip(row,before) { button.retarget(from:tone) }
    }
    override func mouseEntered(with event:NSEvent) { super.mouseEntered(with:event); hover(true,at:event.locationInWindow) }
    override func mouseExited(with event:NSEvent) { super.mouseExited(with:event); hover(false,at:event.locationInWindow) }
    /// The settled shape this button is heading to; the drawing fades between settled shapes.
    var tone: Tone {
        if result { return greenAccent ? .green:blueResult ? .blue:.neutral }
        if hovered && isEnabled { return greenAccent ? .green:.blue }
        // Inside the row, away from this button, the primary button shows an outline, but only while some button
        // in the row can be pressed (a row that cannot be pressed shows no hover effect at all).
        if emphasized { return !hovered && rowInside && rowButtons.contains(where:{ $0.isEnabled }) ? .outline:.blue }
        return .neutral
    }
    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow(); animation?.invalidate(); animation=nil
        if window == nil { finishTransition() }
        if window != nil, remaining != nil {
            animation=Timer.scheduledTimer(withTimeInterval:0.1,repeats:true) { [weak self] timer in
                MainActor.assumeIsolated { self?.needsDisplay=true; if (self?.remaining?() ?? 0) <= 0 { self?.invalidateIntrinsicContentSize();timer.invalidate() } }
            }
        }
    }
    // MARK: hover fade
    private func isCounting() -> Bool { (remaining?() ?? 0)>0 }
    /// The look of a settled tone, resolved in this view's appearance.
    private func look(_ tone:Tone,counting:Bool) -> Look {
        var result:Look!
        effectiveAppearance.performAsCurrentDrawingAppearance {
            let tint:NSColor = tone == .green ? .systemGreen:.systemBlue
            let filled=(tone == .blue || tone == .green) && !counting
            let ink:NSColor = !isEnabled ? .disabledControlTextColor : filled ? .white:.labelColor
            result=Look(fill:filled ? tint:NSColor.labelColor.withAlphaComponent(0.08),
                        stroke:tone == .outline ? tint:NSColor.white.withAlphaComponent(0.22),
                        ink:ink,icon:tone == .outline ? tint:ink,shadow:tint,
                        shadowOpacity:filled && shape != .text ? 0.35:0)
        }
        return result
    }
    private func progress(_ transition:(from:Look, to:Tone, start:TimeInterval, duration:TimeInterval)) -> CGFloat {
        CGFloat(min(1,max(0,(transitionClock()-transition.start)/transition.duration)))
    }
    /// What is on screen right now: the settled look, or a point on the running fade.
    private func displayedLook() -> Look {
        let counting=isCounting()
        guard let transition, !result, !counting else { return look(tone,counting:counting) }
        let t=progress(transition)
        let end=look(transition.to,counting:false)
        guard t<1 else { return end }
        return Look.mix(transition.from,end,t*t*(3-2*t))
    }
    /// Called after a hover change: start fading from what is shown now to the new settled tone.
    private func retarget(from previous:Tone) {
        needsDisplay=true
        guard usesReplyStyle else { return }
        let new=tone,old=targetTone ?? previous
        guard new != old else { targetTone=new; return }
        let from=transition != nil ? displayedLook():look(old,counting:false)
        targetTone=new
        if result || isCounting() || reduceMotion() || window == nil { finishTransition(); return }
        let duration:TimeInterval = new == .blue || new == .green ? 0.15:0.35
        transition=(from:from,to:new,start:transitionClock(),duration:duration)
        guard transitionTimer == nil else { return }
        let timer=Timer(timeInterval:1.0/60,repeats:true) { [weak self] _ in
            MainActor.assumeIsolated {
                guard let self else { return }
                self.needsDisplay=true
                if let transition=self.transition, self.progress(transition)<1 { return }
                self.finishTransition()
            }
        }
        RunLoop.main.add(timer,forMode:.common);transitionTimer=timer
    }
    /// Forget the fade: the next drawing is the settled look and nothing keeps redrawing.
    private func finishTransition(redraw:Bool=true) {
        transitionTimer?.invalidate();transitionTimer=nil;transition=nil
        if redraw { needsDisplay=true }
    }
    override func draw(_ dirtyRect:NSRect) {
        guard usesReplyStyle else { super.draw(dirtyRect); return }
        // A tone change that did not come from hover (enabled state, configure) shows at once.
        if targetTone != tone && transition?.to != tone { targetTone=tone;finishTransition(redraw:false) }
        let rect=bounds.insetBy(dx:0.5,dy:0.5)
        let path=Self.pillPath(rect)
        let look=displayedLook()
        let counting=isCounting()
        if let layer {
            layer.shadowOpacity=look.shadowOpacity
            layer.shadowRadius=7;layer.shadowOffset=CGSize(width:0,height:-2)
            layer.shadowColor=look.shadow.cgColor
            layer.shadowPath=CGPath(roundedRect:rect,cornerWidth:rect.height/2,cornerHeight:rect.height/2,transform:nil)
        }
        if shape != .text {
            look.fill.setFill();path.fill()
            look.stroke.setStroke();path.lineWidth=1;path.stroke()
        }
        if let fraction=remaining?(),fraction>0 {
            NSGraphicsContext.saveGraphicsState()
            path.addClip()
            let fill=blueResult ? NSColor.systemBlue:NSColor.systemGreen
            fill.withAlphaComponent(0.55).setFill()
            if circular {
                let pie=NSBezierPath(), center=NSPoint(x:rect.midX,y:rect.midY)
                pie.move(to:center);pie.appendArc(withCenter:center,radius:rect.height/2,startAngle:90,endAngle:90+360*min(1,fraction));pie.close();pie.fill()
            } else {
                NSRect(x:rect.minX,y:rect.minY,width:rect.width*min(1,fraction),height:rect.height).fill()
            }
            NSGraphicsContext.restoreGraphicsState()
        }
        let ink=look.ink
        let attrs:[NSAttributedString.Key:Any]=[.font:NSFont.systemFont(ofSize:12,weight:.medium),.foregroundColor:ink]
        if truncatesTitle {
            let paragraph=NSMutableParagraphStyle()
            paragraph.lineBreakMode = .byTruncatingTail;paragraph.alignment = .center
            var textStyle=attrs;textStyle[.paragraphStyle]=paragraph;textStyle[.font]=font ?? NSFont.systemFont(ofSize:11)
            let height=(title as NSString).size(withAttributes:textStyle).height
            (title as NSString).draw(in:NSRect(x:6,y:bounds.midY-height/2,width:max(0,bounds.width-12),height:ceil(height)),withAttributes:textStyle)
            return
        }
        let icon = countdownCircle && !circular ? nil:replyIcon
        let label=(circular && icon != nil ? "":circular ? String(title.prefix(1)):title) as NSString
        let size=label.size(withAttributes:attrs)
        let gap:CGFloat=icon == nil || label.length==0 ? 0:4
        var x=(bounds.width-size.width-(icon == nil ? 0:13)-gap)/2
        if let icon {
            FileTile.symbol(icon,point:12,at:NSPoint(x:x+6.5,y:bounds.midY),color:look.icon)
            x+=13+gap
        }
        label.draw(at:NSPoint(x:x,y:bounds.midY-size.height/2),withAttributes:attrs)
    }
}

@MainActor final class QuestionControls: NSStackView {
    static let resendPrompt="이미 갔다면 에이전트가 같은 답을 두 번 받을 수 있어요. 다시 보낼까요?"
    let line=NSStackView()
    private let controller:ConversationController, row:QuestionRow, key:ConversationKey
    private let choose:(MessageButton,String?)->Void
    private let commentField=NSTextField()
    private var commentButton:MessageButton?
    private let drawer:Bool
    private var detachment = 0
    init(_ row:QuestionRow,key:ConversationKey,controller:ConversationController,circles:Bool,
         selected:String?=nil, editing:MessageButton?=nil, onEdit:@escaping(MessageButton)->Void,
         onCancel:(()->Void)?=nil, choose:@escaping(MessageButton,String?)->Void) {
        self.controller=controller;self.row=row;self.key=key;self.choose=choose;self.drawer=circles
        super.init(frame:.zero);orientation = .vertical;alignment = .leading;spacing=3
        line.spacing=circles ? 3:5;addArrangedSubview(line)
        let pending=controller.replyRequests.values.contains{$0.question==row.messageID}
        if pending {
            line.addArrangedSubview(NSTextField(labelWithString:"확인 중"))
            if editing==nil {return}
        }
        if let answer=row.answer {
            let result=answer.role=="comment" && answer.delivery=="unknown"
                ? "의견 저장됨":answer.result ?? answer.text ?? "답함"
            let button=HejoButton(frame:.zero)
            button.configure(result,primary:true,green:answer.role=="approve" && (row.buttons.first{$0.label==answer.label}?.accent=="green" || answer.label=="승인")) { [weak controller] in
                guard let controller, controller.undoEnd(answer)>controller.clock() else{return}
                Task {await controller.requestReply("retract",question:row.messageID,key:key,answerID:answer.answerID)}
            }
            button.countdownCircle=circles;button.replyIcon=row.buttons.first{$0.label==answer.label}?.icon
            button.result=true;button.blueResult=row.buttons.contains{$0.label.contains("메모")} || answer.label?.contains("메모")==true
            if answer.undoUntil != nil {let end=controller.undoEnd(answer),duration=controller.undoDuration(answer);button.remaining={ [weak controller] in end.timeIntervalSince(controller?.clock() ?? Date())/duration }}
            line.addArrangedSubview(button)
            if answer.delivery=="unknown" {
                addArrangedSubview(NSTextField(labelWithString:"에이전트에게 갔는지 확인 못 했어요"))
                let resend=HejoButton(frame:.zero)
                resend.configure("다시 보내기") { [weak self] in self?.confirmResend(answer) }
                addArrangedSubview(resend)
            }
        }
        for (index,option) in row.buttons.enumerated() where row.answer==nil || option.repeat==true {
            let button=FileChip(title:option.label);button.replyWord=option.label
            let action:()->Void={ [weak self] in
                if option.acceptsComment {onEdit(option)} else {self?.choose(option,nil)}
            }
            button.configure(option.label,icon:option.icon,shape:circles ? .circle:.pill,
                primary:selected.map{$0==option.id} ?? option.primary ?? (index==0),green:option.accent=="green",action:action)
            let deferred = option.deferOnly && controller.model.memberState.value("defer:" + row.messageID) == "1"
            button.invoke=action;button.isEnabled=controller.canSend && !deferred && !pending
            line.addArrangedSubview(button)
            if deferred {
                let status=NSTextField(labelWithString:"보류 중")
                status.textColor = .secondaryLabelColor
                line.addArrangedSubview(status)
            }
            if circles {button.widthAnchor.constraint(equalToConstant:22).isActive=true;button.heightAnchor.constraint(equalToConstant:22).isActive=true}
        }
        if let editing,row.answer==nil || controller.awaitingOpinion(row.messageID) {
            commentButton=editing
            if !circles {
                let summary=row.text.split(whereSeparator:\.isNewline).first.map{String($0.prefix(80))} ?? ""
                let label=NSTextField(labelWithString:summary)
                label.font = .systemFont(ofSize:NSFont.smallSystemFontSize)
                label.textColor = .secondaryLabelColor;label.lineBreakMode = .byTruncatingTail
                label.setAccessibilityLabel("원 질문 " + summary)
                label.widthAnchor.constraint(lessThanOrEqualToConstant:280).isActive=true
                addArrangedSubview(label)
            }
            let input=NSStackView()
            commentField.placeholderString="의견";commentField.stringValue=controller.commentDrafts[row.messageID] ?? ""
            commentField.setAccessibilityIdentifier("question-opinion-" + row.messageID)
            commentField.delegate=self;commentField.target=self;commentField.action=#selector(submit)
            commentField.widthAnchor.constraint(equalToConstant:145).isActive=true;input.addArrangedSubview(commentField)
            let send=HejoButton(frame:.zero)
            send.configure("보내기"){ [weak self] in self?.submit() };send.isEnabled = !pending
            input.addArrangedSubview(send)
            if let onCancel {
                let cancel=HejoButton(frame:.zero);cancel.configure("취소",shape:.text,action:onCancel)
                cancel.isEnabled = !pending;input.addArrangedSubview(cancel)
            }
            addArrangedSubview(input)
        }
    }
    func confirmResend(_ answer:QuestionAnswer) {
        let alert=NSAlert();alert.messageText=Self.resendPrompt;alert.addButton(withTitle:"그만두기");alert.addButton(withTitle:"다시 보내기")
        let question=row.messageID,key=key
        let decide:(NSApplication.ModalResponse)->Void={ [weak controller] choice in
            guard let controller,choice == .alertSecondButtonReturn else{return}
            let opinion=answer.role=="comment" ? answer.text:nil
            Task {await controller.requestReply("redeliver",question:question,key:key,text:opinion,answerID:answer.answerID)}
        }
        if let window {alert.beginSheetModal(for:window,completionHandler:decide)} else {decide(alert.runModal())}
    }
    override func viewWillMove(toWindow newWindow:NSWindow?) {
        if newWindow==nil {
            detachment += 1
            if let editor=commentField.currentEditor(),window?.firstResponder===editor {storeSelection(editor)}
        }
        super.viewWillMove(toWindow:newWindow)
    }
    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        guard window != nil,commentButton != nil,controller.isEditingOpinion(row.messageID,drawer:drawer) else{return}
        DispatchQueue.main.async { [weak self] in
            guard let self,let window,controller.isEditingOpinion(row.messageID,drawer:drawer),
                  window.makeFirstResponder(commentField),let editor=commentField.currentEditor() else{return}
            let length=(editor.string as NSString).length
            let selection=controller.commentSelections[row.messageID] ?? NSRange(location:length,length:0)
            let start=min(selection.location,length)
            editor.selectedRange=NSRange(location:start,length:min(selection.length,length-start))
        }
    }
    private func storeSelection(_ editor:NSText) {
        guard controller.isEditingOpinion(row.messageID,drawer:drawer) else{return}
        controller.commentDrafts[row.messageID]=editor.string
        controller.commentSelections[row.messageID]=editor.selectedRange
    }
    @objc private func submit() {
        guard let commentButton,!controller.replyRequests.values.contains(where:{$0.question==row.messageID}) else{return}
        let text=commentField.currentEditor()?.string ?? commentField.stringValue
        guard !text.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty,text.unicodeScalars.count<=4000 else{return}
        choose(commentButton,text)
    }
    required init?(coder:NSCoder){fatalError()}
}
extension QuestionControls: NSTextFieldDelegate {
    func controlTextDidBeginEditing(_ notification:Notification) {
        controller.commentFocus=(row.messageID,drawer)
        if let editor=commentField.currentEditor() {
            NotificationCenter.default.addObserver(self,selector:#selector(opinionSelectionChanged),
                                                   name:NSTextView.didChangeSelectionNotification,object:editor)
        }
    }
    @objc private func opinionSelectionChanged(_ notification:Notification) {
        if let editor=notification.object as? NSText {storeSelection(editor)}
    }
    func controlTextDidChange(_ notification:Notification) {
        if let editor=commentField.currentEditor() {storeSelection(editor)}
    }
    func controlTextDidEndEditing(_ notification:Notification) {
        NotificationCenter.default.removeObserver(self,name:NSTextView.didChangeSelectionNotification,object:nil)
        let endedAt=detachment
        // AppKit can end editing before announcing that the accessory is leaving its window.
        DispatchQueue.main.async { [weak self] in
            guard let self,window != nil,detachment==endedAt,commentField.currentEditor()==nil,
                  controller.isEditingOpinion(row.messageID,drawer:drawer) else{return}
            controller.commentFocus=nil
        }
    }
}
