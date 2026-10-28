import Foundation

public enum LimbError: Error, LocalizedError {
    case invalid(String)
    public var errorDescription: String? {
        switch self { case .invalid(let message): return message }
    }
}

public struct Point3: Equatable, Sendable {
    public var x: Double
    public var y: Double
    public var z: Double
    public init(_ x: Double, _ y: Double, _ z: Double) { self.x = x; self.y = y; self.z = z }
    public var isFinite: Bool { x.isFinite && y.isFinite && z.isFinite }
    public var length: Double { sqrt(x*x + y*y + z*z) }
    public static func + (a: Self, b: Self) -> Self { Self(a.x+b.x, a.y+b.y, a.z+b.z) }
    public static func - (a: Self, b: Self) -> Self { Self(a.x-b.x, a.y-b.y, a.z-b.z) }
    public static func * (a: Self, b: Double) -> Self { Self(a.x*b, a.y*b, a.z*b) }
    public func dot(_ b: Self) -> Double { x*b.x + y*b.y + z*b.z }
    public func cross(_ b: Self) -> Self { Self(y*b.z-z*b.y, z*b.x-x*b.z, x*b.y-y*b.x) }
    public func normalized() throws -> Self {
        guard isFinite, length > 1e-9 else { throw LimbError.invalid("축 방향을 계산할 수 없습니다.") }
        return self * (1 / length)
    }
}

/// Input is world-space metres. Output is a right-handed ROI-local frame in millimetres.
public struct ROIFrame: Sendable {
    public let origin: Point3
    public let axisX: Point3
    public let axisY: Point3
    public let axisZ: Point3
    public let lengthMM: Double
    public init(lower: Point3, upper: Point3, referenceX: Point3 = Point3(1, 0, 0)) throws {
        let span = upper - lower
        guard span.isFinite, span.length >= 0.05, span.length <= 1.5 else {
            throw LimbError.invalid("관심영역 길이는 50~1,500 mm로 지정해 주세요.")
        }
        let y = try span.normalized()
        var reference = try referenceX.normalized()
        if abs(reference.dot(y)) > 0.95 {
            // The least-aligned world axis always has a nonzero projection onto the ROI plane.
            reference = [Point3(1,0,0), Point3(0,1,0), Point3(0,0,1)]
                .min { abs($0.dot(y)) < abs($1.dot(y)) } ?? Point3(1,0,0)
        }
        let x = try (reference - y * reference.dot(y)).normalized()
        origin = lower; axisX = x; axisY = y; axisZ = x.cross(y); lengthMM = span.length * 1000
    }
    public func localMM(_ world: Point3) -> Point3 {
        let p = world - origin
        return Point3(p.dot(axisX)*1000, p.dot(axisY)*1000, p.dot(axisZ)*1000)
    }
}

public struct Triangle: Sendable {
    public let a: Int; public let b: Int; public let c: Int
    public init(_ a: Int, _ b: Int, _ c: Int) { self.a = a; self.b = b; self.c = c }
}

public struct ClosedMesh: Sendable {
    public let vertices: [Point3]
    public let faces: [Triangle]
    public init(radiiMM: [Double], lengthMM: Double, profiles: Int = 16, angles: Int = 16) throws {
        guard profiles >= 2, angles >= 3, radiiMM.count == profiles * angles,
              lengthMM.isFinite, lengthMM > 0,
              radiiMM.allSatisfy({ $0.isFinite && $0 > 0 }) else {
            throw LimbError.invalid("복원 형상 크기 또는 반지름이 올바르지 않습니다.")
        }
        var v: [Point3] = []
        for i in 0..<profiles {
            for j in 0..<angles {
                let theta = Double(j) * 2 * Double.pi / Double(angles)
                let r = radiiMM[i * angles + j]
                v.append(Point3(r*cos(theta), lengthMM*Double(i)/Double(profiles-1), r*sin(theta)))
            }
        }
        let lower = v.count; v.append(Point3(0, 0, 0))
        let upper = v.count; v.append(Point3(0, lengthMM, 0))
        var f: [Triangle] = []
        for i in 0..<(profiles-1) {
            for j in 0..<angles {
                let k = (j+1) % angles
                let a = i*angles+j, b = (i+1)*angles+j, c = (i+1)*angles+k, d = i*angles+k
                f.append(Triangle(a, b, c)); f.append(Triangle(a, c, d))
            }
        }
        for j in 0..<angles {
            let k = (j+1) % angles
            f.append(Triangle(lower, j, k))
            f.append(Triangle(upper, (profiles-1)*angles+k, (profiles-1)*angles+j))
        }
        vertices = v; faces = f
        try validateClosed()
    }
    public func validateClosed() throws {
        struct Edge: Hashable { let low: Int; let high: Int }
        var edges: [Edge: (count: Int, winding: Int)] = [:]
        for f in faces {
            guard [f.a, f.b, f.c].allSatisfy({ vertices.indices.contains($0) }),
                  Set([f.a, f.b, f.c]).count == 3,
                  (vertices[f.b]-vertices[f.a]).cross(vertices[f.c]-vertices[f.a]).length > 1e-9 else {
                throw LimbError.invalid("메쉬에 잘못된 삼각형이 있습니다.")
            }
            for (a, b) in [(f.a, f.b), (f.b, f.c), (f.c, f.a)] {
                let key = Edge(low: min(a,b), high: max(a,b))
                let old = edges[key] ?? (0, 0)
                edges[key] = (old.count + 1, old.winding + (a < b ? 1 : -1))
            }
        }
        guard edges.values.allSatisfy({ $0.count == 2 && $0.winding == 0 }),
              vertices.count - edges.count + faces.count == 2,
              signedVolumeML.isFinite, signedVolumeML > 0 else {
            throw LimbError.invalid("폐곡면 검증을 통과하지 못했습니다.")
        }
    }
    public var signedVolumeML: Double {
        // Translate before summation to reduce cancellation for distant coordinates.
        let origin = vertices.first ?? Point3(0,0,0)
        return faces.reduce(0) { total, f in
            total + (vertices[f.a]-origin).dot((vertices[f.b]-origin).cross(vertices[f.c]-origin))/6000
        }
    }
    public var objText: String {
        let locale = Locale(identifier: "en_US_POSIX")
        let lines = vertices.map { String(format: "v %.9f %.9f %.9f", locale: locale, $0.x, $0.y, $0.z) }
            + faces.map { "f \($0.a+1) \($0.b+1) \($0.c+1)" }
        return "# LimbVolume ROI-local +Y mm\n" + lines.joined(separator: "\n") + "\n"
    }
}
