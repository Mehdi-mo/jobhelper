# Output format

The contract between the model and my code. If the model breaks it, the
code stops and says so. The code never guesses what the model meant.

## 1. What the model returns

Exactly this, and nothing else. No text before, no text after, no code
fences:

```json
{
  "skills": [
    {
      "skill": "Python or R",
      "level": "required",
      "found": true,
      "evidence": "Programmierung: Python, C++, SQL, Pine Script, MQL5"
    }
  ]
}
```

### The fields

| field | type | allowed values | notes |
|---|---|---|---|
| `skills` | list of objects | — | an empty list is valid |
| `skill` | text | any non-empty text | — |
| `level` | text | `"required"` or `"nice_to_have"` | nothing else |
| `found` | true / false | `true` or `false` | not a string |
| `evidence` | text or null | any text, or `null` | `null` only when `found` is false |

Field names are lowercase English with underscores, exactly as written
above. `"nice to have"`, `"niceToHave"` and `"NICE_TO_HAVE"` are all
invalid.

## 2. What makes an answer invalid

The whole answer is rejected if any of these is true:

1. The text is not valid JSON.
2. The top level is not an object, or has no `skills` key.
3. `skills` is not a list.
4. A skill is missing any of the four fields.
5. A field has the wrong type.
6. `level` is not exactly `"required"` or `"nice_to_have"`.
7. `found` is true and `evidence` is `null`.
8. `found` is false and `evidence` is not `null`.

Extra fields I did not ask for are **not** an error. The code reads the
four it knows and ignores the rest.

An empty `skills` list is **not** an error. Some postings really do ask
for nothing a CV could prove.

## 3. What the code does with an invalid answer

1. Ask the model one more time, with the same prompt.
2. If the second answer is also invalid, stop with an error that says
   which of the eight checks failed and shows the first 500 characters
   of what came back.

No silent repair. The code never decides that `"nice to have"` probably
meant `"nice_to_have"`. A tool that quietly fixes the model's mistakes
hides how often the model makes them.

## 4. What is NOT in the model's answer

- **The score.** My code calculates it.
- **Any counting.** My code counts.
- **The posting's source URL and save date.** My code holds those. The
  model never sees them, so it can never invent them.
- **Anything about me.** No name, no summary, no advice, no suggestions
  for my CV.

## 5. What my code returns

After `verify()` and `score()` have run:

```json
{
  "skills": [
    {
      "skill": "Python or R",
      "level": "required",
      "model_found": true,
      "evidence": "Programmierung: Python, C++, SQL, Pine Script, MQL5",
      "evidence_ok": true,
      "found": true
    }
  ],
  "required_total": 5,
  "required_found": 4,
  "score": 80
}
```

### Why there are three found-fields

- `model_found` — what the model claimed.
- `evidence_ok` — true if the evidence text was actually found in the CV
  text, false if it was not, `null` if there was no evidence to check.
- `found` — what counts. True only when `model_found` **and**
  `evidence_ok` are both true.

Keeping all three costs one line of code and tells me how often the model
invents quotes. One combined field cannot tell a missing skill apart from
a made-up one.

### The score

```
score = required_found / required_total x 100
```

Rounded to a whole number.

`nice_to_have` skills appear in the output and never enter the score.

If `required_total` is 0, the score is **null**, not 0. A posting with no
required skills has no match percentage, and 0 would be a lie. (See
known_issues.md.)
