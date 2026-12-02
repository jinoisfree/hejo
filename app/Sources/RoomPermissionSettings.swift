import AppKit
import LocalAuthentication

struct RoomPermissionPreview: Decodable {
    enum Status: String, Decodable { case preview, rewrite, unavailable }
    let status: Status
    let detail: String
    var approval: String? = nil
}

struct RoomPermissionState: Decodable {
    enum Scope: Decodable {
        case all, items([String])

        init(from decoder: Decoder) throws {
            let value = try decoder.singleValueContainer()
            if (try? value.decode(String.self)) == "all" { self = .all }
            else { self = .items(try value.decode([String].self)) }
        }

        var detail: String {
            switch self {
            case .all: "전체 수정 허용"
            case let .items(ids): ids.isEmpty ? "수정 불가" : ids.joined(separator: ", ") + "만 수정 허용"
            }
        }
    }

    let revision: Int
    let prompt: String?
    let scopes: [String: Scope]
    let delegationDetail: String?

    enum CodingKeys: String, CodingKey {
        case revision, prompt, scopes
        case delegationDetail = "delegation_detail"
    }

    var detail: String {
        var lines = [("guidebook", "가이드북"), ("tool", "도구")].map { kind, label in
            "\(label) · \((scopes[kind] ?? .items([])).detail)"
        }
        if let delegationDetail { lines.append("관리실 위임\n" + delegationDetail) }
        return lines.joined(separator: "\n")
    }
}

@MainActor final class RoomPermissionSettings: NSView, NSTextViewDelegate {
    override var isFlipped: Bool { true }
    let rooms = NSPopUpButton(frame: .zero, pullsDown: false)
    let sections = NSSegmentedControl(labels: ["방 설정", "방 선반"], trackingMode: .selectOne, target: nil, action: nil)
    let roomActions = RoomSettingsActions()
    let shelf = RoomShelfSettings()
    let editor: NSTextView
    let previewButton = NSButton(title: "권한 미리보기", target: nil, action: nil)
    let saveButton = NSButton(title: "권한 저장", target: nil, action: nil)
    let cancelButton = NSButton(title: "취소", target: nil, action: nil)
    let result = NSTextView(frame: .zero)
    var onPreview: ((String, String) async throws -> RoomPermissionPreview)?
    var onReadPolicy: ((String) async throws -> RoomPermissionState)? { didSet { reloadPolicy() } }
    var onSavePolicy: ((String, String, String) async throws -> RoomPermissionState)?
    var confirmPolicySave: () async -> Bool = {
        (try? await LAContext().evaluatePolicy(.deviceOwnerAuthentication,
                                               localizedReason: "방 권한을 저장하려면 다시 확인해 주세요")) == true
    }

    private var choices: [Room] = []
    private var employees: [Employee] = []
    private var shelfThreads: (Room) -> [ConversationThread] = { _ in [] }
    private var connectionEpoch = 0
    private var settingViews: [NSView] = []
    private var selected: Room?
    private var connected = false
    private var pending: Task<Void, Never>?
    private var policyLoad: Task<Void, Never>?
    private var savedPolicy: RoomPermissionState?
    private var savedConfirmationRevision: Int?
    private var approval: String?
    private var saving = false
    private var generation = 0
    private var activeRoom: Room? { selected?.archived == true ? nil : selected }
    private var savedPrompt: String { savedPolicy?.prompt ?? activeRoom?.description ?? "" }
    private var draftMatchesSavedPrompt: Bool {
        !editor.hasMarkedText() && editor.string.utf8.elementsEqual(savedPrompt.utf8)
    }

    init() {
        let input = NSTextView.scrollableTextView()
        editor = input.documentView as! NSTextView
        super.init(frame: CGRect(x: 24, y: 0, width: 420, height: 657))

        let roomLabel = NSTextField(labelWithString: "방")
        let promptLabel = NSTextField(labelWithString: "방 역할과 권한 프롬프트")
        let hint = NSTextField(wrappingLabelWithString: "업무 지침: …   또는   가이드북 전체 수정 허용\n위임 등록: “작업 방” / 업무 지침 편집 / 직접 적용\n모든 위임을 없애려면 ‘위임 모두 회수’를 적으세요.")
        hint.textColor = .secondaryLabelColor
        let status = NSTextField(labelWithString: "원본 수정 준비 중")
        status.textColor = .secondaryLabelColor
        let output = NSScrollView()
        output.hasVerticalScroller = true
        output.autohidesScrollers = true
        output.documentView = result
        result.isEditable = false
        result.isRichText = false
        result.isVerticallyResizable = true
        result.autoresizingMask = [.width]
        result.textContainer?.widthTracksTextView = true
        result.textContainerInset = NSSize(width: 4, height: 4)
        result.setAccessibilityLabel("권한 미리보기 결과")
        editor.isRichText = false
        editor.isAutomaticQuoteSubstitutionEnabled = false
        editor.isAutomaticDashSubstitutionEnabled = false
        editor.delegate = self
        editor.setAccessibilityLabel(promptLabel.stringValue)
        input.borderType = .bezelBorder

        for (view, frame) in [
            (roomLabel, CGRect(x: 0, y: 4, width: 55, height: 22)),
            (rooms, CGRect(x: 56, y: 0, width: 240, height: 30)),
            (sections, CGRect(x: 307, y: 0, width: 113, height: 30)),
            (roomActions, CGRect(x: 0, y: 37, width: 420, height: 215)),
            (promptLabel, CGRect(x: 0, y: 272, width: 420, height: 22)),
            (input, CGRect(x: 0, y: 299, width: 420, height: 140)),
            (hint, CGRect(x: 0, y: 445, width: 420, height: 51)),
            (previewButton, CGRect(x: 0, y: 499, width: 128, height: 32)),
            (saveButton, CGRect(x: 134, y: 499, width: 88, height: 32)),
            (cancelButton, CGRect(x: 228, y: 499, width: 60, height: 32)),
            (status, CGRect(x: 294, y: 504, width: 126, height: 22)),
            (output, CGRect(x: 0, y: 542, width: 420, height: 105)),
        ] as [(NSView, CGRect)] {
            view.frame = frame
            addSubview(view)
        }
        settingViews = [roomActions, promptLabel, input, hint, previewButton, saveButton, cancelButton, status, output]
        shelf.frame.origin = NSPoint(x: 0, y: 44)
        addSubview(shelf)
        sections.selectedSegment = 0
        sections.setAccessibilityLabel("작업실 설정 구분")
        sections.target = self; sections.action = #selector(selectSection)
        result.frame = output.contentView.bounds
        rooms.setAccessibilityLabel(roomLabel.stringValue)
        rooms.menu?.autoenablesItems = false
        rooms.target = self; rooms.action = #selector(selectRoom)
        previewButton.target = self; previewButton.action = #selector(requestPreview)
        saveButton.target = self; saveButton.action = #selector(savePolicy)
        cancelButton.target = self; cancelButton.action = #selector(resetDraft)
        refresh(rooms: [], connected: false)
    }

    required init?(coder: NSCoder) { fatalError() }
    deinit { pending?.cancel(); policyLoad?.cancel() }

    func bind(_ view: ConversationView) {
        roomActions.view = view
        refresh(from: view.controller)
        shelf.query = { [weak controller = view.controller] scope in
            guard let controller else { throw GateFailure.notConnected }
            return try await controller.files.roomShelf(scope)
        }
        shelf.pinChange = { [weak controller = view.controller] scope, kind, id, pinned in
            guard let controller else { throw GateFailure.notConnected }
            try await controller.files.setRoomShelfPin(scope, kind: kind, id: id, pinned: pinned)
        }
    }

    func refresh(from controller: ConversationController) {
        refresh(rooms: controller.model.rooms, connected: controller.canSend,
                employees: controller.model.employees, connectionEpoch: controller.client.connectionEpoch,
                threads: { [weak model = controller.model] room in model?.threads(room: room) ?? [] })
    }

    private func roomLabel(_ room: Room) -> String {
        room.archived == true ? "\(room.title) (보관)" : room.title
    }

    func refresh(rooms: [Room], connected: Bool, employees: [Employee] = [], connectionEpoch: Int = 0,
                 threads: @escaping (Room) -> [ConversationThread] = { _ in [] }) {
        let connectionChanged = self.connected != connected || self.connectionEpoch != connectionEpoch
        self.employees = employees
        shelfThreads = threads
        self.connectionEpoch = connectionEpoch
        let groups = rooms.filter { $0.kind == .group }
        let choices = groups.filter { $0.archived != true } + groups.filter { $0.archived == true }
        self.connected = connected
        let next = choices.first { $0.id == selected?.id } ?? choices.first
        if self.choices.map(\.id) != choices.map(\.id) ||
            self.choices.map(roomLabel) != choices.map(roomLabel) || self.rooms.numberOfItems == 0 {
            self.rooms.removeAllItems()
            if choices.isEmpty { self.rooms.addItem(withTitle: "선택할 방이 없어요") }
            for room in choices {
                let item = NSMenuItem(title: roomLabel(room), action: nil, keyEquivalent: "")
                item.representedObject = room.id
                self.rooms.menu?.addItem(item)
            }
            if let index = choices.firstIndex(where: { $0.id == next?.id }) {
                self.rooms.selectItem(at: index)
            }
        }
        self.choices = choices
        choose(next)
        if connectionChanged { invalidate(); reloadPolicy() }
        updateControls()
    }

    private func choose(_ room: Room?) {
        guard room != selected else { return }
        let changedRoom = room?.id != selected?.id || room?.archived != selected?.archived
        let replaceDraft = changedRoom || draftMatchesSavedPrompt
        let confirmsOwnSave = !changedRoom && savedConfirmationRevision != nil && room?.revision == savedConfirmationRevision
        if changedRoom { savedPolicy = nil }
        selected = room
        if confirmsOwnSave { return }
        if replaceDraft {
            if editor.hasMarkedText() { editor.unmarkText() }
            editor.string = savedPrompt
        }
        invalidate()
        reloadPolicy()
    }

    private func updateControls() {
        let showsShelf = sections.selectedSegment == 1
        settingViews.forEach { $0.isHidden = showsShelf }
        rooms.isEnabled = !choices.isEmpty
        editor.isEditable = activeRoom != nil && !saving
        previewButton.isEnabled = connected && activeRoom != nil && pending == nil && !saving
        saveButton.isEnabled = connected && activeRoom != nil && approval != nil && onSavePolicy != nil && !saving
        cancelButton.isEnabled = activeRoom != nil && !saving
        roomActions.refresh(selected, connected: connected)
        let threads = showsShelf ? activeRoom.map(shelfThreads) ?? [] : []
        shelf.refresh(room: activeRoom, employees: employees, threads: threads, connected: connected,
                      epoch: connectionEpoch, visible: showsShelf)
    }

    private func invalidate() {
        generation += 1
        pending?.cancel()
        pending = nil
        approval = nil
        savedConfirmationRevision = nil
        result.string = activeRoom != nil && !connected ? "서버에 연결되면 권한을 미리 볼 수 있어요." : (savedPolicy?.detail ?? "")
        updateControls()
    }

    func textDidChange(_ notification: Notification) { invalidate() }

    @objc private func selectRoom() {
        let id = rooms.selectedItem?.representedObject as? String
        choose(choices.first { $0.id == id })
    }

    @objc private func selectSection() { updateControls() }

    @objc func resetDraft() {
        if editor.hasMarkedText() { editor.unmarkText() }
        editor.string = savedPrompt
        invalidate()
    }

    @objc private func requestPreview() {
        guard connected, let room = activeRoom, let onPreview else { return }
        guard !editor.hasMarkedText() else {
            invalidate()
            result.string = "글자 입력을 마친 뒤 다시 미리 보세요."
            return
        }
        let draft = editor.string
        invalidate()
        let request = generation
        result.string = "권한을 확인하는 중이에요."
        pending = Task { [weak self] in
            let value: RoomPermissionPreview
            do { value = try await onPreview(room.id, draft) }
            catch { value = RoomPermissionPreview(status: .unavailable, detail: "권한을 미리 볼 수 없어요. 연결 상태를 확인하고 다시 시도해 주세요.") }
            guard let self, self.generation == request else { return }
            guard self.editor.string.utf8.elementsEqual(draft.utf8) else {
                self.invalidate()
                return
            }
            self.pending = nil
            switch value.status {
            case .preview:
                self.approval = value.approval
                self.result.string = value.detail
            case .rewrite: self.result.string = "프롬프트를 다시 적어 주세요.\n" + value.detail
            case .unavailable: self.result.string = value.detail
            }
            self.updateControls()
        }
        updateControls()
    }

    private func reloadPolicy() {
        policyLoad?.cancel()
        guard connected, let room = activeRoom, let onReadPolicy else { return }
        let epoch = connectionEpoch
        policyLoad = Task { [weak self] in
            guard let value = try? await onReadPolicy(room.id), !Task.isCancelled,
                  let self, self.activeRoom?.id == room.id, self.connectionEpoch == epoch else { return }
            self.showStoredPolicy(value)
        }
    }

    private func showStoredPolicy(_ value: RoomPermissionState) {
        guard value.revision >= max(savedPolicy?.revision ?? 0, activeRoom?.revision ?? 0) else { return }
        let replaceDraft = draftMatchesSavedPrompt
        let replaceResult = result.string.isEmpty || result.string == savedPolicy?.detail
        savedPolicy = value
        if replaceDraft { editor.string = savedPrompt }
        if replaceResult && approval == nil && pending == nil { result.string = value.detail }
    }

    @objc private func savePolicy() {
        guard saveButton.isEnabled, let room = activeRoom, let approval, let onSavePolicy else { return }
        let draft = editor.string
        let request = generation
        let epoch = connectionEpoch
        saving = true
        updateControls()
        Task { [weak self] in
            guard let self else { return }
            defer { self.saving = false; self.updateControls() }
            guard await self.confirmPolicySave(), self.generation == request,
                  self.editor.string.utf8.elementsEqual(draft.utf8) else { return }
            do {
                let value = try await onSavePolicy(room.id, draft, approval)
                guard self.activeRoom?.id == room.id, self.connectionEpoch == epoch,
                      value.revision >= (self.activeRoom?.revision ?? 0) else { return }
                self.invalidate()
                self.showStoredPolicy(value)
                self.savedConfirmationRevision = value.revision
                let confirmation = value.delegationDetail == nil ? "저장됨 · 적용 안 됨" : "저장됨"
                self.result.string = confirmation + "\n" + value.detail
            } catch {
                guard self.activeRoom?.id == room.id, self.connectionEpoch == epoch else { return }
                self.invalidate()
                self.result.string = "권한을 저장하지 못했어요. 다시 미리 본 뒤 저장해 주세요."
            }
        }
    }
}
