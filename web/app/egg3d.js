// Easter egg: a smooth glossy yellow smiley ball with tall black eyes, a wide crescent smile
// and two cheek marks. Own geometry only: no textures, no third-party artwork.

import * as THREE from "../vendor/three/three.module.min.js";

const RADIUS = 12;
const SURFACE = 1.01;                    // face parts sit this far out, in sphere radii
const OVERVIEW_OFFSET = [0, 551, 551];   // default overview camera relative to the city centre

/** Lift a 2D face point (u, v in sphere radii, +z towards the viewer) onto the sphere surface. */
function onSphere(u, v, k = SURFACE) {
  const w = Math.sqrt(Math.max(1 - u * u - v * v, 1e-4));
  const len = Math.hypot(u, v, w);
  return [(u / len) * RADIUS * k, (v / len) * RADIUS * k, (w / len) * RADIUS * k];
}

/** Build a BufferGeometry from 2D points and triangles; every vertex is projected onto the sphere. */
function surfaceGeometry(points, indices) {
  const pos = [];
  const nor = [];
  for (const [u, v] of points) {
    const p = onSphere(u, v);
    pos.push(...p);
    nor.push(p[0] / (RADIUS * SURFACE), p[1] / (RADIUS * SURFACE), p[2] / (RADIUS * SURFACE));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  g.setIndex(indices);
  return g;
}

/** Filled oval on the sphere: centre (cu, cv), semi-axes a (across) and b (up), tilted by `tilt`. */
function ovalGeometry(cu, cv, a, b, tilt = 0, segments = 28) {
  const pts = [[cu, cv]];
  const idx = [];
  const c = Math.cos(tilt), s = Math.sin(tilt);
  for (let i = 0; i < segments; i += 1) {
    const t = (i / segments) * Math.PI * 2;
    const x = a * Math.cos(t), y = b * Math.sin(t);
    pts.push([cu + x * c - y * s, cv + x * s + y * c]);
    idx.push(0, 1 + i, 1 + ((i + 1) % segments));
  }
  return surfaceGeometry(pts, idx);
}

/** Crescent smile: centre line is a parabola, thickness is largest in the middle and thin at the ends. */
function smileGeometry(segments = 32) {
  const half = 0.7, ends = -0.1, bottom = -0.6, maxThick = 0.13, endThick = 0.012;
  const pts = [];
  const idx = [];
  for (let i = 0; i <= segments; i += 1) {
    const x = -half + (2 * half * i) / segments;
    const q = (x / half) ** 2;
    const y = bottom + (ends - bottom) * q;
    const th = endThick + (maxThick - endThick) * (1 - q);
    pts.push([x, y + th / 2], [x, y - th / 2]);
    if (i < segments) {
      const a = 2 * i;
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
    }
  }
  return surfaceGeometry(pts, idx);
}

/**
 * Smiley ball. Group origin is on the ground under the ball; `userData.head` is the ball
 * pivot (at the ball centre) that carries the ball and its face and is turned by placeEgg.
 */
export function makeEgg() {
  const egg = new THREE.Group();
  egg.name = "egg";
  const head = new THREE.Group();
  head.name = "egg-head";
  head.position.y = RADIUS;
  egg.add(head);
  const yellow = new THREE.MeshStandardMaterial({ color: "#F7EC13", roughness: 0.3, metalness: 0 });
  const black = new THREE.MeshStandardMaterial({
    color: "#0a0a0a", roughness: 0.35, side: THREE.DoubleSide,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
  });
  const shine = new THREE.MeshBasicMaterial({
    color: "#FFFBB5", transparent: true, opacity: 0.5, side: THREE.DoubleSide,
    depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
  });
  head.add(new THREE.Mesh(new THREE.SphereGeometry(RADIUS, 48, 32), yellow));
  for (const side of [-1, 1]) {
    const eye = new THREE.Mesh(ovalGeometry(side * 0.13, 0.2, 0.065, 0.14, 0), black);
    eye.name = "egg-eye";
    head.add(eye);
    const cheek = new THREE.Mesh(ovalGeometry(side * 0.745, -0.085, 0.06, 0.028, side * 0.55), black);
    cheek.name = "egg-cheek";
    head.add(cheek);
  }
  const smile = new THREE.Mesh(smileGeometry(), black);
  smile.name = "egg-smile";
  head.add(smile);
  const glint = new THREE.Mesh(ovalGeometry(0.5, 0.5, 0.17, 0.09, 0.75), shine);
  glint.name = "egg-glint";
  head.add(glint);
  egg.userData.radius = RADIUS;
  egg.userData.head = head;
  return egg;
}

/**
 * Stand the egg behind the city (far side from the default camera, which looks towards -z),
 * centred on x, 7 % of the larger city side in radius, 9 % behind, and turn its face to the overview camera
 * (city centre + (0, 551, 551)). `bounds` = {minX, maxX, minZ, maxZ} in scene units.
 */
export function placeEgg(egg, bounds) {
  const side = Math.max(bounds.maxX - bounds.minX, bounds.maxZ - bounds.minZ);
  const radius = side > 0 ? side * 0.07 : RADIUS;
  const margin = side * 0.09;
  egg.scale.setScalar(radius / RADIUS);
  egg.userData.radius = radius;
  const cx = (bounds.minX + bounds.maxX) / 2;
  const cz = (bounds.minZ + bounds.maxZ) / 2;
  const x = cx;
  const z = bounds.minZ - margin;
  egg.position.set(x, 0, z);
  const toCam = new THREE.Vector3(cx + OVERVIEW_OFFSET[0] - x, OVERVIEW_OFFSET[1] - radius, cz + OVERVIEW_OFFSET[2] - z);
  const head = egg.userData.head || egg;
  head.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), toCam.normalize());
  return egg;
}
