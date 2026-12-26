# News track: held-out acronym set and pattern queries

Runs:
- `experiments/news/2026-12-24-heldout-frozen/` and `-heldout-pooled/`, on `evals/news/questions-heldout.yaml`.
- `experiments/news/2026-12-24-pattern-frozen/` and `-pattern-pooled/`, on `evals/news/questions-pattern.yaml`.

Both use snapshot `fc5139d1c335`. This document reports the pooled runs.

## Why these sets exist

Conditions D and E (doc 04) were chosen after seeing C's per-question failures
on the development and short sets, so their scores there are optimistic. The
held-out set was written after D and E were fixed. No condition was run on it
before it was frozen, and every condition was scored on it once.

The owner also asked for two ways of looking at event types:
- **Grouping:** each held-out question is tagged with an event pattern and one of four families.
- **Pattern queries:** a second set of broad queries, such as "lawsuit against CMS", where every story of that kind is relevant.

## How the sets were made

**Held-out (37 scored, 3 rejected).** The selection rule was fixed before any
drafting:
- **Acronyms.** All acronyms in exactly 2 snapshot titles, minus 7 tokens that are not abbreviations or have no single event. That gives 16. Every 3+ title acronym was already in the short set.
- **Second anchors.** The set was filled to 40 with a second anchor for the short set's acronyms, in descending title count.
- **Anchors.** Each anchor is the most recent story with the acronym in its title that no earlier question or pool uses as an answer.
- **Rejected at tier 1.** The owner rejected PA, OMB and VBC.

The owner vetted the queries, the grade-2 stories and the grade-1 stories tier by
tier. Each question carries a `pattern` (15 kinds) and a `pattern_family`, both
assigned from the anchor's event alone. The families are regulation (12),
policy and research (10), market (8), and enforcement and litigation (7).

**Pattern queries (8).** Each has a one-line relevance definition. Relevant
stories came from regex scans, with same-event stories grouped into one unit.
The queries were vetted tier by tier. A query can have up to 26 grade-2 units,
so recall@10 is capped. These are reported with precision@10, nDCG@10 and
recall@50.

**Same-event pooled stories.** A pooled positive that reports an event already in a unit carries `same_event_as` and joins that unit, so the event counts once. Eight pooled stories join units this way: in the pattern pool, two OPPS final-rule reports and one home-health report; in the held-out pool, five (the RAPID pathway notice, the broker ruling, NABIP's suit, the second freeze report and the second CHOICE rebrand report). Found in review before merge.

**Pools.** Every condition's top 10 for both sets, minus stories already
judged, gave 354 stories for the held-out set and 50 for the pattern queries.
The owner vetted the positives tier by tier: 8 grade 2 and 14 grade 1. The
grade-0 stories were not reviewed item by item.

## Held-out results (37 questions)

| Metric | A0 | B | C | D | E |
|---|---|---|---|---|---|
| MRR strict | 0.892 | 0.920 | 0.920 | 0.920 | 0.920 |
| nDCG@10 | 0.831 | 0.947 | 0.943 | 0.945 | 0.942 |
| recall@10 lenient | 0.771 | 0.973 | 0.959 | 0.973 | 0.959 |

The paired nDCG@10 differences, with 95% CIs, are near zero and, if anything,
slightly negative:
- B -> C: -0.004 [-0.012, 0.002]
- B -> D: -0.001 [-0.004, 0.001]
- B -> E: -0.004 [-0.012, 0.000]

MRR strict is identical for B through E on every question.

A0 -> B is the one clear step: nDCG@10 +0.116 [0.048, 0.198].

Six questions change nDCG@10 across B to E, and the changes cancel:
- **Helped:** ACA (019) rises from 0.86 to 0.88 under every expansion condition; CMS moratoria (017) rises to 0.95 under C only.
- **Mixed:** VA (015) drops to 0.76 under C and E but holds at 0.88 under D.
- **Hurt slightly:** CHIP (033), LTCH (036, under C only) and IBX (040).

By family, MRR strict and nDCG@10 for B and E:

| Family (n) | B | E |
|---|---|---|
| enforcement and litigation (7) | 0.929 / 0.966 | 0.929 / 0.967 |
| market (8) | 0.875 / 0.938 | 0.875 / 0.921 |
| policy and research (10) | 0.905 / 0.900 | 0.905 / 0.900 |
| regulation (12) | 0.958 / 0.980 | 0.958 / 0.977 |

The family groups hold 7 to 12 questions, so these are descriptive only.
Expansion is flat on regulation, enforcement and policy questions and slightly
negative on market questions, which name payers and providers. A0 is weakest
on enforcement and litigation, with MRR 0.714.

**Reading.** On questions that played no part in designing them, D and E are
indistinguishable from B. The gains seen on the short set (doc 04) do not
carry over, which fits the warning that those gains were optimistic. B remains
the condition to beat.

## Pattern query results (8 queries)

| Metric | A0 | B | C | D | E |
|---|---|---|---|---|---|
| precision@10 lenient | 0.263 | 0.450 | 0.463 | 0.463 | 0.463 |
| nDCG@10 | 0.341 | 0.475 | 0.503 | 0.504 | 0.504 |
| recall@50 lenient | 0.228 | 0.658 | 0.683 | 0.679 | 0.679 |

The changes from B are small. B -> E nDCG@10 is +0.029 [0.000, 0.077] on 8
queries, almost all of it from "PBM reform". There, expanding PBM lifts
recall@50 from 0.75 to 0.92.

Per query, recall@50 lenient for B:

| Query | Recall@50 (B) | What limits it |
|---|---|---|
| prior authorization changes | 0.97 | The class shares a distinctive phrase, so lexical search does well. |
| Star Ratings lawsuit | 0.96 | Same: the class shares a distinctive phrase. |
| CY 2027 final rule | 1.00 | Same, though precision@10 is only 0.4. |
| insurer hospital contract dispute | 0.56 | Disputes are described in varied words. |
| Medicare Advantage plan exits 2027 | 0.50 | Same: varied wording. |
| Medicare Advantage upcoding enforcement | 0.29 | Settlement stories rarely say "upcoding". |
| lawsuit against CMS | 0.24 | Most suits name HHS or "Department of Health and Human Services", not CMS. |

For "CY 2027 final rule", the low precision@10 comes from proposed rules and FY
rules ranking high.

**Reading.** Pattern queries are where lexical retrieval falls short, and
acronym expansion does not close the gap. The failures are vocabulary
mismatches between a category name and how stories describe its instances: a
defendant named as HHS rather than CMS, a settlement described without the
word "upcoding". This is the case the protocol reserves for retrieval beyond
lexical matching, and these 8 queries are a fixed test for it.

## Limits

- 37 and 8 questions are small, and the per-family and per-pattern groups smaller still.
- The candidate scans for relevant stories were regex-based. Pooling covers what the seven lexical conditions retrieve, not what a semantic retriever would. A semantic condition would need its own pool before its scores mean anything.
- The pattern sets overlap. The Star Ratings units are also units for "lawsuit against CMS".
- The held-out set reuses 23 acronyms from the short set with new events. Only the events are unseen.

## Reproduce

```bash
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --questions evals/news/questions-heldout.yaml \
    --pool evals/news/pool-2026-12-24-heldout.yaml
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --questions evals/news/questions-pattern.yaml \
    --pool evals/news/pool-2026-12-24-pattern.yaml
```

`tests/research/test_news_pool.py::test_committed_short_runs_reproduce`
re-scores all four committed runs.
