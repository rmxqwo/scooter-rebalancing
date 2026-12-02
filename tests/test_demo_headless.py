import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "demo.py"
SPEC = importlib.util.spec_from_file_location("demo", SCRIPT)
demo_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(demo_module)


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    app = demo_module.Demo("medium", "Greedy", headless=True)
    yield app
    app.pg.quit()


def test_clock_wraps_at_midnight():
    assert demo_module.wall_clock(75) == "23:15"
    assert demo_module.wall_clock(120) == "00:00"


def test_click_replans_and_highlights_path(demo, tmp_path):
    demo.sim.step(1)
    van = next(van for van in demo.sim.vans
               if van.state == "driving" and len(van.path) > 2)
    u, v = van.path[1:3]
    x1, y1 = demo.to_screen(*demo._xy(u))
    x2, y2 = demo.to_screen(*demo._xy(v))
    midpoint = ((x1 + x2) // 2, (y1 + y2) // 2)
    click = demo.pg.event.Event(demo.pg.MOUSEBUTTONDOWN, button=1, pos=midpoint)

    assert demo.handle(click)
    highlight = next(item for item in demo.highlights if item["van"] == van.idx)
    assert highlight["old_path"] != highlight["new_path"]
    assert highlight["until"] > demo.pg.time.get_ticks() / 1000
    demo.draw()
    highlight["until"] = 0
    demo.draw()
    assert highlight not in demo.highlights

    screenshot = tmp_path / "demo.png"
    demo.run(frames=5, screenshot=screenshot)
    assert screenshot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_scheduled_event_produces_a_highlight(demo):
    demo.sim.step(demo.scen.events[0].time_min)
    assert demo.sim.replans
    assert demo.scen.events
    demo.draw()
    assert len(demo.highlights) == len(demo.sim.replans)
    demo.reset()
    assert not demo.highlights


def _key(demo, key, char):
    return demo.pg.event.Event(demo.pg.KEYDOWN, key=key, unicode=char)


def test_h_switches_to_a_valid_hybrid_plan(demo):
    from rebalance.metrics import validate

    assert demo.handle(_key(demo, demo.pg.K_h, "h"))
    assert demo.algo == "Hybrid"
    assert demo.routes
    ok, errors = validate(demo.scen, demo.routes)
    assert ok, errors


def test_o_toggles_reorder_and_restarts_the_simulation(demo):
    assert demo.sim.reoptimize is False

    assert demo.handle(_key(demo, demo.pg.K_o, "o"))
    assert demo.sim.reoptimize is True

    assert demo.handle(_key(demo, demo.pg.K_o, "o"))
    assert demo.sim.reoptimize is False


def test_draw_works_with_reorder_on_after_a_block(demo):
    demo.handle(_key(demo, demo.pg.K_o, "o"))
    demo.sim.step(1)
    van = next(item for item in demo.sim.vans
               if item.state == "driving" and len(item.path) > 2)
    u, v = van.path[1:3]
    demo.sim.block_edge(u, v)

    demo.draw()
    assert demo.sim.reoptimize is True
