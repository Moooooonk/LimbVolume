import SwiftUI
import LimbVolumeCore

@MainActor
struct ContentView: View {
    @StateObject private var scanner = DepthScanner()
    @StateObject private var result = ReconstructionModel()
    @State private var objectID = "demo_subject"
    @State private var roiID = "roi_01"
    @State private var bodySite = "leg"
    @State private var side = "left"
    @State private var initialRadius = 45.0
    @State private var showResult = false
    @State private var cameraStarted = false
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment:.leading,spacing:16) {
                    Text("부분 스캔 · 형상 복원").font(.title2.weight(.semibold))
                    Text("수업용 연구 시제품입니다. 합성 형상으로 학습한 모델을 사용하며, 실측 정확도는 별도 검증이 필요합니다.").font(.footnote).foregroundStyle(.secondary)
                    CameraPreview(scanner:scanner).frame(height:300).clipShape(RoundedRectangle(cornerRadius:8))
                        .overlay(alignment:.topLeading) {
                            Text(cameraStarted ? "\(scanner.trackingStatus) · 경계 \(scanner.boundaryCount)/2" : "후면 LiDAR 촬영")
                                .font(.caption).padding(8).background(.thinMaterial).padding(8)
                        }
                    Text(scanner.status).font(.callout)
                    HStack { Text("관측점 \(scanner.pointCount.formatted())개"); Spacer(); if scanner.isCapturing { ProgressView() } }.font(.subheadline)
                    GroupBox("측정 구분") {
                        VStack(spacing:12) {
                            TextField("대상 ID (개인정보 제외)",text:$objectID).textInputAutocapitalization(.never).autocorrectionDisabled()
                            TextField("관심영역 ID",text:$roiID).textInputAutocapitalization(.never).autocorrectionDisabled()
                            Picker("부위",selection:$bodySite) { Text("다리").tag("leg"); Text("팔").tag("arm"); Text("시험 물체").tag("test_object") }.pickerStyle(.segmented)
                            Picker("좌우",selection:$side) { Text("왼쪽").tag("left"); Text("오른쪽").tag("right"); Text("해당 없음").tag("not_applicable") }.pickerStyle(.segmented)
                        }.textFieldStyle(.roundedBorder)
                    }
                    GroupBox("초기 중심축") {
                        VStack(alignment:.leading,spacing:8) {
                            Text("A·B 경계 앞면 중앙을 눌러 주세요. 입력 반지름만큼 표면 뒤로 이동한 위치를 초기 중심으로 사용합니다.").font(.footnote)
                            HStack { Text("반지름 추정 \(Int(initialRadius)) mm"); Slider(value:$initialRadius,in:10...120,step:1) }
                            Text("다방향 관측이 충분하면 중심을 보정합니다. 한쪽 면만 촬영하면 초기 중심 추정에 따라 결과가 달라질 수 있습니다.").font(.caption).foregroundStyle(.secondary)
                        }
                    }.disabled(scanner.boundaryCount > 0)
                    HStack {
                        Button(cameraStarted ? "경계 다시 지정" : "카메라 시작") { scanner.radiusEstimateMM = initialRadius; scanner.startCamera(); cameraStarted = DepthScanner.supportsDepth }.buttonStyle(.bordered)
                        Button("촬영 시작") { scanner.beginCapture() }.buttonStyle(.borderedProminent).disabled(scanner.boundaryCount != 2 || scanner.isCapturing)
                    }
                    Button("촬영 종료 · AI 복원",action:finishScan).buttonStyle(.borderedProminent).disabled(scanner.pointCount < 100 || result.isWorking)
                    Divider()
                    Button("합성 예제로 전체 흐름 확인") { scanner.pause(); result.replaySynthetic(); if result.mesh != nil { showResult = true } }.buttonStyle(.bordered)
                    Text("합성 예제는 LiDAR 없이 재생할 수 있습니다. 촬영 자료와 합성 자료는 내보낸 파일에도 구분됩니다.").font(.caption).foregroundStyle(.secondary)
                }.padding()
            }
            .navigationTitle("LimbVolume").navigationBarTitleDisplayMode(.inline)
            .sheet(isPresented:$showResult) { resultView }
            .alert("확인",isPresented:Binding(get:{ !showResult && (scanner.errorMessage != nil || result.errorMessage != nil) },set:{ if !$0 { scanner.errorMessage = nil; result.errorMessage = nil } })) {
                Button("확인",role:.cancel) { scanner.errorMessage = nil; result.errorMessage = nil }
            } message: { Text(scanner.errorMessage ?? result.errorMessage ?? "") }
            .onDisappear { scanner.pause() }
        }
    }
    private func finishScan() {
        do {
            let captured = try scanner.finishCapture()
            let scan = PartialScan(lengthMM:captured.lengthMM,points:captured.points,objectID:objectID,roiID:roiID,bodySite:bodySite,side:side,dataKind:"measured")
            try result.reconstruct(scan,label:captured.centered ? "LiDAR 촬영 · 중심 보정" : "LiDAR 촬영 · 초기 중심축")
            scanner.pause(); showResult = true
        } catch { result.errorMessage = error.localizedDescription }
    }
    private var resultView: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment:.leading,spacing:14) {
                    Text(result.resultLabel).font(.headline)
                    if let mesh = result.mesh {
                        MeshPreview(mesh:mesh).frame(height:340).clipShape(RoundedRectangle(cornerRadius:8))
                        Text(String(format:"체적 %.1f mL",mesh.signedVolumeML)).font(.title2.weight(.semibold))
                        Text(String(format:"프로파일 관측 비율 %.1f%%",result.coverage*100))
                        Text("관측 비율은 256개 반지름 셀 중 입력이 있는 셀의 비율입니다. 실제 표면 전체 취득률이나 정확도와는 다릅니다.").font(.footnote).foregroundStyle(.secondary)
                        Text("폐곡면 검사 통과 · 모델 \(result.modelVersion)").font(.caption)
                        Text("폐곡면 검사는 메쉬 연결관계와 체적 계산 조건을 확인합니다. 임상 정확도 판정은 별도 검증이 필요합니다.").font(.footnote).foregroundStyle(.secondary)
                        Button("결과 파일 준비") { result.export() }.buttonStyle(.borderedProminent)
                        if !result.exportURLs.isEmpty {
                            ShareLink(items:result.exportURLs) { Label("JSON · OBJ · 스캔 파일 공유",systemImage:"square.and.arrow.up") }
                            Text("웹 화면에서는 측정 JSON과 이름이 같은 OBJ를 선택해 업로드해 주세요. -scan.json은 원시 점 자료입니다.").font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }.padding()
            }.navigationTitle("복원 결과").navigationBarTitleDisplayMode(.inline)
                .toolbar { ToolbarItem(placement:.confirmationAction) { Button("닫기") { showResult = false } } }
                .alert("파일 준비 확인",isPresented:Binding(get:{ result.errorMessage != nil },set:{ if !$0 { result.errorMessage = nil } })) {
                    Button("확인",role:.cancel) { result.errorMessage = nil }
                } message: { Text(result.errorMessage ?? "") }
        }
    }
}
