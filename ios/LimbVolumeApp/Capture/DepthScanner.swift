import ARKit
import SceneKit
import SwiftUI
import LimbVolumeCore

@MainActor
final class DepthScanner: NSObject, ObservableObject, ARSessionDelegate {
    @Published var status = "합성 예제로 흐름을 확인하거나 LiDAR 촬영을 시작해 주세요."
    @Published var pointCount = 0
    @Published var isCapturing = false
    @Published private(set) var readiness = CaptureReadiness()
    var boundaryCount: Int { readiness.boundaryCount }
    var trackingReady: Bool { readiness.trackingReady }
    var cameraRunning: Bool { readiness.cameraRunning }
    var canBeginCapture: Bool { readiness.canCapture && roi != nil && !isCapturing }
    @Published var trackingStatus = "카메라 대기"
    @Published var errorMessage: String?
    var radiusEstimateMM = 45.0
    private(set) var localPoints: [Point3] = []
    private(set) var roi: ROIFrame?
    private weak var view: ARSCNView?
    private var anchors: [Point3] = []
    private var occupied: Set<String> = []
    private var lastSample = -Double.infinity

    static var supportsDepth: Bool { ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth) }

    func attach(_ view: ARSCNView) {
        self.view = view
        view.session.delegate = self
        view.session.delegateQueue = .main
        view.automaticallyUpdatesLighting = true
    }
    func startCamera() {
        guard Self.supportsDepth else {
            errorMessage = "후면 LiDAR를 지원하는 iPhone 또는 iPad가 필요합니다. 이 기기에서는 합성 예제를 사용해 주세요."
            return
        }
        guard let view else { errorMessage = "카메라 화면을 준비한 뒤 다시 눌러 주세요."; return }
        let configuration = ARWorldTrackingConfiguration()
        configuration.frameSemantics = [.sceneDepth]
        configuration.planeDetection = [.horizontal, .vertical]
        view.session.run(configuration, options: [.resetTracking, .removeExistingAnchors])
        readiness.startCamera()
        resetSelection()
        errorMessage = nil
        trackingStatus = "추적 안정화 중"
        status = "대상을 고정한 뒤 A·B 경계의 앞면 중앙을 차례로 눌러 주세요."
    }
    func pause() {
        readiness.pause()
        view?.session.pause()
        resetSelection()
        trackingStatus = "카메라 일시정지"
        status = "카메라 시작을 누른 뒤 A·B 경계를 다시 지정해 주세요."
    }
    func resetSelection() {
        anchors = []; roi = nil; localPoints = []; occupied = []
        readiness.updateBoundaries(0); pointCount = 0; isCapturing = false
        view?.scene.rootNode.childNodes.filter { $0.name == "boundary" }.forEach { $0.removeFromParentNode() }
    }
    func selectBoundary(at screenPoint: CGPoint) {
        guard cameraRunning, anchors.count < 2, let view, let frame = view.session.currentFrame, trackingReady else {
            if !trackingReady { errorMessage = "카메라 추적이 안정된 뒤 경계를 지정해 주세요." }
            return
        }
        let orientation = view.window?.windowScene?.interfaceOrientation ?? .portrait
        var world: SIMD3<Float>?
        // Prefer measured depth for curved surfaces. Plane raycast is a fallback only.
        world = worldPoint(screen: screenPoint, frame: frame, size: view.bounds.size, orientation: orientation)
        if world == nil, let query = view.raycastQuery(from: screenPoint, allowing: .estimatedPlane, alignment: .any),
           let hit = view.session.raycast(query).first {
            world = SIMD3(hit.worldTransform.columns.3.x, hit.worldTransform.columns.3.y, hit.worldTransform.columns.3.z)
        }
        guard let surface = world else { errorMessage = "깊이가 잡히지 않았습니다. 거리를 조절하고 다시 눌러 주세요."; return }
        let camera = SIMD3(frame.camera.transform.columns.3.x, frame.camera.transform.columns.3.y, frame.camera.transform.columns.3.z)
        let ray = simd_normalize(surface-camera)
        // A tap identifies the visible surface, not the hidden axis. The operator's radius estimate
        // moves the provisional endpoint behind the surface; a broad sweep can refine its centre.
        let center = surface + ray * Float(radiusEstimateMM/1000)
        let p = Point3(Double(center.x),Double(center.y),Double(center.z))
        anchors.append(p); readiness.updateBoundaries(anchors.count)
        let sphere = SCNSphere(radius: 0.008)
        sphere.firstMaterial?.diffuse.contents = anchors.count == 1 ? UIColor.systemBlue : UIColor.systemGreen
        let node = SCNNode(geometry:sphere); node.name = "boundary"; node.simdPosition = surface
        view.scene.rootNode.addChildNode(node)
        if anchors.count == 2 {
            do {
                let cameraX = frame.camera.transform.columns.0
                roi = try ROIFrame(lower: anchors[0], upper: anchors[1], referenceX:Point3(Double(cameraX.x),Double(cameraX.y),Double(cameraX.z)))
                status = String(format:"관심영역 %.0f mm. 대상을 고정하고 주변으로 이동하며 촬영해 주세요.",roi!.lengthMM)
            } catch { errorMessage = error.localizedDescription; resetSelection() }
        } else { status = "B 경계의 앞면 중앙을 눌러 주세요." }
    }
    func beginCapture() {
        guard canBeginCapture else { errorMessage = "카메라를 시작하고 추적이 안정된 뒤 A·B 경계를 지정해 주세요."; return }
        localPoints = []; occupied = []; pointCount = 0; lastSample = -Double.infinity
        isCapturing = true; status = "촬영 중 · 대상은 움직이지 않고 카메라를 천천히 이동해 주세요."
    }
    func finishCapture() throws -> (points:[Point3], lengthMM:Double, centered:Bool) {
        isCapturing = false
        guard let roi, localPoints.count >= 100 else { throw LimbError.invalid("촬영점이 부족합니다. 최소 100개 이상의 점을 확보해 주세요.") }
        let result = ProfileEncoder.recentered(points:localPoints)
        status = result.corrected ? "촬영 완료 · 중심 보정 적용" : "촬영 완료 · 초기 중심축 사용"
        return (result.points,roi.lengthMM,result.corrected)
    }
    nonisolated func session(_ session: ARSession, didUpdate frame: ARFrame) {
        Task { @MainActor [weak self] in self?.consume(frame) }
    }
    nonisolated func session(_ session: ARSession, didFailWithError error: Error) {
        Task { @MainActor [weak self] in
            self?.pause()
            self?.errorMessage = error.localizedDescription
        }
    }
    nonisolated func sessionWasInterrupted(_ session: ARSession) {
        Task { @MainActor [weak self] in
            self?.pause()
            self?.status = "촬영이 중단되었습니다. 카메라를 다시 시작해 주세요."
        }
    }
    private func consume(_ frame: ARFrame) {
        // Queued delegate frames must not restore capture readiness after a pause.
        guard cameraRunning else { return }
        if case .normal = frame.camera.trackingState { readiness.updateTracking(true); trackingStatus = "추적 정상" }
        else { readiness.updateTracking(false); trackingStatus = "추적 안정화 중" }
        guard isCapturing, trackingReady, let roi, frame.timestamp-lastSample >= 0.12,
              let depth = frame.sceneDepth else { return }
        lastSample = frame.timestamp
        let map = depth.depthMap, confidence = depth.confidenceMap
        CVPixelBufferLockBaseAddress(map,.readOnly)
        if let confidence { CVPixelBufferLockBaseAddress(confidence,.readOnly) }
        defer {
            CVPixelBufferUnlockBaseAddress(map,.readOnly)
            if let confidence { CVPixelBufferUnlockBaseAddress(confidence,.readOnly) }
        }
        guard let base = CVPixelBufferGetBaseAddress(map) else { return }
        let width = CVPixelBufferGetWidth(map), height = CVPixelBufferGetHeight(map)
        let stride = CVPixelBufferGetBytesPerRow(map)/MemoryLayout<Float32>.stride
        let buffer = base.assumingMemoryBound(to:Float32.self)
        let confidenceBase = confidence.flatMap(CVPixelBufferGetBaseAddress)?.assumingMemoryBound(to:UInt8.self)
        let confidenceStride = confidence.map(CVPixelBufferGetBytesPerRow) ?? 0
        let intrinsics = scaledIntrinsics(frame:frame, width:width,height:height)
        for row in Swift.stride(from:0,to:height,by:4) {
            for col in Swift.stride(from:0,to:width,by:4) {
                if let confidenceBase, confidenceBase[row*confidenceStride+col] < 1 { continue }
                let d = buffer[row*stride+col]
                guard d.isFinite, d >= 0.15, d <= 1.5 else { continue }
                let world = unproject(x:col,y:row,depth:d,intrinsics:intrinsics,transform:frame.camera.transform)
                let p = roi.localMM(Point3(Double(world.x),Double(world.y),Double(world.z)))
                guard p.y >= 0, p.y <= roi.lengthMM, hypot(p.x,p.z) >= 5, hypot(p.x,p.z) <= 150 else { continue }
                let key = "\(Int(floor(p.x/2.5))),\(Int(floor(p.y/2.5))),\(Int(floor(p.z/2.5)))"
                if occupied.insert(key).inserted { localPoints.append(p) }
                if localPoints.count >= 80_000 { isCapturing = false; status = "80,000개 점 확보 · 복원을 눌러 주세요."; break }
            }
            if !isCapturing { break }
        }
        pointCount = localPoints.count
    }
    private func scaledIntrinsics(frame:ARFrame,width:Int,height:Int) -> (fx:Float,fy:Float,cx:Float,cy:Float) {
        let k = frame.camera.intrinsics
        let sx = Float(width)/Float(CVPixelBufferGetWidth(frame.capturedImage))
        let sy = Float(height)/Float(CVPixelBufferGetHeight(frame.capturedImage))
        return (k.columns.0.x*sx,k.columns.1.y*sy,k.columns.2.x*sx,k.columns.2.y*sy)
    }
    private func unproject(x:Int,y:Int,depth:Float,intrinsics:(fx:Float,fy:Float,cx:Float,cy:Float),transform:simd_float4x4) -> SIMD3<Float> {
        // Image +Y is down, ARKit camera +Y is up and forward is -Z.
        let camera = SIMD4<Float>((Float(x)-intrinsics.cx)*depth/intrinsics.fx,
                                  -(Float(y)-intrinsics.cy)*depth/intrinsics.fy,-depth,1)
        let world = transform*camera
        return SIMD3(world.x,world.y,world.z)
    }
    private func worldPoint(screen:CGPoint,frame:ARFrame,size:CGSize,orientation:UIInterfaceOrientation) -> SIMD3<Float>? {
        guard size.width > 0, size.height > 0, let depth = frame.sceneDepth else { return nil }
        let normalized = CGPoint(x:screen.x/size.width,y:screen.y/size.height)
        let imagePoint = normalized.applying(frame.displayTransform(for:orientation,viewportSize:size).inverted())
        guard imagePoint.x >= 0, imagePoint.x < 1, imagePoint.y >= 0, imagePoint.y < 1 else { return nil }
        let map = depth.depthMap, width = CVPixelBufferGetWidth(map), height = CVPixelBufferGetHeight(map)
        let x = min(width-1,Int(imagePoint.x*Double(width))), y = min(height-1,Int(imagePoint.y*Double(height)))
        CVPixelBufferLockBaseAddress(map,.readOnly)
        defer { CVPixelBufferUnlockBaseAddress(map,.readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(map) else { return nil }
        let d = base.assumingMemoryBound(to:Float32.self)[y*CVPixelBufferGetBytesPerRow(map)/4+x]
        guard d.isFinite, d >= 0.15, d <= 1.5 else { return nil }
        return unproject(x:x,y:y,depth:d,intrinsics:scaledIntrinsics(frame:frame,width:width,height:height),transform:frame.camera.transform)
    }
}

@MainActor
struct CameraPreview: UIViewRepresentable {
    @ObservedObject var scanner: DepthScanner
    func makeCoordinator() -> Coordinator { Coordinator(scanner:scanner) }
    func makeUIView(context:Context) -> ARSCNView {
        let view = ARSCNView(frame:.zero); view.scene = SCNScene(); scanner.attach(view)
        view.addGestureRecognizer(UITapGestureRecognizer(target:context.coordinator,action:#selector(Coordinator.tap(_:))))
        return view
    }
    func updateUIView(_ uiView:ARSCNView,context:Context) {}
    @MainActor final class Coordinator: NSObject {
        let scanner: DepthScanner
        init(scanner:DepthScanner) { self.scanner = scanner }
        @objc func tap(_ recognizer:UITapGestureRecognizer) {
            scanner.selectBoundary(at:recognizer.location(in:recognizer.view))
        }
    }
}
