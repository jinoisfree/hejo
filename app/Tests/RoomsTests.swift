import AppKit

/// AT70/71/80: room state shares durable seq/cache, group identity differs from the speaker.
@MainActor func roomsTests(resourceDirectory:URL,outputDirectory:URL?=nil) async throws {
    let directory=FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString);defer{try? FileManager.default.removeItem(at:directory)}
    let store=try LocalStore(directory:directory),controller=try testConversation(client:GateClient(store:store,credentials:MemoryCredentials())),model=controller.model
    controller.receive(["type":"roster","employees":[["id":"alpha","name":"직원 A","aliases":["first"]],["id":"beta","name":"직원 B","aliases":["second"]],["id":"gamma","name":"직원 C","aliases":["outside"]]]])
    try await controller.client.receive(["v":1,"type":"welcome","device_id":"fake-device","gate_version":"test","head_seq":0,"employees":try JSONSerialization.jsonObject(with:JSONEncoder().encode(model.employees)),"rooms":[]])
    try await controller.client.receive(["v":1,"type":"sync_done","ref":"hello","through":0,"more":false,"head_seq":0])
    try roomDescriptionSaveModeTests()
    let room="11111111-1111-4111-8111-111111111111",thread="22222222-2222-4222-8222-222222222222"
    func apply(_ row:[String:Any])throws {let frame=row.merging(["v":1,"seq":store.settings.applied+1]){$1};try store.append(frame);controller.receive(frame)}
    let data:[String:Any]=["id":room,"title":"시험 방","description":"함께 확인","members":["alpha","beta"],"lead":"beta","picture":NSNull(),"archived":false]
    try apply(["type":"room","room":data]);let key=ConversationKey(employee:room,thread:thread)
    try apply(["type":"message","msg_id":"owner-one","employee":"beta","room":room,"thread":thread,"role":"owner","text":"첫 질문","files":[],"buttons":[],"ts":"2026-01-01T00:00:00Z"])
    try apply(["type":"message","msg_id":"answer-one","employee":"alpha","room":room,"thread":thread,"role":"employee","text":"첫 답","files":[],"buttons":[],"reply_state":"asked","ts":"2026-01-02T00:00:00Z"])
    try apply(["type":"edit","room":room,"msg_id":"answer-one","text":"편집한 답","final":true])
    try apply(["type":"state","room":room,"msg_id":"answer-one","reply_state":"answered"])
    try check(model.rooms.count==4 && model.room(for:room)?.kind == .group,"AT70 group plus direct projection")
    try check(model.messages["answer-one"]?.key==key && model.messages["answer-one"]?.speaker=="alpha","AT71 conversation scope differs from speaker")
    try check(model.sidebar.zone(room)==model.sidebar.sections[0].id && model.sidebar.items.first{$0.id==room}?.members==["alpha","beta"],"AT70 new group in first section faces")
    try check(model.header(room).title=="시험 방" && model.header(room).description=="함께 확인","AT70 canonical room title description")
    let view=ConversationView(controller:controller);view.frame=CGRect(x:0,y:0,width:850,height:620);view.chooseEmployee(room);view.refresh()
    try check(view.editor.editor.mentions==["직원 A","직원 B"],"AT71 autocomplete only room members")
    view.editor.editor.string="@직원";view.editor.editor.setSelectedRange(NSRange(location:3,length:0))
    var choice=0;let candidates=view.editor.editor.completions(forPartialWordRange:NSRange(location:0,length:3),indexOfSelectedItem:&choice)
    try check(candidates==["@직원 A","@직원 B"],"AT71 native mention suggestions")
    let group=try homeRequire(model.groups[room],"AT70 group exists"),menu=view.groupMenu(group)
    try check(menu.items.filter{!$0.isSeparatorItem}.map(\.title)==["고정 방으로 지정","맨 위에 고정","2번째 자리에 고정","3번째 자리에 고정","4번째 자리에 고정","5번째 자리에 고정","알림 끄기","이름 바꾸기…","사진 바꾸기…","에이전트 추가…","대표 에이전트 바꾸기","목록에서 빼기","보관…","삭제…"],"AT70 group menu AC03 order")
    let (alert,picks,_,_)=RoomDialogs.dialog(people:model.employees,room:group)
    try check(alert.messageText=="#시험 방에 에이전트 추가" && picks.boxes.map{$0.1.isEnabled}==[false,false,true],"AT70 invite existing members dimmed")
    try check(view.memberMenu("alpha")?.items.first?.isEnabled==false,"AT70 cannot remove below two members")
    try check(RoomDialogs.deletion(group).informativeText.contains("에이전트가 이미 받은 내용은 기억에 남을 수 있어요"),"AT70 irreversible delete warning")
    view.changeHomeChannel(nil);controller.setText("direct draft")
    view.changeHomeChannel(room);try check(controller.draft.text.isEmpty,"AT80 channel draft starts separate")
    controller.setText("channel draft");view.changeHomeChannel(nil)
    try check(controller.draft.text=="direct draft","AT80 switching restores direct home draft")
    view.changeHomeChannel(room);try check(controller.draft.text=="channel draft","AT80 switching restores channel draft")
    model.configureHome{$0.members=["beta"]};controller.pickHome("alpha");view.refresh()
    try check(controller.draft.picks.contains("alpha") && view.editor.editor.mentions==["직원 A","직원 B"],"AT80 channel ignores direct home exclusions")
    model.configureHome{$0.muted=true};try check(model.petMuted.contains(room) && model.petMuted.contains("beta") && model.petMuted.contains("alpha"),"AT80 home mute covers channel and included directs")
    model.configureHome{$0.muted=false}
    try check(model.homeThreads.map(\.key)==[key],"AT80 channel mode shows channel journal only")
    for (text,picked,expected) in [("질문",Optional("alpha"),"@직원 A 질문"),("",Optional("alpha"),"@직원 A"),("@직원 B 질문",Optional("alpha"),"@직원 B 질문"),("@first 질문",Optional("beta"),"@직원 A 질문"),("질문",nil,"질문"),("@outside 질문",Optional("alpha"),"@직원 C 질문"),("@직원 A @직원 B",nil,"@직원 A @직원 B")] {
        try check(model.home.channelPost(text,picked:picked).text==expected,"AT80 channel post literal "+expected)
    }
    model.markAllRead(HomeRoom.id);try check(model.memberState.read("thread:"+room+"/"+thread)==3,"AT87 channel read key uses original post seq, excluding edit and state")
    if let outputDirectory {
        try FileManager.default.createDirectory(at:outputDirectory,withIntermediateDirectories:true)
        model.toggleSection(model.sidebar.sections[0].id);view.chooseEmployee(room);view.refresh();view.chooseThread(key)
        let window=NSWindow(contentRect:view.frame,styleMask:[.borderless],backing:.buffered,defer:false);window.isReleasedWhenClosed=false;window.backgroundColor = .white;window.contentView=view;window.orderFrontRegardless();view.layoutSubtreeIfNeeded();await pause(0.2)
        let rep=view.bitmapImageRepForCachingDisplay(in:view.bounds)!;view.cacheDisplay(in:view.bounds,to:rep);try rep.representation(using:.png,properties:[:])!.write(to:outputDirectory.appendingPathComponent("hejo.png"))
        window.orderOut(nil)

    }
    view.changeHomeChannel(nil) // C27 excludes the chosen home channel; archive recovery below exercises a normal room.
    model.pin(room,slot:1)
    try apply(["type":"room","room":data.merging(["archived":true]){$1}]);try check(!model.sidebar.items.contains{$0.id==room} && !model.pinned.contains(room) && model.timeline(key).count==2,"AT70 archive preserves messages clears pin")
    try apply(["type":"room","room":data]);try check(model.sidebar.items.contains{$0.id==room},"AT70 restore room")
    model.pin(room,slot:1)
    let activeRecovered=try ConversationModel(store:LocalStore(directory:directory))
    try check(activeRecovered.pinned.contains(room) && activeRecovered.groups[room]?.archived==false,"AT70 history replay preserves newer active-room pin")
    try apply(["type":"room_deleted","id":room])
    try check(model.groups[room]==nil && !model.pinned.contains(room) && model.timeline(key).isEmpty && !model.sidebar.items.contains{$0.id==room},"AT70 room delete clears projection")
    let cache=try String(contentsOf:store.cacheURL);try check(!cache.contains("편집한 답") && !cache.contains("첫 질문") && !cache.contains("시험 방"),"AT70 cache body metadata redacted")
    try check(store.records.compactMap{$0["seq"] as? Int}==Array(1...8),"AT70 cache seq no gaps")
    try check(store.records[0]["room"] as? [String:Bool]==nil && (store.records[0]["room"] as? [String:Any])?["deleted"] as? Bool==true,"AT70 cached room tombstone")
    let recovered=try ConversationModel(store:LocalStore(directory:directory));try check(recovered.messages.isEmpty && recovered.groups.isEmpty && recovered.applied==8,"AT70 restart cache remains deleted")
    try stagedRoomReaderTests()
    print("AT-HF-70/71/80 ROOMS PASS")
}

@MainActor private func stagedRoomReaderTests() throws {
    let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer { try? FileManager.default.removeItem(at: directory) }
    let store = try LocalStore(directory: directory)
    let roomID = "11111111-1111-4111-8111-111111111111"
    let threadID = "22222222-2222-4222-8222-222222222222"
    let room: [String: Any] = ["id": roomID, "title": "시험 방", "description": "",
                              "members": ["alpha"], "lead": "alpha", "archived": false]
    try store.append(["v": 1, "type": "room", "seq": 1, "room": room])
    try store.append(["v": 1, "type": "message", "seq": 2, "msg_id": "fixture-reply",
                      "employee": "alpha", "room": roomID, "thread": threadID, "role": "employee",
                      "text": "시험 답장", "files": [], "buttons": [], "ts": "2026-01-01T00:00:00Z"])
    let model = try ConversationModel(store: store)
    try check(model.groups[roomID]?.members == ["alpha"] && model.groups[roomID]?.lead == "alpha",
              "Single-member room is available after replay")

    let archived = room.merging(["members": [String](), "lead": NSNull(), "archived": true]) { _, new in new }
    try store.append(["v": 1, "type": "room", "seq": 3, "room": archived])
    let recovered = try ConversationModel(store: LocalStore(directory: directory))
    let key = ConversationKey(employee: roomID, thread: threadID)
    try check(recovered.groups[roomID]?.members == [] && recovered.groups[roomID]?.lead == nil
              && recovered.groups[roomID]?.archived == true && recovered.applied == 3
              && recovered.timeline(key).map(\.id) == ["fixture-reply"],
              "Empty archived room keeps its identity and conversation after replay")
}

@MainActor func roomsNetwork(_ args:[String]) async throws {
    if args.contains("--membership") { try await roomMembershipNetwork(args); return }
    let secondToken = try homeRequire(args.dropFirst(5).first, "second fixture device token")
    let store=try LocalStore(directory:URL(fileURLWithPath:args[2])),client=GateClient(store:store,credentials:MemoryCredentials()),controller=try testConversation(client:client),model=controller.model,view=ConversationView(controller:controller)
    try client.pair(address:args[3],code:args[4],device:"fake room app");try await waitFor{controller.canSend}
    await controller.roomCommand("room_save",title:"함께",members:["alpha","beta"],lead:"beta");try await waitFor{model.groups.count==1}
    let room=model.groups.values.first!.id
    try await roomDescriptionEditsNetwork(view, room: room)
    let settings = PetSettingsWindow()
    let preview = settings.roomPermissions
    preview.bind(view)
    let update = controller.onChange
    controller.onChange = { [weak controller, weak preview] in
        update?()
        guard let controller else { return }
        preview?.refresh(from: controller)
    }
    preview.onPreview = { id, prompt in
        try await controller.files.roomPermissionPreview(room: id, prompt: prompt)
    }
    let previewHead = store.settings.applied
    for (prompt, expected) in [
        ("도구 전체 수정 허용?", "전체 초안"),
        ("가이드북 전체 수정 허용. 도구 전체 수정 허용?", "전체 초안"),
        ("가이드북 전체 수정 허용. 도구는 사용만 한다.", "가이드북 · 전체 수정 허용 (변경)\n도구 · 수정 불가 (유지)"),
        ("도구를 관리한다", "연결·회수와 원본 수정 중 어떤 작업인가요?"),
        ("월말 정산 가이드북만 수정할 수 있다", "원본을 확인할 수 없어"),
    ] {
        preview.editor.string = prompt
        preview.editor.didChangeText()
        preview.previewButton.performClick(nil)
        try await waitFor { preview.result.string.contains(expected) }
        if prompt.contains("?") {
            try check(preview.editor.string == prompt && !preview.result.string.contains("(변경)"),
                      "07A keeps permission questions editable without showing a partial change")
        }
        try check(store.settings.applied == previewHead, "07A live gate preview has no journal write")
    }
    let missing = try await controller.files.roomPermissionPreview(room: "missing-room", prompt: "가이드북 전체 수정 허용")
    try check(missing.status == .unavailable, "07A missing read route or room maps to unavailable")
    print("ROOM_PERMISSION_PREVIEW_GATE_APP_PASS")
    preview.sections.selectedSegment = 1
    _ = preview.sections.sendAction(preview.sections.action, to: preview.sections.target)
    try check(preview.shelf.status.stringValue.contains("조회할 스레드가 없어요") &&
              preview.shelf.table.numberOfRows == 0 && !preview.shelf.refreshButton.isEnabled &&
              store.settings.applied == previewHead, "a room without threads has no shelf query")
    preview.sections.selectedSegment = 0
    _ = preview.sections.sendAction(preview.sections.action, to: preview.sections.target)
    try await roomSettingsCommandsTest(settings, view: view, room: room, directory: store.directory)
    var expected=0
    func post(_ text:String,answers:Int,home:Bool=false,picked:String?=nil) async throws {
        if home {view.chooseHome();view.createThread();if let picked {controller.pickHome(picked)}}else{view.chooseEmployee(room);view.createThread()}
        controller.setText(text);await controller.sendCurrent(homeNew:home)
        expected += 1+answers
        try await waitFor{model.messages.count==expected}
        try check(model.selected?.employee==room,"AT80 channel wire scope")
        try check(model.typing.values.allSatisfy{$0>Date()},"AT71 current typing only")
    }
    try await post("ordinary",answers:1)
    preview.sections.selectedSegment = 1
    _ = preview.sections.sendAction(preview.sections.action, to: preview.sections.target)
    preview.shelf.threads.selectItem(at: 1)
    _ = preview.shelf.threads.sendAction(preview.shelf.threads.action, to: preview.shelf.threads.target)
    let shelfHead = store.settings.applied
    try await waitFor { preview.shelf.status.stringValue.contains("선반 조회를 지원하지 않아요") }
    try check(preview.shelf.table.numberOfRows == 0 && store.settings.applied == shelfHead,
              "a valid thread without a provider shows unsupported without writing")
    preview.sections.selectedSegment = 0
    _ = preview.sections.sendAction(preview.sections.action, to: preview.sections.target)
    print("ROOM_SHELF_NO_PROVIDER_GATE_APP_PASS")
    try await post("@first single",answers:1)
    try await post("@first @second both",answers:2)
    try await post("@outside ignored",answers:1)
    model.configureHome{$0.channel=room;$0.recipient="alpha"}
    try await post("face",answers:1,home:true,picked:"alpha")
    try await post("@직원 B explicit",answers:1,home:true,picked:"alpha")
    try await post("default",answers:1,home:true)
    try await post("@first alias",answers:1,home:true)
    try await post("@outside outside",answers:1,home:true,picked:"alpha")
    try await post("@직원 A @직원 B both",answers:2,home:true,picked:"alpha")
    view.chooseHome();view.createThread();controller.pickHome("alpha")
    controller.setText("");await controller.sendCurrent(homeNew:true)
    try check(controller.draft.picks == ["alpha"] && model.messages.count == expected, "empty channel post keeps target and creates no message")
    let original=try homeRequire(model.groups[room],"room before archive");model.pin(room,slot:1)
    await controller.roomCommand("room_archive",room:original,archived:true);try await waitFor{model.groups[room]?.archived==true}
    try check(!model.pinned.contains(room) && model.messages.count==expected,"AT70 network archive preserves")
    await controller.roomCommand("room_archive",room:model.groups[room],archived:false);try await waitFor{model.groups[room]?.archived==false}
    try check(model.selected?.employee==room,"AT70 unarchive opens room")
    await controller.roomCommand("room_save", title: "보조 작업실", description: "기존 보조 역할",
                                 members: ["alpha", "beta"], lead: "alpha")
    try await waitFor { model.groups.count == 2 }
    let other = try homeRequire(model.groups.values.first { $0.id != room }?.id, "other workroom")
    try await roomSettingsBasicInformationTest(settings, view: view, active: room, chosen: other)
    try await roomSettingsRosterTest(settings, view: view, active: room, chosen: other)
    view.chooseEmployee(other); view.createThread()
    controller.setText("보존할 방"); await controller.sendCurrent()
    try await waitFor { model.messages.count == expected + 2 }
    try await roomShelfNetworkTest(preview, controller: controller, roomA: room, roomB: other)
    try await roomOwnerDelegationNetworkTest(preview, view: view, origin: room, target: other)
    try await roomSettingsClipboardAndDeletionTest(settings, view: view, target: room, other: other)
    try check(!String(contentsOf:store.cacheURL).contains("@first single"),"AT70 live cache redaction")
    try await roomPermissionPolicyNetworkTest(preview, view: view, room: other, secondToken: secondToken)
    client.stop();print("ROOMS_APP_NETWORK_PASS")
}

@MainActor private func roomOwnerDelegationNetworkTest(
    _ page: RoomPermissionSettings, view: ConversationView, origin: String, target: String
) async throws {
    let controller = view.controller, client = controller.client, files = controller.files
    func selectOrigin(_ page: RoomPermissionSettings) throws {
        let item = try homeRequire(page.rooms.itemArray.first { ($0.representedObject as? String) == origin }, "management room")
        page.rooms.select(item)
        _ = page.rooms.sendAction(page.rooms.action, to: page.rooms.target)
    }
    try selectOrigin(page)
    page.onReadPolicy = { try await files.roomPermissionPolicy(room: $0) }
    page.onPreview = { try await files.roomPermissionPreview(room: $0, prompt: $1, prepare: true) }
    page.onSavePolicy = { try await files.saveRoomPermissionPolicy(room: $0, prompt: $1, approval: $2) }
    let targetBefore = controller.model.groups[target]
    let head = client.store.settings.applied
    func preview(_ draft: String) {
        page.editor.string = draft
        page.editor.didChangeText()
        page.previewButton.performClick(nil)
    }
    let ambiguous = "위임 등록: “새 보조 작업실” / 업무 지침 편집"
    preview(ambiguous)
    try await waitFor { page.result.string.contains("프롬프트를 다시 적어 주세요") }
    try check(page.editor.string == ambiguous && !page.saveButton.isEnabled, "rewrite preserves the unapproved owner draft")

    let register = ambiguous + " / 직접 적용\n위임 등록: “새 보조 작업실” / 도구 전체 수정 권한 회수 / 제안 전용"
    preview(register)
    try await waitFor { page.saveButton.isEnabled && page.result.string.contains("관리실 위임 · 변경") }
    try check(page.result.string.contains("새 보조 작업실 (\(target)) / 업무 지침 편집 / 직접 적용") &&
              page.result.string.contains("도구 전체 수정 권한 회수 / 제안 전용") && client.store.settings.applied == head,
              "owner sees the actual target and both modes before any write")

    var cancelled = false
    page.confirmPolicySave = { cancelled = true; return false }
    page.saveButton.performClick(nil)
    try await waitFor { cancelled && page.saveButton.isEnabled }
    try check(client.store.settings.applied == head, "owner confirmation cancellation writes no delegation")
    page.confirmPolicySave = { true }
    page.saveButton.performClick(nil)
    try await waitFor { client.store.settings.applied == head + 1 && page.result.string.hasPrefix("저장됨\n") }
    try check(controller.model.groups[target] == targetBefore, "registering a delegation leaves its target room unchanged")

    let epoch = client.connectionEpoch
    client.resume()
    try await waitFor { client.connectionEpoch > epoch && controller.canSend }
    let reopened = RoomPermissionSettings()
    reopened.bind(view)
    try selectOrigin(reopened)
    reopened.onReadPolicy = { try await files.roomPermissionPolicy(room: $0) }
    try await waitFor { reopened.editor.string == register && reopened.result.string.contains("업무 지침 편집 / 직접 적용") }

    preview("위임 모두 회수")
    try await waitFor { page.saveButton.isEnabled && page.result.string.contains("변경 후\n없음") }
    try check(client.store.settings.applied == head + 1, "revoking also waits for owner confirmation")
    page.saveButton.performClick(nil)
    try await waitFor { client.store.settings.applied == head + 2 && page.result.string.contains("관리실 위임\n없음") }
    let revoked = try await files.roomPermissionPolicy(room: origin)
    try check(revoked.prompt == "위임 모두 회수" && revoked.delegationDetail == "없음" &&
              controller.model.groups[target] == targetBefore, "the owner can revoke registered rules without a target write")

    let revised = "위임 모두 회수\n업무 지침: 회수 뒤에도 기존 작업을 정리한다."
    preview(revised)
    try await waitFor { page.saveButton.isEnabled && page.result.string.contains("관리실 위임 · 유지") }
    try check(client.store.settings.applied == head + 2, "revising the saved revocation leaves the journal unchanged before approval")
    page.saveButton.performClick(nil)
    try await waitFor { client.store.settings.applied == head + 3 && page.result.string.hasPrefix("저장됨\n") }
    let revisedState = try await files.roomPermissionPolicy(room: origin)
    try check(revisedState.prompt == revised && revisedState.delegationDetail == "없음" &&
              controller.model.groups[origin]?.description == "회수 뒤에도 기존 작업을 정리한다." &&
              controller.model.groups[target] == targetBefore, "re-editing the revocation saves just the role and preserves the empty scope")
    print("ROOM_OWNER_DELEGATION_GATE_APP_PASS")
}

@MainActor private func roomPermissionPolicyNetworkTest(
    _ page: RoomPermissionSettings, view: ConversationView, room: String, secondToken: String
) async throws {
    let controller = view.controller, client = controller.client
    let files = controller.files
    page.onReadPolicy = { try await files.roomPermissionPolicy(room: $0) }
    page.onPreview = { try await files.roomPermissionPreview(room: $0, prompt: $1, prepare: true) }
    let save: (String, String, String) async throws -> RoomPermissionState = {
        try await files.saveRoomPermissionPolicy(room: $0, prompt: $1, approval: $2)
    }
    page.onSavePolicy = save
    func waitForPolicy(_ step: String, _ done: () -> Bool) async throws {
        do { try await waitFor(8, done) }
        catch { throw TestFailure.assertion("07A \(step), seq \(client.store.settings.applied), result \(page.result.string)") }
    }
    let head = client.store.settings.applied
    let initial = try await files.roomPermissionPolicy(room: room)
    try check(initial.prompt == nil && initial.scopes.isEmpty, "historical room starts without an edit policy")
    let initialInstructions = "업무 지침: 완료한 항목을 한글로 정리한다."
    let grant = initialInstructions + "\n가이드북 전체 수정 허용. 도구 전체 수정 허용"
    page.editor.string = grant
    page.editor.didChangeText()
    page.previewButton.performClick(nil)
    try await waitForPolicy("grant preview") { page.saveButton.isEnabled }

    var confirmed = false
    page.confirmPolicySave = { confirmed = true; return false }
    page.saveButton.performClick(nil)
    try await waitForPolicy("owner cancels") { confirmed && page.saveButton.isEnabled }
    try check(client.store.settings.applied == head, "cancelling owner confirmation does not append a room record")

    page.confirmPolicySave = { true }
    page.saveButton.performClick(nil)
    try await waitForPolicy("grant saved") {
        client.store.settings.applied == head + 1 && page.result.string.contains("저장됨 · 적용 안 됨")
    }
    let saved = try await files.roomPermissionPolicy(room: room)
    try check(saved.prompt == grant && saved.detail.contains("가이드북 · 전체 수정 허용") &&
              saved.detail.contains("도구 · 전체 수정 허용"), "confirmed AppKit save persists both requested scopes")

    let revoke = initialInstructions + "\n가이드북 수정 권한 모두 회수"
    page.editor.string = revoke
    page.editor.didChangeText()
    try check(!page.saveButton.isEnabled, "editing clears the previous preview approval")
    page.previewButton.performClick(nil)
    try await waitForPolicy("revoke preview") {
        page.saveButton.isEnabled && page.result.string.contains("도구 · 전체 수정 허용 (유지)")
    }
    let interveningPrompt = grant + "."
    let intervening = try await files.roomPermissionPreview(room: room, prompt: interveningPrompt, prepare: true)
    let interveningApproval = try homeRequire(intervening.approval, "intervening authenticated approval")
    page.onSavePolicy = { room, prompt, approval in
        _ = try await save(room, interveningPrompt, interveningApproval)
        try await waitFor { client.store.settings.applied == head + 2 }
        return try await save(room, prompt, approval)
    }
    page.saveButton.performClick(nil)
    try await waitForPolicy("stale revoke refused") { page.result.string.contains("다시 미리 본 뒤 저장") }
    let afterStale = try await files.roomPermissionPolicy(room: room)
    try check(afterStale.prompt == interveningPrompt && afterStale.revision == head + 2 &&
              client.store.settings.applied == head + 2 && page.editor.string == revoke,
              "stale AppKit save keeps the intervening policy, draft, and sequence")

    page.onSavePolicy = save
    page.previewButton.performClick(nil)
    try await waitForPolicy("revoke preview after conflict") { page.saveButton.isEnabled }
    page.saveButton.performClick(nil)
    try await waitForPolicy("revocation saved") {
        client.store.settings.applied == head + 3 && page.result.string.contains("저장됨 · 적용 안 됨")
    }

    let permissionOnly = initialInstructions + "\n가이드북 전체 수정 허용"
    page.editor.string = permissionOnly
    page.editor.didChangeText()
    let secondStore = try LocalStore(directory: client.store.directory.deletingLastPathComponent()
        .appendingPathComponent("second-device", isDirectory: true))
    let secondClient = GateClient(store: secondStore, credentials: MemoryCredentials())
    defer { secondClient.stop() }
    let second = try testConversation(client: secondClient)
    try await secondClient.adopt(address: client.store.settings.address, device: "second fixture device", token: secondToken)
    try await waitForPolicy("second device replays room") { second.canSend && second.model.groups[room] != nil }
    try check(client.deviceID != nil && secondClient.deviceID != nil && client.deviceID != secondClient.deviceID,
              "the app receives the role edit from a distinct authenticated device")
    let updatedRole = "둘째 기기에서 바꾼 업무 지침"
    await second.roomCommand("room_save", room: second.model.groups[room], description: updatedRole)
    try await waitForPolicy("second device edits room role") { controller.model.groups[room]?.description == updatedRole }
    try check(page.editor.string == permissionOnly, "live room refresh keeps the pending permission draft")

    let epoch = client.connectionEpoch
    client.resume()
    try await waitForPolicy("app reconnects") { client.connectionEpoch > epoch && controller.canSend }
    let reopened = RoomPermissionSettings()
    reopened.bind(view)
    reopened.onReadPolicy = { try await files.roomPermissionPolicy(room: $0) }
    try await waitForPolicy("saved prompt reopens") { reopened.editor.string == revoke }
    try check(reopened.result.string == "가이드북 · 수정 불가\n도구 · 전체 수정 허용" &&
              client.store.settings.applied == head + 4 && page.editor.string == permissionOnly,
              "reconnect reads the raw saved prompt and leaves the open draft untouched")

    page.previewButton.performClick(nil)
    try await waitForPolicy("permission-only preview after role edit") {
        page.saveButton.isEnabled && page.result.string.contains("업무 지침 · 유지\n\(updatedRole)")
    }
    page.saveButton.performClick(nil)
    try await waitForPolicy("permission-only save") {
        client.store.settings.applied == head + 5 && page.result.string.contains("저장됨 · 적용 안 됨")
    }
    let savedPermissions = try await files.roomPermissionPolicy(room: room)
    try check(savedPermissions.prompt == permissionOnly && controller.model.groups[room]?.description == updatedRole &&
              savedPermissions.detail == "가이드북 · 전체 수정 허용\n도구 · 전체 수정 허용",
              "the prepared save keeps the updated role, raw prompt, and both scopes")

    let intendedRole = "다음 업무 지침을 의도해서 입력했다."
    page.editor.string = "업무 지침: \(intendedRole)\n가이드북 수정 권한 모두 회수"
    page.editor.didChangeText()
    page.previewButton.performClick(nil)
    try await waitForPolicy("intentional role preview") {
        page.saveButton.isEnabled && page.result.string.contains("업무 지침 · 변경\n현재\n\(updatedRole)\n변경 후\n\(intendedRole)")
    }
    try check(client.store.settings.applied == head + 5 && controller.model.groups[room]?.description == updatedRole,
              "both roles are visible for review before any write")
    page.saveButton.performClick(nil)
    try await waitForPolicy("intentional role saved") {
        client.store.settings.applied == head + 6 && controller.model.groups[room]?.description == intendedRole &&
        page.result.string.contains("저장됨 · 적용 안 됨")
    }

    let named = "‘검토용 원본’ 가이드북만 수정할 수 있다."
    page.editor.string = named
    page.editor.didChangeText()
    page.previewButton.performClick(nil)
    try await waitForPolicy("named original preview") {
        page.saveButton.isEnabled && page.result.string.contains("가이드북 · 검토용 원본만 수정 허용 (변경)") &&
        page.result.string.contains("가이드북 원본 ID · workshop-guide-fixture")
    }
    try check(client.store.settings.applied == head + 6, "named original preview leaves the room journal unchanged")
    page.saveButton.performClick(nil)
    try await waitForPolicy("named original saved") {
        client.store.settings.applied == head + 7 && page.result.string.contains("저장됨 · 적용 안 됨")
    }
    let namedPolicy = try await files.roomPermissionPolicy(room: room)
    try check(namedPolicy.prompt == named && namedPolicy.detail == "가이드북 · workshop-guide-fixture만 수정 허용\n도구 · 전체 수정 허용" &&
              controller.model.groups[room]?.description == intendedRole,
              "AppKit saves only the workshop original chosen in preview and preserves the other kind")
    try Data().write(to: client.store.directory.deletingLastPathComponent().appendingPathComponent("replace-original-fixture"))
    let roleWithSavedOriginal = "저장한 원본 권한으로 계속 작업한다."
    let savedOriginalReedit = named + "\n업무 지침: \(roleWithSavedOriginal)"
    page.editor.string = savedOriginalReedit
    page.editor.didChangeText()
    page.previewButton.performClick(nil)
    try await waitForPolicy("saved original survives role preview") {
        page.saveButton.isEnabled && page.result.string.contains("가이드북 원본 ID · workshop-guide-fixture") &&
        page.result.string.contains("업무 지침 · 변경")
    }
    try check(!page.result.string.contains("replacement-guide-fixture") && client.store.settings.applied == head + 7,
              "a role edit does not replace the original with the new item of the same name")
    page.saveButton.performClick(nil)
    try await waitForPolicy("role saved with retained original") {
        client.store.settings.applied == head + 8 && controller.model.groups[room]?.description == roleWithSavedOriginal &&
        page.result.string.contains("저장됨 · 적용 안 됨")
    }
    let savedOriginal = try await files.roomPermissionPolicy(room: room)
    try check(savedOriginal.prompt == savedOriginalReedit && savedOriginal.detail == namedPolicy.detail,
              "only the instructions change when the saved original clause is retained")
    print("ROOM_PERMISSION_ORIGINAL_GATE_APP_PASS")
    print("ROOM_PERMISSION_POLICY_GATE_APP_PASS")
}

@MainActor private func roomDescriptionEditsNetwork(_ view: ConversationView, room id: String) async throws {
    let controller = view.controller, model = controller.model
    let original = try homeRequire(model.groups[id], "room after creation")
    try check(original.description == "", "creating without a role gives an empty description")
    view.chooseEmployee(id)
    let savedRole = "최신 작업 지침"
    await controller.roomCommand("room_save", room: original, description: savedRole)
    try await waitFor { model.groups[id]?.description == savedRole }
    await controller.roomCommand("room_save", room: original, lead: "alpha")
    try await waitFor { model.groups[id]?.lead == "alpha" }
    try check(model.groups[id]?.description == savedRole, "an ordinary save with a stale room preserves the stored role")

    func editHeader(title: String? = nil, description: String? = nil, initial: String) throws {
        let previous = OptionWindows.alertResponse
        defer { OptionWindows.alertResponse = previous }
        var displayed: String?
        OptionWindows.alertResponse = { alert in
            guard let fields = (alert.accessoryView as? NSStackView)?.arrangedSubviews,
                  fields.count == 4, let heading = fields[1] as? NSTextField, let detail = fields[3] as? NSTextField else {
                return .alertSecondButtonReturn
            }
            displayed = detail.stringValue
            if let title { heading.stringValue = title }
            if let description { detail.stringValue = description }
            return .alertFirstButtonReturn
        }
        view.editHeader()
        try check(displayed == initial, "room description field opens with its stored value")
    }

    try editHeader(title: "이름만 바꾼 방", initial: savedRole)
    try await waitFor { model.groups[id]?.title == "이름만 바꾼 방" }
    try check(model.groups[id]?.description == savedRole, "title-only header edit preserves the room role")
    try editHeader(description: "", initial: savedRole)
    try await waitFor { model.groups[id]?.description == "" }
    try editHeader(title: "함께", initial: "")
    try await waitFor { model.groups[id]?.title == "함께" }
    try check(model.groups[id]?.description == "", "editing an empty room does not save display fallback text")
    await controller.roomCommand("room_save", room: model.groups[id], lead: "beta")
    try await waitFor { model.groups[id]?.lead == "beta" }
    print("ROOM_DESCRIPTION_EDIT_COMPAT_GATE_APP_PASS")
}

@MainActor private func roomMembershipNetwork(_ args: [String]) async throws {
    let store = try LocalStore(directory: URL(fileURLWithPath: args[2]))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client)
    let model = controller.model
    let view = ConversationView(controller: controller)
    let originalPresent = RoomDialogs.present
    defer { RoomDialogs.present = originalPresent; client.stop() }
    try client.pair(address: args[3], code: args[4], device: "fixture room app")
    try await waitFor { controller.canSend && client.canEditRoomMembers }

    func children(_ root: NSView) -> [NSView] { [root] + root.subviews.flatMap(children) }
    func checkboxes(_ alert: NSAlert) -> [NSButton] {
        alert.accessoryView.map(children)?.compactMap { $0 as? RoomDialogs.Picks }.first?.boxes.map(\.1) ?? []
    }
    RoomDialogs.present = { alert in
        guard alert.messageText == "새 방 만들기", let content = alert.accessoryView else { return .alertSecondButtonReturn }
        children(content).compactMap { $0 as? NSTextField }.first(where: { $0.placeholderString != nil })?.stringValue = "시험 방"
        checkboxes(alert).first?.state = .on
        return .alertFirstButtonReturn
    }
    view.createRoom()
    try await waitFor { model.groups.count == 1 }
    let created = try homeRequire(model.groups.values.first, "AppKit dialog creates one room")
    try check(created.members == ["alpha"] && created.lead == "alpha", "single AppKit selection becomes representative")
    let id = created.id
    let key = ConversationKey(employee: id, thread: UUID().uuidString.lowercased())

    func post(_ text: String, expect reply: String) async throws {
        model.select(key)
        controller.setText(text, for: key)
        let count = model.timeline(key).count
        await controller.sendCurrent(for: key)
        try await waitFor { model.timeline(key).count == count + 2 }
        try check(model.timeline(key).last?.text == reply, "room receives the selected reply")
    }
    func edit(_ selections: Set<Int>) throws {
        guard let room = model.groups[id] else { throw GateFailure.protocolError }
        let item = try homeRequire(view.groupMenu(room).items.first { $0.title == "구성원 편집…" } as? RoomActionItem,
                                   "negotiated AppKit membership menu")
        RoomDialogs.present = { alert in
            guard alert.messageText == "구성원 편집" else { return .alertSecondButtonReturn }
            for (index, button) in checkboxes(alert).enumerated() { button.state = selections.contains(index) ? .on : .off }
            return .alertFirstButtonReturn
        }
        item.trigger()
    }
    try await post("first", expect: "답 alpha")
    try edit([0, 1])
    try await waitFor { model.groups[id]?.members == ["alpha", "beta"] }
    try await post("@second joined", expect: "답 beta")
    try edit([1])
    try await waitFor { model.groups[id]?.members == ["beta"] && model.groups[id]?.lead == "beta" }
    try await post("@first removed", expect: "답 beta")
    let seq = store.settings.applied
    let role = "시험 역할"
    await controller.roomCommand("room_save", room: model.groups[id], description: role)
    try await waitFor { store.settings.applied > seq && model.groups[id]?.description == role }
    let saved = try homeRequire(model.groups[id], "active one-person room after setting a role")
    let savedSeq = store.settings.applied
    try edit([])
    let remove = view.roomRemoveItem(saved, employee: "beta", title: "이 방에서 빼기")
    try check(!remove.isEnabled, "the last-member removal action is disabled")
    remove.trigger()
    client.resume()
    try await waitFor { controller.canSend && client.connectionEpoch >= 2 }
    try check(model.groups[id] == saved && store.settings.applied == savedSeq &&
              model.timeline(key).count == 6, "last-member removal leaves the active room and sequence unchanged")
    // The dialog never offers an empty roster; a direct empty save is refused in the app and sends nothing.
    controller.notice = ""
    await controller.roomCommand("room_save", room: saved, members: [])
    client.resume()
    try await waitFor { controller.canSend && client.connectionEpoch >= 3 }
    try check(controller.notice == "방에는 에이전트가 한 명 이상 있어야 해요." && model.groups[id] == saved &&
              store.settings.applied == savedSeq, "an empty roster is refused with a notice before anything is sent")
    print("ROOM_MEMBERSHIP_APP_PASS")
}
