"""Job Helper - the engine.

Pure logic. Importing this module calls no API, reads no file and prints
nothing. Everything it needs is handed in as an argument.

    build_prompt()  fill the prompt template with today, posting and CV
    parse_answer()  model text -> checked skills, or raise
    extract()       prompt -> model -> checked skills (one retry)
    verify()        check every evidence quote against the CV text
    score()         count required skills, work out the match score
    analyse()       extract + verify + score in one call

The contract this file enforces is written in docs/output_format.md.
"""

from __future__ import annotations

import json
import re
from datetime import date

# A posting longer than this is cut off. Normal postings are 2-6k.
MAX_POSTING_CHARS = 20_000
MAX_CV_CHARS = 20_000

LEVELS = ("required", "nice_to_have")
FIELDS = ("skill", "level", "found", "evidence")


class EngineError(Exception):
    """Every error this module raises."""


class EmptyInputError(EngineError):
    """The posting or the CV was empty."""


class InvalidModelOutputError(EngineError):
    """The model broke the contract in docs/output_format.md."""

    def __init__(self, check: str, raw: str = ""):
        self.check = check
        self.raw = (raw or "")[:500]
        super().__init__(f"{check}\n--- first 500 chars of the answer ---\n{self.raw}")


# --------------------------------------------------------------------------
# building the prompt
# --------------------------------------------------------------------------

# Anything that could close one of our own delimiters is removed from the
# input texts. Without this, a posting containing "</job_posting>" could
# end the data block early and have the rest read as instructions.
_TAG_RE = re.compile(r"</?\s*(job_posting|cv)\s*>", re.IGNORECASE)


def _strip_tags(text: str) -> str:
    return _TAG_RE.sub(" ", text)


def _truncate(text: str, limit: int) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    cut = text[:limit]
    # prefer to stop at a line break so we do not end mid-word
    nl = cut.rfind("\n")
    if nl > limit * 0.8:
        cut = cut[:nl]
    return cut, True


def build_prompt(
    template: str,
    posting_text: str,
    cv_text: str,
    today: str | None = None,
    max_posting_chars: int = MAX_POSTING_CHARS,
    max_cv_chars: int = MAX_CV_CHARS,
) -> tuple[str, list[str]]:
    """Fill the template. Returns (prompt, warnings)."""
    if not posting_text or not posting_text.strip():
        raise EmptyInputError("The job posting is empty.")
    if not cv_text or not cv_text.strip():
        raise EmptyInputError("The CV is empty.")

    warnings: list[str] = []
    today = today or date.today().isoformat()

    posting, posting_cut = _truncate(_strip_tags(posting_text), max_posting_chars)
    cv, cv_cut = _truncate(_strip_tags(cv_text), max_cv_chars)

    if posting_cut:
        warnings.append(
            f"The posting was longer than {max_posting_chars} characters and was cut off."
        )
    if cv_cut:
        warnings.append(
            f"The CV was longer than {max_cv_chars} characters and was cut off."
        )

    prompt = (
        template.replace("[[TODAY]]", today)
        .replace("[[JOB_POSTING]]", posting)
        .replace("[[CV]]", cv)
    )
    return prompt, warnings


# --------------------------------------------------------------------------
# reading the model's answer
# --------------------------------------------------------------------------

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


def _unwrap_fences(raw: str) -> str:
    """Remove a ```json ... ``` wrapper if the model added one.

    This is the one thing we unwrap. We never change the meaning of a
    value - see docs/output_format.md, section 3.
    """
    m = _FENCE_RE.match(raw or "")
    return m.group(1) if m else (raw or "")


def parse_answer(raw: str) -> list[dict]:
    """Model text -> list of skills. Raises InvalidModelOutputError."""
    text = _unwrap_fences(raw)

    try:
        answer = json.loads(text)
    except (ValueError, TypeError):
        raise InvalidModelOutputError("Check 1: the answer is not valid JSON.", raw)

    if not isinstance(answer, dict):
        raise InvalidModelOutputError("Check 2: the top level is not an object.", raw)
    if "skills" not in answer:
        raise InvalidModelOutputError("Check 2: there is no 'skills' key.", raw)

    skills = answer["skills"]
    if not isinstance(skills, list):
        raise InvalidModelOutputError("Check 3: 'skills' is not a list.", raw)

    clean: list[dict] = []
    for i, item in enumerate(skills):
        where = f"skill number {i + 1}"
        if not isinstance(item, dict):
            raise InvalidModelOutputError(f"Check 5: {where} is not an object.", raw)

        for field in FIELDS:
            if field not in item:
                raise InvalidModelOutputError(
                    f"Check 4: {where} has no '{field}' field.", raw
                )

        name = item["skill"]
        if not isinstance(name, str) or not name.strip():
            raise InvalidModelOutputError(
                f"Check 5: {where} has an empty or non-text 'skill'.", raw
            )

        level = item["level"]
        if level not in LEVELS:
            raise InvalidModelOutputError(
                f"Check 6: {where} has level {level!r}, not 'required' or 'nice_to_have'.",
                raw,
            )

        found = item["found"]
        if not isinstance(found, bool):
            raise InvalidModelOutputError(
                f"Check 5: {where} has 'found' = {found!r}, which is not true or false.",
                raw,
            )

        evidence = item["evidence"]
        if evidence is not None and not isinstance(evidence, str):
            raise InvalidModelOutputError(
                f"Check 5: {where} has 'evidence' that is neither text nor null.", raw
            )

        if found and evidence is None:
            raise InvalidModelOutputError(
                f"Check 7: {where} is found but has no evidence.", raw
            )
        if not found and evidence is not None:
            raise InvalidModelOutputError(
                f"Check 8: {where} is not found but has evidence.", raw
            )

        # extra fields the model invented are dropped, not an error
        clean.append(
            {"skill": name.strip(), "level": level, "found": found, "evidence": evidence}
        )

    return clean


def extract(
    posting_text: str,
    cv_text: str,
    call_model,
    template: str,
    today: str | None = None,
    attempts: int = 2,
) -> dict:
    """Ask the model and check its answer. One retry, then give up loudly.

    `call_model` is any function that takes a prompt string and returns
    the model's reply as a string. The engine never opens a connection
    itself.
    """
    prompt, warnings = build_prompt(template, posting_text, cv_text, today=today)

    last_error: InvalidModelOutputError | None = None
    for attempt in range(1, attempts + 1):
        raw = call_model(prompt)
        try:
            skills = parse_answer(raw)
        except InvalidModelOutputError as err:
            last_error = err
            if attempt < attempts:
                warnings.append(f"Attempt {attempt} broke the format. Asked again.")
            continue
        return {"skills": skills, "warnings": warnings}

    raise last_error  # type: ignore[misc]


# --------------------------------------------------------------------------
# checking the quotes
# --------------------------------------------------------------------------

_WHITESPACE_RE = re.compile(r"\s+")


def _normalise(text: str) -> str:
    """Lower case, and every run of spaces/newlines becomes one space.

    A CV copied out of a PDF has line breaks in the middle of sentences.
    Without this, a true quote would fail only because the CV wrapped.
    """
    return _WHITESPACE_RE.sub(" ", text).strip().casefold()


def verify(skills: list[dict], cv_text: str) -> list[dict]:
    """Check every evidence quote against the CV text."""
    cv_norm = _normalise(cv_text)
    checked: list[dict] = []
    for item in skills:
        evidence = item["evidence"]
        if evidence is None:
            evidence_ok = None
        else:
            evidence_ok = _normalise(evidence) in cv_norm
        checked.append(
            {
                "skill": item["skill"],
                "level": item["level"],
                "model_found": item["found"],
                "evidence": evidence,
                "evidence_ok": evidence_ok,
                "found": bool(item["found"] and evidence_ok),
            }
        )
    return checked


# --------------------------------------------------------------------------
# the score
# --------------------------------------------------------------------------


def score(checked: list[dict]) -> dict:
    """required found / all required x 100, rounded. None if no required."""
    required = [s for s in checked if s["level"] == "required"]
    total = len(required)
    found = sum(1 for s in required if s["found"])
    value = None if total == 0 else round(found / total * 100)
    return {"required_total": total, "required_found": found, "score": value}


def analyse(
    posting_text: str,
    cv_text: str,
    call_model,
    template: str,
    today: str | None = None,
) -> dict:
    """The whole thing: ask, check the quotes, count."""
    got = extract(posting_text, cv_text, call_model, template, today=today)
    checked = verify(got["skills"], cv_text)
    result = {"skills": checked, "warnings": got["warnings"]}
    result.update(score(checked))
    result["invented_quotes"] = sum(
        1 for s in checked if s["model_found"] and s["evidence_ok"] is False
    )
    return result
