"""Build the judging pool for the news track and load pooled judgments.

The frozen question set (evals/news/questions.yaml) was judged by reading
titles, so its relevant sets can miss stories. Pooling is the standard fix:
take every condition's top ``depth`` results for each scored question, drop
the stories the frozen set already judged (relevant units and distractors),
and judge what is left. The pool records no condition, and stories are sorted
by id, so a judge cannot tell which method returned a story.

Pooled judgments live in a separate, dated file next to the frozen one and
never edit it. :func:`merged_units` combines the two for scoring: each newly
judged story with grade 1 or 2 becomes its own unit, and grade 0 adds nothing.

Usage::

    python -m ma_signal_monitor.research.news.pool --out evals/news/pool-<date>.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from ma_signal_monitor.research.news import questions as Q
from ma_signal_monitor.research.news import snapshot as S
from ma_signal_monitor.research.news.questions import questions_sha256
from ma_signal_monitor.research.news.retrievers import CONDITIONS, FtsIndex, build_a0

ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT = ROOT / "evals" / "news" / "snapshot"
QUESTIONS = ROOT / "evals" / "news" / "questions.yaml"
DEPTH = 10


class PoolError(Exception):
    """The pooled judgments are incomplete, unvetted or do not match their pool."""


def judged_stories(q: dict) -> set[str]:
    return {s for u in q["relevant"] for s in u["stories"]} | set(q["distractors"])


def build_pool(depth: int = DEPTH) -> dict:
    data = Q.load_frozen(QUESTIONS)
    manifest = S.read_manifest(SNAPSHOT)
    raw = S.load_raw(SNAPSHOT, manifest)
    index = FtsIndex(S.load_corpus(SNAPSHOT))
    retr = {"A0": build_a0(raw), "A1u": index.a1u, "A1": index.a1, "B": index.b}
    pooled = []
    for q in data["questions"]:
        if q["vetting"] == "rejected":
            continue
        returned = set()
        for c in CONDITIONS:
            returned.update(retr[c](q["query"])[:depth])
        unjudged = sorted(returned - judged_stories(q))
        pooled.append(
            {
                "id": q["id"],
                "query": q["query"],
                "judgments": [
                    {"story": s, "grade": None, "reason": None} for s in unjudged
                ],
            }
        )
    return {
        "_meta": {
            "status": "draft, pending owner vetting; not frozen",
            "depth": depth,
            "conditions": list(CONDITIONS),
            "snapshot_sha256": manifest["sha256"],
            "questions_sha256": data["_meta"]["content_sha256"],
            "grades": {
                2: "directly answers",
                1: "related, partially answers",
                0: "not relevant",
            },
            "blind": "no condition recorded; stories sorted by id",
            "unit_rule": "each newly judged story with grade 1 or 2 is its own unit",
        },
        "questions": pooled,
    }


def merged_units(questions: list[dict], pool: dict) -> dict[str, list[dict]]:
    """Relevant units per question: the frozen units plus pooled grade 1 and 2."""
    meta = pool["_meta"]
    if not str(meta.get("status", "")).startswith("frozen"):
        raise PoolError("pooled judgments are not frozen")
    if meta.get("content_sha256") != questions_sha256(pool["questions"]):
        raise PoolError("pooled judgments changed since they were frozen")
    extra = {p["id"]: p["judgments"] for p in pool["questions"]}
    out = {}
    for q in questions:
        units = [dict(u) for u in q["relevant"]]
        for j in extra.get(q["id"], []):
            if j["grade"] not in (0, 1, 2):
                raise PoolError(f"{q['id']}: {j['story']} has no grade")
            if j["grade"] > 0:
                units.append({"stories": [j["story"]], "grade": j["grade"]})
        out[q["id"]] = units
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--depth", type=int, default=DEPTH)
    args = parser.parse_args(argv)
    pool = build_pool(args.depth)
    if args.out.exists():
        raise PoolError(f"{args.out} exists; a pool is never overwritten")
    args.out.write_text(
        yaml.safe_dump(pool, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )
    n = sum(len(p["judgments"]) for p in pool["questions"])
    print(
        f"wrote {args.out}: {n} unjudged stories across {len(pool['questions'])} questions"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
