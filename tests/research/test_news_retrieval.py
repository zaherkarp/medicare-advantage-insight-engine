"""Tests for the news-track retrievers, metrics and evaluation runner.

Offline. Small hand-built fixtures pin the semantics; one end-to-end test
checks that the committed results reproduce from the committed snapshot and
question set.
"""

import json
from pathlib import Path

import pytest

from ma_signal_monitor.research.news import evaluate as E
from ma_signal_monitor.research.news import metrics as M
from ma_signal_monitor.research.news.retrievers import FtsIndex, build_a0, or_query
from ma_signal_monitor.research.news.snapshot import Story

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "experiments" / "news" / "2026-11-29-lexical" / "results.json"


def _raw(
    i, title, summary="", source="Becker's Payer Issues", category="uncategorized"
):
    return {
        "title": title,
        "summary": summary,
        "source": source,
        "category": category,
        "url": f"/story/{i:016x}.html",
        "date": "",
    }


def _story(i, title, summary=""):
    return Story(f"{i:016x}", title, summary, "src", "cat", "", None)


# --- A0: the deployed filter --------------------------------------------------


def test_a0_matches_substrings_inside_words():
    a0 = build_a0([_raw(1, "UnitedHealthcare cuts plans")])
    assert a0("health") == [f"{1:016x}"]


def test_a0_requires_every_term_and_searches_source_and_category():
    rows = [
        _raw(1, "Plan exits", source="Healthcare Dive"),
        _raw(2, "Plan exits", category="Policy / Regulatory Changes"),
        _raw(3, "Plan exits"),
    ]
    a0 = build_a0(rows)
    assert a0("plan dive") == [f"{1:016x}"]
    assert a0("exits regulatory") == [f"{2:016x}"]
    assert a0("plan nothing") == []


def test_a0_keeps_served_order_and_ignores_case_and_spacing():
    rows = [_raw(3, "Medicare news"), _raw(1, "More Medicare news")]
    assert build_a0(rows)("  MEDICARE   news ") == [f"{3:016x}", f"{1:016x}"]


def test_a0_empty_query_returns_nothing():
    assert build_a0([_raw(1, "anything")])("   ") == []


# --- FTS conditions -------------------------------------------------------------


@pytest.fixture
def index():
    return FtsIndex(
        [
            _story(0, "Humana dividend", "Humana declared a dividend."),
            _story(
                1,
                "Medicare Advantage plans",
                "Humana and Aetna Medicare Advantage plans.",
            ),
            _story(2, "Humana Humana Humana dividend dividend", ""),
            _story(3, "Unrelated", "Nothing here."),
        ]
    )


def test_a1u_and_a1_return_the_same_set(index):
    assert set(index.a1u("humana dividend")) == set(index.a1("humana dividend"))
    assert index.a1u("humana dividend") == [f"{0:016x}", f"{2:016x}"]  # served order


def test_a1_orders_by_bm25_not_served_order(index):
    assert index.a1("humana dividend")[0] == f"{2:016x}"


def test_prefix_matching(index):
    assert f"{1:016x}" in index.a1("medic advant")


def test_b_is_a_superset_of_a1(index):
    assert set(index.a1("humana dividend")) <= set(index.b("humana dividend"))
    assert f"{1:016x}" in index.b("humana dividend")


def test_queries_without_word_characters_return_nothing(index):
    assert index.a1("??") == [] and index.b("--") == [] and or_query("!!") == ""


def test_top_bm25_is_none_without_a_match(index):
    assert index.top_bm25("zzzz") is None
    assert index.top_bm25("humana") < 0


# --- Metrics ------------------------------------------------------------------------

UNITS = [
    {"stories": ["a", "b"], "grade": 2},  # two copies of one story
    {"stories": ["c"], "grade": 2},
    {"stories": ["d"], "grade": 1},
]


def test_a_unit_counts_once_at_its_first_rank():
    ranking = ["b", "a", "x", "c"]
    assert M.first_ranks(ranking, UNITS) == [1, 4, None]
    assert M.recall_at(ranking, UNITS, 2, "strict") == 0.5
    assert M.recall_at(ranking, UNITS, 4, "strict") == 1.0
    assert M.recall_at(ranking, UNITS, 4, "lenient") == pytest.approx(2 / 3)


def test_reciprocal_rank_levels():
    assert M.reciprocal_rank(["x", "d", "c"], UNITS, "strict") == pytest.approx(1 / 3)
    assert M.reciprocal_rank(["x", "d", "c"], UNITS, "lenient") == pytest.approx(1 / 2)
    assert M.reciprocal_rank(["x"], UNITS, "strict") == 0.0
    assert M.reciprocal_rank(["x"], [{"stories": ["d"], "grade": 1}], "strict") is None


def test_ndcg_credits_duplicates_once():
    perfect = M.ndcg_at(["a", "c", "d"], UNITS)
    with_dupe = M.ndcg_at(["a", "b", "c", "d"], UNITS)
    assert perfect == pytest.approx(1.0)
    assert with_dupe < perfect


def test_mcnemar_exact_known_values():
    assert M.mcnemar_exact([False] * 6, [True] * 6)["p_value"] == pytest.approx(0.03125)
    assert M.mcnemar_exact([True, False], [True, False])["p_value"] == 1.0


def test_paired_bootstrap_is_deterministic_and_zero_for_equal_inputs():
    a, b = [0.0, 1.0, 0.5], [1.0, 1.0, 0.5]
    assert M.paired_bootstrap(a, b) == M.paired_bootstrap(a, b)
    same = M.paired_bootstrap(a, a)
    assert same["mean_diff"] == 0 and same["ci95"] == [0, 0]


# --- End to end ---------------------------------------------------------------------


def test_committed_results_reproduce():
    committed = json.loads(RESULTS.read_text(encoding="utf-8"))
    fresh = E.run(conditions=committed["provenance"]["conditions"])
    assert (
        fresh["provenance"]["snapshot_sha256"]
        == committed["provenance"]["snapshot_sha256"]
    )
    assert (
        fresh["provenance"]["questions_sha256"]
        == committed["provenance"]["questions_sha256"]
    )
    for key in ("aggregate", "comparisons", "by_type_recall@10_lenient", "questions"):
        assert fresh[key] == committed[key], key
