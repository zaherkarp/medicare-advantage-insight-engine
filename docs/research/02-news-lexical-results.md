# 02. News track: first lexical results

Run `experiments/news/2026-11-29-lexical/` (`results.json`, `report.md`), at
commit `f701c14`, over snapshot `fc5139d1` and the frozen question set
`1ac15119` (31 scored: 28 answerable, 3 unanswerable). Conditions are as in
`01-news-track-protocol.md` §4. Development data only: nothing here is a
held-out result, and n = 28 answerable questions throughout.

---

## 1. Headline numbers

| Answerable questions (n = 28) | A0 | A1u | A1 | B |
|---|---|---|---|---|
| MRR, strict | 0.143 | 0.143 | 0.143 | **0.796** |
| Recall@10, strict | 0.119 | 0.119 | 0.119 | **0.673** |
| Recall@10, lenient | 0.068 | 0.068 | 0.068 | **0.587** |
| nDCG@10 | 0.095 | 0.095 | 0.095 | **0.639** |
| Empty result | 23 | 23 | 23 | 0 |

| Unanswerable (n = 3) | A0 | A1u | A1 | B |
|---|---|---|---|---|
| Returned nothing (abstained) | 3 | 3 | 3 | 0 |

Paired, answerable questions only:

| Step | hit@10 lenient: first only / second only | exact McNemar p | MRR strict diff [95% CI] |
|---|---|---|---|
| A0 -> A1u | 0 / 0 | 1.000 | 0.000 |
| A1u -> A1 | 0 / 0 | 1.000 | 0.000 |
| A1 -> B | 0 / 20 | < 0.001 | +0.653 [0.489, 0.810] |

The bootstrap uses 10,000 resamples of the 28 questions, seed 20261129.

---

## 2. What the numbers support

**Observation.** Requiring every query term returns nothing for 23 of 28
answerable questions, under both the deployed substring rule (A0) and the
FTS5 prefix rule (A1u, A1). Those three conditions return the same results
on every question.

**Observation.** Allowing any term (B) finds at least one relevant unit in
the top 10 for 20 questions where all-terms finds none, and never the
reverse.

**Inference.** On this question set the all-terms rule is the dominant
failure, and it hides every other difference. That makes two of the
planned comparisons **vacuous rather than null**:

- A1u -> A1 cannot show what ranking buys when at most one story matches.
- A0 -> A1u (fields, match rule and cleaning) cannot show anything for the
  same reason.

These are untested, not "no difference". Testing them needs queries the
all-terms rule can answer at all, which is mostly short queries.

**Caveat on the query style.** The drafted queries are mostly multi-word,
and several are full questions. That is deliberate (protocol §5,
"natural-language length"), but it favours B. People typing into the site's
search box may well use one or two words, where all-terms matching is far
less punishing. Nothing records real site searches, so this cannot be
measured from logs. Owner-written queries are the remedy, and none are in
this set yet.

**Abstention.** All-terms abstains on all 3 unanswerable questions, but it
does so by returning nothing for almost everything. That is not
discrimination: it also returns nothing on 23 answerable questions.

B never returns an empty list. A bm25 cut-off fitted on these same 31
questions separates only 29 of them (threshold -10.99). It still misses
"Kaiser Permanente lawsuit over 2027 star ratings" (best score -16.8,
stronger than many answerable questions) and wrongly abstains on "QBP
spending 2026". Because the threshold is fitted on the evaluation data,
29/31 is an upper bound, not an estimate.

---

## 3. Where B fails, and why

Lenient recall@10 by question type: acronym 0.38, multi-story 0.33,
distractor-rich 0.00 (n = 1). Every other type is 0.54 to 0.89. The
failures read cleanly:

| Question | What happened | Mechanism |
|---|---|---|
| 007 `QBP spending 2026` | Only relevant story at rank 38 | The acronym never appears in the story, so only "spending" and "2026" match |
| 010 `BCBSMA quarterly financial results` | Relevant at 65 and unretrieved | Same mechanism: "quarterly" pulls in other insurers' dividends and earnings |
| 011 `IBX Medicare Advantage coding settlement` | Relevant at 11 | Same mechanism; generic coding-settlement stories outrank it |
| 012 `Medicare coverage of weight-loss drugs` | Cigna's employer GLP-1 stories at 1 to 3; Medicare's Bridge at 4; other Medicare stories at 40 to 595 | "Weight loss" is absent from the stories, and "coverage" matches employer stories; the query's Medicare context is not enforced |
| 017 `which insurers gained or lost in the 2027 star ratings` | Top 5 are all 2027 star-ratings stories, but not the winners-and-losers ones (ranks 13 to 21) | The query words are shared by the whole topic; nothing lexical marks "gained or lost" |
| 018 `Medicare Advantage upcoding settlements` | Complete Health and Villages Health at ranks 150+ | Those stories say "fraud" and "diagnosis codes", not "upcoding" |

**Hypothesis.** Acronym expansion would fix 007, 010 and 011 at no model
cost. Under protocol §7 that is the lexical step to try first, before
embeddings. Concretely, a small alias table from acronyms to their
expansions (QBP, BCBSMA, IBX, and the payer aliases already kept in
`payers.py`).

**Hypothesis.** 012, 017 and 018 are where a semantic condition has a
stated reason to help: different wording ("weight-loss drugs" against
"GLP-1", "upcoding" against "false diagnosis codes") and topical
near-misses. This is the case protocol §7 says has to be made before
embeddings enter. It is now made on 3 questions, which is thin.

---

## 4. The gold set is incomplete, and this run shows where

**Observation.** On 018, the single story A0 returns and the story B ranks
first is "DOJ steps up crackdown on Medicare Advantage upcoding". It was
never judged, so it scores as a miss. It is plausibly relevant, at least
grade 1.

The same pattern is likely elsewhere. For example, 017's top 5 includes
"CMS: About 71% of MAPD plan enrollees in coverage with four or more stars
for 2027", unjudged and arguably related.

**Inference.** Relevant sets drafted by reading titles miss stories, as the
question PR warned. What that does to each metric differs, and the
direction is only known for one of them:

- **MRR is a lower bound.** Adding a relevant unit can only move the first
  relevant hit earlier or leave it where it is.
- **Recall and nDCG have no guaranteed direction.** A newly judged unit
  inside the top k raises them. One outside the top k enlarges the
  denominator, or the ideal DCG, without adding to the numerator, and so
  lowers them. For example, a method that finds the only judged unit has
  recall@10 of 1.0. If a second relevant unit is found outside its top 10,
  that becomes 0.5.

So these recall and nDCG figures are not conservative estimates, and later
experiments should not treat them as such. Which way they move depends on
whether the missing stories sit inside or outside each method's top k.
That is exactly what pooled judging (below) would measure. The one
unjudged story found so far (018) sits at rank 1 for both A0 and B, which
would raise both.

(Corrected after review: the first version of this section said every
score was a lower bound, which is true of MRR only.)

**Recommendation (owner decision).** Pool the top 10 of every condition
across all questions, which is at most a few hundred stories, and judge
the unjudged ones blind to which condition returned them. Record the
judgments as a dated supplement next to the frozen file rather than
editing it, and re-score. The comparison between conditions this run
reports (B far ahead of all-terms) is very unlikely to reverse: B's
advantage is 20 questions to 0. But the absolute numbers will move.

---

## 5. Decisions this run suggests, none taken

1. **Pooled judging (§4)** before any further condition is added, so new
   conditions are not scored against a set that systematically misses
   what they retrieve.
2. **Owner-written short queries**, to test A0 -> A1u and A1u -> A1 where
   they are not vacuous.
3. **Acronym and alias expansion** as the next lexical condition (§3).
   Embeddings only after that, and only for the drift questions.
4. **The production question.** The deployed site search is A0. On these
   queries an OR-ranked BM25 (B) is dramatically better. Shipping that is a
   production change with its own PR and its own owner decision, and it
   should wait at least for the pooled re-score.

## Reproducing

```bash
python -m ma_signal_monitor.research.news.evaluate --out <dir>
```

`tests/research/test_news_retrieval.py::test_committed_results_reproduce`
re-runs the evaluation and checks every number against the committed
`results.json`. The A0 reproduction was also checked once against the
deployed JavaScript filter, run in Node 22 over the same snapshot. On the
32 question queries plus 8 edge cases it returned the same stories in the
same order: 1,598 hits, no mismatches. CI has no Node, so that check is
not part of the test suite.
