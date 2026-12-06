# 02. News track: first lexical results

Run `experiments/news/2026-11-29-lexical/` (`results.json`, `report.md`), at
commit `f701c14`, over snapshot `fc5139d1` and the frozen question set
`1ac15119` (31 scored: 28 answerable, 3 unanswerable). Conditions are as in
`01-news-track-protocol.md` §4. Development data only: nothing here is a
held-out result, and n = 28 answerable questions throughout.

§1 to §4 report the run against the frozen judgments and are kept as they
were. §5 re-scores the same rankings with the pooled judgments added, run
`experiments/news/2026-11-30-lexical-pooled/`. Where the two disagree on an
absolute number, §5 is the better estimate.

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

## 5. Pooled re-score

Run `experiments/news/2026-11-30-lexical-pooled/` at commit `8aeadf3`,
scoring the same rankings as §1 against the frozen judgments plus the
pooled ones in `evals/news/pool-2026-11-29.yaml` (content `73a78643`). The
pool is the top 10 of every condition for every scored question, judged
blind to condition, vetted by the owner, and frozen before any metric was
computed on it. It added 23 units (20 at grade 1, 3 at grade 2). Rankings
are unchanged; only the judgments differ.

| Answerable questions (n = 28) | A0, A1u, A1 frozen | A0, A1u, A1 pooled | B frozen | B pooled |
|---|---|---|---|---|
| MRR, strict | 0.143 | 0.179 | 0.796 | 0.826 |
| Recall@10, strict | 0.119 | 0.125 | 0.673 | 0.692 |
| Recall@10, lenient | 0.068 | 0.074 | 0.587 | 0.650 |
| nDCG@10 | 0.095 | 0.106 | 0.639 | 0.678 |

A0, A1u and A1 remain identical to one another. A1 -> B is unchanged in
substance: hit@10 lenient 0 / 20, exact McNemar p < 0.001, MRR strict diff
+0.648 [0.483, 0.807] (was +0.653 [0.489, 0.810]).

**Observation.** The changes are concentrated in four questions.

- **018 (upcoding settlements).** The story §4 flagged was judged grade 2.
  A0's single result and B's first result are now correct, so A0's
  reciprocal rank goes from 0 to 1. This is the whole of A0's MRR gain.
- **017 (who gained or lost in the 2027 ratings).** B had no relevant story
  in its top 10 under the frozen set. With the pool it has six, at ranks 2
  to 8, and its first grade-2 hit moves from rank 13 to rank 4.
- **020 (pulling back from MA).** B's first grade-2 hit moves from rank 3
  to rank 2.
- **004, 008, 021, 024.** Pooled grade-1 stories inside B's top 10 raise
  lenient recall. They do not touch strict metrics.

One movement went the other way: B's nDCG@10 on 023 fell from 1.000 to
0.896. B already had the only frozen unit at rank 1. The pooled grade-1
unit sits at rank 6, while the ideal ranking puts it at rank 2, so it adds
more to the ideal DCG than to B's. A perfect score against one unit is not
perfect against two.

**What is now exact and what is not.** Every story in any condition's top
10 is judged, so any metric that only looks at the top 10 is exact with
respect to these judgments. MRR depends on rank beyond 10 only where the
first strict hit sits deeper. That is three questions for B (007 at rank
38, 010 at rank 65, 011 at rank 11) and none for A0, A1u or A1. A story at
rank 11 is the best those three could do, so B's MRR strict lies in
[0.826, 0.831], and A0, A1u and A1 are exactly 0.179. Recall@20 is not
exact, since ranks 11 to 20 are only partly judged. Recall at any depth is
still measured against a pool, so a relevant story no condition put in its
top 10 is missing from every denominator. Such a story would lower recall.

**Inference.** The comparison between conditions holds, and the absolute
numbers moved up modestly, as §4 predicted for the one story it had found.
The largest correction was to B on 017, where the frozen set had missed
the stories B retrieved. The pool did not change any conclusion in §2.

---

## 6. Decisions this run suggests, none taken

1. **Pooled judging (§4)** before any further condition is added, so new
   conditions are not scored against a set that systematically misses
   what they retrieve. Done for these four conditions (§5). A new
   condition will need its own top 10 judged the same way before its
   scores are comparable.
2. **Owner-written short queries**, to test A0 -> A1u and A1u -> A1 where
   they are not vacuous.
3. **Acronym and alias expansion** as the next lexical condition (§3).
   Embeddings only after that, and only for the drift questions. Done as
   condition C (§7): on this question set it is indistinguishable from B.
4. **The production question.** The deployed site search is A0. On these
   queries an OR-ranked BM25 (B) is dramatically better. Shipping that is a
   production change with its own PR and its own owner decision, and it
   should wait at least for the pooled re-score. That re-score is now in
   §5 and does not change the case.

## 7. Condition C: acronym and alias expansion

Run `experiments/news/2026-12-06-lexical-c/`, scored against the frozen set
plus both frozen pools. C is B's query with expansions from a table built only
from public sources (the pinned CMS glossary, the payer groups in `payers.py`,
and "Long Form (ABBR)" definitions found in the corpus), appended as OR'd
phrases (protocol §4a).

C's top 10 for each scored question was judged before scoring:
`evals/news/pool-2026-11-30-c.yaml`, 17 stories that no earlier pool had
seen. The owner accepted 16 drafted zeros and raised one, `afd1f5` for
news-dev-019 (a 2025 opinion in an earlier Alignment star-ratings suit), to
grade 1. The pool was then frozen. It is not blind: every story in it was
returned by C, and the grades were drafted knowing that.

**Result.** C matches B on every aggregate except recall@10 and @20, where it
is marginally higher (lenient recall@10 0.653 against 0.650). MRR strict is
0.826 for both. The paired B to C comparison finds no question where hit@10
changes and an MRR difference of 0.000 [0.000, 0.000].

**Where the difference comes from.** One question. On news-dev-019 lenient
recall@10 goes from 0.231 to 0.308, entirely because C ranks `afd1f5` in its
top 10 and B does not. That is the only unit the C pool added, and it is the
one judgment the owner changed. So the single measured gain for C rests on a
grade given after the story was known to come from C. It is real by the
grading rules but should be read as one story on one question, not as
evidence that expansion helps.

**Why expansion barely matters here.** On the three acronym questions B
fails (007 QBP, 010 BCBSMA, 011 IBX), the public table has no entry, so C's
query is exactly B's. Closing those would need a curated table, which was
ruled out to keep the expansions independent of the gold set. Where
expansions do fire on other questions (CMS on 009, Aetna to CVS Health on
026), they pull in on-topic but non-answering stories below B's existing hits,
which is what the 17 zeros record. They do not displace B's top results.

**What this does not show.** 28 answerable questions, most written as long
natural-language queries, is a set where B already has the words it needs.
Short acronym-only queries are the case expansion is for; they would need the
owner-written short queries (§6 item 2) to test.

## Reproducing

```bash
python -m ma_signal_monitor.research.news.evaluate --out <dir>
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --pool evals/news/pool-2026-11-29.yaml
python -m ma_signal_monitor.research.news.evaluate --out <dir> \
    --pool evals/news/pool-2026-11-29.yaml \
    --pool evals/news/pool-2026-11-30-c.yaml
```

`tests/research/test_news_retrieval.py::test_committed_results_reproduce`
re-runs the frozen evaluation and checks every number against the committed
`results.json`; `test_news_pool.py::test_committed_pooled_results_reproduce`
does the same for the pooled run, and
`test_committed_c_results_reproduce` for the C run. The A0 reproduction was also checked once against the
deployed JavaScript filter, run in Node 22 over the same snapshot. On the
32 question queries plus 8 edge cases it returned the same stories in the
same order: 1,598 hits, no mismatches. CI has no Node, so that check is
not part of the test suite.
