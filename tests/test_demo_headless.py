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
