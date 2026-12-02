// App shell: state machine (no scenario → scenario → plan → timeline), UI wiring,
// playback and live road blocks. Contract: docs/web_api.md.

import * as api from "./api.js";
import { mount as mount2d } from "./view2d.js";

const state = {
  live: false,
  manifest: null,
  scenario: null,
  plan: null,
  timeline: null,
  algo: "Greedy",
  seed: 0,
  budget: "fast",
  speed: 4,
  playing: false,
  t: 0,
  duration: 0,
  busy: false,
  viewKind: "2d",
};

let view = null;              // the active view (one of the two panes below)
let view2d = null;            // mounted once, shown/hidden, never re-mounted
let view3d = null;
let pane2d = null;
let pane3d = null;
let minimap = null;           // 2D view in a corner overlay while the 3D view is active
let markerKey = "";
const els = {};

const $ = (id) => document.getElementById(id);

function clock(minutes) {
  const total = 22 * 60 + Math.floor(minutes);
  return `${String(Math.floor(total / 60) % 24).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

function log(message) {
  const line = `[${new Date().toLocaleTimeString()}] ${message}`;
  els.log.textContent = `${line}\n${els.log.textContent}`.split("\n").slice(0, 12).join("\n");
}

function setBusy(busy, button = null) {
  state.busy = busy;
  if (busy) state.busyButton = button;
  for (const button of [els.generate, els.solve, els.compare]) {
    if (!button) continue;
    button.disabled = busy || !state.live;
    button.classList.toggle("busy", busy && button === state.busyButton);
  }
  if (!busy) state.busyButton = null;
  syncPlayDisabled();
}

function syncPlayDisabled() {
  if (els.play) els.play.disabled = state.busy || !state.timeline;
  if (els.playbackHint) els.playbackHint.hidden = !(state.scenario && !state.timeline);
}

/** Forget the previous run (timeline, metrics, compare table); the city on screen stays. */
function resetRun() {
  state.plan = null;
  state.timeline = null;
  state.playing = false;
  state.t = 0;
  state.duration = 0;
  els.time.max = "1";
  for (const el of [els.mMakespan, els.mDistance, els.mReplans, els.mBalanced]) el.textContent = "—";
  els.compareTable.innerHTML = "";
  updatePlayback();
}

function setStatus(live) {
  state.live = live;
  els.status.textContent = live ? "Live API" : "Demo mode";
  els.status.className = `badge ${live ? "live" : "demo"}`;
}

function setTimeline(timeline, keepTime = false) {
  state.timeline = timeline;
  state.duration = timeline.frames?.length ? timeline.frames[timeline.frames.length - 1].t : 0;
  state.t = keepTime ? Math.min(state.t, state.duration) : 0;
  if (view) view.load(timeline);
  if (minimap) minimap.load(timeline);
  els.time.max = String(state.duration);
  els.time.value = String(state.t);
  if (timeline.meta) {
    els.mMakespan.textContent = Number.isFinite(timeline.meta.makespan_min)
      ? `${timeline.meta.makespan_min.toFixed(2)} min` : "—";
  }
  updatePlayback();
}

function setViewTime(minutes) {
  if (view) view.setTime(minutes);
  if (minimap) minimap.setTime(minutes);
}

function showMinimap() {
  els.minimap.hidden = false;
  els.stage.classList.add("minimap-on");
  if (minimap) return;
  minimap = mount2d(els.minimapView, { minimap: true });
  minimap.onRoadClick(onRoadClick);
  minimap.onPick(({ x, y }) => { if (view && view.flyTo) view.flyTo(x, y); });
  if (state.timeline) minimap.load(state.timeline);
  minimap.setTime(state.t);
}

function hideMinimap() {
  // mounted once with the 3D view: hiding the panel must not re-mount or dispose it
  markerKey = "";
  els.minimap.hidden = true;
  els.stage.classList.remove("minimap-on");
}

function syncMarker() {
  if (!minimap || !view || !view.getCameraInfo || !state.timeline) return;
  const info = view.getCameraInfo();
  const key = `${info.x.toFixed(2)},${info.y.toFixed(2)},${info.dir.toFixed(2)}`;
  if (key === markerKey) return;
  markerKey = key;
  minimap.setMarker(info);
}

function updatePlayback() {
  if (!els.clock) return;
  els.clock.textContent = clock(state.t);
  els.timeText.textContent = `${state.t.toFixed(1)} / ${state.duration.toFixed(1)} min`;
  els.time.value = String(state.t);
  els.playLabel.textContent = state.playing ? "Pause" : "Play";
  els.play.classList.toggle("playing", state.playing);
  syncPlayDisabled();
}

function showMetrics(metrics) {
  if (!metrics) return;
  if (metrics.makespan_min !== undefined) els.mMakespan.textContent = `${metrics.makespan_min.toFixed(2)} min`;
  if (metrics.total_distance_km !== undefined) els.mDistance.textContent = `${metrics.total_distance_km.toFixed(2)} km`;
  if (metrics.replans !== undefined) els.mReplans.textContent = String(metrics.replans);
  if (metrics.balanced !== undefined) els.mBalanced.textContent = metrics.balanced ? "yes" : "no";
}

function renderCompare(results) {
  const best = Math.min(...results.map((row) => row.metrics.makespan_min));
  const rows = results.map((row) => {
    const m = row.metrics;
    return `<tr class="${m.makespan_min === best ? "best" : ""}">
      <td>${row.algo}</td><td>${m.makespan_min.toFixed(1)}</td>
      <td>${m.total_distance_km.toFixed(1)}</td><td>${m.runtime_ms.toFixed(0)}</td>
      <td>${row.sim_makespan_min.toFixed(1)}</td></tr>`;
  }).join("");
  els.compareTable.innerHTML = `<table><thead><tr>
    <th>algo</th><th>makespan</th><th>distance</th><th>ms</th><th>sim</th>
  </tr></thead><tbody>${rows}</tbody></table>`;
}

function params() {
  return {
    rows: Number(els.rows.value), cols: Number(els.cols.value),
    zones: Number(els.zones.value), vans: Number(els.vans.value),
    scooters: Number(els.scooters.value), imbalance: Number(els.imbalance.value),
    blocks: Number(els.blocks.value), seed: Number(els.seed.value),
  };
}

async function onGenerate() {
  if (!state.live) return log("generate needs the live API");
  setBusy(true, els.generate);
  try {
    const { scenario, summary } = await api.generate(params());
    state.scenario = scenario;
    resetRun();
    log(`generated city: ${summary.nodes} nodes, ${summary.zones} zones, ${summary.vans} vans, ${summary.to_move} scooters to move`);
  } catch (error) {
    log(`generate failed: ${error.message}${error.field ? ` (${error.field})` : ""}`);
  } finally {
    setBusy(false);
  }
}

async function onSolve() {
  if (!state.scenario || !state.live) return log("generate or load a city first (live API)");
  setBusy(true, els.solve);
  try {
    const solved = await api.solve(state.scenario, els.algo.value, Number(els.seed.value), els.budget.value);
    state.plan = solved.plan;
    showMetrics(solved.metrics);
    if (!solved.metrics.valid) log(`plan is invalid: ${solved.metrics.errors.join("; ")}`);
    const simulated = await api.simulate(state.scenario, state.plan, [],
                                         els.reoptimize.checked, 0.5);
    setTimeline(simulated.timeline);
    showMetrics(simulated.metrics);
    log(`solved with ${els.algo.value}: ${solved.metrics.makespan_min} min, ${solved.metrics.total_distance_km} km`);
  } catch (error) {
    log(`solve failed: ${error.message}${error.field ? ` (${error.field})` : ""}`);
  } finally {
    setBusy(false);
  }
}

async function onCompare() {
  if (!state.scenario || !state.live) return log("generate or load a city first (live API)");
  setBusy(true, els.compare);
  try {
    const result = await api.compare(state.scenario, ["Greedy", "SA", "GA", "Hybrid"],
                                     Number(els.seed.value), els.budget.value);
    renderCompare(result.results);
    log("compared all four algorithms");
  } catch (error) {
    log(`compare failed: ${error.message}${error.field ? ` (${error.field})` : ""}`);
  } finally {
    setBusy(false);
  }
}

async function onRoadClick({ u, v, t }) {
  if (!state.live) return log("live road blocks need the live API");
  if (!state.scenario || !state.plan) return log("solve a plan before blocking roads");
  setBusy(true);
  try {
    const simulated = await api.simulate(state.scenario, state.plan,
                                         [{ t, type: "block_edge", u, v }],
                                         els.reoptimize.checked, 0.5);
    state.t = t;
    setTimeline(simulated.timeline, true);
    showMetrics(simulated.metrics);
    log(`blocked ${u}-${v} at ${clock(t)}: ${simulated.metrics.replans} replans`);
  } catch (error) {
    log(`block rejected: ${error.message}${error.field ? ` (${error.field})` : ""}`);
  } finally {
    setBusy(false);
  }
}

async function loadLiveBenchmark(id) {
  setBusy(true);
  try {
    state.scenario = await api.loadBenchmark(id);
    resetRun();
    log(`loaded benchmark ${id}`);
  } catch (error) {
    log(`load failed: ${error.message}`);
  } finally {
    setBusy(false);
  }
}

async function loadDemoRun(run) {
  try {
    const timeline = await api.loadDemoTimeline(run.file);
    state.scenario = null;
    state.plan = null;
    setTimeline(timeline);
    if (run.makespan_min) els.mMakespan.textContent = `${run.makespan_min.toFixed(1)} min`;
    if (run.total_distance_km) els.mDistance.textContent = `${run.total_distance_km.toFixed(1)} km`;
    log(`demo run ${run.id} (${run.bench} · ${run.algo})`);
  } catch (error) {
    log(`demo load failed: ${error.message}`);
  }
}

/** Both panes are mounted once (2D eagerly, 3D when its module loads) and switched by display. */
function showView(kind) {
  const next = kind === "3d" && view3d ? view3d : view2d;
  if (!next) return;
  const nextKind = next === view3d && view3d ? "3d" : "2d";
  if (pane2d) pane2d.style.display = nextKind === "2d" ? "block" : "none";
  if (pane3d) pane3d.style.display = nextKind === "3d" ? "block" : "none";
  view = next;
  state.viewKind = nextKind;
  if (nextKind === "3d") showMinimap(); else hideMinimap();
  for (const button of els.viewToggle.querySelectorAll("button")) {
    button.classList.toggle("active", button.dataset.view === nextKind);
  }
  if (state.timeline) view.load(state.timeline);
  setViewTime(state.t);
  view.resize?.();
}

function switchView(kind) {
  showView(kind);
}

/** One pane per view inside #view: both are absolute, so neither can push the other. */
function makePane(className) {
  const pane = document.createElement("div");
  pane.className = `view-pane ${className}`;
  els.view.appendChild(pane);
  return pane;
}

function mountViews() {
  pane2d = makePane("view-pane-2d");
  view2d = mount2d(pane2d);
  view2d.onRoadClick(onRoadClick);
  pane3d = makePane("view-pane-3d");
  pane3d.style.display = "none";
  return import("./view3d.js").then((module) => {
    view3d = module.mount(pane3d);
    view3d.onRoadClick(onRoadClick);
    showView("3d");                       // default: 3D main view + 2D minimap
  }).catch((error) => {
    console.error("3D view failed:", error);
    log(`3D view failed: ${error?.message ?? error}`);
    showView("2d");                       // no WebGL: the 2D view is still usable
  });
}

function disposeViews() {
  for (const instance of [view2d, view3d, minimap]) instance?.dispose?.();
  view2d = view3d = minimap = view = null;
}

function tick(timestamp) {
  if (state.lastTs !== undefined && state.playing && state.timeline) {
    const dt = Math.min(0.1, (timestamp - state.lastTs) / 1000);
    state.t += dt * state.speed * 2;
    if (state.t >= state.duration) {
      state.t = state.duration;
      state.playing = false;
    }
    setViewTime(state.t);
    updatePlayback();
  }
  state.lastTs = timestamp;
  syncMarker();
  requestAnimationFrame(tick);
}

async function init() {
  for (const id of ["status", "rows", "cols", "zones", "vans", "scooters", "blocks",
                    "imbalance", "imbalance-value", "seed", "dice", "generate",
                    "load-select", "algo", "budget", "solve", "compare", "play",
                    "speed", "reoptimize", "time", "clock", "time-text", "m-makespan",
                    "m-distance", "m-replans", "m-balanced", "compare-table", "log",
                    "view", "view-toggle", "minimap", "minimap-view", "minimap-expand",
                    "stage", "play-label", "playback-hint"]) {
    els[id.replace(/-([a-z])/g, (_, ch) => ch.toUpperCase())] = $(id);
  }

  els.viewToggle.hidden = true;
  mountViews().then(() => { els.viewToggle.hidden = false; });
  window.addEventListener("pagehide", disposeViews);

  els.imbalance.addEventListener("input", () => { els.imbalanceValue.textContent = Number(els.imbalance.value).toFixed(2); });
  els.dice.addEventListener("click", () => { els.seed.value = String(Math.floor(Math.random() * 100000)); });
  els.generate.addEventListener("click", onGenerate);
  els.solve.addEventListener("click", onSolve);
  els.compare.addEventListener("click", onCompare);
  els.play.addEventListener("click", () => {
    if (!state.timeline) return;
    state.playing = !state.playing;
    updatePlayback();
  });
  els.minimapExpand.addEventListener("click", () => switchView("2d"));
  els.speed.addEventListener("change", () => { state.speed = Number(els.speed.value) || 4; });
  els.time.addEventListener("input", () => {
    state.t = Number(els.time.value);
    state.playing = false;
    setViewTime(state.t);
    updatePlayback();
  });
  for (const button of els.viewToggle.querySelectorAll("button")) {
    button.addEventListener("click", () => switchView(button.dataset.view));
  }
  document.addEventListener("keydown", (event) => {
    if (event.target instanceof HTMLInputElement || event.target instanceof HTMLSelectElement) return;
    if (event.code === "Space") {
      event.preventDefault();
      state.playing = !state.playing && Boolean(state.timeline);
      updatePlayback();
    } else if (event.key === "ArrowRight") {
      state.t = Math.min(state.duration, state.t + 1); setViewTime(state.t); updatePlayback();
    } else if (event.key === "ArrowLeft") {
      state.t = Math.max(0, state.t - 1); setViewTime(state.t); updatePlayback();
    } else if (["1", "2", "3", "4"].includes(event.key)) {
      els.algo.selectedIndex = Number(event.key) - 1;
    } else if (event.key.toLowerCase() === "b") {
      switchView(state.viewKind === "2d" ? "3d" : "2d");
    }
  });

  try {
    await api.health();
    setStatus(true);
    const list = (await api.benchmarks()).benchmarks;
    els.loadSelect.innerHTML = '<option value="">Load benchmark ▾</option>';
    for (const bench of list) {
      const option = document.createElement("option");
      option.value = bench.id;
      option.textContent = `${bench.id} · ${bench.nodes} nodes · ${bench.vans} vans`;
      option.dataset.kind = "live";
      els.loadSelect.appendChild(option);
    }
    els.loadSelect.addEventListener("change", () => {
      const value = els.loadSelect.value;
      if (value) loadLiveBenchmark(value);
    });
  } catch {
    setStatus(false);
    const hint = document.createElement("span");
    hint.className = "hint";
    hint.textContent = "Start `python scripts/serve.py` for generation";
    els.status.insertAdjacentElement("afterend", hint);
    els.generate.disabled = true;
    els.solve.disabled = true;
    els.compare.disabled = true;
    els.reoptimize.disabled = true;
    state.manifest = await api.loadManifest();
    els.loadSelect.innerHTML = '<option value="">Load demo run ▾</option>';
    for (const run of state.manifest?.runs || []) {
      const option = document.createElement("option");
      option.value = run.file;
      option.textContent = `${run.bench} · ${run.algo} · ${run.makespan_min?.toFixed(1) ?? "?"} min`;
      els.loadSelect.appendChild(option);
    }
    els.loadSelect.addEventListener("change", () => {
      const run = (state.manifest?.runs || []).find((item) => item.file === els.loadSelect.value);
      if (run) loadDemoRun(run);
    });
    if (state.manifest?.runs?.length) loadDemoRun(state.manifest.runs[0]);
  }

  requestAnimationFrame(tick);
}

init().catch((error) => {
  const log = document.getElementById("log");
  if (log) log.textContent = String(error);
});
