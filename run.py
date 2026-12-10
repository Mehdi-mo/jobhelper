#!/usr/bin/env python3
"""Job Helper - the command line.

The only file that reads input and prints output.

    python run.py a_posting.txt
    python run.py a_posting.txt --cv other_cv.txt --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jobhelper import engine
from jobhelper.model_client import ApiError, load_dotenv, make_client

# A canned answer for --demo, so the output can be seen without an API key.
DEMO_ANSWER = """{
  "skills": [
    {"skill": "Gute Kenntnisse in Excel", "level": "required", "found": true,
     "evidence": "Datenanalyse: pandas, NumPy, Excel (Pivot, Formeln)"},
    {"skill": "Erste Erfahrung mit Power BI", "level": "nice_to_have", "found": false,
     "evidence": null},
    {"skill": "Gute Deutschkenntnisse", "level": "required", "found": true,
     "evidence": "Deutsch Muttersprache"},
    {"skill": "Gute Englischkenntnisse", "level": "required", "found": true,
     "evidence": "Englisch C1"},
    {"skill": "Erfahrung mit SAP BW/4HANA", "level": "required", "found": true,
     "evidence": "Fuenf Jahre SAP-Erfahrung bei einem Grosskonzern"}
  ]
}"""

HERE = Path(__file__).resolve().parent
PROMPT_FILE = HERE / "prompts" / "extract_v1.txt"


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        sys.exit(f"File not found: {path}")
    except UnicodeDecodeError:
        sys.exit(f"{path} is not plain UTF-8 text. Phase 1 reads plain text only.")


def print_report(result: dict) -> None:
    for warning in result["warnings"]:
        print(f"!  {warning}")
    if result["warnings"]:
        print()

    required = [s for s in result["skills"] if s["level"] == "required"]
    optional = [s for s in result["skills"] if s["level"] == "nice_to_have"]

    def show(rows):
        for row in rows:
            mark = "OK  " if row["found"] else "--  "
            print(f"  {mark}{row['skill']}")
            if row["evidence"] and row["evidence_ok"]:
                print(f"        proof: {row['evidence'][:100]}")
            elif row["evidence"] and row["evidence_ok"] is False:
                print("        the model quoted something that is NOT in the CV")

    print("REQUIRED")
    show(required) if required else print("  (none)")
    print()
    print("NICE TO HAVE")
    show(optional) if optional else print("  (none)")
    print()

    if result["score"] is None:
        print("SCORE: none - this posting has no required skills")
    else:
        print(
            f"SCORE: {result['score']} "
            f"({result['required_found']} of {result['required_total']} required skills)"
        )
    if result["invented_quotes"]:
        print(f"WARNING: the model invented {result['invented_quotes']} quote(s).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score a job posting against your CV.")
    parser.add_argument("posting", help="text file holding the job posting")
    parser.add_argument("--cv", default="cv.txt", help="text file holding your CV")
    parser.add_argument("--json", action="store_true", help="print raw JSON instead")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="use a canned answer instead of a real model (no API key needed)",
    )
    args = parser.parse_args()

    load_dotenv(str(HERE / ".env"))

    posting_text = read_text(Path(args.posting))
    cv_text = read_text(Path(args.cv))
    template = read_text(PROMPT_FILE)

    try:
        if args.demo:
            print("DEMO MODE: canned answer, no model was called.\n")
            call_model = lambda _prompt: DEMO_ANSWER  # noqa: E731
        else:
            call_model = make_client()
        result = engine.analyse(posting_text, cv_text, call_model, template)
    except engine.EmptyInputError as err:
        sys.exit(f"Nothing to do: {err}")
    except engine.InvalidModelOutputError as err:
        sys.exit(f"The model broke the output format twice in a row.\n\n{err}")
    except ApiError as err:
        sys.exit(f"Could not get an answer from the model.\n{err}")

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print_report(result)


if __name__ == "__main__":
    main()
