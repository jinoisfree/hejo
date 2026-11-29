import Foundation

/// The display range is independent of the server's page size and body cache.
struct ThreadWindow {
    static let pageSize = 10
    private(set) var first: ConversationKey?
    private(set) var last: ConversationKey?
    private var followsLatest = true

    mutating func reset() { self = Self() }

    static func initialRange(count: Int, target: Int, size: Int = Self.pageSize) -> Range<Int> {
        let length = min(size, count)
        let start = min(max(0, target - (size - 1) / 2), count - length)
        return start..<(start + length)
    }

    private mutating func set(_ slice: ArraySlice<ConversationKey>, followsLatest: Bool) {
        first = slice.first
        last = slice.last
        self.followsLatest = followsLatest
    }

    mutating func visibleKeys(_ keys: [ConversationKey], target: ConversationKey?, size: Int = Self.pageSize) -> ArraySlice<ConversationKey> {
        guard !keys.isEmpty else { reset(); return keys[...] }
        if let start = first.flatMap({ keys.firstIndex(of: $0) }),
           let end = last.flatMap({ keys.firstIndex(of: $0) }), start <= end,
           target.map({ keys[start...end].contains($0) }) ?? true {
            let slice = keys[start...(followsLatest ? keys.count - 1 : end)]
            set(slice, followsLatest:followsLatest)
            return slice
        }
        let index = target.flatMap { keys.firstIndex(of: $0) } ?? keys.count - 1
        let slice = size == Self.pageSize
            ? keys[Self.initialRange(count:keys.count,target:index,size:size)]
            : keys[min(index,max(0,keys.count - size))...]
        set(slice, followsLatest:size != Self.pageSize || index == keys.count - 1)
        return slice
    }

    /// Returns the remaining display quota that needs another server page.
    mutating func extend(_ keys: [ConversationKey], older: Bool, count: Int = Self.pageSize) -> Int {
        guard let start = first.flatMap({ keys.firstIndex(of:$0) }),
              let end = last.flatMap({ keys.firstIndex(of:$0) }), start <= end else { return 0 }
        let lower = older ? max(0,start - count) : start
        let upper = older ? end : min(keys.count - 1,end + count)
        set(keys[lower...upper],followsLatest:followsLatest)
        return count - (older ? start - lower : upper - end)
    }
}
