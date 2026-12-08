import Foundation

/// The project's display boundary lives in the existing hub member layout document.
struct ProjectCutover: Codable, Equatable {
    static let key = "layout:project-cutover"
    static let roomPrefix = "layout:project-room:"
    static func roomKey(_ id: String) -> String { roomPrefix + id }

    var version = 1
    let room: String
    let seq: Int

    private static let whitespace = #"[ \t\r\n]*"#
    private static let jsonString = #""(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*""#

    // Foundation accepts trailing commas, duplicate keys and decimal forms of Int.
    // The v1 payload contains exactly three flat fields with JSON integer tokens.
    private static let v1Shape: NSRegularExpression = {
        let integer = #"-?(?:0|[1-9][0-9]*)"#
        let field = jsonString + whitespace + ":" + whitespace + "(?:" + jsonString + "|" + integer + ")"
        let separator = whitespace + "," + whitespace
        let pattern = #"\A"# + whitespace + #"\{"# + whitespace + field + separator + field + separator
            + field + whitespace + #"\}"# + whitespace + #"\z"#
        return try! NSRegularExpression(pattern: pattern)
    }()

    // The newer payload's contents are opaque. Inspect only its top-level version
    // token, while checking the commas and repeated fields Foundation tolerates.
    private static let jsonStructure = try! NSRegularExpression(
        pattern: "(" + jsonString + ")(" + whitespace + ":)?|" + #"[{}\[\]]|,"# + whitespace + #"[}\]]"#
    )
    private static func hasFutureVersion(_ value: String, range: NSRange) -> Bool {
        let text = value as NSString
        var fields: [Set<Data>] = []
        var future = false
        for token in jsonStructure.matches(in: value, range: range) {
            switch text.substring(with: token.range).first {
            case "{", "[": fields.append([])
            case "}", "]": _ = fields.popLast()
            case ",": return false
            default:
                guard token.range(at: 2).location != NSNotFound else { continue }
                let keyData = Data(text.substring(with: token.range(at: 1)).utf8)
                guard let key = try? JSONDecoder().decode(String.self, from: keyData),
                      let index = fields.indices.last,
                      fields[index].insert(Data(key.utf8)).inserted else { return false }
                if index == 0, key == "version" {
                    let digits = text.substring(from: NSMaxRange(token.range))
                        .prefix { $0 != "," && $0 != "}" }.trimmingCharacters(in: .whitespacesAndNewlines)
                    future = digits.utf8.allSatisfy { (48...57).contains($0) }
                        && (digits.count > 1 || digits > "1")
                }
            }
        }
        return future
    }

    static func setup(for value: String?) -> ProjectSetup {
        guard let value else { return .unset }
        guard value.utf8.first(where: { ![9, 10, 13, 32].contains($0) }) == 123 else { return .invalid }
        let data = Data(value.utf8), range = NSRange(value.startIndex..., in: value)
        guard let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return .invalid }
        if object.count == 3, v1Shape.firstMatch(in: value, range: range) != nil,
           let cutover = try? JSONDecoder().decode(Self.self, from: data),
           cutover.version == 1,
           cutover.room.utf8.count == 36,
           UUID(uuidString: cutover.room)?.uuidString.lowercased() == cutover.room.lowercased(),
           cutover.seq >= 0 {
            return .ready(cutover)
        }
        return hasFutureVersion(value, range: range) ? .unsupported : .invalid
    }
}

enum ProjectSetup: Equatable {
    case loading, unavailable, unset, saving, invalid, unsupported, ready(ProjectCutover)

    var canChooseRoom: Bool { self == .unset || self == .invalid }

    var hint: String {
        switch self {
        case .loading: return "프로젝트 설정을 불러오는 중이에요."
        case .unavailable: return "허브에 연결한 뒤 프로젝트 설정을 확인해 주세요."
        case .unset: return "설정에서 계속 사용할 기존 방을 고르세요."
        case .saving: return "허브에서 초기 프로젝트 설정을 확인하고 있어요."
        case .invalid: return "초기 프로젝트 설정이 손상됐어요. 사용할 기존 방을 다시 골라 복구할 수 있어요."
        case .unsupported: return "더 새 버전에서 저장한 프로젝트 설정이에요. 앱을 업데이트해 주세요."
        case .ready: return "초기 프로젝트 설정을 저장했어요."
        }
    }
}
