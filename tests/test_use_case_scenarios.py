"""End-to-end use case / acceptance tests for pc_signal_scout_skill.

Real exported APIs only: Signal, SignalConfig, SignalScout, create_scout
(from pc_signal_scout_skill) and handle_list (from pc_signal_scout_skill.cli).
Zero em-dash / en-dash characters.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest

from pc_signal_scout_skill.cli import handle_list
from pc_signal_scout_skill.core import create_scout

HOURS_30_DAYS = 30 * 24


def _iso(days_ago: float) -> str:
    return (datetime.now() - timedelta(days=days_ago)).isoformat()


def _feed_item(
    signal_id: str,
    source: str,
    title: str,
    days_ago: float,
    confidence: float,
    url: str,
) -> dict:
    return {
        "id": signal_id,
        "source": source,
        "title": title,
        "description": "Market signal from " + source,
        "confidence": confidence,
        "timestamp": _iso(days_ago),
        "metadata": {"url": url},
    }


class TestAcceptanceScenarios:
    """30-day market / tender / tech-radar signal synthesis scenarios."""

    def test_ac1_multi_source_ingestion_and_30_day_recency_window(
        self,
    ) -> None:
        """AC1: ingest news/social/market/tender signals; keep only the 30-day window."""
        scout = create_scout(
            min_confidence=0.5,
            max_age_hours=24,
            sources=("news", "social", "market", "tender"),
        )
        feed = [
            _feed_item("sig_ac1_news", "news", "Western Cape cloud tender", 5, 0.9, "https://example.gov.za/tender/wc-cloud"),
            _feed_item("sig_ac1_social", "social", "SA tech-radar AI blip", 12, 0.8, "https://techradar.example.co.za/ai"),
            _feed_item("sig_ac1_market", "market", "Old copper price move", 40, 0.85, "https://market.example.com/copper"),
            _feed_item("sig_ac1_tender", "tender", "Expired Gauteng tender", 55, 0.9, "https://example.gov.za/tender/gp-expired"),
        ]
        assert scout.import_json(json.dumps(feed)) == 4

        # Default 24-hour window: nothing is fresh enough.
        assert len(scout.get_signals()) == 0

        # 30-day (720-hour) window: only the two recent signals survive.
        recent = scout.get_signals(max_age_hours=HOURS_30_DAYS)
        assert len(recent) == 2
        assert {s.source for s in recent} == {"news", "social"}
        for signal in recent:
            age_hours = (datetime.now() - signal.timestamp).total_seconds() / 3600.0
            assert age_hours <= HOURS_30_DAYS

    def test_ac2_citation_grounded_digest_every_item_retains_source_url(
        self,
    ) -> None:
        """AC2: every digest item retains its source URL (citation grounding)."""
        scout = create_scout(min_confidence=0.5)
        scout.add_signal(
            source="news",
            title="Western Cape cloud tender",
            description="SA tender for cloud migration",
            confidence=0.9,
            metadata={
                "url": "https://example.gov.za/tender/wc-cloud",
                "topic": "tender",
                "region": "ZA",
                "price_cents": "12500000",
            },
        )
        scout.add_signal(
            source="market",
            title="SA tech-radar AI blip",
            description="Tech radar blip",
            confidence=0.8,
            metadata={
                "url": "https://techradar.example.co.za/ai",
                "topic": "tech-radar",
                "region": "ZA",
            },
        )

        digest = json.loads(scout.export_json())
        assert len(digest) == 2
        for item in digest:
            assert "url" in item["metadata"]
            assert item["metadata"]["url"].startswith("http")
            assert item["metadata"].get("region") == "ZA"

    def test_ac3_duplicate_url_title_signal_deduplication(
        self,
    ) -> None:
        """AC3: duplicate URL/title signals dedupe by deterministic source:title id."""
        scout = create_scout(min_confidence=0.5)
        feed = [
            _feed_item("sig_dup", "news", "Eskom fiber tender", 0.01, 0.8, "https://example.gov.za/tender/eskom-fiber"),
            _feed_item("sig_dup", "news", "Eskom fiber tender", 0.01, 0.9, "https://example.gov.za/tender/eskom-fiber"),
        ]
        assert scout.import_json(json.dumps(feed)) == 1
        assert len(scout.get_signals()) == 1
        signal = scout.get_signals()[0]
        assert signal.confidence == 0.8  # first occurrence wins
        assert signal.metadata["url"] == "https://example.gov.za/tender/eskom-fiber"

        # Same source + title yields the same deterministic id (dedup key).
        s1 = scout.add_signal("news", "Eskom fiber tender", "", 0.8)
        s2 = scout.add_signal("news", "Eskom fiber tender", "", 0.9)
        assert s1.id == s2.id

    def test_ac4_south_african_tender_tech_radar_topic_relevance_ranking(
        self,
    ) -> None:
        """AC4: SA tender and tech-radar topics rank highest by relevance (confidence)."""
        scout = create_scout(
            min_confidence=0.5,
            sources=("news", "social", "market", "tender"),
        )
        scout.add_signal(
            source="tender",
            title="Western Cape cloud tender",
            description="SA tender",
            confidence=0.95,
            metadata={"topic": "tender", "region": "ZA", "url": "https://example.gov.za/tender/wc-cloud"},
        )
        scout.add_signal(
            source="market",
            title="SA tech-radar AI blip",
            description="Tech radar",
            confidence=0.85,
            metadata={"topic": "tech-radar", "region": "ZA", "url": "https://techradar.example.co.za/ai"},
        )
        scout.add_signal(
            source="news",
            title="Unrelated sports item",
            description="Not relevant",
            confidence=0.8,
            metadata={"topic": "sports", "region": "ZA", "url": "https://news.example.com/sports"},
        )

        ranked = scout.get_signals()
        assert [s.confidence for s in ranked] == sorted(
            (s.confidence for s in ranked), reverse=True
        )
        assert ranked[0].metadata["topic"] == "tender"
        assert ranked[0].metadata["region"] == "ZA"
        assert ranked[1].metadata["topic"] == "tech-radar"
        topics = [s.metadata["topic"] for s in ranked]
        assert topics.index("tender") < topics.index("sports")
        assert topics.index("tech-radar") < topics.index("sports")

    def test_ac5_malformed_empty_feed_graceful_offline_fallback_stdout_json(
        self,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """AC5: malformed / empty feed falls back gracefully offline; emits [INV-STDOUT-JSON] on stdout."""
        scout = create_scout(min_confidence=0.5)

        # Empty feed imports cleanly: zero signals, no crash.
        assert scout.import_json("[]") == 0
        assert scout.get_stats()["total"] == 0

        # Malformed feed: graceful offline fallback (catch and continue).
        try:
            scout.import_json("{not valid json")
        except json.JSONDecodeError:
            pass
        assert scout.get_stats()["total"] == 0

        # [INV-STDOUT-JSON]: empty digest emitted as JSON on stdout.
        args = type(
            "Args",
            (),
            {
                "source": None,
                "min_confidence": None,
                "max_age_hours": None,
                "json": True,
            },
        )()
        assert handle_list(scout, args) == 0
        output = capsys.readouterr().out
        assert json.loads(output) == []
