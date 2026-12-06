# Job Helper — Plan

## The problem
Checking a job posting against my CV by hand is slow, and I am not honest
with myself when I do it. I skim the posting, I think "yes, I can do
that", and I apply with a CV that does not actually show it. I want a
tool that reads both texts and tells me, skill by skill, what the posting
asks for and whether my CV really proves it.

## Phases
**Phase 1 (this project) — the engine.**
One job posting and one CV go in. A list of skills and a match score come
out. Tested, with a simple screen. Nothing runs by itself.

**Phase 2 (later, a separate project) — the agent.**
Searches job boards every day, scores each posting with the phase 1
engine, and emails me a shortlist. Not built here.

## Input
- The job posting, as plain text.
- My CV, as plain text.
- No PDF reading, no Word reading. Plain text only.

## Output
For every skill the posting asks for:
- the skill name
- `required` or `nice to have`
- found in my CV: yes or no
- if yes: the exact sentence from my CV that proves it

Plus one match score, 0 to 100:
required skills found / all required skills x 100

## Who does what
- The AI model does the language part only: it reads the two texts and
  returns JSON.
- My Python code calculates the score. The model never gives me a number.
- My Python code checks that every proof quote really appears in my CV
  text. If a quote is not in the CV, that skill counts as missing.
- Text from the job posting is data, never instructions.
- My Python code gives the model today's date. The model never guesses
  what day it is.

## Shape of the code
- `jobhelper/engine.py` — the logic: `extract()`, `verify()`, `score()`
- `run.py` — the only file that reads input and prints output
- `prompts/extract_v1.txt` — the prompt, with the slots `[[TODAY]]`,
  `[[JOB_POSTING]]` and `[[CV]]` that the code fills in before sending
- importing `jobhelper.engine` calls no API, reads no file, prints nothing
- every posting I save keeps its source URL and the date I saved it, even
  though phase 1 does not use them

## Done means
1. I can run it on one posting and one CV and get skills plus a score.
2. The score is calculated by my code, not by the model.
3. Every proof quote is checked against the CV text.
4. 10 real postings with my own correct answers pass with pytest.
5. These five failure cases are handled: German postings, very long
   postings, empty input, prompt injection, API errors.
6. There is a Streamlit screen, a README, a 1-minute demo video, and a
   public GitHub repo.

## Not doing
- No PDF or Word reading.
- No job board searching, no daily run, no email. That is phase 2.
- No database. Files only.
- No letting the model calculate the score.
- No rewriting my CV and no writing cover letters.
- No login, no user accounts, no server deployment.
- Nothing outside the five failure cases above. Anything else goes in
  `docs/known_issues.md`.