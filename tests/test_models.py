"""Tests for models module."""

from datetime import datetime, timedelta

import pytest

from pc_signal_scout_skill.models import Signal, SignalConfig


class TestSignalConfig:
    """Tests for SignalConfig."""

    def test_default_config(self) -> None:
        config = SignalConfig()
        assert config.min_confidence == 0.7
        assert config.max_age_hours == 24
        assert config.sources == ("news", "social", "market")

    def test_custom_config(self) -> None:
        config = SignalConfig(min_confidence=0.5, max_age_hours=12, sources=("news",))
        assert config.min_confidence == 0.5
        assert config.max_age_hours == 12
        assert config.sources == ("news",)

    def test_invalid_min_confidence_high(self) -> None:
        with pytest.raises(ValueError, match="min_confidence must be between 0.0 and 1.0"):
            SignalConfig(min_confidence=1.5)

    def test_invalid_min_confidence_low(self) -> None:
        with pytest.raises(ValueError, match="min_confidence must be between 0.0 and 1.0"):
            SignalConfig(min_confidence=-0.1)

    def test_invalid_max_age_hours(self) -> None:
        with pytest.raises(ValueError, match="max_age_hours must be positive"):
            SignalConfig(max_age_hours=0)

    def test_invalid_empty_sources(self) -> None:
        with pytest.raises(ValueError, match="sources cannot be empty"):
            SignalConfig(sources=())


class TestSignal:
    """Tests for Signal."""

    def test_create_signal(self) -> None:
        signal = Signal(
            id="test-1",
            source="news",
            title="Test Signal",
            description="A test signal",
            confidence=0.8,
            timestamp=datetime.now(),
            metadata={"key": "value"},
        )
        assert signal.id == "test-1"
        assert signal.source == "news"
        assert signal.title == "Test Signal"
        assert signal.confidence == 0.8

    def test_create_signal_minimal(self) -> None:
        signal = Signal(
            id="test-2",
            source="social",
            title="Minimal",
            description="",
            confidence=0.5,
            timestamp=datetime.now(),
            metadata={},
        )
        assert signal.description == ""
        assert signal.metadata == {}

    def test_invalid_empty_id(self) -> None:
        with pytest.raises(ValueError, match="id cannot be empty"):
            Signal(
                id="",
                source="news",
                title="Test",
                description="",
                confidence=0.5,
                timestamp=datetime.now(),
                metadata={},
            )

    def test_invalid_empty_source(self) -> None:
        with pytest.raises(ValueError, match="source cannot be empty"):
            Signal(
                id="test",
                source="",
                title="Test",
                description="",
                confidence=0.5,
                timestamp=datetime.now(),
                metadata={},
            )

    def test_invalid_empty_title(self) -> None:
        with pytest.raises(ValueError, match="title cannot be empty"):
            Signal(
                id="test",
                source="news",
                title="",
                description="",
                confidence=0.5,
                timestamp=datetime.now(),
                metadata={},
            )

    def test_invalid_confidence_high(self) -> None:
        with pytest.raises(ValueError, match="confidence must be between 0.0 and 1.0"):
            Signal(
                id="test",
                source="news",
                title="Test",
                description="",
                confidence=1.5,
                timestamp=datetime.now(),
                metadata={},
            )

    def test_invalid_confidence_low(self) -> None:
        with pytest.raises(ValueError, match="confidence must be between 0.0 and 1.0"):
            Signal(
                id="test",
                source="news",
                title="Test",
                description="",
                confidence=-0.1,
                timestamp=datetime.now(),
                metadata={},
            )

    def test_is_stale_true(self) -> None:
        old_time = datetime.now() - timedelta(hours=48)
        signal = Signal(
            id="test",
            source="news",
            title="Old Signal",
            description="",
            confidence=0.8,
            timestamp=old_time,
            metadata={},
        )
        assert signal.is_stale(24) is True

    def test_is_stale_false(self) -> None:
        recent_time = datetime.now() - timedelta(hours=12)
        signal = Signal(
            id="test",
            source="news",
            title="Recent Signal",
            description="",
            confidence=0.8,
            timestamp=recent_time,
            metadata={},
        )
        assert signal.is_stale(24) is False

    def test_is_stale_exact_boundary(self) -> None:
        exact_time = datetime.now() - timedelta(hours=24)
        signal = Signal(
            id="test",
            source="news",
            title="Boundary Signal",
            description="",
            confidence=0.8,
            timestamp=exact_time,
            metadata={},
        )
        assert signal.is_stale(24) is True

    def test_to_dict(self) -> None:
        ts = datetime(2024, 1, 15, 10, 30, 0)
        signal = Signal(
            id="test-1",
            source="news",
            title="Test",
            description="Desc",
            confidence=0.8,
            timestamp=ts,
            metadata={"k": "v"},
        )
        d = signal.to_dict()
        assert d["id"] == "test-1"
        assert d["source"] == "news"
        assert d["title"] == "Test"
        assert d["description"] == "Desc"
        assert d["confidence"] == 0.8
        assert d["timestamp"] == "2024-01-15T10:30:00"
        assert d["metadata"] == {"k": "v"}

    def test_from_dict(self) -> None:
        data = {
            "id": "test-1",
            "source": "news",
            "title": "Test",
            "description": "Desc",
            "confidence": 0.8,
            "timestamp": "2024-01-15T10:30:00",
            "metadata": {"k": "v"},
        }
        signal = Signal.from_dict(data)
        assert signal.id == "test-1"
        assert signal.source == "news"
        assert signal.title == "Test"
        assert signal.description == "Desc"
        assert signal.confidence == 0.8
        assert signal.timestamp == datetime(2024, 1, 15, 10, 30, 0)
        assert signal.metadata == {"k": "v"}

    def test_from_dict_minimal(self) -> None:
        data = {
            "id": "test-1",
            "source": "news",
            "title": "Test",
            "confidence": 0.8,
            "timestamp": "2024-01-15T10:30:00",
        }
        signal = Signal.from_dict(data)
        assert signal.description == ""
        assert signal.metadata == {}

    def test_immutability(self) -> None:
        signal = Signal(
            id="test",
            source="news",
            title="Test",
            description="",
            confidence=0.5,
            timestamp=datetime.now(),
            metadata={},
        )
        with pytest.raises(AttributeError):
            signal.id = "new"  # type: ignore[misc]