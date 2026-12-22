# News track: condition D, corpus-only expansion

Runs `experiments/news/2026-12-22-lexical-d/` (long development set, both
earlier pools) and `experiments/news/2026-12-22-short-d/` (short acronym set,
its pool plus `evals/news/pool-2026-12-22-short-d.yaml`). Snapshot
`fc5139d1c335`.

## What D is

D is C with the CMS glossary removed from the expansion table. The table then
holds only two things: definitions the corpus states itself, such as
"Affordable Care Act (ACA)", and the production payer aliases. C -> D changes
only where the table comes from. The query construction is the same.

The owner chose this rule on 2026-12-22 over two alternatives: corpus-only
with a cap on ambiguous acronyms, and the glossary kept with an ambiguity cap.
They chose it because the glossary supplied most of C's wrong senses, and
corpus-only is a single change from C.

**Disclosure.** The rule was chosen after C's per-question failures on both
question sets had been seen (doc 03). D's scores on these sets are therefore
optimistic. A held-out set would be needed for an unbiased estimate, and the
owner chose to score on these sets with this caveat instead.

## Judgments

On the long set, D's top 10 held no story that was not already judged, so no
pool was needed. On the short set it returned five new stories, all for
news-short-009 ("Mount Carmel HHS"). Claude graded all five 0, since none
concerns Mount Carmel, and the owner accepted each grade.

## Results

Long set (28 answerable): D is indistinguishable from B and C. MRR strict is
0.826 for all three, nDCG@10 is 0.678 / 0.678 / 0.677, and no question changes
hit@10. Expansion barely matters on this set, as doc 02 §7 found for C.

Short set (41 scored):

| Metric | B | C | D |
|---|---|---|---|
| MRR strict | 0.943 | 0.911 | 0.923 |
| nDCG@10 | 0.910 | 0.890 | 0.903 |
| recall@10 lenient | 0.958 | 0.962 | 0.975 |

The paired differences have 95% CIs, and here is what they show:
- D recovers part of C's loss. C -> D has an MRR difference of +0.012 [0.000, 0.037].
- D still does not beat B. B -> D has an MRR difference of -0.020 [-0.069, 0.024].
- No difference is clearly away from zero on 41 questions.

D's higher recall@10 lenient (0.975) comes from grade-1 stories ranked 6 to 10,
and it is not matched by a gain at the top of the ranking.

## Where D differs from B and C

Five questions rank differently across B, C and D (MRR strict):

| Question | Query | B | C | D | D's expansion |
|---|---|---|---|---|---|
| 002 | Optum AI claims | 1.00 | 0.50 | 0.50 | UHC, UnitedHealth, UnitedHealthcare |
| 011 | CY 2027 physician fee schedule | 1.00 | 0.33 | 0.33 | Calendar Year |
| 013 | Centene CHOICE | 0.50 | 0.33 | 0.33 | WellCare |
| 018 | FDA CMS AI states | 1.00 | 0.50 | 1.00 | Food and Drug Administration s |
| 022 | OMB Review Choice Demonstration | 0.50 | 1.00 | 1.00 | Office of Management and Budget |

The rows show four things:
- **Fixed by dropping the glossary:** 018. In C it lost rank to the glossary's expansions: "Audit Intermediary" for AI, and the CMS full names, which match a large share of the corpus.
- **Kept:** D keeps C's gain on 022, from a corpus definition.
- **Still hurt in D:** 002 and 013, from the payer aliases. Expanding Optum to its parent company, or Centene to WellCare, pulls in stories about the parent that are not about the query's event.
- **Correct but too general:** 011's corpus definition, "Calendar Year".

So the remaining harm is no longer wrong senses. It is correct expansions that
are too broad for a specific event query.

One parsing quirk: the corpus definition for FDA was captured as "Food and
Drug Administration s", from a possessive in the source text. It did not
change 018's ranking. It is recorded here and not fixed, since fixing it after
seeing this result would be tuning.

## Reading

Dropping the glossary removes the wrong-sense failures. It does not make
expansion beat no expansion on these sets. B remains the best condition on
both sets. Payer-alias expansion is now the main source of harm, and testing
that would be a separate condition (D without payer aliases), which is not run
here.

## Reproduce

```bash
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --pool evals/news/pool-2026-11-29.yaml --pool evals/news/pool-2026-11-30-c.yaml
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --questions evals/news/questions-short.yaml \
    --pool evals/news/pool-2026-12-20-short.yaml \
    --pool evals/news/pool-2026-12-22-short-d.yaml
```

`tests/research/test_news_pool.py::test_committed_short_runs_reproduce`
re-scores both committed runs.
