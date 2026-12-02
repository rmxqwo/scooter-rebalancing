"""Interactive pygame demo of night rebalancing with live road blocks.

    python scripts/demo.py                       # window
    python scripts/demo.py --bench hard --algo GA
    python scripts/demo.py --headless --frames 300 --screenshot results/demo.png

Controls:
    click on a road   block / unblock it (affected vans replan immediately)
    1 / 2 / 3         easy / medium / hard benchmark
    G / S / A         Greedy / Simulated Annealing / Genetic Algorithm
    Space             pause / resume
    + / -             faster / slower
    R                 restart the simulation
    Esc               quit
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rebalance.allocation import greedy_allocate  # noqa: E402
from rebalance.io import load_benchmark  # noqa: E402
from rebalance.metrics import evaluate  # noqa: E402
from rebalance.optimizer import genetic_algorithm, hybrid, simulated_annealing  # noqa: E402
from rebalance.pathfinding import scenario_matrix  # noqa: E402
from rebalance.simulation import Simulation  # noqa: E402

W, H = 1280, 820
MAP_W = 880
PAD = 40
BG = (245, 245, 240)
PANEL_BG = (30, 33, 40)
ROAD = {"center": (150, 150, 165), "arterial": (110, 120, 140), "residential": (200, 200, 200)}
ROAD_W = {"center": 3, "arterial": 4, "residential": 2}
ZONE_COLORS = {
    "residential": (76, 175, 80), "transport_hub": (33, 150, 243),
    "university": (156, 39, 176), "business": (255, 152, 0), "mall": (233, 30, 99),
    "park": (0, 150, 136), "nightlife": (121, 85, 72),
}
VAN_COLORS = [(230, 57, 70), (29, 53, 87), (244, 162, 97), (42, 157, 143), (131, 56, 236),
              (255, 0, 110), (58, 134, 255)]
BENCHES = {"1": "easy", "2": "medium", "3": "hard"}
ALGOS = {"g": "Greedy", "s": "SA", "a": "GA", "h": "Hybrid"}
HIGHLIGHT_SECONDS = 3.0


def wall_clock(elapsed_min: float) -> str:
    hour, minute = divmod((22 * 60 + int(elapsed_min)) % (24 * 60), 60)
    return f"{hour:02d}:{minute:02d}"


class Demo:
    def __init__(self, bench: str, algo: str, headless: bool = False):
        if headless:
            os.environ["SDL_VIDEODRIVER"] = "dummy"
        import pygame
        self.pg = pygame
        pygame.init()
        pygame.display.set_caption("Smart Scooter Rebalancing")
        self.screen = pygame.display.set_mode((W, H))
        self.font = pygame.font.SysFont("arial", 14)
        self.small = pygame.font.SysFont("arial", 11)
        self.big = pygame.font.SysFont("arial", 20, bold=True)
        self.clock = pygame.time.Clock()
        self.speed = 3.0          # simulated minutes per real second
        self.paused = False
        self.reorder = False       # key O: reorder remaining stops after a block
        self.cache: dict[tuple[str, str], list] = {}
        self.algo = algo
        self.load(bench)

    # ------------------------------------------------------------ model
    def load(self, bench: str) -> None:
        self.bench = bench
        self.scen = load_benchmark(ROOT / "benchmarks" / f"{bench}.json")
        self.matrix = scenario_matrix(self.scen)
        xs = [n.x for n in self.scen.city.nodes.values()]
        ys = [n.y for n in self.scen.city.nodes.values()]
        self.x0, self.y0 = min(xs), min(ys)
        span = max(max(xs) - self.x0, max(ys) - self.y0) or 1
        self.scale = min(MAP_W - 2 * PAD, H - 2 * PAD) / span
        self.set_algo(self.algo)

    def solve(self, algo: str):
        key = (self.bench, algo)
        if key not in self.cache:
            self.message(f"Computing {algo} plan for {self.bench}...")
            if algo == "Greedy":
                routes = greedy_allocate(self.scen, self.matrix)
            elif algo == "SA":
                routes = simulated_annealing(self.scen, self.matrix, seed=0).routes
            elif algo == "Hybrid":
                routes = hybrid(self.scen, self.matrix, seed=0,
                                generations=60, sa_iterations=15_000).routes
            else:
                routes = genetic_algorithm(self.scen, self.matrix, seed=0).routes
            self.cache[key] = routes
        return self.cache[key]

    def set_algo(self, algo: str) -> None:
        self.algo = algo
        self.routes = self.solve(algo)
        self.plan = evaluate(self.scen, self.routes, self.matrix)
        self.reset()

    def reset(self) -> None:
        self.sim = Simulation(self.scen, self.routes, reoptimize=self.reorder)
        self.highlights: list[dict] = []
        self._seen_replans = 0

    def _sync_highlights(self) -> None:
        now = self.pg.time.get_ticks() / 1000
        self.highlights[:] = [highlight for highlight in self.highlights
                              if highlight["until"] > now]
        for replan in self.sim.replans[self._seen_replans:]:
            self.highlights.append({
                "van": replan.van,
                "old_path": replan.old_path,
                "new_path": replan.new_path,
                "until": now + HIGHLIGHT_SECONDS,
            })
        self._seen_replans = len(self.sim.replans)

    # ------------------------------------------------------------ geometry
    def to_screen(self, x: float, y: float) -> tuple[int, int]:
        return (int(PAD + (x - self.x0) * self.scale),
                int(H - PAD - (y - self.y0) * self.scale))

    def edge_at(self, pos) -> tuple[int, int] | None:
        """Road closest to the mouse (within 10 px)."""
        px, py = pos
        best, best_d = None, 10.0
        for e in self.sim.city.edges.values():
            ax, ay = self.to_screen(*self._xy(e.u))
            bx, by = self.to_screen(*self._xy(e.v))
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy or 1
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
            d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d < best_d:
                best, best_d = (e.u, e.v), d
        return best

    def _xy(self, n: int) -> tuple[float, float]:
        node = self.sim.city.nodes[n]
        return node.x, node.y

    # ------------------------------------------------------------ drawing
    def message(self, text: str) -> None:
        self.screen.fill(BG)
        surf = self.big.render(text, True, (20, 20, 20))
        self.screen.blit(surf, (W // 2 - surf.get_width() // 2, H // 2))
        self.pg.display.flip()

    def _draw_highlight_path(self, path: list[int], color: tuple, *, dashed=False) -> None:
        points = [self.to_screen(*self._xy(node)) for node in path]
        if len(points) < 2:
            return
        if not dashed:
            self.pg.draw.lines(self.screen, color, False, points, 5)
            return
        for (x, y), (end_x, end_y) in zip(points, points[1:]):
            dx, dy = end_x - x, end_y - y
            length = math.hypot(dx, dy)
            for start in range(0, math.ceil(length), 14):
                finish = min(start + 8, length)
                self.pg.draw.line(self.screen, color,
                                  (x + dx * start / length, y + dy * start / length),
                                  (x + dx * finish / length, y + dy * finish / length), 8)

    def draw(self) -> None:
        self._sync_highlights()
        pg = self.pg
        s = self.screen
        s.fill(BG)
        city = self.sim.city
        for e in city.edges.values():
            a, b = self.to_screen(*self._xy(e.u)), self.to_screen(*self._xy(e.v))
            if e.blocked:
                pg.draw.line(s, (220, 30, 30), a, b, 6)
                mx, my = (a[0] + b[0]) // 2, (a[1] + b[1]) // 2
                pg.draw.line(s, (255, 255, 255), (mx - 5, my - 5), (mx + 5, my + 5), 2)
                pg.draw.line(s, (255, 255, 255), (mx - 5, my + 5), (mx + 5, my - 5), 2)
            else:
                pg.draw.line(s, ROAD[e.category], a, b, ROAD_W[e.category])
        for highlight in self.highlights:
            self._draw_highlight_path(highlight["old_path"], (130, 133, 140))
        # remaining paths of vans
        for a in self.sim.vans:
            col = VAN_COLORS[a.idx % len(VAN_COLORS)]
            if a.state == "driving" and len(a.path) >= 2:
                pts = [self.to_screen(*self.sim.van_position(a))] + \
                      [self.to_screen(*self._xy(n)) for n in a.path[1:]]
                pg.draw.lines(s, col, False, pts, 4)
            # upcoming stops
            for k, (z, d) in enumerate(a.stops[:6]):
                p = self.to_screen(*self._xy(z))
                pg.draw.circle(s, col, p, 17, 2 if k else 3)
        for highlight in self.highlights:
            color = VAN_COLORS[highlight["van"] % len(VAN_COLORS)]
            self._draw_highlight_path(highlight["new_path"], color, dashed=True)
        # zones
        for z in self.sim.zones.values():
            p = self.to_screen(*self._xy(z.node))
            r = 9 + min(8, abs(z.imbalance))
            pg.draw.circle(s, ZONE_COLORS[z.type], p, r)
            border = (0, 160, 0) if z.imbalance > 0 else (200, 0, 0) if z.imbalance < 0 else (40, 40, 40)
            pg.draw.circle(s, border, p, r, 2 if z.imbalance else 1)
            txt = self.small.render(f"{z.scooters}/{z.target}", True, (10, 10, 10))
            s.blit(txt, (p[0] + r + 1, p[1] - 6))
        d = self.to_screen(*self._xy(self.scen.depot))
        pg.draw.rect(s, (0, 0, 0), (d[0] - 9, d[1] - 9, 18, 18))
        s.blit(self.small.render("DEPOT", True, (0, 0, 0)), (d[0] - 16, d[1] + 10))
        # vans
        for a in self.sim.vans:
            col = VAN_COLORS[a.idx % len(VAN_COLORS)]
            x, y = self.to_screen(*self.sim.van_position(a))
            pg.draw.rect(s, col, (x - 14, y - 9, 28, 18), border_radius=4)
            pg.draw.rect(s, (0, 0, 0), (x - 14, y - 9, 28, 18), 1, border_radius=4)
            cap = self.scen.vans[a.idx].capacity
            t = self.small.render(f"{a.load}/{cap}", True, (255, 255, 255))
            s.blit(t, (x - t.get_width() // 2, y - 7))
        self.draw_panel()
        pg.display.flip()

    def draw_panel(self) -> None:
        pg, s = self.pg, self.screen
        pg.draw.rect(s, PANEL_BG, (MAP_W, 0, W - MAP_W, H))
        x, y = MAP_W + 16, 14
        white, grey, accent = (240, 240, 240), (160, 165, 175), (255, 200, 80)

        def line(text, color=white, font=None, dy=19):
            nonlocal y
            s.blit((font or self.font).render(text, True, color), (x, y))
            y += dy

        line("Smart Scooter Rebalancing", accent, self.big, 28)
        line(f"Benchmark: {self.bench}   Algorithm: {self.algo}")
        res = self.sim.result()
        status = "DONE" if self.sim.done else ("PAUSED" if self.paused else "running")
        line(f"{wall_clock(self.sim.t)}  ·  {self.sim.t:.1f} min  [{status}]  x{self.speed:g} min/s")
        left = sum(abs(v) for v in self.sim.remaining_imbalance().values()) // 2
        line(f"Scooters still to move: {left}")
        y += 6
        line("Plan (static, no blocks)", accent)
        line(f"  makespan  {self.plan.makespan_min:7.1f} min")
        line(f"  distance  {self.plan.total_distance_km:7.1f} km")
        line("Simulation (with blocks)", accent)
        line(f"  makespan  {res.makespan_min:7.1f} min" + ("" if self.sim.done else " (so far)"))
        line(f"  distance  {res.total_distance_km:7.1f} km")
        line(f"  replans   {len(res.replans)}   blocked roads {len(self.sim.city.blocked_edges())}")
        line(f"  reorder   {'on' if self.reorder else 'off'} (key O)")
        for a in self.sim.vans:
            col = VAN_COLORS[a.idx % len(VAN_COLORS)]
            pg.draw.rect(s, col, (x + 2, y + 3, 12, 12))
            line(f"     van {a.idx}: {a.state:<9} load {a.load:2d}  stops left {len(a.stops)}",
                 grey, self.small, 16)
        y += 6
        line("Zone types", accent)
        xx = x
        for i, (t, c) in enumerate(ZONE_COLORS.items()):
            if i == 4:
                y += 16
                xx = x
            pg.draw.circle(s, c, (xx + 6, y + 7), 6)
            s.blit(self.small.render(t, True, grey), (xx + 15, y))
            xx += 88
        y += 22
        line("Replanning log", accent)
        for msg in self.sim.log[-11:]:
            line(msg[:58], grey, self.small, 15)
        self.draw_timeline(x, H - 142, W - x - 16)
        y = H - 92
        for help_line in ("Click road: block / unblock     Space: pause",
                          "1/2/3: easy/medium/hard     G/S/A/H: Greedy/SA/GA/Hybrid",
                          "O: reorder on/off     +/-: speed     R: restart     Esc: quit",
                          "Zone label = current / target, ring = imbalance"):
            line(help_line, grey, self.small, 16)

    def draw_timeline(self, x: int, y: int, width: int) -> None:
        pg, screen = self.pg, self.screen
        grey, accent = (160, 165, 175), (255, 200, 80)
        events = self.scen.events
        horizon = max(self.scen.slot_window_min, max((event.time_min for event in events), default=0), 1)
        screen.blit(self.small.render("Scheduled road events", True, grey), (x, y))
        axis_y = y + 23
        pg.draw.line(screen, grey, (x, axis_y), (x + width, axis_y), 2)
        for event in events:
            event_x = x + round(width * event.time_min / horizon)
            color = (245, 110, 110) if event.type == "block_edge" else (110, 220, 140)
            pg.draw.line(screen, color, (event_x, axis_y - 6), (event_x, axis_y + 6), 2)
        current_x = x + round(width * min(self.sim.t / horizon, 1))
        pg.draw.circle(screen, accent, (current_x, axis_y), 4)
        screen.blit(self.small.render(wall_clock(0), True, grey), (x, axis_y + 8))
        right = self.small.render(wall_clock(horizon), True, grey)
        screen.blit(right, (x + width - right.get_width(), axis_y + 8))

    # ------------------------------------------------------------ loop
    def handle(self, ev) -> bool:
        pg = self.pg
        if ev.type == pg.QUIT:
            return False
        if ev.type == pg.MOUSEBUTTONDOWN and ev.button == 1 and ev.pos[0] < MAP_W:
            e = self.edge_at(ev.pos)
            if e:
                if self.sim.city.edge(*e).blocked:
                    self.sim.unblock_edge(*e)
                else:
                    self.sim.block_edge(*e)
                    self._sync_highlights()
        if ev.type == pg.KEYDOWN:
            ch = ev.unicode.lower() if ev.unicode else ""
            if ev.key == pg.K_ESCAPE:
                return False
            if ev.key == pg.K_SPACE:
                self.paused = not self.paused
            elif ch in BENCHES:
                self.load(BENCHES[ch])
            elif ch in ALGOS:
                self.set_algo(ALGOS[ch])
            elif ch == "o":
                self.reorder = not self.reorder
                self.reset()
            elif ch in ("+", "=") or ev.key == pg.K_KP_PLUS:
                self.speed = min(64.0, self.speed * 2)
            elif ch == "-" or ev.key == pg.K_KP_MINUS:
                self.speed = max(0.25, self.speed / 2)
            elif ch == "r":
                self.reset()
        return True

    def run(self, frames: int | None = None, screenshot: str | None = None) -> None:
        pg = self.pg
        running, n = True, 0
        while running:
            dt_real = self.clock.tick(60) / 1000.0
            if frames is not None:
                dt_real = 1 / 30
            for ev in pg.event.get():
                running = self.handle(ev) and running
            if not self.paused and not self.sim.done:
                self.sim.step(self.speed * dt_real)
            self.draw()
            n += 1
            if frames is not None and n >= frames:
                break
        if screenshot:
            Path(screenshot).parent.mkdir(parents=True, exist_ok=True)
            pg.image.save(self.screen, str(screenshot))
        pg.quit()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--bench", default="hard", choices=list(BENCHES.values()))
    ap.add_argument("--algo", default="GA", choices=list(ALGOS.values()))
    ap.add_argument("--headless", action="store_true", help="no window (for CI / checks)")
    ap.add_argument("--frames", type=int, default=None, help="stop after N frames")
    ap.add_argument("--screenshot", default=None, help="save last frame to this PNG")
    args = ap.parse_args()
    demo = Demo(args.bench, args.algo, headless=args.headless)
    demo.run(frames=args.frames, screenshot=args.screenshot)


if __name__ == "__main__":
    main()
