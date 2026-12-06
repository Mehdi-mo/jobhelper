# Known issues

Things found during building that are real, but out of scope for phase 1.

## Short postings give an unstable score
A posting with fewer than three required skills makes the score jump by
30 points or more if one row is judged differently. Found on the ARWA
kitchen posting, which produced two required skills and a score of 0.
Not fixing: the score is still correct, just fragile.

## A posting can have zero required skills
If every skill comes out as nice_to_have, the score formula divides by
zero and Python stops with ZeroDivisionError. Found on the London
quant posting, which says "You don't need to have all of the above".
Must be handled in score() in step 6, not left to crash.