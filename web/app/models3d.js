// glTF model library for the browser 3D view (task 063).
// Reads web/models/index.json (written by scripts/export_web_models.py), loads every
// .glb once and hands out clones / InstancedMeshes. Same models as the Blender video.
// Units: 1 three.js unit = 10 m, y up. Truck forward is -z (cab at the front), the
// `cargo` empty marks where the scooter stack sits.

import * as THREE from "../vendor/three/three.module.min.js";
import { GLTFLoader } from "../vendor/three/GLTFLoader.js";
import { mergeGeometries } from "../vendor/three/BufferGeometryUtils.js";

/** Material of the truck that is recoloured to the van colour. */
export const TRUCK_BODY_MATERIAL = "truck_body";

function parseGlb(loader, buffer, baseUrl) {
  return new Promise((resolve, reject) => loader.parse(buffer, baseUrl, resolve, reject));
}

/** Normalise a geometry to non-indexed position+normal so any two can be merged. */
function plainGeometry(geometry) {
  const flat = geometry.index ? geometry.toNonIndexed() : geometry.clone();
  for (const name of Object.keys(flat.attributes)) {
    if (name !== "position" && name !== "normal") flat.deleteAttribute(name);
  }
  if (!flat.attributes.normal) flat.computeVertexNormals();
  return flat;
}

/** One merged geometry per material, baked into the model's root space. */
function bakeParts(scene) {
  scene.updateMatrixWorld(true);
  const byMaterial = new Map();
  scene.traverse((object) => {
    if (!object.isMesh) return;
    const material = Array.isArray(object.material) ? object.material[0] : object.material;
    const geometry = plainGeometry(object.geometry);
    geometry.applyMatrix4(object.matrixWorld);
    if (!byMaterial.has(material.name)) byMaterial.set(material.name, { material, geometries: [] });
    byMaterial.get(material.name).geometries.push(geometry);
  });
  const parts = [];
  for (const [name, entry] of byMaterial) {
    const geometry = entry.geometries.length === 1
      ? entry.geometries[0] : mergeGeometries(entry.geometries, false);
    if (!geometry) throw new Error(`cannot merge geometry of material ${name}`);
    geometry.computeBoundingBox();
    geometry.computeBoundingSphere();
    geometry.userData.shared = true;               // never disposed with a city
    entry.material.flatShading = true;
    entry.material.userData.shared = true;
    entry.material.needsUpdate = true;
    parts.push({ name, material: entry.material, geometry });
  }
  return parts;
}

function bakeEmpties(scene, manifestEmpties) {
  const empties = {};
  scene.updateMatrixWorld(true);
  scene.traverse((object) => {
    if (!object.isMesh && object.name in (manifestEmpties || {})) {
      empties[object.name] = new THREE.Vector3().setFromMatrixPosition(object.matrixWorld);
    }
  });
  return empties;
}

/** Recolour one material of an instance (the material is cloned, the shared one stays). */
export function recolor(object, materialName, color) {
  object.traverse((child) => {
    if (!child.isMesh || child.material.name !== materialName) return;
    if (child.material.userData.shared) {
      child.material = child.material.clone();
      child.material.userData.shared = false;
    }
    child.material.color.set(color);
  });
  return object;
}

/** Number of visible instances of an instanced group (see Library.instancedMesh). */
export function setInstanceCount(group, count) {
  for (const mesh of group.children) mesh.count = Math.max(0, Math.min(mesh.instanceMatrix.count, count));
}

/** Same matrix on every material primitive of an instanced group. */
export function setInstanceMatrix(group, index, matrix) {
  for (const mesh of group.children) mesh.setMatrixAt(index, matrix);
}

export function commitInstances(group) {
  for (const mesh of group.children) mesh.instanceMatrix.needsUpdate = true;
}

export class Library {
  constructor(manifest, models) {
    this.manifest = manifest;
    this.models = models;              // name -> {parts, empties, bounds, info}
  }

  has(name) { return Object.prototype.hasOwnProperty.call(this.models, name); }

  get names() { return Object.keys(this.models); }

  /** Manifest scale for a kind: building / truck / scooter / tree / depot. */
  scale(kind) {
    const value = this.manifest.scales?.[kind];
    return Number.isFinite(value) ? value : 1;
  }

  get vanColors() { return this.manifest.van_colors || []; }

  /** Native bounds (Box3) of a model, before any scale. */
  bounds(name) {
    return this._model(name).bounds.clone();
  }

  /** Position of a named empty (e.g. truck `cargo`) in model space. */
  empty(name, empty) {
    const point = this._model(name).empties[empty];
    return point ? point.clone() : null;
  }

  /** Recolour a material of an instance (see `recolor`). */
  recolor(object, materialName, color) { return recolor(object, materialName, color); }

  /** Bounds (Box3) of one material primitive of a model, e.g. the truck body. */
  partBounds(name, materialName) {
    const part = this._model(name).parts.find((item) => item.name === materialName);
    return part ? part.geometry.boundingBox.clone() : null;
  }

  _model(name) {
    const model = this.models[name];
    if (!model) throw new Error(`unknown model "${name}"`);
    return model;
  }

  /** A fresh Group (one Mesh per material, shared geometry) plus the model's empties. */
  instance(name) {
    const model = this._model(name);
    const group = new THREE.Group();
    group.name = name;
    for (const part of model.parts) {
      const mesh = new THREE.Mesh(part.geometry, part.material);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      group.add(mesh);
    }
    for (const [empty, point] of Object.entries(model.empties)) {
      const marker = new THREE.Object3D();
      marker.name = empty;
      marker.position.copy(point);
      group.add(marker);
    }
    group.userData.model = name;
    return group;
  }

  /** `count` copies of a model: one InstancedMesh per material primitive (geometry merged). */
  instancedMesh(name, count) {
    const model = this._model(name);
    const group = new THREE.Group();
    group.name = `${name}_instances`;
    for (const part of model.parts) {
      const mesh = new THREE.InstancedMesh(part.geometry, part.material, Math.max(1, count));
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.count = 0;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.frustumCulled = false;     // instances spread over the whole city
      group.add(mesh);
    }
    group.userData.model = name;
    return group;
  }
}

/**
 * Load the whole library. `baseUrl` ends with "/" and holds index.json and the .glb files.
 * `options.fetch` overrides the global fetch (tests).
 */
export async function loadModels(baseUrl, options = {}) {
  const fetchFn = options.fetch || globalThis.fetch;
  if (typeof fetchFn !== "function") throw new Error("fetch is not available");
  const base = baseUrl.endsWith("/") ? baseUrl : `${baseUrl}/`;

  const response = await fetchFn(`${base}index.json`);
  if (!response.ok) throw new Error(`index.json: HTTP ${response.status}`);
  const manifest = await response.json();

  const loader = new GLTFLoader();
  const entries = Object.entries(manifest.models || {});
  const loaded = await Promise.all(entries.map(async ([name, info]) => {
    const reply = await fetchFn(`${base}${info.file}`);
    if (!reply.ok) throw new Error(`${info.file}: HTTP ${reply.status}`);
    const gltf = await parseGlb(loader, await reply.arrayBuffer(), base);
    const bounds = new THREE.Box3(new THREE.Vector3(...info.bounds[0]), new THREE.Vector3(...info.bounds[1]));
    return [name, {
      parts: bakeParts(gltf.scene),
      empties: bakeEmpties(gltf.scene, info.empties),
      bounds, info,
    }];
  }));
  return new Library(manifest, Object.fromEntries(loaded));
}
