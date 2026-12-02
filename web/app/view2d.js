// 2D canvas view. Implements the contract interface:
//   mount(container) -> {load, setTime, onRoadClick, resize, dispose}
// Data: a Timeline (docs/sim_json_format.md / docs/web_api.md).

const ROAD_COLORS = { center: "#8d8fa3", arterial: "#7b8aa6", residential: "#c2c7d0" };
const ROAD_WIDTH = { center: 4, arterial: 3, residential: 1.6 };
const ZONE_COLORS = {
  residential: "#4caf50", transport_hub: "#2196f3", university: "#9c27b0",
  business: "#ff9800", mall: "#e91e63", park: "#009688", nightlife: "#795548",
};
const VAN_COLORS = ["#e63946", "#1d3557", "#2a9d8f", "#f4a261", "#6a4c93", "#457b9d"];
const VAN_CAPACITY = 10;
const PADDING = 28;
const HIT_PX = 8;

function clock(minutes) {
  const total = 22 * 60 + Math.floor(minutes);
  return `${String(Math.floor(total / 60) % 24).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

export function mount(container) {
  const canvas = document.createElement("canvas");
  canvas.tabIndex = 0;
  container.appendChild(canvas);
  const ctx = canvas.getContext("2d");

  let timeline = null;
  let time = 0;
  let clickHandler = null;
  let zoom = 1;
  let panX = 0;
  let panY = 0;
  let drag = null;
  let transform = { scale: 1, ox: PADDING, oy: PADDING };

  const nodeById = () => new Map((timeline?.nodes || []).map((node) => [node.id, node]));

  function size() {
    const dpr = window.devicePixelRatio || 1;
    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { width, height };
  }

  function fit() {
    const { width, height } = size();
    const nodes = timeline?.nodes || [];
    if (!nodes.length) return;
    const xs = nodes.map((n) => n.x);
    const ys = nodes.map((n) => n.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const spanX = Math.max(maxX - minX, 1e-6);
    const spanY = Math.max(maxY - minY, 1e-6);
    const scale = Math.min((width - 2 * PADDING) / spanX, (height - 2 * PADDING) / spanY);
    transform = { scale, ox: PADDING - minX * scale, oy: height - PADDING + minY * scale };
    zoom = 1;
    panX = panY = 0;
  }

  function toScreen(x, y) {
    const { width, height } = size();
    const s = transform.scale * zoom;
    return [x * s + transform.ox + panX,
            height - (y * s + transform.oy) + panY];
  }

  function toWorld(px, py) {
    const { width, height } = size();
    const s = transform.scale * zoom;
    return [(px - transform.ox - panX) / s,
            (height - (py - panY) - transform.oy) / s];
  }

  function frameAt(t) {
    const frames = timeline?.frames || [];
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
      return { id: van.id,
               x: van.x + (next.x - van.x) * k,
               y: van.y + (next.y - van.y) * k,
               load: k < 0.5 ? van.load : next.load,
               state: k < 0.5 ? van.state : next.state };
    });
    const zones = {};
    for (const node of Object.keys(a.zones)) {
      const start = a.zones[node];
      const end = b.zones[node] ?? start;
      zones[node] = start + (end - start) * k;
    }
    return { t, vans, zones, blocked: a.blocked || [] };
  }

  function draw() {
    if (!timeline) return;
    const { width, height } = size();
    ctx.clearRect(0, 0, width, height);
    const frame = frameAt(time);
    if (!frame) return;
    const nodes = nodeById();
    const blocked = new Set((frame.blocked || []).map(([u, v]) => (u < v ? `${u}-${v}` : `${v}-${u}`)));

    ctx.lineCap = "round";
    for (const edge of timeline.edges) {
      const a = nodes.get(edge.u), b = nodes.get(edge.v);
      if (!a || !b) continue;
      const key = edge.u < edge.v ? `${edge.u}-${edge.v}` : `${edge.v}-${edge.u}`;
      const isBlocked = blocked.has(key);
      const [x1, y1] = toScreen(a.x, a.y);
      const [x2, y2] = toScreen(b.x, b.y);
      ctx.strokeStyle = isBlocked ? "#e63946" : (ROAD_COLORS[edge.category] || "#b9c0cc");
      ctx.lineWidth = isBlocked ? 3.2 : (ROAD_WIDTH[edge.category] || 2);
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      if (isBlocked) {
        ctx.strokeStyle = "#7f1d1d";
        ctx.lineWidth = 1.6;
        const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
        ctx.beginPath();
        ctx.moveTo(mx - 4, my - 4); ctx.lineTo(mx + 4, my + 4);
        ctx.moveTo(mx + 4, my - 4); ctx.lineTo(mx - 4, my + 4);
        ctx.stroke();
      }
    }

    const zoneMeta = new Map((timeline.zones || []).map((zone) => [zone.node, zone]));
    ctx.font = "10px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const [key, current] of Object.entries(frame.zones || {})) {
      const node = nodes.get(Number(key));
      if (!node) continue;
      const meta = zoneMeta.get(Number(key));
      const [x, y] = toScreen(node.x, node.y);
      const color = ZONE_COLORS[meta ? meta.type : ""] || "#90a4ae";
      ctx.beginPath();
      ctx.arc(x, y, 6, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = meta && current > meta.target ? "#1b7f4b"
        : meta && current < meta.target ? "#e63946" : "rgba(0,0,0,0.35)";
      ctx.stroke();
      if (meta) {
        const label = `${Math.round(current)}/${meta.target}`;
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = "rgba(0,0,0,0.65)";
        ctx.strokeText(label, x, y - 11);
        ctx.fillStyle = "#fff";
        ctx.fillText(label, x, y - 11);
      }
    }

    for (const van of frame.vans) {
      const [x, y] = toScreen(van.x, van.y);
      const color = VAN_COLORS[van.id % VAN_COLORS.length];
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.roundRect(x - 8, y - 6, 16, 12, 4);
      ctx.fill();
      ctx.strokeStyle = "rgba(0,0,0,0.55)";
      ctx.lineWidth = 1;
      ctx.stroke();
      const label = `${van.load}/${VAN_CAPACITY}`;
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "rgba(0,0,0,0.65)";
      ctx.strokeText(label, x, y - 12);
      ctx.fillStyle = "#fff";
      ctx.fillText(label, x, y - 12);
    }

    // tiny clock in the corner
    ctx.textAlign = "left";
    ctx.font = "12px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = "#6b7280";
    ctx.fillText(clock(time), 12, 20);
  }

  function nearestEdge(px, py) {
    if (!timeline) return null;
    const nodes = nodeById();
    let best = null;
    let bestDistance = HIT_PX;
    for (const edge of timeline.edges) {
      const a = nodes.get(edge.u), b = nodes.get(edge.v);
      if (!a || !b) continue;
      const [x1, y1] = toScreen(a.x, a.y);
      const [x2, y2] = toScreen(b.x, b.y);
      const dx = x2 - x1, dy = y2 - y1;
      const lengthSq = dx * dx + dy * dy;
      if (lengthSq < 1e-9) continue;
      const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lengthSq));
      const distance = Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
      if (distance < bestDistance) {
        bestDistance = distance;
        best = { u: edge.u, v: edge.v };
      }
    }
    return best;
  }

  function onPointerDown(event) {
    const rect = canvas.getBoundingClientRect();
    drag = { x: event.clientX, y: event.clientY, panX, panY, moved: false };
    canvas.setPointerCapture(event.pointerId);
  }

  function onPointerMove(event) {
    if (!drag) return;
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
    panX = drag.panX + dx;
    panY = drag.panY + dy;
    draw();
  }

  function onPointerUp(event) {
    if (!drag) return;
    const moved = drag.moved;
    drag = null;
    if (moved || !clickHandler) return;
    const rect = canvas.getBoundingClientRect();
    const edge = nearestEdge(event.clientX - rect.left, event.clientY - rect.top);
    if (edge) clickHandler({ u: edge.u, v: edge.v, t: time });
  }

  function onWheel(event) {
    event.preventDefault();
    zoom = Math.max(0.4, Math.min(6, zoom * (event.deltaY < 0 ? 1.1 : 0.9)));
    draw();
  }

  canvas.addEventListener("pointerdown", onPointerDown);
  canvas.addEventListener("pointermove", onPointerMove);
  canvas.addEventListener("pointerup", onPointerUp);
  canvas.addEventListener("wheel", onWheel, { passive: false });
  window.addEventListener("resize", resize);

  function resize() {
    fit();
    draw();
  }

  function load(nextTimeline) {
    timeline = nextTimeline;
    time = 0;
    fit();
    draw();
  }

  function setTime(minutes) {
    time = Math.max(0, Number(minutes) || 0);
    draw();
  }

  function onRoadClick(callback) {
    clickHandler = typeof callback === "function" ? callback : null;
  }

  function dispose() {
    window.removeEventListener("resize", resize);
    canvas.remove();
    timeline = null;
  }

  resize();
  return { load, setTime, onRoadClick, resize, dispose };
}
