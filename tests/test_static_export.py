"""Tests for the static GitHub Pages export."""

import dataclasses
import json
import re
from datetime import datetime, timedelta

import pytest

from ma_signal_monitor.digest import generate_digest
from ma_signal_monitor.models import NormalizedItem, ScoredItem
from ma_signal_monitor.payers import PAYER_GROUPS
from ma_signal_monitor.static_export import _map_path, build_site


def _seed(store, item_id, title, *, category, states=None):
    item = NormalizedItem(
        item_id=item_id,
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title=title,
        link=f"https://example.com/{item_id}",
        published_date=datetime(2024, 1, 1, 12, 0),
        summary=f"{title} summary.",
    )
    store.upsert_story(
        ScoredItem(item=item, relevance_score=0.7, matched_categories=[category]),
        primary_category=category,
        states=states or [],
    )


def _seed_n(store, n, *, category="policy_regulatory", states=None, prefix="s"):
    """Seed ``n`` stories with descending timestamps (stable ordering)."""
    base = datetime(2024, 1, 1, 12, 0)
    for i in range(n):
        item = NormalizedItem(
            item_id=f"{prefix}{i}",
            source_name="Healthcare Dive",
            source_type="rss",
            source_priority=3,
            source_tags=["industry"],
            title=f"Signal {prefix}{i}",
            link=f"https://example.com/{prefix}{i}",
            published_date=base - timedelta(minutes=i),
            summary=f"Signal {prefix}{i} summary.",
        )
        store.upsert_story(
            ScoredItem(item=item, relevance_score=0.7, matched_categories=[category]),
            primary_category=category,
            states=states or [],
        )


def _build(tmp_path, sample_config, store, base="/myrepo"):
    out = tmp_path / "site"
    counts = build_site(store, sample_config, out, base_path=base)
    return out, counts


def test_build_creates_expected_pages(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")
    _seed(
        temp_db,
        "b2",
        "UHC enrollment in Texas",
        category="membership_movement",
        states=["TX"],
    )
    generate_digest(sample_config, temp_db, now=datetime(2024, 1, 1, 12, 0))

    out, counts = _build(tmp_path, sample_config, temp_db)

    assert (out / "index.html").exists()
    assert (out / "sources.html").exists()
    assert (out / "states.html").exists()
    assert (out / "status.html").exists()
    assert (out / "briefing.html").exists()
    assert (out / "search.html").exists()
    assert (out / "search-index.json").exists()
    assert (out / "static" / "style.css").exists()
    assert (out / ".nojekyll").exists()
    assert (out / "story" / "a1.html").exists()
    assert (out / "story" / "b2.html").exists()
    assert (out / "topics" / "policy_regulatory.html").exists()
    assert (out / "states" / "TX.html").exists()
    assert (out / "briefing" / "2024-01-01.html").exists()
    assert counts["stories"] == 2


@pytest.mark.parametrize(
    ("previously_persisted", "last_status"),
    [(False, "error"), (True, "empty"), (True, "ok"), (False, "unknown")],
)
def test_export_keeps_public_health_without_operational_errors(
    tmp_path, sample_config, temp_db, previously_persisted, last_status
):
    """Neither visible cells nor tooltip attributes publish stored diagnostics."""
    marker = "SYNTHETIC_FETCH_ERROR_CANARY_113"
    error = f'{marker}: https://example.invalid/?token=fake <detail> "quoted"'
    stored_status = marker if last_status == "unknown" else last_status
    now = datetime.utcnow().replace(microsecond=0)
    first_attempt = (now - timedelta(days=35)).isoformat()
    last_attempt = (now - timedelta(days=30)).isoformat()
    run_id = temp_db.start_run()
    conn = temp_db._get_conn()
    conn.executemany(
        """INSERT INTO source_fetch_log
           (run_id, source_name, fetched_at, status, n_items, n_persisted, error)
           VALUES (?, 'Test Feed', ?, ?, 1, ?, ?)""",
        [
            (run_id, first_attempt, "ok", int(previously_persisted), error),
            (run_id, last_attempt, stored_status, 0, error),
        ],
    )
    conn.commit()
    _seed(
        temp_db,
        "public-health",
        "CMS public health signal",
        category="policy_regulatory",
    )

    out, counts = _build(tmp_path, sample_config, temp_db)

    for path in out.rglob("*"):
        if path.is_file():
            assert marker.encode() not in path.read_bytes(), path.relative_to(out)
            assert path.suffix not in {".db", ".sqlite", ".sqlite3", ".log"}
    status = (out / "status.html").read_text()
    sources = (out / "sources.html").read_text()
    assert "Test Feed" in status and "Test Feed" in sources
    assert "<td>2</td>" in status
    assert f"<td>{last_status}</td>" in status
    assert "Last attempt" in status and last_attempt in status
    assert ">silent<" in sources
    reason = (
        "last persisted an item 35d ago"
        if previously_persisted
        else "never persisted an item in 35d"
    )
    assert reason in sources
    assert counts["stories"] == 1
    assert temp_db.get_source_fetch_health()["Test Feed"]["last_error"] == error


def test_export_omits_sub_floor_stories(tmp_path, sample_config, temp_db):
    """Sub-floor noise isn't rendered as a page, counted, or in the search index."""
    _seed(temp_db, "keep", "CMS Star Ratings rule", category="policy_regulatory")
    # A pure source-priority "noise" item (matched nothing): kept in the DB but
    # never published.
    noise = NormalizedItem(
        item_id="noise",
        source_name="Virginia Mercury",
        source_type="rss",
        source_priority=2,
        source_tags=["state"],
        title="Man enters plea agreement in threat case",
        link="https://example.com/noise",
        published_date=datetime(2024, 1, 1, 12, 0),
        summary="Unrelated local news.",
    )
    temp_db.upsert_story(
        ScoredItem(item=noise, relevance_score=0.04, matched_categories=[]),
        primary_category="uncategorized",
        states=["VA"],
    )

    out, counts = _build(tmp_path, sample_config, temp_db)

    assert (out / "story" / "keep.html").exists()
    assert not (out / "story" / "noise.html").exists()  # noise page not generated
    assert counts["stories"] == 1
    # No state page for a state that only had noise.
    assert not (out / "states" / "VA.html").exists()
    # And the client-side search index excludes it.
    data = json.loads((out / "search-index.json").read_text())
    assert {e["url"] for e in data} == {"/myrepo/story/keep.html"}


def test_links_are_rewritten_with_base_path(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    index = (out / "index.html").read_text()
    # Internal links and assets are base-prefixed and point at .html files.
    assert "/myrepo/story/a1.html" in index
    assert "/myrepo/static/style.css" in index
    # No bare server-style root links remain.
    assert 'href="/story/' not in index
    assert 'href="/static/' not in index
    # External source links are untouched.
    story = (out / "story" / "a1.html").read_text()
    assert "https://example.com/a1" in story


def test_search_index_contents(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    data = json.loads((out / "search-index.json").read_text())
    assert len(data) == 1
    entry = data[0]
    assert entry["title"] == "CMS Star Ratings rule"
    assert entry["url"] == "/myrepo/story/a1.html"
    assert entry["category"] == "Policy / Regulatory Changes"
    # The client-side search page references its index.
    assert "search-index.json" in (out / "search.html").read_text()


def test_root_base_path(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "A story", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db, base="")
    index = (out / "index.html").read_text()
    assert "/story/a1.html" in index
    assert "/static/style.css" in index


def test_static_story_omits_post_widget(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "A story", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db, base="")
    story = (out / "story" / "a1.html").read_text()
    # Static export drops the interactive POST widget (no server to post to).
    assert "fetch('/feedback'" not in story
    # The explainer page is exported too.
    assert (out / "about-feedback.html").exists()


def test_static_feed_omits_card_rating(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "A story", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db, base="")
    index = (out / "index.html").read_text()
    # No dead POST controls on the static feed.
    assert "card-feedback" not in index
    assert '"/feedback"' not in index


def test_static_story_mounts_giscus_when_configured(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "A story", category="policy_regulatory")
    sample_config.giscus_repo = "owner/repo"
    sample_config.giscus_repo_id = "R_kgABC"
    sample_config.giscus_category_id = "DIC_kwABC"
    out, _ = _build(tmp_path, sample_config, temp_db, base="")
    story = (out / "story" / "a1.html").read_text()
    # giscus binds to the story's stable item_id via mapping: specific.
    assert "giscus.app/client.js" in story
    assert 'data-mapping="specific"' in story
    assert 'data-term="a1"' in story
    assert 'data-repo="owner/repo"' in story


def test_map_path_pagination():
    # Page 1 (or no page) keeps the canonical filename.
    assert _map_path("/", "/r") == "/r/index.html"
    assert _map_path("/?page=1", "/r") == "/r/index.html"
    # Pages 2+ get a -<page> suffix that matches the generated files.
    assert _map_path("/?page=2", "/r") == "/r/index-2.html"
    assert _map_path("/topics/x?page=3", "/r") == "/r/topics/x-3.html"
    assert _map_path("/states/TX?page=2", "") == "/states/TX-2.html"
    assert _map_path("/candidates?page=2", "/r") == "/r/candidates-2.html"
    # Non-paginated routes are untouched by the page suffix.
    assert _map_path("/static/style.css", "/r") == "/r/static/style.css"
    assert _map_path("/story/a1", "/r") == "/r/story/a1.html"
    # Angles is a single page; any ?days= preset collapses to it.
    assert _map_path("/angles", "/r") == "/r/angles.html"
    assert _map_path("/angles?days=14", "/r") == "/r/angles.html"
    # Timeline pages map like the other scoped routes; ?days= collapses too.
    assert _map_path("/timeline", "/r") == "/r/timeline.html"
    assert _map_path("/timeline?days=7", "/r") == "/r/timeline.html"
    # Explicit window pages (D5) map like the other /timeline/ scoped routes.
    assert _map_path("/timeline/w/7", "/r") == "/r/timeline/w/7.html"
    assert _map_path("/timeline/w/all", "/r") == "/r/timeline/w/all.html"
    assert _map_path("/timeline/topics/x", "/r") == "/r/timeline/topics/x.html"
    assert (
        _map_path("/timeline/payers/humana", "/r") == "/r/timeline/payers/humana.html"
    )
    assert _map_path("/timeline/states/TX", "/r") == "/r/timeline/states/TX.html"
    # The legacy /post-ideas alias maps to the same static Angles file (a
    # separate meta-refresh stub catches direct hits on post-ideas.html).
    assert _map_path("/post-ideas", "/r") == "/r/angles.html"
    assert _map_path("/post-ideas?days=14", "/r") == "/r/angles.html"


def test_angles_exported(tmp_path, sample_config, temp_db):
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db)

    page = (out / "angles.html").read_text()
    assert "Angles" in page
    # The live-only period picker is dropped from the static page.
    assert "?days=" not in page
    # Every page's nav link to it is rewritten to the static Angles file.
    index = (out / "index.html").read_text()
    assert "/myrepo/angles.html" in index
    # No bare server-style route link to the old or new path survives.
    assert 'href="/angles"' not in index
    assert 'href="/post-ideas"' not in index


def test_legacy_post_ideas_redirect_stub(tmp_path, sample_config, temp_db):
    """The renamed page leaves a meta-refresh stub at the old /post-ideas URL so
    static-host bookmarks bounce to angles.html (no server to issue a 301)."""
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db)

    stub = (out / "post-ideas.html").read_text()
    assert 'http-equiv="refresh"' in stub
    assert "url=/myrepo/angles.html" in stub
    # A canonical link and a plain fallback anchor for clients that don't refresh.
    assert 'rel="canonical" href="/myrepo/angles.html"' in stub
    assert 'href="/myrepo/angles.html"' in stub
    # It's a self-contained stub, not a rendered Angles page.
    assert "Causal chains in motion" not in stub


def test_angles_causal_model_survives_export(tmp_path, sample_config, temp_db):
    """A causal-chain card plus the declared-model explainer render into flat
    HTML. The About-this-model panel is JS-free (a <details>), so it survives the
    static export intact."""
    # Two recent stories that each match both policy and financial → the
    # policy→financial edge forms a causal-chain card in the current window.
    recent = datetime.now() - timedelta(days=1)
    for i in range(2):
        item = NormalizedItem(
            item_id=f"chain{i}",
            source_name="Healthcare Dive",
            source_type="rss",
            source_priority=3,
            source_tags=["industry"],
            title=f"CMS rate notice squeezes Medicare Advantage margins {i}",
            link=f"https://example.com/chain{i}",
            published_date=recent - timedelta(minutes=i),
            summary="CMS rate notice pressures Medicare Advantage plan margins.",
        )
        temp_db.upsert_story(
            ScoredItem(
                item=item,
                relevance_score=0.7,
                matched_categories=["policy_regulatory", "financial_pressure"],
            ),
            primary_category="policy_regulatory",
            states=[],
        )

    out, _ = _build(tmp_path, sample_config, temp_db)

    page = (out / "angles.html").read_text()
    # The causal partition heading and a chain card's model-evidence line.
    assert "Causal chains in motion" in page
    assert "Model evidence" in page
    # The declared-model explainer survives export as a JS-free <details> panel.
    assert "<details" in page


def test_static_search_page_has_streamlined_nav(tmp_path, sample_config, temp_db):
    """Pins the hand-maintained _SEARCH_HTML nav to the streamlined layout."""
    _seed(temp_db, "a1", "A story", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db)
    search = (out / "search.html").read_text()
    for tail in (
        "index.html",
        "timeline.html",
        "briefing.html",
        "angles.html",
        "sources.html",
        "candidates.html",
        "status.html",
    ):
        assert f"/myrepo/{tail}" in search
    assert "System ▾" in search
    # The System ▾ trigger stays keyboard-focusable on the static search page.
    assert 'class="nav-label" tabindex="0"' in search


def test_static_angles_empty_state_omits_period_advice(
    tmp_path, sample_config, temp_db
):
    """The static export has no period picker, so its empty state can't tell
    readers to 'widen the period' when the window is empty."""
    # A 2024-dated story archives (so the page builds) but falls outside the
    # default recent window, leaving the Angles page in its empty state.
    _seed(temp_db, "old", "Aged signal", category="policy_regulatory")
    out, _ = _build(tmp_path, sample_config, temp_db)
    page = (out / "angles.html").read_text()
    normalized = " ".join(page.split())
    assert "No signals in this period yet." in normalized
    assert "Widen the period" not in normalized


def test_feed_paginates_into_numbered_files(tmp_path, sample_config, temp_db):
    sample_config.web_page_size = 2
    _seed_n(temp_db, 5)

    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    # 5 stories / 2 per page = 3 pages.
    assert (out / "index.html").exists()
    assert (out / "index-2.html").exists()
    assert (out / "index-3.html").exists()
    assert not (out / "index-4.html").exists()

    index = (out / "index.html").read_text()
    assert "Page 1 of 3" in index
    # Page 1's pager points forward to page 2's static file.
    assert "/myrepo/index-2.html" in index
    # No raw server-style pager links survive the rewrite.
    assert 'href="/?page=' not in index

    page2 = (out / "index-2.html").read_text()
    # Page 2 links back to page 1 (canonical index.html) and on to page 3.
    assert "/myrepo/index.html" in page2
    assert "/myrepo/index-3.html" in page2
    assert "Page 2 of 3" in page2


def test_feed_single_page_omits_pager(tmp_path, sample_config, temp_db):
    sample_config.web_page_size = 25
    _seed_n(temp_db, 3)

    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    assert (out / "index.html").exists()
    assert not (out / "index-2.html").exists()
    # The pager nav only renders when there's more than one page.
    assert '<nav class="pagination">' not in (out / "index.html").read_text()


def test_topic_and_state_feeds_paginate(tmp_path, sample_config, temp_db):
    sample_config.web_page_size = 2
    _seed_n(temp_db, 3, category="policy_regulatory", states=["TX"], prefix="t")

    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    # 3 stories in the topic and state → 2 pages each.
    assert (out / "topics" / "policy_regulatory.html").exists()
    assert (out / "topics" / "policy_regulatory-2.html").exists()
    assert (out / "states" / "TX.html").exists()
    assert (out / "states" / "TX-2.html").exists()

    topic = (out / "topics" / "policy_regulatory.html").read_text()
    assert "/myrepo/topics/policy_regulatory-2.html" in topic
    state = (out / "states" / "TX.html").read_text()
    assert "/myrepo/states/TX-2.html" in state


def test_payer_pages_exported(tmp_path, sample_config, temp_db):
    item = NormalizedItem(
        item_id="p1",
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title="Humana flags Medicare Advantage margin pressure",
        link="https://example.com/p1",
        published_date=datetime(2024, 1, 1, 12, 0),
        summary="Humana margin summary.",
    )
    temp_db.upsert_story(
        ScoredItem(
            item=item,
            relevance_score=0.7,
            matched_categories=["financial_pressure"],
            matched_entities=["Humana"],
        ),
        primary_category="financial_pressure",
        states=[],
    )

    out, counts = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    assert (out / "payers.html").exists()
    assert (out / "payers" / "humana.html").exists()
    detail = (out / "payers" / "humana.html").read_text()
    assert "margin pressure" in detail
    overview = (out / "payers.html").read_text()
    assert "/myrepo/payers/humana.html" in overview
    assert counts["payers"] == len(PAYER_GROUPS)
    # Route-to-file mapping covers payer paths.
    assert _map_path("/payers", "/myrepo") == "/myrepo/payers.html"
    assert (
        _map_path("/payers/humana?page=2", "/myrepo") == "/myrepo/payers/humana-2.html"
    )


def test_status_sparkline_survives_export(tmp_path, sample_config, temp_db):
    """The inline-SVG trend renders to static HTML (no JS, no rewritten attrs)."""
    _seed(temp_db, "a1", "CMS Star Ratings rule", category="policy_regulatory")

    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    status = (out / "status.html").read_text()
    assert "Signal volume" in status
    assert "<polyline" in status and 'class="spark-line"' in status
    # The polyline geometry uses `points`, not href/src/action, so the export
    # link-rewriter leaves it untouched (no /myrepo prefix injected into it).
    assert "points=" in status


def test_export_hides_duplicate_stories(tmp_path, sample_config, temp_db):
    """The static feed shows the representative; the duplicate is not a feed row."""
    _seed(
        temp_db, "rep", "UnitedHealth insulin settlement", category="policy_regulatory"
    )
    # A duplicate of the representative (different source), marked via upsert.
    dup_item = NormalizedItem(
        item_id="dup",
        source_name="Beckers",
        source_type="rss",
        source_priority=3,
        source_tags=[],
        title="UnitedHealth insulin settlement reached",
        link="https://example.com/dup",
        published_date=datetime(2024, 1, 1, 12, 0),
        summary="dup summary.",
    )
    temp_db.upsert_story(
        ScoredItem(
            item=dup_item, relevance_score=0.7, matched_categories=["policy_regulatory"]
        ),
        primary_category="policy_regulatory",
        duplicate_of="rep",
    )

    out, counts = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    index = (out / "index.html").read_text()
    assert "Healthcare Dive" in index  # representative in the feed
    assert "Beckers" not in index  # duplicate hidden from the feed
    assert counts["stories"] == 1  # only representatives are page-rendered as feed
    # The representative's own page lists the duplicate.
    rep_page = (out / "story" / "rep.html").read_text()
    assert "Also reported by" in rep_page and "Beckers" in rep_page


def test_feed_timelines_survive_export(tmp_path, sample_config, temp_db):
    """Per-card coverage timelines render into static HTML; the picker does not."""
    item = NormalizedItem(
        item_id="uhc-recent",
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title="UnitedHealthcare expands service area",
        link="https://example.com/uhc-recent",
        published_date=datetime.utcnow(),  # inside the default window
        summary="Recent UHC signal.",
    )
    temp_db.upsert_story(
        ScoredItem(
            item=item,
            relevance_score=0.7,
            matched_categories=["membership_movement"],
            matched_entities=["UnitedHealthcare"],
        ),
        primary_category="membership_movement",
    )

    out, _ = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    index = (out / "index.html").read_text()
    # The inline-SVG timeline (geometry only) survives the export untouched.
    assert "card-timeline" in index and 'class="spark-line"' in index
    # The reader control needs a live server, so it's frozen out of the export.
    assert "period-picker" not in index
    assert "?days=" not in index
    # The caption's link is rewritten to the payer's static timeline page.
    assert "timeline/payers/unitedhealthcare.html" in index


def test_timeline_pages_exported(tmp_path, sample_config, temp_db):
    """The /timeline page and every scoped variant a link can target export."""
    item = NormalizedItem(
        item_id="tl-1",
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title="Humana expands in Texas",
        link="https://example.com/tl-1",
        published_date=datetime.utcnow(),  # inside the default window
        summary="Recent Humana signal.",
    )
    temp_db.upsert_story(
        ScoredItem(
            item=item,
            relevance_score=0.7,
            matched_categories=["membership_movement"],
            matched_entities=["Humana"],
        ),
        primary_category="membership_movement",
        states=["TX"],
    )

    out, counts = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    assert (out / "timeline.html").exists()
    assert (out / "timeline" / "topics" / "policy_regulatory.html").exists()
    assert (out / "timeline" / "payers" / "humana.html").exists()
    assert (out / "timeline" / "states" / "TX.html").exists()
    # The emergent-thread lane exports too, frozen at the default window.
    assert (out / "timeline" / "threads.html").exists()
    # The 5 explicit lookback windows (D5) export alongside the default page.
    for token in ("7", "90", "180", "365", "all"):
        assert (out / "timeline" / "w" / f"{token}.html").exists()
    assert counts["timelines"] == (
        1  # root /timeline
        + 5  # /timeline/w/{7,90,180,365,all}
        + 1  # /timeline/threads lane
        + len(sample_config.categories)
        + len(PAYER_GROUPS)
        + 1  # the one state with stories
    )

    page = (out / "timeline.html").read_text()
    # The recent story plots as a labeled callout card whose link is rewritten
    # to the static story page; the root lookback picker survives the export
    # as plain-path chips, rewritten just like any other static link.
    assert 'class="callout"' in page
    assert "/myrepo/story/tl-1.html" in page
    assert "/myrepo/timeline/w/7.html" in page
    assert "/myrepo/timeline/w/all.html" in page
    assert "?days=" not in page
    # The nav on every exported page reaches the static timeline file.
    assert "/myrepo/timeline.html" in (out / "index.html").read_text()

    # A scoped window's own ?days= picker needs a live server, so — like the
    # root page's callout copy — it's dropped from the static export.
    scoped = (out / "timeline" / "topics" / "policy_regulatory.html").read_text()
    assert "period-picker" not in scoped

    # An empty scoped window keeps the static-appropriate empty state (no
    # "widen the window" advice — there's no picker to widen it with).
    assert "No signals in this window." in " ".join(scoped.split())
    assert "try a wider window" not in scoped

    # Every window page renders too (the "all" page reaches back further).
    window_all = (out / "timeline" / "w" / "all.html").read_text()
    assert "all time" in window_all
    assert "/myrepo/story/tl-1.html" in window_all


def _seed_recent(store, item_id, title, *, category, entities=None):
    """A story dated ``now`` so it lands inside the timeline's default window."""
    item = NormalizedItem(
        item_id=item_id,
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title=title,
        link=f"https://example.com/{item_id}",
        published_date=datetime.utcnow(),
        summary=f"{title} summary.",
    )
    store.upsert_story(
        ScoredItem(
            item=item,
            relevance_score=0.7,
            matched_categories=[category],
            matched_entities=entities or [],
        ),
        primary_category=category,
        states=[],
    )


def test_thread_detail_pages_exported(tmp_path, sample_config, temp_db):
    """Each clustered thread gets its own static detail page, data-derived
    like /timeline/states/{code}, and the frozen lane page's row links all
    resolve to files this export actually wrote (no dangling hrefs)."""
    _seed_recent(
        temp_db,
        "th-1",
        "CMS finalizes Star Ratings methodology for Medicare Advantage",
        category="policy_regulatory",
        entities=["CMS"],
    )
    _seed_recent(
        temp_db,
        "th-2",
        "CMS Star Ratings methodology update for Medicare Advantage plans",
        category="policy_regulatory",
        entities=["CMS"],
    )
    # An unrelated recent story stays "Ungrouped signals" -- it must not get
    # a thread detail page of its own.
    _seed_recent(
        temp_db,
        "solo",
        "Aetna launches value-based care partnership network",
        category="competitive_strategy",
        entities=["Aetna"],
    )

    out, counts = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    thread_files = sorted((out / "timeline" / "threads").glob("*.html"))
    assert [f.name for f in thread_files] == ["th-1.html"]
    detail = thread_files[0].read_text()
    assert re.search(r"star|ratings|methodolog", detail, re.I)

    assert counts["timelines"] == (
        1  # root /timeline
        + 5  # /timeline/w/{7,90,180,365,all}
        + 1  # /timeline/threads lane
        + 1  # the one thread's own detail page
        + len(sample_config.categories)
        + len(PAYER_GROUPS)
        + len(temp_db.get_state_counts(min_score=sample_config.archive_min_score))
    )

    # This step's main failure mode: every href the frozen lane page emits
    # into a thread must correspond to a file actually written.
    lane_page = (out / "timeline" / "threads.html").read_text()
    hrefs = re.findall(r'href="(/myrepo/timeline/threads/[^"]+)"', lane_page)
    assert hrefs  # sanity: the lane actually linked at least one thread
    for href in hrefs:
        assert (out / href[len("/myrepo/") :]).exists(), f"dangling link: {href}"


def _seed_dated(store, item_id, title, *, category, entities=None, days_ago=0):
    """Like _seed_recent, but with a controllable event date -- needed so two
    threads land in the strict temporal order threads.build_thread_links
    requires before it will draw a "leads to" chip between them."""
    item = NormalizedItem(
        item_id=item_id,
        source_name="Healthcare Dive",
        source_type="rss",
        source_priority=3,
        source_tags=["industry"],
        title=title,
        link=f"https://example.com/{item_id}",
        published_date=datetime.utcnow() - timedelta(days=days_ago),
        summary=f"{title} summary.",
    )
    store.upsert_story(
        ScoredItem(
            item=item,
            relevance_score=0.7,
            matched_categories=[category],
            matched_entities=entities or [],
        ),
        primary_category=category,
        states=[],
    )


def test_thread_leads_to_chip_exports_with_no_script_and_resolves(
    tmp_path, sample_config, temp_db
):
    """The lane's new "leads to" chip (step 5: layer bands + causal-cascade
    links between threads) survives static export intact: the frozen lane
    page still carries no <script> (the whole timeline stays JS-free/static-
    export-safe), and the chip's href resolves to a file this export wrote --
    same no-dangling-link guarantee as the plain thread-detail links."""
    # A Star Ratings (policy) thread, then -- later in the window -- an MLR
    # (financial) thread, both mentioning Humana: a declared causal edge,
    # temporal precedence, and shared evidence (the "@humana" token) all at
    # once, so build_thread_links draws exactly one link between them.
    _seed_dated(
        temp_db,
        "L1",
        "CMS finalizes Star Ratings methodology for Medicare Advantage",
        category="policy_regulatory",
        entities=["Humana"],
        days_ago=10,
    )
    _seed_dated(
        temp_db,
        "L2",
        "CMS Star Ratings methodology update for Medicare Advantage plans",
        category="policy_regulatory",
        entities=["Humana"],
        days_ago=9,
    )
    _seed_dated(
        temp_db,
        "L3",
        "Humana warns of rising medical loss ratio and margin pressure",
        category="financial_pressure",
        entities=["Humana"],
        days_ago=2,
    )
    _seed_dated(
        temp_db,
        "L4",
        "Humana flags rising medical loss ratio squeezing margin",
        category="financial_pressure",
        entities=["Humana"],
        days_ago=1,
    )

    out, _counts = _build(tmp_path, sample_config, temp_db, base="/myrepo")

    assert (out / "timeline" / "threads.html").exists()
    lane_page = (out / "timeline" / "threads.html").read_text()
    assert "<script" not in lane_page
    assert 'class="strip-band' in lane_page  # the band header exported too
    assert 'class="strip-link"' in lane_page

    hrefs = re.findall(r'href="(/myrepo/timeline/threads/[^"]+)"', lane_page)
    assert hrefs
    for href in hrefs:
        assert (out / href[len("/myrepo/") :]).exists(), f"dangling link: {href}"

    # The reciprocal "caused by" back-link on the downstream thread's own
    # exported page is also script-free.
    for f in sorted((out / "timeline" / "threads").glob("*.html")):
        assert "<script" not in f.read_text()


def test_thread_cap_still_exports_every_thread_including_folded_ones(
    tmp_path, sample_config, temp_db
):
    """thread_max_rows caps what the frozen /timeline/threads CHART draws,
    not what gets exported: every clustered thread -- kept or folded -- still
    gets its own static detail page, and every href the frozen (capped) lane
    page emits still resolves to a file this export wrote."""
    # Three lexically distinct 2-story thread pairs (mirrors
    # tests/test_web.py's _seed_three_threads_and_a_solo) plus one unrelated
    # story that stays "Ungrouped signals".
    _seed_recent(
        temp_db,
        "th-1",
        "CMS finalizes Star Ratings methodology for Medicare Advantage",
        category="policy_regulatory",
        entities=["CMS"],
    )
    _seed_recent(
        temp_db,
        "th-2",
        "CMS Star Ratings methodology update for Medicare Advantage plans",
        category="policy_regulatory",
        entities=["CMS"],
    )
    _seed_recent(
        temp_db,
        "th-3",
        "Humana warns of rising medical loss ratio and margin pressure",
        category="financial_pressure",
        entities=["Humana"],
    )
    _seed_recent(
        temp_db,
        "th-4",
        "Humana flags rising medical loss ratio squeezing margin",
        category="financial_pressure",
        entities=["Humana"],
    )
    _seed_recent(
        temp_db,
        "th-5",
        "Aetna faces backlash over prior authorization denial rates for "
        "Medicare Advantage",
        category="policy_regulatory",
        entities=["Aetna"],
    )
    _seed_recent(
        temp_db,
        "th-6",
        "Aetna criticized for prior authorization denial rates in Medicare "
        "Advantage plans",
        category="policy_regulatory",
        entities=["Aetna"],
    )
    _seed_recent(
        temp_db,
        "solo",
        "Molina expands footprint into three additional states",
        category="membership_movement",
        entities=["Molina"],
    )

    cfg = dataclasses.replace(sample_config, thread_max_rows=2)
    out, counts = _build(tmp_path, cfg, temp_db, base="/myrepo")

    # All three threads get their own detail page -- the cap never shrinks
    # the export, only the frozen lane page's own row count.
    thread_files = sorted((out / "timeline" / "threads").glob("*.html"))
    assert [f.name for f in thread_files] == ["th-1.html", "th-3.html", "th-5.html"]
    assert counts["timelines"] == (
        1  # root /timeline
        + 5  # /timeline/w/{7,90,180,365,all}
        + 1  # /timeline/threads lane
        + 3  # all three threads' own detail pages, capped or not
        + len(cfg.categories)
        + len(PAYER_GROUPS)
        + len(temp_db.get_state_counts(min_score=cfg.archive_min_score))
    )

    # The frozen lane page itself only draws the capped rows plus the two
    # aggregate rows -- 2 kept + "+1 smaller threads" + "Ungrouped signals".
    lane_page = (out / "timeline" / "threads.html").read_text()
    assert lane_page.count('class="strip-label') == 4
    assert "+1 smaller threads" in lane_page
    assert "Ungrouped signals" in lane_page

    # Every href the (capped) lane page emits into a thread still resolves to
    # an exported file -- no dangling links, same guarantee as the uncapped
    # case, and it must never link the "+N smaller threads" aggregate row.
    hrefs = re.findall(r'href="(/myrepo/timeline/threads/[^"]+)"', lane_page)
    assert hrefs
    for href in hrefs:
        assert (out / href[len("/myrepo/") :]).exists(), f"dangling link: {href}"
    assert "/myrepo/timeline/threads/smaller-threads" not in lane_page

    # The folded thread's own page is still real and reachable by URL even
    # though the frozen lane page never links to it.
    folded_names = {f.name for f in thread_files} - {
        href.rsplit("/", 1)[-1] + ".html" for href in hrefs
    }
    assert folded_names, "expected at least one folded thread with no lane link"
    for name in folded_names:
        detail = (out / "timeline" / "threads" / name).read_text()
        assert "<script" not in detail
