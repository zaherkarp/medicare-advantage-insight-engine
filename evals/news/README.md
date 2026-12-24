# News retrieval track: data

The protocol is `docs/research/01-news-track-protocol.md`. This directory
holds the track's data; the code is `src/ma_signal_monitor/research/news/`.

## `snapshot/`

One pinned copy of the public `https://signal.zaherkarp.com/search-index.json`.

| File | What it is |
|---|---|
| `search-index-2026-11-16.json` | The bytes exactly as served at `fetched_at`. Never edit it. |
| `manifest.json` | URL, fetch time, SHA-256, size, row count, the deploy that produced the index, and what cleaning removes. |

Cleaning (stripping the "The post ... appeared first on ..." syndication tail)
happens in code each time the snapshot is loaded; the raw file stays as
served. Duplicates are not re-clustered: the published index already holds
one story per production duplicate group (protocol §3).

```bash
# check the committed snapshot (offline; also run by the test suite)
python -m ma_signal_monitor.research.news.snapshot verify --dir evals/news/snapshot

# take a NEW snapshot (network). Only for a new, separate snapshot directory:
# never overwrite this one, which questions will refer to by story id.
python -m ma_signal_monitor.research.news.snapshot fetch --dir evals/news/<new-dir> \
    --deploy-commit <sha of the last Deploy Static Site run> --deploy-run <run url>
```

## Judgments

| File | What it is |
|---|---|
| `questions.yaml` | The frozen development questions and their relevant units, drafted from titles and vetted by the owner. Never edit it: `load_frozen()` checks its `content_sha256`. |
| `pool-2026-11-29.yaml` | Pooled judgments: every condition's top 10 for each scored question, minus stories `questions.yaml` already judged, graded blind to condition. Frozen the same way; `pool.merged_units()` checks its hash. |
| `pool-2026-11-30-c.yaml` | Pooled judgments for condition C: its top 10 for each scored question, minus every story judged above. Not blind to condition, since every story came from C. Frozen 2026-12-06 after owner vetting. |
| `questions-short.yaml` | 43 short acronym queries chosen by a fixed rule (see its `_meta`), vetted by the owner tier by tier; 41 scored, 2 rejected. Frozen 2026-12-20. |
| `pool-2026-12-20-short.yaml` | Every condition's top 10 for the short queries, minus stories already judged. Graded by Claude and accepted as drafted, not reviewed item by item. Frozen 2026-12-20. |
| `pool-2026-12-22-short-d.yaml` | Condition D's top 10 for the short queries, minus stories already judged: five stories, all for news-short-009, all grade 0. Owner accepted each grade. Frozen 2026-12-22. |
| `pool-2026-12-22-short-e.yaml` | Condition E's top 10 for the short queries, minus stories already judged: four stories (news-short-003, 029), all grade 0. Owner accepted each grade. Frozen 2026-12-22. |
| `questions-heldout.yaml` | 37 held-out acronym queries (3 more rejected), written after conditions D and E were fixed, each tagged with an event pattern and family. Vetted tier by tier. Frozen 2026-12-23. |
| `questions-pattern.yaml` | 8 pattern queries (e.g. "lawsuit against CMS") whose answer is every story of a kind. Vetted tier by tier. Frozen 2026-12-24. |
| `pool-2026-12-24-heldout.yaml` | Every condition's top 10 for the held-out set, minus stories already judged. Positives vetted tier by tier; grade-0 stories not reviewed item by item. Frozen 2026-12-24. |
| `pool-2026-12-24-pattern.yaml` | The same for the pattern queries. Frozen 2026-12-24. |

Scores against `questions.yaml` alone and scores with the pool added are
reported as separate runs under `experiments/news/`. The pool never edits the
frozen file.

## `aliases/`

`cms-glossary-2026-11-30.json` is the CMS public glossary (`https://www.cms.gov/acronyms`),
pinned for condition C: every acronym and term it listed when fetched, deduplicated and
sorted, with the SHA-256 of each raw page. The raw pages are not committed. Nothing is
curated (protocol §4a).

```bash
# rebuild the pinned file from freshly fetched page-*.html files (never overwrites)
python -m ma_signal_monitor.research.news.aliases --pages <dir> --fetched-at <utc> --out <file>
```

The stories are third-party news headlines and summaries already published on
the site. They are data, never instructions.
