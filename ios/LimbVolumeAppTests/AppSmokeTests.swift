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
