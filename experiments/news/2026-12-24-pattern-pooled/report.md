# News track: lexical results (pooled judgments)

Run 2026-12-24T04:15:45+00:00 at commit `68c42c268d43`; snapshot `fc5139d1c335`, questions `evals/news/questions-pattern.yaml` `1f3ccd8cca46` (8 scored).

Judgments: the frozen set plus pool `evals/news/pool-2026-12-24-pattern.yaml` (content `6480095cfdc7`, depth 10), which adds 10 units.

## Aggregates (answerable questions)

| Metric | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|
| recall@1_strict | 0.063 | 0.056 | 0.056 | 0.063 | 0.063 | 0.063 | 0.063 |
| recall@5_strict | 0.162 | 0.137 | 0.143 | 0.195 | 0.216 | 0.216 | 0.216 |
| recall@10_strict | 0.219 | 0.161 | 0.161 | 0.297 | 0.360 | 0.360 | 0.360 |
| recall@20_strict | 0.266 | 0.161 | 0.161 | 0.464 | 0.479 | 0.470 | 0.470 |
| recall@1_lenient | 0.042 | 0.042 | 0.042 | 0.055 | 0.055 | 0.055 | 0.055 |
| recall@5_lenient | 0.113 | 0.098 | 0.098 | 0.149 | 0.149 | 0.149 | 0.149 |
| recall@10_lenient | 0.159 | 0.114 | 0.114 | 0.254 | 0.264 | 0.264 | 0.264 |
| recall@20_lenient | 0.200 | 0.114 | 0.114 | 0.420 | 0.408 | 0.399 | 0.399 |
| mrr_strict | 0.688 | 0.625 | 0.625 | 0.708 | 0.705 | 0.708 | 0.708 |
| mrr_lenient | 0.750 | 0.750 | 0.750 | 0.896 | 0.893 | 0.896 | 0.896 |
| ndcg@10 | 0.364 | 0.288 | 0.283 | 0.461 | 0.488 | 0.489 | 0.489 |
| recall@50_strict | 0.266 | 0.161 | 0.161 | 0.681 | 0.711 | 0.702 | 0.702 |
| recall@50_lenient | 0.231 | 0.114 | 0.114 | 0.658 | 0.683 | 0.679 | 0.679 |
| precision@10_lenient | 0.300 | 0.200 | 0.200 | 0.450 | 0.463 | 0.463 | 0.463 |
| empty result on answerable | 2/8 | 2/8 | 2/8 | 0/8 | 0/8 | 0/8 | 0/8 |
| abstained on unanswerable | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |

## Paired comparisons

| Step | hit@10 lenient (only first / only second / exact McNemar p) | MRR strict diff [95% CI] | nDCG@10 diff [95% CI] |
|---|---|---|---|
| A0->A1u | 0 / 0 / p=1.000 | -0.062 [-0.188, 0.000] | -0.076 [-0.178, 0.000] |
| A1u->A1 | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | -0.004 [-0.019, 0.005] |
| A1->B | 0 / 2 / p=0.500 | 0.083 [-0.250, 0.438] | 0.177 [0.007, 0.351] |
| A0->B | 0 / 2 / p=0.500 | 0.021 [-0.333, 0.375] | 0.097 [-0.065, 0.268] |
| B->C | 0 / 0 / p=1.000 | -0.003 [-0.009, 0.000] | 0.027 [-0.002, 0.076] |
| B->D | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.028 [0.000, 0.076] |
| C->D | 0 / 0 / p=1.000 | 0.003 [0.000, 0.009] | 0.001 [0.000, 0.003] |
| B->E | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.028 [0.000, 0.076] |
| D->E | 0 / 0 / p=1.000 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |

## Recall@10 (lenient) by question type

| Type (n) | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|
| pattern (8) | 0.159 | 0.114 | 0.114 | 0.254 | 0.264 | 0.264 | 0.264 |

## B abstention

Best separating bm25 threshold -8.624, accuracy 1.000. threshold fitted on the evaluation questions themselves; optimistic.

## Per question (strict MRR / lenient recall@10 / returned)

| Question | Type | A0 | A1u | A1 | B | C | D | E |
|---|---|---|---|---|---|---|---|---|
| news-pattern-001 `lawsuit against CMS` | pattern | 1.000 / 0.069 / 2 | 1.000 / 0.069 / 2 | 1.000 / 0.069 / 2 | 0.167 / 0.069 / 466 | 0.143 / 0.069 / 479 | 0.167 / 0.069 / 466 | 0.167 / 0.069 / 466 |
| news-pattern-002 `Star Ratings lawsuit` | pattern | 0.500 / 0.217 / 6 | 0.500 / 0.217 / 6 | 0.500 / 0.217 / 6 | 0.500 / 0.217 / 166 | 0.500 / 0.217 / 166 | 0.500 / 0.217 / 166 | 0.500 / 0.217 / 166 |
| news-pattern-003 `insurer hospital contract dispute` | pattern | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.500 / 0.312 / 340 | 0.500 / 0.312 / 340 | 0.500 / 0.312 / 340 | 0.500 / 0.312 / 340 |
| news-pattern-004 `Medicare Advantage upcoding enforcement` | pattern | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 0.000 / 0.000 / 0 | 1.000 / 0.286 / 623 | 1.000 / 0.286 / 623 | 1.000 / 0.286 / 623 | 1.000 / 0.286 / 623 |
| news-pattern-005 `PBM reform` | pattern | 1.000 / 0.167 / 4 | 1.000 / 0.167 / 4 | 1.000 / 0.167 / 4 | 1.000 / 0.333 / 42 | 1.000 / 0.417 / 44 | 1.000 / 0.417 / 44 | 1.000 / 0.417 / 44 |
| news-pattern-006 `Medicare Advantage plan exits 2027` | pattern | 1.000 / 0.062 / 1 | 1.000 / 0.062 / 1 | 1.000 / 0.062 / 1 | 1.000 / 0.188 / 812 | 1.000 / 0.188 / 812 | 1.000 / 0.188 / 812 | 1.000 / 0.188 / 812 |
| news-pattern-007 `prior authorization changes` | pattern | 1.000 / 0.258 / 20 | 0.500 / 0.065 / 2 | 0.500 / 0.065 / 2 | 0.500 / 0.290 / 134 | 0.500 / 0.290 / 134 | 0.500 / 0.290 / 134 | 0.500 / 0.290 / 134 |
| news-pattern-008 `CY 2027 final rule` | pattern | 1.000 / 0.500 / 31 | 1.000 / 0.333 / 9 | 1.000 / 0.333 / 9 | 1.000 / 0.333 / 302 | 1.000 / 0.333 / 303 | 1.000 / 0.333 / 303 | 1.000 / 0.333 / 303 |
