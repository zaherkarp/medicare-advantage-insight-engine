"""Capture a private local SQLite snapshot, including committed WAL contents.

Creates a new owner-only directory containing state.db and metadata.json.
Its existing parent must be owned by the caller with no group/other access.
Publication requires Linux renameat2(RENAME_NOREPLACE); no replacing fallback
is used. Failed attempts may retain private staging or completed directories.
Metadata describes one pinned read transaction and the verified destination;
it contains no source path, story text, or operational error strings. The
supplied run ID is recorded provenance, not authentication. This command does
not upload, package, publish, checkpoint the source, or reseed production.
Requires SQLite 3.44+ and the sibling offline verifier's schema definitions.
"""

import argparse
from contextlib import ExitStack, closing, contextmanager
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import time

if __package__:
    from .verify_archive_export import MIN_FTS_INTEGRITY_SQLITE, STORED_FTS_SCHEMA, utc
else:
    from verify_archive_export import MIN_FTS_INTEGRITY_SQLITE, STORED_FTS_SCHEMA, utc

DEFAULT_MAX_DB = 512 * 1024 * 1024


class CaptureError(ValueError):
    """The source or resulting snapshot did not satisfy the capture contract."""


def _inspect(conn: sqlite3.Connection) -> dict:
    """Read archive health from the connection's current snapshot."""
    if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise CaptureError("SQLite integrity check failed")
    if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise CaptureError("SQLite foreign-key check failed")
    table = conn.execute(
        "SELECT type FROM sqlite_schema WHERE name='stories'"
    ).fetchone()
    columns = {r[1] for r in conn.execute("PRAGMA table_info(stories)")}
    if (
        table != ("table",)
        or not {"item_id", "title", "link", "summary", "fetched_at"} <= columns
    ):
        raise CaptureError("core stories schema is incompatible")
    count = conn.execute("SELECT count(*) FROM stories").fetchone()[0]
    if count <= 0:
        raise CaptureError("archive contains no stories")
    newest = max(utc(r[0]) for r in conn.execute("SELECT fetched_at FROM stories"))
    fts_schema = conn.execute(
        "SELECT sql FROM sqlite_schema WHERE type='table' AND name='stories_fts'"
    ).fetchone()
    if not fts_schema or not STORED_FTS_SCHEMA.fullmatch((fts_schema[0] or "").strip()):
        raise CaptureError("search index schema is incompatible")
    fts_count = conn.execute("SELECT count(*) FROM stories_fts").fetchone()[0]
    if fts_count != count:
        raise CaptureError("story/search record counts disagree")
    stories = conn.execute(
        "SELECT item_id, title, COALESCE(summary, '') FROM stories "
        "ORDER BY item_id COLLATE BINARY"
    )
    indexed = conn.execute(
        "SELECT item_id, title, COALESCE(summary, '') FROM stories_fts "
        "ORDER BY item_id COLLATE BINARY"
    )
    if any(a != b for a, b in zip(stories, indexed, strict=True)):
        raise CaptureError("story/search identity or content mismatch")
    matches = conn.execute(
        "SELECT count(*) FROM stories_fts WHERE stories_fts MATCH 'Medicare'"
    ).fetchone()[0]
    return {
        "stories": count,
        "latest_story_fetched_at_utc": newest.isoformat(),
        "fts_rows": fts_count,
        "fts_document_parity": "ok",
        "medicare_search_matches": matches,
        "integrity_check": "ok",
        "foreign_key_check": "ok",
    }


def _backup(source, destination, timeout_seconds):
    deadline = time.monotonic() + timeout_seconds
    complete = False

    def progress(status, remaining, total):
        nonlocal complete
        if time.monotonic() > deadline:
            raise CaptureError("snapshot backup timed out")
        complete = status == sqlite3.SQLITE_DONE and remaining == 0

    source.backup(destination, pages=256, progress=progress, sleep=0.05)
    if not complete:
        raise CaptureError("snapshot backup did not complete")


def _digest(path: Path, max_db_bytes: int) -> tuple[int, str]:
    with path.open("rb") as handle:
        return _digest_handle(handle, max_db_bytes)


def _digest_handle(handle, max_db_bytes: int) -> tuple[int, str]:
    size = os.fstat(handle.fileno()).st_size
    if not 0 < size <= max_db_bytes:
        raise CaptureError("snapshot size outside permitted range")
    digest = hashlib.sha256()
    read = 0
    while chunk := handle.read(1024 * 1024):
        read += len(chunk)
        if read > max_db_bytes:
            raise CaptureError("snapshot exceeded size limit")
        digest.update(chunk)
    if read != size:
        raise CaptureError("snapshot size changed during readback")
    return size, digest.hexdigest()


@contextmanager
def _read_regular(directory_fd: int, name: str):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory_fd)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise CaptureError("published entry is not a regular file")
        yield handle


def _published_readback(directory_fd: int, report: dict, max_db_bytes: int) -> None:
    # SQL inspection happened before publication. Descriptor-based readback
    # proves that these are those same validated bytes without reopening an
    # output pathname that another process could have replaced.
    with _read_regular(directory_fd, "metadata.json") as handle:
        if json.load(handle) != report:
            raise CaptureError("published metadata readback mismatch")
    with _read_regular(directory_fd, "state.db") as handle:
        if _digest_handle(handle, max_db_bytes) != (
            report["database_bytes"],
            report["database_sha256"],
        ):
            raise CaptureError("published snapshot digest readback mismatch")


def _publish(parent_fd: int, stage_name: str, output_name: str) -> None:
    # Unlike rename(), RENAME_NOREPLACE also preserves an existing empty
    # directory. Both names remain relative to the originally opened parent.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise CaptureError("atomic no-replace directory publication is unavailable")
    rename.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    rename.restype = ctypes.c_int
    if rename(
        parent_fd, os.fsencode(stage_name), parent_fd, os.fsencode(output_name), 1
    ):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def _same_directory(parent_fd: int, name: str, directory_fd: int) -> bool:
    named = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    held = os.fstat(directory_fd)
    return stat.S_ISDIR(named.st_mode) and (named.st_dev, named.st_ino) == (
        held.st_dev,
        held.st_ino,
    )


def _write_metadata(path: Path, report: dict) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def _readback(directory: Path, report: dict, observed: dict, max_db_bytes: int) -> None:
    if json.loads((directory / "metadata.json").read_text()) != report:
        raise CaptureError("metadata readback mismatch")
    db = directory / "state.db"
    if _digest(db, max_db_bytes) != (
        report["database_bytes"],
        report["database_sha256"],
    ):
        raise CaptureError("snapshot digest readback mismatch")
    # Immutable is safe only here: the completed standalone destination.
    with closing(
        sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)
    ) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        if _inspect(conn) != observed:
            raise CaptureError("destination differs from the pinned source snapshot")


def capture_snapshot(
    source: Path,
    *,
    output: Path,
    source_run_id: str,
    max_db_bytes: int = DEFAULT_MAX_DB,
    timeout_seconds: float = 30,
) -> dict:
    """Create a new local bundle; failures never replace an existing output.

    The parent is a trusted, owner-only directory, resolved once. A complete
    staging directory is published atomically without replacement. Failure
    retains private directories rather than deleting a pathname whose owner
    may have changed; never infer success from presence or overwrite on retry.
    """
    if not re.fullmatch(r"[1-9][0-9]*", source_run_id):
        raise CaptureError("source run ID must be a positive integer")
    if max_db_bytes <= 0 or not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise CaptureError("size limit and backup timeout must be positive")
    if sqlite3.sqlite_version_info < MIN_FTS_INTEGRITY_SQLITE:
        raise CaptureError("SQLite 3.44+ required for FTS5 integrity verification")
    if sys.platform != "linux":
        raise CaptureError("Linux atomic directory publication is required")
    source = source.resolve(strict=True)
    source_stat = source.stat()
    if not stat.S_ISREG(source_stat.st_mode) or source_stat.st_size == 0:
        raise CaptureError("source must be a nonempty regular database file")
    output = output.absolute()
    if os.path.lexists(output):
        raise CaptureError("refusing to replace an existing output")

    parent = output.parent.resolve(strict=True)
    with ExitStack() as handles:
        parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        handles.callback(os.close, parent_fd)
        parent_stat = os.fstat(parent_fd)
        if (
            parent_stat.st_uid != os.geteuid()
            or stat.S_IMODE(parent_stat.st_mode) & 0o077
        ):
            raise CaptureError(
                "destination parent must be owned by the caller and private"
            )
        # No automatic pathname cleanup: a reused staging name must not cause
        # deletion of somebody else's directory. Failures leave private data.
        stage = Path(tempfile.mkdtemp(prefix=".archive-capture-", dir=parent))
        stage_fd = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        handles.callback(os.close, stage_fd)
        db = stage / "state.db"
        fd = os.open(db, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        # A normal read-only connection sees committed WAL frames. BEGIN plus
        # the first read pins the view used by both metadata and backup.
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src:
            src.execute("PRAGMA query_only=ON")
            src.execute("PRAGMA trusted_schema=OFF")
            src.execute("BEGIN")
            pages = src.execute("PRAGMA page_count").fetchone()[0]
            page_size = src.execute("PRAGMA page_size").fetchone()[0]
            if pages * page_size > max_db_bytes:
                raise CaptureError("source snapshot exceeds size limit")
            observed = _inspect(src)
            captured_at = datetime.now(timezone.utc).isoformat()
            with closing(sqlite3.connect(db)) as dest:
                _backup(src, dest, timeout_seconds)
                if dest.execute("PRAGMA journal_mode=DELETE").fetchone() != ("delete",):
                    raise CaptureError("destination is not a standalone database")
        with db.open("rb") as handle:
            os.fsync(handle.fileno())
        size, digest = _digest(db, max_db_bytes)
        report = {
            "format_version": 1,
            "status": "captured_locally",
            "source_run_id_supplied": source_run_id,
            "captured_at_utc": captured_at,
            "sqlite_version": sqlite3.sqlite_version,
            "database_file": "state.db",
            "database_bytes": size,
            "database_sha256": digest,
            "destination_readback": "ok",
            "production_reseed": False,
            **observed,
        }
        _write_metadata(stage / "metadata.json", report)
        _readback(stage, report, observed, max_db_bytes)

        if not _same_directory(parent_fd, stage.name, stage_fd):
            raise CaptureError("staging directory identity changed")
        _publish(parent_fd, stage.name, output.name)
        if not _same_directory(parent_fd, output.name, stage_fd):
            raise CaptureError("published directory identity changed")
        _published_readback(stage_fd, report, max_db_bytes)
        os.fsync(stage_fd)
        os.fsync(parent_fd)
        if not _same_directory(parent_fd, output.name, stage_fd):
            raise CaptureError("published directory identity changed")
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--output", type=Path, required=True, help="new private local directory"
    )
    parser.add_argument("--source-run-id", required=True)
    parser.add_argument("--max-db-bytes", type=int, default=DEFAULT_MAX_DB)
    parser.add_argument("--timeout-seconds", type=float, default=30)
    args = parser.parse_args(argv)
    try:
        capture_snapshot(**vars(args))
    except (ValueError, OSError, sqlite3.Error, RuntimeError):
        # Raw exception strings can contain private paths or stored values.
        print(
            "Snapshot capture failed; inspect retained private output before retrying.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"status": "captured_locally"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
