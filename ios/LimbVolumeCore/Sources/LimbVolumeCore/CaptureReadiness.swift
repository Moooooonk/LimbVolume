/// Capturing after a pause requires a running camera, fresh tracking and two new boundaries.
public struct CaptureReadiness: Equatable, Sendable {
    public private(set) var cameraRunning = false
    public private(set) var trackingReady = false
    public private(set) var boundaryCount = 0
    public var canCapture: Bool { cameraRunning && trackingReady && boundaryCount == 2 }

    public init() {}

    public mutating func startCamera() {
        cameraRunning = true
        trackingReady = false
        boundaryCount = 0
    }

    public mutating func pause() {
        cameraRunning = false
        trackingReady = false
        boundaryCount = 0
    }

    public mutating func updateTracking(_ ready: Bool) {
        trackingReady = cameraRunning && ready
    }

    public mutating func updateBoundaries(_ count: Int) {
        boundaryCount = cameraRunning && (0...2).contains(count) ? count : 0
    }
}
