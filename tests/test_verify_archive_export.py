"""Negative controls for the modern export's offline recovery path."""

from contextlib import closing
import hashlib
import sqlite3
import stat
import warnings
import zipfile

import pytest

from scripts.verify_archive_export import VerificationError, main, verify_export


@pytest.fixture
def sample(tmp_path):
    db = tmp_path / "fixture.db"
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.executescript("""
          CREATE TABLE stories (item_id TEXT PRIMARY KEY, title TEXT NOT NULL,
                                link TEXT NOT NULL, fetched_at TEXT NOT NULL,
                                summary TEXT);
          CREATE VIRTUAL TABLE stories_fts USING fts5(item_id UNINDEXED, title, summary);
          INSERT INTO stories VALUES ('1','Medicare update','https://example.org',
                                      '2026-11-30T20:00:00',NULL);
          INSERT INTO stories VALUES ('2','Other update','https://example.org/2',
                                      '2026-11-30T21:00:00+00:00','Other summary');
          INSERT INTO stories_fts VALUES ('1','Medicare update',''),
                                        ('2','Other update','Other summary');
        """)
    return db


def package(tmp_path, db, name="state.db"):
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr(name, db.read_bytes())
    return archive


def opts(archive, **overrides):
    with archive.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    return {
        "expected_sha256": digest,
        "source_run_id": "12345",
        "min_stories": 2,
        "min_latest_fetched_at": "2026-11-30T20:30:00Z",
        **overrides,
    }


def test_valid_export_and_no_clobber(tmp_path, sample):
    archive = package(tmp_path, sample)
    target = tmp_path / "restored.db"
    result = verify_export(archive, **opts(archive, output=target))
    assert result["stories"] == result["fts_rows"] == 2
    assert result["fts_document_parity"] == "ok"
    assert result["sqlite_version"] == sqlite3.sqlite_version
    assert result["medicare_search_matches"] == 1
    assert result["latest_story_fetched_at_utc"] == "2026-11-30T21:00:00+00:00"
    assert target.read_bytes() == sample.read_bytes()
    with pytest.raises(VerificationError, match="existing output"):
        verify_export(archive, **opts(archive, output=target))
    assert target.read_bytes() == sample.read_bytes()


@pytest.mark.parametrize(
    "override,pattern",
    [
        ({"expected_sha256": "0" * 64}, "SHA-256 mismatch"),
        ({"expected_sha256": "not-a-digest"}, "64 hex"),
        ({"source_run_id": "../123"}, "positive integer"),
        ({"min_stories": 0}, "positive"),
        ({"min_stories": 3}, "story count"),
        ({"min_search_matches": 2}, "search below required floor"),
        ({"min_latest_fetched_at": "2026-12-01T00:00:00Z"}, "watermark"),
        ({"min_latest_fetched_at": "2026-11-30"}, "ISO datetime"),
        ({"max_db_bytes": 100}, "database size"),
        ({"max_zip_bytes": 100}, "ZIP size"),
    ],
)
def test_failed_verification_never_writes_output(tmp_path, sample, override, pattern):
    archive = package(tmp_path, sample)
    target = tmp_path / "restored.db"
    with pytest.raises(VerificationError, match=pattern):
        verify_export(archive, **opts(archive, output=target, **override))
    assert not target.exists()


@pytest.mark.parametrize(
    "name", ["../state.db", "data/state.db", "/state.db", "artifact.tar"]
)
def test_unsupported_or_unsafe_member_names(tmp_path, sample, name):
    archive = package(tmp_path, sample, name)
    with pytest.raises(VerificationError, match="exactly one state.db"):
        verify_export(archive, **opts(archive))


def test_duplicate_zip_members(tmp_path, sample):
    archive = package(tmp_path, sample)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(archive, "a") as bundle:
            bundle.write(sample, "state.db")
    with pytest.raises(VerificationError, match="exactly one state.db"):
        verify_export(archive, **opts(archive))


def test_symlink_member(tmp_path):
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        info = zipfile.ZipInfo("state.db")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        bundle.writestr(info, "/some/private/file")
    with pytest.raises(VerificationError, match="regular file"):
        verify_export(archive, **opts(archive))


def test_not_sqlite(tmp_path):
    bad = tmp_path / "fixture.db"
    bad.write_bytes(b"not a database")
    archive = package(tmp_path, bad)
    with pytest.raises(VerificationError, match="SQLite database"):
        verify_export(archive, **opts(archive))


def test_missing_core_table(tmp_path):
    db = tmp_path / "fixture.db"
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("CREATE TABLE unrelated (x TEXT)")
    archive = package(tmp_path, db)
    with pytest.raises(VerificationError, match="stories table"):
        verify_export(archive, **opts(archive))


def test_incompatible_schema(tmp_path):
    db = tmp_path / "fixture.db"
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("CREATE TABLE stories (x TEXT)")
        conn.executemany("INSERT INTO stories VALUES (?)", [("a",), ("b",)])
    archive = package(tmp_path, db)
    with pytest.raises(VerificationError, match="schema"):
        verify_export(archive, **opts(archive))


def test_empty_core_table(tmp_path, sample):
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("DELETE FROM stories")
    archive = package(tmp_path, sample)
    with pytest.raises(VerificationError, match="story count"):
        verify_export(archive, **opts(archive))


def test_fts_count_mismatch(tmp_path, sample):
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("DELETE FROM stories_fts WHERE rowid=2")
    archive = package(tmp_path, sample)
    with pytest.raises(VerificationError, match="counts disagree"):
        verify_export(archive, **opts(archive))


def test_populated_external_content_fts_is_not_the_app_schema(tmp_path, sample):
    # Even a healthy, populated FTS5 index with matching documents and
    # search counts is not compatible when it uses external content.
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("DROP TABLE stories_fts")
        conn.execute(
            "CREATE VIRTUAL TABLE stories_fts USING "
            "fts5(item_id UNINDEXED, title, summary, content=stories)"
        )
        conn.execute("INSERT INTO stories_fts(stories_fts) VALUES ('rebuild')")
        assert conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert (
            conn.execute(
                "SELECT item_id,title,COALESCE(summary,'') FROM stories_fts ORDER BY item_id"
            ).fetchall()
            == conn.execute(
                "SELECT item_id,title,COALESCE(summary,'') FROM stories ORDER BY item_id"
            ).fetchall()
        )
        assert conn.execute(
            "SELECT count(*) FROM stories_fts WHERE stories_fts MATCH 'Medicare'"
        ).fetchone() == (1,)
    archive = package(tmp_path, sample)
    output = tmp_path / "restored.db"
    with pytest.raises(VerificationError, match="search index schema"):
        verify_export(archive, **opts(archive, output=output))
    assert not output.exists()


def test_bad_timestamp(tmp_path, sample):
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("UPDATE stories SET fetched_at='not a datetime' WHERE item_id='1'")
    archive = package(tmp_path, sample)
    with pytest.raises(VerificationError, match="ISO datetime"):
        verify_export(archive, **opts(archive))


def test_cli_nonzero_on_corrupt_zip(tmp_path, capsys):
    archive = tmp_path / "bad.zip"
    archive.write_bytes(b"broken zip")
    target = tmp_path / "restored.db"
    code = main(
        [
            str(archive),
            "--expected-sha256",
            opts(archive)["expected_sha256"],
            "--source-run-id",
            "12345",
            "--min-stories",
            "2",
            "--min-latest-fetched-at",
            "2026-11-30T20:30:00Z",
            "--output",
            str(target),
        ]
    )
    assert code == 1
    assert "Archive verification failed" in capsys.readouterr().err
    assert not target.exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "UPDATE stories_fts SET item_id='999' WHERE item_id='2'",
        "UPDATE stories_fts SET item_id='1' WHERE item_id='2'",
        "UPDATE stories_fts SET title='Stale title' WHERE item_id='2'",
        "UPDATE stories_fts SET summary='Stale summary' WHERE item_id='2'",
    ],
)
def test_fts_equal_counts_and_search_but_wrong_documents(tmp_path, sample, mutation):
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute(mutation)
        assert conn.execute("SELECT count(*) FROM stories_fts").fetchone()[0] == 2
        assert (
            conn.execute(
                "SELECT count(*) FROM stories_fts WHERE stories_fts MATCH 'Medicare'"
            ).fetchone()[0]
            == 1
        )
    archive = package(tmp_path, sample)
    output = tmp_path / "restored.db"
    with pytest.raises(VerificationError, match="identity or content mismatch"):
        verify_export(archive, **opts(archive, output=output))
    assert not output.exists()


def test_incompatible_fts_schema(tmp_path, sample):
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("DROP TABLE stories_fts")
        conn.execute("CREATE VIRTUAL TABLE stories_fts USING fts5(title)")
        conn.execute("INSERT INTO stories_fts SELECT title FROM stories")
    archive = package(tmp_path, sample)
    with pytest.raises(VerificationError, match="search index schema"):
        verify_export(archive, **opts(archive))


def test_stale_fts_postings_fail_read_only_integrity(tmp_path, sample):
    # Keep the stored document rows and the Medicare probe unchanged from
    # what parity expects, while one synthetic document's postings are stale.
    with closing(sqlite3.connect(sample)) as conn, conn:
        conn.execute("UPDATE stories SET title='Different update' WHERE item_id='2'")
        conn.execute("UPDATE stories_fts_content SET c1='Different update' WHERE id=2")
        assert conn.execute(
            "SELECT title FROM stories_fts WHERE item_id='2'"
        ).fetchone() == ("Different update",)
        assert conn.execute(
            "SELECT count(*) FROM stories_fts WHERE stories_fts MATCH 'Medicare'"
        ).fetchone() == (1,)
    archive = package(tmp_path, sample)
    output = tmp_path / "restored.db"
    with pytest.raises(VerificationError, match="integrity check failed"):
        verify_export(archive, **opts(archive, output=output))
    assert not output.exists()


def test_old_sqlite_cannot_report_fts_integrity(tmp_path, sample, monkeypatch):
    archive = package(tmp_path, sample)
    output = tmp_path / "restored.db"
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 43, 2))
    monkeypatch.setattr(sqlite3, "sqlite_version", "3.43.2")
    with pytest.raises(VerificationError, match=r"SQLite 3[.]44[+] required"):
        verify_export(archive, **opts(archive, output=output))
    assert not output.exists()
