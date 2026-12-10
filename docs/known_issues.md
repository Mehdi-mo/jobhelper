# Known issues

Things found while building that are real, but out of scope for phase 1.

## Short postings give an unstable score
A posting with fewer than three required skills makes the score jump by
30 points or more if one row is judged differently. Found on the ARWA
kitchen posting, which produced two required skills and a score of 0.
Not fixing: the score is still correct, just fragile.

## A posting can have zero required skills
If every skill comes out as nice_to_have, the score formula would divide
by zero. Fixed in `score()`: the score is `null`, not 0. A posting with
no required skills has no match percentage, and 0 would be a lie.

## Code fences are unwrapped, nothing else is repaired
docs/output_format.md says the code never repairs a bad answer. There is
one exception: if the model wraps its JSON in ```json ... ```, the
wrapper is removed. The wrapper is packaging, not meaning. Nothing
inside the JSON is ever changed - `"nice to have"` with spaces is still
rejected, by design, so that the failure rate stays visible.

## The test set has 6 cases, not 10
docs/plan.md asks for 10 real postings. There are 6: BDO, ZWILLING,
Telefonica, ARWA, Wilhelm Brandenburg, and a London quant role. Four are
missing, and the gaps are known:
  - a very long posting (1000+ words of company culture)
  - another English posting with an English heading
  - a posting with nested bullet lists or broken formatting
  - one in a completely different field (marketing, logistics, HR)

## The answer keys were drafted, not judged
The `expected` blocks in tests/cases/*.json were written from the by-hand
runs in step 2, not by reading each posting fresh. That makes them a
regression net - they catch changes - but not an independent measure of
whether the app is right. Re-judging them by hand is the next real
improvement to this project.

## The source URLs are empty
docs/plan.md says every posting keeps its source URL. The `source_url`
field exists in every case file and is empty, because the links were not
saved when the postings were collected.

## Language levels are judged by a word ladder
The prompt maps "sehr gute Kenntnisse" to C1+ and "gute Kenntnisse" to
B1-B2. Real employers are not consistent about this. The mapping is a
decision, not a fact, and it is why a B2 CV fails a "sehr gute
Deutschkenntnisse" requirement.
