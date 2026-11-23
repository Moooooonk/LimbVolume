import XCTest
import LimbVolumeCore
@testable import LimbVolume

final class AppSmokeTests: XCTestCase {
    @MainActor
    func testSyntheticReplayCreatesClosedMesh() throws {
        let result = ReconstructionModel()
        result.replaySynthetic()
        XCTAssertNil(result.errorMessage)
        let mesh = try XCTUnwrap(result.mesh)
        try mesh.validateClosed()
        XCTAssertGreaterThan(mesh.signedVolumeML,0)
        XCTAssertEqual(result.scan?.dataKind,"synthetic")
        XCTAssertGreaterThan(result.coverage,0)
        XCTAssertFalse(result.modelVersion.isEmpty)
    }

    @MainActor
    func testExportSyntheticPairForBrowser() throws {
        let files = FileManager.default
        let documents = try XCTUnwrap(files.urls(for: .documentDirectory, in: .userDomainMask).first)
        let browserExports = documents.appendingPathComponent("BrowserIntegration", isDirectory: true)
        if files.fileExists(atPath: browserExports.path) {
            try files.removeItem(at: browserExports)
        }

        let result = ReconstructionModel()
        result.replaySynthetic()
        XCTAssertNil(result.errorMessage)
        let scanA = try XCTUnwrap(result.scan)
        let volumeA = try XCTUnwrap(result.mesh).signedVolumeML
        try stageBrowserExport(result, in: browserExports.appendingPathComponent("a", isDirectory: true))

        let scanBURL = try XCTUnwrap(Bundle(for: AppSmokeTests.self).url(forResource: "partial-b", withExtension: "json"))
        let scanB = try JSONDecoder().decode(PartialScan.self, from: Data(contentsOf: scanBURL))
        XCTAssertEqual(scanA.dataKind, "synthetic")
        XCTAssertEqual(scanB.dataKind, "synthetic")
        XCTAssertEqual(scanA.objectID, scanB.objectID)
        XCTAssertEqual(scanA.roiID, scanB.roiID)
        try result.reconstruct(scanB, label: "합성 예제 B")
        XCTAssertGreaterThan(try XCTUnwrap(result.mesh).signedVolumeML, volumeA)
        try stageBrowserExport(result, in: browserExports.appendingPathComponent("b", isDirectory: true))
    }

    @MainActor
    private func stageBrowserExport(_ result: ReconstructionModel, in directory: URL) throws {
        XCTAssertEqual(result.scan?.dataKind, "synthetic")
        result.export()
        XCTAssertNil(result.errorMessage)
        let mesh = try XCTUnwrap(result.exportURLs.first { $0.pathExtension == "obj" })
        let metadata = try XCTUnwrap(result.exportURLs.first {
            $0.pathExtension == "json" && $0.deletingPathExtension().lastPathComponent == mesh.deletingPathExtension().lastPathComponent
        })
        let files = FileManager.default
        try files.createDirectory(at: directory, withIntermediateDirectories: true)
        for url in [metadata, mesh] {
            try files.copyItem(at: url, to: directory.appendingPathComponent(url.lastPathComponent))
        }
    }

    func testBundledModelMatchesPythonGolden() throws {
        let modelURL = try XCTUnwrap(Bundle.main.url(forResource:"demo-model",withExtension:"json"))
        let goldenURL = try XCTUnwrap(Bundle.main.url(forResource:"golden",withExtension:"json"))
        let model = try JSONMLP.load(data:Data(contentsOf:modelURL))
        let golden = try XCTUnwrap(JSONSerialization.jsonObject(with:Data(contentsOf:goldenURL)) as? [String:Any])
        let observed = try XCTUnwrap(golden["observed_radii_mm"] as? [Double])
        let mask = try XCTUnwrap(golden["mask"] as? [Double])
        let length = try XCTUnwrap(golden["length_mm"] as? Double)
        let expected = try XCTUnwrap(golden["expected_radii_mm"] as? [Double])
        let predicted = try model.predict(ProfileFeatures(observedRadiiMM:observed,mask:mask,lengthMM:length))
        for i in expected.indices { XCTAssertEqual(predicted[i],expected[i],accuracy:0.002) }
    }
}
