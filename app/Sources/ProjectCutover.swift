import Foundation

/// The project's display boundary lives in the existing hub member layout document.
struct ProjectCutover: Codable, Equatable {
    static let key = "layout:project-cutover"
    static let roomPrefix = "layout:project-room:"
    static func roomKey(_ id: String) -> String { roomPrefix + id }

    var version = 1
    let room: String
    let seq: Int

    static func decode(_ value: String?) -> Self? {
        guard let value, let cutover = try? JSONDecoder().decode(Self.self, from: Data(value.utf8)),
              cutover.version == 1, UUID(uuidString: cutover.room) != nil, cutover.seq >= 0 else { return nil }
        return cutover
    }
}

enum ProjectSetup: Equatable {
    case loading, unavailable, unset, saving, invalid, ready(ProjectCutover)

    var hint: String {
        switch self {
        case .loading: return "프로젝트 설정을 불러오는 중이에요."
        case .unavailable: return "허브에 연결한 뒤 프로젝트 설정을 확인해 주세요."
        case .unset: return "설정에서 계속 사용할 기존 방을 고르세요."
        case .saving: return "허브에서 초기 프로젝트 설정을 확인하고 있어요."
        case .invalid: return "저장된 프로젝트 설정을 읽을 수 없어요."
        case .ready: return "초기 프로젝트 설정을 저장했어요."
        }
    }
}
