"""The landing page's concept counts must match the curriculum files."""

import re
from pathlib import Path

import pytest

from tinsel_edu.curriculum_files import load_curricula

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "apps/web/src/pages/LandingPage.tsx").read_text(encoding="utf-8")
CLASSES = {
    "JSS1": "jss1",
    "JSS2": "jss2",
    "JSS3": "jss3",
    "SS1": "sss1",
    "SS2": "sss2",
    "SS3": "sss3",
}


@pytest.fixture(scope="module")
def concepts() -> list[str]:
    loaded = load_curricula([ROOT / "curricula/nerdc/sss3-mathematics"])
    return [concept.concept_id for concept in loaded.curriculum.concepts]


@pytest.mark.parametrize(("label", "prefix"), CLASSES.items())
def test_concept_count_on_the_landing_page_is_true(
    label: str, prefix: str, concepts: list[str]
) -> None:
    shown = re.search(rf'level: "{label}",\s*concepts: (\d+)', PAGE)

    assert shown is not None
    assert int(shown[1]) == sum(item.startswith(f"{prefix}_") for item in concepts)
