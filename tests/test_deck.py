"""The deck must be reproducible from the results and contain every mandatory slide."""
import importlib.util
from pathlib import Path

from number_helpers import extract_numbers

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_deck", ROOT / "scripts/build_deck.py")
deck = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deck)


def test_committed_deck_matches_the_results():
    assert (ROOT / "docs/deck/deck.html").read_text(encoding="utf-8") == deck.build()


def test_mandatory_slides_and_images():
    html = deck.build()
    for text in ("Responsibilities", "Live demo", "Pros &amp; Cons", "Future work",
                 "Functionality of other teams used", deck.REPO):
        assert text in html
    assert f'href="{deck.VIDEO}"' in html and (ROOT / "docs/deck/img/video_qr.png").is_file()
    for email in deck.TEAM:
        assert f"{email}@innopolis.university" in html and email in [who for who, _, _ in deck.PEOPLE]
    for image in ("app3d", "city3d", "replan"):
        assert (ROOT / f"docs/deck/img/{image}.jpg").is_file()


def test_talk_has_one_section_per_slide():
    talk = (ROOT / "docs/talk_script.md").read_text(encoding="utf-8")
    assert talk.count("## Slide ") == len(deck.slides())


def test_number_extractor_edge_cases():
    assert extract_numbers("86.2 min, 44%, 171.5 km") == [(86.2, "min"), (44.0, "%"), (171.5, "km")]
    assert extract_numbers("10 mins, 3 kmh, 4 replans") == []
