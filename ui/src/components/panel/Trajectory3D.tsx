import { useEffect, useRef } from 'react';
import * as THREE from 'three';

/**
 * 3D trajectory view for a shot, rendered with three.js.
 * Points come from the ballistics simulator: [[t, x, y, z], ...] in yards.
 */
export function Trajectory3D({ points }: { points: [number, number, number, number][] }) {
  const mountRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount || points.length < 2) return;

    const width = mount.clientWidth || 320;
    const height = 200;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b1020);
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 2000);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    mount.appendChild(renderer.domElement);

    const pts = points.map(([, x, y, z]) => new THREE.Vector3(x, z, -y)); // y lateral -> -z depth
    const curve = new THREE.CatmullRomCurve3(pts);
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(curve.getPoints(200)),
      new THREE.LineBasicMaterial({ color: 0x00d26a })
    );
    scene.add(line);

    // ground grid
    const grid = new THREE.GridHelper(400, 20, 0x1d2b45, 0x1d2b45);
    scene.add(grid);

    const maxX = Math.max(...pts.map((p) => p.x), 1);
    camera.position.set(maxX * 0.4, maxX * 0.45, maxX * 0.9);
    camera.lookAt(maxX * 0.5, 0, 0);

    renderer.render(scene, camera);
    return () => {
      renderer.dispose();
      mount.removeChild(renderer.domElement);
    };
  }, [points]);

  return <div ref={mountRef} className="trajectory-3d" style={{ width: '100%', height: 200 }} />;
}
