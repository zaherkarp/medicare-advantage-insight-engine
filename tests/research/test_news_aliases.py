"""Tests for acronym and alias expansion (research/news/aliases.py, condition C)."""

import json
from pathlib import Path

import pytest

from ma_signal_monitor.research.news import aliases as A
from ma_signal_monitor.research.news.retrievers import FtsIndex
from ma_signal_monitor.research.news.snapshot import Story

ROOT = Path(__file__).resolve().parents[2]

PAGE = """
<table class="cols-2"><tbody>
<tr> <td headers="view-title-table-column" class="views-field">QBP </td>
<td headers="view-body-table-column" class="views-field"><span>Quality Bonus Payment&nbsp;<br>
A longer description that is not part of the term.</span></td> </tr>
<tr> <td headers="view-title-table-column" class="views-field">ABA </td>
<td headers="view-body-table-column" class="views-field">American Bar Association</td> </tr>
</tbody></table>
"""


def _story(i, title, summary=""):
    return Story(f"{i:016x}", title, summary, "src", "cat", "", None)


# --- Glossary extraction and pinning -------------------------------------------


def test_extract_takes_the_first_line_of_the_term():
    assert A.extract_glossary_page(PAGE) == [
        {"acronym": "QBP", "term": "Quality Bonus Payment"},
        {"acronym": "ABA", "term": "American Bar Association"},
    ]


def test_build_glossary_is_order_independent_and_hashed(tmp_path):
    (tmp_path / "page-001.html").write_text(PAGE, encoding="utf-8")
    (tmp_path / "page-000.html").write_text(PAGE, encoding="utf-8")
    doc = A.build_glossary(sorted(tmp_path.glob("page-*.html")), "2026-11-30T00:00:00Z")
    assert doc["_meta"]["entries"] == 2  # duplicates across pages collapse
    assert [e["acronym"] for e in doc["entries"]] == ["ABA", "QBP"]
    path = tmp_path / "glossary.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert A.load_glossary(path) == {
        "ABA": {"American Bar Association"},
        "QBP": {"Quality Bonus Payment"},
    }


def test_load_glossary_refuses_an_edited_file(tmp_path):
    doc = A.build_glossary([], "2026-11-30T00:00:00Z")
    doc["entries"].append({"acronym": "QBP", "term": "Quietly Added"})
    path = tmp_path / "glossary.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(A.AliasError, match="changed"):
        A.load_glossary(path)


def test_committed_glossary_verifies():
    table = A.load_glossary()
    meta = json.loads(A.GLOSSARY.read_text(encoding="utf-8"))["_meta"]
    assert sum(len(v) for v in table.values()) == meta["entries"]
    assert meta["source"] == A.GLOSSARY_URL


# --- Corpus definitions ----------------------------------------------------------


def test_corpus_definitions_trim_to_the_spelled_long_form():
    stories = [
        _story(1, "A report from the Government Accountability Office (GAO) said"),
        _story(2, "Rules for Medicare Advantage Organizations (MAOs)"),
        _story(3, "Something Unrelated (XYZ)"),
        _story(4, "The Centers for Medicare & Medicaid Services (CMS) said"),
    ]
    defs = A.corpus_definitions(stories)
    assert defs["GAO"] == {"Government Accountability Office"}
    assert defs["MAO"] == {"Medicare Advantage Organizations"}
    assert "XYZ" not in defs  # initials never spell it, so it is dropped
    # Strict initials: "Centers for Medicare & Medicaid Services" spells CMMS,
    # so the corpus rule drops CMS rather than guess. The glossary covers it.
    assert "CMS" not in defs


# --- Expansion rules -------------------------------------------------------------


@pytest.fixture
def table():
    return A.AliasTable(
        acronyms={"QBP": {"Quality Bonus Payment"}, "MA": {"Medicare Advantage"}},
        groups=[("Elevance", "Anthem"), ("UnitedHealthcare", "UnitedHealth", "UHC")],
    )


def test_acronyms_expand_case_sensitively(table):
    assert table.expansions("QBP spending 2026") == ["Quality Bonus Payment"]
    assert table.expansions("qbp spending") == []
    assert table.expansions("ma plan news") == []


def test_payer_aliases_expand_to_their_group(table):
    assert table.expansions("Anthem risk adjustment case") == ["Elevance"]
    assert table.expansions("UnitedHealth audit") == ["UHC", "UnitedHealthcare"]


def test_text_already_in_the_query_is_not_added(table):
    assert table.expansions("MA Medicare Advantage news") == []


def test_c_adds_phrases_to_b_and_equals_b_without_expansions(table):
    index = FtsIndex(
        [
            _story(0, "Quality Bonus Payment spending rises"),
            _story(1, "Spending on plans in 2026"),
            _story(2, "Unrelated"),
        ],
        table,
    )
    assert (
        index.c_query("QBP spending")
        == '"QBP"* OR "spending"* OR "Quality Bonus Payment"'
    )
    assert f"{0:016x}" in index.c("QBP 2026")
    assert f"{0:016x}" not in index.b("QBP 2026")
    assert index.c("spending 2026") == index.b("spending 2026")


def test_c_without_a_table_is_refused():
    with pytest.raises(ValueError, match="AliasTable"):
        FtsIndex([_story(0, "x")]).c("x")
