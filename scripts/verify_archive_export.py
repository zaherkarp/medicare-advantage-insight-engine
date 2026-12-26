"""Verify a modern archive export and optionally restore a disposable copy.

This is an offline drill: no network, Actions cache, or deployment writes.
The expected digest, row floor, and UTC watermark must come from independent
backup metadata, not from the archive being verified. The source run ID is
recorded for provenance; this command does not authenticate it against GitHub.
Requires SQLite 3.44 or newer for read-only FTS5 integrity verification.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import zipfile

CHUNK = 1024 * 1024
DEFAULT_MAX_DB = 512 * CHUNK
DEFAULT_MAX_ZIP = 256 * CHUNK
MIN_FTS_INTEGRITY_SQLITE = (3, 44, 0)
STORED_FTS_SCHEMA = re.compile(
    r"CREATE\s+VIRTUAL\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"stories_fts\s+USING\s+fts5\s*\(\s*item_id\s+UNINDEXED"
    r"\s*,\s*title\s*,\s*summary\s*\)\s*;?",
    flags=re.IGNORECASE | re.ASCII,
)


class VerificationError(ValueError):
    """The backup did not satisfy the requested recovery invariants."""


def utc(value: str) -> datetime:
    """The engine serializes naive UTC datetimes; also accept explicit offsets."""
    if not isinstance(value, str) or "T" not in value:
        raise VerificationError("expected an ISO datetime, not just a date")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise VerificationError("invalid ISO datetime") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def verify_export(
    archive: Path,
    *,
    expected_sha256: str,
    source_run_id: str,
    min_stories: int,
    min_latest_fetched_at: str,
    min_search_matches: int = 1,
    output: Path | None = None,
    max_db_bytes: int = DEFAULT_MAX_DB,
    max_zip_bytes: int = DEFAULT_MAX_ZIP,
) -> dict:
    """Return observed metadata only after all checks succeed.

    If output is given, publish the verified copy locally via a no-clobber
    hard link. Temporary files share its filesystem; failures leave no output.
    Do not point output at a live database. This is not a production reseed.
    """
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise VerificationError("expected SHA-256 must be 64 hex digits")
    if not re.fullmatch(r"[1-9][0-9]*", source_run_id):
        raise VerificationError("source run ID must be a positive integer")
    if min(min_stories, min_search_matches, max_db_bytes, max_zip_bytes) <= 0:
        raise VerificationError("row/search floors and size limits must be positive")
    cutoff = utc(min_latest_fetched_at)
    if output is not None:
        output = output.absolute()
        if os.path.lexists(output):
            raise VerificationError("refusing to replace an existing output")

    # Hash and extract from the same open file; do not trust ZIP paths.
    with archive.open("rb") as source:
        archive_size = os.fstat(source.fileno()).st_size
        if not 0 < archive_size <= max_zip_bytes:
            raise VerificationError("ZIP size outside permitted range")
        digest = hashlib.sha256()
        read_bytes = 0
        while chunk := source.read(CHUNK):
            read_bytes += len(chunk)
            if read_bytes > max_zip_bytes:
                raise VerificationError("ZIP exceeded size limit while reading")
            digest.update(chunk)
        if read_bytes != archive_size:
            raise VerificationError("ZIP size changed while reading")
        if digest.hexdigest() != expected_sha256.lower():
            raise VerificationError("ZIP SHA-256 mismatch")
        source.seek(0)
        with tempfile.TemporaryDirectory(
            prefix="archive-restore-", dir=output.parent if output else None
        ) as work:
            db = Path(work) / "state.db"
            db_hash = hashlib.sha256()
            written = 0
            with zipfile.ZipFile(source) as bundle:
                members = bundle.infolist()
                if len(members) != 1 or members[0].orig_filename != "state.db":
                    raise VerificationError("expected exactly one state.db ZIP member")
                info = members[0]
                kind = stat.S_IFMT(info.external_attr >> 16)
                if info.is_dir() or kind not in (0, stat.S_IFREG):
                    raise VerificationError("database member is not a regular file")
                if info.flag_bits & 1:
                    raise VerificationError("encrypted ZIP members are unsupported")
                if not 0 < info.file_size <= max_db_bytes:
                    raise VerificationError("database size outside permitted range")
                fd = os.open(db, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as target, bundle.open(info) as member:
                    while chunk := member.read(CHUNK):
                        written += len(chunk)
                        if written > max_db_bytes or written > info.file_size:
                            raise VerificationError("database exceeded size limit")
                        db_hash.update(chunk)
                        target.write(chunk)
                    target.flush()
                    os.fsync(target.fileno())
                if written != info.file_size:
                    raise VerificationError("database size does not match ZIP metadata")
            # Rehash the open archive after extraction so a changed source is
            # not reported as the originally verified artifact.
            source.seek(0)
            repeat = hashlib.sha256()
            reread = 0
            while chunk := source.read(CHUNK):
                reread += len(chunk)
                if reread > max_zip_bytes:
                    raise VerificationError("ZIP exceeded size limit during recheck")
                repeat.update(chunk)
            if reread != archive_size or repeat.digest() != digest.digest():
                raise VerificationError("ZIP changed during extraction")

            with db.open("rb") as handle:
                if handle.read(16) != b"SQLite format 3\x00":
                    raise VerificationError("export does not contain a SQLite database")
            # SQLite 3.44 added FTS5 to the read-only integrity_check.
            # Do not silently accept a weaker check on an older runtime.
            if sqlite3.sqlite_version_info < MIN_FTS_INTEGRITY_SQLITE:
                raise VerificationError(
                    f"SQLite 3.44+ required for FTS5 integrity verification; "
                    f"found {sqlite3.sqlite_version}"
                )
            with closing(
                sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)
            ) as conn:
                conn.execute("PRAGMA query_only=ON")
                conn.execute("PRAGMA trusted_schema=OFF")
                if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise VerificationError("SQLite integrity check failed")
                if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
                    raise VerificationError("SQLite foreign-key check failed")
                table = conn.execute(
                    "SELECT type FROM sqlite_master WHERE name='stories'"
                ).fetchone()
                if table != ("table",):
                    raise VerificationError("core stories table is missing")
                count = conn.execute("SELECT count(*) FROM stories").fetchone()[0]
                if count < min_stories:
                    raise VerificationError("story count below required floor")
                columns = {r[1] for r in conn.execute("PRAGMA table_info(stories)")}
                if not {"item_id", "title", "link", "summary", "fetched_at"} <= columns:
                    raise VerificationError("core stories schema is incompatible")
                newest = max(
                    utc(r[0]) for r in conn.execute("SELECT fetched_at FROM stories")
                )
                if newest < cutoff:
                    raise VerificationError("story watermark is older than required")
                # Match the application's stored-content FTS schema. Equal
                # counts and a single search probe cannot detect wrong IDs or
                # stale document text. Compare ordered rows without a per-ID
                # lookup against the UNINDEXED FTS item_id column.
                fts_schema = conn.execute(
                    "SELECT sql FROM main.sqlite_schema "
                    "WHERE type='table' AND name='stories_fts'"
                ).fetchone()
                if not fts_schema or not STORED_FTS_SCHEMA.fullmatch(
                    (fts_schema[0] or "").strip()
                ):
                    raise VerificationError("search index schema is incompatible")
                fts_count = conn.execute("SELECT count(*) FROM stories_fts").fetchone()[
                    0
                ]
                if fts_count != count:
                    raise VerificationError("story/search record counts disagree")
                stories = conn.execute(
                    "SELECT item_id, title, COALESCE(summary, '') FROM stories "
                    "ORDER BY item_id COLLATE BINARY"
                )
                indexed = conn.execute(
                    "SELECT item_id, title, COALESCE(summary, '') FROM stories_fts "
                    "ORDER BY item_id COLLATE BINARY"
                )
                if any(
                    story != entry
                    for story, entry in zip(stories, indexed, strict=True)
                ):
                    raise VerificationError("story/search identity or content mismatch")
                # Check expected search coverage separately from integrity.
                search_count = conn.execute(
                    "SELECT count(*) FROM stories_fts WHERE stories_fts MATCH ?",
                    ("Medicare",),
                ).fetchone()[0]
                if search_count < min_search_matches:
                    raise VerificationError("Medicare search below required floor")
            report = {
                "status": "verified_offline",
                "source_run_id_supplied": source_run_id,
                "archive_sha256": digest.hexdigest(),
                "archive_bytes": archive_size,
                "database_sha256": db_hash.hexdigest(),
                "database_bytes": written,
                "stories": count,
                "min_stories": min_stories,
                "latest_story_fetched_at_utc": newest.isoformat(),
                "min_latest_fetched_at_utc": cutoff.isoformat(),
                "fts_rows": fts_count,
                "fts_document_parity": "ok",
                "medicare_search_matches": search_count,
                "min_search_matches": min_search_matches,
                "integrity_check": "ok",
                "sqlite_version": sqlite3.sqlite_version,
                "foreign_key_check": "ok",
                "restored_copy_written": output is not None,
                "production_reseed": False,
            }
            if output is not None:
                try:
                    os.link(db, output)
                except FileExistsError as exc:
                    raise VerificationError(
                        "refusing to replace an existing output"
                    ) from exc
            return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--source-run-id", required=True)
    parser.add_argument("--min-stories", required=True, type=int)
    parser.add_argument("--min-latest-fetched-at", required=True)
    parser.add_argument("--min-search-matches", type=int, default=1)
    parser.add_argument(
        "--output", type=Path, help="new disposable SQLite file; never overwrite"
    )
    parser.add_argument("--max-db-bytes", type=int, default=DEFAULT_MAX_DB)
    parser.add_argument("--max-zip-bytes", type=int, default=DEFAULT_MAX_ZIP)
    args = parser.parse_args(argv)
    try:
        report = verify_export(**vars(args))
    except (
        VerificationError,
        OSError,
        sqlite3.Error,
        zipfile.BadZipFile,
        RuntimeError,
        NotImplementedError,
        EOFError,
        OverflowError,
    ) as exc:
        print(f"Archive verification failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
