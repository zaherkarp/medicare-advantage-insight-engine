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
    python -m ma_signal_monitor.research.news.pool --out evals/news/pool-<date>-c.yaml \
        --conditions C --exclude evals/news/pool-2026-11-29.yaml

A later pool for a new condition passes ``--exclude`` with every earlier pool,
so no story is judged twice. When only one new condition is pooled, every
story in the pool came from it, so that pool cannot be blind to condition.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from ma_signal_monitor.research.news import questions as Q
from ma_signal_monitor.research.news import snapshot as S
from ma_signal_monitor.research.news.questions import questions_sha256
from ma_signal_monitor.research.news.aliases import AliasTable
from ma_signal_monitor.research.news.retrievers import (
    BASE_CONDITIONS,
    FtsIndex,
    build_a0,
)

ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT = ROOT / "evals" / "news" / "snapshot"
QUESTIONS = ROOT / "evals" / "news" / "questions.yaml"
DEPTH = 10


class PoolError(Exception):
    """The pooled judgments are incomplete, unvetted or do not match their pool."""


def judged_stories(q: dict) -> set[str]:
    return {s for u in q["relevant"] for s in u["stories"]} | set(q["distractors"])


def pooled_stories(pools: list[dict]) -> dict[str, set[str]]:
    """Question id -> stories already judged in ``pools``."""
    out: dict[str, set[str]] = {}
    for pool in pools:
        for p in pool["questions"]:
            out.setdefault(p["id"], set()).update(j["story"] for j in p["judgments"])
    return out


def build_pool(
    depth: int = DEPTH,
    conditions: tuple[str, ...] | list[str] = BASE_CONDITIONS,
    exclude: list[dict] | tuple = (),
    questions: Path = QUESTIONS,
) -> dict:
    # ``questions`` is the frozen set to pool for; its hash is recorded below.
    data = Q.load_frozen(questions)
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
    earlier = pooled_stories(list(exclude))
    pooled = []
    for q in data["questions"]:
        if q["vetting"] == "rejected":
            continue
        returned = set()
        for c in conditions:
            returned.update(retr[c](q["query"])[:depth])
        unjudged = sorted(returned - judged_stories(q) - earlier.get(q["id"], set()))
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
            "conditions": list(conditions),
            "snapshot_sha256": manifest["sha256"],
            "questions_sha256": data["_meta"]["content_sha256"],
            "grades": {
                2: "directly answers",
                1: "related, partially answers",
                0: "not relevant",
            },
            "blind": "no condition recorded; stories sorted by id"
            if len(conditions) > 1
            else f"not blind: every story here was returned by {conditions[0]}; "
            "stories sorted by id",
            "excludes": [p["_meta"]["content_sha256"] for p in exclude],
            "unit_rule": "each newly judged story with grade 1 or 2 is its own unit",
        },
        "questions": pooled,
    }


def merged_units(
    questions: list[dict], pools: dict | list[dict]
) -> dict[str, list[dict]]:
    """Relevant units per question: the frozen units plus pooled grade 1 and 2.

    ``pools`` is one frozen pool or a list of them. A positive judgment with
    ``same_event_as`` is merged into the unit holding that story. A story judged in more
    than one pool, or already in the frozen set, is refused rather than
    counted twice.
    """
    if isinstance(pools, dict):
        pools = [pools]
    for pool in pools:
        meta = pool["_meta"]
        if not str(meta.get("status", "")).startswith("frozen"):
            raise PoolError("pooled judgments are not frozen")
        if meta.get("content_sha256") != questions_sha256(pool["questions"]):
            raise PoolError("pooled judgments changed since they were frozen")
    out = {}
    for q in questions:
        units = [dict(u) for u in q["relevant"]]
        seen = judged_stories(q)
        for pool in pools:
            for p in pool["questions"]:
                if p["id"] != q["id"]:
                    continue
                for j in p["judgments"]:
                    if j["grade"] not in (0, 1, 2):
                        raise PoolError(f"{q['id']}: {j['story']} has no grade")
                    if j["story"] in seen:
                        raise PoolError(f"{q['id']}: {j['story']} is judged twice")
                    seen.add(j["story"])
                    if j["grade"] > 0:
                        # ``same_event_as`` names a story already in a unit
                        # (frozen or pooled) that reports the same event; the
                        # pooled story joins that unit instead of becoming a
                        # new one, so an event still counts once. The grades
                        # must match: a join never changes a unit's grade.
                        target = j.get("same_event_as")
                        if target:
                            hit = [u for u in units if target in u["stories"]]
                            if len(hit) != 1 or hit[0]["grade"] != j["grade"]:
                                raise PoolError(
                                    f"{q['id']}: {j['story']} joins {target}, "
                                    "which is not one unit of the same grade"
                                )
                            hit[0]["stories"] = [*hit[0]["stories"], j["story"]]
                        else:
                            units.append({"stories": [j["story"]], "grade": j["grade"]})
        out[q["id"]] = units
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--depth", type=int, default=DEPTH)
    parser.add_argument("--conditions", default=",".join(BASE_CONDITIONS))
    parser.add_argument("--exclude", type=Path, action="append", default=[])
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    args = parser.parse_args(argv)
    exclude = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in args.exclude]
    pool = build_pool(
        args.depth, tuple(args.conditions.split(",")), exclude, args.questions
    )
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
