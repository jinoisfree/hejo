import Foundation

/// What each employee may open and use, in plain words. The gate sends it; the app only draws it and
/// keeps nothing: the document lives in memory while a staff settings window can show it.
/// Ported from the public line (1be6812b). The wire keeps the word `guidebooks`; the screen says "스킬".
struct ShelfEntry: Decodable, Equatable {
    var id: String
    var easy: Bool
    var title: String
    var what: String
    var when: String
}
struct ShelfCell: Decodable, Equatable {
    var entry: ShelfEntry
    var kind: String
    var tools: [String]
    var toolsets: [String]
    init(from decoder: Decoder) throws {
        entry = try ShelfEntry(from: decoder)
        let values = try decoder.container(keyedBy: CodingKeys.self)
        kind = try values.decode(String.self, forKey: .kind)
        tools = try values.decode([String].self, forKey: .tools)
        toolsets = try values.decode([String].self, forKey: .toolsets)
    }
    private enum CodingKeys: String, CodingKey { case kind, tools, toolsets }
}
struct ShelfTool: Decodable, Equatable {
    var entry: ShelfEntry
    var cell: String
    init(from decoder: Decoder) throws {
        entry = try ShelfEntry(from: decoder)
        cell = try decoder.container(keyedBy: CodingKeys.self).decode(String.self, forKey: .cell)
    }
    private enum CodingKeys: String, CodingKey { case cell }
}
struct ShelfGuidebook: Decodable, Equatable {
    var entry: ShelfEntry
    var origin: String
    init(from decoder: Decoder) throws {
        entry = try ShelfEntry(from: decoder)
        origin = try decoder.container(keyedBy: CodingKeys.self).decode(String.self, forKey: .origin)
    }
    private enum CodingKeys: String, CodingKey { case origin }
}
struct ShelfEmployee: Decodable, Equatable {
    var id: String
    var access: [String]
    var guidebooks: [String]
    var tools: [String]
    var toolsets: [String]
}
struct ShelfDocument: Decodable, Equatable {
    var version: Int
    var cells: [ShelfCell]
    var tools: [ShelfTool]
    var toolsets: [ShelfEntry]
    var guidebooks: [ShelfGuidebook]
    var employees: [ShelfEmployee]
}

/// One line of a list: the plain words, the original name, and who can use it.
struct ShelfRow: Equatable {
    var id: String
    var title: String
    var what: String
    var when: String
    var original: String?      // shown only when the plain words exist; the title is the name otherwise
    var badges: [String]       // where a skill comes from, and the notice that plain words are not ready
    var people: [String]       // employee ids that can use it
}
struct ShelfSection: Equatable {
    var title: String?
    var rows: [ShelfRow]
}

@MainActor final class ShelfModel {
    enum State: Equatable { case idle, loading, noConnection, unavailable, failed, timeout, invalidResponse, outdatedGate, ready }
    static let cardNote = "대화에 따라 더 적게 꺼낼 수도 있어요."
    static let notReady = "쉬운 설명 준비 중"
    static let builtinTools = "Hermes 기본 도구"
    static let origins = ["shelf": "우리 선반", "hermes": "Hermes 기본", "staff": "에이전트가 만든"]
    static let missingEmployee = "아직 이 직원의 도구·스킬 정보가 없어요."

    private(set) var state = State.idle
    private(set) var document: ShelfDocument?
    private var observers: [ObjectIdentifier: () -> Void] = [:]
    /// Windows redraw through this; one owner has one observer.
    func observe(_ owner: AnyObject, _ block: @escaping () -> Void) { observers[ObjectIdentifier(owner)] = block }
    func stopObserving(_ owner: AnyObject) { observers[ObjectIdentifier(owner)] = nil }
    private func changed() { for block in Array(observers.values) { block() } }
    /// Sends one frame; throws when there is no connection to send on.
    var send: (([String: Any]) async throws -> Void)?
    var isConnected: () -> Bool = { false }
    /// The gate advertised `shelf` on this connection; otherwise nothing is sent (old gates do not know the frame).
    var isSupported: () -> Bool = { true }
    private var pending: String?

    /// The exact words a window shows in place of its list, or nil when there is a list to show.
    var message: String? {
        switch state {
        case .idle, .loading, .ready: return nil
        case .noConnection: return "서버와 연결되면 보여 줄게요."
        case .unavailable: return "이 서버에는 도구·스킬 목록 명령(hermes-shelf)이 없어요."
        case .failed: return "도구·스킬 목록 명령이 실패했어요. 잠시 뒤 다시 열어 주세요."
        case .timeout: return "도구·스킬 목록 명령이 제시간에 답하지 않았어요. 잠시 뒤 다시 열어 주세요."
        case .invalidResponse: return "도구·스킬 목록의 형식이 올바르지 않아 보여 줄 수 없어요."
        case .outdatedGate: return "서버의 hejo 문이 아직 이 기능을 몰라요. 서버 문을 갱신해 주세요."
        }
    }
    var loading: Bool { state == .loading }

    /// Asks the gate once. Only the newest request's answer counts.
    func refresh() {
        guard let send else { state = .noConnection; changed(); return }
        guard isSupported() else { pending = nil; document = nil; state = .outdatedGate; changed(); return }
        let ref = UUID().uuidString.lowercased()
        pending = ref
        state = .loading
        changed()
        Task { [weak self] in
            do { try await send(["v": 1, "type": "shelf", "id": ref]) }
            catch {
                guard let self, self.pending == ref else { return }
                self.pending = nil
                self.document = nil
                self.state = .noConnection
                self.changed()
            }
        }
    }
    /// True when `frame` answers the pending request (a status or an error that names it).
    @discardableResult func receive(_ frame: [String: Any]) -> Bool {
        guard let ref = frame["ref"] as? String, ref == pending else { return false }
        let kind = frame["type"] as? String
        if kind == "error" {
            pending = nil
            document = nil
            state = frame["code"] as? String == "unexpected_frame" ? .outdatedGate : .failed
            changed()
            return true
        }
        guard kind == "shelf_status" else { return false }
        pending = nil
        if frame["ok"] as? Bool == true, let raw = frame["document"] as? [String: Any],
           let data = try? JSONSerialization.data(withJSONObject: raw),
           let parsed = try? JSONDecoder().decode(ShelfDocument.self, from: data), parsed.version == 1 {
            document = parsed
            state = .ready
        } else {
            document = nil
            switch frame["ok"] as? Bool == false ? frame["reason"] as? String : nil {
            case "unavailable": state = .unavailable
            case "timeout": state = .timeout
            case "failed": state = .failed
            default: state = .invalidResponse
            }
        }
        changed()
        return true
    }
    /// A window that closes leaves no list behind.
    func forget() { pending = nil; document = nil; state = .idle }

    // MARK: lists

    private func row(_ entry: ShelfEntry, origin: String? = nil, people: [String]) -> ShelfRow {
        let source = origin.flatMap { Self.origins[$0] }.map { [$0] } ?? []
        return entry.easy
            ? ShelfRow(id: entry.id, title: entry.title, what: entry.what, when: entry.when, original: entry.id, badges: source, people: people)
            : ShelfRow(id: entry.id, title: entry.title, what: entry.what, when: "", original: nil, badges: source + [Self.notReady], people: people)
    }
    private func employee(_ id: String?) -> ShelfEmployee? {
        id.flatMap { id in document?.employees.first { $0.id == id } }
    }
    private func people(where uses: (ShelfEmployee) -> Bool) -> [String] {
        document?.employees.filter(uses).map(\.id) ?? []
    }
    /// Skills (wire: guidebooks) for everyone, or for the chosen employee only.
    func guidebooks(for employeeID: String?) -> [ShelfRow] {
        guard let document else { return [] }
        let mine = employeeID.map { id in Set(employee(id)?.guidebooks ?? []) }
        return document.guidebooks.filter { mine?.contains($0.entry.id) ?? true }.map { book in
            row(book.entry, origin: book.origin, people: people { $0.guidebooks.contains(book.entry.id) })
        }.sorted { $0.title.localizedStandardCompare($1.title) == .orderedAscending }
    }
    /// Tools grouped by their storeroom cell, then Hermes' own toolsets last.
    func tools(for employeeID: String?) -> [ShelfSection] {
        guard let document else { return [] }
        let mineTools = employeeID.map { id in Set(employee(id)?.tools ?? []) }
        let mineSets = employeeID.map { id in Set(employee(id)?.toolsets ?? []) }
        var sections: [ShelfSection] = []
        for cell in document.cells.sorted(by: { $0.entry.title.localizedStandardCompare($1.entry.title) == .orderedAscending }) {
            let rows = document.tools.filter { $0.cell == cell.entry.id && (mineTools?.contains($0.entry.id) ?? true) }.map { tool in
                row(tool.entry, people: people { $0.tools.contains(tool.entry.id) })
            }.sorted { $0.title.localizedStandardCompare($1.title) == .orderedAscending }
            if !rows.isEmpty { sections.append(ShelfSection(title: cell.entry.title, rows: rows)) }
        }
        let builtin = document.toolsets.filter { mineSets?.contains($0.id) ?? true }.map { set in
            row(set, people: people { $0.toolsets.contains(set.id) })
        }.sorted { $0.title.localizedStandardCompare($1.title) == .orderedAscending }
        if !builtin.isEmpty { sections.append(ShelfSection(title: Self.builtinTools, rows: builtin)) }
        return sections
    }
    /// Storeroom cells (access) the employee may enter.
    func cells(for employeeID: String) -> [ShelfRow] {
        guard let document, let who = employee(employeeID) else { return [] }
        return who.access.compactMap { id in document.cells.first { $0.entry.id == id } }.map { cell in
            row(cell.entry, people: people { $0.access.contains(cell.entry.id) })
        }
    }
    /// Employees the document knows, in its order.
    var employeeIDs: [String] { document?.employees.map(\.id) ?? [] }
    func knows(_ employeeID: String) -> Bool { employee(employeeID) != nil }
}
