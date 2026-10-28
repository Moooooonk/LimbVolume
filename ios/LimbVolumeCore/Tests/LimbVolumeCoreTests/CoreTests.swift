import XCTest
@testable import LimbVolumeCore

final class CoreTests: XCTestCase {
    func fixture(_ name: String) throws -> Data {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json"))
        return try Data(contentsOf: url)
    }
    func testGoldenPythonParity() throws {
        struct Golden: Decodable {
            let features: [Double]; let length_mm: Double
            let observed_radii_mm: [Double]; let mask: [Double]
            let expected_radii_mm: [Double]; let expected_volume_ml: Double; let tolerance_mm: Double
        }
        let model = try JSONMLP.load(data: fixture("demo-model"))
        let golden = try JSONDecoder().decode(Golden.self, from: fixture("golden"))
        let input = try ProfileFeatures(observedRadiiMM: golden.observed_radii_mm, mask: golden.mask, lengthMM: golden.length_mm)
        for i in input.features.indices { XCTAssertEqual(input.features[i], golden.features[i], accuracy: 1e-9) }
        let radii = try model.predict(input)
        for i in radii.indices { XCTAssertEqual(radii[i], golden.expected_radii_mm[i], accuracy: golden.tolerance_mm) }
        let mesh = try ClosedMesh(radiiMM: radii, lengthMM: golden.length_mm)
        XCTAssertEqual(mesh.signedVolumeML, golden.expected_volume_ml, accuracy: max(0.002,golden.expected_volume_ml*1e-6))
    }
    func testClosedCylinderVolume() throws {
        let mesh = try ClosedMesh(radiiMM: Array(repeating: 40, count: 256), lengthMM: 300)
        XCTAssertEqual(mesh.vertices.count, 258); XCTAssertEqual(mesh.faces.count, 512)
        try mesh.validateClosed()
        let polygonVolume = 0.5*16*sin(2*Double.pi/16)*40*40*300/1000
        XCTAssertEqual(mesh.signedVolumeML, polygonVolume, accuracy: 1e-8)
        XCTAssertTrue(mesh.objText.contains("f 257"))
    }
    func testROIUnitsAndHandedness() throws {
        let roi = try ROIFrame(lower: Point3(1,2,3), upper: Point3(1,2.3,3))
        XCTAssertEqual(roi.lengthMM, 300, accuracy: 1e-9)
        let p = roi.localMM(Point3(1.04,2.1,3.02))
        XCTAssertEqual(p.x,40,accuracy:1e-9); XCTAssertEqual(p.y,100,accuracy:1e-9); XCTAssertEqual(p.z,20,accuracy:1e-9)
        XCTAssertEqual(roi.axisX.cross(roi.axisY).dot(roi.axisZ),1,accuracy:1e-9)
    }
    func testROIParallelReferenceAxesRemainOrthonormal() throws {
        let axes = [Point3(1,0,0), Point3(0,1,0), Point3(0,0,1), Point3(1,2,3)]
        for axis in axes {
            for sign in [-1.0, 1.0] {
                let y = try (axis * sign).normalized()
                for scale in [-7.0, 0.001, 3.0] {
                    let upper = y * 0.3
                    let roi = try ROIFrame(lower:Point3(0,0,0), upper:upper, referenceX:y * scale)
                    XCTAssertEqual(roi.lengthMM,300,accuracy:1e-9)
                    for unit in [roi.axisX,roi.axisY,roi.axisZ] {
                        XCTAssertTrue(unit.isFinite)
                        XCTAssertEqual(unit.length,1,accuracy:1e-9)
                    }
                    XCTAssertEqual(roi.axisX.dot(roi.axisY),0,accuracy:1e-9)
                    XCTAssertEqual(roi.axisY.dot(roi.axisZ),0,accuracy:1e-9)
                    XCTAssertEqual(roi.axisZ.dot(roi.axisX),0,accuracy:1e-9)
                    XCTAssertEqual(roi.axisX.cross(roi.axisY).dot(roi.axisZ),1,accuracy:1e-9)
                    let endpoint = roi.localMM(upper)
                    XCTAssertEqual(endpoint.x,0,accuracy:1e-9)
                    XCTAssertEqual(endpoint.y,300,accuracy:1e-9)
                    XCTAssertEqual(endpoint.z,0,accuracy:1e-9)
                }
            }
        }
    }
    func testROINonUnitReferencePreservesOrientation() throws {
        let lower = Point3(1,2,3), upper = Point3(1,2.3,3)
        let unit = try ROIFrame(lower:lower,upper:upper,referenceX:Point3(1,0,0))
        let scaled = try ROIFrame(lower:lower,upper:upper,referenceX:Point3(0.001,0,0))
        XCTAssertEqual(unit.axisX,scaled.axisX)
        XCTAssertEqual(unit.axisY,scaled.axisY)
        XCTAssertEqual(unit.axisZ,scaled.axisZ)
    }
    func testROIRejectsInvalidReferenceDirections() {
        for reference in [Point3(0,0,0),Point3(.nan,0,0),Point3(0,.infinity,0)] {
            XCTAssertThrowsError(try ROIFrame(lower:Point3(0,0,0),upper:Point3(0,0,0.3),referenceX:reference))
        }
    }
    func testProfileObservedOverride() throws {
        let model = try JSONMLP.load(data: fixture("demo-model"))
        var radii = Array(repeating: 0.0, count: 256), mask = radii
        radii[0] = 45; mask[0] = 1
        let output = try model.predict(ProfileFeatures(observedRadiiMM: radii,mask:mask,lengthMM:300))
        XCTAssertEqual(output[0],45)
        XCTAssertTrue(output.allSatisfy { $0 >= 5 && $0 <= 150 })
    }
    func testProfileMedianAndWraparound() throws {
        var points: [Point3] = []
        for i in 0..<16 { points.append(Point3(40,Double(i)*20,0)) }
        points += [Point3(38,0,0), Point3(42,0,0)]
        let profile = try ProfileEncoder.encode(points: points,lengthMM:300)
        XCTAssertEqual(profile.features.count,513); XCTAssertEqual(profile.observedRadiiMM[0],40)
        XCTAssertEqual(profile.mask.reduce(0,+),16); XCTAssertEqual(profile.features.last,0.6)
    }
    func testRejectsInvalidGeometryAndSparseInput() throws {
        XCTAssertThrowsError(try ClosedMesh(radiiMM: Array(repeating: 0,count:256),lengthMM:300))
        XCTAssertThrowsError(try ROIFrame(lower:Point3(0,0,0),upper:Point3(0,0,0)))
        XCTAssertThrowsError(try ProfileEncoder.encode(points:[],lengthMM:300))
    }
    func testExportMetadataAndOBJ() throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:directory) }
        let scan = PartialScan(lengthMM:300,points:[Point3(40,0,0)],objectID:"synthetic_a",roiID:"roi_a",bodySite:"test_object",side:"not_applicable",dataKind:"synthetic")
        let mesh = try ClosedMesh(radiiMM:Array(repeating:40,count:256),lengthMM:300)
        let files = try MeasurementExporter.write(scan:scan,mesh:mesh,modelVersion:"test",directory:directory)
        let metadata = try XCTUnwrap(JSONSerialization.jsonObject(with:Data(contentsOf:files.metadata)) as? [String:Any])
        XCTAssertEqual(metadata["schema_version"] as? String,"1.0.0")
        XCTAssertTrue(try String(contentsOf:files.mesh).contains("ROI-local +Y mm"))
        let volume = try XCTUnwrap(metadata["volume"] as? [String:Any])
        XCTAssertEqual(try XCTUnwrap(volume["value"] as? Double),mesh.signedVolumeML,accuracy:1e-6)
    }
}
