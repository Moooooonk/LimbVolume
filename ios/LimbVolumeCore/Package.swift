// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "LimbVolumeCore",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "LimbVolumeCore", targets: ["LimbVolumeCore"])],
    targets: [
        .target(name: "LimbVolumeCore"),
        .testTarget(name: "LimbVolumeCoreTests", dependencies: ["LimbVolumeCore"], resources: [.process("Fixtures")])
    ]
)
