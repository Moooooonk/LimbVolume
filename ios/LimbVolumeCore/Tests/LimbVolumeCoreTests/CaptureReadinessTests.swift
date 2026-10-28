import XCTest
@testable import LimbVolumeCore

final class CaptureReadinessTests: XCTestCase {
    func readyCamera() -> CaptureReadiness {
        var state = CaptureReadiness()
        state.startCamera()
        state.updateTracking(true)
        state.updateBoundaries(2)
        return state
    }

    func assertRestartRequiresFreshPreparation(_ initial: CaptureReadiness,
                                               file: StaticString = #filePath, line: UInt = #line) {
        var state = initial
        XCTAssertTrue(state.canCapture, file: file, line: line)
        state.pause()
        XCTAssertFalse(state.cameraRunning, file: file, line: line)
        XCTAssertFalse(state.trackingReady, file: file, line: line)
        XCTAssertEqual(state.boundaryCount, 0, file: file, line: line)
        XCTAssertFalse(state.canCapture, file: file, line: line)
        // Late events from the old session cannot make the paused camera ready.
        state.updateTracking(true)
        state.updateBoundaries(2)
        XCTAssertFalse(state.canCapture, file: file, line: line)
        XCTAssertFalse(state.trackingReady, file: file, line: line)
        XCTAssertEqual(state.boundaryCount, 0, file: file, line: line)
        state.startCamera()
        XCTAssertFalse(state.canCapture, file: file, line: line)
        XCTAssertFalse(state.trackingReady, file: file, line: line)
        XCTAssertEqual(state.boundaryCount, 0, file: file, line: line)
        state.updateTracking(true)
        state.updateBoundaries(1)
        XCTAssertFalse(state.canCapture, file: file, line: line)
        state.updateBoundaries(2)
        XCTAssertTrue(state.canCapture, file: file, line: line)
    }

    func testNewCameraRequiresTrackingAndBothBoundaries() {
        var state = CaptureReadiness()
        XCTAssertFalse(state.canCapture)
        state.startCamera()
        state.updateBoundaries(2)
        XCTAssertFalse(state.canCapture)
        state.updateTracking(true)
        XCTAssertTrue(state.canCapture)
        state.updateTracking(false)
        XCTAssertFalse(state.canCapture)
    }

    func testPauseAfterResultRequiresCameraRestart() {
        assertRestartRequiresFreshPreparation(readyCamera())
    }

    func testSyntheticReplayPauseRequiresCameraRestart() {
        assertRestartRequiresFreshPreparation(readyCamera())
    }

    func testInterruptionPauseRequiresCameraRestart() {
        assertRestartRequiresFreshPreparation(readyCamera())
    }

    func testInvalidBoundaryCountsCannotStartCapture() {
        for count in [-1, 3] {
            var state = readyCamera()
            state.updateBoundaries(count)
            XCTAssertFalse(state.canCapture)
        }
    }
}
