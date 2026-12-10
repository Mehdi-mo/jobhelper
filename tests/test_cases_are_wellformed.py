"""Every case in tests/cases/ must have its posting file and a sane key."""

import json
from pathlib import Path

import pytest

CASES = Path(__file__).resolve().parent / "cases"
CASE_FILES = sorted(CASES.glob("*.json"))


def test_there_are_cases():
    assert CASE_FILES, "no test cases found in tests/cases/"


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_case_is_wellformed(path):
    case = json.loads(path.read_text(encoding="utf-8"))

    for field in ("id", "title", "company", "source_url", "saved_on", "language", "expected"):
        assert field in case, f"{path.name} has no '{field}'"

    assert case["id"] == path.stem
    assert (CASES / f"{path.stem}.txt").exists(), f"{path.stem}.txt is missing"
    assert case["language"] in ("de", "en", "mixed")

    expected = case["expected"]
    for field in ("must_include", "must_not_include", "required_count", "score"):
        assert field in expected, f"{path.name} expected has no '{field}'"

    low, high = expected["required_count"]
    assert 0 <= low <= high

    low, high = expected["score"]
    assert 0 <= low <= high <= 100


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_posting_text_is_not_empty(path):
    text = (CASES / f"{path.stem}.txt").read_text(encoding="utf-8")
    assert len(text.strip()) > 200, f"{path.stem}.txt looks too short to be real"


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_no_contact_details_were_left_in(path):
    """Other people's phone numbers and emails do not belong in a public repo."""
    import re

    text = (CASES / f"{path.stem}.txt").read_text(encoding="utf-8")
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), "an email address is still in there"
    assert not re.search(r"\+49[\s\d/-]{8,}", text), "a phone number is still in there"
