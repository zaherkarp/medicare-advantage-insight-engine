"""Unit-level retrieval metrics and paired statistics (protocol §6).

A question's relevant set is a list of units; each unit is one or more story
ids with a grade (2 directly answers, 1 related). A unit counts once, at the
rank of the first of its stories to appear, so returning two copies of one
story earns nothing extra. Ranks are positions in the retriever's own list,
so duplicates still occupy the places they take.

"strict" counts grade-2 units only; "lenient" counts grade 1 or 2.

Float sums use ``math.fsum`` (exactly rounded) rather than ``sum``: Python
3.12 changed ``sum`` on floats to compensated summation, so the same inputs
gave results differing in the last digit on 3.11 and 3.13, and the committed
results stopped reproducing across the versions CI runs.
"""

from __future__ import annotations

import math
import random
from math import comb

KS = (1, 5, 10, 20)


def first_ranks(ranking: list[str], units: list[dict]) -> list[int | None]:
    """1-based rank at which each unit first appears, or None."""
    position = {}
    for i, sid in enumerate(ranking, start=1):
        position.setdefault(sid, i)
    out = []
    for unit in units:
        ranks = [position[s] for s in unit["stories"] if s in position]
        out.append(min(ranks) if ranks else None)
    return out


def _selected(units: list[dict], level: str) -> list[int]:
    floor = 2 if level == "strict" else 1
    return [i for i, u in enumerate(units) if u["grade"] >= floor]


def recall_at(
    ranking: list[str], units: list[dict], k: int, level: str
) -> float | None:
    """Share of the selected units found in the top k; None if none selected."""
    sel = _selected(units, level)
    if not sel:
        return None
    ranks = first_ranks(ranking, units)
    return sum(1 for i in sel if ranks[i] is not None and ranks[i] <= k) / len(sel)


def reciprocal_rank(ranking: list[str], units: list[dict], level: str) -> float | None:
    """1 / rank of the first selected unit found; 0 if none; None if none selected."""
    sel = _selected(units, level)
    if not sel:
        return None
    ranks = [r for i, r in enumerate(first_ranks(ranking, units)) if i in sel and r]
    return 1.0 / min(ranks) if ranks else 0.0


def precision_at(ranking: list[str], units: list[dict], k: int = 10) -> float | None:
    """Share of the top-k positions holding a story from a graded (1 or 2) unit.

    Each unit is credited once, at its first story, so a second copy of the
    same event does not raise precision. Divided by k even when fewer than k
    stories are returned, so an empty result scores 0. None with no units.
    """
    if not units:
        return None
    ranks = first_ranks(ranking, units)
    return sum(1 for r in ranks if r is not None and r <= k) / k


def ndcg_at(ranking: list[str], units: list[dict], k: int = 10) -> float | None:
    """Graded nDCG with gain = grade, each unit credited once at its first rank."""
    if not units:
        return None
    ranks = first_ranks(ranking, units)
    dcg = math.fsum(
        u["grade"] / math.log2(r + 1)
        for u, r in zip(units, ranks)
        if r is not None and r <= k
    )
    ideal = sorted((u["grade"] for u in units), reverse=True)[:k]
    idcg = math.fsum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else None


def mcnemar_exact(a_hits: list[bool], b_hits: list[bool]) -> dict:
    """Two-sided exact McNemar test on paired binary outcomes."""
    b_only = sum(1 for a, b in zip(a_hits, b_hits) if b and not a)
    a_only = sum(1 for a, b in zip(a_hits, b_hits) if a and not b)
    n = a_only + b_only
    if n == 0:
        p = 1.0
    else:
        tail = sum(comb(n, i) for i in range(0, min(a_only, b_only) + 1)) / 2**n
        p = min(1.0, 2 * tail)
    return {"a_only": a_only, "b_only": b_only, "discordant": n, "p_value": p}


def paired_bootstrap(
    a: list[float], b: list[float], *, resamples: int = 10000, seed: int = 20261129
) -> dict:
    """Mean difference (b - a) with a 95% percentile interval, resampling questions."""
    diffs = [y - x for x, y in zip(a, b)]
    n = len(diffs)
    if n == 0:
        return {"mean_diff": None, "ci95": [None, None], "n": 0}
    rng = random.Random(seed)
    means = sorted(
        math.fsum(rng.choice(diffs) for _ in range(n)) / n for _ in range(resamples)
    )
    lo = means[int(0.025 * resamples)]
    hi = means[int(0.975 * resamples) - 1]
    return {"mean_diff": math.fsum(diffs) / n, "ci95": [lo, hi], "n": n, "seed": seed}
