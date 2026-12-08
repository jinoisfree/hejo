import AppKit

/// Native room dialogs; they collect intent while the gate owns canonical room state.
@MainActor enum RoomDialogs {
    static var present:(NSAlert)->NSApplication.ModalResponse = {OptionWindows.runModal($0)}
    final class Picks:NSView {
        override var isFlipped:Bool {true}
        var boxes:[(String,NSButton)]=[]
        init(_ people:[Employee],inside:Set<String>=[]) {
            super.init(frame:.zero)
            let heading=NSTextField(labelWithString:"직원");heading.font = .systemFont(ofSize:11,weight:.semibold);heading.textColor = .secondaryLabelColor;heading.frame=CGRect(x:4,y:4,width:312,height:18);addSubview(heading)
            for (index,person) in people.enumerated() {
                let joined=inside.contains(person.id)
                let box=NSButton(checkboxWithTitle:person.name+(joined ? " (참여 중)":""),target:nil,action:nil)
                box.isEnabled = !joined;box.frame=CGRect(x:10,y:26+index*22,width:302,height:22)
                box.setAccessibilityLabel(box.title+(joined ? "":" 초대"));boxes.append((person.id,box));addSubview(box)
            }
            frame=CGRect(x:0,y:0,width:316,height:30+people.count*22)
        }
        required init?(coder:NSCoder){nil}
        var chosen:[String] {boxes.filter{$0.1.isEnabled && $0.1.state == .on}.map(\.0)}
    }
    /// The room_save membership rule the gate enforces: two or more different members and a lead among them.
    /// Creation and project settings both check it here before sending, then keep the form on the gate's answer.
    static let membershipRule = "직원 2명 이상을 고르고, 선택한 직원 중에서 대표를 지정해 주세요."
    static func membershipProblem(members:[String],lead:String?)->String? {
        guard members.count >= 2, Set(members).count == members.count, let lead, members.contains(lead) else { return membershipRule }
        return nil
    }
    static func name(_ typed:String)->String {
        String(typed.trimmingCharacters(in:.whitespacesAndNewlines).prefix(80))
    }
    static func dialog(people:[Employee],room:Room?=nil)->(NSAlert,Picks,NSTextField,NSPopUpButton) {
        let picks=Picks(people,inside:Set(room?.members ?? [])),field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24)),lead=NSPopUpButton(frame:.zero,pullsDown:false)
        field.placeholderString="방 이름 (예: 새 프로젝트)";field.setAccessibilityLabel("방 이름")
        lead.addItems(withTitles:people.map(\.name));lead.setAccessibilityLabel("대표 직원")
        let scroll=NSScrollView(frame:CGRect(x:0,y:0,width:320,height:min(220,picks.frame.height+2)))
        scroll.documentView=picks;scroll.hasVerticalScroller=true;scroll.borderType = .bezelBorder;scroll.drawsBackground=false
        scroll.widthAnchor.constraint(equalToConstant:320).isActive=true;scroll.heightAnchor.constraint(equalToConstant:scroll.frame.height).isActive=true
        let heading=NSTextField(labelWithString:"초대할 직원");heading.font = .systemFont(ofSize:12,weight:.medium)
        var views:[NSView]=[scroll]
        if room==nil {views=[field,heading,scroll,NSTextField(labelWithString:"대표 직원"),lead]}
        let stack=NSStackView(views:views);stack.orientation = .vertical;stack.alignment = .leading;stack.spacing=8;stack.frame=CGRect(x:0,y:0,width:320,height:stack.fittingSize.height)
        let alert=NSAlert();alert.accessoryView=stack
        alert.messageText=room.map{"#"+$0.title+"에 직원 추가"} ?? "새 방 만들기"
        alert.informativeText=room == nil ? "방을 만들고 함께할 직원을 초대해요.":"이 방에 함께할 직원을 고르세요. ‘참여 중’인 직원은 이미 이 방에 있어요. 추가한 뒤 @이름으로 부를 수 있어요."
        alert.addButton(withTitle:room == nil ? "만들기":"초대");alert.addButton(withTitle:"취소");if room != nil {alert.buttons[0].isEnabled=picks.boxes.contains{$0.1.isEnabled}};alert.window.initialFirstResponder=room==nil ? field:picks
        return (alert,picks,field,lead)
    }
    static func projectCutover(_ rooms: [Room], recovering: Bool) -> (NSAlert, NSPopUpButton) {
        let alert = NSAlert()
        alert.messageText = recovering ? "초기 프로젝트 설정 복구" : "계속 사용할 기존 방 선택"
        alert.informativeText = recovering
            ? "기존 방을 고르면 복구 시점부터 시작하는 채팅을 프로젝트 목록에 표시해요."
            : "선택한 방에서 지금부터 시작하는 채팅을 프로젝트 목록에 표시해요."
        let choices = NSPopUpButton(frame: CGRect(x: 0, y: 0, width: 430, height: 30), pullsDown: false)
        choices.setAccessibilityLabel("초기 프로젝트 방")
        choices.addItem(withTitle: "기존 방을 고르세요")
        for room in rooms {
            choices.addItem(withTitle: "\(room.title.prefix(22)) · \(room.id)")
            choices.lastItem?.representedObject = room.id
            choices.lastItem?.toolTip = room.title
        }
        alert.accessoryView = choices
        alert.addButton(withTitle: recovering ? "복구" : "확정")
        alert.addButton(withTitle: "취소")
        return (alert, choices)
    }
    /// Keep the same controls through local validation and the gate's response.
    @MainActor final class Creation: NSObject, NSWindowDelegate {
        let alert: NSAlert
        private let people: [Employee]
        private let picks: Picks
        private let field: NSTextField
        private let lead: NSPopUpButton
        private let controller: ConversationController
        private let member: String
        private var registrationID: String?
        private var submittedID: String?
        private var submitting: Task<Void, Never>?
        private var onClose: (() -> Void)?

        init(people: [Employee], controller: ConversationController, onClose: @escaping () -> Void) {
            (alert, picks, field, lead) = RoomDialogs.dialog(people: people)
            self.people = people
            self.controller = controller
            member = controller.model.memberState.account
            self.onClose = onClose
            super.init()
            alert.messageText = "새 프로젝트 만들기"
            alert.buttons[0].target = self
            alert.buttons[0].action = #selector(submit)
            alert.buttons[1].target = self
            alert.buttons[1].action = #selector(cancel)
            alert.buttons[1].keyEquivalent = "\u{1b}"
            alert.window.delegate = self
        }

        func show() { OptionWindows.show(alert.window) }

        @objc private func submit() {
            guard submittedID == nil else { return }
            if let registrationID {
                if controller.finishProjectRegistration(registrationID, member: member) { cancel() }
                else { showMessage("방은 저장됐어요. 회원 연결과 저장 공간을 확인한 뒤 등록을 다시 시도해 주세요.") }
                return
            }
            guard member == controller.model.memberState.account else {
                showMessage("로그인한 회원이 바뀌었어요. 창을 닫고 다시 열어 주세요.")
                return
            }
            alert.window.makeFirstResponder(nil)
            let title = RoomDialogs.name(field.stringValue), members = picks.chosen
            guard !title.isEmpty else { showMessage("방 이름을 넣어 주세요."); alert.window.makeFirstResponder(field); return }
            let representative = lead.indexOfSelectedItem
            if let problem = RoomDialogs.membershipProblem(members: members, lead: people.indices.contains(representative) ? people[representative].id : nil) {
                showMessage(problem)
                return
            }
            let id = UUID().uuidString.lowercased(), leadID = people[representative].id
            submittedID = id
            updateControls(waiting: true)
            showMessage("서버에서 방을 저장하고 있어요.")
            submitting = Task { [weak self] in
                guard let self, !Task.isCancelled else { return }
                await self.controller.createRoom(id: id, title: title, members: members, lead: leadID) { [weak self] result in
                    guard let self, self.submittedID == id else { return }
                    self.submittedID = nil
                    self.submitting = nil
                    switch result {
                    case .created: self.cancel()
                    case .registrationNeeded:
                        self.registrationID = id
                        self.alert.buttons[0].isEnabled = true
                        self.alert.buttons[0].title = "등록 다시 시도"
                        self.alert.buttons[1].title = "닫기"
                        self.showMessage("방은 저장됐어요. 이 방을 프로젝트 목록에 다시 등록할 수 있어요.")
                    case .rejected(let message):
                        self.updateControls(waiting: false)
                        self.showMessage(message)
                    }
                }
            }
        }

        private func updateControls(waiting: Bool) {
            field.isEnabled = !waiting
            lead.isEnabled = !waiting
            for (_, box) in picks.boxes { box.isEnabled = !waiting }
            alert.buttons[0].isEnabled = !waiting
            alert.buttons[1].title = waiting ? "기다리기 취소" : "취소"
        }

        private func showMessage(_ text: String) {
            alert.informativeText = text
            alert.layout()
        }

        @objc private func cancel() {
            alert.window.orderOut(nil)
            finish()
        }

        func windowWillClose(_ notification: Notification) { finish() }

        private func finish() {
            submitting?.cancel()
            if let submittedID { controller.cancelRoomCreation(submittedID) }
            submittedID = nil
            submitting = nil
            let close = onClose
            onClose = nil
            close?()
        }
    }
    /// One project's settings (AC-PD-03F): who takes part, who leads, and the project's instructions (the room's
    /// existing `description`). Saved with the same `room_save` as the other room menus; the form stays open
    /// with the reason when the local rule or the gate refuses, and closes once the gate sends the room back.
    @MainActor final class ProjectSettings: NSObject, NSWindowDelegate {
        let alert = NSAlert()
        let room: Room
        let people: [Employee]
        private(set) var boxes: [(String, NSButton)] = []
        let lead = NSPopUpButton(frame: .zero, pullsDown: false)
        let instructions = NSTextView(frame: CGRect(x: 0, y: 0, width: 360, height: 96))
        private let controller: ConversationController
        private(set) var waiting = false
        private var onClose: (() -> Void)?
        static let instructionsHint = "지침은 이 프로젝트의 직원이 다음 요청부터 맥락 맨 앞에 ‘방 역할’로 받아요. 비우면 넣지 않아요."

        init(room: Room, people: [Employee], controller: ConversationController, onClose: @escaping () -> Void) {
            self.room = room
            self.people = people
            self.controller = controller
            self.onClose = onClose
            super.init()
            alert.messageText = "#" + room.title + " 프로젝트 설정"
            alert.informativeText = Self.instructionsHint
            let picks = NSStackView(); picks.orientation = .vertical; picks.alignment = .leading; picks.spacing = 4
            for person in people {
                let box = NSButton(checkboxWithTitle: person.name, target: self, action: #selector(membersChanged))
                box.state = room.members.contains(person.id) ? .on : .off
                box.setAccessibilityLabel(person.name + " 참여")
                boxes.append((person.id, box)); picks.addArrangedSubview(box)
            }
            let scroll = NSScrollView(frame: CGRect(x: 0, y: 0, width: 360, height: min(180, CGFloat(people.count) * 22 + 8)))
            let holder = FlippedStack(frame: CGRect(x: 0, y: 0, width: 344, height: picks.fittingSize.height + 8))
            picks.frame = CGRect(x: 8, y: 4, width: 330, height: picks.fittingSize.height); holder.addSubview(picks)
            scroll.documentView = holder; scroll.hasVerticalScroller = true; scroll.borderType = .bezelBorder; scroll.drawsBackground = false
            lead.addItems(withTitles: people.map(\.name)); lead.setAccessibilityLabel("대표 직원")
            if let index = people.firstIndex(where: { $0.id == room.lead }) { lead.selectItem(at: index) }
            instructions.string = room.description ?? ""
            instructions.font = .systemFont(ofSize: 13); instructions.isRichText = false; instructions.setAccessibilityLabel("프로젝트 지침")
            instructions.isVerticallyResizable = true; instructions.textContainer?.widthTracksTextView = true
            let notes = NSScrollView(frame: CGRect(x: 0, y: 0, width: 360, height: 96))
            notes.documentView = instructions; notes.hasVerticalScroller = true; notes.borderType = .bezelBorder
            func label(_ text: String) -> NSTextField { let field = NSTextField(labelWithString: text); field.font = .systemFont(ofSize: 12, weight: .medium); return field }
            let stack = NSStackView(views: [label("참여 직원"), scroll, label("대표 직원"), lead, label("지침"), notes])
            stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 6
            for view in [scroll, notes] {
                view.widthAnchor.constraint(equalToConstant: 360).isActive = true
                view.heightAnchor.constraint(equalToConstant: view.frame.height).isActive = true
            }
            stack.frame = CGRect(x: 0, y: 0, width: 360, height: stack.fittingSize.height)
            alert.accessoryView = stack
            alert.addButton(withTitle: "저장"); alert.addButton(withTitle: "취소")
            alert.buttons[0].target = self; alert.buttons[0].action = #selector(save)
            alert.buttons[1].target = self; alert.buttons[1].action = #selector(cancel); alert.buttons[1].keyEquivalent = "\u{1b}"
            alert.window.delegate = self
        }

        func show() { OptionWindows.show(alert.window) }
        var chosenMembers: [String] {
            let checked = Set(boxes.filter { $0.1.state == .on }.map(\.0)), known = Set(people.map(\.id))
            // Members the roster does not list keep their place; the gate decides about them.
            let kept = room.members.filter { checked.contains($0) || !known.contains($0) }
            return kept + people.map(\.id).filter { checked.contains($0) && !kept.contains($0) }
        }
        var chosenLead: String? { people.indices.contains(lead.indexOfSelectedItem) ? people[lead.indexOfSelectedItem].id : nil }
        var message: String { alert.informativeText }
        @objc private func membersChanged() { if !waiting { showMessage(Self.instructionsHint) } }

        @objc func save() {
            guard !waiting else { return }
            alert.window.makeFirstResponder(nil)
            let members = chosenMembers, leadID = chosenLead, description = instructions.string
            if let problem = RoomDialogs.membershipProblem(members: members, lead: leadID) { showMessage(problem); return }
            update(waiting: true)
            showMessage("서버에서 프로젝트 설정을 저장하고 있어요.")
            Task { [weak self] in
                guard let self else { return }
                await self.controller.saveProjectSettings(self.room, members: members, lead: leadID ?? "", description: description) { [weak self] problem in
                    guard let self, self.waiting else { return }
                    self.update(waiting: false)
                    if let problem { self.showMessage(problem) } else { self.close() }
                }
            }
        }
        private func update(waiting: Bool) {
            self.waiting = waiting
            for (_, box) in boxes { box.isEnabled = !waiting }
            lead.isEnabled = !waiting; instructions.isEditable = !waiting
            alert.buttons[0].isEnabled = !waiting
        }
        private func showMessage(_ text: String) { alert.informativeText = text; alert.layout() }
        @objc func cancel() { close() }
        private func close() { alert.window.orderOut(nil); finish() }
        func windowWillClose(_ notification: Notification) { finish() }
        private func finish() {
            if waiting { controller.cancelRoomSettings(room.id); waiting = false }
            let done = onClose; onClose = nil; done?()
        }
    }
    final class FlippedStack: NSView { override var isFlipped: Bool { true } }
    static func sectionDialog(_ old:String)->(NSAlert,NSTextField){
        let field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24));field.stringValue=old;field.setAccessibilityLabel("새 구역 이름")
        let alert=NSAlert();alert.messageText="‘\(old)’ 이름 바꾸기";alert.informativeText="이 묶음의 이름은 이 Mac의 hejo에만 저장돼요. 비우면 기본 이름으로 돌아가요.";alert.accessoryView=field
        alert.addButton(withTitle:"바꾸기");alert.addButton(withTitle:"취소");alert.window.initialFirstResponder=field;return(alert,field)
    }
    static func renameSection(_ old:String)->String? {let (alert,field)=sectionDialog(old);guard present(alert) == .alertFirstButtonReturn else{return nil};return String(field.stringValue.trimmingCharacters(in:.whitespacesAndNewlines).prefix(30))}
    static func renameRoom(_ old:String)->String? {
        let field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24));field.stringValue=old;field.setAccessibilityLabel("새 방 이름")
        while true {let alert=NSAlert();alert.messageText="#"+old+" 이름 바꾸기";alert.accessoryView=field;alert.addButton(withTitle:"바꾸기");alert.addButton(withTitle:"취소");alert.window.initialFirstResponder=field
            guard present(alert) == .alertFirstButtonReturn else{return nil};let name=name(field.stringValue)
            if !name.isEmpty{return name};let warning=NSAlert();warning.messageText="방 이름을 넣어 주세요";warning.informativeText="글자나 숫자가 들어간 이름이어야 해요.";_=present(warning)
        }
    }
    static func invite(_ people:[Employee],room:Room)->[String]? {
        let (alert,picks,_,_)=dialog(people:people,room:room)
        return OptionWindows.runModal(alert) == .alertFirstButtonReturn && !picks.chosen.isEmpty ? room.members+picks.chosen:nil
    }
    static func header(title:String,description:String)->(NSAlert,NSTextField,NSTextField) {
        let heading=NSTextField(string:title),detail=NSTextField(string:description)
        heading.setAccessibilityLabel("대화 제목");detail.setAccessibilityLabel("대화 설명")
        let stack=NSStackView(views:[NSTextField(labelWithString:"제목"),heading,NSTextField(labelWithString:"설명"),detail])
        stack.orientation = .vertical;stack.alignment = .leading;stack.spacing=6;stack.frame=CGRect(x:0,y:0,width:320,height:110)
        for field in [heading,detail] {field.widthAnchor.constraint(equalToConstant:320).isActive=true}
        let alert=NSAlert();alert.messageText="대화 제목과 설명";alert.informativeText="hejo에 표시할 글이에요.";alert.accessoryView=stack
        for title in ["저장","취소","기본값 복원"] {alert.addButton(withTitle:title)}
        alert.window.initialFirstResponder=heading
        return (alert,heading,detail)
    }
    static func deletion(_ room:Room)->NSAlert {
        let alert=NSAlert();alert.alertStyle = .warning;alert.messageText="#"+room.title+" 방을 삭제할까요?"
        alert.informativeText="삭제하면 글이 모두 사라지고 되돌릴 수 없어요. 글을 남기려면 ‘보관’을 쓰세요.\n\n이 방에만 쓰인 첨부와 사진도 지워져요. 직원이 이미 받은 내용은 직원 기억에 남을 수 있어요."
        alert.addButton(withTitle:"삭제");alert.addButton(withTitle:"취소");return alert
    }
}

extension ConversationView {
    func memberMenu(_ employee:String)->NSMenu? {
        let model=controller.model
        guard let room=model.isHome ? model.homeChannel:model.selected.flatMap({model.groups[$0.employee]}),room.members.contains(employee) else{return nil}
        let menu=NSMenu();let item=RoomActionItem("이 방에서 빼기"){[weak self] in Task{await self?.controller.roomCommand("room_save",room:room,members:room.members.filter{$0 != employee})}}
        item.isEnabled=room.members.count>2 && room.lead != employee
        item.toolTip=room.lead==employee ? "대표 직원을 먼저 바꿔 주세요.":room.members.count<=2 ? "직원은 2명 이상이어야 해요.":nil
        menu.addItem(item);return menu
    }
    func groupMenu(_ room:Room)->NSMenu {
        let menu=NSMenu(),model=controller.model
        menu.addItem(RoomActionItem("프로젝트 설정…"){[weak self] in self?.openProjectSettings(room)});menu.addItem(.separator())
        if model.homeChannel?.id != room.id {menu.addItem(RoomActionItem("고정 방으로 지정"){[weak self] in self?.changeHomeChannel(room.id)});menu.addItem(.separator())}
        appendPinMenu(menu,room:room.id);menu.addItem(.separator())
        menu.addItem(RoomActionItem(model.muted.contains(room.id) ? "알림 켜기":"알림 끄기"){model.toggleMute(room.id)});menu.addItem(.separator())
        menu.addItem(RoomActionItem("이름 바꾸기…"){[weak self] in
            guard let self,let name=RoomDialogs.renameRoom(room.title) else{return};Task{await self.controller.roomCommand("room_save",room:room,title:name)}
        })
        menu.addItem(pictureMenu(kind:"room",id:room.id,name:room.title))
        if room.picture != nil {menu.addItem(RoomActionItem("사진 지우기"){[weak self] in Task{_ = await self?.controller.changePicture(kind:"room",id:room.id,url:nil)}})}
        menu.addItem(.separator())
        menu.addItem(RoomActionItem("직원 추가…"){[weak self] in guard let self,let members=RoomDialogs.invite(model.employees,room:room) else{return};Task{await self.controller.roomCommand("room_save",room:room,members:members)}})
        let lead=NSMenuItem(title:"대표 직원 바꾸기",action:nil,keyEquivalent:""),choices=NSMenu()
        for person in model.employees where room.members.contains(person.id) {let item=RoomActionItem(person.name){[weak self] in Task{await self?.controller.roomCommand("room_save",room:room,lead:person.id)}};item.state=room.lead==person.id ? .on:.off;choices.addItem(item)}
        lead.submenu=choices;menu.addItem(lead)
        menu.addItem(RoomActionItem("목록에서 빼기"){model.hide(room.id)})
        menu.addItem(RoomActionItem("보관…"){[weak self] in
            let alert=NSAlert();alert.alertStyle = .warning;alert.messageText="#"+room.title+" 방을 보관할까요?";alert.informativeText="글은 그대로 남고, 방 목록 아래 ‘방 추가’의 ‘보관된 방’에서 다시 꺼낼 수 있어요.";alert.addButton(withTitle:"보관");alert.addButton(withTitle:"취소")
            if OptionWindows.runModal(alert) == .alertFirstButtonReturn {Task{await self?.controller.roomCommand("room_archive",room:room,archived:true)}}
        })
        menu.addItem(RoomActionItem("삭제…"){[weak self] in if OptionWindows.runModal(RoomDialogs.deletion(room)) == .alertFirstButtonReturn {Task{await self?.controller.roomCommand("room_delete",room:room)}}})
        return menu
    }

}
