# 03. News track: short acronym queries

Runs `experiments/news/2026-12-20-short-frozen/` (the frozen judgments only)
and `experiments/news/2026-12-20-short-pooled/` (plus the pool), both on
`evals/news/questions-short.yaml`. Development data, one annotator, judged
from titles and summaries.

## 1. Why this set exists

The long questions (doc 02) could not separate A0, A1u and A1, because all
three returned nothing on most of them, and they could not test acronym
expansion, because B already had the words it needed (doc 02 §7). Short
queries led by an acronym are where both comparisons have something to
measure.

## 2. How the set was built

The selection rule was fixed before drafting and is recorded in the file's
`_meta.selection_rule`; the alias table was not consulted.

- **Acronyms:** every token of 2 to 6 capitals in at least 3 snapshot titles,
  minus 13 that are not abbreviations in these titles. That gives 43.
- **Anchor:** the most recent story whose title contains the acronym and is
  not already another acronym's anchor. Its event defines the question.
- **Query:** the acronym plus up to three words naming that event.

The owner vetted the set tier by tier (recorded in `vetting_tiers` in `evals/news/questions-short.yaml`): the queries first (41
accepted, 025 and 042 rejected as duplicates of another item's event), then
the grade-2 stories (two for 031 lowered to grade 1), then the grade-1 stories.

The pool of every condition's top 10 added 400 stories. Claude graded them
(2 at grade 2, 19 at grade 1, 379 at 0) and the owner accepted the grades as
drafted, **not reviewed item by item**. Every number in the pooled run rests
on those unreviewed grades for 21 of its units.

## 3. Results (pooled)

| Metric | A0 | A1u | A1 | B | C |
|---|---|---|---|---|---|
| MRR strict | 0.880 | 0.902 | 0.890 | 0.943 | 0.911 |
| recall@10 lenient | 0.635 | 0.652 | 0.652 | 0.958 | 0.962 |
| nDCG@10 | 0.743 | 0.763 | 0.761 | 0.910 | 0.890 |
| empty result | 3/41 | 4/41 | 4/41 | 0/41 | 0/41 |

Paired, on 41 questions:

- **A0 to A1u:** one question gains a hit at 10; MRR +0.022 [0.000, 0.067].
  Tokenizing helps slightly and never hurts here.
- **A1u to A1** (bm25 order instead of served order): no change in hits;
  MRR -0.012 [-0.037, 0.000].
- **A1 to B:** 4 questions gain a hit at 10 and none lose one (McNemar
  p = 0.125); nDCG@10 +0.149 [0.082, 0.228]. B's advantage is in ranking
  more of the relevant set into the top 10, not in finding the first hit.
- **B to C:** no question changes its hit at 10; MRR -0.033 [-0.089, 0.016],
  nDCG@10 -0.020 [-0.058, 0.015]. Expansion does not help on this set and
  leans slightly negative; the interval includes zero.

The unpooled run gives the same ordering; its numbers are in its report.

## 4. Why A0 does so well here

A0 reaches MRR 0.880, against 0.179 on the long set. Part of that is the
construction: every query takes its words from the anchor story's title, and
A0 is a substring match on titles and summaries. A query built from a title
finds that title. The set therefore flatters exact matching, and the gap
between A0 and B is likely smaller here than it would be on queries written
without a target story in view. Owner-written queries remain the test for
that.

A0 returned nothing on 001 (`CMS work requirements delay`), 007
(`SCAN lawsuit`) and 036 (`GE HealthCare orders`): each has a query word the
relevant title does not contain in that form.

## 5. Where C differs from B

Seven questions differ:

- **Helped:** 043 `RHTP funds states` (lenient recall@10 0.333 to 1.0, from
  "Rural Health Transformation Program") and 022 `OMB Review Choice
  Demonstration` (MRR 0.5 to 1.0).
- **Hurt:** 011 `CY 2027 physician fee schedule` (MRR 1.0 to 0.333), 002
  `Optum AI claims` and 018 `FDA CMS AI states` (1.0 to 0.5), 013 `Centene
  CHOICE` (0.5 to 0.333), and 020 `FY 2027 hospice wage index` (lenient
  recall@10 1.0 to 0.5).

The losses come from expansions that are correct but too general (CY to
"Calendar Year", FY to "Fiscal Year", CMS to its full name, which appear in
hundreds of stories) and from glossary senses that are wrong for this corpus:
AI expands to "Audit Intermediary", MA to "Major Action", AHA to "American
Heart Association". The table was built from public sources with nothing
curated, by design (protocol §4a); this is the cost of that choice.

## 6. What this suggests, none of it taken

1. **Expansion as built is not worth shipping.** If it is revisited, the two
   obvious changes are dropping expansions whose phrase is very common in the
   corpus and dropping glossary senses that never occur in it. Both would
   need a fresh condition and a fresh pool, not an edit to C.
2. **B remains the strongest condition** on both question sets. The
   production question (doc 02 §6 item 4) is unchanged.
3. **Owner-written short queries** are still the missing test of how much of
   A0's strength here is construction.
4. **The pool grades are unreviewed.** If the owner revisits them, the
   revision is a new dated pool file and a new run.

## Reproducing

```bash
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --questions evals/news/questions-short.yaml
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --questions evals/news/questions-short.yaml \
    --pool evals/news/pool-2026-12-20-short.yaml
```

`tests/research/test_news_pool.py::test_committed_short_runs_reproduce`
re-runs both and checks every number against the committed results.
