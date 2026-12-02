"""2x2 comparison video of the four algorithms on the hard benchmark (task 054).

Headless usage (`--` separates Blender's own arguments from ours):

    "$BLENDER" -b -P blender/compare_videos.py -- --out results/3d/compare_hard.mp4 \
        [--crf medium] [--still results/3d/compare_hard.png] [--preview]

Blender's Video Sequence Editor puts the four finished videos side by side (50 % scale,
same clock), adds a thin separator, one label per quadrant with the official final
makespan / distance and a title card in front. Layout maths and label text are pure
functions (no bpy) so they can be tested; `bpy` is imported in `main()`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

WIDTH, HEIGHT, FPS = 1280, 720, 24
BENCH = "hard"
ALGOS = ("Greedy", "SA", "GA", "Hybrid")          # top-left, top-right, bottom-left, bottom-right
TITLE = "Same city, same night, four algorithms"
TITLE_SECONDS = 1.5
SEPARATOR_PX = 4
STILL_AT = 0.6                                     # fraction of the whole video
CRF_CHOICES = ("lowest", "very_low", "low", "medium", "high", "perceptual_lossless")


def quadrants(width: int = WIDTH, height: int = HEIGHT) -> dict[str, tuple[int, int, int, int]]:
    """Pixel rectangles (x, y, w, h), origin top-left, of the four algorithms; they tile the frame."""
    half_w, half_h = width // 2, height // 2
    cells = {"Greedy": (0, 0), "SA": (1, 0), "GA": (0, 1), "Hybrid": (1, 1)}
    return {algo: (col * half_w, row * half_h, half_w, half_h) for algo, (col, row) in cells.items()}


def strip_offset(rect: tuple[int, int, int, int], width: int = WIDTH, height: int = HEIGHT) -> tuple[float, float]:
    """Blender transform offset (pixels from the frame centre, y up) that centres a strip on `rect`."""
    x, y, w, h = rect
    return x + w / 2 - width / 2, height / 2 - (y + h / 2)


def separators(width: int = WIDTH, height: int = HEIGHT, thickness: int = SEPARATOR_PX
               ) -> list[tuple[str, float, float, float, float]]:
    """Dark seam strips as (name, scale_x, scale_y, offset_x, offset_y); a colour strip fills the frame at scale 1."""
    return [("sep_v", thickness / width, 1.0, 0.0, 0.0),
            ("sep_h", 1.0, thickness / height, 0.0, 0.0)]


def label_anchor(rect: tuple[int, int, int, int], width: int = WIDTH, height: int = HEIGHT,
                 margin: int = 28) -> tuple[float, float]:
    """Normalised text location (0..1, origin bottom-left) of the label at the bottom-left of `rect`."""
    x, y, _, h = rect
    return (x + margin) / width, 1.0 - (y + h - margin) / height


def official_numbers(root: Path = ROOT, bench: str = BENCH) -> dict[str, tuple[float, float]]:
    """Final (makespan_min, total_distance_km) per algorithm.

    Greedy / SA / GA come from results/metrics.json. Hybrid is not part of that file: its makespan is
    in results/3d/<bench>_hybrid_sim.json meta, its distance is recomputed by the same deterministic
    hybrid run (seed 0) that exported the sim.
    """
    metrics = json.loads((root / "results" / "metrics.json").read_text())["benchmarks"][bench]
    out = {a: (float(metrics[a]["makespan_min"]), float(metrics[a]["total_distance_km"]))
           for a in ("Greedy", "SA", "GA")}
    meta = json.loads((root / "results" / "3d" / f"{bench}_hybrid_sim.json").read_text())["meta"]
    distance = meta.get("total_distance_km")
    if distance is None:
        distance = _hybrid_distance(root, bench)
    out["Hybrid"] = (float(meta["makespan_min"]), float(distance))
    return out


def _hybrid_distance(root: Path, bench: str) -> float:
    sys.path.insert(0, str(root / "src"))
    from rebalance.io import load_benchmark
    from rebalance.optimizer import hybrid
    from rebalance.pathfinding import scenario_matrix
    from rebalance.simulation import Simulation

    scenario = load_benchmark(root / "benchmarks" / f"{bench}.json")
    sim = Simulation(scenario, hybrid(scenario, scenario_matrix(scenario), seed=0).routes)
    while not sim.done:
        sim.step(0.5)
    return sim.result().total_distance_km


def label_text(algo: str, numbers: dict[str, tuple[float, float]]) -> str:
    """Two-line label: algorithm name and its official final makespan / distance."""
    makespan, distance = numbers[algo]
    return f"{algo}\nfinal {makespan:.1f} min | {distance:.1f} km"


def timeline(video_frames: int, fps: int = FPS, title_seconds: float = TITLE_SECONDS) -> tuple[int, int, int]:
    """(title_frames, first_video_frame, total_frames); Blender frames start at 1."""
    title_frames = round(title_seconds * fps)
    return title_frames, 1 + title_frames, title_frames + video_frames


def parse_args(argv=None) -> argparse.Namespace:
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    parser = argparse.ArgumentParser(prog="compare_videos.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="results/3d/compare_hard.mp4")
    parser.add_argument("--still", help="also write the ~60%% frame to this .png "
                                        "(default: next to --out as compare_hard.png)")
    parser.add_argument("--src-dir", default=str(ROOT / "results" / "3d"), help="directory with hard_<algo>.mp4")
    parser.add_argument("--crf", default="medium", choices=CRF_CHOICES, help="Blender constant rate factor preset")
    parser.add_argument("--preview", action="store_true", help="480x270 quick check, first seconds only")
    return parser.parse_args(argv)


def _media(render, kind: str) -> None:
    """Blender 5 wants the media type set before the file format; older versions have no such property."""
    if hasattr(render.image_settings, "media_type"):
        render.image_settings.media_type = kind


def main(argv=None) -> None:
    args = parse_args(argv)
    import bpy

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    src = Path(args.src_dir).resolve()
    numbers = official_numbers()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.view_settings.view_transform = "Standard"   # keep the colours of the source videos
    seq = scene.sequence_editor_create()
    strips = seq.strips if hasattr(seq, "strips") else seq.sequences

    # title frames and the shared start of the four videos
    first = None
    placed = []
    for channel, algo in enumerate(ALGOS, start=2):
        path = src / f"{BENCH}_{algo.lower()}.mp4"
        if not path.exists():
            raise SystemExit(f"missing source video: {path}")
        placed.append((channel, algo, path))
    title_frames, first, _ = timeline(0)
    video_frames = 0
    for channel, algo, path in placed:
        strip = strips.new_movie(f"v_{algo}", str(path), channel, first)
        video_frames = max(video_frames, strip.duration)
        strip.transform.scale_x = strip.transform.scale_y = 0.5
        strip.transform.offset_x, strip.transform.offset_y = strip_offset(quadrants()[algo])
        strip.mute = False
    _, first, total = timeline(video_frames)

    next_channel = 6
    for name, sx, sy, ox, oy in separators():
        sep = strips.new_effect(name, "COLOR", next_channel, first, length=video_frames)
        sep.color = (0.02, 0.02, 0.03)
        sep.transform.scale_x, sep.transform.scale_y = sx, sy
        sep.transform.offset_x, sep.transform.offset_y = ox, oy
        next_channel += 1
    for algo in ALGOS:
        txt = strips.new_effect(f"label_{algo}", "TEXT", next_channel, first, length=video_frames)
        txt.text = label_text(algo, numbers)
        txt.font_size = 20
        txt.color = (1.0, 1.0, 1.0, 1.0)
        txt.use_box = True
        txt.box_color = (0.0, 0.0, 0.0, 0.55)
        txt.box_margin = 0.006
        txt.location = label_anchor(quadrants()[algo])
        txt.anchor_x, txt.anchor_y = "LEFT", "BOTTOM"
        txt.alignment_x = "LEFT"
        next_channel += 1

    bg = strips.new_effect("title_bg", "COLOR", next_channel, 1, length=title_frames)
    bg.color = (0.03, 0.04, 0.08)
    title = strips.new_effect("title", "TEXT", next_channel + 1, 1, length=title_frames)
    title.text = TITLE
    title.font_size = 46
    title.color = (1.0, 1.0, 1.0, 1.0)
    title.location = (0.5, 0.5)
    title.anchor_x, title.anchor_y = "CENTER", "CENTER"
    title.alignment_x = "CENTER"

    scene.frame_start, scene.frame_end = 1, total
    if args.preview:
        scene.render.resolution_x, scene.render.resolution_y = WIDTH // 3, HEIGHT // 3
        scene.frame_end = min(total, title_frames + 24)
    r = scene.render
    _media(r, "VIDEO")
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = args.crf.upper()
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.gopsize = FPS
    r.ffmpeg.audio_codec = "NONE"
    r.filepath = str(out)

    still = Path(args.still) if args.still else out.with_suffix(".png")
    scene.frame_set(title_frames + 1 + round(STILL_AT * video_frames))
    _media(r, "IMAGE")
    r.image_settings.file_format = "PNG"
    r.filepath = str(still.resolve())
    bpy.ops.render.render(write_still=True)
    _media(r, "VIDEO")
    r.image_settings.file_format = "FFMPEG"
    r.filepath = str(out)

    bpy.ops.render.render(animation=True)
    print(f"compare: wrote {out} ({out.stat().st_size / 1e6:.1f} MB) and {still}")


if __name__ == "__main__":
    main()
