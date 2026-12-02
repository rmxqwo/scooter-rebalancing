"""Rehearse hard + GA, a live road block, and a fresh Greedy run.

    python scripts/demo_scenario.py --headless --out-dir results/demo_scenario

Headless mode skips frame pacing, preserving the same simulation steps. The
two-second highlight interval advances 2 * Demo.speed simulated minutes.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("scripted_demo", ROOT / "scripts/demo.py")
demo_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(demo_module)
Demo = demo_module.Demo

from rebalance.pathfinding import astar  # noqa: E402


def _frame(demo, headless: bool) -> None:
    for event in demo.pg.event.get():
        if event.type == demo.pg.QUIT or (
            event.type == demo.pg.KEYDOWN and event.key == demo.pg.K_ESCAPE
        ):
            raise RuntimeError("Demo closed before the rehearsal finished")
    if not headless:
        demo.draw()
        demo.clock.tick(30)


def _advance_to(demo, target: float, headless: bool) -> None:
    while demo.sim.t < target - 1e-9 and not demo.sim.done:
        demo.sim.step(min(demo.speed / 30, target - demo.sim.t))
        _frame(demo, headless)


def _block_target(demo):
    """Find a clickable road ahead of a van, with an available detour."""
    for van in demo.sim.vans:
        if van.state != "driving":
            continue
        start = 1 if van.edge_elapsed > 0 else 0
        for u, v in zip(van.path[start:], van.path[start + 1:]):
            edge = demo.sim.city.edge(u, v)
            if edge.blocked:
                continue
            probe = demo.sim.city.copy()
            probe.block(u, v)
            if not astar(probe, van.path[start], van.target).found:
                continue
            a = demo.to_screen(*demo._xy(u))
            b = demo.to_screen(*demo._xy(v))
            # Crossings may make the midpoint select another road.
            for fraction in (0.5, 0.35, 0.65, 0.2, 0.8):
                pos = tuple(round(x + fraction * (y - x)) for x, y in zip(a, b))
                if demo.edge_at(pos) == edge.key:
                    return van, edge.key, pos
    return None


def run_scenario(out_dir, headless: bool = True) -> dict:
    """Write six screenshots and return per-step makespan/replan measurements.

    The GA checkpoints report elapsed simulation makespan, not a finished GA
    run. Pressing G starts a separate Greedy simulation with the original road
    events, exactly as in the interactive demo. No cross-algorithm timing claim
    is inferred from these partial GA and complete Greedy measurements.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if headless:
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    demo = Demo("hard", "GA", headless=headless)
    steps = {}

    def snapshot(name):
        demo.draw()
        screenshot = out / f"{name}.png"
        demo.pg.image.save(demo.screen, str(screenshot))
        result = demo.sim.result()
        steps[name] = {
            "algo": demo.algo,
            "t_min": demo.sim.t,
            "makespan_min": result.makespan_min,
            "planned_makespan_min": demo.plan.makespan_min,
            "replans": len(demo.sim.replans),
            "balanced": result.balanced,
            "done": demo.sim.done,
            "highlights": len(demo.highlights),
            "screenshot": str(screenshot),
        }

    try:
        snapshot("step1_start")
        _advance_to(demo, 25.0, headless)
        target = _block_target(demo)
        # All vans can be servicing at the exact checkpoint. Wait briefly for
        # the next driving leg, keeping the presenter near minute 25.
        while target is None and not demo.sim.done and demo.sim.t < 30.0 - 1e-9:
            _advance_to(demo, min(30.0, demo.sim.t + 0.1), headless)
            target = _block_target(demo)
        if target is None:
            raise RuntimeError("No driving van with a clickable, detourable road near minute 25")
        snapshot("step2_before_block")
        van, edge, pos = target
        before = len(demo.sim.replans)
        demo.handle(demo.pg.event.Event(demo.pg.MOUSEBUTTONDOWN, button=1, pos=pos))
        added = demo.sim.replans[before:]
        if not added or not all(record.ok for record in added):
            raise RuntimeError("The manual road click did not produce successful replanning")
        manual_block = {
            "t_min": demo.sim.t, "van": van.idx, "edge": list(edge),
            "position_px": list(pos), "replans_added": len(added),
            "old_path": added[0].old_path, "new_path": added[0].new_path,
        }
        snapshot("step3_blocked")
        _advance_to(demo, demo.sim.t + 2.0 * demo.speed, headless)
        snapshot("step4_after_replan")
        demo.handle(demo.pg.event.Event(demo.pg.KEYDOWN, key=demo.pg.K_g, unicode="g"))
        snapshot("step5_greedy")
        horizon = max(2 * demo.plan.makespan_min, 2 * demo.scen.slot_window_min)
        _advance_to(demo, horizon, headless)
        if not demo.sim.done or demo.sim.remaining_imbalance():
            raise RuntimeError("Greedy rehearsal did not finish with all zones balanced")
        snapshot("step6_finished")
        return {"bench": "hard", "steps": steps, "manual_block": manual_block,
                "greedy_result": demo.sim.result().as_dict()}
    finally:
        demo.pg.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results/demo_scenario")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run_scenario(args.out_dir, headless=args.headless),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
