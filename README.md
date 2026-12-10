# Job Helper

Reads a job posting and my CV, and tells me - skill by skill - what the
posting asks for, whether my CV actually proves it, and with which
sentence.

```
REQUIRED
  OK  Gute Kenntnisse in Excel
        proof: Datenanalyse: pandas, NumPy, Excel (Pivot, Formeln)
  OK  Gute Deutschkenntnisse
        proof: Deutsch Muttersprache
  --  Erfahrung mit SAP BW/4HANA
        the model quoted something that is NOT in the CV

NICE TO HAVE
  --  Erste Erfahrung mit Power BI

SCORE: 75 (3 of 4 required skills)
WARNING: the model invented 1 quote(s).
```

## The idea

Checking a posting against your own CV by hand is slow, and nobody is
honest with themselves while doing it. You skim, you think "yes, I can do
that", and you apply with a CV that does not show it.

A language model is good at reading messy text and bad at being trusted.
So this project splits the work:

| Job | Who does it |
|---|---|
| Read both texts, list the skills, quote the proof | the model |
| Check every quote really appears in the CV | Python |
| Count required skills and calculate the score | Python |
| Decide what "required" means | the prompt, in a file |

The model never returns a number. If it returns one anyway, it is thrown
away.

## The part I would show an interviewer

**The model has to quote the CV, and the quote is checked.**

For every skill it claims to have found, the model must copy the exact
sentence from the CV that proves it. Python then searches the CV text for
that sentence, ignoring upper/lower case and line breaks. If the sentence
is not there, the skill counts as **missing**, and the run reports how
many quotes were invented.

That turns "do you trust the model?" into a number you can watch.

The result keeps all three facts, not one:

| field | meaning |
|---|---|
| `model_found` | what the model claimed |
| `evidence_ok` | whether the quote is really in the CV |
| `found` | what counts: both of the above true |

One combined field cannot tell a missing skill apart from an invented
one. They need different fixes, so they are stored separately.

## Prompt injection

A job posting is data, never instructions. Three things enforce that:

1. Both texts are wrapped in delimiters, and any `</job_posting>` or
   `</cv>` inside the input is stripped first - so a posting cannot close
   the data block and have the rest read as orders.
2. The prompt names the attack and says to ignore it.
3. Even if the model obeys an attack completely, the score is calculated
   in Python and the invented quotes fail the CV check. There is a test
   for exactly this (`test_an_injected_score_cannot_reach_the_result`).

## Running it

```bash
pip install -r requirements.txt

cp .env.example .env          # then put your key in .env
```

The default provider is Groq, which has a free tier and no credit card
(console.groq.com). Any OpenAI-compatible endpoint works - change
`LLM_BASE_URL` and `LLM_MODEL` in `.env`.

Put your CV as plain text in `cv.txt` in the project folder. It is in
`.gitignore` and never leaves your machine.

```bash
python run.py a_posting.txt                 # the command line
python run.py a_posting.txt --json          # raw JSON
python run.py a_posting.txt --demo          # canned answer, no API key
streamlit run app.py                        # the screen
```

## Tests

```bash
python -m pytest tests -q
```

64 tests, no API key needed - the model is replaced by a fake that
returns canned answers.

| file | what it covers |
|---|---|
| `test_format_checks.py` | one test per check in `docs/output_format.md` |
| `test_verify.py` | real quotes, invented quotes, line breaks, capitals |
| `test_score.py` | counting, nice-to-have, rounding, no-required-skills |
| `test_failure_modes.py` | German, very long, empty, injection, API errors |
| `test_engine_is_pure.py` | importing the engine opens no connection |
| `test_cases_are_wellformed.py` | the test set itself |

`tests/cases/` holds six real job postings with the answers I expect:
German, English, mixed, junior, senior, and one kitchen job my CV should
score 0 on. Counts and scores are **ranges**, because the model is not
deterministic and a test that demands an exact number cries wolf.

Recruiter names, phone numbers and emails were removed from the postings;
a test enforces that none crept back in.

## How it was built

In order, before any code existed:

1. `docs/plan.md` - the problem, the input, the output, and what I will
   **not** build.
2. `prompts/extract_v1.txt` - the prompt, tested by hand on six real
   postings over seven versions. Fourteen bugs, including: the model
   reading the job's *duties* as requirements, "is desirable" treated as
   mandatory, and a sentence saying "finance experience is not necessary"
   being turned into a missing skill.
3. `docs/output_format.md` - the eight things that make an answer
   invalid, and the rule that bad answers are rejected rather than
   quietly repaired.

Only then the code.

## Not doing

No PDF reading. No job board searching, no scheduled runs, no email -
that is a separate phase 2 project. No database. No CV rewriting. No
letting the model do arithmetic.

`docs/known_issues.md` holds everything found and consciously left alone.
