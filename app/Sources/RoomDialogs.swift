import AppKit

/// Native room dialogs; they collect intent while the gate owns canonical room state.
@MainActor enum RoomDialogs {
    static var present:(NSAlert)->NSApplication.ModalResponse = {OptionWindows.runModal($0)}
    struct Choice {var title:String;var members:[String];var lead:String}
    final class Picks:NSView {
        override var isFlipped:Bool {true}
        var boxes:[(String,NSButton)]=[]
        init(_ people:[Employee],inside:Set<String>=[],editing:Bool=false) {
            super.init(frame:.zero)
            let heading=NSTextField(labelWithString:"에이전트");heading.font = .systemFont(ofSize:11,weight:.semibold);heading.textColor = .secondaryLabelColor;heading.frame=CGRect(x:4,y:4,width:312,height:18);addSubview(heading)
            for (index,person) in people.enumerated() {
                let joined=inside.contains(person.id)
                let box=NSButton(checkboxWithTitle:person.name+(joined ? " (참여 중)":""),target:nil,action:nil)
                box.isEnabled = editing || !joined
                if editing && joined { box.state = .on }
                box.frame=CGRect(x:10,y:26+index*22,width:302,height:22)
                box.setAccessibilityLabel(editing ? person.name : box.title+(joined ? "":" 초대"));boxes.append((person.id,box));addSubview(box)
            }
            frame=CGRect(x:0,y:0,width:316,height:30+people.count*22)
        }
        required init?(coder:NSCoder){nil}
        var chosen:[String] {boxes.filter{$0.1.isEnabled && $0.1.state == .on}.map(\.0)}
    }
    static func name(_ typed:String)->String {
        String(typed.trimmingCharacters(in:.whitespacesAndNewlines).prefix(80))
    }
    static func dialog(people:[Employee],room:Room?=nil,editing:Bool=false)->(NSAlert,Picks,NSTextField,NSPopUpButton) {
        let picks=Picks(people,inside:Set(room?.members ?? []),editing:editing),field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24)),lead=NSPopUpButton(frame:.zero,pullsDown:false)
        field.placeholderString="방 이름 (예: 새 프로젝트)";field.setAccessibilityLabel("방 이름")
        lead.addItems(withTitles:people.map(\.name));lead.setAccessibilityLabel("대표 에이전트")
        let scroll=NSScrollView(frame:CGRect(x:0,y:0,width:320,height:min(220,picks.frame.height+2)))
        scroll.documentView=picks;scroll.hasVerticalScroller=true;scroll.borderType = .bezelBorder;scroll.drawsBackground=false
        scroll.widthAnchor.constraint(equalToConstant:320).isActive=true;scroll.heightAnchor.constraint(equalToConstant:scroll.frame.height).isActive=true
        let heading=NSTextField(labelWithString:"초대할 에이전트");heading.font = .systemFont(ofSize:12,weight:.medium)
        var views:[NSView]=[scroll]
        if room==nil {views=[field,heading,scroll,NSTextField(labelWithString:"대표 에이전트"),lead]}
        let stack=NSStackView(views:views);stack.orientation = .vertical;stack.alignment = .leading;stack.spacing=8;stack.frame=CGRect(x:0,y:0,width:320,height:stack.fittingSize.height)
        let alert=NSAlert();alert.accessoryView=stack
        alert.messageText=room.map{"#"+$0.title+"에 에이전트 추가"} ?? "새 방 만들기"
        alert.informativeText=room == nil ? "방을 만들고 함께할 에이전트를 초대해요.":"이 방에 초대할 에이전트를 고르세요. 추가한 뒤 @이름으로 부를 수 있어요."
        alert.addButton(withTitle:room == nil ? "만들기":"초대");alert.addButton(withTitle:"취소");if room != nil {alert.buttons[0].isEnabled=picks.boxes.contains{$0.1.isEnabled}};alert.window.initialFirstResponder=room==nil ? field:picks
        if editing {
            alert.messageText = "구성원 편집"
            alert.informativeText = "선택한 에이전트가 이 방에 참여해요. 한 명 이상 남겨 주세요."
            alert.buttons[0].title = "저장"
        }
        return (alert,picks,field,lead)
    }
    static func create(_ people:[Employee],allowSingle:Bool=false)->Choice? {
        let (alert,picks,field,lead)=dialog(people:people)
        while present(alert) == .alertFirstButtonReturn {
            let title=name(field.stringValue),members=picks.chosen
            if title.isEmpty {let error=NSAlert();error.messageText="방 이름을 넣어 주세요";error.informativeText="글자나 숫자가 들어간 이름이어야 해요.";_=present(error);continue}
            if allowSingle, members.count == 1 { return .init(title:title,members:members,lead:members[0]) }
            if members.count>=2,people.indices.contains(lead.indexOfSelectedItem),members.contains(people[lead.indexOfSelectedItem].id) {return .init(title:title,members:members,lead:people[lead.indexOfSelectedItem].id)}
            let error=NSAlert();error.messageText=allowSingle ? "에이전트를 고르고 대표를 확인해 주세요." : "에이전트를 2명 이상 고른 뒤 대표를 선택해 주세요.";_=present(error)
        }
        return nil
    }
    static func sectionDialog(_ old:String)->(NSAlert,NSTextField){
        let field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24));field.stringValue=old;field.setAccessibilityLabel("새 구역 이름")
        let alert=NSAlert();alert.messageText="‘\(old)’ 이름 바꾸기";alert.informativeText="이 묶음의 이름은 이 Mac의 hejo에만 저장돼요. 비우면 기본 이름으로 돌아가요.";alert.accessoryView=field
        alert.addButton(withTitle:"바꾸기");alert.addButton(withTitle:"취소");alert.window.initialFirstResponder=field;return(alert,field)
    }
    static func renameSection(_ old:String)->String? {let (alert,field)=sectionDialog(old);guard present(alert) == .alertFirstButtonReturn else{return nil};return String(field.stringValue.trimmingCharacters(in:.whitespacesAndNewlines).prefix(30))}
    static func renameRoom(_ old:String)->String? {
        let field=NSTextField(frame:CGRect(x:0,y:0,width:320,height:24));field.stringValue=old;field.setAccessibilityLabel("새 방 이름")
        while true {let alert=NSAlert();alert.messageText="#"+old+" 이름 바꾸기";alert.accessoryView=field;alert.addButton(withTitle:"바꾸기");alert.addButton(withTitle:"취소");alert.window.initialFirstResponder=field
            guard present(alert) == .alertFirstButtonReturn else{return nil}
            field.validateEditing()
            let name=name(field.stringValue)
            if !name.isEmpty{return name};let warning=NSAlert();warning.messageText="방 이름을 넣어 주세요";warning.informativeText="글자나 숫자가 들어간 이름이어야 해요.";_=present(warning)
        }
    }
    static func pinTitle(_ slot: Int) -> String {
        slot == 1 ? "맨 위에 고정" : "\(slot)번째 자리에 고정"
    }
    static func confirmArchive(_ room: Room) -> Bool {
        let alert = NSAlert()
        alert.alertStyle = .warning
        alert.messageText = "#\(room.title) 방을 보관할까요?"
        alert.informativeText = "글은 그대로 남고, 작업실 설정이나 방 목록의 ‘보관된 방’에서 다시 꺼낼 수 있어요."
        alert.addButton(withTitle: "보관")
        alert.addButton(withTitle: "취소")
        return present(alert) == .alertFirstButtonReturn
    }
    static func confirmPastedPicture(_ png: Data, in room: Room) -> Bool {
        guard let image = NSImage(data: png) else { return false }
        let preview = NSImageView(frame: NSRect(x: 0, y: 0, width: 160, height: 160))
        preview.image = image
        preview.imageScaling = .scaleProportionallyUpOrDown
        preview.setAccessibilityLabel("붙여넣을 방 사진 미리보기")
        let alert = NSAlert()
        alert.messageText = "‘\(room.title)’의 사진을 바꿀까요?"
        alert.accessoryView = preview
        alert.addButton(withTitle: "바꾸기")
        alert.addButton(withTitle: "취소")
        return present(alert) == .alertFirstButtonReturn
    }
    static func invite(_ people:[Employee],room:Room)->[String]? {
        let (alert,picks,_,_)=dialog(people:people,room:room)
        return OptionWindows.runModal(alert) == .alertFirstButtonReturn && !picks.chosen.isEmpty ? room.members+picks.chosen:nil
    }
    static func editMembers(_ people: [Employee], room: Room) -> [String]? {
        let (alert, picks, _, _) = dialog(people: people, room: room, editing: true)
        guard present(alert) == .alertFirstButtonReturn else { return nil }
        let selected = picks.chosen
        let members = room.members.filter { selected.contains($0) } + selected.filter { !room.members.contains($0) }
        return members.isEmpty || members == room.members ? nil : members
    }
    static func header(title:String,description:String,isRoom:Bool = false)->(NSAlert,NSTextField,NSTextField) {
        let heading=NSTextField(string:title),detail=NSTextField(string:description)
        let titleLabel = isRoom ? "방 이름" : "제목"
        let descriptionLabel = isRoom ? "업무 역할" : "설명"
        heading.setAccessibilityLabel(isRoom ? titleLabel : "대화 제목")
        detail.setAccessibilityLabel(isRoom ? descriptionLabel : "대화 설명")
        let stack=NSStackView(views:[NSTextField(labelWithString:titleLabel),heading,NSTextField(labelWithString:descriptionLabel),detail])
        stack.orientation = .vertical;stack.alignment = .leading;stack.spacing=6;stack.frame=CGRect(x:0,y:0,width:320,height:110)
        for field in [heading,detail] {field.widthAnchor.constraint(equalToConstant:320).isActive=true}
        let alert=NSAlert();alert.messageText=isRoom ? "방 이름과 업무 역할" : "대화 제목과 설명"
        alert.informativeText=isRoom ? "이 역할은 이 방의 요청과 함께 에이전트에게 전달돼요." : "hejo에 표시할 글이에요."
        alert.accessoryView=stack
        for title in isRoom ? ["저장","취소"] : ["저장","취소","기본값 복원"] {alert.addButton(withTitle:title)}
        alert.window.initialFirstResponder=heading
        return (alert,heading,detail)
    }
    static func deletion(_ room:Room)->NSAlert {
        let alert=NSAlert();alert.alertStyle = .warning;alert.messageText="#"+room.title+" 방을 삭제할까요?"
        alert.informativeText="삭제하면 글이 모두 사라지고 되돌릴 수 없어요. 글을 남기려면 ‘보관’을 쓰세요.\n\n이 방에만 쓰인 첨부와 사진도 지워져요. 에이전트가 이미 받은 내용은 기억에 남을 수 있어요."
        alert.addButton(withTitle:"삭제");alert.addButton(withTitle:"취소");return alert
    }
}

extension ConversationView {
    func memberMenu(_ employee:String)->NSMenu? {
        let model=controller.model
        guard let room=model.isHome ? model.homeChannel:model.selected.flatMap({model.groups[$0.employee]}),room.members.contains(employee) else{return nil}
        let menu = NSMenu()
        menu.autoenablesItems = false
        menu.addItem(roomRemoveItem(room, employee: employee, title: "이 방에서 빼기"))
        return menu
    }

    private typealias RosterChange = (members: [String]?, lead: String?)

    private func roomRosterAction(
        _ original: Room, isCurrent: @escaping () -> Bool,
        change: @escaping (Room, [Employee]) -> RosterChange?
    ) -> () -> Void {
        let epoch = controller.client.connectionEpoch
        func currentRoom(_ controller: ConversationController) -> Room? {
            guard isCurrent(), controller.canSend, controller.client.connectionEpoch == epoch,
                  let room = controller.model.groups[original.id], room.archived == original.archived,
                  room.archived != true || original.isEmptyArchive,
                  room.members == original.members, room.lead == original.lead else { return nil }
            return room
        }
        return { [weak self] in
            guard let controller = self?.controller, let room = currentRoom(controller),
                  let proposed = change(room, controller.model.employees) else { return }
            Task {
                guard let room = currentRoom(controller) else { return }
                let staff = Set(controller.model.employees.map(\.id))
                let members = proposed.members ?? room.members
                guard !members.isEmpty, members.allSatisfy(staff.contains) else { return }
                await controller.roomCommand("room_save", room: room, members: proposed.members, lead: proposed.lead)
            }
        }
    }

    func roomInviteItem(_ room: Room, isCurrent: @escaping () -> Bool = { true }) -> RoomActionItem {
        RoomActionItem("에이전트 추가…", action: roomRosterAction(room, isCurrent: isCurrent) { current, staff in
            guard let members = RoomDialogs.invite(staff, room: current) else { return nil }
            return (members, nil)
        })
    }

    func roomLeadItem(_ room: Room, isCurrent: @escaping () -> Bool = { true }) -> NSMenuItem {
        let item = NSMenuItem(title: "대표 에이전트 바꾸기", action: nil, keyEquivalent: "")
        let choices = NSMenu()
        for person in controller.model.employees where room.members.contains(person.id) {
            let action = roomRosterAction(room, isCurrent: isCurrent) { current, _ in
                guard current.lead != person.id else { return nil }
                return (nil, person.id)
            }
            let choice = RoomActionItem(person.name, action: action)
            choice.state = room.lead == person.id ? .on : .off
            choices.addItem(choice)
        }
        item.submenu = choices
        return item
    }

    func roomRemoveItem(
        _ room: Room, employee: String, title: String, isCurrent: @escaping () -> Bool = { true }
    ) -> RoomActionItem {
        let canEditMembers = controller.client.canEditRoomMembers
        let minimum = canEditMembers ? 1 : 2
        let reason = room.members.count <= minimum ? "에이전트는 \(minimum)명 이상이어야 해요." :
            (!canEditMembers && room.lead == employee ? "대표 에이전트를 먼저 바꿔 주세요." : nil)
        let action = roomRosterAction(room, isCurrent: isCurrent) { current, _ in
            guard reason == nil, current.members.contains(employee) else { return nil }
            return (current.members.filter { $0 != employee }, nil)
        }
        let item = RoomActionItem(title, action: action)
        item.isEnabled = reason == nil
        item.toolTip = reason
        return item
    }
    func createRoom(){if let choice=RoomDialogs.create(controller.model.employees,allowSingle:controller.client.canEditRoomMembers){Task {await controller.roomCommand("room_save",title:choice.title,members:choice.members,lead:choice.lead)}}}
    func membershipMenuItem(_ room: Room) -> RoomActionItem {
        guard controller.client.canEditRoomMembers else { return roomInviteItem(room) }
        return RoomActionItem("구성원 편집…", action: roomRosterAction(room, isCurrent: { true }) { current, staff in
            guard let members = RoomDialogs.editMembers(staff, room: current) else { return nil }
            return (members, nil)
        })
    }
    func renameGroupRoom(_ id: String) {
        let epoch = controller.client.connectionEpoch
        guard controller.canSend, let room = controller.model.groups[id], room.archived != true,
              let title = RoomDialogs.renameRoom(room.title), title != room.title else { return }
        Task {
            guard controller.client.connectionEpoch == epoch, let current = controller.model.groups[id],
                  current.archived != true, current.title == room.title else { return }
            await controller.roomCommand("room_save", room: current, title: title)
        }
    }
    func editGroupHeader(_ id: String, isCurrent: @escaping () -> Bool = { true }) {
        let epoch = controller.client.connectionEpoch
        guard let original = controller.model.groups[id], original.archived != true else { return }
        let role = original.description ?? ""
        let (alert, name, detail) = RoomDialogs.header(title: original.title, description: role, isRoom: true)
        guard OptionWindows.runModal(alert) == .alertFirstButtonReturn else { return }
        name.validateEditing()
        detail.validateEditing()
        let title = name.stringValue == original.title ? nil : name.stringValue
        let description = detail.stringValue == role ? nil : detail.stringValue
        guard title != nil || description != nil else { return }
        Task {
            guard isCurrent(), controller.client.connectionEpoch == epoch,
                  let room = controller.model.groups[id], room.archived != true,
                  title == nil || room.title == original.title,
                  description == nil || (room.description ?? "") == role else { return }
            await controller.roomCommand("room_save", room: room, title: title, description: description)
        }
    }
    func setGroupArchived(_ id: String, archived: Bool) {
        let epoch = controller.client.connectionEpoch
        guard controller.canSend, let room = controller.model.groups[id], (room.archived == true) != archived,
              !archived || RoomDialogs.confirmArchive(room) else { return }
        Task {
            guard controller.client.connectionEpoch == epoch, let current = controller.model.groups[id],
                  (current.archived == true) != archived else { return }
            await controller.roomCommand("room_archive", room: current, archived: archived)
        }
    }
    func clearGroupPicture(_ id: String) {
        let epoch = controller.client.connectionEpoch
        Task {
            guard controller.canSend, controller.client.connectionEpoch == epoch,
                  let room = controller.model.groups[id], room.archived != true, room.picture != nil else { return }
            _ = await controller.changePicture(kind: "room", id: id, png: nil)
        }
    }
    func deleteGroupRoom(_ id: String) {
        let epoch = controller.client.connectionEpoch
        guard controller.canSend, let room = controller.model.groups[id],
              RoomDialogs.present(RoomDialogs.deletion(room)) == .alertFirstButtonReturn else { return }
        Task {
            guard controller.client.connectionEpoch == epoch,
                  let current = controller.model.groups[id], current.title == room.title else { return }
            await controller.roomCommand("room_delete", room: current)
        }
    }
    func groupMenu(_ room:Room)->NSMenu {
        let menu=NSMenu(),model=controller.model
        if model.homeChannel?.id != room.id {menu.addItem(RoomActionItem("고정 방으로 지정"){[weak self] in self?.changeHomeChannel(room.id)});menu.addItem(.separator())}
        appendPinMenu(menu,room:room.id);menu.addItem(.separator())
        menu.addItem(RoomActionItem(model.muted.contains(room.id) ? "알림 켜기":"알림 끄기"){model.toggleMute(room.id)});menu.addItem(.separator())
        menu.addItem(RoomActionItem("이름 바꾸기…"){[weak self] in self?.renameGroupRoom(room.id)})
        menu.addItem(pictureMenu(kind:"room",id:room.id,name:room.title))
        if room.picture != nil {menu.addItem(RoomActionItem("사진 지우기"){[weak self] in self?.clearGroupPicture(room.id)})}
        menu.addItem(.separator())
        menu.addItem(membershipMenuItem(room))
        menu.addItem(roomLeadItem(room))
        menu.addItem(RoomActionItem("목록에서 빼기"){model.hide(room.id)})
        menu.addItem(RoomActionItem("보관…"){[weak self] in self?.setGroupArchived(room.id,archived:true)})
        menu.addItem(RoomActionItem("삭제…"){[weak self] in self?.deleteGroupRoom(room.id)})
        return menu
    }

}
