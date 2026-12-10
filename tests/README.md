# Test set

Ten real job postings, with the answers I believe are correct.

## Layout

Each case is two files in `cases/`, sharing a name:

    01_bdo.txt     the posting, plain text, exactly as published
    01_bdo.json    where it came from, and what the answer should be

## The posting file

Plain text. Copied from the real posting, not cleaned up, not shortened.
Messy input is the point - the app will meet messy input.

Recruiter names, phone numbers and email addresses are removed. They are
other people's personal data and this repo is public. Nothing else is
changed.

## The case file

    {
      "id":         short name, same as the file name
      "title":      the job title
      "company":    who posted it
      "source_url": where I found it
      "saved_on":   the day I saved it (YYYY-MM-DD)
      "language":   "de", "en", or "mixed"
      "expected":   what I think the right answer is
    }

### expected

    "must_include"      skills that MUST appear in the output.
                        Matched as a substring, ignoring upper/lower case.
    "must_not_include"  skills that must NOT appear. Usually things from
                        the tasks section, or soft wishes.
    "required_count"    [low, high] - how many required skills I expect.
    "score"             [low, high] - the match score I expect.

Counts and scores are ranges, not single numbers. The model is not
deterministic: the same input can give a slightly different answer. A
test that demands exactly 6 will fail on a good run. A test that demands
5 to 7 fails only when something is actually wrong.

## About the CV

The expected answers were written against my own CV, which is not in this
repo - it has my phone number and private email in it.

To run the set yourself you need your own `cv.txt` in the project root.
The format checks and the evidence-quote checks will work with any CV.
The `score` and `must_include` numbers are mine and will not match yours.

## Two kinds of check

HARD - exact, must always pass, never a range:
  - the answer is valid JSON
  - it passes all eight checks in docs/output_format.md
  - every evidence quote really appears in the CV text
  - no skill is listed twice

SOFT - judgement, allowed to wobble inside a range:
  - must_include / must_not_include
  - required_count
  - score

A hard check that fails is a bug. A soft check that fails is a
conversation.
