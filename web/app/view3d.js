// 3D view of the same Timeline as the 2D view (three.js, vendored locally).
// Interface (docs/web_api.md): mount(container) -> {load, setTime, onRoadClick, resize, dispose}.

import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";
import { buildCity, setLabelText, setCargoLoad, updatePadScooters, flushPadScooters, KM, PALETTE } from "./city3d.js";
import { loadModels } from "./models3d.js";

const SKY = "#CFE3F2";
const COLUMN_BG = "#141820";        // right column in low-fps mode: painted in the canvas, never by a DOM overlay
// Follow camera: behind the truck along its heading, raised, damped per frame.
const FOLLOW_BACK = 120;
const FOLLOW_UP = 90;
const FOLLOW_LERP = 0.08;
const OVERVIEW_TILT = Math.PI / 4;   // 45° bird view
const OVERVIEW_RADIUS = 780;
const PATH_HORIZON_MIN = 45;         // minutes of remaining path drawn ahead
// Small chase windows on the right (one per van).
const CHASE_BACK = 60;
const CHASE_UP = 45;
const CHASE_AHEAD = 30;
const DAMPING_TAU = 0.25;            // s: chase/follow cameras close ~63 % of the gap per TAU, at any fps
const SNAP_FACTOR = 3;               // farther than 3 x CHASE_BACK from the target: jump instead of gliding
const MODELS_URL = "../models/";
const WINDOWS_PER_PAGE = 5;
const WINDOW_WIDTH_SHARE = 0.22;
const WINDOW_GAP = 8;
const VAN_CAPACITY = 10;
const STOP_RADIUS = 0.03;            // km: a van this close to a zone counts as "at" it
const FPS_LOW = 40;
const FPS_OK = 52;

/**
 * Window rect (CSS px, y from the top of the canvas) -> three.js viewport/scissor
 * rect: CSS pixels, y from the bottom (three multiplies by the pixel ratio itself,
 * so device pixels must never be passed here). Clamped to the canvas.
 */
export function chaseViewport(canvasWidth, canvasHeight, rect) {
  const width = Math.max(1, Math.round(Math.min(rect.w, canvasWidth)));
  const height = Math.max(1, Math.round(Math.min(rect.h, canvasHeight)));
  const x = Math.max(0, Math.round(Math.min(rect.x, canvasWidth - width)));
  const bottom = Math.max(0, Math.round(Math.min(canvasHeight - rect.y - height,
                                                canvasHeight - height)));
  return { x, y: bottom, w: width, h: height };
}

/**
 * Chase pose for one van: the camera sits `back` units behind the truck along its
 * heading and `up` units above the ground, looking slightly ahead of it, so every
 * window shows its own truck from behind.
 */
export function chasePose(position, heading, back = CHASE_BACK, up = CHASE_UP, ahead = CHASE_AHEAD) {
  return {
    position: {
      x: position.x - Math.cos(heading) * back,
      y: up,
      z: position.z - Math.sin(heading) * back,
    },
    look: {
      x: position.x + Math.cos(heading) * ahead,
      y: 4,
      z: position.z + Math.sin(heading) * ahead,
    },
  };
}

/** `?debugViews=1` outlines every viewport rectangle (helps verify the scissors). */
export function debugViewsEnabled(search) {
  const query = search ?? (typeof location !== "undefined" ? location.search : "");
  return new URLSearchParams(query).get("debugViews") === "1";
}

/** Frame-rate independent lerp factor: 1 - exp(-dt / tau). dt in seconds. */
export function dampingAlpha(dt, tau = DAMPING_TAU) {
  if (!(dt > 0)) return 0;
  return 1 - Math.exp(-dt / tau);
}

/**
 * Damping time constant for a target moving at `speed` units/s: steady-state lag of an
 * exponential follower is speed * tau, so tau shrinks to keep that lag within half of `back`.
 */
export function chaseTau(speed, back = CHASE_BACK) {
  if (!(speed > 0)) return DAMPING_TAU;
  return Math.min(DAMPING_TAU, 0.5 * back / speed);
}

/**
 * Move `current` (Vector3-like with copy/lerp/distanceTo) toward `target` for a frame of `dt`
 * seconds; snaps when farther than `snapDistance`. Returns true when it snapped.
 */
export function dampedStep(current, target, dt, snapDistance = SNAP_FACTOR * CHASE_BACK, tau = DAMPING_TAU) {
  if (current.distanceTo(target) > snapDistance) { current.copy(target); return true; }
  current.lerp(target, dampingAlpha(dt, tau));
  return false;
}

/** `?models=0` forces the primitive city (A/B comparison, debugging). */
function modelsDisabled() {
  return typeof location !== "undefined" && new URLSearchParams(location.search).get("models") === "0";
}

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

/** Test-only stand-in (globalThis.__TEST_NO_GL__) so mount() can run without WebGL. */
function createNoGlRenderer() {
  const noop = () => {};
  const log = globalThis.__TEST_GL_LOG__;       // optional call recording for tests
  const record = (name) => (...args) => { if (log) log.push({ name, args }); };
  return {
    domElement: document.createElement("canvas"),
    shadowMap: {},
    setPixelRatio: noop, setClearColor: record("setClearColor"), setSize: noop, setViewport: record("setViewport"),
    setScissor: record("setScissor"), setScissorTest: record("setScissorTest"),
    render: record("render"), clear: record("clear"), dispose: noop,
    getSize: (target) => target.set(800, 600),
  };
}

export function mount(container) {
  const renderer = globalThis.__TEST_NO_GL__
    ? createNoGlRenderer()
    : new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(new THREE.Color(SKY), 1);   // never leave a black hole
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;      // one shadow pass per frame (main view), reused by the windows
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(SKY);
  scene.fog = new THREE.Fog(SKY, 1400, 3200);

  const camera = new THREE.PerspectiveCamera(50, 1, 1, 5000);
  camera.position.set(420, 400, 420);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = FOLLOW_LERP;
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
  overviewButton.style.cssText = "padding:5px 10px;border-radius:7px;border:1px solid #d8dce4;background:#fff;color:#1b2230;cursor:pointer";
  const followSelect = document.createElement("select");
  followSelect.style.cssText = "padding:5px 8px;border-radius:7px;border:1px solid #d8dce4;background:#fff;color:#1b2230";
  followSelect.innerHTML = '<option value="">Follow van…</option>';
  overlay.append(overviewButton, followSelect);
  container.appendChild(overlay);

  const column = document.createElement("div");
  column.className = "van-column";
  column.style.cssText = "position:absolute;inset:0;z-index:2;pointer-events:none";
  const pager = document.createElement("div");
  pager.className = "van-pager";
  pager.style.cssText = "position:absolute;display:none;gap:6px;align-items:center;justify-content:center;"
    + "pointer-events:auto;font:12px sans-serif;color:#fff;background:rgba(20,24,32,0.7);border-radius:7px";
  const pagePrev = document.createElement("button");
  const pageNext = document.createElement("button");
  const pageText = document.createElement("span");
  for (const [button, text] of [[pagePrev, "‹"], [pageNext, "›"]]) {
    button.type = "button";
    button.textContent = text;
    button.style.cssText = "border:0;background:transparent;color:#fff;font-size:16px;cursor:pointer;padding:0 8px";
  }
  pager.append(pagePrev, pageText, pageNext);
  column.appendChild(pager);
  container.appendChild(column);

  let timeline = null;
  let city = null;
  let time = 0;
  let clickHandler = null;
  let followId = null;
  let running = true;
  const center = new THREE.Vector3();
  const occluder = new THREE.Raycaster();
  const debugViews = debugViewsEnabled();
  const debugLayer = document.createElement("div");
  debugLayer.id = "view-debug-layer";
  debugLayer.style.cssText = "position:absolute;inset:0;pointer-events:none;z-index:3";
  if (debugViews) container.appendChild(debugLayer);
  const debugBoxes = [];
  const lookTarget = new THREE.Vector3();
  const pathPoints = [];
  const chaseCameras = new Map();      // van id -> {camera, snap}
  const stops = new Map();             // van id -> [{t, node}] zone visits in order
  const windows = new Map();           // van id -> {el, label, text}
  let vanIds = [];
  let page = 0;
  let layout = { width: 800, height: 600, column: null };
  let fly = null;
  let lowFps = false;
  let fpsAverage = 60;
  let lastFrameTs = 0;
  let frameCount = 0;
  let columnDirty = true;              // gaps between windows need one repaint
  let frameDt = 1 / 60;                // s since the previous animation frame
  let windowDt = 1 / 60;               // s since the chase windows were last updated
  let library = null;                  // glTF model library; null = primitive fallback
  let libraryReady = false;
  const loadingLabel = document.createElement("div");
  loadingLabel.className = "models-loading";
  loadingLabel.textContent = "Loading models…";
  loadingLabel.style.cssText = "position:absolute;left:12px;bottom:12px;z-index:2;display:none;"
    + "padding:4px 10px;border-radius:7px;font:12px sans-serif;color:#fff;background:rgba(20,24,32,0.7)";
  container.appendChild(loadingLabel);
  const libraryPromise = (globalThis.__TEST_NO_GL__ || modelsDisabled())
    ? Promise.resolve(null)             // node tests have no web server: primitives
    : loadModels(new URL(MODELS_URL, import.meta.url).href)
      .catch((error) => { console.warn("3D models failed to load, using primitives:", error); return null; });
  if (globalThis.__TEST_NO_GL__ || modelsDisabled()) libraryReady = true;
  else libraryPromise.then((loaded) => { library = loaded; libraryReady = true; });

  function overviewPosition() {
    return new THREE.Vector3(
      center.x,
      OVERVIEW_RADIUS * Math.sin(OVERVIEW_TILT),
      center.z + OVERVIEW_RADIUS * Math.cos(OVERVIEW_TILT),
    );
  }

  function disposeCity() {
    if (!city) return;
    scene.remove(city.root);
    city.root.traverse((object) => {
      if (object.geometry && !object.geometry.userData.shared) object.geometry.dispose();
      if (object.material) {
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of materials) {
          if (material.userData.shared) continue;       // owned by the model library
          if (material.map && material.map.dispose) material.map.dispose();
          material.dispose();
        }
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
    layoutWindows();
  }

  /** Right-hand column of 16:9 windows, ~22 % of the width, shrunk to fit the height. */
  function layoutWindows() {
    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;
    const count = Math.min(WINDOWS_PER_PAGE, vanIds.length);
    layout = { width, height, column: null };
    columnDirty = true;
    if (!count) { pager.style.display = "none"; return; }
    const pagerHeight = vanIds.length > WINDOWS_PER_PAGE ? 26 : 0;
    const room = height - 24 - pagerHeight - (count - 1) * WINDOW_GAP;
    const w = Math.max(80, Math.min(width * WINDOW_WIDTH_SHARE, (room / count) * (16 / 9)));
    const h = w * 9 / 16;
    const x = width - w - 10;
    layout.column = { x, y: 12, w, h, count, left: x - 6 };
    const first = page * WINDOWS_PER_PAGE;
    vanIds.forEach((id, index) => {
      const entry = windows.get(id);
      if (!entry) return;
      const slot = index - first;
      const visible = slot >= 0 && slot < count;
      entry.el.style.display = visible ? "block" : "none";
      if (!visible) return;
      entry.slot = slot;
      entry.rect = { x, y: 12 + slot * (h + WINDOW_GAP), w, h };
      Object.assign(entry.el.style, { left: `${entry.rect.x}px`, top: `${entry.rect.y}px`,
                                      width: `${w}px`, height: `${h}px` });
    });
    const pages = Math.ceil(vanIds.length / WINDOWS_PER_PAGE);
    pager.style.display = pages > 1 ? "flex" : "none";
    pageText.textContent = `${page + 1}/${pages}`;
    Object.assign(pager.style, { left: `${x}px`, width: `${w}px`,
                                 top: `${12 + count * (h + WINDOW_GAP)}px`, height: "22px" });
  }

  function setPage(next) {
    const pages = Math.max(1, Math.ceil(vanIds.length / WINDOWS_PER_PAGE));
    page = (next + pages) % pages;
    layoutWindows();
  }
  pagePrev.addEventListener("click", () => setPage(page - 1));
  pageNext.addEventListener("click", () => setPage(page + 1));

  function vanColor(id) {
    return PALETTE.vanColors[id % PALETTE.vanColors.length];
  }

  function buildWindows() {
    for (const entry of windows.values()) entry.el.remove();
    windows.clear();
    chaseCameras.clear();
    vanIds = (timeline.frames[0]?.vans || []).map((van) => van.id);
    page = 0;
    for (const id of vanIds) {
      const el = document.createElement("div");
      el.className = "van-window";
      el.title = `Click: main view follows van ${id}`;
      el.style.cssText = `position:absolute;box-sizing:border-box;border:2px solid ${vanColor(id)};`
        + "border-radius:8px;overflow:hidden;cursor:pointer;pointer-events:auto";
      const label = document.createElement("div");
      label.className = "van-label";
      label.style.cssText = `position:absolute;left:0;top:0;right:0;padding:2px 6px;font:11px sans-serif;`
        + `color:#fff;background:${vanColor(id)}cc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis`;
      el.appendChild(label);
      el.addEventListener("click", () => followVan(id));
      column.appendChild(el);
      windows.set(id, { el, label, text: "", slot: 0, rect: null });
      chaseCameras.set(id, { camera: new THREE.PerspectiveCamera(55, 16 / 9, 1, 5000), snap: true });
    }
    layoutWindows();
  }

  /** Zone visits per van, from the timeline: the label's "next stop". */
  function buildStops() {
    stops.clear();
    const zoneNodes = timeline.zones
      .map((zone) => timeline.nodes.find((node) => node.id === zone.node))
      .filter(Boolean);
    for (const id of vanIds) stops.set(id, []);
    for (const frame of timeline.frames) {
      for (const van of frame.vans) {
        const list = stops.get(van.id);
        if (!list) continue;
        const near = zoneNodes.find((node) => Math.hypot(node.x - van.x, node.y - van.y) < STOP_RADIUS);
        if (near && (!list.length || list[list.length - 1].node !== near.id)) {
          list.push({ t: frame.t, node: near.id });
        }
      }
    }
  }

  function nextStop(id, t) {
    const list = stops.get(id) || [];
    return list.find((stop) => stop.t > t + 0.01) || null;
  }

  function updateLabels(frame) {
    for (const van of frame.vans) {
      const entry = windows.get(van.id);
      if (!entry || entry.el.style.display === "none") continue;
      const stop = nextStop(van.id, time);
      const text = `Van ${van.id} · ${van.load}/${VAN_CAPACITY} · ${stop ? `→ zone ${stop.node}` : "→ done"}`;
      if (text !== entry.text) { entry.text = text; entry.label.textContent = text; }
    }
  }

  function followVan(id) {
    followId = id;
    followLast = null;
    fly = null;
    followSelect.value = String(id);
  }

  /** Main camera flies to a world point (timeline km), keeping overview height. */
  function flyTo(xKm, yKm) {
    followId = null;
    followSelect.value = "";
    const target = new THREE.Vector3(xKm * KM, 0, yKm * KM);
    const offset = overviewPosition().sub(center);
    fly = { target, position: target.clone().add(offset) };
  }

  /** Main camera on the timeline plane (km) and its viewing direction, for the minimap. */
  function getCameraInfo() {
    const direction = controls.target.clone().sub(camera.position);
    return { x: camera.position.x / KM, y: camera.position.z / KM,
             dir: Math.atan2(direction.z, direction.x) };
  }

  /** Build the city once the model library is settled (loaded or failed). */
  function load(nextTimeline) {
    timeline = nextTimeline;
    time = 0;
    disposeCity();
    if (libraryReady) { build(); return; }
    loadingLabel.style.display = "block";
    libraryPromise.then(() => {
      loadingLabel.style.display = "none";
      if (timeline === nextTimeline && !city && running) build();   // a newer load() wins
    });
  }

  function build() {
    city = buildCity(timeline, { seed: timeline.meta?.seed || 0, library });
    scene.add(city.root);

    const xs = timeline.nodes.map((node) => node.x * KM);
    const zs = timeline.nodes.map((node) => node.y * KM);
    center.set((Math.min(...xs) + Math.max(...xs)) / 2, 0,
               (Math.min(...zs) + Math.max(...zs)) / 2);
    controls.target.copy(center);
    camera.position.copy(overviewPosition());

    followId = null;
    fly = null;
    buildWindows();
    buildStops();
    followSelect.innerHTML = '<option value="">Follow van…</option>';
    for (const van of timeline.frames[0]?.vans || []) {
      const option = document.createElement("option");
      option.value = String(van.id);
      option.textContent = `Follow van ${van.id}`;
      followSelect.appendChild(option);
    }
    setTime(time);
  }

  function updatePath(truck, vanId, tMinutes) {
    const line = truck.userData.pathLine;
    if (!line || !timeline) return;
    pathPoints.length = 0;
    const horizon = tMinutes + PATH_HORIZON_MIN;
    let step = Math.max(1, Math.floor(timeline.frames.length / 120));
    for (let i = 0; i < timeline.frames.length; i += step) {
      const frame = timeline.frames[i];
      if (frame.t < tMinutes - 0.01) continue;
      if (frame.t > horizon) break;
      const van = frame.vans.find((item) => item.id === vanId);
      if (!van) continue;
      pathPoints.push(van.x * KM, 1.6, van.y * KM);
    }
    const attribute = line.geometry.getAttribute("position");
    const count = Math.min(pathPoints.length / 3, attribute.count);
    for (let i = 0; i < count * 3; i += 1) attribute.array[i] = pathPoints[i];
    attribute.needsUpdate = true;
    line.geometry.setDrawRange(0, count);
    line.visible = count > 1;
  }

  function setTime(minutes) {
    time = Math.max(0, Number(minutes) || 0);       // remembered even while models are loading
    if (!city || !timeline) return;
    const frame = interpolate(timeline.frames, time);
    if (!frame) return;
    updateLabels(frame);

    for (const truck of city.trucks) {
      const van = frame.vans.find((item) => item.id === truck.userData.vanId);
      if (!van) continue;
      const previous = interpolate(timeline.frames, Math.max(0, time - 0.5))
        ?.vans.find((item) => item.id === van.id);
      truck.position.set(van.x * KM, 0, van.y * KM);
      if (previous) {
        const angle = Math.atan2(van.y - previous.y, van.x - previous.x);
        if (Number.isFinite(angle) && (van.x !== previous.x || van.y !== previous.y)) {
          truck.userData.heading = angle;
          truck.rotation.y = -angle;
        }
      }
      setCargoLoad(truck, van.load);
      updatePath(truck, van.id, time);
    }

    const zoneTargets = new Map(timeline.zones.map((zone) => [zone.node, zone.target]));
    let padsChanged = false;
    for (const [nodeId, pad] of city.pads) {
      const current = Math.round(frame.zones[String(nodeId)] ?? 0);
      const count = Math.max(0, Math.min(pad.max, current));
      if (updatePadScooters(city, pad, count)) padsChanged = true;
      const target = zoneTargets.get(nodeId) ?? current;
      const color = current > target ? PALETTE.ringSurplus
        : current < target ? PALETTE.ringDeficit : PALETTE.ringBalanced;
      pad.ring.material.color.set(color);
      if (pad.label) setLabelText(pad.label, `${current}/${Math.round(target)}`);
    }

    if (padsChanged) flushPadScooters(city);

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
    fly = { target: center.clone(), position: overviewPosition() };
  });
  followSelect.addEventListener("change", () => {
    followId = followSelect.value === "" ? null : Number(followSelect.value);
    followLast = null;
    fly = null;
  });

  /** Camera spot behind the truck along its heading, lifted over any building. */
  function followPosition(truck) {
    const heading = truck.userData.heading || 0;
    const desired = new THREE.Vector3(
      truck.position.x - Math.cos(heading) * FOLLOW_BACK,
      truck.position.y + FOLLOW_UP,
      truck.position.z - Math.sin(heading) * FOLLOW_BACK,
    );
    const origin = truck.position.clone().setY(10);
    const direction = desired.clone().sub(origin);
    const distance = direction.length() || 1;
    occluder.set(origin, direction.normalize());
    occluder.far = distance;
    const blockers = city.buildings ? occluder.intersectObject(city.buildings, true) : [];
    if (blockers.length) {
      const lift = Math.min(180, blockers[0].distance * 0.9);
      desired.y += lift;                                  // rise above what blocks the view
    }
    return desired;
  }

  /** Chase camera: behind the van along its heading, above it, looking a bit ahead. */
  function updateChase(truck, entry, rect, dt = windowDt) {
    const heading = truck.userData.heading || 0;
    const pose = chasePose(truck.position, heading);
    const desired = new THREE.Vector3(pose.position.x, pose.position.y, pose.position.z);
    // a building between the truck and the camera would paint a dark wall: look over it
    const origin = truck.position.clone().setY(12);
    const direction = desired.clone().sub(origin);
    const distance = direction.length() || 1;
    occluder.set(origin, direction.normalize());
    occluder.far = distance;
    const blockers = city.buildings ? occluder.intersectObject(city.buildings, true) : [];
    if (blockers.length) desired.y += Math.min(140, blockers[0].distance * 0.8);
    const ahead = new THREE.Vector3(pose.look.x, pose.look.y, pose.look.z);
    if (entry.snap) {
      entry.camera.position.copy(desired);
      entry.look = ahead;
      entry.snap = false;
    } else {
      const tau = chaseTau(entry.lastTruck ? truck.position.distanceTo(entry.lastTruck) / Math.max(dt, 1e-3) : 0);
      if (dampedStep(entry.camera.position, desired, dt, SNAP_FACTOR * CHASE_BACK, tau)) entry.look.copy(ahead);
      else entry.look.lerp(ahead, dampingAlpha(dt, tau));
    }
    entry.lastTruck = (entry.lastTruck || new THREE.Vector3()).copy(truck.position);
    if (rect && rect.w > 0 && rect.h > 0) {
      const aspect = rect.w / rect.h;
      if (Math.abs(entry.camera.aspect - aspect) > 1e-3) {
        entry.camera.aspect = aspect;
      }
    }
    entry.camera.near = 1;
    entry.camera.far = 5000;
    entry.camera.updateProjectionMatrix();
    entry.camera.lookAt(entry.look);
  }

  function trackFps(timestamp) {
    if (lastFrameTs) {
      const dt = Math.max(1, timestamp - lastFrameTs);
      frameDt = Math.min(1, dt / 1000);
      windowDt += frameDt;
      fpsAverage += (1000 / dt - fpsAverage) * 0.05;
      const was = lowFps;
      if (!lowFps && fpsAverage < FPS_LOW) lowFps = true;
      else if (lowFps && fpsAverage > FPS_OK) lowFps = false;
      if (was !== lowFps) columnDirty = true;
    }
    lastFrameTs = timestamp;
  }

  function renderViews() {
    const { width, height, column: col } = layout;
    // Low fps: windows refresh every 2nd frame. On the other frames the column is left alone:
    // the canvas keeps the previous images (preserveDrawingBuffer) and the main view is scissored away from it.
    const skipSmall = lowFps && frameCount % 2 === 1 && !columnDirty;
    const mainWidth = lowFps && col ? Math.max(1, col.left) : width;
    renderer.setScissorTest(true);
    renderer.setViewport(0, 0, width, height);
    renderer.setScissor(0, 0, mainWidth, height);
    renderer.shadowMap.needsUpdate = true;
    renderer.render(scene, camera);
    if (!col) { renderer.setScissorTest(false); return; }
    if (skipSmall) { renderer.setScissorTest(false); return; }
    if (columnDirty) {
      columnDirty = false;
      if (lowFps) {                        // paint the column dark once (in the canvas); windows are redrawn right below
        renderer.setScissor(mainWidth, 0, width - mainWidth, height);
        renderer.setClearColor(new THREE.Color(COLUMN_BG), 1);
        renderer.clear();
        renderer.setClearColor(new THREE.Color(SKY), 1);
      }
    }
    debugBoxes.length = 0;
    const elapsed = windowDt;
    windowDt = 0;                          // accumulates again until the windows are drawn next
    for (const id of vanIds) {
      const entry = windows.get(id);
      const chase = chaseCameras.get(id);
      if (!entry || !entry.rect || entry.el.style.display === "none" || !chase) continue;
      const truck = city.trucks.find((item) => item.userData.vanId === id);
      if (!truck) continue;
      const view = chaseViewport(width, height, entry.rect);
      updateChase(truck, chase, view, elapsed);
      renderer.setViewport(view.x, view.y, view.w, view.h);
      renderer.setScissor(view.x, view.y, view.w, view.h);
      renderer.render(scene, chase.camera);
      debugBoxes.push({ id, view });
    }
    renderer.setScissorTest(false);
    paintDebugBoxes();
  }

  /** `?debugViews=1`: outline every viewport rect so the scissor boxes can be checked. */
  function paintDebugBoxes() {
    if (!debugViews) return;
    while (debugLayer.firstChild) debugLayer.firstChild.remove();
    const { width, height } = layout;
    const mark = (left, top, w, h, color, text) => {
      const node = document.createElement("div");
      node.className = "view-debug";
      node.style.cssText = `position:absolute;box-sizing:border-box;border:1px dashed ${color};`
        + `left:${left}px;top:${top}px;width:${w}px;height:${h}px;`
        + `font:10px monospace;color:${color};pointer-events:none`;
      node.textContent = text;
      debugLayer.appendChild(node);
    };
    mark(0, 0, (lowFps && layout.column) ? layout.column.left : width, height, "#0af",
         `main ${(lowFps && layout.column) ? layout.column.left : width}x${height}`);
    for (const box of debugBoxes) {
      mark(box.view.x, height - box.view.y - box.view.h, box.view.w, box.view.h, "#f0a",
           `van ${box.id} ${box.view.w}x${box.view.h}`);
    }
  }

  function animate(timestamp = 0) {
    if (!running) return;
    requestAnimationFrame(animate);
    trackFps(timestamp);
    frameCount += 1;
    if (followId !== null && city) {
      const truck = city.trucks.find((item) => item.userData.vanId === followId);
      if (truck) {
        const desired = followPosition(truck);
        const speed = followLast ? truck.position.distanceTo(followLast) / Math.max(frameDt, 1e-3) : 0;
        const tau = chaseTau(speed, FOLLOW_BACK);
        followLast = (followLast || new THREE.Vector3()).copy(truck.position);
        dampedStep(camera.position, desired, frameDt, 3 * FOLLOW_BACK, tau);
        lookTarget.copy(truck.position).setY(truck.position.y + 6);
        controls.target.lerp(lookTarget, dampingAlpha(frameDt, tau / 2));
        camera.lookAt(controls.target);
      }
    } else if (fly) {
      camera.position.lerp(fly.position, dampingAlpha(frameDt));
      controls.target.lerp(fly.target, dampingAlpha(frameDt, DAMPING_TAU / 2));
      if (camera.position.distanceTo(fly.position) < 1 && controls.target.distanceTo(fly.target) < 1) fly = null;
    }
    controls.update();
    if (city) renderViews();
  }

  function dispose() {
    running = false;
    window.removeEventListener("resize", resize);
    renderer.domElement.removeEventListener("pointerdown", onPointerDown);
    renderer.domElement.removeEventListener("pointerup", onPointerUp);
    disposeCity();
    overlay.remove();
    loadingLabel.remove();
    column.remove();
    controls.dispose();
    renderer.dispose();
    // remove only what this view added: the container may hold the other pane too
    for (const node of [renderer.domElement, overlay, column, pager, debugLayer]) {
      if (node && node.parentNode === container) container.removeChild(node);
    }
  }

  resize();
  animate();
  return { load, setTime, onRoadClick, resize, dispose, getCameraInfo, flyTo, getFps: () => fpsAverage };
}
