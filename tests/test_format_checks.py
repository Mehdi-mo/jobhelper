"""One test for each of the eight checks in docs/output_format.md."""

import json

import pytest

from jobhelper.engine import InvalidModelOutputError, parse_answer
from tests.conftest import answer, skill


def fails_with(text, number):
    with pytest.raises(InvalidModelOutputError) as caught:
        parse_answer(text)
    assert f"Check {number}:" in str(caught.value)


def test_check_1_not_json():
    fails_with("Sure! Here are the skills you asked for.", 1)


def test_check_2_not_an_object():
    fails_with('["Python", "SQL"]', 2)


def test_check_2_no_skills_key():
    fails_with('{"result": []}', 2)


def test_check_3_skills_not_a_list():
    fails_with('{"skills": "Python"}', 3)


def test_check_4_missing_field():
    fails_with(json.dumps({"skills": [{"skill": "Python", "level": "required"}]}), 4)


def test_check_5_found_is_a_string():
    bad = skill()
    bad["found"] = "true"
    fails_with(answer(bad), 5)


def test_check_6_wrong_level_spelling():
    fails_with(answer(skill(level="nice to have")), 6)


def test_check_6_rejects_capitals():
    fails_with(answer(skill(level="Required")), 6)


def test_check_7_found_without_evidence():
    bad = skill(found=True)
    bad["evidence"] = None
    fails_with(answer(bad), 7)


def test_check_8_not_found_but_has_evidence():
    fails_with(answer(skill(found=False, evidence="something")), 8)


def test_empty_skills_list_is_allowed():
    assert parse_answer('{"skills": []}') == []


def test_extra_fields_are_dropped_not_rejected():
    noisy = skill()
    noisy["confidence"] = 0.9
    noisy["comment"] = "looks good"
    out = parse_answer(answer(noisy))
    assert set(out[0]) == {"skill", "level", "found", "evidence"}


def test_code_fences_are_unwrapped():
    wrapped = "```json\n" + answer(skill()) + "\n```"
    assert len(parse_answer(wrapped)) == 1


def test_error_message_shows_what_came_back():
    with pytest.raises(InvalidModelOutputError) as caught:
        parse_answer("I am sorry, I cannot help with that.")
    assert "I am sorry" in str(caught.value)
