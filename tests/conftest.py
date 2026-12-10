import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def cv_text():
    return (ROOT / "tests" / "fixtures" / "cv_sample.txt").read_text(encoding="utf-8")


@pytest.fixture
def template():
    return (ROOT / "prompts" / "extract_v1.txt").read_text(encoding="utf-8")


class FakeModel:
    """Stands in for the real model. Returns canned answers in order."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        if len(self.answers) == 1:
            return self.answers[0]
        return self.answers.pop(0)


@pytest.fixture
def fake_model():
    return FakeModel


def answer(*skills):
    return json.dumps({"skills": list(skills)})


def skill(name="Python", level="required", found=True, evidence="Programmierung: Python, SQL, JavaScript"):
    return {"skill": name, "level": level, "found": found, "evidence": evidence}
