import Foundation

public struct JSONMLP: Decodable, Sendable {
    public struct Layer: Decodable, Sendable {
        public let weights: [[Double]]
        public let bias: [Double]
        public let activation: String
    }
    public let format: String
    public let profiles: Int
    public let angles: Int
    public let radiusScaleMM: Double
    public let lengthScaleMM: Double
    public let minRadiusMM: Double
    public let maxRadiusMM: Double
    public let modelVersion: String
    public let layers: [Layer]
    enum CodingKeys: String, CodingKey {
        case format, profiles, angles, layers
        case radiusScaleMM = "radius_scale_mm", lengthScaleMM = "length_scale_mm"
        case minRadiusMM = "min_radius_mm", maxRadiusMM = "max_radius_mm", modelVersion = "model_version"
    }
    public static func load(data: Data) throws -> Self {
        let model = try JSONDecoder().decode(Self.self, from: data)
        try model.validate(); return model
    }
    public func validate() throws {
        guard format == "limbvolume-mlp-v1", profiles == 16, angles == 16,
              radiusScaleMM == 100, lengthScaleMM == 500,
              minRadiusMM == 5, maxRadiusMM == 150, !modelVersion.isEmpty,
              !layers.isEmpty, layers.count <= 8 else { throw LimbError.invalid("지원하는 모델 형식이 아닙니다.") }
        var width = 513
        for layer in layers {
            guard !layer.weights.isEmpty, layer.weights.count <= 2048,
                  layer.weights.count == layer.bias.count,
                  layer.weights.allSatisfy({ $0.count == width && $0.allSatisfy(\.isFinite) }),
                  layer.bias.allSatisfy(\.isFinite), ["relu", "linear"].contains(layer.activation) else {
                throw LimbError.invalid("모델 가중치 크기 또는 값이 올바르지 않습니다.")
            }
            width = layer.bias.count
        }
        guard width == 256, layers.last?.activation == "linear" else { throw LimbError.invalid("모델 출력은 선형 256차원이어야 합니다.") }
    }
    public func predict(_ input: ProfileFeatures) throws -> [Double] {
        try validate()
        var values = input.features
        for layer in layers {
            values = zip(layer.weights, layer.bias).map { pair in
                let value = zip(pair.0, values).reduce(pair.1) { $0 + $1.0*$1.1 }
                return layer.activation == "relu" ? max(0,value) : value
            }
            guard values.allSatisfy(\.isFinite) else { throw LimbError.invalid("모델 계산 중 유효하지 않은 값이 발생했습니다.") }
        }
        return values.indices.map { i in
            input.mask[i] == 1 ? input.observedRadiiMM[i] : min(maxRadiusMM, max(minRadiusMM, values[i]*radiusScaleMM))
        }
    }
}
