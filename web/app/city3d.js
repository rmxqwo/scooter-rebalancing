// Procedural low-poly city for the browser 3D view.
// Units: 1 three.js unit = 10 m (1 km = 100 units), buildings scaled ×4–6 for
// readability. Palette follows agent/BLENDER_WORKER.md §3.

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

const ZONE_ASSET = {
  residential: "apartments",
  business: "office_tower",
  mall: "mall",
  university: "university",
  transport_hub: "station",
  nightlife: "cafe",
  park: "park",
};

const ROAD_WIDTH = { center: 9, arterial: 7, residential: 5 };

function material(color, options = {}) {
  return new THREE.MeshStandardMaterial({
    color, flatShading: true, roughness: 0.85, metalness: 0.05, ...options,
  });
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

export function makeTruck(color) {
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
  truck.userData.cargo = stack;
  return truck;
}

export function makeDepot() {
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

// ------------------------------------------------------------------- city

function seeded(seed) {
  let value = (seed || 0) + 1;
  return () => {
    value = (value * 16807) % 2147483647;
    return (value - 1) / 2147483646;
  };
}

export function buildCity(timeline, { seed = 0 } = {}) {
  const random = seeded(seed);
  const root = new THREE.Group();
  const nodes = new Map(timeline.nodes.map((node) => [node.id, node]));

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000),
                                material(PALETTE.ground, { roughness: 1 }));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  root.add(ground);

  const roadMeshes = [];
  const barriers = [];
  const laneMarks = [];
  for (const edge of timeline.edges) {
    const a = nodes.get(edge.u);
    const b = nodes.get(edge.v);
    if (!a || !b) continue;
    const ax = a.x * KM, az = a.y * KM, bx = b.x * KM, bz = b.y * KM;
    const length = Math.hypot(bx - ax, bz - az);
    const width = ROAD_WIDTH[edge.category] || 6;
    const road = new THREE.Mesh(new THREE.BoxGeometry(length, 0.3, width),
                                material(PALETTE.road));
    road.position.set((ax + bx) / 2, 0.16, (az + bz) / 2);
    road.rotation.y = -Math.atan2(bz - az, bx - ax);
    road.receiveShadow = true;
    road.userData = { u: edge.u, v: edge.v, baseColor: PALETTE.road };
    root.add(road);
    roadMeshes.push(road);

    const barrier = new THREE.Group();
    barrier.add(box(width + 2, 2.4, 1.2, PALETTE.barrier));
    barrier.position.set((ax + bx) / 2, 0.4, (az + bz) / 2);
    barrier.rotation.y = road.rotation.y + Math.PI / 2;
    barrier.visible = false;
    root.add(barrier);
    barriers.push(barrier);

    if (edge.category !== "residential") {
      const lane = new THREE.Mesh(new THREE.BoxGeometry(length * 0.86, 0.06, 0.35),
                                  material(PALETTE.lane));
      lane.position.copy(road.position);
      lane.position.y = 0.35;
      lane.rotation.y = road.rotation.y;
      laneMarks.push(lane);
      root.add(lane);
    }
  }

  const pads = new Map();
  const buildings = new THREE.Group();
  for (const zone of timeline.zones) {
    const node = nodes.get(zone.node);
    if (!node) continue;
    const x = node.x * KM, z = node.y * KM;

    const pad = new THREE.Mesh(new THREE.CylinderGeometry(16, 16, 0.6, 24),
                               material(PALETTE.pavement));
    pad.position.set(x, 0.3, z);
    pad.receiveShadow = true;
    root.add(pad);

    const ring = new THREE.Mesh(new THREE.TorusGeometry(15, 0.9, 8, 32),
                                material(PALETTE.ringBalanced));
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(x, 0.75, z);
    root.add(ring);

    const building = makeZoneBuilding(zone.type);
    building.position.set(x, 0, z);
    building.scale.setScalar(4 + random() * 2);
    building.position.y = 0.6;
    buildings.add(building);

    pads.set(zone.node, { ring, count: 0, max: Math.max(10, zone.target + 8), x, z });
  }
  root.add(buildings);

  // instanced scooters on the pads
  const scooterGeometry = new THREE.BoxGeometry(2.2, 1.4, 1.0);
  const scooterMaterial = material(PALETTE.scooterAccent);
  for (const pad of pads.values()) {
    const mesh = new THREE.InstancedMesh(scooterGeometry, scooterMaterial, pad.max);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    mesh.count = 0;
    root.add(mesh);
    pad.scooters = mesh;
  }

  // filler houses and trees, instanced
  const fillerCount = 160;
  const fillerGeometry = new THREE.BoxGeometry(1, 1, 1);
  const filler = new THREE.InstancedMesh(fillerGeometry, material(PALETTE.wall2), fillerCount);
  const dummy = new THREE.Object3D();
  let placed = 0;
  while (placed < fillerCount) {
    const x = (random() - 0.5) * 1200;
    const z = (random() - 0.5) * 1200;
    let tooClose = false;
    for (const node of timeline.nodes) {
      if (Math.hypot(x - node.x * KM, z - node.y * KM) < 28) { tooClose = true; break; }
    }
    if (tooClose) continue;
    dummy.position.set(x, 0, z);
    dummy.scale.set(6 + random() * 10, 5 + random() * 12, 6 + random() * 10);
    dummy.rotation.y = random() * Math.PI;
    dummy.updateMatrix();
    filler.setMatrixAt(placed, dummy.matrix);
    placed += 1;
  }
  root.add(filler);

  const treeCount = 140;
  const treeCrowns = new THREE.InstancedMesh(new THREE.ConeGeometry(4, 8, 6),
                                             material(PALETTE.treeCrown), treeCount);
  for (let i = 0; i < treeCount; i += 1) {
    const x = (random() - 0.5) * 1100;
    const z = (random() - 0.5) * 1100;
    dummy.position.set(x, 4 + random() * 2, z);
    dummy.scale.setScalar(0.7 + random() * 0.8);
    dummy.rotation.set(0, random() * Math.PI, 0);
    dummy.updateMatrix();
    treeCrowns.setMatrixAt(i, dummy.matrix);
  }
  root.add(treeCrowns);

  const depotNode = timeline.depot ? nodes.get(timeline.depot) : null;
  if (depotNode) {
    const depot = makeDepot();
    depot.position.set(depotNode.x * KM, 0.4, depotNode.y * KM);
    root.add(depot);
  }

  const trucks = (timeline.frames[0]?.vans || []).map((van) => {
    const color = PALETTE.vanColors[van.id % PALETTE.vanColors.length];
    const truck = makeTruck(color);
    truck.position.set(van.x * KM, 0, van.y * KM);
    truck.userData.vanId = van.id;
    root.add(truck);
    return truck;
  });

  return { root, roadMeshes, barriers, laneMarks, pads, trucks };
}
