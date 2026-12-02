// Procedural low-poly city for the browser 3D view.
// Units: 1 three.js unit = 10 m (1 km = 100 units). Buildings are sized by the
// block they stand in (footprint <= 70 % of the free space between roads) so the
// streets, pads and trucks stay readable — see agent/BLENDER_WORKER.md §3, §5, §9.

import * as THREE from "../vendor/three/three.module.min.js";

export const KM = 100;                 // km -> scene units
export const PALETTE = {
  ground: "#A8C686",
  park: "#8DB36B",
  pavement: "#E9E4D8",
  road: "#4A4E57",
  lane: "#F2F2F2",
  blocked: "#E0453A",
  barrier: "#F28C28",
  wall: "#F4EDE1",
  wall2: "#EBD9C2",
  roof: "#C8553D",
  roof2: "#8C5E58",
  office: "#B7C4CF",
  glass: "#6F8FAF",
  mall: "#E8C547",
  mallBase: "#DADADA",
  university: "#C9B79C",
  columns: "#F4EDE1",
  station: "#5C7AEA",
  cafe: "#7B4B94",
  treeCrown: "#5E9C52",
  treeCrown2: "#77B36B",
  trunk: "#7A5236",
  depot: "#2F3440",
  depotStripe: "#F2C14E",
  truckCabs: ["#F7F7F7"],
  vanColors: ["#E63946", "#1D3557", "#2A9D8F", "#F4A261", "#6A4C93", "#457B9D"],
  scooterDeck: "#20242B",
  scooterAccent: "#2ECC71",
  ringSurplus: "#2ECC71",
  ringDeficit: "#E74C3C",
  ringBalanced: "#BDBDBD",
};

// Building footprint may use at most this share of the free space around a node.
export const FOOTPRINT_USE = 0.7;
// Tall buildings are capped relative to their footprint (readability).
export const HEIGHT_TO_FOOTPRINT = 2.5;
// Layered ground offsets (BLENDER_WORKER §9): no two surfaces in one plane.
export const GROUND_LEVELS = { ground: 0, pavement: 0.02, road: 0.04, lane: 0.06, pad: 0.06, ring: 0.07 };
// z-fighting guard for flat ground surfaces.
export const POLYGON_OFFSET = { polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 };

const ZONE_ASSET = {
  residential: "apartments",
  business: "office_tower",
  mall: "mall",
  university: "university",
  transport_hub: "station",
  nightlife: "cafe",
  park: "park",
};

const MAX_CARGO = 10;
// Scooter slots on a pad (blender/city_layout.py PAD_COLS/PAD_ROWS/PAD_SPACING).
const PAD_COLS = 5;
const PAD_SPACING = [2.8, 6.4];
const PAD_HALF = [7.6, 9.6];
const PAD_GROW = 1.7;                  // pads read from the overview (stay inside PAD_RADIUS = 22)
const HOUSE_GROW = 2.2;                // filler houses / trees were far smaller than in 062
const TREE_GROW = 1.6;
const TRUCK_MIN_LENGTH = 30;           // world units: ~25+ px in the 1280x720 overview
const TRUCK_MODEL_LENGTH = 1.33;       // truck.glb length before scale
const TRUCK_PRIMITIVE_LENGTH = 21;
const FILLER_HOUSES = ["cottage", "two_storey", "row_houses"];
const FILLER_TREES = ["tree_pine", "tree_round"];

const TALL_ZONES = new Set(["apartments", "office_tower", "mall", "university", "station"]);

const ROAD_WIDTH = { center: 9, arterial: 7, residential: 5 };

function material(color, options = {}) {
  return new THREE.MeshStandardMaterial({
    color, flatShading: true, roughness: 0.85, metalness: 0.05, ...options,
  });
}

function groundMaterial(color, options = {}) {
  return material(color, { ...POLYGON_OFFSET, ...options });
}

function box(w, h, d, color, y = 0) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material(color));
  mesh.position.y = y + h / 2;
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

function group(...children) {
  const node = new THREE.Group();
  for (const child of children) if (child) node.add(child);
  return node;
}

// ------------------------------------------------------------- block layout

/** Road strips (a filled box along every edge) used for block measurements. */
export function roadStrips(edges, nodes) {
  const strips = [];
  for (const edge of edges) {
    const a = nodes.get ? nodes.get(edge.u) : nodes[edge.u];
    const b = nodes.get ? nodes.get(edge.v) : nodes[edge.v];
    if (!a || !b) continue;
    strips.push({
      ax: a.x * KM, az: a.y * KM, bx: b.x * KM, bz: b.y * KM,
      width: ROAD_WIDTH[edge.category] || 6,
      category: edge.category, u: edge.u, v: edge.v,
    });
  }
  return strips;
}

/** Distance from a point to the nearest edge of a road strip (negative inside). */
export function distanceToStrip(x, z, strip) {
  const dx = strip.bx - strip.ax;
  const dz = strip.bz - strip.az;
  const length2 = dx * dx + dz * dz || 1;
  let t = ((x - strip.ax) * dx + (z - strip.az) * dz) / length2;
  t = Math.max(0, Math.min(1, t));
  const px = strip.ax + dx * t;
  const pz = strip.az + dz * t;
  return Math.hypot(x - px, z - pz) - strip.width / 2;
}

/** Direction (unit vector) pointing away from the nearest road strip. */
export function awayFromRoads(x, z, strips) {
  let nearest = null;
  let best = Infinity;
  for (const strip of strips) {
    const distance = distanceToStrip(x, z, strip);
    if (distance < best) { best = distance; nearest = strip; }
  }
  if (!nearest) return { x: 1, z: 0 };
  const dx = nearest.bx - nearest.ax;
  const dz = nearest.bz - nearest.az;
  const length2 = dx * dx + dz * dz || 1;
  let t = ((x - nearest.ax) * dx + (z - nearest.az) * dz) / length2;
  t = Math.max(0, Math.min(1, t));
  let ax = x - (nearest.ax + dx * t);
  let az = z - (nearest.az + dz * t);
  const length = Math.hypot(ax, az);
  if (length < 1e-6) { ax = -dz; az = dx; }        // node sits on the road: use the normal
  const norm = Math.hypot(ax, az) || 1;
  return { x: ax / norm, z: az / norm };
}

/** Smallest distance from a point to the edge of any road strip (negative inside). */
export function nearestRoadEdge(x, z, strips) {
  let nearest = Infinity;
  for (const strip of strips) {
    nearest = Math.min(nearest, distanceToStrip(x, z, strip));
  }
  return nearest;
}

/**
 * Direction from a node into the free block around it. Zone nodes sit on road
 * intersections, so the axis directions are taken by the crossing road: the
 * best of `samples` directions is the one whose probe point is farthest from
 * every road edge.
 */
export function bestSlotDirection(x, z, strips, { samples = 24, probe = 40 } = {}) {
  let best = { x: 1, z: 0, distance: -Infinity };
  for (let i = 0; i < samples; i += 1) {
    const angle = (2 * Math.PI * i) / samples;
    const dx = Math.cos(angle);
    const dz = Math.sin(angle);
    const distance = nearestRoadEdge(x + dx * probe, z + dz * probe, strips);
    if (distance > best.distance) best = { x: dx, z: dz, distance };
  }
  return best;
}

/** Building footprint for a spot: 70 % of the free space around it, capped. */
export function blockFootprint(x, z, strips, { use = FOOTPRINT_USE, min = 6, max = 34 } = {}) {
  const nearest = nearestRoadEdge(x, z, strips);
  if (!Number.isFinite(nearest)) return min;
  return Math.min(max, Math.max(min, 2 * nearest * use));
}

/** Axis-aligned boxes covering the road strips (building-overlap test). */
export function stripBoxes(strips) {
  return strips.map((strip) => ({
    x: (strip.ax + strip.bx) / 2,
    z: (strip.az + strip.bz) / 2,
    w: Math.abs(strip.bx - strip.ax) + strip.width,
    d: Math.abs(strip.bz - strip.az) + strip.width,
  }));
}

/** Do two axis-aligned boxes ({x, z, w, d}, full sizes) overlap? */
export function boxesOverlap(a, b, margin = 0) {
  return Math.abs(a.x - b.x) < (a.w + b.w) / 2 + margin
      && Math.abs(a.z - b.z) < (a.d + b.d) / 2 + margin;
}

/**
 * Where a zone building stands: next to its node, in the free block corner with
 * the most room, never on a road strip and never on another building. The
 * footprint is measured at that spot and shrinks a little if the block is tight.
 */
export function placeBuilding(x, z, strips, placed, padRadius = 24, minGap = 4) {
  const direction = bestSlotDirection(x, z, strips);
  const probeX = x + direction.x * (padRadius + 8);
  const probeZ = z + direction.z * (padRadius + 8);
  const footprint = blockFootprint(probeX, probeZ, strips);
  const roads = stripBoxes(strips);
  for (const shrink of [1, 0.8, 0.6, 0.45]) {
    const size = footprint * shrink;
    const distance = padRadius + size / 2 + 2;
    const candidate = {
      x: x + direction.x * distance,
      z: z + direction.z * distance,
      w: size, d: size,
    };
    if (roads.some((road) => boxesOverlap(candidate, road, 1))) continue;   // would sit on a road
    if (placed.some((other) => boxesOverlap(candidate, other, minGap))) continue; // would hide another building
    return candidate;
  }
  return null;
}

// ---------------------------------------------------------------- buildings

export function makeCottage() {
  return group(box(14, 5, 10, PALETTE.wall),
               box(10, 3, 7, PALETTE.roof2, 5));
}

export function makeHouse() {
  const house = group(box(12, 9, 12, PALETTE.wall2),
                      box(9, 2.5, 9, PALETTE.roof, 9));
  house.add(box(2.5, 4, 2.5, PALETTE.glass, 2.5));
  return house;
}

export function makeRowHouses() {
  const row = new THREE.Group();
  for (let i = 0; i < 3; i += 1) {
    const unit = group(box(6, 7, 10, i % 2 ? PALETTE.wall : PALETTE.wall2),
                       box(5, 2, 7, PALETTE.roof, 7));
    unit.position.x = i * 6.5 - 6.5;
    row.add(unit);
  }
  return row;
}

export function makeApartments() {
  const building = group(box(16, 16, 14, PALETTE.wall));
  for (let floor = 0; floor < 4; floor += 1) {
    building.add(box(16.5, 1.2, 3, PALETTE.glass, 2 + floor * 3.4));
  }
  return building;
}

export function makeOfficeTower() {
  const tower = group(box(12, 26, 12, PALETTE.office));
  for (let floor = 0; floor < 7; floor += 1) {
    tower.add(box(12.5, 1.4, 6, PALETTE.glass, 1.5 + floor * 3.2));
  }
  return tower;
}

export function makeMall() {
  const mall = group(box(26, 9, 18, PALETTE.mallBase),
                     box(26, 1.2, 18, PALETTE.mall, 9));
  mall.add(box(6, 4, 0.6, PALETTE.mall, 1));
  return mall;
}

export function makeUniversity() {
  const uni = group(box(24, 12, 14, PALETTE.university));
  for (let i = 0; i < 4; i += 1) {
    const column = box(1.6, 11, 1.6, PALETTE.columns, 0.5);
    column.position.x = -9 + i * 6;
    column.position.z = 7.5;
    uni.add(column);
  }
  return uni;
}

export function makeStation() {
  const station = group(box(22, 6, 12, PALETTE.mallBase),
                        box(26, 1.2, 16, PALETTE.station, 6));
  station.add(box(4, 9, 4, PALETTE.station, 2));
  return station;
}

export function makeCafe() {
  return group(box(10, 6, 8, PALETTE.wall),
               box(11, 1.2, 9, PALETTE.cafe, 4));
}

export function makeTree() {
  const crown = new THREE.Mesh(new THREE.ConeGeometry(4.5, 9, 6),
                               material(PALETTE.treeCrown));
  crown.position.y = 7;
  crown.castShadow = true;
  return group(crown);
}

export function makeScooter() {
  const scooter = new THREE.Group();
  scooter.add(box(7, 0.8, 2, PALETTE.scooterDeck, 0.4));
  const stem = box(0.7, 6, 0.7, PALETTE.scooterDeck, 0.4);
  stem.position.x = 2.6;
  scooter.add(stem);
  const accent = box(0.9, 0.9, 3.4, PALETTE.scooterAccent, 6.2);
  accent.position.x = 2.6;
  scooter.add(accent);
  return scooter;
}

/** Soft coloured disc under a truck: keeps it readable on the dark asphalt. */
export function makeTruckMarker(color, radius = 15) {
  const marker = new THREE.Mesh(
    new THREE.CircleGeometry(radius, 24),
    new THREE.MeshBasicMaterial({
      color, transparent: true, opacity: 0.45, depthWrite: false, side: THREE.DoubleSide,
      ...POLYGON_OFFSET,
    }),
  );
  marker.rotation.x = -Math.PI / 2;
  marker.position.y = GROUND_LEVELS.lane + 0.02;
  marker.renderOrder = 1;
  return marker;
}

/** Cargo layout in truck-model space: 2 layers x 2 rows x 5 columns around the `cargo` empty. */
export function cargoSlots(center, bedTop, scooterScale, count = MAX_CARGO) {
  const slots = [];
  for (let i = 0; i < count; i += 1) {
    const column = i % 5;
    const row = Math.floor(i / 5) % 2;
    const layer = Math.floor(i / 10);
    slots.push({
      x: center.x + (column - 2) * 0.105 * scooterScale,
      y: bedTop + layer * 0.2 * scooterScale,
      z: center.z + (row - 0.5) * 0.38 * scooterScale,
    });
  }
  return slots;
}

/** Truck from the glTF library: body recoloured to the van colour, scooters stacked at `cargo`. */
export function makeLibraryTruck(library, color) {
  const truck = new THREE.Group();
  const inner = new THREE.Group();                 // model forward is -z; the city drives along +x
  inner.rotation.y = -Math.PI / 2;
  const model = library.instance("truck");
  library.recolor(model, "truck_body", color);
  inner.add(model);

  const cargoPoint = library.empty("truck", "cargo") || new THREE.Vector3(0, 0.17, 0.22);
  const body = library.partBounds("truck", "truck_body");
  const bedTop = body ? body.max.y : cargoPoint.y;
  const ratio = library.scale("scooter") / library.scale("truck");
  const stack = library.instancedMesh("scooter", MAX_CARGO);
  const matrix = new THREE.Matrix4();
  cargoSlots(cargoPoint, bedTop, ratio).forEach((slot, index) => {
    matrix.compose(new THREE.Vector3(slot.x, slot.y, slot.z), new THREE.Quaternion(),
                   new THREE.Vector3(ratio, ratio, ratio));
    for (const mesh of stack.children) mesh.setMatrixAt(index, matrix);
  });
  for (const mesh of stack.children) mesh.instanceMatrix.needsUpdate = true;
  inner.add(stack);
  truck.add(inner);
  truck.add(makeTruckMarker(color, 0.8));
  truck.userData.cargo = stack;
  truck.userData.marker = truck.children[truck.children.length - 1];
  return truck;
}

/** Show the first `load` scooters on a truck's cargo (instanced or primitive stack). */
export function setCargoLoad(truck, load) {
  const cargo = truck.userData.cargo;
  if (!cargo) return;
  if (cargo.userData.model) {
    for (const mesh of cargo.children) mesh.count = Math.max(0, Math.min(MAX_CARGO, load));
  } else {
    cargo.children.forEach((scooter, index) => { scooter.visible = index < load; });
  }
}

export function makeTruck(color, library = null) {
  if (library) return makeLibraryTruck(library, color);
  const truck = new THREE.Group();
  truck.add(box(7, 6, 6, PALETTE.truckCabs[0], 0.6));
  const cargo = box(14, 7, 6, color, 1.2);
  cargo.position.x = -10;
  truck.add(cargo);
  for (const x of [-12, -8, 2]) {
    for (const z of [-3.2, 3.2]) {
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, 1.2, 10),
                                   material("#20242B"));
      wheel.rotation.x = Math.PI / 2;
      wheel.position.set(x, 1.6, z);
      truck.add(wheel);
    }
  }
  const stack = new THREE.Group();
  for (let i = 0; i < 10; i += 1) {
    const scooter = makeScooter();
    scooter.scale.setScalar(0.55);
    scooter.position.set(-12.5 + (i % 5) * 1.8, 2.2 + Math.floor(i / 5) * 1.6, -1.4);
    scooter.rotation.y = Math.PI / 2;
    stack.add(scooter);
  }
  truck.add(stack);
  truck.add(makeTruckMarker(color));
  truck.userData.cargo = stack;
  truck.userData.marker = truck.children[truck.children.length - 1];
  return truck;
}

/** Thin coloured line above the road showing a truck's remaining path. */
export function makePathLine(color, capacity = 256) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position",
    new THREE.Float32BufferAttribute(new Float32Array(capacity * 3), 3));
  geometry.setDrawRange(0, 0);
  const line = new THREE.Line(geometry, new THREE.LineBasicMaterial({
    color, transparent: true, opacity: 0.85, depthWrite: false, ...POLYGON_OFFSET,
  }));
  line.frustumCulled = false;
  line.renderOrder = 2;
  return line;
}

/** Sprite with `current/target` text, updated per frame. */
export function makeLabelSprite(text = "") {
  const canvas = typeof document !== "undefined" ? document.createElement("canvas") : null;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ transparent: true, depthTest: false }));
  if (canvas) {
    canvas.width = 192;
    canvas.height = 96;
    const context = canvas.getContext("2d");
    const texture = new THREE.CanvasTexture(canvas);
    sprite.material.map = texture;
    sprite.userData = { canvas, context, texture };
    setLabelText(sprite, text);
  }
  sprite.scale.set(26, 13, 1);
  sprite.renderOrder = 3;
  return sprite;
}

export function setLabelText(sprite, text) {
  const state = sprite.userData;
  if (!state || !state.context) return;
  const { canvas, context, texture } = state;
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "rgba(255,255,255,0.92)";
  context.fillRect(6, 18, canvas.width - 12, canvas.height - 36);
  context.fillStyle = "#20242B";
  context.font = "bold 40px sans-serif";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText(text, canvas.width / 2, canvas.height / 2);
  texture.needsUpdate = true;
}

export function makeDepot(library = null) {
  if (library) {
    const model = library.instance("depot");
    model.scale.setScalar(library.scale("depot"));
    return model;
  }
  const depot = group(box(30, 7, 20, PALETTE.depot));
  depot.add(box(30, 1.2, 20, PALETTE.depotStripe, 7));
  return depot;
}

export function makeZoneBuilding(zoneType) {
  switch (ZONE_ASSET[zoneType] || "cottage") {
    case "apartments": return makeApartments();
    case "office_tower": return makeOfficeTower();
    case "mall": return makeMall();
    case "university": return makeUniversity();
    case "station": return makeStation();
    case "cafe": return makeCafe();
    case "park": return group();
    default: return makeHouse();
  }
}

/** Fit a building into its block: footprint in xz, height capped by the footprint. */
export function fitBuilding(building, zoneType, footprint) {
  const bounds = new THREE.Box3().setFromObject(building);
  const size = new THREE.Vector3();
  bounds.getSize(size);
  const horizontal = Math.max(size.x, size.z) || 1;
  const sxz = footprint / horizontal;
  const tall = TALL_ZONES.has(ZONE_ASSET[zoneType] || "");
  const heightCap = (tall ? HEIGHT_TO_FOOTPRINT : 3.2) * footprint;
  const sy = Math.min(sxz, heightCap / (size.y || 1));
  building.scale.set(sxz, sy, sxz);
  building.userData.footprint = footprint;
  building.userData.height = size.y * sy;
  return building;
}

// ------------------------------------------------------------------- city

function seeded(seed) {
  let value = (seed || 0) + 1;
  return () => {
    value = (value * 16807) % 2147483647;
    return (value - 1) / 2147483646;
  };
}

/**
 * Build the city. With `library` (models3d.js) buildings, trees, pads, depot, trucks and
 * scooters are glTF models (instanced where repeated); without it the primitive builders
 * above are the fallback.
 */
export function buildCity(timeline, { seed = 0, library = null } = {}) {
  const random = seeded(seed);
  const root = new THREE.Group();
  const nodes = new Map(timeline.nodes.map((node) => [node.id, node]));
  const strips = roadStrips(timeline.edges, nodes);

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000),
                                groundMaterial(PALETTE.ground, { roughness: 1 }));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  root.add(ground);

  const roadMeshes = [];
  const barriers = [];
  const laneMarks = [];
  const stripByEdge = new Map();
  for (const strip of strips) {
    const { ax, az, bx, bz } = strip;
    const length = Math.hypot(bx - ax, bz - az);
    const road = new THREE.Mesh(new THREE.BoxGeometry(length, 0.3, strip.width),
                                groundMaterial(PALETTE.road));
    road.position.set((ax + bx) / 2, GROUND_LEVELS.road + 0.15, (az + bz) / 2);
    road.rotation.y = -Math.atan2(bz - az, bx - ax);
    road.receiveShadow = true;
    road.userData = { u: strip.u, v: strip.v, baseColor: PALETTE.road };
    root.add(road);
    roadMeshes.push(road);
    stripByEdge.set(`${strip.u}-${strip.v}`, strip);

    const barrier = new THREE.Group();
    barrier.add(box(strip.width + 2, 2.4, 1.2, PALETTE.barrier));
    barrier.position.set((ax + bx) / 2, 0.4, (az + bz) / 2);
    barrier.rotation.y = road.rotation.y + Math.PI / 2;
    barrier.visible = false;
    root.add(barrier);
    barriers.push(barrier);

    if (strip.category !== "residential") {
      const lane = new THREE.Mesh(new THREE.BoxGeometry(length * 0.86, 0.06, 0.35),
                                  groundMaterial(PALETTE.lane));
      lane.position.copy(road.position);
      lane.position.y = GROUND_LEVELS.lane + 0.05;
      lane.rotation.y = road.rotation.y;
      laneMarks.push(lane);
      root.add(lane);
    }
  }

  const PAD_RADIUS = 22;
  const pads = new Map();
  const buildings = new THREE.Group();
  const placed = [];
  const zoneInstances = [];
  for (const zone of timeline.zones) {
    const node = nodes.get(zone.node);
    if (!node) continue;
    const x = node.x * KM, z = node.y * KM;

    let ring;
    if (library) {                       // zone_pad model: its colour shows surplus / deficit
      ring = library.instance("zone_pad").children[0];
      ring.material = ring.material.clone();
      ring.material.userData.shared = false;
      Object.assign(ring.material, POLYGON_OFFSET);
      ring.scale.set(PAD_HALF[0] * PAD_GROW / 0.9, 1, PAD_HALF[1] * PAD_GROW / 0.9);
      ring.position.set(x, GROUND_LEVELS.pad + 0.1, z);
      ring.castShadow = false;
      ring.renderOrder = 0;
      root.add(ring);
    } else {
      const pad = new THREE.Mesh(new THREE.CylinderGeometry(PAD_RADIUS, PAD_RADIUS, 0.6, 28),
                                 groundMaterial(PALETTE.pavement));
      pad.position.set(x, GROUND_LEVELS.pad + 0.3, z);
      pad.receiveShadow = true;
      pad.renderOrder = 0;
      root.add(pad);

      ring = new THREE.Mesh(new THREE.TorusGeometry(PAD_RADIUS - 1, 1.4, 8, 36),
                            material(PALETTE.ringBalanced));
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(x, GROUND_LEVELS.ring + 0.4, z);
      root.add(ring);
    }

    const slot = placeBuilding(x, z, strips, placed, PAD_RADIUS + 2);
    if (slot) {
      const zoneType = ZONE_ASSET[zone.type] || "cottage";
      if (zoneType !== "park") {
        if (library && library.has(zoneType)) {
          const proto = library.instance(zoneType);      // measured only, drawn through instances
          fitBuilding(proto, zone.type, slot.w);
          zoneInstances.push({ name: zoneType, x: slot.x, z: slot.z, proto });
        } else {
          const building = makeZoneBuilding(zone.type);
          fitBuilding(building, zone.type, slot.w);
          building.position.set(slot.x, GROUND_LEVELS.pad + 0.4, slot.z);
          buildings.add(building);
        }
      }
      placed.push(slot);
    }

    const label = makeLabelSprite("0/0");
    label.position.set(x, 16, z);
    root.add(label);

    pads.set(zone.node, {
      ring, label, count: 0,
      max: Math.min(15, Math.max(8, (zone.target || 0) + 6)),
      x, z,
    });
  }
  const dummy = new THREE.Object3D();
  if (library) addInstanced(buildings, library, zoneInstances.map((item) => {
    dummy.position.set(item.x, GROUND_LEVELS.pad + 0.4, item.z);
    dummy.scale.copy(item.proto.scale);
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    return { name: item.name, matrix: dummy.matrix.clone() };
  }));
  root.add(buildings);

  // scooters on the pads
  let scooterPool = null;
  if (library) {                  // one pool for all pads, `max` slots each; unused slots are scaled to 0
    const capacity = [...pads.values()].reduce((sum, pad) => sum + pad.max, 0);
    scooterPool = library.instancedMesh("scooter", capacity);
    let offset = 0;
    for (const pad of pads.values()) { pad.offset = offset; pad.shown = -1; offset += pad.max; }
    for (const mesh of scooterPool.children) mesh.count = capacity;
    root.add(scooterPool);
  } else {
    const scooterGeometry = new THREE.BoxGeometry(3.0, 1.8, 1.4);
    const scooterMaterial = material(PALETTE.scooterAccent);
    for (const pad of pads.values()) {
      const mesh = new THREE.InstancedMesh(scooterGeometry, scooterMaterial, pad.max);
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.count = 0;
      mesh.castShadow = true;
      root.add(mesh);
      pad.scooters = mesh;
    }
  }

  // filler houses and trees, instanced — kept off the roads and pads
  const roadBoxes = stripBoxes(strips);
  const padBoxes = [...pads.values()].map((pad) => ({ x: pad.x, z: pad.z, w: 44, d: 44 }));
  const fillerCount = 130;
  const treeCount = 120;
  const fillers = [];
  const trees = [];
  let attempts = 0;
  while (fillers.length < fillerCount && attempts < fillerCount * 40) {
    attempts += 1;
    const x = (random() - 0.5) * 1200;
    const z = (random() - 0.5) * 1200;
    const size = 5 + random() * 6;
    const candidate = { x, z, w: size * 1.6, d: size * 1.6 };
    if (roadBoxes.some((road) => boxesOverlap(candidate, road, 4))) continue;
    if (padBoxes.some((pad) => boxesOverlap(candidate, pad, 6))) continue;
    fillers.push({ x, z, size, height: 5 + random() * 8, turn: random() * Math.PI, pick: random() });
  }
  attempts = 0;
  while (trees.length < treeCount && attempts < treeCount * 40) {
    attempts += 1;
    const x = (random() - 0.5) * 1100;
    const z = (random() - 0.5) * 1100;
    const candidate = { x, z, w: 10, d: 10 };
    if (roadBoxes.some((road) => boxesOverlap(candidate, road, 2))) continue;
    if (padBoxes.some((pad) => boxesOverlap(candidate, pad, 4))) continue;
    trees.push({ x, z, y: 4 + random() * 2, scale: 0.7 + random() * 0.8, turn: random() * Math.PI, pick: random() });
  }

  if (library) {
    const houseScale = library.scale("building");
    addInstanced(root, library, fillers.map((item) => {
      const name = FILLER_HOUSES[Math.floor(item.pick * FILLER_HOUSES.length)];
      const factor = houseScale * HOUSE_GROW * (0.7 + (item.size - 5) / 6 * 0.5);
      dummy.position.set(item.x, 0, item.z);
      dummy.scale.setScalar(factor);
      dummy.rotation.set(0, item.turn, 0);
      dummy.updateMatrix();
      return { name, matrix: dummy.matrix.clone() };
    }));
    const treeScale = library.scale("tree");
    addInstanced(root, library, trees.map((item) => {
      const name = FILLER_TREES[Math.floor(item.pick * FILLER_TREES.length)];
      dummy.position.set(item.x, 0, item.z);
      dummy.scale.setScalar(treeScale * TREE_GROW * (0.8 + (item.scale - 0.7) / 0.8 * 0.5));
      dummy.rotation.set(0, item.turn, 0);
      dummy.updateMatrix();
      return { name, matrix: dummy.matrix.clone() };
    }));
  } else {
    const filler = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), material(PALETTE.wall2), fillerCount);
    fillers.forEach((item, index) => {
      dummy.position.set(item.x, 0, item.z);
      dummy.scale.set(item.size, item.height, item.size);
      dummy.rotation.y = item.turn;
      dummy.updateMatrix();
      filler.setMatrixAt(index, dummy.matrix);
    });
    filler.count = fillers.length;
    root.add(filler);
    const treeCrowns = new THREE.InstancedMesh(new THREE.ConeGeometry(4, 8, 6),
                                               material(PALETTE.treeCrown), treeCount);
    trees.forEach((item, index) => {
      dummy.position.set(item.x, item.y, item.z);
      dummy.scale.setScalar(item.scale);
      dummy.rotation.set(0, item.turn, 0);
      dummy.updateMatrix();
      treeCrowns.setMatrixAt(index, dummy.matrix);
    });
    treeCrowns.count = trees.length;
    root.add(treeCrowns);
  }

  // the timeline has no depot key: the vans start there, so frame 0 tells where it is
  const startVans = timeline.frames[0]?.vans || [];
  if (startVans.length) {
    const depot = makeDepot(library);
    depot.position.set(startVans[0].x * KM, GROUND_LEVELS.pad + 0.4, startVans[0].y * KM);
    root.add(depot);
  }

  // trucks: at least 1/3 of the median residential edge (and 30 units), bright colour, ground marker, path line
  const truckLength = Math.max(TRUCK_MIN_LENGTH, medianEdgeLength(timeline.edges, nodes, "residential") / 3);
  const truckScale = library
    ? truckLength / (library.bounds("truck").getSize(new THREE.Vector3()).z || TRUCK_MODEL_LENGTH)
    : truckLength / TRUCK_PRIMITIVE_LENGTH;
  const trucks = (timeline.frames[0]?.vans || []).map((van) => {
    const colors = library && library.vanColors.length ? library.vanColors : PALETTE.vanColors;
    const color = colors[van.id % colors.length];
    const truck = makeTruck(color, library);
    truck.scale.setScalar(truckScale);
    truck.position.set(van.x * KM, 0, van.y * KM);
    truck.userData.vanId = van.id;
    truck.userData.color = color;
    const path = makePathLine(color);
    root.add(path);
    truck.userData.pathLine = path;
    root.add(truck);
    return truck;
  });

  return { root, roadMeshes, barriers, laneMarks, pads, trucks, buildings, strips, roadBoxes, stripByEdge,
           scooterPool, library };
}

/** Median world length of the edges of one category (all edges when none match); 0 when there are none. */
export function medianEdgeLength(edges, nodes, category) {
  const lengths = (list) => list.map((edge) => {
    const u = nodes.get(edge.u), v = nodes.get(edge.v);
    return u && v ? Math.hypot(u.x - v.x, u.y - v.y) * KM : null;
  }).filter((value) => value !== null).sort((x, y) => x - y);
  let values = lengths(edges.filter((edge) => edge.category === category));
  if (!values.length) values = lengths(edges);
  return values.length ? values[Math.floor(values.length / 2)] : 0;
}

/** One InstancedMesh group per model name; `items` = [{name, matrix}] (instanced, merged per material). */
function addInstanced(parent, library, items) {
  const byName = new Map();
  for (const item of items) {
    if (!byName.has(item.name)) byName.set(item.name, []);
    byName.get(item.name).push(item.matrix);
  }
  for (const [name, matrices] of byName) {
    const group = library.instancedMesh(name, matrices.length);
    matrices.forEach((matrix, index) => {
      for (const mesh of group.children) mesh.setMatrixAt(index, matrix);
    });
    for (const mesh of group.children) { mesh.count = matrices.length; mesh.instanceMatrix.needsUpdate = true; }
    parent.add(group);
  }
}

/**
 * Show `count` scooters on a pad: instanced model slots (5 x 3 grid, Blender spacing) with the
 * shared pool, or the primitive per-pad mesh. Returns true when matrices changed (call flushPads).
 */
export function updatePadScooters(city, pad, count) {
  const shown = Math.max(0, Math.min(pad.max, count));
  if (city.scooterPool) {
    if (pad.shown === shown) return false;
    pad.shown = shown;
    const dummy = new THREE.Object3D();
    const scale = city.library.scale("scooter");
    const rows = Math.ceil(pad.max / PAD_COLS);
    for (let i = 0; i < pad.max; i += 1) {
      const column = i % PAD_COLS;
      const row = Math.floor(i / PAD_COLS);
      dummy.position.set(pad.x + (column - (PAD_COLS - 1) / 2) * PAD_SPACING[0], 0.3,
                         pad.z + (row - (rows - 1) / 2) * PAD_SPACING[1]);
      dummy.scale.setScalar(i < shown ? scale : 0);      // unused slots collapse to a point
      dummy.rotation.set(0, 0, 0);
      dummy.updateMatrix();
      for (const mesh of city.scooterPool.children) mesh.setMatrixAt(pad.offset + i, dummy.matrix);
    }
    return true;
  }
  const dummy = new THREE.Object3D();
  pad.scooters.count = shown;
  for (let i = 0; i < shown; i += 1) {
    dummy.position.set(pad.x - 8 + (i % 5) * 4, 3 + Math.floor(i / 5) * 2.2, pad.z - 4);
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    pad.scooters.setMatrixAt(i, dummy.matrix);
  }
  pad.scooters.instanceMatrix.needsUpdate = true;
  return false;
}

/** Upload pool matrices after updatePadScooters changed some. */
export function flushPadScooters(city) {
  if (!city.scooterPool) return;
  for (const mesh of city.scooterPool.children) mesh.instanceMatrix.needsUpdate = true;
}
