"""The four lexical conditions of the news track (protocol §4).

Each retriever takes a query and returns story ids in rank order. They are
built once per snapshot and are pure: same snapshot, same query, same list.

A0   The deployed site search, reproduced from the JavaScript in
     ``static_export.py``: lowercase, split on whitespace, keep a story only if
     every term is a substring of its title, summary, source and category, in
     the index's own (newest-first) order. It runs on the RAW served rows,
     syndication tails included, because that is what the site searches.
A1u  SQLite FTS5 over the cleaned title and summary, matched with the
     production query builder (``StateStore._fts_query``: quoted prefix terms
     joined by AND), returned in the same served order as A0. No ranking.
A1   The same match as A1u, ordered by FTS5's ``bm25()`` rank.
B    The same prefix terms joined by OR, ordered by ``bm25()``.
C    B's query plus acronym and alias expansions appended as OR'd phrases
     (``aliases.py``), ordered by ``bm25()``. B -> C changes only the added
     phrases; a query with no expansion returns exactly B's ranking.
D    C with the CMS glossary removed from the expansion table: only
     definitions the corpus states itself and the payer aliases. C -> D
     changes only the table's source. This rule was chosen AFTER C's
     per-question failures were seen (doc 03), so D's scores on the
     existing question sets are optimistic.
E    D with the payer aliases removed too: only definitions the corpus
     states itself. D -> E changes only the payer alias groups. Chosen after
     D's results were seen (doc 04), so equally optimistic.

A1u, A1 and B share one FTS5 index and one tokenizer (FTS5's default,
``unicode61``, as in production's ``stories_fts``), so A1u -> A1 changes only
the ordering and A1 -> B changes only the conjunction. A0 -> A1u changes the
fields, the match rule and the cleaning at once, and is reported as a combined
step (protocol §4).
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from ma_signal_monitor.research.news.aliases import AliasTable, phrase
from ma_signal_monitor.research.news.snapshot import Story, story_id
from ma_signal_monitor.storage import StateStore

CONDITIONS = ("A0", "A1u", "A1", "B", "C", "D", "E")
# The conditions of the first run and its pool, kept so committed results
# and pools reproduce exactly after later conditions were added.
BASE_CONDITIONS = ("A0", "A1u", "A1", "B")

Retriever = Callable[[str], list[str]]


@dataclass(frozen=True)
class _RawRow:
    item_id: str
    haystack: str  # title + summary + source + category, lowercased, as served


def a0_terms(query: str) -> list[str]:
    """The deployed search's terms: trimmed, lowercased, split on whitespace."""
    q = (query or "").strip().lower()
    return q.split() if q else []


def build_a0(raw_rows: list[dict]) -> Retriever:
    """The deployed substring-AND filter over the raw served rows."""
    rows = [
        _RawRow(
            story_id(r["url"]),
            " ".join(
                [
                    r.get("title") or "",
                    r.get("summary") or "",
                    r.get("source") or "",
                    r.get("category") or "",
                ]
            ).lower(),
        )
        for r in raw_rows
    ]

    def search(query: str) -> list[str]:
        terms = a0_terms(query)
        if not terms:
            return []
        return [r.item_id for r in rows if all(t in r.haystack for t in terms)]

    return search


def or_query(query: str) -> str:
    """The production prefix terms, joined by OR instead of AND."""
    return " OR ".join(f'"{t}"*' for t in re.findall(r"\w+", query))


class FtsIndex:
    """In-memory FTS5 index over cleaned stories; rowid is the served position."""

    def __init__(
        self,
        stories: list[Story],
        aliases: AliasTable | None = None,
        d_aliases: AliasTable | None = None,
        e_aliases: AliasTable | None = None,
    ):
        # ``aliases`` serves condition C, ``d_aliases`` condition D. Each is
        # built only when its condition runs, so older runs pay nothing.
        self.aliases = aliases
        self.d_aliases = d_aliases
        self.e_aliases = e_aliases
        self._conn = sqlite3.connect(":memory:")
        self._conn.execute(
            "CREATE VIRTUAL TABLE docs USING fts5(item_id UNINDEXED, title, summary)"
        )
        self._conn.executemany(
            "INSERT INTO docs(rowid, item_id, title, summary) VALUES (?, ?, ?, ?)",
            [(i, s.item_id, s.title, s.summary) for i, s in enumerate(stories)],
        )
        self._conn.commit()

    def _run(self, match: str, order: str) -> list[str]:
        if not match:
            return []
        rows = self._conn.execute(
            f"SELECT item_id FROM docs WHERE docs MATCH ? ORDER BY {order}", (match,)
        ).fetchall()
        return [r[0] for r in rows]

    def a1u(self, query: str) -> list[str]:
        return self._run(StateStore._fts_query(query), "rowid")

    def a1(self, query: str) -> list[str]:
        return self._run(StateStore._fts_query(query), "rank, rowid")

    def b(self, query: str) -> list[str]:
        return self._run(or_query(query), "rank, rowid")

    @staticmethod
    def _expanded(query: str, table: AliasTable) -> str:
        parts = [or_query(query)] + [phrase(p) for p in table.expansions(query)]
        return " OR ".join(p for p in parts if p)

    def c_query(self, query: str) -> str:
        """B's match expression with each expansion OR'd on as a phrase."""
        if self.aliases is None:
            raise ValueError("condition C needs an AliasTable")
        return self._expanded(query, self.aliases)

    def c(self, query: str) -> list[str]:
        return self._run(self.c_query(query), "rank, rowid")

    def d_query(self, query: str) -> str:
        """C's construction over the corpus-only table (no CMS glossary)."""
        if self.d_aliases is None:
            raise ValueError("condition D needs a corpus-only AliasTable")
        return self._expanded(query, self.d_aliases)

    def d(self, query: str) -> list[str]:
        return self._run(self.d_query(query), "rank, rowid")

    def e_query(self, query: str) -> str:
        """C's construction over corpus definitions only (no glossary, no payers)."""
        if self.e_aliases is None:
            raise ValueError("condition E needs a corpus-definitions-only AliasTable")
        return self._expanded(query, self.e_aliases)

    def e(self, query: str) -> list[str]:
        return self._run(self.e_query(query), "rank, rowid")

    def top_bm25(self, query: str) -> float | None:
        """B's best score (FTS5 ``rank``: more negative is better); None if no match."""
        match = or_query(query)
        if not match:
            return None
        row = self._conn.execute(
            "SELECT min(rank) FROM docs WHERE docs MATCH ?", (match,)
        ).fetchone()
        return row[0]


def build_all(raw_rows: list[dict], stories: list[Story]) -> dict[str, Retriever]:
    """Every condition over one snapshot, keyed by condition id."""
    index = FtsIndex(
        stories,
        AliasTable.build(stories),
        AliasTable.build(stories, glossary=None),
        AliasTable.build(stories, glossary=None, payer_aliases=False),
    )
    return {
        "A0": build_a0(raw_rows),
        "A1u": index.a1u,
        "A1": index.a1,
        "B": index.b,
        "C": index.c,
        "D": index.d,
        "E": index.e,
    }
