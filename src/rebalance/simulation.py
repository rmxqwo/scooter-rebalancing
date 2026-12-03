"""Time-stepped simulation of vans with real-time road blocks and replanning.

Every call of `step(dt)` advances the clock by `dt` minutes. Each van is in one
of the states:
    driving   - moving along the edges of its current path
    servicing - standing at a zone, loading/unloading scooters
    stuck     - no open path to the next stop (waits for a road to reopen)
    done      - all stops served

Replanning: when a road (u, v) gets blocked, every van whose *remaining* path
uses that road keeps driving to the end of the edge it is currently on
(the nearest node ahead) and then follows a new A* path from that node.
The replanning time (ms) and the number of A* expansions are logged.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

from .city import edge_key
from .pathfinding import astar
from .scenario import Scenario, Routes


@dataclass
class VanAgent:
    idx: int
    stops: list[tuple[int, int]]          # remaining stops (zone, delta)
    node: int                             # last node reached
    load: int
    path: list[int] = field(default_factory=list)  # remaining nodes, path[0] == node
    edge_elapsed: float = 0.0             # minutes spent on edge path[0] -> path[1]
    state: str = "driving"
    service_left: float = 0.0
    distance_km: float = 0.0
    finish_time: float | None = None
    target: int | None = None             # node of the current stop

    def current_edge(self) -> tuple[int, int] | None:
        return (self.path[0], self.path[1]) if len(self.path) >= 2 else None


@dataclass
class ReplanRecord:
    time_min: float
    van: int
    edge: tuple[int, int]
    old_path: list[int]
    new_path: list[int]
    ms: float
    expanded: int
    ok: bool


class Simulation:
    def __init__(self, scenario: Scenario, routes: Routes, apply_events: bool = True,
                 reoptimize: bool = False):
        self.scenario = scenario.copy()           # never mutate the caller's scenario
        self.reoptimize = reoptimize              # reorder remaining stops after a block
        self.city = self.scenario.city
        self.zones = self.scenario.zones
        self.v_max = self.city.max_speed_km_per_min()
        self.t = 0.0
        self.events = sorted(self.scenario.events, key=lambda e: e.time_min) if apply_events else []
        self.replans: list[ReplanRecord] = []
        self.log: list[str] = []
        self.vans: list[VanAgent] = []
        for i, (van, r) in enumerate(zip(self.scenario.vans, routes)):
            stops = list(r)
            if self.scenario.return_to_depot and stops:
                stops.append((self.scenario.depot, 0))
            a = VanAgent(i, stops, van.start_node, van.initial_load)
            self.vans.append(a)
            self._next_stop(a)

    # ------------------------------------------------------------ helpers
    def _plan_leg(self, a: VanAgent) -> None:
        res = astar(self.city, a.node, a.target, self.v_max)
        if res.found:
            a.path, a.state, a.edge_elapsed = res.path, "driving", 0.0
        else:
            a.path, a.state = [a.node], "stuck"
            self.log.append(f"t={self.t:6.2f} van {a.idx}: no path to {a.target}, waiting")

    def _next_stop(self, a: VanAgent) -> None:
        if not a.stops:
            a.state, a.path, a.target = "done", [a.node], None
            a.finish_time = self.t if a.finish_time is None else a.finish_time
            return
        a.target = a.stops[0][0]
        self._plan_leg(a)

    def _arrive(self, a: VanAgent) -> None:
        z, delta = a.stops[0]
        a.state = "servicing"
        a.service_left = self.scenario.service_time_per_scooter_min * abs(delta)

    def _finish_service(self, a: VanAgent) -> None:
        z, delta = a.stops.pop(0)
        if z in self.zones:
            self.zones[z].scooters -= delta
        a.load += delta
        if not a.stops:
            a.finish_time = self.t
        self._next_stop(a)

    # ------------------------------------------------------- reoptimization
    def _travel_time(self, cache: dict[tuple[int, int], float], a: int, b: int) -> float:
        """A* travel time between two nodes on the current (blocked) graph, cached."""
        if (a, b) not in cache:
            res = astar(self.city, a, b, self.v_max)
            cache[(a, b)] = res.time_min if res.found else math.inf
        return cache[(a, b)]

    def _reorder_remaining(self, a: VanAgent, anchor: int) -> None:
        """Reorder every remaining stop from `anchor` after a road block.

        The van may turn at the next node, so the stop it is driving to is not frozen.
        Measured on hard x Greedy (4 replans): affected vans had 9/8/4/2 stops, all
        mid-edge, and with the old "target frozen" rule only 8/7/3/1 stops were movable —
        exhaustive search found no better order there, so `reorders` stayed 0. Reordering
        from the next node, target included, is what gives the search room to improve.
        After the change: reorders on hard = 0 / 0 / 1 for Greedy / SA / GA. The GA one
        saves 2.59 min locally but a later block adds +0.95 min of makespan, so the gain
        is myopic; `reoptimize` therefore stays opt-in.

        Best-improvement hill climbing: relocate, swap and 2-opt. The return-to-depot
        stop stays last; a candidate is accepted only if the load stays in
        [0, capacity] after every stop.
        """
        stops = a.stops
        if len(stops) < 2 or not 0 <= a.load <= self.scenario.vans[a.idx].capacity:
            return

        tail: list[tuple[int, int]] = []
        movable = list(stops)
        if self.scenario.return_to_depot and movable and movable[-1][0] == self.scenario.depot:
            tail = [movable.pop()]
        if len(movable) < 2:
            return

        capacity = self.scenario.vans[a.idx].capacity
        start_load = a.load

        cache: dict[tuple[int, int], float] = {}

        def feasible(seq: list[tuple[int, int]]) -> bool:
            load = start_load
            for _, delta in seq:
                load += delta
                if not 0 <= load <= capacity:
                    return False
            return True

        def cost(seq: list[tuple[int, int]]) -> float:
            total = 0.0
            node = anchor
            for zone, _ in seq:
                step = self._travel_time(cache, node, zone)
                if step == math.inf:
                    return math.inf
                total += step
                node = zone
            if tail:
                step = self._travel_time(cache, node, tail[0][0])
                if step == math.inf:
                    return math.inf
                total += step
            return total

        if not feasible(movable):
            return
        best = list(movable)
        best_cost = cost(best)
        if best_cost == math.inf:
            return

        for _ in range(100):                       # strictly improving moves only
            candidate, candidate_cost = None, best_cost
            n = len(best)
            for i in range(n):                     # relocate one stop
                for j in range(n):
                    if i == j:
                        continue
                    trial = list(best)
                    trial.insert(j, trial.pop(i))
                    if not feasible(trial):
                        continue
                    trial_cost = cost(trial)
                    if trial_cost < candidate_cost - 1e-9:
                        candidate, candidate_cost = trial, trial_cost
            for i in range(n - 1):                 # swap two stops
                for j in range(i + 1, n):
                    trial = list(best)
                    trial[i], trial[j] = trial[j], trial[i]
                    if not feasible(trial):
                        continue
                    trial_cost = cost(trial)
                    if trial_cost < candidate_cost - 1e-9:
                        candidate, candidate_cost = trial, trial_cost
            for i in range(n - 1):                 # 2-opt: reverse a segment
                for j in range(i + 1, n):
                    trial = list(best)
                    trial[i:j + 1] = reversed(trial[i:j + 1])
                    if not feasible(trial):
                        continue
                    trial_cost = cost(trial)
                    if trial_cost < candidate_cost - 1e-9:
                        candidate, candidate_cost = trial, trial_cost
            if candidate is None:
                break
            best, best_cost = candidate, candidate_cost

        saved = cost(movable) - best_cost
        if saved > 1e-9:
            a.stops = best + tail
            a.target = a.stops[0][0]
            self.log.append(
                f"t={self.t:6.2f} van {a.idx} reordered {len(best)} stops, "
                f"saved {saved:.2f} min"
            )

    # ------------------------------------------------------------ events
    def block_edge(self, u: int, v: int) -> list[ReplanRecord]:
        """Block road (u, v) now and replan every affected van."""
        self.city.block(u, v)
        key = edge_key(u, v)
        self.log.append(f"t={self.t:6.2f} road {u}-{v} BLOCKED")
        out = []
        for a in self.vans:
            if a.state != "driving" or len(a.path) < 2:
                continue
            # edges still ahead; the current edge (if already entered) is finished first
            start = 1 if a.edge_elapsed > 0 else 0
            ahead = [edge_key(p, q) for p, q in zip(a.path[start:], a.path[start + 1:])]
            if key not in ahead:
                continue
            old = list(a.path)
            pivot = a.path[1] if start == 1 else a.path[0]
            if self.reoptimize:
                self._reorder_remaining(a, pivot)
                if a.stops:
                    a.target = a.stops[0][0]
            t0 = time.perf_counter()
            res = astar(self.city, pivot, a.target, self.v_max)
            ms = (time.perf_counter() - t0) * 1000
            if res.found:
                a.path = ([a.path[0]] + res.path) if start == 1 else res.path
                if start == 0:
                    a.edge_elapsed = 0.0
            else:
                a.path = [a.path[0], pivot] if start == 1 else [a.node]
                if start == 0:
                    a.state = "stuck"
            rec = ReplanRecord(self.t, a.idx, key, old, list(a.path), ms, res.expanded, res.found)
            self.replans.append(rec)
            self.log.append(f"t={self.t:6.2f} van {a.idx} replanned in {ms:.2f} ms "
                            f"({res.expanded} nodes expanded){'' if res.found else ' - NO PATH'}")
            out.append(rec)
        return out

    def unblock_edge(self, u: int, v: int) -> None:
        self.city.unblock(u, v)
        self.log.append(f"t={self.t:6.2f} road {u}-{v} reopened")
        for a in self.vans:
            if a.state == "stuck":
                self._plan_leg(a)
            elif a.state == "driving" and len(a.path) >= 2 and a.edge_elapsed == 0:
                # the reopened road may give a shorter path: replan cheaply
                self._plan_leg(a)

    # ------------------------------------------------------------ stepping
    @property
    def done(self) -> bool:
        return all(a.state == "done" for a in self.vans)

    def step(self, dt: float = 0.1) -> None:
        end = self.t + dt
        while self.events and self.events[0].time_min <= end:
            ev = self.events.pop(0)
            self._advance_all(ev.time_min - self.t)
            self.t = ev.time_min
            if ev.type == "block_edge":
                self.block_edge(ev.u, ev.v)
            else:
                self.unblock_edge(ev.u, ev.v)
        self._advance_all(end - self.t)
        self.t = end

    def _advance_all(self, dt: float) -> None:
        if dt <= 0:
            return
        for a in self.vans:
            self._advance(a, dt, self.t)

    def _advance(self, a: VanAgent, dt: float, now: float) -> None:
        """Move van `a` forward by dt minutes starting at clock `now` (exact)."""
        while dt > 1e-12 and a.state not in ("done", "stuck"):
            if a.state == "servicing":
                used = min(dt, a.service_left)
                a.service_left -= used
                dt -= used
                now += used
                if a.service_left <= 1e-12:
                    saved, self.t = self.t, now
                    self._finish_service(a)
                    self.t = saved
                continue
            if len(a.path) < 2:                     # reached the stop node
                if a.node != a.stops[0][0]:         # the detour search failed earlier
                    self._plan_leg(a)               # a road may have reopened since
                    if a.state == "driving" and len(a.path) < 2:
                        a.state = "stuck"
                    continue
                self._arrive(a)
                if a.service_left <= 1e-12:         # zero-service stop (e.g. depot)
                    saved, self.t = self.t, now
                    self._finish_service(a)
                    self.t = saved
                continue
            u, v = a.path[0], a.path[1]
            remain = self.city.edge_time(u, v) - a.edge_elapsed
            if dt < remain:
                a.edge_elapsed += dt
                return
            dt -= remain
            now += remain
            a.distance_km += self.city.edge(u, v).length_km
            a.path.pop(0)
            a.node = v
            a.edge_elapsed = 0.0

    def run(self, dt: float = 0.5, max_time: float = 10_000.0) -> "SimResult":
        while not self.done and self.t < max_time:
            self.step(dt)
        return self.result()

    # ------------------------------------------------------------ output
    def van_position(self, a: VanAgent) -> tuple[float, float]:
        n = self.city.nodes[a.path[0]] if a.path else self.city.nodes[a.node]
        if a.state == "driving" and len(a.path) >= 2:
            m = self.city.nodes[a.path[1]]
            f = min(1.0, a.edge_elapsed / max(1e-9, self.city.edge_time(a.path[0], a.path[1])))
            return n.x + (m.x - n.x) * f, n.y + (m.y - n.y) * f
        return n.x, n.y

    def remaining_imbalance(self) -> dict[int, int]:
        return {z.node: z.imbalance for z in self.zones.values() if z.imbalance != 0}

    def result(self) -> "SimResult":
        finish = [a.finish_time if a.finish_time is not None else self.t for a in self.vans]
        return SimResult(
            makespan_min=max(finish, default=0.0),
            total_distance_km=sum(a.distance_km for a in self.vans),
            van_finish_min=finish,
            replans=self.replans,
            balanced=not self.remaining_imbalance(),
            all_done=self.done,
        )


@dataclass
class SimResult:
    makespan_min: float
    total_distance_km: float
    van_finish_min: list[float]
    replans: list[ReplanRecord]
    balanced: bool
    all_done: bool

    def as_dict(self) -> dict:
        return {
            "makespan_min": round(self.makespan_min, 2),
            "total_distance_km": round(self.total_distance_km, 3),
            "van_finish_min": [round(x, 2) for x in self.van_finish_min],
            "balanced": self.balanced, "all_done": self.all_done,
            "replans": [{"time_min": round(r.time_min, 2), "van": r.van, "edge": list(r.edge),
                         "ms": round(r.ms, 3), "expanded": r.expanded, "ok": r.ok,
                         "new_path": r.new_path} for r in self.replans],
        }
