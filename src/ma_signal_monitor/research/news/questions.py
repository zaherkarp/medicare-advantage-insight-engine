"""Load the frozen news-track question set and verify it has not changed.

The question file (evals/news/questions.yaml) is frozen once every item is
vetted (protocol §5). Freezing records ``_meta.content_sha256``, a SHA-256 of
the ``questions`` list in a canonical JSON form, so any later edit to a query,
a grade, a story id or a vetting decision changes the hash and is refused by
:func:`load_frozen`. Retrieval runs record that hash, which ties every result
to the exact judgments it was scored against.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


class QuestionSetError(Exception):
    """The question set is not frozen, or no longer matches its recorded hash."""


def questions_sha256(questions: list[dict]) -> str:
    """SHA-256 of the question list as canonical JSON.

    Canonical means sorted keys, no insignificant whitespace, UTF-8, so the
    hash depends on the content and not on YAML layout or key order.
    """
    canonical = json.dumps(
        questions, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_frozen(path: Path) -> dict:
    """The question file, after checking it is frozen and unchanged."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    meta = data.get("_meta", {})
    if not str(meta.get("status", "")).startswith("frozen"):
        raise QuestionSetError(f"{path} is not frozen (status: {meta.get('status')!r})")
    recorded = meta.get("content_sha256")
    actual = questions_sha256(data["questions"])
    if recorded != actual:
        raise QuestionSetError(
            f"{path} has changed since it was frozen: content_sha256 {actual} "
            f"does not match recorded {recorded}"
        )
    pending = [q["id"] for q in data["questions"] if q["vetting"] == "pending"]
    if pending:
        raise QuestionSetError(f"frozen set still has pending items: {pending}")
    return data
