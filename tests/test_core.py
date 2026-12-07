"""Tests for core module."""

import json
from datetime import datetime, timedelta

import pytest

from pc_signal_scout_skill.core import SignalScout, create_scout
from pc_signal_scout_skill.models import Signal, SignalConfig


class TestSignalScout:
    """Tests for SignalScout."""

    def test_init_default_config(self) -> None:
        scout = SignalScout()
        assert scout.config.min_confidence == 0.7
        assert scout.config.max_age_hours == 24
        assert scout.config.sources == ("news", "social", "market")

    def test_init_custom_config(self) -> None:
        config = SignalConfig(min_confidence=0.5, max_age_hours=12, sources=("news",))
        scout = SignalScout(config)
        assert scout.config.min_confidence == 0.5
        assert scout.config.max_age_hours == 12
        assert scout.config.sources == ("news",)

    def test_add_signal_success(self) -> None:
        scout = SignalScout()
        signal = scout.add_signal(
            source="news",
            title="Breaking News",
            description="Something happened",
            confidence=0.9,
            metadata={"category": "politics"},
        )
        assert signal.id.startswith("sig_")
        assert signal.source == "news"
        assert signal.title == "Breaking News"
        assert signal.confidence == 0.9
        assert signal.metadata == {"category": "politics"}
        assert len(scout._signals) == 1

    def test_add_signal_invalid_source(self) -> None:
        scout = SignalScout()
        with pytest.raises(ValueError, match="source 'invalid' not in configured sources"):
            scout.add_signal(
                source="invalid",
                title="Test",
                description="",
                confidence=0.8,
            )

    def test_add_signal_below_min_confidence(self) -> None:
        scout = SignalScout(SignalConfig(min_confidence=0.7))
        with pytest.raises(ValueError, match="confidence 0.5 below minimum 0.7"):
            scout.add_signal(
                source="news",
                title="Test",
                description="",
                confidence=0.5,
            )

    def test_add_signal_at_min_confidence(self) -> None:
        scout = SignalScout(SignalConfig(min_confidence=0.7))
        signal = scout.add_signal(
            source="news",
            title="Test",
            description="",
            confidence=0.7,
        )
        assert signal.confidence == 0.7

    def test_add_multiple_signals(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("social", "Signal 2", "", 0.9)
        scout.add_signal("market", "Signal 3", "", 0.7)
        assert len(scout._signals) == 3

    def test_get_signals_all(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("social", "Signal 2", "", 0.9)
        scout.add_signal("market", "Signal 3", "", 0.7)

        signals = scout.get_signals()
        assert len(signals) == 3
        # Should be sorted by confidence descending
        assert signals[0].confidence == 0.9
        assert signals[1].confidence == 0.8
        assert signals[2].confidence == 0.7

    def test_get_signals_filter_by_source(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "News 1", "", 0.8)
        scout.add_signal("news", "News 2", "", 0.9)
        scout.add_signal("social", "Social 1", "", 0.7)

        signals = scout.get_signals(source="news")
        assert len(signals) == 2
        assert all(s.source == "news" for s in signals)

    def test_get_signals_filter_by_min_confidence(self) -> None:
        scout = SignalScout(SignalConfig(min_confidence=0.5))
        scout.add_signal("news", "High", "", 0.9)
        scout.add_signal("news", "Medium", "", 0.7)
        scout.add_signal("news", "Low", "", 0.5)

        signals = scout.get_signals(min_confidence=0.8)
        assert len(signals) == 1
        assert signals[0].confidence == 0.9

    def test_get_signals_filter_by_max_age(self) -> None:
        scout = SignalScout()
        # Add a fresh signal
        scout.add_signal("news", "Fresh", "", 0.8)
        # Manually add an old signal
        old_signal = Signal(
            id="old-1",
            source="news",
            title="Old",
            description="",
            confidence=0.9,
            timestamp=datetime.now() - timedelta(hours=48),
            metadata={},
        )
        scout._signals.append(old_signal)

        signals = scout.get_signals(max_age_hours=24)
        assert len(signals) == 1
        assert signals[0].title == "Fresh"

    def test_get_signal_by_id_exists(self) -> None:
        scout = SignalScout()
        added = scout.add_signal("news", "Test", "", 0.8)
        found = scout.get_signal_by_id(added.id)
        assert found is not None
        assert found.id == added.id

    def test_get_signal_by_id_not_exists(self) -> None:
        scout = SignalScout()
        found = scout.get_signal_by_id("nonexistent")
        assert found is None

    def test_clear_signals(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("social", "Signal 2", "", 0.9)
        count = scout.clear_signals()
        assert count == 2
        assert len(scout._signals) == 0

    def test_clear_empty_signals(self) -> None:
        scout = SignalScout()
        count = scout.clear_signals()
        assert count == 0

    def test_get_stats_empty(self) -> None:
        scout = SignalScout()
        stats = scout.get_stats()
        assert stats["total"] == 0
        assert stats["by_source"] == {}
        assert stats["avg_confidence"] == 0.0
        assert stats["oldest"] is None
        assert stats["newest"] is None

    def test_get_stats_with_signals(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("news", "Signal 2", "", 0.9)
        scout.add_signal("social", "Signal 3", "", 0.7)

        stats = scout.get_stats()
        assert stats["total"] == 3
        assert stats["by_source"] == {"news": 2, "social": 1}
        assert stats["avg_confidence"] == pytest.approx(0.8, rel=1e-2)
        assert stats["oldest"] is not None
        assert stats["newest"] is not None

    def test_export_json(self) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Test", "Description", 0.8, {"key": "value"})
        json_str = scout.export_json()
        data = json.loads(json_str)
        assert len(data) == 1
        assert data[0]["id"].startswith("sig_")
        assert data[0]["source"] == "news"
        assert data[0]["title"] == "Test"
        assert data[0]["confidence"] == 0.8
        assert data[0]["metadata"] == {"key": "value"}

    def test_export_json_empty(self) -> None:
        scout = SignalScout()
        json_str = scout.export_json()
        data = json.loads(json_str)
        assert data == []

    def test_import_json(self) -> None:
        scout = SignalScout()
        json_str = json.dumps([
            {
                "id": "sig_abc123",
                "source": "news",
                "title": "Imported",
                "description": "From JSON",
                "confidence": 0.9,
                "timestamp": datetime.now().isoformat(),
                "metadata": {"imported": "true"},
            }
        ])
        count = scout.import_json(json_str)
        assert count == 1
        assert len(scout._signals) == 1
        assert scout._signals[0].title == "Imported"

    def test_import_json_duplicate(self) -> None:
        scout = SignalScout()
        signal = scout.add_signal("news", "Test", "", 0.8)
        json_str = json.dumps([
            {
                "id": signal.id,
                "source": "news",
                "title": "Test",
                "description": "",
                "confidence": 0.8,
                "timestamp": signal.timestamp.isoformat(),
                "metadata": {},
            }
        ])
        count = scout.import_json(json_str)
        assert count == 0
        assert len(scout._signals) == 1

    def test_import_json_multiple(self) -> None:
        scout = SignalScout()
        json_str = json.dumps([
            {
                "id": "sig_1",
                "source": "news",
                "title": "Signal 1",
                "description": "",
                "confidence": 0.8,
                "timestamp": datetime.now().isoformat(),
                "metadata": {},
            },
            {
                "id": "sig_2",
                "source": "social",
                "title": "Signal 2",
                "description": "",
                "confidence": 0.9,
                "timestamp": datetime.now().isoformat(),
                "metadata": {},
            },
        ])
        count = scout.import_json(json_str)
        assert count == 2
        assert len(scout._signals) == 2

    def test_deterministic_id_generation(self) -> None:
        scout = SignalScout()
        signal1 = scout.add_signal("news", "Same Title", "", 0.8)
        signal2 = scout.add_signal("news", "Same Title", "", 0.9)
        # Same source + title should generate same ID
        assert signal1.id == signal2.id

    def test_different_source_different_id(self) -> None:
        scout = SignalScout()
        signal1 = scout.add_signal("news", "Title", "", 0.8)
        signal2 = scout.add_signal("social", "Title", "", 0.8)
        assert signal1.id != signal2.id


class TestCreateScout:
    """Tests for create_scout factory function."""

    def test_create_scout_defaults(self) -> None:
        scout = create_scout()
        assert scout.config.min_confidence == 0.7
        assert scout.config.max_age_hours == 24
        assert scout.config.sources == ("news", "social", "market")

    def test_create_scout_custom(self) -> None:
        scout = create_scout(min_confidence=0.5, max_age_hours=12, sources=("news",))
        assert scout.config.min_confidence == 0.5
        assert scout.config.max_age_hours == 12
        assert scout.config.sources == ("news",)