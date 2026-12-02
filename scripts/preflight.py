"""Check the defense laptop: python scripts/preflight.py --headless."""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def _benchmarks(root):
    spec = importlib.util.spec_from_file_location(
        "preflight_validator", root / "scripts/validate_benchmark.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    errors = []
    for name in ("easy", "medium", "hard"):
        try:
            data = json.loads((root / f"benchmarks/{name}.json").read_text(encoding="utf-8"))
            errors.extend(f"{name}: {error}" for error in validator.check_benchmark(data))
        except (OSError, ValueError) as error:
            errors.append(f"{name}: {error}")
    return not errors, "; ".join(errors) or "easy, medium, hard: valid"


def _child(root, args, timeout):
    env = os.environ.copy()
    env.update(PYTHONPATH=str(root / "src"), PYTHONUTF8="1",
               PYTHONIOENCODING="utf-8", SDL_VIDEODRIVER="dummy",
               SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
    result = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)],
                            cwd=root, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or
                            f"process exit {result.returncode}").strip()[-1000:])
    return result.stdout


def _demo(root):
    with tempfile.TemporaryDirectory(prefix="scooter-preflight-") as directory:
        screenshot = Path(directory) / "demo.png"
        _child(root, [root / "scripts/demo.py", "--headless", "--frames", "30",
                      "--screenshot", screenshot], timeout=30)
        data = screenshot.read_bytes()
        valid = data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) > 24
        return valid, f"30 frames; temporary PNG screenshot: {len(data)} bytes"


def _ga(root):
    code = """
import json, time
from rebalance.io import load_benchmark
from rebalance.metrics import validate
from rebalance.optimizer import genetic_algorithm
from rebalance.pathfinding import scenario_matrix
scenario = load_benchmark('benchmarks/hard.json')
start = time.perf_counter()
plan = genetic_algorithm(scenario, scenario_matrix(scenario), seed=0)
seconds = time.perf_counter() - start
valid, errors = validate(scenario, plan.routes)
print(json.dumps({'seconds': seconds, 'valid': valid, 'errors': errors}))
"""
    info = json.loads(_child(root, ["-c", code], timeout=20))
    return info["valid"] and info["seconds"] < 5, (
        f"{info['seconds']:.3f} s; valid={info['valid']}; errors={info['errors']}")


def _screen():
    pygame = importlib.import_module("pygame")
    already_initialized = pygame.display.get_init()
    try:
        pygame.display.init()
        info = pygame.display.Info()
        return info.current_w > 0 and info.current_h > 0, (
            f"{info.current_w} x {info.current_h}")
    finally:
        if not already_initialized:
            pygame.display.quit()


def run_checks(root, headless: bool = False) -> list[dict]:
    """Return independent hard checks and nonfatal backup warnings.

    Demo screenshots use a temporary directory. ``headless`` skips the desktop
    resolution check; the demo smoke test always uses SDL's dummy video driver.
    Exceptions become failed rows with fixes, rather than hiding later checks.
    """
    root = Path(root).resolve()
    rows = []

    def check(name, operation, fix):
        try:
            ok, detail = operation()
        except Exception as error:
            ok, detail = False, f"{type(error).__name__}: {error}"
        rows.append({"name": name, "ok": bool(ok), "detail": str(detail),
                     "fix": "" if ok else fix, "warning": False})

    check("Python >= 3.11", lambda: (sys.version_info >= (3, 11), sys.version.split()[0]),
          "Run with Python 3.11+ and recreate the project virtual environment.")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    for name in ("numpy", "matplotlib", "pygame", "pytest"):
        def package(name=name):
            module = importlib.import_module(name)
            return True, str(module.__version__)
        check(name, package, f'"{sys.executable}" -m pip install -r requirements.txt')
    check("benchmarks", lambda: _benchmarks(root),
          "Restore scripts/validate_benchmark.py and benchmarks/easy.json, medium.json, "
          "hard.json from the repository; rerun the benchmark validator.")
    check("headless demo", lambda: _demo(root),
          "Restore scripts/demo.py; install requirements.txt; inspect pygame/SDL/font errors above.")
    check("hard GA < 5 s", lambda: _ga(root),
          "Restore the hard benchmark and src/rebalance; use the project Python, close heavy "
          "applications and rerun the default GA on this laptop.")
    for name, relative, fix in (
        ("backup GIF", "results/demo.gif",
         "Run python scripts/render_video.py --bench hard --algo GA --out results/demo.gif"),
        ("presentation PDF", "results/presentation.pdf",
         "Generate/copy the final presentation PDF to results/presentation.pdf"),
    ):
        path = root / relative
        try:
            size = path.stat().st_size if path.is_file() else 0
            detail = f"{relative}: {size} bytes" if size else f"WARNING: missing or empty {relative}"
        except OSError as error:
            size, detail = 0, f"WARNING: {relative}: {error}"
        rows.append({"name": name, "ok": True, "warning": size == 0,
                     "detail": detail, "fix": fix if size == 0 else ""})

    def disk():
        free = shutil.disk_usage(root).free
        return free > 500 * 1024 * 1024, f"{free / (1024 * 1024):.0f} MB free"
    check("free disk > 500 MB", disk, "Free at least 500 MB on the project drive.")
    if headless:
        rows.append({"name": "screen resolution", "ok": True, "warning": False,
                     "detail": "SKIP: headless mode", "fix": "", "skipped": True})
    else:
        check("screen resolution", _screen,
              "Run on the defense desktop with an available SDL display; check the projector.")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    rows = run_checks(args.root, headless=args.headless)
    for row in rows:
        status = "SKIP" if row.get("skipped") else (
            "⚠ WARN" if row.get("warning") else "✅" if row["ok"] else "❌")
        print(f"{status} {row['name']}: {row['detail']}")
        if row["fix"]:
            print(f"  Fix: {row['fix']}")
    return int(any(not row["ok"] for row in rows))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
