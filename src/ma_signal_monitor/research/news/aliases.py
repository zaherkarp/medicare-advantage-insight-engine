"""Acronym and alias expansion for the news track (condition C, protocol §4).

The expansion table is assembled mechanically from three sources, none of
which was written with the evaluation questions in view:

1. **The CMS public glossary** (``https://www.cms.gov/acronyms``), pinned as
   ``evals/news/aliases/cms-glossary-<date>.json``. Every acronym and term it
   lists is kept; nothing is curated, because choosing entries after seeing
   which questions fail would tune the table to the questions.
2. **The production payer aliases** (``ma_signal_monitor.payers``), written
   for the site's payer pages long before this track existed. A query naming
   one alias of a group is expanded with the group's other aliases.
3. **Definitions the corpus states itself**, such as "Centers for Medicare &
   Medicaid Services (CMS)", found in the snapshot's titles and summaries.

Expansion is query-side only and only adds terms: the original query's
prefix terms are kept exactly as condition B builds them, and every expansion
is appended as a quoted FTS5 phrase joined by OR. So B -> C changes one thing,
the extra phrases.

An acronym in a query is matched case-sensitively against the glossary and
corpus keys (they are upper case), so ordinary lower-case words such as "ma"
or "plan" never trigger an expansion. Payer aliases are matched
case-insensitively as whole words, as the production scorer does.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ma_signal_monitor.payers import PAYER_GROUPS
from ma_signal_monitor.research.news.snapshot import Story

ROOT = Path(__file__).resolve().parents[4]
GLOSSARY = ROOT / "evals" / "news" / "aliases" / "cms-glossary-2026-11-30.json"

# "Long Form Words (ABBR)": a run of capitalised words, optionally joined by
# short function words, directly followed by a parenthesised acronym.
_DEFINITION = re.compile(
    r"((?:[A-Z][\w&'.-]*\s+(?:(?:of|and|for|the|&)\s+)?){1,10})\(([A-Z][A-Za-z&]{1,9})\)"
)
_JOINERS = {"of", "and", "for", "the", "&"}
_ACRONYM_TOKEN = re.compile(r"\b[A-Z][A-Z0-9&-]{1,11}\b")
_WORD = re.compile(r"\w+")
_PAREN = re.compile(r"\([^)]*\)")


class AliasError(Exception):
    """The pinned glossary is missing, altered or malformed."""


def _initials(words: list[str]) -> str:
    return "".join(w[0].upper() for w in words if w.lower() not in _JOINERS)


def corpus_definitions(stories: list[Story]) -> dict[str, set[str]]:
    """Acronym -> long forms the corpus itself defines.

    The long form is trimmed from the left to the shortest run of words whose
    initials spell the acronym (letters only, so "MAOs" matches "MAO"). A
    candidate whose initials never spell it is dropped rather than guessed.
    """
    out: dict[str, set[str]] = {}
    for s in stories:
        for text in (s.title, s.summary):
            for m in _DEFINITION.finditer(text or ""):
                words = m.group(1).split()
                abbr = m.group(2)
                # A plural acronym ("MAOs", "PBMs") is keyed and spelled singular.
                if abbr.endswith("s") and abbr[:-1].isupper():
                    abbr = abbr[:-1]
                letters = re.sub(r"[^A-Z]", "", abbr)
                for start in range(len(words) - 1, -1, -1):
                    tail = words[start:]
                    if words[start].lower() in _JOINERS:
                        continue
                    if _initials(tail) == letters:
                        out.setdefault(abbr, set()).add(" ".join(tail))
                        break
    return out


GLOSSARY_URL = "https://www.cms.gov/acronyms"
_ROW = re.compile(
    r'<td headers="view-title-table-column"[^>]*>(.*?)</td>\s*'
    r'<td headers="view-body-table-column"[^>]*>(.*?)</td>\s*</tr>\s*'
    r'(?=<tr>\s*<td headers="view-title|</tbody>)',
    re.S,
)


def _clean(fragment: str) -> list[str]:
    text = re.sub(r"<br\s*/?>", "\n", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("\xa0", " ")
    return [" ".join(line.split()) for line in text.split("\n") if line.strip()]


def extract_glossary_page(page_html: str) -> list[dict]:
    """(acronym, term) rows from one glossary page; the term is its first line."""
    rows = []
    for acr, body in _ROW.findall(page_html):
        acronym = " ".join(_clean(acr))
        lines = _clean(body)
        if acronym and lines:
            rows.append({"acronym": acronym, "term": lines[0]})
    return rows


def _entries_sha256(entries: list[dict]) -> str:
    blob = json.dumps(
        entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_glossary(pages: list[Path], fetched_at: str) -> dict:
    """The pinned glossary document from raw page files.

    Entries are deduplicated and sorted, so the document depends only on what
    the glossary lists, not on how its pages happened to be ordered.
    """
    entries: set[tuple[str, str]] = set()
    page_hashes = []
    for path in pages:
        raw = path.read_bytes()
        page_hashes.append(
            {"page": path.name, "sha256": hashlib.sha256(raw).hexdigest()}
        )
        for row in extract_glossary_page(raw.decode("utf-8", errors="replace")):
            entries.add((row["acronym"], row["term"]))
    listed = [{"acronym": a, "term": term} for a, term in sorted(entries)]
    return {
        "_meta": {
            "source": GLOSSARY_URL,
            "fetched_at": fetched_at,
            "pages": len(pages),
            "page_sha256": page_hashes,
            "entries": len(listed),
            "entries_sha256": _entries_sha256(listed),
            "rule": "every row kept; acronym from the first column, term from the first "
            "line of the second; deduplicated and sorted; nothing curated",
            "raw_pages": "not committed (about 80 MB); their hashes are listed so a "
            "re-fetch can be compared page by page",
        },
        "entries": listed,
    }


def load_glossary(path: Path = GLOSSARY) -> dict[str, set[str]]:
    """The pinned CMS glossary as acronym -> terms, verified against its hash."""
    if not path.exists():
        raise AliasError(f"{path} is missing")
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data["entries"]
    if _entries_sha256(entries) != data["_meta"]["entries_sha256"]:
        raise AliasError(f"{path} entries changed since they were pinned")
    out: dict[str, set[str]] = {}
    for e in entries:
        out.setdefault(e["acronym"], set()).add(e["term"])
    return out


@dataclass
class AliasTable:
    """Acronym expansions plus payer alias groups; see the module docstring."""

    acronyms: dict[str, set[str]] = field(default_factory=dict)
    groups: list[tuple[str, ...]] = field(default_factory=list)

    @classmethod
    def build(
        cls,
        stories: list[Story],
        glossary: Path | None = GLOSSARY,
        payer_aliases: bool = True,
    ) -> AliasTable:
        # ``glossary=None`` builds condition D's table: corpus-stated
        # definitions and payer aliases only. The CMS glossary is dropped
        # because its senses are CMS-internal (AI = Audit Intermediary,
        # MA = Major Action) and were the main source of C's wrong expansions.
        acronyms = load_glossary(glossary) if glossary is not None else {}
        for abbr, forms in corpus_definitions(stories).items():
            acronyms.setdefault(abbr, set()).update(forms)
        # ``payer_aliases=False`` (with ``glossary=None``) builds condition E's
        # table: corpus-stated definitions only. D's remaining losses came
        # from expanding a payer to its parent or sibling brands.
        groups = (
            [g.aliases for g in PAYER_GROUPS if len(g.aliases) > 1]
            if payer_aliases
            else []
        )
        return cls(acronyms=acronyms, groups=groups)

    def expansions(self, query: str) -> list[str]:
        """Phrases to add for ``query``, sorted, excluding text already in it."""
        q_lower = f" {' '.join(_WORD.findall(query.lower()))} "
        found: set[str] = set()
        for token in _ACRONYM_TOKEN.findall(query):
            found.update(self.acronyms.get(token, ()))
        for aliases in self.groups:
            hit = [
                a
                for a in aliases
                if f" {' '.join(_WORD.findall(a.lower()))} " in q_lower
            ]
            if hit:
                found.update(a for a in aliases if a not in hit)
        cleaned = {" ".join(_WORD.findall(_PAREN.sub(" ", p))) for p in found}
        return sorted(p for p in cleaned if p and f" {p.lower()} " not in q_lower)


def phrase(text: str) -> str:
    """An FTS5 phrase for ``text``: its word tokens, quoted, no prefix.

    Parenthetical remarks are dropped first ("Medicare Advantage (formerly
    Medicare+Choice)" becomes "Medicare Advantage"), because a glossary note
    inside a phrase would stop the phrase from ever matching a story. This
    rule applies to every entry and was set before any C result was seen.
    """
    return '"' + " ".join(_WORD.findall(_PAREN.sub(" ", text))) + '"'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pin the CMS glossary from raw pages.")
    parser.add_argument(
        "--pages", type=Path, required=True, help="directory of page-*.html"
    )
    parser.add_argument(
        "--fetched-at", required=True, help="UTC time the pages were fetched"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.out.exists():
        raise AliasError(f"{args.out} exists; a pinned glossary is never overwritten")
    pages = sorted(args.pages.glob("page-*.html"))
    doc = build_glossary(pages, args.fetched_at)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"wrote {args.out}: {doc['_meta']['entries']} entries from {len(pages)} pages"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
