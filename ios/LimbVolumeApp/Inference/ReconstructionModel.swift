import Foundation
import SwiftUI
import LimbVolumeCore

@MainActor
final class ReconstructionModel: ObservableObject {
    @Published var mesh: ClosedMesh?
    @Published var scan: PartialScan?
    @Published var coverage = 0.0
    @Published var resultLabel = ""
    @Published var modelVersion = ""
    @Published var exportURLs: [URL] = []
    @Published var errorMessage: String?
    @Published var isWorking = false
    private var model: JSONMLP?
    private func loadModel() throws -> JSONMLP {
        if let model { return model }
        guard let url = Bundle.main.url(forResource:"demo-model",withExtension:"json") else {
            throw LimbError.invalid("합성 학습 모델이 포함되지 않았습니다. docs/ios-setup.md의 리소스 준비 절차를 실행해 주세요.")
        }
        let loaded = try JSONMLP.load(data:Data(contentsOf:url)); model = loaded; return loaded
    }
    func replaySynthetic() {
        errorMessage = nil; mesh = nil; scan = nil; exportURLs = []
        do {
            guard let url = Bundle.main.url(forResource:"partial-a",withExtension:"json") else { throw LimbError.invalid("합성 스캔 예제 파일이 없습니다. 리소스 준비 절차를 확인해 주세요.") }
            let sample = try JSONDecoder().decode(PartialScan.self,from:Data(contentsOf:url))
            guard sample.dataKind == "synthetic" else { throw LimbError.invalid("예제 재생은 합성 자료만 지원합니다.") }
            try reconstruct(sample,label:"합성 예제 재생")
        } catch { errorMessage = error.localizedDescription }
    }
    func reconstruct(_ scan:PartialScan,label:String) throws {
        errorMessage = nil; isWorking = true; defer { isWorking = false }
        let model = try loadModel()
        let features = try ProfileEncoder.encode(points:scan.validatedPoints(),lengthMM:scan.lengthMM)
        let radii = try model.predict(features)
        let reconstructed = try ClosedMesh(radiiMM:radii,lengthMM:scan.lengthMM)
        self.scan = scan; mesh = reconstructed; coverage = features.coverage
        modelVersion = model.modelVersion; resultLabel = label; exportURLs = []
    }
    func export() {
        guard let scan, let mesh else { return }
        do {
            let folder = FileManager.default.urls(for:.documentDirectory,in:.userDomainMask)[0].appendingPathComponent("Exports",isDirectory:true)
            exportURLs = try MeasurementExporter.write(scan:scan,mesh:mesh,modelVersion:modelVersion,directory:folder).urls
        } catch { errorMessage = error.localizedDescription }
    }
}
