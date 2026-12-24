"""Run the four lexical conditions over the frozen question set and score them.

Usage::

    python -m ma_signal_monitor.research.news.evaluate --out experiments/news/<run-id>
    python -m ma_signal_monitor.research.news.evaluate --out experiments/news/<run-id> \
        --pool evals/news/pool-<date>.yaml

Without ``--pool`` the relevant units are the frozen question set's own. With
it, they are the frozen units plus every pooled story graded 1 or 2
(:func:`pool.merged_units`), and the pool must be frozen and unedited. The
rankings are identical either way; only the judgments differ.

Writes ``results.json`` (provenance, per-question rankings and metrics,
aggregates, paired comparisons) and ``report.md`` (the same numbers for
reading). Offline and deterministic apart from the recorded timestamp: the
snapshot and the question set are verified by hash before anything runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sqlite3
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import yaml

from ma_signal_monitor.research.news import metrics as M
from ma_signal_monitor.research.news import pool as P
from ma_signal_monitor.research.news import questions as Q
from ma_signal_monitor.research.news import snapshot as S
from ma_signal_monitor.research.news.aliases import AliasTable
from ma_signal_monitor.research.news.retrievers import CONDITIONS, FtsIndex, build_a0

ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT = ROOT / "evals" / "news" / "snapshot"
QUESTIONS = ROOT / "evals" / "news" / "questions.yaml"
KEEP = 20  # ranked ids stored per question and condition
PAIRS = (
    ("A0", "A1u"),
    ("A1u", "A1"),
    ("A1", "B"),
    ("A0", "B"),
    ("B", "C"),
    ("B", "D"),
    ("C", "D"),
    ("B", "E"),
    ("D", "E"),
)


def _git_commit() -> dict:
    def run(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
        ).stdout.strip()

    return {
        "commit": run("rev-parse", "HEAD"),
        "dirty": bool(run("status", "--porcelain")),
    }


def _display_path(path: Path) -> str:
    """Repository-relative path for a file in the checkout, absolute otherwise."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def score_question(
    q: dict, ranking: list[str], units: list[dict] | None = None
) -> dict:
    units = q["relevant"] if units is None else units
    out: dict = {"returned": len(ranking), "top": ranking[:KEEP]}
    if not q["answerable"]:
        out["abstained"] = len(ranking) == 0
        return out
    for level in ("strict", "lenient"):
        for k in M.KS:
            out[f"recall@{k}_{level}"] = M.recall_at(ranking, units, k, level)
        out[f"mrr_{level}"] = M.reciprocal_rank(ranking, units, level)
    out["ndcg@10"] = M.ndcg_at(ranking, units, 10)
    if q["question_type"] == "pattern":
        # Pattern queries have more relevant units than a top 10 holds, so
        # recall@10 is capped. They also get precision@10 (share of the top
        # 10 that hit a graded unit, lenient) and recall@50. Added only for
        # this type so committed runs on other sets reproduce unchanged.
        for level in ("strict", "lenient"):
            out[f"recall@50_{level}"] = M.recall_at(ranking, units, 50, level)
        out["precision@10_lenient"] = M.precision_at(ranking, units, 10)
    out["unit_ranks"] = M.first_ranks(ranking, units)
    return out


def _mean(values: list) -> float | None:
    vals = [v for v in values if v is not None]
    return mean(vals) if vals else None


def aggregate(per_q: list[dict], cond: str) -> dict:
    ans = [r["conditions"][cond] for r in per_q if r["answerable"]]
    unans = [r["conditions"][cond] for r in per_q if not r["answerable"]]
    keys = (
        [k for k in ans[0] if k.startswith(("recall", "mrr", "ndcg", "precision"))]
        if ans
        else []
    )
    agg = {k: _mean([a[k] for a in ans]) for k in keys}
    agg["answerable_n"] = len(ans)
    agg["empty_on_answerable"] = sum(1 for a in ans if a["returned"] == 0)
    agg["abstained_on_unanswerable"] = sum(1 for u in unans if u["abstained"])
    agg["unanswerable_n"] = len(unans)
    return agg


def by_type(per_q: list[dict], cond: str, key: str) -> dict:
    groups: dict[str, list] = defaultdict(list)
    for r in per_q:
        if r["answerable"]:
            groups[r["question_type"]].append(r["conditions"][cond][key])
    return {t: {"n": len(v), "mean": _mean(v)} for t, v in sorted(groups.items())}


def by_family(per_q: list[dict], cond: str) -> dict:
    """MRR strict and nDCG@10 per pattern family (held-out set only)."""
    groups: dict[str, list] = defaultdict(list)
    for r in per_q:
        if r["answerable"] and r.get("pattern_family"):
            groups[r["pattern_family"]].append(r["conditions"][cond])
    return {
        f: {
            "n": len(v),
            "mrr_strict": _mean([x["mrr_strict"] for x in v]),
            "ndcg@10": _mean([x["ndcg@10"] for x in v]),
        }
        for f, v in sorted(groups.items())
    }


def compare(per_q: list[dict], a: str, b: str) -> dict:
    ans = [r for r in per_q if r["answerable"]]
    hit = lambda r, c: (r["conditions"][c]["recall@10_lenient"] or 0) > 0  # noqa: E731
    return {
        "hit@10_lenient_mcnemar": M.mcnemar_exact(
            [hit(r, a) for r in ans], [hit(r, b) for r in ans]
        ),
        "mrr_strict_bootstrap": M.paired_bootstrap(
            [r["conditions"][a]["mrr_strict"] for r in ans],
            [r["conditions"][b]["mrr_strict"] for r in ans],
        ),
        "ndcg@10_bootstrap": M.paired_bootstrap(
            [r["conditions"][a]["ndcg@10"] for r in ans],
            [r["conditions"][b]["ndcg@10"] for r in ans],
        ),
    }


def b_abstention(per_q: list[dict], index: FtsIndex, qs: dict) -> dict:
    """B's best bm25 per question, and the threshold that best separates
    unanswerable from answerable. Fitted on these same questions, so the
    accuracy it reports is optimistic by construction."""
    scores = {r["id"]: index.top_bm25(qs[r["id"]]["query"]) for r in per_q}
    cands = sorted({s for s in scores.values() if s is not None})
    best = None
    for t in cands + [0.0]:
        # abstain when no match, or the best score is weaker (higher) than t
        correct = sum(
            1
            for r in per_q
            if (scores[r["id"]] is None or scores[r["id"]] > t) == (not r["answerable"])
        )
        if best is None or correct > best[1]:
            best = (t, correct)
    return {
        "top_bm25": scores,
        "fitted_threshold": best[0] if best else None,
        "fitted_accuracy": (best[1] / len(per_q)) if best else None,
        "note": "threshold fitted on the evaluation questions themselves; optimistic",
    }


def _pool_provenance(path: Path, pool: dict) -> dict:
    # A pool may carry a vetting status in `_meta.vetting`. It is recorded
    # only when present so runs on older pools, which have none, still
    # reproduce their committed provenance byte for byte.
    prov = {
        "path": _display_path(path),
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "content_sha256": pool["_meta"]["content_sha256"],
        "depth": pool["_meta"]["depth"],
        "units_added": sum(
            1 for p in pool["questions"] for j in p["judgments"] if j["grade"] > 0
        ),
    }
    if pool["_meta"].get("vetting"):
        prov["vetting"] = pool["_meta"]["vetting"]
    return prov


def run(
    pool_paths: Path | list[Path] | tuple = (),
    conditions: tuple[str, ...] | list[str] = CONDITIONS,
    questions: Path = QUESTIONS,
) -> dict:
    """Score ``conditions`` over the frozen questions.

    ``questions`` is the frozen question file to score: the long development
    set by default, or another frozen set such as ``questions-short.yaml``.

    ``pool_paths`` are frozen pool files whose positive judgments are added to
    the frozen units, in order. ``conditions`` defaults to every condition; a
    committed run reproduces by passing the conditions its provenance lists.
    """
    if isinstance(pool_paths, Path):
        pool_paths = [pool_paths]
    conditions = tuple(conditions)
    data = Q.load_frozen(questions)
    pools = []
    for path in pool_paths:
        pool = yaml.safe_load(path.read_text(encoding="utf-8"))
        if pool["_meta"]["questions_sha256"] != data["_meta"]["content_sha256"]:
            raise P.PoolError("pool was built from a different question set")
        pools.append((path, pool))
    units = P.merged_units(data["questions"], [p for _, p in pools]) if pools else None
    pool_prov = [_pool_provenance(path, pool) for path, pool in pools]
    manifest = S.read_manifest(SNAPSHOT)
    raw = S.load_raw(SNAPSHOT, manifest)
    stories = S.load_corpus(SNAPSHOT)
    index = FtsIndex(
        stories,
        AliasTable.build(stories) if "C" in conditions else None,
        AliasTable.build(stories, glossary=None) if "D" in conditions else None,
        AliasTable.build(stories, glossary=None, payer_aliases=False)
        if "E" in conditions
        else None,
    )
    retr = {
        "A0": build_a0(raw),
        "A1u": index.a1u,
        "A1": index.a1,
        "B": index.b,
        "C": index.c,
        "D": index.d,
        "E": index.e,
    }
    scored = [q for q in data["questions"] if q["vetting"] != "rejected"]
    per_q = []
    for q in scored:
        per_q.append(
            {
                "id": q["id"],
                "query": q["query"],
                "question_type": q["question_type"],
                "answerable": q["answerable"],
                # Present only on sets that tag patterns, so older committed
                # runs keep their exact per-question records.
                **(
                    {"pattern_family": q["pattern_family"]}
                    if q.get("pattern_family")
                    else {}
                ),
                "conditions": {
                    c: score_question(
                        q,
                        retr[c](q["query"]),
                        None if units is None else units[q["id"]],
                    )
                    for c in conditions
                },
            }
        )
    qs = {q["id"]: q for q in scored}
    return {
        "provenance": {
            "run_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "git": _git_commit(),
            "snapshot_sha256": manifest["sha256"],
            "questions_sha256": data["_meta"]["content_sha256"],
            "questions_path": _display_path(Path(questions)),
            "questions_scored": len(scored),
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "conditions": list(conditions),
            "judgments": "frozen question set plus pooled judgments"
            if pool_prov
            else "frozen question set only",
            "pools": pool_prov,
        },
        "aggregate": {c: aggregate(per_q, c) for c in conditions},
        "by_type_recall@10_lenient": {
            c: by_type(per_q, c, "recall@10_lenient") for c in conditions
        },
        # Only for sets whose questions carry a pattern family.
        **(
            {"by_family": {c: by_family(per_q, c) for c in conditions}}
            if any(r.get("pattern_family") for r in per_q)
            else {}
        ),
        "comparisons": {
            f"{a}->{b}": compare(per_q, a, b)
            for a, b in PAIRS
            if a in conditions and b in conditions
        },
        "b_abstention": b_abstention(per_q, index, qs),
        "questions": per_q,
    }


def _f(x) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def report(res: dict) -> str:
    p = res["provenance"]
    agg = res["aggregate"]
    conds = p["conditions"]
    pools = p.get("pools") or []
    title = "# News track: lexical results"
    if pools:
        title += " (pooled judgments)"
    lines = [
        title,
        "",
        f"Run {p['run_at']} at commit `{p['git']['commit'][:12]}`"
        f"{' (dirty)' if p['git']['dirty'] else ''}; snapshot `{p['snapshot_sha256'][:12]}`, "
        f"questions `{p.get('questions_path', 'evals/news/questions.yaml')}` "
        f"`{p['questions_sha256'][:12]}` ({p['questions_scored']} scored).",
        "",
    ]
    for pool in pools:
        lines += [
            f"Judgments: the frozen set plus pool `{pool['path']}` (content "
            f"`{pool['content_sha256'][:12]}`, depth {pool['depth']}), which adds "
            f"{pool['units_added']} units.",
            "",
        ]
        # A pool whose `_meta.vetting` says its grades were accepted as drafted
        # is disclosed here, so a reader of this report alone cannot mistake
        # them for owner-reviewed labels.
        if "accepted as drafted" in pool.get("vetting", ""):
            lines += [
                f"Qualification: the grades in `{pool['path']}` were accepted as "
                "drafted, not reviewed item by item by the owner. Results that "
                "depend on them are provisional.",
                "",
            ]
    lines += [
        "## Aggregates (answerable questions)",
        "",
        "| Metric | " + " | ".join(conds) + " |",
        "|---|" + "---|" * len(conds),
    ]
    metric_rows = [f"recall@{k}_{lvl}" for lvl in ("strict", "lenient") for k in M.KS]
    metric_rows += ["mrr_strict", "mrr_lenient", "ndcg@10"]
    # Rows that only pattern-query sets record (absent keys render as n/a,
    # so they are listed only when the first condition has them).
    extra = ["recall@50_strict", "recall@50_lenient", "precision@10_lenient"]
    metric_rows += [m for m in extra if agg[conds[0]].get(m) is not None]
    for m in metric_rows:
        lines.append(f"| {m} | " + " | ".join(_f(agg[c].get(m)) for c in conds) + " |")
    lines.append(
        "| empty result on answerable | "
        + " | ".join(
            f"{agg[c]['empty_on_answerable']}/{agg[c]['answerable_n']}" for c in conds
        )
        + " |"
    )
    lines.append(
        "| abstained on unanswerable | "
        + " | ".join(
            f"{agg[c]['abstained_on_unanswerable']}/{agg[c]['unanswerable_n']}"
            for c in conds
        )
        + " |"
    )
    lines += ["", "## Paired comparisons", ""]
    lines.append(
        "| Step | hit@10 lenient (only first / only second / exact McNemar p) "
        "| MRR strict diff [95% CI] | nDCG@10 diff [95% CI] |"
    )
    lines.append("|---|---|---|---|")
    for name, c in res["comparisons"].items():
        m, r, n = (
            c["hit@10_lenient_mcnemar"],
            c["mrr_strict_bootstrap"],
            c["ndcg@10_bootstrap"],
        )
        lines.append(
            f"| {name} | {m['a_only']} / {m['b_only']} / p={m['p_value']:.3f} "
            f"| {_f(r['mean_diff'])} [{_f(r['ci95'][0])}, {_f(r['ci95'][1])}] "
            f"| {_f(n['mean_diff'])} [{_f(n['ci95'][0])}, {_f(n['ci95'][1])}] |"
        )
    lines += ["", "## Recall@10 (lenient) by question type", ""]
    types = sorted(next(iter(res["by_type_recall@10_lenient"].values())))
    lines.append("| Type (n) | " + " | ".join(conds) + " |")
    lines.append("|---|" + "---|" * len(conds))
    for t in types:
        # Counts are the same for every condition; read them from one that ran.
        n = res["by_type_recall@10_lenient"][conds[0]][t]["n"]
        lines.append(
            f"| {t} ({n}) | "
            + " | ".join(
                _f(res["by_type_recall@10_lenient"][c][t]["mean"]) for c in conds
            )
            + " |"
        )
    if "by_family" in res:
        lines += ["", "## MRR strict / nDCG@10 by pattern family", ""]
        lines.append("| Family (n) | " + " | ".join(conds) + " |")
        lines.append("|---|" + "---|" * len(conds))
        for f, cell in res["by_family"][conds[0]].items():
            lines.append(
                f"| {f} ({cell['n']}) | "
                + " | ".join(
                    f"{_f(res['by_family'][c][f]['mrr_strict'])} / "
                    f"{_f(res['by_family'][c][f]['ndcg@10'])}"
                    for c in conds
                )
                + " |"
            )
    ba = res["b_abstention"]
    lines += [
        "",
        "## B abstention",
        "",
        f"Best separating bm25 threshold {_f(ba['fitted_threshold'])}, accuracy "
        f"{_f(ba['fitted_accuracy'])}. {ba['note']}.",
        "",
        "## Per question (strict MRR / lenient recall@10 / returned)",
        "",
        "| Question | Type | " + " | ".join(conds) + " |",
        "|---|---|" + "---|" * len(conds),
    ]
    for r in res["questions"]:
        cells = []
        for c in conds:
            x = r["conditions"][c]
            if r["answerable"]:
                cells.append(
                    f"{_f(x['mrr_strict'])} / {_f(x['recall@10_lenient'])} / {x['returned']}"
                )
            else:
                cells.append(
                    f"{'abstained' if x['abstained'] else 'returned'} {x['returned']}"
                )
        lines.append(
            f"| {r['id']} `{r['query']}` | {r['question_type']} | "
            + " | ".join(cells)
            + " |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pool", type=Path, action="append", default=[])
    parser.add_argument("--conditions", default=",".join(CONDITIONS))
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args(argv)
    res = run(args.pool, tuple(args.conditions.split(",")), args.questions)
    if (args.out / "results.json").exists():
        raise SystemExit(f"{args.out}/results.json exists; a run is never overwritten")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(
        json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.out / "report.md").write_text(report(res), encoding="utf-8")
    print(f"wrote {args.out}/results.json and report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
