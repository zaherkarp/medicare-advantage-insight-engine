# News track: lexical results (pooled judgments)

Run 2026-12-22T21:08:48+00:00 at commit `2d2d2f49918b`; snapshot `fc5139d1c335`, questions `evals/news/questions-short.yaml` `368f93de88b9` (41 scored).

Judgments: the frozen set plus pool `evals/news/pool-2026-12-20-short.yaml` (content `c4e225639be9`, depth 10), which adds 21 units.

Qualification: the grades in `evals/news/pool-2026-12-20-short.yaml` were accepted as drafted, not reviewed item by item by the owner. Results that depend on them are provisional.

Judgments: the frozen set plus pool `evals/news/pool-2026-12-22-short-d.yaml` (content `c6eeeceaff17`, depth 10), which adds 0 units.

## Aggregates (answerable questions)

| Metric | A0 | A1u | A1 | B | C | D |
|---|---|---|---|---|---|---|
| recall@1_strict | 0.854 | 0.878 | 0.854 | 0.862 | 0.813 | 0.837 |
| recall@5_strict | 0.854 | 0.878 | 0.878 | 0.931 | 0.931 | 0.931 |
| recall@10_strict | 0.854 | 0.878 | 0.878 | 0.988 | 0.976 | 0.988 |
| recall@20_strict | 0.878 | 0.878 | 0.878 | 1.000 | 1.000 | 1.000 |
| recall@1_lenient | 0.582 | 0.606 | 0.606 | 0.611 | 0.574 | 0.599 |
| recall@5_lenient | 0.621 | 0.645 | 0.649 | 0.860 | 0.834 | 0.834 |
| recall@10_lenient | 0.635 | 0.652 | 0.652 | 0.958 | 0.962 | 0.975 |
| recall@20_lenient | 0.659 | 0.652 | 0.652 | 0.987 | 0.995 | 0.995 |
| mrr_strict | 0.880 | 0.902 | 0.890 | 0.943 | 0.911 | 0.923 |
| mrr_lenient | 0.880 | 0.902 | 0.902 | 0.956 | 0.932 | 0.944 |
| ndcg@10 | 0.743 | 0.763 | 0.761 | 0.910 | 0.890 | 0.903 |
| empty result on answerable | 3/41 | 4/41 | 4/41 | 0/41 | 0/41 | 0/41 |
| abstained on unanswerable | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |

## Paired comparisons

| Step | hit@10 lenient (only first / only second / exact McNemar p) | MRR strict diff [95% CI] | nDCG@10 diff [95% CI] |
|---|---|---|---|
| A0->A1u | 0 / 1 / p=1.000 | 0.022 [0.000, 0.067] | 0.021 [-0.012, 0.073] |
| A1u->A1 | 0 / 0 / p=1.000 | -0.012 [-0.037, 0.000] | -0.003 [-0.010, 0.002] |
| A1->B | 0 / 4 / p=0.125 | 0.053 [-0.012, 0.134] | 0.149 [0.082, 0.228] |
| A0->B | 0 / 5 / p=0.062 | 0.063 [-0.020, 0.160] | 0.167 [0.087, 0.259] |
| B->C | 0 / 0 / p=1.000 | -0.033 [-0.089, 0.016] | -0.020 [-0.058, 0.015] |
| B->D | 0 / 0 / p=1.000 | -0.020 [-0.069, 0.024] | -0.007 [-0.037, 0.024] |
| C->D | 0 / 0 / p=1.000 | 0.012 [0.000, 0.037] | 0.014 [0.000, 0.037] |

## Recall@10 (lenient) by question type

| Type (n) | A0 | A1u | A1 | B | C | D |
|---|---|---|---|---|---|---|
| acronym_short (41) | 0.635 | 0.652 | 0.652 | 0.958 | 0.962 | 0.975 |

## B abstention

Best separating bm25 threshold -5.844, accuracy 1.000. threshold fitted on the evaluation questions themselves; optimistic.

## Per question (strict MRR / lenient recall@10 / returned)

| Question | Type | A0 | A1u | A1 | B | C | D |
|---|---|---|---|---|---|---|---|
| news-short-001 `CMS work requirements delay` | acronym_short | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 516 | 1.000 / 1.000 / 527 | 1.000 / 1.000 / 516 |
| news-short-002 `Optum AI claims` | acronym_short | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 190 | 0.500 / 1.000 / 306 | 0.500 / 1.000 / 306 |
| news-short-003 `Aetna ACA exit` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 139 | 1.000 / 1.000 / 171 | 1.000 / 1.000 / 171 |
| news-short-004 `BCBS Massachusetts Q3` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 75 | 1.000 / 1.000 / 133 | 1.000 / 1.000 / 133 |
| news-short-005 `CVS GLP-1 net price` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 614 | 1.000 / 1.000 / 614 | 1.000 / 1.000 / 614 |
| news-short-006 `MA provider directories rule` | acronym_short | 1.000 / 0.500 / 4 | 1.000 / 0.500 / 4 | 1.000 / 0.500 / 4 | 1.000 / 1.000 / 725 | 1.000 / 1.000 / 863 | 1.000 / 1.000 / 863 |
| news-short-007 `SCAN lawsuit` | acronym_short | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.500 / 0.500 / 105 | 0.500 / 0.500 / 105 | 0.500 / 0.500 / 105 |
| news-short-008 `GLP-1 coverage ACHP` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 581 | 1.000 / 1.000 / 581 | 1.000 / 1.000 / 581 |
| news-short-009 `Mount Carmel HHS` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 57 | 1.000 / 1.000 / 88 | 1.000 / 1.000 / 87 |
| news-short-010 `AHA Jefferson Aetna` | acronym_short | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 76 | 1.000 / 1.000 / 96 | 1.000 / 1.000 / 96 |
| news-short-011 `CY 2027 physician fee schedule` | acronym_short | 1.000 / 1.000 / 9 | 1.000 / 0.714 / 7 | 1.000 / 0.714 / 7 | 1.000 / 0.857 / 245 | 0.333 / 0.857 / 246 | 0.333 / 0.857 / 246 |
| news-short-012 `ACHP risk adjustment` | acronym_short | 1.000 / 0.667 / 2 | 1.000 / 0.667 / 2 | 1.000 / 0.667 / 2 | 1.000 / 1.000 / 70 | 1.000 / 1.000 / 70 | 1.000 / 1.000 / 70 |
| news-short-013 `Centene CHOICE` | acronym_short | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 0.500 / 1.000 / 2 | 0.500 / 1.000 / 76 | 0.333 / 1.000 / 76 | 0.333 / 1.000 / 76 |
| news-short-014 `OIG UnitedHealthcare Texas` | acronym_short | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 1.000 / 104 | 1.000 / 1.000 / 191 | 1.000 / 1.000 / 190 |
| news-short-015 `HCA insurer lawsuits` | acronym_short | 0.000 / 0.000 / 2 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 1.000 / 199 | 1.000 / 1.000 / 199 | 1.000 / 1.000 / 199 |
| news-short-016 `ACCESS model expansion` | acronym_short | 1.000 / 0.500 / 2 | 1.000 / 0.500 / 2 | 1.000 / 0.500 / 2 | 1.000 / 1.000 / 140 | 1.000 / 1.000 / 140 | 1.000 / 1.000 / 140 |
| news-short-017 `Molina Florida CHIP` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 52 | 1.000 / 1.000 / 55 | 1.000 / 1.000 / 55 |
| news-short-018 `FDA CMS AI states` | acronym_short | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 2 | 1.000 / 1.000 / 529 | 0.500 / 1.000 / 540 | 1.000 / 1.000 / 529 |
| news-short-019 `FTC Hims` | acronym_short | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 7 | 1.000 / 1.000 / 8 | 1.000 / 1.000 / 7 |
| news-short-020 `FY 2027 hospice wage index` | acronym_short | 1.000 / 0.500 / 3 | 1.000 / 0.500 / 3 | 1.000 / 0.500 / 3 | 1.000 / 1.000 / 198 | 1.000 / 0.500 / 204 | 1.000 / 1.000 / 198 |
| news-short-021 `KFF drug plans counties` | acronym_short | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 335 | 1.000 / 1.000 / 335 | 1.000 / 1.000 / 335 |
| news-short-022 `OMB Review Choice Demonstration` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 0.500 / 1.000 / 65 | 1.000 / 1.000 / 66 | 1.000 / 1.000 / 66 |
| news-short-023 `US News Medicare Advantage` | acronym_short | 0.091 / 0.000 / 35 | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 3 | 1.000 / 1.000 / 729 | 1.000 / 1.000 / 729 | 1.000 / 1.000 / 729 |
| news-short-024 `IBX Jefferson contract` | acronym_short | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 |
| news-short-026 `RCM staffing AI` | acronym_short | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 112 | 1.000 / 1.000 / 112 | 1.000 / 1.000 / 112 |
| news-short-027 `ACO Shared Savings proposals` | acronym_short | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 |
| news-short-028 `AMA provider directory standard` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 170 | 1.000 / 1.000 / 172 | 1.000 / 1.000 / 170 |
| news-short-029 `UnitedHealthcare ASC study` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 102 | 1.000 / 1.000 / 193 | 1.000 / 1.000 / 193 |
| news-short-030 `CCF provider tax comments` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 192 | 1.000 / 1.000 / 192 | 1.000 / 1.000 / 192 |
| news-short-031 `DME enrollment final rule` | acronym_short | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 0.250 / 1 | 1.000 / 1.000 / 237 | 1.000 / 1.000 / 240 | 1.000 / 1.000 / 240 |
| news-short-032 `DOJ upcoding crackdown` | acronym_short | 1.000 / 0.200 / 1 | 1.000 / 0.200 / 1 | 1.000 / 0.200 / 1 | 1.000 / 0.600 / 24 | 1.000 / 0.600 / 26 | 1.000 / 0.600 / 24 |
| news-short-033 `IRS UnitedHealth probe` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 158 | 1.000 / 1.000 / 172 | 1.000 / 1.000 / 172 |
| news-short-034 `NCQA ratings ACHP` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 71 | 1.000 / 1.000 / 71 | 1.000 / 1.000 / 71 |
| news-short-035 `rural EMS Missouri` | acronym_short | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 1.000 / 53 | 1.000 / 1.000 / 53 | 1.000 / 1.000 / 53 |
| news-short-036 `GE HealthCare orders` | acronym_short | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.167 / 1.000 / 312 | 0.167 / 1.000 / 312 | 0.167 / 1.000 / 312 |
| news-short-037 `HCSC Medicare Advantage footprint` | acronym_short | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 0.333 / 1 | 1.000 / 1.000 / 615 | 1.000 / 1.000 / 615 | 1.000 / 1.000 / 615 |
| news-short-038 `ICHRA CHOICE rebrand` | acronym_short | 1.000 / 0.500 / 2 | 1.000 / 0.500 / 2 | 1.000 / 0.500 / 2 | 1.000 / 1.000 / 27 | 1.000 / 1.000 / 27 | 1.000 / 1.000 / 27 |
| news-short-039 `IDR payer costs` | acronym_short | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 0.500 / 1 | 1.000 / 1.000 / 144 | 1.000 / 1.000 / 144 | 1.000 / 1.000 / 144 |
| news-short-040 `IRF team meeting enforcement` | acronym_short | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 1 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 | 1.000 / 1.000 / 59 |
| news-short-041 `2027 OPPS proposed rule` | acronym_short | 1.000 / 0.250 / 2 | 1.000 / 0.250 / 2 | 1.000 / 0.250 / 2 | 1.000 / 1.000 / 308 | 1.000 / 1.000 / 308 | 1.000 / 1.000 / 308 |
| news-short-043 `RHTP funds states` | acronym_short | 1.000 / 0.333 / 2 | 1.000 / 0.333 / 2 | 1.000 / 0.333 / 2 | 1.000 / 0.333 / 99 | 1.000 / 1.000 / 100 | 1.000 / 1.000 / 100 |
