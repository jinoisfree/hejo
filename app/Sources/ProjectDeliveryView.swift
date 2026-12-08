import AppKit

struct ProjectDelivery: Equatable {
    enum Node: Hashable { case user, employee(String) }
    struct Edge: Equatable { let from: Node, to: Node }
    let chief: Bool
    var worker: String?
    var helper: String?
    var assistID: String?
    var edges: [Edge] = []

    var nodes: [Node] {
        var list: [Node] = [.user]
        if chief { list.append(.employee("default")) }
        if let worker { list.append(.employee(worker)) }
        if let helper { list.append(.employee(helper)) }
        return list
    }
    mutating func record(_ from: Node, _ to: Node) {
        let edge = Edge(from: from, to: to)
        if !edges.contains(edge) { edges.append(edge) }
    }
}

/// Only correlated live deliveries enter this view. The waiting grid is laid out below it.
@MainActor final class ProjectDeliveryView: NSView {
    var spread = false
    var delivery: ProjectDelivery?
    var portraits: [ProjectStaffPanel.Portrait] = []
    override var isFlipped: Bool { true }
    var diagramHeight: CGFloat { CGFloat(delivery?.nodes.count ?? 0) * 34 + 4 }

    private func center(_ node: ProjectDelivery.Node) -> CGPoint {
        if spread, let flow = delivery, flow.chief {
            switch node {
            case .user: return CGPoint(x:bounds.midX,y:16)
            case .employee("default"): return CGPoint(x:bounds.midX,y:48)
            case .employee(let id): return CGPoint(x:bounds.width*(flow.helper == nil ? 0.5 : id == flow.worker ? 0.32 : 0.72),y:92)
            }
        }
        let index = delivery?.nodes.firstIndex(of: node) ?? 0
        return CGPoint(x: bounds.midX, y: CGFloat(index) * 34 + 14)
    }
    func pathPoints(_ edge: ProjectDelivery.Edge) -> [CGPoint] {
        let a = center(edge.from), b = center(edge.to)
        if spread && a.y == b.y {
            let sign: CGFloat = a.x < b.x ? 1 : -1
            let y = a.y + (sign < 0 ? 4 : -4)
            return [CGPoint(x:a.x+sign*10,y:y),CGPoint(x:b.x-sign*10,y:y)]
        }
        if a.y < b.y && a.x != b.x {
            return [CGPoint(x:a.x,y:a.y+9),CGPoint(x:a.x,y:(a.y+b.y)/2),
                    CGPoint(x:b.x,y:(a.y+b.y)/2),CGPoint(x:b.x,y:b.y-10)]
        }
        if a.y < b.y {
            return [CGPoint(x: a.x, y: a.y + 9), CGPoint(x: b.x, y: b.y - 10)]
        }
        let side: CGFloat = edge.to == .user ? -1 : 1
        let lane = spread ? min(a.x,b.x)-24 : a.x + side * min(26, bounds.width / 2 - 3)
        return [CGPoint(x: a.x + side * 9, y: a.y), CGPoint(x: lane, y: a.y),
                CGPoint(x: lane, y: b.y), CGPoint(x: b.x + side * 10, y: b.y)]
    }
    func name(_ node: ProjectDelivery.Node) -> String {
        switch node {
        case .user: return "사용자"
        case .employee(let id): return portraits.first { $0.id == id }?.name ?? id
        }
    }
    func update(_ flow: ProjectDelivery?, portraits: [ProjectStaffPanel.Portrait], reducedMotion: Bool) {
        if reducedMotion { layer?.removeAnimation(forKey: "delivery") }
        guard flow != delivery || portraits != self.portraits else { return }
        let previous = delivery
        self.delivery = flow
        self.portraits = portraits
        let directions = flow?.edges.map { name($0.from) + " → " + name($0.to) }.joined(separator: ", ")
        setAccessibilityLabel(directions)
        toolTip = directions
        needsDisplay = true
        layer?.removeAnimation(forKey: "delivery")
        if !reducedMotion, let flow, previous != flow {
            let fade = CABasicAnimation(keyPath: "opacity")
            fade.fromValue = 0.65
            fade.toValue = 1
            fade.duration = 0.18
            layer?.add(fade, forKey: "delivery")
        }
    }
    override func draw(_ dirtyRect: NSRect) {
        guard let delivery else { return }
        for edge in delivery.edges {
            let points = pathPoints(edge)
            let path = NSBezierPath()
            path.move(to: points[0])
            points.dropFirst().forEach { path.line(to: $0) }
            let end = points[points.count - 1], prior = points[points.count - 2]
            let dx = (end.x - prior.x).sign == .minus ? -1.0 : (end.x == prior.x ? 0.0 : 1.0)
            let dy = (end.y - prior.y).sign == .minus ? -1.0 : (end.y == prior.y ? 0.0 : 1.0)
            for side in [-1.0, 1.0] {
                path.move(to: end)
                path.line(to: CGPoint(x: end.x - 4*dx + side*3*dy, y: end.y - 4*dy - side*3*dx))
            }
            (edge == delivery.edges.last ? NSColor.controlAccentColor : .secondaryLabelColor).setStroke()
            path.lineWidth = edge == delivery.edges.last ? 2 : 1
            path.lineJoinStyle = .round
            path.stroke()
        }
        for node in delivery.nodes {
            let c = center(node), rect = CGRect(x: c.x-9, y: c.y-9, width: 18, height: 18)
            switch node {
            case .user:
                NSImage(systemSymbolName: "person.crop.circle.fill", accessibilityDescription: nil)?
                    .withSymbolConfiguration(.init(paletteColors: [.labelColor]))?
                    .draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
            case .employee(let id):
                if let p = portraits.first(where: { $0.id == id }) { p.avatar.draw(in: rect, name: p.name) }
            }
        }
    }
}
