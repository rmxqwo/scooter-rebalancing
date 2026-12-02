// 3D view of the same Timeline as the 2D view (three.js, vendored locally).
// Interface (docs/web_api.md): mount(container) -> {load, setTime, onRoadClick, resize, dispose}.

import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";
import { buildCity, KM, PALETTE } from "./city3d.js";

const SKY = "#CFE3F2";

function interpolate(frames, t) {
  if (!frames.length) return null;
  let low = 0, high = frames.length - 1;
  while (low < high) {
    const mid = (low + high + 1) >> 1;
    if (frames[mid].t <= t) low = mid; else high = mid - 1;
  }
  const a = frames[low];
  const b = frames[Math.min(low + 1, frames.length - 1)];
  const span = b.t - a.t;
  const k = span > 0 ? Math.min(1, Math.max(0, (t - a.t) / span)) : 0;
  const vans = a.vans.map((van, index) => {
    const next = b.vans[index] || van;
    return { id: van.id, x: van.x + (next.x - van.x) * k, y: van.y + (next.y - van.y) * k,
             load: k < 0.5 ? van.load : next.load };
  });
  const zones = {};
  for (const node of Object.keys(a.zones)) {
    const start = a.zones[node];
    const end = b.zones[node] ?? start;
    zones[node] = start + (end - start) * k;
  }
  return { t, vans, zones, blocked: a.blocked || [] };
}

export function mount(container) {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(SKY);
  scene.fog = new THREE.Fog(SKY, 1400, 3200);

  const camera = new THREE.PerspectiveCamera(50, 1, 1, 5000);
  camera.position.set(420, 360, 420);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.maxPolarAngle = Math.PI * 0.47;
  controls.minDistance = 40;
  controls.maxDistance = 2600;

  scene.add(new THREE.HemisphereLight("#CFE3F2", "#A8C686", 1.1));
  const sun = new THREE.DirectionalLight("#FFF4E0", 2.4);
  sun.position.set(320, 520, 180);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.left = -700;
  sun.shadow.camera.right = 700;
  sun.shadow.camera.top = 700;
  sun.shadow.camera.bottom = -700;
  sun.shadow.camera.far = 2000;
  scene.add(sun);

  const overlay = document.createElement("div");
  overlay.style.cssText = "position:absolute;left:12px;top:12px;display:flex;gap:6px;z-index:2;font:12px sans-serif";
  const overviewButton = document.createElement("button");
  overviewButton.type = "button";
  overviewButton.textContent = "Overview";
  overviewButton.style.cssText = "padding:5px 10px;border-radius:7px;border:1px solid #d8dce4;background:#fff;cursor:pointer";
  const followSelect = document.createElement("select");
  followSelect.style.cssText = "padding:5px 8px;border-radius:7px;border:1px solid #d8dce4;background:#fff";
  followSelect.innerHTML = '<option value="">Follow van…</option>';
  overlay.append(overviewButton, followSelect);
  container.appendChild(overlay);

  let timeline = null;
  let city = null;
  let time = 0;
  let clickHandler = null;
  let followId = null;
  let running = true;
  let center = new THREE.Vector3();

  function disposeCity() {
    if (!city) return;
    scene.remove(city.root);
    city.root.traverse((object) => {
      if (object.geometry) object.geometry.dispose();
      if (object.material) {
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of materials) material.dispose();
      }
    });
    city = null;
  }

  function resize() {
    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;
    renderer.setSize(width, height, false);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    camera.aspect = width / Math.max(1, height);
    camera.updateProjectionMatrix();
  }

  function load(nextTimeline) {
    timeline = nextTimeline;
    disposeCity();
    city = buildCity(timeline, { seed: timeline.meta?.seed || 0 });
    scene.add(city.root);

    const xs = timeline.nodes.map((node) => node.x * KM);
    const zs = timeline.nodes.map((node) => node.y * KM);
    center.set((Math.min(...xs) + Math.max(...xs)) / 2, 0,
               (Math.min(...zs) + Math.max(...zs)) / 2);
    controls.target.copy(center);
    camera.position.set(center.x + 420, 360, center.z + 420);

    followSelect.innerHTML = '<option value="">Follow van…</option>';
    for (const van of timeline.frames[0]?.vans || []) {
      const option = document.createElement("option");
      option.value = String(van.id);
      option.textContent = `Follow van ${van.id}`;
      followSelect.appendChild(option);
    }
    time = 0;
    setTime(0);
  }

  function setTime(minutes) {
    if (!city || !timeline) return;
    time = Math.max(0, Number(minutes) || 0);
    const frame = interpolate(timeline.frames, time);
    if (!frame) return;

    for (const truck of city.trucks) {
      const van = frame.vans.find((item) => item.id === truck.userData.vanId);
      if (!van) continue;
      const previous = interpolate(timeline.frames, Math.max(0, time - 0.5))
        ?.vans.find((item) => item.id === van.id);
      truck.position.set(van.x * KM, 0, van.y * KM);
      if (previous) {
        const angle = Math.atan2(van.y - previous.y, van.x - previous.x);
        truck.rotation.y = -angle;
      }
      const cargo = truck.userData.cargo;
      if (cargo) {
        cargo.children.forEach((scooter, index) => { scooter.visible = index < van.load; });
      }
    }

    const zoneTargets = new Map(timeline.zones.map((zone) => [zone.node, zone.target]));
    const dummy = new THREE.Object3D();
    for (const [nodeId, pad] of city.pads) {
      const current = Math.round(frame.zones[String(nodeId)] ?? 0);
      const count = Math.max(0, Math.min(pad.max, current));
      pad.scooters.count = count;
      for (let i = 0; i < count; i += 1) {
        dummy.position.set(pad.x - 5 + (i % 5) * 2.2, 1.2 + Math.floor(i / 5) * 1.6, pad.z - 3);
        dummy.rotation.set(0, 0, 0);
        dummy.updateMatrix();
        pad.scooters.setMatrixAt(i, dummy.matrix);
      }
      pad.scooters.instanceMatrix.needsUpdate = true;
      const target = zoneTargets.get(nodeId) ?? current;
      const color = current > target ? PALETTE.ringSurplus
        : current < target ? PALETTE.ringDeficit : PALETTE.ringBalanced;
      pad.ring.material.color.set(color);
    }

    const blocked = new Set((frame.blocked || []).map(([u, v]) => (u < v ? `${u}-${v}` : `${v}-${u}`)));
    for (let i = 0; i < city.roadMeshes.length; i += 1) {
      const road = city.roadMeshes[i];
      const key = road.userData.u < road.userData.v
        ? `${road.userData.u}-${road.userData.v}` : `${road.userData.v}-${road.userData.u}`;
      const isBlocked = blocked.has(key);
      road.material.color.set(isBlocked ? PALETTE.blocked : road.userData.baseColor);
      city.barriers[i].visible = isBlocked;
    }
  }

  function onRoadClick(callback) {
    clickHandler = typeof callback === "function" ? callback : null;
  }

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let down = null;

  function onPointerDown(event) {
    down = { x: event.clientX, y: event.clientY };
  }

  function onPointerUp(event) {
    if (!down || !clickHandler || !city) return;
    if (Math.hypot(event.clientX - down.x, event.clientY - down.y) > 5) return;
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects(city.roadMeshes, false);
    if (hits.length) {
      const { u, v } = hits[0].object.userData;
      clickHandler({ u, v, t: time });
    }
  }

  renderer.domElement.addEventListener("pointerdown", onPointerDown);
  renderer.domElement.addEventListener("pointerup", onPointerUp);
  window.addEventListener("resize", resize);

  overviewButton.addEventListener("click", () => {
    followId = null;
    followSelect.value = "";
    camera.position.set(center.x + 420, 360, center.z + 420);
    controls.target.copy(center);
  });
  followSelect.addEventListener("change", () => {
    followId = followSelect.value === "" ? null : Number(followSelect.value);
  });

  function animate() {
    if (!running) return;
    requestAnimationFrame(animate);
    controls.update();
    if (followId !== null && city) {
      const truck = city.trucks.find((item) => item.userData.vanId === followId);
      if (truck) {
        const desired = truck.position.clone().add(new THREE.Vector3(0, 55, -95));
        camera.position.lerp(desired, 0.06);
        controls.target.lerp(truck.position, 0.1);
      }
    }
    renderer.render(scene, camera);
  }

  function dispose() {
    running = false;
    window.removeEventListener("resize", resize);
    renderer.domElement.removeEventListener("pointerdown", onPointerDown);
    renderer.domElement.removeEventListener("pointerup", onPointerUp);
    disposeCity();
    controls.dispose();
    renderer.dispose();
    container.innerHTML = "";
  }

  resize();
  animate();
  return { load, setTime, onRoadClick, resize, dispose };
}
