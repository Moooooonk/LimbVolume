import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';

export class MeshViewer {
  constructor(host) {
    this.host = host;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0xf5f7f8);
    this.camera = new THREE.PerspectiveCamera(38, 1, .1, 100000);
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.domElement.setAttribute('aria-label', '복원 메쉬: 드래그하여 회전하고 휠로 확대');
    this.renderer.domElement.setAttribute('role', 'img');
    host.appendChild(this.renderer.domElement);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x667886, 2.2));
    const key = new THREE.DirectionalLight(0xffffff, 2.5);
    key.position.set(1, 2, 3); this.scene.add(key);
    this.content = new THREE.Group(); this.scene.add(this.content);
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(host); this.resize();
    this.renderer.setAnimationLoop(() => { this.controls.update(); this.renderer.render(this.scene, this.camera); });
    this.renderer.domElement.addEventListener('webglcontextlost', event => { event.preventDefault(); host.dispatchEvent(new CustomEvent('viewererror', { detail: '3D 화면 연결이 끊겼습니다. 페이지를 새로고침해 주세요.' })); });
  }
  resize() {
    const width = Math.max(this.host.clientWidth, 1), height = Math.max(this.host.clientHeight, 1);
    this.renderer.setSize(width, height); this.camera.aspect = width / height; this.camera.updateProjectionMatrix();
  }
  clear() {
    for (const item of [...this.content.children]) { this.content.remove(item); item.traverse(node => { node.geometry?.dispose(); if (Array.isArray(node.material)) node.material.forEach(value => value.dispose()); else node.material?.dispose(); }); }
  }
  show(text, record) {
    const object = new OBJLoader().parse(text);
    let meshes = 0;
    object.traverse(node => {
      if (node.isMesh) {
        meshes++;
        if (Array.isArray(node.material)) node.material.forEach(value => value.dispose()); else node.material?.dispose();
        node.geometry.computeVertexNormals();
        node.material = new THREE.MeshStandardMaterial({ color: 0xa6b6bf, roughness: .8, metalness: .02, side: THREE.DoubleSide });
      }
    });
    const box = new THREE.Box3().setFromObject(object);
    if (!meshes || box.isEmpty()) throw new Error('OBJ에서 표시할 면을 찾지 못했습니다.');
    const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
    if (![...size, ...center].every(Number.isFinite)) throw new Error('메쉬 좌표를 확인해 주세요.');
    this.clear(); this.content.add(object);
    const span = Math.max(size.x, size.z, 1) * 1.18;
    for (const [height, color] of [[record.roi.lower_mm, 0x3b9698], [record.roi.upper_mm, 0xc88a3c]]) {
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(span, span), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: .19, side: THREE.DoubleSide, depthWrite: false }));
      plane.rotation.x = -Math.PI / 2; plane.position.set(center.x, height, center.z);
      const outline = new THREE.LineSegments(new THREE.EdgesGeometry(plane.geometry), new THREE.LineBasicMaterial({ color }));
      plane.add(outline); this.content.add(plane);
    }
    this.box = new THREE.Box3().setFromObject(this.content); this.fit();
  }
  fit() {
    if (!this.box) return;
    const size = this.box.getSize(new THREE.Vector3()), center = this.box.getCenter(new THREE.Vector3());
    // Fit the bounding sphere in both horizontal and vertical fields of view.
    const radius = Math.max(size.length() / 2, 1), halfVertical = THREE.MathUtils.degToRad(this.camera.fov / 2);
    const halfHorizontal = Math.atan(Math.tan(halfVertical) * this.camera.aspect);
    const distance = radius / Math.sin(Math.min(halfVertical, halfHorizontal)) * 1.12;
    this.camera.position.copy(center).add(new THREE.Vector3(1, .65, 1.4).normalize().multiplyScalar(distance));
    this.camera.near = Math.max(distance / 1000, .01); this.camera.far = Math.max(distance * 100, 1000); this.camera.updateProjectionMatrix();
    this.controls.target.copy(center); this.controls.minDistance = radius * .15; this.controls.maxDistance = distance * 8; this.controls.update();
  }
  dispose() { this.resizeObserver.disconnect(); this.renderer.setAnimationLoop(null); this.clear(); this.controls.dispose(); this.renderer.dispose(); this.renderer.domElement.remove(); }
}
