import AppKit
import LocalAuthentication
import UniformTypeIdentifiers

@MainActor final class AgentCard {
    private unowned let controller: ConversationController
    private var busy = false
    var present: (NSAlert) -> NSApplication.ModalResponse = { OptionWindows.runModal($0) }
    var confirmCreation: () async -> Bool = {
        let context = LAContext()
        return (try? await context.evaluatePolicy(.deviceOwnerAuthentication,
                                                   localizedReason: "에이전트를 만들려면 다시 확인해 주세요")) == true
    }
    var confirmDeletion: () async -> Bool = {
        (try? await LAContext().evaluatePolicy(.deviceOwnerAuthentication,
                                               localizedReason: "에이전트를 삭제하려면 다시 확인해 주세요")) == true
    }
    var pickPicture: () -> URL? = {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.image]
        return panel.runModal() == .OK ? panel.url : nil
    }

    init(controller: ConversationController) { self.controller = controller }

    func show(profile: String? = nil) async {
        guard !busy else { return }
        let client = controller.client
        guard client.supportsAgentManagement, controller.canSend, let device = client.deviceID else {
            controller.notice = "에이전트를 관리하려면 연결을 확인해 주세요."
            return
        }
        let epoch = client.connectionEpoch
        busy = true
        defer { busy = false }

        let pending = client.store.settings.pendingAgentChanges?[device]
        if profile == nil, let change = pending {
            let alert = NSAlert()
            alert.messageText = "이전 에이전트 요청 확인"
            alert.informativeText = "‘\(change.name)’ 요청의 결과를 다시 확인할 수 있어요."
            alert.addButton(withTitle: "다시 확인")
            alert.addButton(withTitle: "닫기")
            guard present(alert) == .alertFirstButtonReturn else { return }
            await save(change, device: device, epoch: epoch)
            return
        }

        do {
            let reply = try? await client.agentManagement.request(["action": "inspect"])
            guard isCurrent(device, epoch: epoch) else { return }
            let document = reply?.document
            let person = profile.flatMap { id in controller.model.employees.first { $0.id == id } }
            if profile != nil && person == nil {
                controller.notice = "에이전트를 찾을 수 없어요."
                return
            }
            let entry = document?.agents.first { $0.id == profile }
            let writable = pending == nil && reply?.status == "ready" && (profile == nil ? document?.canCreate == true : entry != nil)
            let (alert, name, brain, choices, photoResponse) = card(person: person, writable: writable,
                                                                  current: entry?.brain, models: document?.models ?? [])
            let extra = NSApplication.ModalResponse(rawValue: NSApplication.ModalResponse.alertFirstButtonReturn.rawValue + alert.buttons.count)
            if pending != nil { alert.addButton(withTitle: "이전 요청 다시 확인") }
            else if document?.canDelete == true, entry != nil, profile != "default" {
                alert.addButton(withTitle: "에이전트 삭제…")
            }
            let selected = present(alert)
            guard isCurrent(device, epoch: epoch) else { return }
            if selected == photoResponse, person?.avatarCustom != nil, let profile, let url = pickPicture(), isCurrent(device, epoch: epoch) {
                if let image = await controller.croppedPicture(from: url), isCurrent(device, epoch: epoch),
                   await controller.changePicture(kind: "employee", id: profile, png: image) != nil {
                    controller.notice = "에이전트 사진을 바꿨어요."
                }
                return
            }
            if selected == extra, let pending {
                await save(pending, device: device, epoch: epoch)
                return
            }
            if selected == extra, document?.canDelete == true, let person, let entry, person.id != "default" {
                await delete(person, revision: entry.revision, device: device, epoch: epoch)
                return
            }
            guard writable, selected == .alertFirstButtonReturn else { return }
            let label = name.stringValue.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !label.isEmpty, label.unicodeScalars.count <= 100 else {
                controller.notice = "에이전트 이름을 1~100자로 입력해 주세요."
                return
            }
            let selection = brain.indexOfSelectedItem
            let value = selection > 0 && choices.indices.contains(selection - 1) ? choices[selection - 1] : nil
            let change = AgentChange(id: UUID().uuidString.lowercased(), profile: profile,
                                     revision: entry?.revision, name: label, brain: value)
            await save(change, device: device, epoch: epoch)
        }
    }

    private func delete(_ person: Employee, revision: String, device: String, epoch: Int) async {
        let rooms = controller.model.groups.values.filter { $0.members.contains(person.id) }.map(\.title).sorted()
        let alert = NSAlert()
        alert.alertStyle = .warning
        alert.messageText = "‘\(person.name)’ 에이전트를 삭제할까요?"
        let roomSummary = rooms.isEmpty ? "참여 중인 방은 없어요." : "이 에이전트가 빠질 방은 \(rooms.joined(separator: ", "))이에요."
        alert.informativeText = roomSummary + "\n공유 대화는 남아요. 기본으로 개인 대화와 기억도 보존해요."
        alert.showsSuppressionButton = true
        alert.suppressionButton?.title = "개인 대화와 기억도 영구 삭제"
        alert.suppressionButton?.state = .off
        alert.addButton(withTitle: "삭제")
        alert.addButton(withTitle: "취소")
        guard present(alert) == .alertFirstButtonReturn else { return }
        let permanent = alert.suppressionButton?.state == .on
        if permanent {
            let confirm = NSAlert()
            confirm.alertStyle = .critical
            confirm.messageText = "개인 대화와 기억을 영구 삭제할까요?"
            confirm.informativeText = "되돌릴 수 없어요. 오프라인 기기는 다음 연결 때 정리돼요. 별도로 내보냈거나 백업한 파일은 남을 수 있어요."
            confirm.addButton(withTitle: "취소")
            confirm.addButton(withTitle: "영구 삭제")
            guard present(confirm) == .alertSecondButtonReturn else { return }
        }
        let change = AgentChange(id: UUID().uuidString.lowercased(), profile: person.id, revision: revision,
                                 name: person.name, brain: nil, deletion: permanent ? "permanent" : "preserve")
        await save(change, device: device, epoch: epoch)
    }

    private func card(person: Employee?, writable: Bool, current: AgentBrain?, models: [AgentBrain])
        -> (NSAlert, NSTextField, NSPopUpButton, [AgentBrain], NSApplication.ModalResponse) {
        var choices = models
        if let current, !choices.contains(current) { choices.append(current) }
        let alert = NSAlert()
        alert.messageText = person == nil ? "에이전트 만들기" : "에이전트 카드"
        if !writable { alert.informativeText = "이 서버에서 에이전트 이름과 두뇌를 바꿀 수 없어요." }
        let name = NSTextField(string: person?.name ?? "")
        name.setAccessibilityLabel("에이전트 이름")
        name.isEditable = writable
        let brain = NSPopUpButton(frame: .zero, pullsDown: false)
        brain.setAccessibilityLabel("에이전트 두뇌")
        brain.addItems(withTitles: ["공항 기본값"] + choices.map(\.label))
        if let current, let index = choices.firstIndex(of: current) { brain.selectItem(at: index + 1) }
        brain.isEnabled = writable
        let stack = NSStackView(views: [])
        stack.orientation = .vertical; stack.alignment = .leading; stack.spacing = 8
        if let person, let avatar = controller.avatar(person.id).image {
            let picture = NSImageView(image: avatar)
            picture.setAccessibilityLabel("에이전트 사진")
            picture.imageScaling = .scaleProportionallyUpOrDown
            picture.widthAnchor.constraint(equalToConstant: 44).isActive = true
            picture.heightAnchor.constraint(equalToConstant: 44).isActive = true
            stack.addArrangedSubview(picture)
        }
        for (label, control) in [("이름", name as NSControl), ("두뇌", brain as NSControl)] {
            stack.addArrangedSubview(NSTextField(labelWithString: label))
            stack.addArrangedSubview(control)
            control.widthAnchor.constraint(equalToConstant: 340).isActive = true
        }
        stack.frame = CGRect(origin: .zero, size: stack.fittingSize)
        alert.accessoryView = stack
        alert.addButton(withTitle: writable ? (person == nil ? "만들기" : "저장") : "닫기")
        if writable { alert.addButton(withTitle: "취소") }
        if person?.avatarCustom != nil { alert.addButton(withTitle: "사진 바꾸기…") }
        return (alert, name, brain, choices, writable ? .alertThirdButtonReturn : .alertSecondButtonReturn)
    }

    private func isCurrent(_ device: String, epoch: Int) -> Bool {
        let client = controller.client
        return controller.canSend && client.deviceID == device && client.connectionEpoch == epoch
    }

    private func save(_ change: AgentChange, device: String, epoch: Int) async {
        if change.deletion != nil, !(await confirmDeletion()) { return }
        if change.profile == nil, !(await confirmCreation()) {
            controller.notice = "에이전트 만들기를 취소했어요."
            return
        }
        guard isCurrent(device, epoch: epoch) else { return }
        let client = controller.client
        let account = client.store.settings.credentialAccount
        let wasPending = client.store.settings.pendingAgentChanges?[device]?.id == change.id
        do {
            try client.store.update { $0.pendingAgentChanges = ($0.pendingAgentChanges ?? [:]).merging([device: change]) { _, next in next } }
        } catch {
            controller.notice = "요청을 이 Mac에 저장하지 못했어요."
            return
        }
        do {
            let reply = try await client.agentManagement.request(change.fields, id: change.id)
            if ["saved", "removed", "protected_profile", "conflict", "invalid_brain", "invalid_name", "request_conflict"].contains(reply.status)
                || (!wasPending && ["unsupported", "unauthorized"].contains(reply.status)) {
                try client.store.update { $0.pendingAgentChanges?.removeValue(forKey: device) }
            }
            let removedDuringReconnect = reply.status == "removed" && client.store.settings.credentialAccount == account
                && client.connectionEpoch == epoch
            guard removedDuringReconnect || isCurrent(device, epoch: epoch) else { return }
            switch reply.status {
            case "saved":
                controller.notice = change.profile == nil ? "에이전트를 만들었어요." : "에이전트 설정을 저장했어요."
            case "removed":
                controller.notice = change.deletion == "permanent" ? "서버에서 삭제했어요. 오프라인 기기는 다음 연결 때 정리돼요." : "에이전트를 제외하고 개인 대화와 기억을 보존했어요."
            case "protected_profile":
                controller.notice = "기본 에이전트는 삭제할 수 없어요."
            case "conflict":
                controller.notice = "다른 기기에서 에이전트를 바꿨어요. 카드를 다시 열어 주세요."
            case "invalid_brain":
                controller.notice = "사용할 수 없는 두뇌 설정이에요. 다른 모델이나 추론 수준을 골라 주세요."
            case "invalid_name":
                controller.notice = "이 에이전트 이름을 사용할 수 없어요."
            case "request_conflict":
                controller.notice = "이전 요청과 내용이 달라요. 카드를 다시 열어 주세요."
            case "unauthorized":
                controller.notice = "출입증을 확인하지 못했어요. 다시 연결해 주세요."
            case "unsupported":
                controller.notice = wasPending ? "이 서버에서 이전 요청의 결과를 확인할 수 없어요." : "이 서버에서 에이전트를 관리할 수 없어요."
            default:
                controller.notice = "아직 결과를 확인하지 못했어요. 에이전트 카드에서 다시 확인해 주세요."
            }
        } catch {
            controller.notice = "요청 결과를 확인하지 못했어요. 에이전트 카드에서 다시 확인해 주세요."
        }
    }
}
