// Static 2D viewer for sim.json. No dependencies, no build step, no CDN.
//
// Data contract: docs/sim_json_format.md (produced by scripts/export_sim.py).
// Run from the repository root:
//     python -m http.server -d web 8000
// and open http://localhost:8000/ .
//
// Stage separation: data loading (loadManifest/loadRun) is independent from
// rendering (drawFrame), so stage 2 can swap fetch() for an API call and stage 4
// can swap the canvas for three.js without touching the controls.

const ROAD_COLORS = { center: "#8d8fa3", arterial: "#7b8aa6", residential: "#c2c7d0" };
const ROAD_WIDTH = { center: 4, arterial: 3, residential: 1.6 };
const ROAD_BLOCKED = "#e63946";
const ZONE_COLORS = {
  residential: "#4caf50", transport_hub: "#2196f3", university: "#9c27b0",
  business: "#ff9800", mall: "#e91e63", park: "#009688", nightlife: "#795548",
};
const VAN_COLORS = ["#e63946", "#1d3557", "#2a9d8f", "#f4a261", "#6a4c93", "#457b9d"];
const VAN_CAPACITY = 10;          // model constant, docs/benchmark_format.md
const BASE_MIN_PER_SEC = 2;       // at speed x1 the night plays in ~1 minute

const state = {
  sim: null,
  frames: [],
  t: 0,
  duration: 0,
  playing: true,
  speed: 4,
  lastTs: null,
  distanceKm: null,
};

function clock(minutes) {
  const total = 22 * 60 + Math.floor(minutes);
  const hour = Math.floor(total / 60) % 24;
  const minute = total % 60;
  return `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
}

async function loadManifest(url = "data/index.json") {
  try {
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) return null;
    const data = await response.json();
    return data && Array.isArray(data.runs) ? data : null;
  } catch (error) {
    console.warn("manifest not available:", error);
    return null;
  }
}

async function loadRun(url) {
  const response = await fetch(url, { cache: "no-cache" });
  if (!response.ok) throw new Error(`cannot load ${url}: HTTP ${response.status}`);
  const sim = await response.json();
  for (const key of ["meta", "nodes", "edges", "zones", "frames", "events"]) {
    if (!(key in sim)) throw new Error(`sim.json is missing "${key}"`);
  }
  if (!Array.isArray(sim.frames) || sim.frames.length === 0) {
    throw new Error("sim.json has no frames");
  }
  return sim;
}

function fitTransform(nodes, width, height, padding = 26) {
  const xs = nodes.map((node) => node.x);
  const ys = nodes.map((node) => node.y);
  const minX = Math.min(...xs), maxX = Math.max(...xs);
  const minY = Math.min(...ys), maxY = Math.max(...ys);
  const spanX = Math.max(maxX - minX, 1e-6);
  const spanY = Math.max(maxY - minY, 1e-6);
  const scale = Math.min((width - 2 * padding) / spanX, (height - 2 * padding) / spanY);
  const ox = padding + ((width - 2 * padding) - spanX * scale) / 2 - minX * scale;
  const oy = padding + ((height - 2 * padding) - spanY * scale) / 2 - minY * scale;
  return {
    scale,
    toX: (x) => x * scale + ox,
    toY: (y) => height - (y * scale + oy),
  };
}

function interpolate(frames, t) {
  const count = frames.length;
  if (count === 0) return { t: 0, vans: [], zones: {}, blocked: [] };
  let low = 0, high = count - 1;
  while (low < high) {
    const mid = (low + high + 1) >> 1;
    if (frames[mid].t <= t) low = mid; else high = mid - 1;
  }
  const a = frames[low];
  const b = frames[Math.min(low + 1, count - 1)];
  const span = b.t - a.t;
  const k = span > 0 ? Math.min(1, Math.max(0, (t - a.t) / span)) : 0;

  const vans = a.vans.map((van, index) => {
    const next = b.vans[index] || van;
    return {
      id: van.id,
      x: van.x + (next.x - van.x) * k,
      y: van.y + (next.y - van.y) * k,
      load: k < 0.5 ? van.load : next.load,
      state: k < 0.5 ? van.state : next.state,
    };
  });

  const zones = {};
  for (const node of Object.keys(a.zones)) {
    const start = a.zones[node];
    const end = b.zones[node] ?? start;
    zones[node] = start + (end - start) * k;
  }
  return { t, vans, zones, blocked: a.blocked || [] };
}

function drawFrame(ctx, sim, frameIdx) {
  const canvas = ctx.canvas;
  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || canvas.width;
  const height = canvas.clientHeight || canvas.height;
  if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const frames = sim.frames;
  const idx = Math.max(0, Math.min(frameIdx | 0, frames.length - 1));
  const frame = frames[idx];
  const tr = fitTransform(sim.nodes, width, height);
  const nodeById = new Map(sim.nodes.map((node) => [node.id, node]));
  const blocked = new Set((frame.blocked || []).map(([u, v]) => (u < v ? `${u}-${v}` : `${v}-${u}`)));

  ctx.lineCap = "round";
  for (const edge of sim.edges) {
    const a = nodeById.get(edge.u);
    const b = nodeById.get(edge.v);
    if (!a || !b) continue;
    const key = edge.u < edge.v ? `${edge.u}-${edge.v}` : `${edge.v}-${edge.u}`;
    const isBlocked = blocked.has(key);
    ctx.strokeStyle = isBlocked ? ROAD_BLOCKED : (ROAD_COLORS[edge.category] || "#b9c0cc");
    ctx.lineWidth = isBlocked ? 3.2 : (ROAD_WIDTH[edge.category] || 2);
    ctx.beginPath();
    ctx.moveTo(tr.toX(a.x), tr.toY(a.y));
    ctx.lineTo(tr.toX(b.x), tr.toY(b.y));
    ctx.stroke();
  }

  const zoneMeta = new Map(sim.zones.map((zone) => [zone.node, zone]));
  ctx.font = "10px -apple-system, BlinkMacSystemFont, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (const [nodeKey, current] of Object.entries(frame.zones || {})) {
    const nodeId = Number(nodeKey);
    const node = nodeById.get(nodeId);
    if (!node) continue;
    const meta = zoneMeta.get(nodeId);
    const x = tr.toX(node.x);
    const y = tr.toY(node.y);
    ctx.fillStyle = ZONE_COLORS[meta ? meta.type : ""] || "#90a4ae";
    ctx.beginPath();
    ctx.arc(x, y, 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(0,0,0,0.35)";
    ctx.lineWidth = 1;
    ctx.stroke();
    if (meta) {
      const label = `${Math.round(current)}/${meta.target}`;
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "rgba(0,0,0,0.65)";
      ctx.strokeText(label, x, y - 11);
      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, x, y - 11);
    }
  }

  if (sim.depot && nodeById.has(sim.depot)) {
    const depot = nodeById.get(sim.depot);
    const x = tr.toX(depot.x);
    const y = tr.toY(depot.y);
    ctx.fillStyle = "#111827";
    ctx.fillRect(x - 6, y - 6, 12, 12);
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(x - 6, y - 6, 12, 12);
  }

  for (const van of frame.vans) {
    const x = tr.toX(van.x);
    const y = tr.toY(van.y);
    const color = VAN_COLORS[van.id % VAN_COLORS.length];
    const w = 16, h = 12, r = 4;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x - w / 2, y - h / 2, w, h, r);
    ctx.fill();
    ctx.strokeStyle = "rgba(0,0,0,0.55)";
    ctx.lineWidth = 1;
    ctx.stroke();
    const label = `${van.load}/${VAN_CAPACITY}`;
    ctx.lineWidth = 2.5;
    ctx.strokeStyle = "rgba(0,0,0,0.65)";
    ctx.strokeText(label, x, y - 12);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(label, x, y - 12);
  }
}

// ------------------------------------------------------------------ controls

const els = {};

function duration(sim) {
  return sim.frames.length ? sim.frames[sim.frames.length - 1].t : 0;
}

function estimateDistanceKm(sim) {
  let total = 0;
  for (let i = 1; i < sim.frames.length; i += 1) {
    const prev = sim.frames[i - 1].vans;
    const next = sim.frames[i].vans;
    for (let k = 0; k < Math.min(prev.length, next.length); k += 1) {
      total += Math.hypot(next[k].x - prev[k].x, next[k].y - prev[k].y);
    }
  }
  return total;
}

function setSim(sim, run = null) {
  state.sim = sim;
  state.frames = sim.frames;
  state.duration = duration(sim);
  state.t = 0;
  state.playing = true;
  state.distanceKm = run && Number.isFinite(run.total_distance_km)
    ? run.total_distance_km
    : estimateDistanceKm(sim);
  els.slider.max = String(state.duration);
  els.slider.value = "0";
  els.play.textContent = "Pause";
  els.makespan.textContent = Number.isFinite(sim.meta?.makespan_min)
    ? `${sim.meta.makespan_min.toFixed(1)} min`
    : "—";
  els.distance.textContent = `${state.distanceKm.toFixed(1)} km`;
}

function frameIndexAt(frames, t) {
  let low = 0, high = frames.length - 1;
  while (low < high) {
    const mid = (low + high + 1) >> 1;
    if (frames[mid].t <= t) low = mid; else high = mid - 1;
  }
  return low;
}

function updatePanel(frame, index) {
  if (!state.sim) return;
  els.clock.textContent = clock(state.t);
  els.timeText.textContent = `${state.t.toFixed(1)} / ${state.duration.toFixed(1)} min`;
  els.frameText.textContent = `${index + 1}/${state.frames.length}`;

  els.vans.innerHTML = "";
  for (const van of frame.vans) {
    const item = document.createElement("li");
    const dot = document.createElement("span");
    dot.className = "dot";
    dot.style.background = VAN_COLORS[van.id % VAN_COLORS.length];
    item.appendChild(dot);
    item.appendChild(document.createTextNode(`van ${van.id}: ${van.load}/${VAN_CAPACITY} ${van.state}`));
    els.vans.appendChild(item);
  }

  const lines = [];
  for (const event of state.sim.events || []) {
    if (event.t <= state.t) lines.push(`${clock(event.t)} block ${event.u}-${event.v}`);
  }
  for (const replan of state.sim.replans || []) {
    if (replan.t <= state.t) lines.push(`${clock(replan.t)} van ${replan.van} replans (${Number(replan.ms).toFixed(2)} ms)`);
  }
  lines.sort();
  els.log.textContent = lines.slice(-9).join("\n") || "no events yet";
}

function render() {
  if (!state.sim || !els.ctx) return;
  const frame = interpolate(state.frames, state.t);
  drawFrame(els.ctx, { ...state.sim, frames: [frame] }, 0);
  updatePanel(frame, frameIndexAt(state.frames, state.t));
}

function tick(timestamp) {
  if (state.lastTs !== null && state.playing && state.sim) {
    const dt = Math.min(0.1, (timestamp - state.lastTs) / 1000);
    state.t += dt * state.speed * BASE_MIN_PER_SEC;
    if (state.t >= state.duration) {
      state.t = state.duration;
      state.playing = false;
      els.play.textContent = "Play";
    }
    els.slider.value = String(state.t);
  }
  state.lastTs = timestamp;
  render();
  window.requestAnimationFrame(tick);
}

async function openFile(file) {
  const text = await file.text();
  const sim = JSON.parse(text);
  for (const key of ["meta", "nodes", "edges", "zones", "frames", "events"]) {
    if (!(key in sim)) throw new Error(`file is missing "${key}"`);
  }
  setSim(sim, null);
  els.select.value = "";
}

async function init() {
  els.canvas = document.getElementById("map");
  els.ctx = els.canvas.getContext("2d");
  els.select = document.getElementById("run-select");
  els.file = document.getElementById("file-input");
  els.play = document.getElementById("play-btn");
  els.speed = document.getElementById("speed");
  els.slider = document.getElementById("time-slider");
  els.clock = document.getElementById("clock");
  els.timeText = document.getElementById("time-text");
  els.makespan = document.getElementById("makespan");
  els.distance = document.getElementById("distance");
  els.frameText = document.getElementById("frame-text");
  els.vans = document.getElementById("vans");
  els.log = document.getElementById("log");

  state.speed = Number(els.speed.value) || 4;
  els.speed.addEventListener("change", () => { state.speed = Number(els.speed.value) || 4; });
  els.play.addEventListener("click", () => {
    if (!state.sim) return;
    state.playing = !state.playing;
    els.play.textContent = state.playing ? "Pause" : "Play";
  });
  els.slider.addEventListener("input", () => {
    state.t = Number(els.slider.value);
    state.playing = false;
    els.play.textContent = "Play";
  });
  els.canvas.addEventListener("click", () => {
    if (!state.sim) return;
    state.playing = !state.playing;
    els.play.textContent = state.playing ? "Pause" : "Play";
  });
  els.file.addEventListener("change", async () => {
    const file = els.file.files && els.file.files[0];
    if (!file) return;
    try {
      await openFile(file);
    } catch (error) {
      console.error(error);
      els.log.textContent = String(error);
    }
  });

  const manifest = await loadManifest();
  if (manifest) {
    els.select.innerHTML = "";
    for (const run of manifest.runs) {
      const option = document.createElement("option");
      option.value = run.file;
      const makespan = Number.isFinite(run.makespan_min) ? run.makespan_min.toFixed(1) : "?";
      option.textContent = `${run.bench} · ${run.algo} · ${makespan} min`;
      els.select.appendChild(option);
    }
    els.select.addEventListener("change", async () => {
      const run = manifest.runs.find((item) => item.file === els.select.value);
      if (!run) return;
      try {
        setSim(await loadRun(`data/${run.file}`), run);
      } catch (error) {
        console.error(error);
        els.log.textContent = String(error);
      }
    });
    const first = manifest.runs[0];
    if (first) {
      try {
        setSim(await loadRun(`data/${first.file}`), first);
      } catch (error) {
        console.warn("could not load the first run:", error);
      }
    }
  } else {
    els.select.innerHTML = '<option value="">— no data/index.json —</option>';
    els.log.textContent = "manifest not found; open a sim.json file instead";
  }

  window.requestAnimationFrame(tick);
}

if (typeof window !== "undefined") {
  window.viewer = { loadManifest, loadRun, fitTransform, drawFrame, interpolate, state };
}

if (typeof document !== "undefined") {
  init().catch((error) => {
    console.error(error);
    const log = document.getElementById("log");
    if (log) log.textContent = String(error);
  });
}
