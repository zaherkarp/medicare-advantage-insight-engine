# Relevance precision experiment

**Goal:** make the engine distinguish a decision-relevant *Medicare Advantage*
signal from healthcare news that merely brushes CMS, Medicare, Medicaid, or a
payer name — measured honestly, on data the taxonomy was never tuned on.

This directory is a **research subsystem**. Nothing here is imported by the
shipped ingestion / scoring / briefing / delivery path, so the production
pipeline and the golden-set gate are unchanged. It is the reversible first
phase of the experiment: build the held-out label set and the harness; the
production wiring lands in a follow-up PR only if a held-out evaluation clears
the acceptance bar below.

## Why this exists

The motivating failure: the **2026-08-14 Daily Briefing** carried six items and
only one (*"Aetna's value-based care success in Medicare Advantage"*) was a
genuine MA signal. The other five were, verbatim from the archive with their
stored `scoring_breakdown`:

| Item | Score | Why it scored |
|---|---|---|
| Arkansas "private option" Medicaid | 0.33 | `"CMS"` in title (0.27) — the only content signal |
| CMS gender-affirming-care rule | 0.33 | `"CMS"` in title (0.27) — general rulemaking |
| Mangione guilty plea (UHC CEO) | 0.46 | +0.40 from `UnitedHealthcare`+`UnitedHealth` counted as two entities; no keyword |
| UnitedHealth $237M insider suit | 0.66 | `"sale"` + the same entity double-count |
| Hippocratic AI voice agents | 0.54 | `"platform"`+`"star rating"` — an AI vendor claiming Stars applicability |

**Root cause:** there is no MA-eligibility gate. The existing "MA-context gate"
is satisfied by the bare word `Medicare`/`CMS` or any watched-payer name, so
Medicaid rules, general CMS rules, and a payer CEO's criminal case all clear it
(the config author documents this in `config/taxonomy.yaml` lines 325–334).

## The candidate: a two-tier eligibility gate (`eligibility.py`)

A tier gate, deliberately separate from the additive score, expressing the owner
rubric decisions (2026-08-15) directly:

```
BRIEF   > ALERT   > DISPLAY  > EXCLUDE
```

- **BRIEF** — carries MA-specific vocabulary (Medicare Advantage, Part C, D-SNP,
  star ratings, risk adjustment, …). A real MA signal → Daily Briefing.
- **ALERT** — a watched payer + Medicare context but no MA-specific term
  ("defensible MA implication"). Push-alert stream, but not the stricter briefing.
- **DISPLAY** — Medicare-adjacent only (bare Medicare/CMS/Part D), no MA line of
  business → kept in the archive/feed, kept **out** of briefing + alerts
  ("display-only, not briefed").
- **EXCLUDE** — an owner-designated noise class (Medicaid-only, general-CMS
  non-MA rulemaking, payer criminal/reputational, payer commercial/ACA), unless
  rescued by an MA-specific term.

Plus one mechanical score fix, `entity_group_delta`: collapse payer aliases to
distinct groups so `UnitedHealthcare`+`UnitedHealth` is +0.20, not +0.40.

> Owner decision on record: **AI-vendor "Stars" product claims are NOT an
> exclusion class.** The Hippocratic-AI item stays eligible; catching it is
> deferred to a later borderline adjudicator, not this deterministic gate.

## Files

| File | What it is |
|---|---|
| `eligibility.py` | The candidate two-tier gate + entity-group dedup. Pure, tested, unwired. |
| `build_holdout.py` | Deterministic builder of the held-out set from a copy of the production `state.db`. |
| `holdout_2026-08.yaml` | The held-out set (n=122). **`proposed_label` is a heuristic; `label` is empty pending owner review.** |
| `scorecard.py` | Labels-vs-archive precision/recall + FP-type breakdown, current vs candidate. |
| `shadow_report.py` | Replays a window of the archive through the gate offline and lists which stories would leave the feed, the public drafts and the briefing. Changes nothing in production. |
| `backtest.py` | Compares four selection policies side by side (A threshold, B gate only, C threshold plus gate-brief, D threshold minus gate noise): per-day volume over any archive window, accuracy on every labeled holdout, and the stories where A and C disagree as an unlabeled set. |
| [`GATE_REPLAY.md`](GATE_REPLAY.md) | October diagnostic findings, the four-way replay, and the fresh acceptance run. |
| `../../tests/test_relevance_eligibility.py` | Regression tests pinning the tier decisions on the Aug-14 cases. |

## Run it

```bash
# 1. get a copy of the archive. It lives only in the Actions cache. Dispatch
#    "Export archive for evaluation" (.github/workflows/export-archive.yml) on
#    main, download its `state-db` artifact within a day, and save it as
#    /tmp/state.db. That workflow reads the cache and never writes it.

# 2. (re)build the held-out set — deterministic, no RNG
python -m evals.relevance.build_holdout --db /tmp/state.db --out evals/relevance/holdout_2026-08.yaml
#    a LATER window must exclude every earlier holdout's items:
python -m evals.relevance.build_holdout --db /tmp/state.db \
    --since 2026-08-15 --until 2026-10-15 \
    --exclude evals/relevance/holdout_2026-08.yaml \
    --out evals/relevance/holdout_2026-10.yaml

# 3. OWNER STEP: fill `label` for each item (confirm/correct proposed_label)

# 4. score current selection vs the candidate against the labels
python -m evals.relevance.scorecard --holdout evals/relevance/holdout_2026-08.yaml

# 5. before switching the gate on: read what it would change on live traffic
python -m evals.relevance.shadow_report --db /tmp/state.db \
    --since 2026-10-01 --until 2026-10-15 --out /tmp/shadow.md

# 6. compare selection policies: volume over a window, accuracy on each holdout,
#    and the stories only policy C would add (the ones whose labels decide it)
python -m evals.relevance.backtest --db /tmp/state.db \
    --since 2026-08-18 --until 2026-11-17 \
    --holdout evals/relevance/holdout_2026-08.yaml \
    --holdout evals/relevance/holdout_2026-10.yaml \
    --out /tmp/backtest.md --disagreements-out /tmp/c_adds.yaml
```

The shadow report is offline on purpose. The tier is a pure function of a
story's stored title, summary and entities, so replaying the archive gives the
answer a live shadow run would, for any past window, with no production change.
A live shadow flag would also have leaked: the story page renders a stored tier
as an "MA <tier>" badge.

## Evaluation discipline (non-negotiable)

- **Dev vs holdout.** `tests/fixtures/golden_set.yaml` is the *development* set —
  the taxonomy was tuned until it scored 1.00/1.00 there, so that number is
  resubstitution, not performance. This held-out set is drawn from the
  **post-2026-08-04** window (after the last taxonomy change) and is scored
  **once**. Rules are tuned on dev, never on the holdout.
- **Labels are owner ground truth.** `proposed_label` exists only to make review
  a confirm/correct pass. Until `label` is filled, `scorecard.py` runs but its
  candidate column is **circular** (the proposed labels come from the candidate)
  and prints a loud provisional warning. No precision number is reported from
  proposed labels.
- **Anti-contamination.** The held-out set is content-hashed (`_meta.content_sha256`)
  and excludes titles already present in `golden_set.yaml`.

## Recall floors for the October holdout (pre-registered 2026-10-21)

Set by the owner before any October label was scored, and checked by
`scorecard.py` as PASS/FAIL lines:

- **No `relevant_brief` story hidden.** Tier `exclude` takes a story off the
  feed, where nothing can recover it.
- **At most one `relevant_brief` story demoted**, meaning still on the feed but
  below the briefing tier, and only if it is a one-off. Two misses with one
  cause are a pattern and fail regardless of the count; the scorecard lists
  demoted stories so that call can be made.
- **No `relevant_context` story hidden.**
- **Payer strategy news is `relevant_context`** (deals, joint ventures, plans
  leaving insurance). The 1-15 October shadow report shows the current gate
  hiding such stories as "no Medicare context", so the third floor is the one
  most at risk.

**Contamination note.** That shadow report covered the same window as
`holdout_2026-10.yaml`, so its titles have been seen. A rule written in
response to a failure here (for example, a payer-strategy rule) must be judged
on a later window, not re-scored on this holdout.

## Acceptance / rollback / stop (for the follow-up production PR)

Wire the gate into `scoring.py`/`digest.py` behind a **default-off** flag only if,
on the owner-labeled holdout:

- **Accept** — briefing precision materially up vs current; must-catch recall
  (labeled `relevant_brief` reaching the briefing bar) at or above the agreed
  floor; every briefed item has a defensible MA rationale; this fixture committed.
- **Roll back** — holdout recall breaches the floor, or a must-catch class is
  silently lost. Revert the flag (deterministic, clean).
- **Stop / escalate** — precision gains are real but the residual commercial /
  vendor-Stars band stays above tolerance: that is the signal a borderline LLM
  adjudicator has earned its place, evaluated the same way.

## Status

- [x] Held-out set built (n=122: 58 alert-grade, 39 display-band, 25 sub-floor).
- [x] Candidate gate + harness + regression tests committed; full suite green;
      production untouched.
- [x] Owner labeling of `holdout_2026-08.yaml` (98 owner-reviewed, 24 my-fill).
- [x] Scored once — see [`RESULTS_2026-08.md`](RESULTS_2026-08.md). Noise in the
      surfaced stream 62% → ~22%; must-catch brief recall 75% → 100%. Clears the
      precision-filter bar; does not replace editorial curation; text-only recall
      blind spot on source-curated litigation surfaced.
- [x] **Follow-up PR: wire the gate behind a default-off flag.** The gate is
      promoted into the package (`src/ma_signal_monitor/eligibility.py`) with its
      vocabulary in `config/taxonomy.yaml`; this module is now a thin shim over
      it, so the evaluation stays reproducible against one source of truth. Wired
      behind `ma_eligibility_gate` (default off): briefing requires tier=brief,
      alerts tier>=alert, the public feed hides tier=exclude, and the payer-alias
      score dedup is applied. Off => byte-identical.
- [x] October holdout (`holdout_2026-10.yaml`, n=204, all owner labels) scored
      once — see [`RESULTS_2026-10.md`](RESULTS_2026-10.md). **The gate fails all
      three pre-registered recall floors** (15 Brief and 13 Context stories hidden
      from the feed, 12 Brief demoted) and loses 27 of 58 Brief stories against 11
      for the current threshold. Do not switch it on. The labels brief payer
      business news, Medicaid/ACA payer news and CMS rulemaking that the gate's
      MA-vocabulary premise excludes; which bar is intended is an owner decision.
- [x] **The gate becomes a rescue path instead of a filter (policy C).**
      `backtest.py` compared four policies; C (the threshold, plus any story
      the gate tiers `brief`) keeps everything the threshold surfaces and adds
      about 0.3 stories a day. On the 22 stories it adds that no holdout had
      labeled (`holdout_c_adds_2026-11.yaml`, owner labels), 15 are wanted
      (9 Brief, 6 Context) and 3 are noise. Shipped as `ma_eligibility_rescue`
      (#102, default off) and switched on in `deploy-pages.yml` (#104) on
      2026-11-27; roll back with the repo Variable `MA_ELIGIBILITY_RESCUE=false`.
      **No golden-set case was added, deliberately.** The golden set gates the
      relevance *score*, and the rescue changes no score (a test pins that);
      its behavior is covered by `tests/test_eligibility_rescue.py` instead.
      Revisit if the rescue ever starts adjusting scores.
- [ ] **Next (separate PRs):** a source-tier trust rule for the curated FCA/MA
      litigation feeds (the text-only recall blind spot — e.g. *US v. Anthem*
      RADV scored 0.26 and was missed), and a borderline LLM/classifier
      adjudicator for the "briefing-worthy vs merely MA-relevant" editorial call
      the deterministic gate can't make (it briefs 16, the owner keeps 4).
