"""Tests for the news-track judging pool (research/news/pool.py)."""

import copy
from pathlib import Path

import pytest
import yaml

from ma_signal_monitor.research.news import pool as P
from ma_signal_monitor.research.news.questions import questions_sha256

ROOT = Path(__file__).resolve().parents[2]
POOL = ROOT / "evals" / "news" / "pool-2026-11-29.yaml"
QUESTIONS = ROOT / "evals" / "news" / "questions.yaml"


@pytest.fixture(scope="module")
def pool():
    return yaml.safe_load(POOL.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def questions():
    return yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))["questions"]


def test_committed_pool_matches_a_fresh_build(pool):
    fresh = P.build_pool()
    assert fresh["_meta"]["questions_sha256"] == pool["_meta"]["questions_sha256"]
    assert fresh["_meta"]["snapshot_sha256"] == pool["_meta"]["snapshot_sha256"]
    assert [
        (q["id"], [j["story"] for j in q["judgments"]]) for q in fresh["questions"]
    ] == [(q["id"], [j["story"] for j in q["judgments"]]) for q in pool["questions"]]


def test_pool_never_contains_an_already_judged_story(pool, questions):
    by_id = {q["id"]: q for q in questions}
    for p in pool["questions"]:
        judged = P.judged_stories(by_id[p["id"]])
        assert not judged & {j["story"] for j in p["judgments"]}, p["id"]


def test_pool_is_blind_and_sorted(pool):
    for p in pool["questions"]:
        stories = [j["story"] for j in p["judgments"]]
        assert stories == sorted(stories), p["id"]
        for j in p["judgments"]:
            assert set(j) == {"story", "grade", "reason"}, p["id"]


def test_every_pooled_story_is_graded_with_a_reason(pool):
    for p in pool["questions"]:
        for j in p["judgments"]:
            assert j["grade"] in (0, 1, 2), (p["id"], j["story"])
            assert isinstance(j["reason"], str) and j["reason"].strip(), (
                p["id"],
                j["story"],
            )


def test_committed_pool_is_frozen_and_unchanged(pool):
    assert pool["_meta"]["status"].startswith("frozen")
    assert pool["_meta"]["content_sha256"] == questions_sha256(pool["questions"])


def test_merged_units_add_only_positive_grades(pool, questions):
    merged = P.merged_units(questions, pool)
    by_id = {q["id"]: q for q in questions}
    for p in pool["questions"]:
        positive = [j for j in p["judgments"] if j["grade"] > 0]
        assert len(merged[p["id"]]) == len(by_id[p["id"]]["relevant"]) + len(positive)


def test_merged_units_refuse_an_unfrozen_or_edited_pool(pool, questions):
    draft = copy.deepcopy(pool)
    draft["_meta"]["status"] = "draft, pending owner vetting; not frozen"
    with pytest.raises(P.PoolError, match="not frozen"):
        P.merged_units(questions, draft)
    edited = copy.deepcopy(pool)
    edited["questions"][0]["judgments"][0]["grade"] = 2
    with pytest.raises(P.PoolError, match="changed"):
        P.merged_units(questions, edited)


# --- Pooled scoring (evaluate --pool) ----------------------------------------


@pytest.fixture(scope="module")
def runs():
    from ma_signal_monitor.research.news import evaluate as E

    from ma_signal_monitor.research.news.retrievers import BASE_CONDITIONS

    return (
        E.run(conditions=BASE_CONDITIONS),
        E.run(POOL, conditions=BASE_CONDITIONS),
    )


def test_pooled_run_changes_judgments_not_rankings(runs):
    frozen, pooled = runs
    for f, p in zip(frozen["questions"], pooled["questions"], strict=True):
        assert f["id"] == p["id"]
        for c in f["conditions"]:
            assert f["conditions"][c]["top"] == p["conditions"][c]["top"]
            assert f["conditions"][c]["returned"] == p["conditions"][c]["returned"]


def test_pooled_run_records_its_pool(runs, pool):
    frozen, pooled = runs
    assert frozen["provenance"]["pools"] == []
    (prov,) = pooled["provenance"]["pools"]
    assert prov["content_sha256"] == pool["_meta"]["content_sha256"]
    assert prov["units_added"] == sum(
        1 for p in pool["questions"] for j in p["judgments"] if j["grade"] > 0
    )


def test_pooled_run_refuses_a_pool_from_another_question_set(tmp_path, pool):
    from ma_signal_monitor.research.news import evaluate as E

    other = copy.deepcopy(pool)
    other["_meta"]["questions_sha256"] = "0" * 64
    path = tmp_path / "pool.yaml"
    path.write_text(yaml.safe_dump(other, sort_keys=False), encoding="utf-8")
    with pytest.raises(P.PoolError, match="different question set"):
        E.run(path, conditions=("B",))


def test_committed_pooled_results_reproduce(runs):
    import json

    committed = json.loads(
        (
            ROOT / "experiments" / "news" / "2026-11-30-lexical-pooled" / "results.json"
        ).read_text(encoding="utf-8")
    )
    _, fresh = runs
    for key in ("snapshot_sha256", "questions_sha256"):
        assert fresh["provenance"][key] == committed["provenance"][key], key
    # The committed run predates multiple pools and recorded its one pool as "pool".
    assert fresh["provenance"]["pools"] == [committed["provenance"]["pool"]]
    for key in ("aggregate", "comparisons", "by_type_recall@10_lenient", "questions"):
        assert fresh[key] == committed[key], key


def test_pooled_run_accepts_a_pool_outside_the_checkout(tmp_path, runs):
    from ma_signal_monitor.research.news import evaluate as E

    outside = tmp_path / "pool.yaml"
    outside.write_bytes(POOL.read_bytes())
    from ma_signal_monitor.research.news.retrievers import BASE_CONDITIONS

    res = E.run(outside, conditions=BASE_CONDITIONS)
    assert res["provenance"]["pools"][0]["path"] == outside.resolve().as_posix()
    assert res["aggregate"] == runs[1]["aggregate"]


# --- The condition C pool --------------------------------------------------------

POOL_C = ROOT / "evals" / "news" / "pool-2026-11-30-c.yaml"


def test_c_pool_rebuilds_and_excludes_every_earlier_judgment(pool, questions):
    c_pool = yaml.safe_load(POOL_C.read_text(encoding="utf-8"))
    fresh = P.build_pool(conditions=("C",), exclude=[pool])
    assert [
        (q["id"], [j["story"] for j in q["judgments"]]) for q in fresh["questions"]
    ] == [(q["id"], [j["story"] for j in q["judgments"]]) for q in c_pool["questions"]]
    assert c_pool["_meta"]["excludes"] == [pool["_meta"]["content_sha256"]]
    assert c_pool["_meta"]["blind"].startswith("not blind")
    earlier = P.pooled_stories([pool])
    by_id = {q["id"]: q for q in questions}
    for q in c_pool["questions"]:
        mine = {j["story"] for j in q["judgments"]}
        assert not mine & earlier.get(q["id"], set()), q["id"]
        assert not mine & P.judged_stories(by_id[q["id"]]), q["id"]


def test_merged_units_refuse_a_story_judged_in_two_pools(pool, questions):
    twice = copy.deepcopy(pool)
    twice["_meta"]["content_sha256"] = questions_sha256(twice["questions"])
    with pytest.raises(P.PoolError, match="judged twice"):
        P.merged_units(questions, [pool, twice])


def test_committed_c_results_reproduce():
    """The committed C run re-scores to the same numbers from both frozen pools."""
    import json

    from ma_signal_monitor.research.news import evaluate as E

    committed = json.loads(
        (
            ROOT / "experiments" / "news" / "2026-12-06-lexical-c" / "results.json"
        ).read_text(encoding="utf-8")
    )
    # Reproduce with the conditions and pools the run recorded, so a later
    # change to the defaults cannot silently change what is compared.
    pools = [ROOT / p["path"] for p in committed["provenance"]["pools"]]
    fresh = E.run(pools, conditions=tuple(committed["provenance"]["conditions"]))
    for key in ("snapshot_sha256", "questions_sha256", "pools", "conditions"):
        assert fresh["provenance"][key] == committed["provenance"][key], key
    for key in ("aggregate", "comparisons", "by_type_recall@10_lenient", "questions"):
        assert fresh[key] == committed[key], key


def test_report_renders_for_a_condition_subset_without_a0():
    """report() must not assume A0 ran: a B and C run renders every section."""
    from ma_signal_monitor.research.news import evaluate as E

    res = E.run(
        [POOL, ROOT / "evals" / "news" / "pool-2026-11-30-c.yaml"],
        conditions=("B", "C"),
    )
    text = E.report(res)
    assert "## Recall@10 (lenient) by question type" in text
    assert "| A0 |" not in text


def test_evaluator_and_pool_refuse_an_unfrozen_question_file(tmp_path):
    """--questions only accepts a frozen set: a draft file is refused before scoring."""
    from ma_signal_monitor.research.news import evaluate as E
    from ma_signal_monitor.research.news import pool as Pmod
    from ma_signal_monitor.research.news.questions import QuestionSetError

    draft = tmp_path / "draft.yaml"
    draft.write_text(
        "_meta: {status: 'draft, pending owner vetting'}\nquestions: []\n",
        encoding="utf-8",
    )
    with pytest.raises(QuestionSetError):
        E.run(conditions=("B",), questions=draft)
    with pytest.raises(QuestionSetError):
        Pmod.build_pool(conditions=("B",), questions=draft)


@pytest.mark.parametrize(
    "run_dir",
    [
        "2026-12-20-short-frozen",
        "2026-12-20-short-pooled",
        "2026-12-22-short-d",
        "2026-12-22-lexical-d",
        "2026-12-22-short-e",
        "2026-12-22-lexical-e",
        "2026-12-24-heldout-frozen",
        "2026-12-24-heldout-pooled",
        "2026-12-24-pattern-frozen",
        "2026-12-24-pattern-pooled",
    ],
)
def test_committed_short_runs_reproduce(run_dir):
    """The committed short-query runs re-score to the same numbers from what they recorded."""
    import json

    from ma_signal_monitor.research.news import evaluate as E

    committed = json.loads(
        (ROOT / "experiments" / "news" / run_dir / "results.json").read_text(
            encoding="utf-8"
        )
    )
    prov = committed["provenance"]
    fresh = E.run(
        [ROOT / p["path"] for p in prov["pools"]],
        conditions=tuple(prov["conditions"]),
        questions=ROOT / prov["questions_path"],
    )
    for key in (
        "snapshot_sha256",
        "questions_sha256",
        "questions_path",
        "pools",
        "conditions",
    ):
        assert fresh["provenance"][key] == prov[key], key
    for key in ("aggregate", "comparisons", "by_type_recall@10_lenient", "questions"):
        assert fresh[key] == committed[key], key


def test_report_discloses_a_pool_accepted_as_drafted():
    """A pool whose vetting note says accepted as drafted is named in the report."""
    from ma_signal_monitor.research.news import evaluate as E

    short_pool = ROOT / "evals" / "news" / "pool-2026-12-20-short.yaml"
    res = E.run(
        [short_pool],
        conditions=("A0", "B"),
        questions=ROOT / "evals" / "news" / "questions-short.yaml",
    )
    assert "accepted as drafted" in res["provenance"]["pools"][0]["vetting"]
    assert "Qualification:" in E.report(res)
    # Negative control: the same run with the vetting status removed renders
    # no qualification, so the line is driven by the pool, not hard-coded.
    del res["provenance"]["pools"][0]["vetting"]
    assert "Qualification:" not in E.report(res)


def test_condition_d_uses_corpus_definitions_only():
    """D drops the CMS glossary: no CMS-internal senses, corpus senses kept."""
    from ma_signal_monitor.research.news import evaluate as E
    from ma_signal_monitor.research.news import snapshot as S
    from ma_signal_monitor.research.news.aliases import AliasTable

    stories = S.load_corpus(E.SNAPSHOT)
    c_table = AliasTable.build(stories)
    d_table = AliasTable.build(stories, glossary=None)
    # Negative control: C does carry the glossary's wrong sense for AI.
    assert "Audit Intermediary" in c_table.expansions("AI prior authorization")
    assert "Audit Intermediary" not in d_table.expansions("AI prior authorization")
    # The corpus's own definition survives in D.
    assert "Affordable Care Act" in d_table.expansions("ACA subsidies")
    assert "Amputee Coalition of America" not in d_table.expansions("ACA subsidies")


def test_condition_e_drops_payer_aliases():
    """E keeps corpus definitions but no payer alias groups; D is the control."""
    from ma_signal_monitor.research.news import evaluate as E
    from ma_signal_monitor.research.news import snapshot as S
    from ma_signal_monitor.research.news.aliases import AliasTable

    stories = S.load_corpus(E.SNAPSHOT)
    d_table = AliasTable.build(stories, glossary=None)
    e_table = AliasTable.build(stories, glossary=None, payer_aliases=False)
    assert "WellCare" in d_table.expansions("Centene CHOICE")
    assert "WellCare" not in e_table.expansions("Centene CHOICE")
    assert "Affordable Care Act" in e_table.expansions("ACA subsidies")


def test_precision_at_counts_each_unit_once():
    """Two copies of one event earn one hit; an empty ranking scores 0."""
    from ma_signal_monitor.research.news import metrics as M

    units = [{"stories": ["a", "a2"], "grade": 2}, {"stories": ["b"], "grade": 1}]
    assert M.precision_at(["a", "a2", "x", "b"], units, 4) == 0.5
    assert M.precision_at([], units, 10) == 0.0
    assert M.precision_at(["a"], [], 10) is None


def test_heldout_and_pattern_sets_are_frozen_and_scored_by_family():
    """The new sets load as frozen; the held-out run reports pattern families."""
    from ma_signal_monitor.research.news import evaluate as E
    from ma_signal_monitor.research.news import questions as Q

    pat = Q.load_frozen(ROOT / "evals" / "news" / "questions-pattern.yaml")
    assert len(pat["questions"]) == 8
    res = E.run(
        conditions=("B",), questions=ROOT / "evals" / "news" / "questions-heldout.yaml"
    )
    fam = res["by_family"]["B"]
    assert sum(v["n"] for v in fam.values()) == 37
    assert "pattern family" in E.report(res)


def test_same_event_as_joins_an_existing_unit():
    # A pooled story that reports an event already in a unit joins that unit
    # (so the event still counts once); a target that is not one unit of the
    # same grade is refused rather than silently becoming a new unit.
    q = {"id": "q1", "relevant": [{"stories": ["a"], "grade": 2}], "distractors": []}

    def pool(j):
        qs = [{"id": "q1", "judgments": [j]}]
        return {
            "_meta": {"status": "frozen", "content_sha256": questions_sha256(qs)},
            "questions": qs,
        }

    out = P.merged_units([q], pool({"story": "b", "grade": 2, "same_event_as": "a"}))
    assert out["q1"] == [{"stories": ["a", "b"], "grade": 2}]
    with pytest.raises(P.PoolError):
        P.merged_units([q], pool({"story": "b", "grade": 1, "same_event_as": "a"}))
