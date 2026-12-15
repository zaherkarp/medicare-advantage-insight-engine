# 03. Supplementary short-query news retrieval evaluation

Proposed 2026-12-15. **Research design only; awaiting owner queries, labels
and approval of decision thresholds.** No production change, new retrieval
result or owner judgment is implied by this document.

## 1. Why this is a separate experiment

Sources: [PR #112](https://github.com/zaherkarp/medicare-advantage-insight-engine/pull/112),
[the December 6 write-up, §§2, 5–7](https://github.com/zaherkarp/medicare-advantage-insight-engine/blob/a345defc3bec03df27d9a02d2b2e51d42bfe89ff/docs/research/02-news-lexical-results.md)
and [the C run report](https://github.com/zaherkarp/medicare-advantage-insight-engine/blob/a345defc3bec03df27d9a02d2b2e51d42bfe89ff/experiments/news/2026-12-06-lexical-c/report.md).
PR #112 is a research branch, not a production release.

The prior development benchmark has 31 scored queries (28 answerable, 3
unanswerable), mostly long. On its two-pool re-score:

| Measure (answerable queries) | A0 | B | C |
|---|---:|---:|---:|
| Strict MRR | 0.179 | 0.826 | 0.826 |
| Lenient recall@10 (pooled) | 0.074 | 0.650 | 0.653 |
| nDCG@10 | 0.106 | 0.678 | 0.678 |
| Empty results | 23/28 | 0/28 | 0/28 |

A0, A1u and A1 were identical because almost nothing matched all terms;
that leaves matching and ranking untested where multiple stories match.
B and C both returned stories on all three unanswerable queries.

C expanded only six of the 31 queries; it could not help the known QBP,
BCBSMA and IBX misses because the public table lacks them. RPM expanded to
an unrelated meaning. B to C changed no hit@10 and had strict MRR
difference 0.000. The small lenient recall@10 improvement came from
one grade-1 prior-year Alignment litigation story (news-dev-019), judged
with C's provenance known. The C pool had 16 accepted drafted zeros and one
owner-edited grade 1. Treat this as a single non-blind observation, not an
adoption signal; the committed report also changes recall@20, where the
pool is incomplete.

**Questions to answer:** (1) does ranked OR search beat actual site
search on realistic short inputs without losing precision or appropriate
no-result behavior? (2) conditional on B, does the *unchanged* public alias
table add relevant results without displacing useful ones? These are separate
release decisions. A null C result is not evidence against B.

## 2. Collect before looking at search results

Use the [owner worksheet](../../evals/news/short-query/owner-worksheet.md).
Ask the owner to spend 5–10 minutes writing the actual one- to three-word
search strings they would enter, preserving case, spelling, punctuation and
spacing, plus a sentence on intent (entity, subject, time window if relevant,
what counts as useful and a near-miss if obvious). The intent is shown only
to judges, never to the retriever. For a single broad term, specify whether
the goal is a named entity or exploration of a topic; do not force a precise
fact question onto a browsing task.

Start with 12 distinct owner intents, ideally captured from real tasks in
a few sittings. Do not show example strings, old failures, alias membership,
suggestions, autocomplete or system results before capture. No search logs
exist in the original protocol; this is an owner-demand sample, not a
representative sample of all visitors. The owner may add more rows.
Do not solicit confidential client details in this public repository.

After query/intent capture, tag types (one primary type; others optional):
acronym-only, acronym plus qualifier, payer/plan name or alias, ordinary
keyword/topic or exact/prefix/case control, ambiguity, and possible no-answer.
Report token-length buckets (1, 2, 3) and case-sensitive expansion eligibility
separately. Aim for variety, but do not steer authentic queries to fill
quotas; note missing strata and collect another batch if needed. Keep
variants of the same intent in an intent group, do not count them as
independent observations.

Capture provenance distinctly:

| Provenance | Meaning | Use |
|---|---|---|
| owner_written | Verbatim owner-authored query and intent, dated/confirmed before retrieval | Primary cohort once labels are confirmed |
| independent_example | Proposed by experiment designer without inspecting candidate rankings, not owner demand | Separate exploratory cohort |
| owner_accepted_example | Designer example separately accepted or edited by the owner; original authorship remains example-derived | Separate sensitivity cohort, not spontaneous demand |
| legacy_diagnostic | Explicitly derived from known benchmark failure/alias behavior | Mechanism checks only; no adoption evidence |

The [examples](../../evals/news/short-query/examples.md) are prompts for
a separate diagnostic exercise only. They have no labels and are neither
owner-written nor a held-out set. Do not turn their illustrative intents
into expected answers. There are zero confirmed new owner queries and
zero confirmed new relevance judgments at design time.

## 3. Data boundary and frozen controls

First pilot: the exact 2026-11-16 published index (1,445 stories),
using the same cleaning, identifiers and duplicate/unit rules as the
[original protocol](01-news-track-protocol.md). A news request outside
that snapshot may be unanswerable; do not silently swap in a live index.
Pin the implementation commit and condition parameters before generating
the candidate pool. Use the existing public glossary, payer groups and
corpus-defined aliases from #112 unchanged, including case sensitivity and
bad/missing expansions. No hand-added terms based on this evaluation.

These frozen assets are **read-only**; do not add short queries or grades
to an existing file or regenerate its original outputs:

| Asset | Recorded SHA-256 (snapshot bytes or frozen question/pool content) |
|---|---|
| evals/news/snapshot/search-index-2026-11-16.json | fc5139d1c33524818b3da31208aabc049977c93824eee30280d1f451e3b85fad |
| evals/news/questions.yaml | 1ac15119811b5fa6c672bb5de3a10e94e963d8fec7853ba76742cc79f4995c38 |
| evals/news/pool-2026-11-29.yaml | 73a78643fd8f0543c9d0a0db32e2e82d1af492dbce5ec7b9dd49e04d8642f667 |
| evals/news/pool-2026-11-30-c.yaml (#112 only until merged) | e10c62b4031ea7a8b37a67f963e9605011de33154612fecd64f7c90d1303ead1 |

Also leave the alias glossary, committed runs (2026-11-29-lexical,
2026-11-30-lexical-pooled, 2026-12-06-lexical-c), protocol, results write-up,
production golden set and relevance holdouts unchanged. Check original
snapshot/frozen loader hashes and reproduction tests on their respective
commits. Do not copy original judgments to shortened strings: their intent
and time scope may differ. No access to or writes into production state.db.

Use a new dated supplement under evals/news/short-query/<batch>/ for
captured queries, locked intent, judgments, pooling manifest and hash.
Store runs under experiments/news/<date>-short-query-<batch>/ and
never overwrite a prior run. This proposal targets main independently of
#112; actual C runs require the pinned #112 implementation (or a reviewed
equivalent), not a merge of #112 just to conduct this study.

## 4. Conditions and judging procedure

| Condition | Match and ordering | Paired question |
|---|---|---|
| A0 | Deployed substring AND, original index order | Production baseline |
| A1u | FTS5 token-prefix AND, same index order | A0→A1u: combined field/cleaning/match changes |
| A1 | Same candidate set as A1u, BM25 ordering | A1u→A1: ranking |
| B | FTS5 token-prefix OR, BM25 | A1→B: conjunction |
| C | B plus OR'd phrases from #112's public alias table, BM25 | B→C: expansion alone |

For single-token queries A1 and B should be identical; when C has no
expansions B and C must be exactly identical, including ordering. Report
how often A1u has at least two candidates, how often A0/A1u candidate sets
differ, and how often C activates/changes rank. Without exposure, the
corresponding comparison is untested rather than proof of no effect.

1. Freeze owner-entered query text, intent and provenance **before**
   retrieval; hash the canonical records; retain corrections with new
   version/date and reason, not in-place edits. Tag any exposure to
   retrieved results. Exclude rejected or pending queries from owner metrics.
2. Run all five conditions on the same pinned snapshot and store ranks,
   returned counts, BM25 scores, expansions, and timings in a separate
   manifest invisible to the judge. A0 must be checked against the deployed
   JavaScript logic; ties must be deterministic as in the respective
   implementation. Use all five conditions for the shared pool. The pinned
   #112 head fixes the earlier subset-report dependency on A0; its regression
   test is part of the separate PR-head reproduction check.
3. For each query, pool the union of unique story IDs in ranks 1–10 of
   **all** conditions, plus any public snapshot stories independently
   suggested by the owner before ranking or found in a condition-blind
   title/summary review. Do not drop C-only or B-only results, or reuse
   relevance across queries. Deduplicate by query/story ID; if stories
   cover the identical fact for that intent, record a shared unit ID; do
   not globally cluster similar titles. Randomize pooled order with a
   logged seed. Supply query, intent, anonymous candidate ID, title, summary,
   source and actual date to the judge, but hide retrieving condition, rank,
   score, expansions and candidate multiplicity. Keep the ID-to-story and
   condition/rank mapping outside the judging view until lock.
4. Judge from the supplied title and summary, using the worksheet rubric.
   Unknown date or insufficient text is not evidence of fit. If additional
   independent public evidence is inspected, log it and do not silently
   credit facts absent from the snapshot snippet. An independent assessor
   may draft grades blind, but owner confirmation/edits must be recorded
   per story; never infer owner acceptance from silence. Record disagreements
   and adjudication. If possible double-judge a small random subset to
   characterize reliability; disclose if only one person judged.
5. Review in batches of 20–30 candidate pairs, stopping between batches as
   needed. Twelve queries can require up to 600 pooled pairs before adding
   independent finds (normally much less due to overlap); never claim
   complete coverage by sampling out candidates. Mark unjudged/uncertain
   explicitly. A query is score-ready only once query intent and all pooled
   pairs have final owner-confirmed 0/1/2 grades; document rejected queries.
   Verify suspected no-answer cases with independent snapshot inspection
   beyond the pool; zero hits alone is not proof of absence. Record
   answerable / confirmed_unanswerable / unknown. At least one confirmed
   grade 2 is needed for strict answerable metrics; grade-1-only cases are
   lenient-answerable/strict-unknown and reported separately. Do not force
   a grade 2 or treat unknowns as negatives.
6. Freeze the final judgments, story/unit mapping and completion counts
   before opening the sealed ranking manifest or computing metrics. Verify
   unique keys, valid story IDs, intent/grade consistency, complete pooled
   coverage, and that hashes match. Persist the draft-to-final audit trail.
   Assign a new supplement version if corrections are subsequently needed;
   report the original and revised result separately.

## 5. Analysis (predeclare before scoring)

Use the same unit and grade semantics as the original evaluation. Primary
endpoint: macro strict MRR@10 (reciprocal rank of the first grade-2 unit
within 10, zero if none) for confirmed owner-written strict-answerable
queries. Truncation makes this fully judged; do not compare it numerically
to the prior untruncated MRR. Also report strict hit@10, strict and lenient
pooled recall@1/5/10, lenient MRR@10, graded nDCG@10 with duplicate units
counted once, and precision@5 (grade>=1 unique units / 5 slots, empty
slots count zero). Report top-1 grade and wrong-entity/time failures. Score
strict metrics on strict-answerable queries and lenient metrics on
lenient-answerable queries; for the release gate report nDCG@10 and
precision@5 on the same strict-answerable paired cohort, with an additional
all-judged-query precision safety view.
Recall and nDCG use the known pool, not exhaustive corpus truth; no
recall@20 or full MRR estimates unless that depth is separately judged.

Report number of empty results and number of queries whose top 5 are all
irrelevant, including answerable queries. For confirmed unanswerable
queries report nonempty/raw return rate; if testing an abstention or
confidence rule, fit it only on development data, pin it, and report
false confident returns and false abstentions on separate data. Do not
reuse the optimistic threshold fitted in the old development run as a
validated threshold. A result list is not a claim that an answer exists.

For every comparison, publish per-query ranks/grades, per-judge provenance,
paired wins/ties/losses, strict hit@10 discordant counts (exact McNemar
on independent intents), and paired 95% bootstrap intervals (10,000
resamples, seed 20261215; resample intent groups if variants exist). Show
sample denominators, incomplete/unknown exclusions, and stratify by type,
query length, provenance, and C expansion fired/not fired. For C, show
coverage, missing-acronym and harmful/ambiguous expansion counts, useful
new units, displaced baseline grade-2 hits and absolute differences for
all owner queries and separately the triggered subset; don't present the
triggered subset alone as average user benefit. Tiny strata and zero
discordance are descriptive, not evidence of equivalence. Do not pool old
or designer-example scores into primary estimates.

## 6. Release decision evidence (proposed, not yet approved)

The pilot is for feasibility, coverage, effect size and estimating
labeling burden. It cannot authorize production. Before a confirmatory
evaluation, agree with the owner on practically relevant margins, sample
size/power from pilot paired differences, and a later dated public snapshot
with questions targeting stories first published after the development
snapshot (original protocol §8); verify story IDs and dates, exclude
unknown publication dates from temporal test membership. Target at least
24 distinct owner-written intents for an expanded development batch, with
both answerable and verified no-answer cases; size the separate temporal
holdout for the decision margins rather than assuming 24 or 30 suffice.
Include a meaningful number of expansion-triggered intents, alias ambiguity
and exact-name controls. If not enough independent intents or confirmed
negatives, collect more and label the result inconclusive.

Proposed preregistered thresholds (not existing rules):

| Release candidate | Evidence needed on untouched temporal owner-confirmed cohort |
|---|---|
| B instead of A0 | Strict MRR@10 paired improvement >= 0.05, lower 95% CI > 0; no strict hit@10 or nDCG@10 degradation in aggregate; inspect exact-match regressions and require no unresolved critical wrong-entity/time top result. |
| C instead of B | Strict MRR@10 improvement >= 0.05 on naturally expansion-triggered intents, lower paired 95% CI > 0; positive overall strict MRR@10 point estimate, no aggregate strict hit@10/nDCG@10 degradation; multiple distinct owner intents benefit rather than a solitary grade-1 gain; no unresolved critical wrong expansion. |
| Both | Precision@5 change lower 95% CI >= -0.02; high-confidence irrelevant results on confirmed no-answer intents do not increase (predeclare confidence behavior on dev; report its uncertainty and false abstention). Reproduce old evaluations unchanged and show candidate regressions separately. |

If the short-query experiment favors A1 or A1u over B, evaluate that
specific candidate in its own confirmatory comparison rather than
assuming B is the winner. C is not a prerequisite for shipping B; retain
B (or deployed A0) if C evidence is inconclusive or harmful. If #112's
public table is too sparse, document coverage and plan an independent
prospective source policy; do not curate it using these labels and then
call results held-out. Any tuned conditions, thresholds, or aliases need
a fresh temporal test. No threshold may be relaxed after seeing test scores.

A future **separate production PR**, only after owner approval of evidence,
must show browser-side parity to evaluated ranking (the site is static,
not an FTS5 service), no paid APIs or new stateful service, deterministic
ordering, graceful empty/malformed queries and ambiguous acronyms, no
change to index exposure/eligibility/archive integrity, and tested
keyboard/mobile/no-result behavior. Benchmark up to 2,000 public stories
on desktop and a representative mobile profile; propose p95 query-to-render
<=100 ms once the index is loaded, with payload/init overhead measured
and reviewed against A0. Keep A0 as a proven rollback; test fallback and
verify the existing production golden gates and regression suite. Record
the owner decision, independent review of evidence and rollout/rollback
plan; the experiment alone is not permission to merge or deploy.

## 7. Next authorized research steps

1. Owner completes/returns the query portion of the worksheet before seeing
   examples or results and approves/revises proposed metrics and thresholds.
2. Separate research-only implementation/pooling PR, pinned to #112 and
   validated without changes to frozen runs or production.
3. Complete blind judging, freeze the new supplement, score and report.
4. If pilot looks promising, preregister and conduct the temporal test.
5. Decide separately whether to propose a production B or C PR. No
   merge/deploy is in scope now. Existing Phase 10 gate remains unchanged.
