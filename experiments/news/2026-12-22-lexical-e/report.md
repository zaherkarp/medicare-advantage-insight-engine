# News track: lexical results (pooled judgments)

Run 2026-12-22T21:14:27+00:00 at commit `ef08197fb529`; snapshot `fc5139d1c335`, questions `evals/news/questions.yaml` `1ac15119811b` (31 scored).

Judgments: the frozen set plus pool `evals/news/pool-2026-11-29.yaml` (content `73a78643fd8f`, depth 10), which adds 23 units.

Judgments: the frozen set plus pool `evals/news/pool-2026-11-30-c.yaml` (content `e10c62b4031e`, depth 10), which adds 1 units.

## Aggregates (answerable questions)

| Metric | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|
| recall@1_strict | 0.125 | 0.125 | 0.125 | 0.571 | 0.571 | 0.571 | 0.571 |
| recall@5_strict | 0.125 | 0.125 | 0.125 | 0.671 | 0.671 | 0.671 | 0.671 |
| recall@10_strict | 0.125 | 0.125 | 0.125 | 0.692 | 0.692 | 0.692 | 0.692 |
| recall@20_strict | 0.125 | 0.125 | 0.125 | 0.751 | 0.769 | 0.769 | 0.751 |
| recall@1_lenient | 0.074 | 0.074 | 0.074 | 0.312 | 0.312 | 0.312 | 0.312 |
| recall@5_lenient | 0.074 | 0.074 | 0.074 | 0.520 | 0.520 | 0.520 | 0.520 |
| recall@10_lenient | 0.074 | 0.074 | 0.074 | 0.650 | 0.653 | 0.650 | 0.650 |
| recall@20_lenient | 0.074 | 0.074 | 0.074 | 0.722 | 0.737 | 0.734 | 0.722 |
| mrr_strict | 0.179 | 0.179 | 0.179 | 0.826 | 0.826 | 0.826 | 0.826 |
| mrr_lenient | 0.179 | 0.179 | 0.179 | 0.853 | 0.853 | 0.853 | 0.853 |
| ndcg@10 | 0.106 | 0.106 | 0.106 | 0.678 | 0.678 | 0.677 | 0.678 |
| empty result on answerable | 23/28 | 23/28 | 23/28 | 0/28 | 0/28 | 0/28 | 0/28 |
| abstained on unanswerable | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 |

## Paired comparisons

| Step | hit@10 lenient (only first / only second / exact McNemar p) | MRR strict diff [95% CI] | nDCG@10 diff [95% CI] |
|---|---|---|---|
| A0->A1u | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| A1u->A1 | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| A1->B | 0 / 20 / p=0.000 | 0.648 [0.483, 0.807] | 0.572 [0.446, 0.691] |
| A0->B | 0 / 20 / p=0.000 | 0.648 [0.483, 0.807] | 0.572 [0.446, 0.691] |
| B->C | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [-0.004, 0.004] |
| B->D | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | -0.001 [-0.004, 0.000] |
| C->D | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | -0.001 [-0.004, 0.000] |
| B->E | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| D->E | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.001 [0.000, 0.004] |

## Recall@10 (lenient) by question type

| Type (n) | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|
| acronym (6) | 0.097 | 0.097 | 0.097 | 0.417 | 0.417 | 0.417 | 0.417 |
| conflicting_sources (2) | 0.000 | 0.000 | 0.000 | 0.583 | 0.583 | 0.583 | 0.583 |
| distractor_rich (1) | 0.000 | 0.000 | 0.000 | 0.600 | 0.600 | 0.600 | 0.600 |
| entity_ambiguity (4) | 0.250 | 0.250 | 0.250 | 0.692 | 0.692 | 0.692 | 0.692 |
| exact_numeric (2) | 0.000 | 0.000 | 0.000 | 0.900 | 0.900 | 0.900 | 0.900 |
| multi_story (2) | 0.071 | 0.071 | 0.071 | 0.401 | 0.440 | 0.401 | 0.401 |
| natural_language (3) | 0.000 | 0.000 | 0.000 | 0.833 | 0.833 | 0.833 | 0.833 |
| negation (3) | 0.000 | 0.000 | 0.000 | 0.889 | 0.889 | 0.889 | 0.889 |
| terminology_drift (5) | 0.067 | 0.067 | 0.067 | 0.678 | 0.678 | 0.678 | 0.678 |

## B abstention

Best separating bm25 threshold -10.992, accuracy 0.935. threshold fitted on the evaluation questions themselves; optimistic.

## Per question (strict MRR / lenient recall@10 / returned)

| Question | Type | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|---|
| news-dev-001 `SCAN Health Plan star ratings lawsuit` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.600 / 929 | 1.000 / 0.600 / 929 | 1.000 / 0.600 / 929 | 1.000 / 0.600 / 929 |
| news-dev-002 `Humana quarterly dividend` | entity_ambiguity | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 63 | 1.000 / 1.000 / 63 | 1.000 / 1.000 / 63 | 1.000 / 1.000 / 63 |
| news-dev-003 `Anthem Medicare Advantage risk adjustment False Claims Act case` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.500 / 779 | 1.000 / 0.500 / 817 | 1.000 / 0.500 / 817 | 1.000 / 0.500 / 779 |
| news-dev-004 `CVS lawsuit over Medicare Advantage star ratings` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.667 / 821 | 1.000 / 0.667 / 821 | 1.000 / 0.667 / 821 | 1.000 / 0.667 / 821 |
| news-dev-005 `IDR entities denied recertification` | acronym | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 43 | 1.000 / 1.000 / 43 | 1.000 / 1.000 / 43 | 1.000 / 1.000 / 43 |
| news-dev-006 `RPM third-party vendor payment delay` | acronym | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 0.750 / 198 | 1.000 / 0.750 / 198 | 1.000 / 0.750 / 198 | 1.000 / 0.750 / 198 |
| news-dev-007 `QBP spending 2026` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.026 / 0.000 / 188 | 0.026 / 0.000 / 188 | 0.026 / 0.000 / 188 | 0.026 / 0.000 / 188 |
| news-dev-008 `special needs plan footprint changes for 2027` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.750 / 1034 | 1.000 / 0.750 / 1034 | 1.000 / 0.750 / 1034 | 1.000 / 0.750 / 1034 |
| news-dev-009 `what did CMS rename ICHRA to` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1187 | 1.000 / 1.000 / 1190 | 1.000 / 1.000 / 1187 | 1.000 / 1.000 / 1187 |
| news-dev-010 `BCBSMA quarterly financial results` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.015 / 0.000 / 67 | 0.015 / 0.000 / 67 | 0.015 / 0.000 / 67 | 0.015 / 0.000 / 67 |
| news-dev-011 `IBX Medicare Advantage coding settlement` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.091 / 0.000 / 634 | 0.091 / 0.000 / 634 | 0.091 / 0.000 / 634 | 0.091 / 0.000 / 634 |
| news-dev-012 `Medicare coverage of weight-loss drugs` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.250 / 0.125 / 1176 | 0.250 / 0.125 / 1176 | 0.250 / 0.125 / 1176 | 0.250 / 0.125 / 1176 |
| news-dev-013 `inaccurate provider directories in Medicare Advantage` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.600 / 1316 | 1.000 / 0.600 / 1316 | 1.000 / 0.600 / 1316 | 1.000 / 0.600 / 1316 |
| news-dev-014 `Humana sells stake in its senior primary care clinics` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1289 | 1.000 / 1.000 / 1289 | 1.000 / 1.000 / 1289 | 1.000 / 1.000 / 1289 |
| news-dev-015 `Medicare Improvement Fund premium rebate` | terminology_drift | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.667 / 675 | 1.000 / 0.667 / 675 | 1.000 / 0.667 / 675 | 1.000 / 0.667 / 675 |
| news-dev-017 `which insurers gained or lost in the 2027 star ratings` | distractor_rich | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.250 / 0.600 / 1389 | 0.250 / 0.600 / 1389 | 0.250 / 0.600 / 1389 | 0.250 / 0.600 / 1389 |
| news-dev-018 `Medicare Advantage upcoding settlements` | multi_story | 1.000 / 0.143 / 1 | 1.000 / 0.143 / 1 | 1.000 / 0.143 / 1 | 1.000 / 0.571 / 614 | 1.000 / 0.571 / 614 | 1.000 / 0.571 / 614 | 1.000 / 0.571 / 614 |
| news-dev-019 `which insurers have sued CMS over their 2027 star ratings` | multi_story | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.231 / 863 | 1.000 / 0.308 / 868 | 1.000 / 0.231 / 863 | 1.000 / 0.231 / 863 |
| news-dev-020 `which big insurers are pulling back from Medicare Advantage for 2027 and cutting plans` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.500 / 0.500 / 1373 | 0.500 / 0.500 / 1373 | 0.500 / 0.500 / 1373 | 0.500 / 0.500 / 1373 |
| news-dev-021 `how much will standalone Part D premiums change in 2027` | conflicting_sources | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.833 / 1382 | 1.000 / 0.833 / 1382 | 1.000 / 0.833 / 1382 | 1.000 / 0.833 / 1382 |
| news-dev-022 `what share of Medicare beneficiaries are enrolled in Medicare Advantage` | conflicting_sources | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.333 / 1395 | 1.000 / 0.333 / 1395 | 1.000 / 0.333 / 1395 | 1.000 / 0.333 / 1395 |
| news-dev-023 `Medicare Advantage enrollment share projected for 2036` | exact_numeric | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 |
| news-dev-024 `how many Medicare beneficiaries will have their plans terminated at the end of 2026` | exact_numeric | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.800 / 1405 | 1.000 / 0.800 / 1405 | 1.000 / 0.800 / 1405 | 1.000 / 0.800 / 1405 |
| news-dev-025 `why is Providence Health Plan shutting down` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 | 1.000 / 1.000 / 1055 |
| news-dev-026 `did the court let Aetna force Jefferson Health into arbitration over its level of severity policy` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1391 | 1.000 / 1.000 / 1391 | 1.000 / 1.000 / 1391 | 1.000 / 1.000 / 1391 |
| news-dev-027 `did UnitedHealth's independent audit look at how it denies claims` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.667 / 1401 | 1.000 / 0.667 / 1401 | 1.000 / 0.667 / 1401 | 1.000 / 0.667 / 1401 |
| news-dev-028 `Clover Health star ratings court win appealed` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 790 | 1.000 / 1.000 / 790 | 1.000 / 1.000 / 790 | 1.000 / 1.000 / 790 |
| news-dev-029 `what does the end of the Part D premium stabilization demonstration mean for Medicare Advantage` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1424 | 1.000 / 1.000 / 1424 | 1.000 / 1.000 / 1424 | 1.000 / 1.000 / 1424 |
| news-dev-030 `2028 Medicare Advantage advance notice payment increase` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 712 | returned 712 | returned 712 | returned 712 |
| news-dev-031 `Kaiser Permanente lawsuit over 2027 star ratings` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 491 | returned 491 | returned 491 | returned 491 |
| news-dev-032 `Humana merger with Cigna` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 506 | returned 506 | returned 506 | returned 506 |
