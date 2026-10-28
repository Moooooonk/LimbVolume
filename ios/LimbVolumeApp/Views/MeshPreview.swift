import SceneKit
import SwiftUI
import LimbVolumeCore

struct MeshPreview: UIViewRepresentable {
    let mesh: ClosedMesh
    func makeUIView(context:Context) -> SCNView {
        let view = SCNView(); view.backgroundColor = .secondarySystemBackground
        view.allowsCameraControl = true; view.autoenablesDefaultLighting = true
        setScene(view); return view
    }
    func updateUIView(_ view:SCNView,context:Context) { setScene(view) }
    private func setScene(_ view:SCNView) {
        let scene = SCNScene()
        let vertices = mesh.vertices.map { SCNVector3(Float($0.x),Float($0.y),Float($0.z)) }
        var normals = Array(repeating:Point3(0,0,0),count:vertices.count)
        for f in mesh.faces {
            let normal = (mesh.vertices[f.b]-mesh.vertices[f.a]).cross(mesh.vertices[f.c]-mesh.vertices[f.a])
            for i in [f.a,f.b,f.c] { normals[i] = normals[i]+normal }
        }
        let source = SCNGeometrySource(vertices:vertices)
        let normalSource = SCNGeometrySource(normals:normals.map { p in
            let n = (try? p.normalized()) ?? Point3(0,1,0)
            return SCNVector3(Float(n.x),Float(n.y),Float(n.z))
        })
        let indices: [Int32] = mesh.faces.flatMap { [Int32($0.a),Int32($0.b),Int32($0.c)] }
        let data = indices.withUnsafeBytes { Data($0) }
        let element = SCNGeometryElement(data:data,primitiveType:.triangles,primitiveCount:mesh.faces.count,bytesPerIndex:MemoryLayout<Int32>.size)
        let geometry = SCNGeometry(sources:[source,normalSource],elements:[element])
        let material = SCNMaterial(); material.diffuse.contents = UIColor.systemTeal; material.lightingModel = .blinn
        geometry.materials = [material]
        let node = SCNNode(geometry:geometry); scene.rootNode.addChildNode(node)
        let height = mesh.vertices.map(\.y).max() ?? 300
        let radius = mesh.vertices.map { hypot($0.x,$0.z) }.max() ?? 50
        let camera = SCNNode(); camera.camera = SCNCamera()
        camera.camera?.zNear = 1; camera.camera?.zFar = max(5000,height*20)
        camera.position = SCNVector3(Float(radius*2),Float(height/2),Float(max(height*1.7,radius*5)))
        camera.look(at:SCNVector3(0,Float(height/2),0)); scene.rootNode.addChildNode(camera)
        view.scene = scene; view.pointOfView = camera
    }
}
