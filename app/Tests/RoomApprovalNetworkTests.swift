import AppKit

@MainActor func roomApprovalNetwork(_ args: [String]) async throws {
    let fixture = URL(fileURLWithPath: args[2])
    let store = try LocalStore(directory: fixture.appendingPathComponent("client"))
    let client = GateClient(store: store, credentials: MemoryCredentials())
    let controller = try testConversation(client: client), model = controller.model
    let view = ConversationView(controller: controller)
    view.reduceMotion = { true }
    let window = NSWindow(contentRect: CGRect(x: 40, y: 40, width: 860, height: 680),
                          styleMask: [.titled, .resizable], backing: .buffered, defer: false)
    window.contentView = view
    defer { window.orderOut(nil); client.stop() }
    OptionWindows.show(window)
    try client.pair(address: args[3], code: args[4], device: "isolated approval app")
    try await waitFor { controller.canSend }
    let scenario = args[5]
    await controller.roomCommand("room_save", title: "승인 시험 방", members: ["alpha", "beta"], lead: "alpha")
    try await waitFor { model.groups.count == 1 }
    let room = try homeRequire(model.groups.values.first, "approval room")
    var delegateRoom: Room?
    if scenario == "management" {
        await controller.roomCommand("room_save", title: "다른 작업 방", members: ["alpha", "beta"], lead: "alpha")
        try await waitFor { model.groups.count == 2 }
    } else if ["room-reassigned", "room-start-forbidden", "room-start-unavailable"].contains(scenario) {
        await controller.roomCommand("room_save", title: "위임 수신 방", members: ["beta", "gamma"], lead: "beta")
        try await waitFor { model.groups.count == 2 }
        delegateRoom = try homeRequire(model.groups.values.first { $0.id != room.id }, "delegate room")
    }
    view.chooseEmployee(room.id)

    func sendRequest(_ text: String) async throws -> ConversationKey {
        view.createThread()
        controller.setText(text)
        await controller.sendCurrent()
        func saved() -> ConversationMessage? {
            model.messages.values.first { $0.role == "owner" && $0.key.employee == room.id && $0.text == text }
        }
        try await waitFor { saved() != nil }
        return try homeRequire(saved(), "saved original request").key
    }

    let origin = try await sendRequest("준비가 필요한 원래 업무")

    func checkpoint(_ name: String) async throws {
        try Data().write(to: fixture.appendingPathComponent(name))
        let accepted = fixture.appendingPathComponent(name + "-checked")
        try await waitFor(12) { FileManager.default.fileExists(atPath: accepted.path) }
    }

    func question(_ text: String, in thread: ConversationKey? = nil, excluding previous: String? = nil) async throws -> ConversationMessage {
        func found() -> ConversationMessage? {
            model.timeline(thread ?? origin).first { $0.id != previous && $0.text.contains(text) && !$0.buttons.isEmpty }
        }
        try await waitFor { found() != nil }
        return try homeRequire(found(), text)
    }

    func visibleThreadRow(_ key: ConversationKey) -> NSView? {
        view.layoutSubtreeIfNeeded()
        view.history.layoutSubtreeIfNeeded()
        view.history.displayIfNeeded()
        guard let index = view.history.contents.firstIndex(where: { $0.id == key.thread }),
              view.threadTable.rect(ofRow: index).intersects(view.history.documentVisibleRect) else { return nil }
        return view.threadTable.view(atColumn: 0, row: index, makeIfNecessary: false)
    }

    @discardableResult
    func waitForRenderedText(_ parts: String..., in thread: ConversationKey? = nil) async throws -> String {
        let key = thread ?? origin
        var text = ""
        try await waitFor {
            guard let row = visibleThreadRow(key),
                  let match = homeDescendants(row, NSTextView.self).first(where: { view in
                !view.isHiddenOrHasHiddenAncestor && parts.allSatisfy { view.string.contains($0) }
            }) else { return false }
            text = match.string
            return true
        }
        try check(window.isVisible && model.selected == key, "the original thread shows the expected advice or result")
        return text
    }

    func approvalButtons(_ question: ConversationMessage, titles: [String] = ["승인", "거절"]) async throws -> [FileChip] {
        let key = question.key
        view.openFromBubble(key)
        var controls: [FileChip] = []
        do {
            try await waitFor {
                guard let row = visibleThreadRow(key),
                      model.assessment(key).buttons == [question.id] else { return false }
                controls = homeDescendants(row, FileChip.self).filter { $0.replyWord != nil }
                return !controls.isEmpty
            }
        } catch {
            let cards = view.history.contents.map(\.id)
            let mounted = (0..<view.threadTable.numberOfRows).filter {
                view.threadTable.view(atColumn: 0, row: $0, makeIfNecessary: false) != nil
            }
            throw TestFailure.assertion("approval row not ready; selected=\(model.selected == key) cards=\(cards) mounted=\(mounted) "
                + "viewport=\(view.history.documentVisibleRect) expected=\(question.id) buttons=\(model.assessment(key).buttons)")
        }
        try check(window.isVisible && model.selected == key &&
                  controls.map(\.title) == titles && controls.allSatisfy(\.isEnabled),
                  "the original thread renders actionable approval and rejection buttons")
        return controls
    }

    func click(_ button: FileChip) throws {
        let action = try homeRequire(button.action, "AppKit button action")
        for _ in 0..<2 {
            try check(NSApp.sendAction(action, to: button.target, from: button), "AppKit dispatches the actual button action")
        }
    }

    let restarting = scenario == "repeat-restart"
    let repeated = scenario == "repeat-workshop" || scenario == "repeat-once" || restarting
    let originalStart = "원래 업무를 시작할까요?"
    let delegatedStart = "맡긴 단계만 실행할까요?"
    let workshopReady = "공방에서 준비한 항목이 대상 직원에게 지급됐어요."
    let managementReady = "관리실의 정책 변경이 이 방에 반영됐어요."
    let first = try await question("의뢰를 보낼까요?")
    _ = try await approvalButtons(first)
    if scenario == "approve" {
        let text = try await waitForRenderedText(
            "막힌 이유: 이 방에서 사용할 도구가 없어요.",
            "준비한 단계: sample-calculate",
            "의뢰할 단계: sample-publish",
            "공방 제작·연결 · sample-workshop",
            "전달 자료: sample-summary · 표·요약 (sample-version-2)"
        )
        try check(!text.contains("sample-private-output") && !text.contains("sample-review"),
                  "the first approval shows preparation steps and only the approved transfer scope")
    } else if scenario == "management" {
        let text = try await waitForRenderedText(
            "막힌 이유: 이 방에 필요한 실행 권한이 없어요.",
            "의뢰할 단계: sample-publish",
            "관리실 정책 변경 · sample-management",
            "전달 자료: sample-policy · 필요한 최소 차이 (sample-policy-3)"
        )
        try check(!text.contains("준비한 단계:") && !text.contains("sample-review"),
                  "the first approval omits an empty preparation list and other remaining steps")
    } else if scenario == "combined" {
        try await waitForRenderedText("공방 제작·연결 · sample-workshop", "관리실 정책 변경 · sample-management",
                                      "전달 자료: sample-summary · 표·요약 (sample-version-2)",
                                      "전달 자료: sample-policy · 필요한 최소 차이 (sample-policy-3)")
    } else if scenario == "alternative" {
        let text = try await waitForRenderedText("준비한 단계: sample-calculate", "대리 준비 확인 · sample-publisher",
                                                "전달 자료: sample-summary · 표·요약 (sample-version-2)")
        try check(!text.contains("sample-private") && !text.contains("원 거래표") && !text.contains("sample-review"),
                  "the first approval omits private preparation output and unrelated stages")
    } else if let delegateRoom {
        try await waitForRenderedText("대리 준비 확인 · \(delegateRoom.id)", "의뢰할 단계: sample-publish",
                                      "전달 자료: sample-summary · 표·요약 (sample-version-2)")
    }
    if repeated {
        let text = try await waitForRenderedText("대리 준비 확인")
        try check(!text.contains("상시 도구 제작"), "the first request has no completed delegation history")
    }
    try await checkpoint("before-first")
    // The thread list rebuilds its rows while the fixture checks the gate: click the live buttons, not the ones read earlier.
    try click(try await approvalButtons(first)[scenario == "decline-referral" ? 1 : 0])
    try await checkpoint("after-first")
    try await waitFor { model.messages[first.id]?.replyState != "asked" }
    if scenario == "management" || scenario == "combined" {
        let incomplete = scenario == "combined" ? ["workshop-only", "management-only"] : ["other-room", "stale-policy"]
        for sample in incomplete {
            try await checkpoint("check-" + sample)
            let value = try String(contentsOf: fixture.appendingPathComponent(sample + "-seq"), encoding: .utf8)
            let seq = try homeRequire(Int(value), "sampled readiness sequence")
            try await waitFor { store.settings.applied >= seq }
            try check(model.assessment(origin).buttons.isEmpty &&
                      !model.timeline(origin).contains { $0.text.contains(originalStart) },
                      "\(sample) must not open a start approval in the original thread")
            try await checkpoint("held-" + sample)
        }
    }
    if scenario == "decline-referral" {
        try check(model.assessment(origin).buttons.isEmpty && model.selected == origin, "referral rejection clears its approval controls")
        try check(!model.assessment(origin).working, "referral rejection must clear the thread's working state")
        print("ROOM_APPROVAL_APPKIT_PASS \(scenario)")
        return
    }

    if scenario == "alternative" {
        let alternative = try await question("sample-alternate")
        try check(alternative.id != first.id, "the alternate needs a fresh approval message")
        _ = try await approvalButtons(alternative)
        let narrowed = try await waitForRenderedText("의뢰할 단계: sample-publish", "준비한 단계: sample-calculate",
                                                    "대리 준비 확인 · sample-alternate",
                                                    "전달 자료: sample-summary · 요약만 (sample-version-2)")
        try check(!narrowed.contains("표·요약") && !narrowed.contains("sample-publisher") &&
                  !narrowed.contains("sample-private") && !narrowed.contains("원 거래표") && !narrowed.contains("sample-review") &&
                  !model.timeline(origin).contains { $0.text.contains(delegatedStart) },
                  "the alternative needs approval for its own scope before a start question appears")
        try await checkpoint("before-alternative")
        try click(try await approvalButtons(alternative)[0])
        try await checkpoint("after-alternative")
    } else if scenario == "no-candidate" || scenario == "forbidden" {
        let advice = scenario == "no-candidate" ? "다른 수임자를 찾지 못했어요." : "현재 정책에서 대리 수행을 허용하지 않아요."
        try await waitForRenderedText(advice)
        try check(model.assessment(origin).buttons.isEmpty, "terminal advice leaves no approval controls")
        try check(!model.assessment(origin).working, "\(scenario) terminal advice must clear the thread's working state")
        print("ROOM_APPROVAL_APPKIT_PASS \(scenario)")
        return
    }

    let beginsOriginal = ["approve", "management", "decline-start", "combined"].contains(scenario)
    var second = try await question(beginsOriginal ? originalStart : delegatedStart)
    try check(second.id != first.id, "readiness creates a separate approval message")
    _ = try await approvalButtons(second)
    if beginsOriginal {
        if scenario == "combined" {
            try check(second.text == [workshopReady, managementReady, originalStart].joined(separator: "\n") &&
                      model.timeline(origin).filter { $0.text.contains(originalStart) }.count == 1,
                      "both confirmed preparations appear in one original-work approval")
            try await waitForRenderedText(workshopReady, managementReady, originalStart)
        } else {
            let prepared = scenario == "management" ? managementReady : workshopReady
            try check(second.text == [prepared, originalStart].joined(separator: "\n"),
                      "the start approval contains only the verified public preparation summary")
            try await waitForRenderedText(prepared, originalStart)
        }
    } else {
        let recipient = delegateRoom?.lead ?? (scenario == "alternative" ? "sample-alternate" : "sample-publisher")
        let executor = "승인된 수임자 · " + recipient
        let step = "위임한 단계 · sample-publish"
        try check(second.text == [executor, step, delegatedStart].joined(separator: "\n"),
                  "the delegated start prompt identifies only the approved performer and step")
        try await waitForRenderedText(executor, step, delegatedStart)
    }
    if let delegateRoom {
        let previous = second
        let reassigned = scenario == "room-reassigned"
        if reassigned {
            await controller.roomCommand("room_save", room: delegateRoom, lead: "gamma")
            try await waitFor { model.groups[delegateRoom.id]?.lead == "gamma" }
        }
        try await checkpoint("before-stale-start")
        try click(try await approvalButtons(previous)[0])
        try await checkpoint("after-stale-start")
        if scenario == "room-start-forbidden" {
            try await waitForRenderedText("현재 정책에서 대리 수행을 허용하지 않아요.")
            try check(model.messages[previous.id]?.replyState == "answered" && model.assessment(origin).buttons.isEmpty &&
                      !model.assessment(origin).working, "policy denial ends the original thread's approval")
            print("ROOM_APPROVAL_APPKIT_PASS \(scenario)")
            return
        }
        try await waitForRenderedText("준비 상태가 바뀌어 실행을 보류했어요.")
        let executor = reassigned ? "승인된 수임자 · gamma" : "승인된 수임자 · beta"
        second = try await question(executor, excluding: previous.id)
        try check(model.messages[previous.id]?.replyState != "asked", "the previous start question must become inactive")
        _ = try await approvalButtons(second)
        try check(second.text == [executor, "위임한 단계 · sample-publish", delegatedStart].joined(separator: "\n"),
                  "the new question identifies the verified employee and the same step")
        try await waitForRenderedText(executor, "위임한 단계 · sample-publish", delegatedStart)
    }
    try await checkpoint("before-second")
    try click(try await approvalButtons(second)[scenario == "decline-start" ? 1 : 0])
    try await checkpoint("after-second")
    try await waitFor { model.messages[second.id]?.replyState != "asked" }
    if scenario == "unknown" {
        try await waitForRenderedText("기존 실행 결과를 확인 중이에요. 새 작업은 보류했어요.")
        try check(model.assessment(origin).working && model.assessment(origin).buttons.isEmpty,
                  "unresolved results leave the thread working without a new approval")
        try await checkpoint("while-unknown")
    }
    if scenario != "decline-start" {
        let report = beginsOriginal ? "원래 업무가 완료됐어요." : "위임한 단계가 완료됐어요."
        try await waitForRenderedText(report)
        try check(model.timeline(origin).filter { $0.text.contains(report) }.count == 1 &&
                  model.selected == origin, "one result returns to the original AppKit thread")
    } else {
        try check(model.assessment(origin).buttons.isEmpty && model.selected == origin, "start rejection clears its approval controls")
    }
    try check(!model.assessment(origin).working, "the finished or declined request must clear the thread's working state")

    if repeated {
        let unrelated: ConversationMessage?
        if restarting {
            let other = try await sendRequest("그대로 보존할 별개 업무")
            unrelated = try await question("의뢰를 보낼까요?", in: other)
        } else {
            unrelated = nil
        }
        let key = try await sendRequest("같은 단계가 필요한 새 업무")
        try check(key != origin, "the repeat request is a separate thread in the same room")
        let offer = try await question("의뢰를 보낼까요?", in: key)
        let supported = scenario != "repeat-once"
        let titles = supported ? ["승인", "거절", "상시 도구 제작"] : ["승인", "거절"]
        _ = try await approvalButtons(offer, titles: titles)
        let text = try await waitForRenderedText("대리 준비 확인", in: key)
        try check(text.contains("상시 도구 제작을 제안할 수 있어요.") == supported,
                  "the repeat offer describes fabrication only when the button is available")
        try await checkpoint("before-repeat-choice")
        try click(try await approvalButtons(offer, titles: titles)[supported ? 2 : 0])

        if supported {
            func reconnect(_ checkpointName: String) async throws {
                try await waitFor(12) { client.status != .connected }
                try await checkpoint(checkpointName)
                try await waitFor(16) { client.status == .connected && controller.canSend }
            }
            if let unrelated, restarting {
                try await reconnect("first-disconnect")
                let restored = try await question("공방 제작·연결", in: key)
                _ = try await approvalButtons(restored)
                _ = try await approvalButtons(unrelated, titles: titles)
                // The app keeps one click per question in flight, and the gate never answers a click on a closed prompt, so a
                // pending click is dropped only after ten seconds. Move the app's clock past that instead of waiting.
                func dropUnansweredClicks() {
                    let realClock = controller.clock
                    controller.clock = { realClock().addingTimeInterval(11) }
                    controller.pollUpdates()
                    controller.clock = realClock
                }
                dropUnansweredClicks()
                await controller.click(offer.buttons[2], messageID: offer.id, key: offer.key, buttons: offer.buttons)
                try check(controller.replyRequests.values.contains { $0.question == offer.id }, "the first stale click is sent")
                dropUnansweredClicks()
                try check(!controller.replyRequests.values.contains { $0.question == offer.id }, "the unanswered stale click is dropped")
                await controller.click(offer.buttons[0], messageID: offer.id, key: offer.key, buttons: offer.buttons)
                try await checkpoint("stale-clicks")
                try await reconnect("second-disconnect")
                _ = try await approvalButtons(unrelated, titles: titles)
            }
            let fabrication = try await question("공방 제작·연결", in: key)
            try check(fabrication.id != offer.id, "fabrication needs a new approval")
            _ = try await approvalButtons(fabrication)
            try await waitForRenderedText("공방 제작·연결 · sample-workshop",
                                          "전달 자료: sample-summary · 표·요약 (sample-version-2)", in: key)
            try await checkpoint("before-workshop-approval")
            try click(try await approvalButtons(fabrication)[0])
        }
        let start = try await question(supported ? originalStart : delegatedStart, in: key)
        _ = try await approvalButtons(start)
        if supported {
            try await waitForRenderedText("공방에서 준비한 항목이 대상 직원에게 지급됐어요.", originalStart, in: key)
        }
        try await checkpoint("after-repeat-approval")
    }
    print("ROOM_APPROVAL_APPKIT_PASS \(scenario)")
}
