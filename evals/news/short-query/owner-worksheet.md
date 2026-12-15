# Owner short-query worksheet — blank, not gold data

**Status:** awaiting owner input. No new query or relevance label has been
confirmed. See the [research design](../../../docs/research/03-news-short-query-evaluation.md).
Use only information suitable for this public news repository.

## A. First, write your own searches (5–10 minutes)

Imagine opening the news site's search box to find something you actually
need. Write the exact one- to three-word text you would type, preserving
case and punctuation. Don't search the site or read the example list yet.
For each, briefly describe what you hoped to find (and, if relevant, which
entity, date/period, or what would not count). Do not rewrite the query into
a longer question. If you would type only an acronym or payer name, use it.
Include a known public story URL only if you remember it without searching.
No pressure to fill all 12; add more in later batches.

Batch/date:
Owner confirmation and date (after completing each row):
Snapshot for first pilot: 2026-11-16 (research snapshot, not today's archive).

| Query ID | Your exact search | What would satisfy you / near-miss to exclude | Optional remembered public story URL or date window | Confirm (yes / edit / reject) |
|---|---|---|---|---|
| sq-owner-001 | | | | |
| sq-owner-002 | | | | |
| sq-owner-003 | | | | |
| sq-owner-004 | | | | |
| sq-owner-005 | | | | |
| sq-owner-006 | | | | |
| sq-owner-007 | | | | |
| sq-owner-008 | | | | |
| sq-owner-009 | | | | |
| sq-owner-010 | | | | |
| sq-owner-011 | | | | |
| sq-owner-012 | | | | |

Only the owner fills/approves these fields. A blank/no response is pending,
not approval. This form is not a corpus of examples: if you want to adopt
a designer's example later, put it in a separate example-derived row with
its original example ID, edits, confirmation and date. Never represent that
as an independently owner-written query.

Researcher completes a separate locked manifest before retrieval: exact
query, intent, source (owner_written / independent_example /
owner_accepted_example / legacy_diagnostic), primary type, intent-group ID,
confirmation status, confirmed_by, confirmed_at, exposure note, query hash
and snapshot hash. Retain the source of any edit and its original text.

## B. Later, judge the returned stories (20–30 candidate pairs per sitting)

This portion is intentionally empty until A is locked. The researcher
populates query/intent and blinded candidate cards from the randomized
union of all five conditions' top 10, plus independent snapshot finds.
No ranking, retriever names, scores, expansion strings or retrieval
multiplicities in this worksheet. Read the title and summary; grade how
well that story satisfies **the intent in A**, not whether it's good news
or MA-relevant in general.

| Grade | Use when |
|---|---|
| 2 — directly relevant | The story directly satisfies the specific intent, or is clearly centered on the requested topic/entity for a broad browsing query. |
| 1 — partly relevant | The story helps with the intent but is incomplete, background, or a bounded near-match. State why. A prior-year story is not automatically useful when a year was specified. |
| 0 — not relevant | Wrong payer/entity/acronym meaning, wrong period when material, merely shares words, or otherwise does not satisfy the intent. State why for ambiguous cases. |
| U — uncertain / insufficient evidence | Cannot tell from the snippet; needs review. Do not treat U or blank as 0. |

One copy of the following block per query, with as many rows as needed.

Query ID:
Exact query and locked intent:
Judging batch / date:
Judge ID (owner or independent assessor):
Blind to methods/rank? yes / no (if no, why):

| Blinded candidate ID | Story title; source; published date | Snapshot summary | Draft grade (optional; blind assessor only) | Owner final grade (0/1/2/U) | Reason / duplicate unit (if applicable) | Owner decision (accept/edit/reject/pending) | Date |
|---|---|---|---|---|---|---|---|
| | | | | | | pending | |
| | | | | | | pending | |
| | | | | | | pending | |

For the owner: a draft grade is merely a suggestion, never gold. A
rejection requires a replacement label or recorded query exclusion before
scoring. Flag an omitted story by supplying its public URL or stable ID and
reason; the researcher must confirm it exists in the pinned snapshot, add it
to the blind pool and get a final judgment. A duplicate unit groups only
stories conveying the same useful information for this query.

### Query-level confirmation (after all candidate rows are judged)

| Query ID | Answerability in this snapshot (answerable / confirmed_unanswerable / unknown) | Evidence for no-answer or remaining uncertainty | Final review complete? (yes/no) | Owner confirmation/date |
|---|---|---|---|---|
| | | | no | |

A grade-1-only query is lenient-answerable and strict-unknown. For a
confirmed-unanswerable query, the researcher must check beyond the pool
for relevant snapshot stories; the owner confirms the conclusion. If
uncertain, leave unknown. Preserve each final grade with its owner decision
and date; the score-ready supplement must have no pending or U candidate
labels. Reveal the condition/ranking mapping only after freezing judgments.
