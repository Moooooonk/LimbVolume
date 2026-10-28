import Foundation

public struct PartialScan: Codable, Sendable {
    public let format: String
    public let lengthMM: Double
    public let pointsMM: [[Double]]
    public let objectID: String
    public let roiID: String
    public let bodySite: String
    public let side: String
    public let dataKind: String
    enum CodingKeys: String, CodingKey {
        case format, side
        case lengthMM = "length_mm", pointsMM = "points_mm", objectID = "object_id", roiID = "roi_id"
        case bodySite = "body_site", dataKind = "data_kind"
    }
    public init(lengthMM: Double, points: [Point3], objectID: String, roiID: String, bodySite: String, side: String, dataKind: String) {
        format = "limbvolume-points-v1"; self.lengthMM = lengthMM
        pointsMM = points.map { [$0.x, $0.y, $0.z] }
        self.objectID = objectID; self.roiID = roiID; self.bodySite = bodySite; self.side = side; self.dataKind = dataKind
    }
    public func validatedPoints() throws -> [Point3] {
        guard format == "limbvolume-points-v1", lengthMM.isFinite, lengthMM >= 1, lengthMM <= 2000,
              ["synthetic", "measured"].contains(dataKind), !pointsMM.isEmpty, pointsMM.count <= 200_000 else {
            throw LimbError.invalid("부분 스캔 파일 형식을 확인해 주세요.")
        }
        return try pointsMM.map { row in
            guard row.count == 3, row.allSatisfy(\.isFinite) else { throw LimbError.invalid("스캔 좌표가 올바르지 않습니다.") }
            return Point3(row[0], row[1], row[2])
        }
    }
}

public struct ProfileFeatures: Sendable {
    public let features: [Double]
    public let observedRadiiMM: [Double]
    public let mask: [Double]
    public let lengthMM: Double
    public var coverage: Double { mask.reduce(0,+) / Double(mask.count) }
    public init(observedRadiiMM: [Double], mask: [Double], lengthMM: Double) throws {
        guard observedRadiiMM.count == 256, mask.count == 256, lengthMM.isFinite, lengthMM >= 1, lengthMM <= 2000,
              observedRadiiMM.allSatisfy(\.isFinite), mask.allSatisfy({ $0 == 0 || $0 == 1 }),
              mask.contains(1), zip(observedRadiiMM,mask).allSatisfy({ $0.1 == 0 || ($0.0 >= 5 && $0.0 <= 150) }) else {
            throw LimbError.invalid("프로파일 입력 크기를 확인해 주세요.")
        }
        self.observedRadiiMM = observedRadiiMM; self.mask = mask; self.lengthMM = lengthMM
        features = zip(observedRadiiMM, mask).map { pair in pair.1 == 1 ? pair.0 / 100 : 0 } + mask + [lengthMM / 500]
    }
}

public enum ProfileEncoder {
    public static func encode(points: [Point3], lengthMM: Double) throws -> ProfileFeatures {
        guard lengthMM.isFinite, lengthMM >= 1, lengthMM <= 2000, !points.isEmpty else { throw LimbError.invalid("관심영역 길이와 관측점을 확인해 주세요.") }
        var buckets = Array(repeating: [Double](), count: 256)
        for p in points {
            let radius = hypot(p.x, p.z)
            guard p.isFinite, p.y >= -0.001, p.y <= lengthMM + 0.001, radius >= 5, radius <= 150 else {
                throw LimbError.invalid("점 좌표가 관심영역 또는 지원 반지름 범위를 벗어났습니다.")
            }
            let i = min(15, max(0, Int((p.y / lengthMM * 15).rounded(.toNearestOrEven))))
            var angle = atan2(p.z, p.x)
            if angle < 0 { angle += 2 * .pi }
            let j = Int((angle / (2 * .pi) * 16).rounded(.toNearestOrEven)) % 16
            buckets[i*16+j].append(radius)
        }
        var radii = Array(repeating: 0.0, count: 256), mask = radii
        for i in buckets.indices where !buckets[i].isEmpty {
            let values = buckets[i].sorted(), n = values.count
            radii[i] = n % 2 == 0 ? (values[n/2-1] + values[n/2])/2 : values[n/2]
            mask[i] = 1
        }
        guard mask.reduce(0,+) >= 1 else { throw LimbError.invalid("관측점이 부족합니다. 관심영역을 더 촬영해 주세요.") }
        return try ProfileFeatures(observedRadiiMM: radii, mask: mask, lengthMM: lengthMM)
    }

    /// A single least-squares circle fit in the transverse plane. The result is accepted only
    /// for a broad angular sweep and a well-conditioned 2×2 system; narrow views retain the initial axis.
    public static func recentered(points: [Point3]) -> (points: [Point3], corrected: Bool) {
        let valid = points.filter { $0.isFinite && hypot($0.x,$0.z) <= 200 }
        guard valid.count >= 100 else { return (points, false) }
        let n = Double(valid.count), mx = valid.reduce(0) { $0+$1.x }/n, mz = valid.reduce(0) { $0+$1.z }/n
        var xx = 0.0, xz = 0.0, zz = 0.0, xb = 0.0, zb = 0.0
        for p in valid {
            let x = p.x-mx, z = p.z-mz, b = x*x+z*z
            xx += x*x; xz += x*z; zz += z*z; xb += x*b; zb += z*b
        }
        let determinant = xx*zz-xz*xz
        guard determinant > 1e-4*(xx+zz)*(xx+zz) else { return (points,false) }
        let cx = mx + (xb*zz-zb*xz)/(2*determinant), cz = mz + (zb*xx-xb*xz)/(2*determinant)
        guard hypot(cx,cz) <= 35 else { return (points,false) }
        let quadrants = Set(valid.map { p -> Int in
            let angle = atan2(p.z-cz,p.x-cx)
            return Int(floor((angle + .pi)/(Double.pi/2))) % 4
        })
        guard quadrants.count >= 3 else { return (points,false) }
        return (points.map { Point3($0.x-cx,$0.y,$0.z-cz) }, true)
    }
}
