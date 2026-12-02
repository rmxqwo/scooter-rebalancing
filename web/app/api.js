// Thin client for the web API (contract: docs/web_api.md) with a demo fallback.
//
// Live mode talks to the same-origin /api/ endpoints. When the server is not
// running, the app loads the static timelines from web/data/ instead.

const BASE = "/api";
const TIMEOUT_MS = 20000;

export class ApiError extends Error {
  constructor(message, field = null, status = 0) {
    super(message);
    this.name = "ApiError";
    this.field = field;
    this.status = status;
  }
}

async function request(path, options = {}, timeoutMs = TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(BASE + path, {
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      ...options,
    });
    const text = await response.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch {
      data = null;
    }
    if (!response.ok) {
      throw new ApiError((data && data.error) || `HTTP ${response.status}`,
                         data && data.field, response.status);
    }
    return data;
  } catch (error) {
    if (error.name === "AbortError") throw new ApiError("request timed out", null, 0);
    if (error instanceof ApiError) throw error;
    throw new ApiError(error.message || "network error", null, 0);
  } finally {
    clearTimeout(timer);
  }
}

export function health() {
  return request("/health", {}, 3000);
}

export function benchmarks() {
  return request("/benchmarks");
}

export function loadBenchmark(id) {
  return request(`/benchmarks/${encodeURIComponent(id)}`);
}

export function generate(params) {
  return request("/generate", { method: "POST", body: JSON.stringify(params) });
}

export function solve(scenario, algo, seed = 0, budget = "fast") {
  return request("/solve", { method: "POST",
                             body: JSON.stringify({ scenario, algo, seed, budget }) });
}

export function simulate(scenario, plan, extraEvents = [], reoptimize = false, dt = 0.5) {
  return request("/simulate", { method: "POST",
                                body: JSON.stringify({ scenario, plan, extra_events: extraEvents,
                                                       reoptimize, dt }) });
}

export function compare(scenario, algos, seed = 0, budget = "fast") {
  return request("/compare", { method: "POST",
                               body: JSON.stringify({ scenario, algos, seed, budget }) });
}

// ------------------------------------------------------------------ demo mode

const DATA_ROOT = new URL("../data/", import.meta.url);

export async function loadManifest(url = new URL("index.json", DATA_ROOT)) {
  try {
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) return null;
    const data = await response.json();
    return data && Array.isArray(data.runs) ? data : null;
  } catch {
    return null;
  }
}

export async function loadDemoTimeline(file) {
  const url = new URL(encodeURIComponent(file), DATA_ROOT);
  const response = await fetch(url, { cache: "no-cache" });
  if (!response.ok) throw new ApiError(`cannot load ${url.pathname}: HTTP ${response.status}`);
  return response.json();
}
