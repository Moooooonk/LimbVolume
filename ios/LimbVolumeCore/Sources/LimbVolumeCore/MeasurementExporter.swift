import Foundation

public struct ExportedMeasurement: Sendable {
    public let metadata: URL
    public let mesh: URL
    public let rawScan: URL
    public var urls: [URL] { [metadata, mesh, rawScan] }
}

public enum MeasurementExporter {
    public static func write(scan: PartialScan, mesh: ClosedMesh, modelVersion: String, directory: URL, date: Date = Date()) throws -> ExportedMeasurement {
        for id in [scan.objectID, scan.roiID] {
            guard !id.isEmpty, id.count <= 80, id.range(of: "^[A-Za-z0-9_-]+$", options: .regularExpression) != nil else {
                throw LimbError.invalid("대상 및 관심영역 ID에는 영문, 숫자, 밑줄, 하이픈을 사용해 주세요.")
            }
        }
        guard ["arm", "leg", "test_object"].contains(scan.bodySite), ["left", "right", "not_applicable"].contains(scan.side) else {
            throw LimbError.invalid("측정 부위와 좌우를 확인해 주세요.")
        }
        _ = try scan.validatedPoints(); try mesh.validateClosed()
        guard !modelVersion.isEmpty,
              abs((mesh.vertices.map(\.y).min() ?? -1)) < 1e-6,
              abs((mesh.vertices.map(\.y).max() ?? -1)-scan.lengthMM) < 1e-6 else {
            throw LimbError.invalid("내보낼 형상과 관심영역 길이 또는 모델 버전을 확인해 주세요.")
        }
        let id = "lv_" + UUID().uuidString.lowercased().replacingOccurrences(of: "-", with: "")
        let folder = directory.appendingPathComponent(id, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let obj = folder.appendingPathComponent(id + ".obj")
        let raw = folder.appendingPathComponent(id + "-scan.json")
        let json = folder.appendingPathComponent(id + ".json")
        let timestamp = ISO8601DateFormatter().string(from: date)
        let metadata: [String: Any] = [
            "schema_version": "1.0.0", "measurement_id": id, "object_id": scan.objectID,
            "recorded_at": timestamp, "body_site": scan.bodySite, "side": scan.side,
            "roi": ["id": scan.roiID, "axis": "+Y", "lower_mm": 0, "upper_mm": scan.lengthMM],
            "coordinate_system": ["name": "roi-local", "handedness": "right", "up_axis": "+Y"],
            "mesh": ["file": obj.lastPathComponent, "unit": "mm", "closed_surface": true],
            "volume": ["value": mesh.signedVolumeML, "unit": "mL", "source": "mesh"],
            "reconstruction": ["method": "ai", "model": ["name": "limbvolume-mlp-v1", "version": modelVersion]],
            "provenance": ["data_kind": scan.dataKind, "generator": "LimbVolume iOS course prototype",
                           "description": scan.dataKind == "synthetic" ? "Synthetic partial-point replay; not a participant measurement." : "ARKit scene-depth scan; synthetic-trained demonstration model."],
            "raw_scan": ["file": raw.lastPathComponent]
        ]
        let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try mesh.objText.write(to: obj, atomically: true, encoding: .utf8)
        try encoder.encode(scan).write(to: raw, options: .atomic)
        try JSONSerialization.data(withJSONObject: metadata, options: [.prettyPrinted, .sortedKeys]).write(to: json, options: .atomic)
        return ExportedMeasurement(metadata: json, mesh: obj, rawScan: raw)
    }
}
