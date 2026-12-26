"""Local snapshot capture against the public schema and synthetic WAL data."""

from contextlib import closing
from datetime import datetime
import hashlib
import importlib
import json
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import zipfile

import pytest

from ma_signal_monitor.models import NormalizedItem, ScoredItem
from ma_signal_monitor.storage import StateStore
from scripts.verify_archive_export import verify_export

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/capture_archive_snapshot.py"


def _seed(store, item_id, day=1):
    item = NormalizedItem(
        item_id=item_id,
        source_name="Synthetic Feed",
        source_type="rss",
        source_priority=3,
        source_tags=["test"],
        title=f"Medicare synthetic update {item_id}",
        link=f"https://example.invalid/{item_id}",
        published_date=datetime(2026, 12, day),
        summary="Synthetic archive capture fixture.",
        fetched_at=datetime(2026, 12, day),
    )
    store.upsert_story(ScoredItem(item=item, relevance_score=0.7), "uncategorized")


@pytest.fixture
def archive(tmp_path):
    source = tmp_path / "SOURCE_PATH_CANARY_113 ?#.db"
    store = StateStore(source)
    _seed(store, "initial")
    conn = store._get_conn()
    conn.execute("PRAGMA wal_autocheckpoint=0")
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    yield source, store
    store.close()


@pytest.fixture
def capture():
    return importlib.import_module("scripts.capture_archive_snapshot")


def _options(tmp_path, **overrides):
    return {"output": tmp_path / "snapshot", "source_run_id": "12345", **overrides}


def _count(path):
    with closing(
        sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    ) as conn:
        return conn.execute("SELECT count(*) FROM stories").fetchone()[0]


def test_capture_cli_includes_committed_uncheckpointed_wal(tmp_path, archive):
    source, writer = archive
    _seed(writer, "committed-wal", 2)
    run = writer.start_run()
    conn = writer._get_conn()
    conn.execute(
        """INSERT INTO source_fetch_log
           (run_id, source_name, fetched_at, status, n_items, n_persisted, error)
           VALUES (?, 'Synthetic Feed', '2026-12-02T00:00:00', 'error', 0, 0, ?)""",
        (run, "STORED_ERROR_CANARY_113"),
    )
    conn.commit()
    assert Path(str(source) + "-wal").stat().st_size > 0
    raw_copy = tmp_path / "unsafe-main-file-copy.db"
    raw_copy.write_bytes(source.read_bytes())
    assert _count(raw_copy) == 1  # A main-file copy silently misses the WAL commit.
    original_main = source.read_bytes()
    original_wal = Path(str(source) + "-wal").read_bytes()
    output = tmp_path / "snapshot"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(source),
            "--output",
            str(output),
            "--source-run-id",
            "12345",
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"status": "captured_locally"}
    assert result.stderr == ""
    assert source.read_bytes() == original_main
    assert Path(str(source) + "-wal").read_bytes() == original_wal
    writer.close()
    db = output / "state.db"
    metadata = json.loads((output / "metadata.json").read_text())
    assert _count(db) == metadata["stories"] == metadata["fts_rows"] == 2
    assert metadata["latest_story_fetched_at_utc"] == "2026-12-02T00:00:00+00:00"
    assert metadata["medicare_search_matches"] == 2
    assert metadata["database_sha256"] == hashlib.sha256(db.read_bytes()).hexdigest()
    assert metadata["database_bytes"] == db.stat().st_size
    assert metadata["destination_readback"] == "ok"
    assert "CANARY_113" not in json.dumps(metadata) + result.stdout + result.stderr
    assert {p.name for p in output.iterdir()} == {"state.db", "metadata.json"}
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(p.stat().st_mode) == 0o600 for p in output.iterdir())
    with closing(
        sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)
    ) as restored:
        assert restored.execute("SELECT error FROM source_fetch_log").fetchone() == (
            "STORED_ERROR_CANARY_113",
        )

    # Local packaging only: the existing independent verifier consumes state.db.
    bundle = tmp_path / "synthetic-export.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as zipped:
        zipped.write(db, "state.db")
    verified = verify_export(
        bundle,
        expected_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
        source_run_id=metadata["source_run_id_supplied"],
        min_stories=metadata["stories"],
        min_latest_fetched_at=metadata["latest_story_fetched_at_utc"],
        min_search_matches=metadata["medicare_search_matches"],
    )
    assert verified["database_sha256"] == metadata["database_sha256"]


def test_metadata_and_backup_share_one_snapshot(
    tmp_path, archive, capture, monkeypatch
):
    source, writer = archive
    inspect = capture._inspect
    first = True

    def commit_after_first_read(conn):
        nonlocal first
        observed = inspect(conn)
        if first:
            first = False
            _seed(writer, "later-commit", 3)
        return observed

    monkeypatch.setattr(capture, "_inspect", commit_after_first_read)
    report = capture.capture_snapshot(source, **_options(tmp_path))

    assert report["stories"] == _count(tmp_path / "snapshot/state.db") == 1
    assert report["latest_story_fetched_at_utc"] == "2026-12-01T00:00:00+00:00"
    assert writer._get_conn().execute("SELECT count(*) FROM stories").fetchone()[0] == 2


def test_uncommitted_changes_are_excluded(tmp_path, archive, capture):
    source, writer = archive
    conn = writer._get_conn()
    conn.execute("UPDATE stories SET title='Uncommitted title'")
    report = capture.capture_snapshot(source, **_options(tmp_path))
    conn.rollback()
    assert report["stories"] == 1
    with closing(sqlite3.connect(tmp_path / "snapshot/state.db")) as snapshot:
        assert (
            snapshot.execute("SELECT title FROM stories")
            .fetchone()[0]
            .startswith("Medicare")
        )


@pytest.mark.parametrize("kind", ["file", "directory", "dangling_symlink"])
def test_existing_output_is_never_replaced(tmp_path, archive, capture, kind):
    source, _ = archive
    output = tmp_path / "snapshot"
    if kind == "directory":
        output.mkdir()
        (output / "sentinel").write_text("keep")
    elif kind == "dangling_symlink":
        output.symlink_to(tmp_path / "missing-target")
    else:
        output.write_text("keep")
    before = output.lstat()
    with pytest.raises((ValueError, OSError)):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert output.lstat().st_ino == before.st_ino
    if kind == "directory":
        assert (output / "sentinel").read_text() == "keep"
    elif kind == "file":
        assert output.read_text() == "keep"
    else:
        assert output.is_symlink() and not output.exists()


@pytest.mark.parametrize(
    "kind", ["missing", "directory", "empty_file", "corrupt", "truncated"]
)
def test_unusable_source_fails_without_output(tmp_path, capture, capsys, kind):
    source = tmp_path / "PRIVATE_FILENAME_CANARY_113.db"
    if kind == "directory":
        source.mkdir()
    elif kind == "empty_file":
        source.touch()
    elif kind in {"corrupt", "truncated"}:
        source.write_bytes(
            b"SQLite format 3\x00" if kind == "truncated" else b"not SQLite"
        )
    result = capture.main(
        [
            str(source),
            "--output",
            str(tmp_path / "snapshot"),
            "--source-run-id",
            "12345",
        ]
    )
    assert result == 1
    logged = capsys.readouterr()
    assert logged.out == "" and "CANARY" not in logged.err
    assert not (tmp_path / "snapshot").exists()
    if kind == "missing":
        assert not source.exists()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM stories",
        "DROP TABLE stories",
        "UPDATE stories SET fetched_at='not-a-timestamp'",
        "DROP TABLE stories_fts",
        "DELETE FROM stories_fts",
        "UPDATE stories_fts SET title='wrong indexed content'",
    ],
)
def test_invalid_archive_fails_closed(tmp_path, archive, capture, sql):
    source, writer = archive
    writer._get_conn().execute(sql)
    writer._get_conn().commit()
    with pytest.raises((ValueError, sqlite3.Error)):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()


def test_backup_interruption_leaves_no_output(tmp_path, archive, capture, monkeypatch):
    source, _ = archive

    def interrupt(*args):
        raise OSError("SYNTHETIC_EXCEPTION_CANARY_113")

    monkeypatch.setattr(capture, "_backup", interrupt)
    with pytest.raises(OSError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()
    stages = list(tmp_path.glob(".archive-capture-*"))
    assert len(stages) == 1
    assert stat.S_IMODE(stages[0].stat().st_mode) == 0o700
    assert not (stages[0] / "metadata.json").exists()


def test_incomplete_backup_is_rejected(tmp_path, archive, capture, monkeypatch):
    source, _ = archive
    monkeypatch.setattr(capture, "_backup", lambda *args: None)
    with pytest.raises((ValueError, sqlite3.Error)):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()


def test_failed_metadata_readback_is_rejected(tmp_path, archive, capture, monkeypatch):
    source, _ = archive
    write = capture._write_metadata

    def damage(path, report):
        write(path, report)
        path.write_text('{"status": "incomplete"}')

    monkeypatch.setattr(capture, "_write_metadata", damage)
    with pytest.raises(ValueError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()


def test_failed_digest_readback_is_rejected(tmp_path, archive, capture, monkeypatch):
    source, _ = archive
    digest = capture._digest
    calls = 0

    def mismatch(*args):
        nonlocal calls
        calls += 1
        size, sha = digest(*args)
        return size, sha if calls == 1 else "0" * 64

    monkeypatch.setattr(capture, "_digest", mismatch)
    with pytest.raises(ValueError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()


@pytest.mark.parametrize("populated", [False, True])
def test_publication_race_preserves_existing_output(
    tmp_path, archive, capture, monkeypatch, populated
):
    source, _ = archive
    backup = capture._backup
    output = tmp_path / "snapshot"

    def race(*args):
        backup(*args)
        output.mkdir()
        if populated:
            (output / "sentinel").write_text("keep")

    monkeypatch.setattr(capture, "_backup", race)
    with pytest.raises(FileExistsError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert [p.name for p in output.iterdir()] == (["sentinel"] if populated else [])
    if populated:
        assert (output / "sentinel").read_text() == "keep"


def test_failed_publication_retains_private_staging(
    tmp_path, archive, capture, monkeypatch
):
    source, _ = archive

    def fail_publish(*args):
        raise OSError("synthetic publication failure")

    monkeypatch.setattr(capture, "_publish", fail_publish)
    with pytest.raises(OSError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()
    stages = list(tmp_path.glob(".archive-capture-*"))
    assert len(stages) == 1
    assert stat.S_IMODE(stages[0].stat().st_mode) == 0o700
    assert _count(stages[0] / "state.db") == 1


@pytest.mark.parametrize(
    "override",
    [
        {"source_run_id": "0"},
        {"source_run_id": "../123"},
        {"max_db_bytes": 1},
        {"max_db_bytes": 0},
        {"timeout_seconds": 0},
        {"timeout_seconds": float("nan")},
    ],
)
def test_invalid_limits_and_provenance_fail_closed(
    tmp_path, archive, capture, override
):
    source, _ = archive
    with pytest.raises(ValueError):
        capture.capture_snapshot(source, **_options(tmp_path, **override))
    assert not (tmp_path / "snapshot").exists()


def test_old_sqlite_is_not_silently_accepted(tmp_path, archive, capture, monkeypatch):
    source, _ = archive
    monkeypatch.setattr(capture.sqlite3, "sqlite_version_info", (3, 43, 0))
    with pytest.raises(ValueError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()


@pytest.mark.parametrize("retarget_parent", [False, True])
def test_publication_substitution_never_deletes_replacement(
    tmp_path, archive, capture, monkeypatch, retarget_parent
):
    source, _ = archive
    first = tmp_path / "first-parent"
    second = tmp_path / "second-parent"
    first.mkdir(mode=0o700)
    second.mkdir(mode=0o700)
    alias = tmp_path / "parent-alias"
    alias.symlink_to(first, target_is_directory=True)
    output = alias / "snapshot"
    owned = first / ("snapshot" if retarget_parent else "moved-capture")
    replacement = (second if retarget_parent else first) / "snapshot"
    fsync = capture.os.fsync
    substituted = False

    def substitute_then_fail(fd):
        nonlocal substituted
        if (
            not substituted
            and stat.S_ISDIR(capture.os.fstat(fd).st_mode)
            and output.exists()
        ):
            substituted = True
            if retarget_parent:
                alias.unlink()
                alias.symlink_to(second, target_is_directory=True)
            else:
                output.rename(owned)
            replacement.mkdir(mode=0o700)
            (replacement / "sentinel").write_text("keep replacement")
            raise OSError("synthetic failure after directory substitution")
        return fsync(fd)

    monkeypatch.setattr(capture.os, "fsync", substitute_then_fail)
    with pytest.raises(OSError):
        capture.capture_snapshot(source, **_options(tmp_path, output=output))
    assert substituted
    assert owned.is_dir()
    assert (replacement / "sentinel").read_text() == "keep replacement"
    assert {p.name for p in replacement.iterdir()} == {"sentinel"}


def test_substitution_without_io_failure_cannot_report_success(
    tmp_path, archive, capture, monkeypatch
):
    source, _ = archive
    output = tmp_path / "snapshot"
    moved = tmp_path / "moved-capture"
    fsync = capture.os.fsync
    substituted = False

    def substitute(fd):
        nonlocal substituted
        if (
            not substituted
            and stat.S_ISDIR(capture.os.fstat(fd).st_mode)
            and output.exists()
        ):
            substituted = True
            output.rename(moved)
            output.mkdir(mode=0o700)
            (output / "sentinel").write_text("keep replacement")
        return fsync(fd)

    monkeypatch.setattr(capture.os, "fsync", substitute)
    with pytest.raises(ValueError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert (output / "sentinel").read_text() == "keep replacement"
    assert {p.name for p in output.iterdir()} == {"sentinel"}
    assert _count(moved / "state.db") == 1


def test_failed_capture_preserves_a_second_completed_capture(
    tmp_path, archive, capture, monkeypatch
):
    source, _ = archive
    output = tmp_path / "snapshot"
    moved = tmp_path / "first-capture"
    fsync = capture.os.fsync
    replaced = False
    second_report = None

    def finish_competing_capture(fd):
        nonlocal replaced, second_report
        if (
            not replaced
            and stat.S_ISDIR(capture.os.fstat(fd).st_mode)
            and output.exists()
        ):
            replaced = True
            output.rename(moved)
            second_report = capture.capture_snapshot(
                source, **_options(tmp_path, source_run_id="67890")
            )
            raise OSError("first capture fails after a second capture completes")
        return fsync(fd)

    monkeypatch.setattr(capture.os, "fsync", finish_competing_capture)
    with pytest.raises(OSError):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert json.loads((output / "metadata.json").read_text()) == second_report
    assert second_report["source_run_id_supplied"] == "67890"
    assert _count(output / "state.db") == _count(moved / "state.db") == 1


@pytest.mark.parametrize("mode", [0o755, 0o770])
def test_destination_parent_must_already_be_private(tmp_path, archive, capture, mode):
    source, _ = archive
    parent = tmp_path / "shared-parent"
    parent.mkdir(mode=mode)
    parent.chmod(mode)
    with pytest.raises(ValueError, match="parent.*private"):
        capture.capture_snapshot(
            source, **_options(tmp_path, output=parent / "snapshot")
        )
    assert stat.S_IMODE(parent.stat().st_mode) == mode
    assert not list(parent.iterdir())


def test_unsupported_atomic_publication_has_no_replacing_fallback(
    tmp_path, archive, capture, monkeypatch
):
    source, _ = archive
    monkeypatch.setattr(capture.ctypes, "CDLL", lambda *args, **kwargs: object())
    with pytest.raises(ValueError, match="publication is unavailable"):
        capture.capture_snapshot(source, **_options(tmp_path))
    assert not (tmp_path / "snapshot").exists()
    assert len(list(tmp_path.glob(".archive-capture-*"))) == 1
