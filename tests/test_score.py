from jobhelper.engine import score, verify
from tests.conftest import skill


def checked(*skills):
    return verify(list(skills), "Programmierung: Python, SQL, JavaScript")


def test_all_required_found():
    out = score(checked(skill("Python"), skill("SQL")))
    assert out == {"required_total": 2, "required_found": 2, "score": 100}


def test_half_found():
    out = score(checked(skill("Python"), skill("SAP", found=False, evidence=None)))
    assert out["score"] == 50


def test_nice_to_have_never_counts():
    out = score(
        checked(
            skill("Python"),
            skill("Power BI", level="nice_to_have", found=False, evidence=None),
        )
    )
    assert out["required_total"] == 1
    assert out["score"] == 100


def test_no_required_skills_gives_none_not_zero():
    out = score(checked(skill("Power BI", level="nice_to_have", found=False, evidence=None)))
    assert out["required_total"] == 0
    assert out["score"] is None


def test_empty_list_does_not_crash():
    assert score([])["score"] is None


def test_score_is_a_whole_number():
    out = score(
        checked(
            skill("Python"),
            skill("A", found=False, evidence=None),
            skill("B", found=False, evidence=None),
        )
    )
    assert out["score"] == 33


def test_an_invented_quote_lowers_the_score():
    out = score(checked(skill("Python"), skill("SAP", evidence="made up")))
    assert out["score"] == 50
