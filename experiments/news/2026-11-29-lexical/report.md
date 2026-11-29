# News track: first lexical results

Run 2026-11-29T20:45:51+00:00 at commit `f701c14273aa`; snapshot `fc5139d1c335`, questions `1ac15119811b` (31 scored).

## Aggregates (answerable questions)

| Metric | A0 | A1u | A1 | B |
|---|---|---|---|---|
| recall@1_strict | 0.119 | 0.119 | 0.119 | 0.565 |
| recall@5_strict | 0.119 | 0.119 | 0.119 | 0.652 |
| recall@10_strict | 0.119 | 0.119 | 0.119 | 0.673 |
| recall@20_strict | 0.119 | 0.119 | 0.119 | 0.739 |
| recall@1_lenient | 0.068 | 0.068 | 0.068 | 0.357 |
| recall@5_lenient | 0.068 | 0.068 | 0.068 | 0.518 |
| recall@10_lenient | 0.068 | 0.068 | 0.068 | 0.587 |
| recall@20_lenient | 0.068 | 0.068 | 0.068 | 0.676 |
| mrr_strict | 0.143 | 0.143 | 0.143 | 0.796 |
| mrr_lenient | 0.143 | 0.143 | 0.143 | 0.820 |
| ndcg@10 | 0.095 | 0.095 | 0.095 | 0.639 |
| empty result on answerable | 23/28 | 23/28 | 23/28 | 0/28 |
| abstained on unanswerable | 3/3 | 3/3 | 3/3 | 0/3 |

## Paired comparisons

| Step | hit@10 lenient (only first / only second / exact McNemar p) | MRR strict diff [95% CI] | nDCG@10 diff [95% CI] |
|---|---|---|---|
| A0->A1u | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| A1u->A1 | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| A1->B | 0 / 20 / p=0.000 | 0.653 [0.489, 0.810] | 0.544 [0.411, 0.672] |
| A0->B | 0 / 20 / p=0.000 | 0.653 [0.489, 0.810] | 0.544 [0.411, 0.672] |

## Recall@10 (lenient) by question type

| Type (n) | A0 | A1u | A1 | B |
|---|---|---|---|---|
| acronym (6) | 0.097 | 0.097 | 0.097 | 0.375 |
| conflicting_sources (2) | 0.000 | 0.000 | 0.000 | 0.542 |
| distractor_rich (1) | 0.000 | 0.000 | 0.000 | 0.000 |
| entity_ambiguity (4) | 0.250 | 0.250 | 0.250 | 0.650 |
| exact_numeric (2) | 0.000 | 0.000 | 0.000 | 0.750 |
| multi_story (2) | 0.000 | 0.000 | 0.000 | 0.325 |
| natural_language (3) | 0.000 | 0.000 | 0.000 | 0.767 |
| negation (3) | 0.000 | 0.000 | 0.000 | 0.889 |
| terminology_drift (5) | 0.067 | 0.067 | 0.067 | 0.678 |

## B abstention

Best separating bm25 threshold -10.992, accuracy 0.935. threshold fitted on the evaluation questions themselves; optimistic.

## Per question (strict MRR / lenient recall@10 / returned)

| Question | Type | A0 | A1u | A1 | B |
|---|---|---|---|---|---|
| news-dev-001 `SCAN Health Plan star ratings lawsuit` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.600 / 929 |
| news-dev-002 `Humana quarterly dividend` | entity_ambiguity | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 63 |
| news-dev-003 `Anthem Medicare Advantage risk adjustment False Claims Act case` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.500 / 779 |
| news-dev-004 `CVS lawsuit over Medicare Advantage star ratings` | entity_ambiguity | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.500 / 821 |
| news-dev-005 `IDR entities denied recertification` | acronym | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 43 |
| news-dev-006 `RPM third-party vendor payment delay` | acronym | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 0.750 / 198 |
| news-dev-007 `QBP spending 2026` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.026 / 0.000 / 188 |
| news-dev-008 `special needs plan footprint changes for 2027` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.500 / 1034 |
| news-dev-009 `what did CMS rename ICHRA to` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1187 |
| news-dev-010 `BCBSMA quarterly financial results` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.015 / 0.000 / 67 |
| news-dev-011 `IBX Medicare Advantage coding settlement` | acronym | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.091 / 0.000 / 634 |
| news-dev-012 `Medicare coverage of weight-loss drugs` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.250 / 0.125 / 1176 |
| news-dev-013 `inaccurate provider directories in Medicare Advantage` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.600 / 1316 |
| news-dev-014 `Humana sells stake in its senior primary care clinics` | terminology_drift | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1289 |
| news-dev-015 `Medicare Improvement Fund premium rebate` | terminology_drift | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.667 / 675 |
| news-dev-017 `which insurers gained or lost in the 2027 star ratings` | distractor_rich | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.077 / 0.000 / 1389 |
| news-dev-018 `Medicare Advantage upcoding settlements` | multi_story | 0.000 / 0.000 / 1 | 0.000 / 0.000 / 1 | 0.000 / 0.000 / 1 | 0.500 / 0.400 / 614 |
| news-dev-019 `which insurers have sued CMS over their 2027 star ratings` | multi_story | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.250 / 863 |
| news-dev-020 `which big insurers are pulling back from Medicare Advantage for 2027 and cutting plans` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.333 / 0.300 / 1373 |
| news-dev-021 `how much will standalone Part D premiums change in 2027` | conflicting_sources | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.750 / 1382 |
| news-dev-022 `what share of Medicare beneficiaries are enrolled in Medicare Advantage` | conflicting_sources | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.333 / 1395 |
| news-dev-023 `Medicare Advantage enrollment share projected for 2036` | exact_numeric | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1055 |
| news-dev-024 `how many Medicare beneficiaries will have their plans terminated at the end of 2026` | exact_numeric | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.500 / 1405 |
| news-dev-025 `why is Providence Health Plan shutting down` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1055 |
| news-dev-026 `did the court let Aetna force Jefferson Health into arbitration over its level of severity policy` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1391 |
| news-dev-027 `did UnitedHealth's independent audit look at how it denies claims` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.667 / 1401 |
| news-dev-028 `Clover Health star ratings court win appealed` | negation | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 790 |
| news-dev-029 `what does the end of the Part D premium stabilization demonstration mean for Medicare Advantage` | natural_language | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 1424 |
| news-dev-030 `2028 Medicare Advantage advance notice payment increase` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 712 |
| news-dev-031 `Kaiser Permanente lawsuit over 2027 star ratings` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 491 |
| news-dev-032 `Humana merger with Cigna` | unanswerable | abstained 0 | abstained 0 | abstained 0 | returned 506 |
