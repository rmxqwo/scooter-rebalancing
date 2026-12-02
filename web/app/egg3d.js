// Easter egg: a plain low-poly yellow ball with two black eyes and a smile.
// Own simple shapes only: no textures, no third-party artwork.

import * as THREE from "../vendor/three/three.module.min.js";

const RADIUS = 12;

/** Yellow ball, black eyes and smile on its +z side. Sits on the ground (y = 0 at the bottom). */
export function makeEgg() {
  const egg = new THREE.Group();
  egg.name = "egg";
  const yellow = new THREE.MeshStandardMaterial({ color: "#FFD93B", flatShading: true, roughness: 0.8 });
  const black = new THREE.MeshStandardMaterial({ color: "#111111", flatShading: true, roughness: 0.6 });
  const ball = new THREE.Mesh(new THREE.SphereGeometry(RADIUS, 12, 9), yellow);
  ball.position.y = RADIUS;
  egg.add(ball);
  for (const side of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(RADIUS * 0.12, 6, 5), black);
    eye.position.set(side * RADIUS * 0.34, RADIUS * 1.3, RADIUS * 0.9);
    eye.scale.y = 1.5;
    egg.add(eye);
  }
  const smile = new THREE.Mesh(new THREE.TorusGeometry(RADIUS * 0.4, RADIUS * 0.05, 5, 10, Math.PI), black);
  smile.rotation.z = Math.PI;                         // arc opens upwards: a smile
  smile.position.set(0, RADIUS * 1.08, RADIUS * 0.93);
  egg.add(smile);
  egg.userData.radius = RADIUS;
  return egg;
}

/**
 * Stand the egg just outside the nodes' bounding box (front-left corner, towards the default
 * camera) and turn its face to the centre. `bounds` = {minX, maxX, minZ, maxZ} in scene units.
 */
export function placeEgg(egg, bounds) {
  const margin = RADIUS * 4;
  const x = bounds.minX - margin;
  const z = bounds.maxZ + margin;
  egg.position.set(x, 0, z);
  const cx = (bounds.minX + bounds.maxX) / 2;
  const cz = (bounds.minZ + bounds.maxZ) / 2;
  egg.rotation.y = Math.atan2(cx - x, cz - z);
  return egg;
}
