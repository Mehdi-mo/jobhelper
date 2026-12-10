"""verify() is the safety net: a quote that is not in the CV does not count."""

from jobhelper.engine import verify
from tests.conftest import skill


def test_a_real_quote_is_accepted(cv_text):
    out = verify([skill(evidence="Programmierung: Python, SQL, JavaScript")], cv_text)
    assert out[0]["evidence_ok"] is True
    assert out[0]["found"] is True


def test_an_invented_quote_is_caught(cv_text):
    out = verify([skill(evidence="Fuenf Jahre Berufserfahrung bei SAP")], cv_text)
    assert out[0]["model_found"] is True
    assert out[0]["evidence_ok"] is False
    assert out[0]["found"] is False


def test_a_quote_broken_across_lines_still_matches(cv_text):
    # the CV wraps this sentence; the model may quote it as one line
    quoted = "Taeglicher automatisierter Import aus einer offenen API"
    out = verify([skill(evidence=quoted)], cv_text)
    assert out[0]["evidence_ok"] is True


def test_different_capitals_still_match(cv_text):
    out = verify([skill(evidence="PROGRAMMIERUNG: python, sql, javascript")], cv_text)
    assert out[0]["evidence_ok"] is True


def test_missing_skill_has_no_quote_to_check(cv_text):
    out = verify([skill(found=False, evidence=None)], cv_text)
    assert out[0]["evidence_ok"] is None
    assert out[0]["found"] is False


def test_the_model_claim_is_kept_separately(cv_text):
    out = verify([skill(evidence="not in the cv at all")], cv_text)
    assert out[0]["model_found"] is True and out[0]["found"] is False
