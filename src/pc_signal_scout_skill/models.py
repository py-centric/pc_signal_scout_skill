"""Data models for pc_signal_scout_skill."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class SignalConfig:
    """Configuration for signal detection."""

    min_confidence: float = 0.7
    max_age_hours: int = 24
    sources: tuple[str, ...] = ("news", "social", "market")

    def __post_init__(self) -> None:
        if not 0.0 <= self.min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0.0 and 1.0")
        if self.max_age_hours <= 0:
            raise ValueError("max_age_hours must be positive")
        if not self.sources:
            raise ValueError("sources cannot be empty")


@dataclass(frozen=True, slots=True)
class Signal:
    """Represents a detected signal."""

    id: str
    source: str
    title: str
    description: str
    confidence: float
    timestamp: datetime
    metadata: dict[str, str]

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id cannot be empty")
        if not self.source:
            raise ValueError("source cannot be empty")
        if not self.title:
            raise ValueError("title cannot be empty")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")

    def is_stale(self, max_age_hours: int) -> bool:
        """Check if signal is older than max_age_hours."""
        age = datetime.now() - self.timestamp
        return age.total_seconds() >= max_age_hours * 3600

    def to_dict(self) -> dict[str, Any]:
        """Convert signal to dictionary."""
        return {
            "id": self.id,
            "source": self.source,
            "title": self.title,
            "description": self.description,
            "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Signal":
        """Create signal from dictionary."""
        return cls(
            id=str(data["id"]),
            source=str(data["source"]),
            title=str(data["title"]),
            description=str(data.get("description", "")),
            confidence=float(data["confidence"]),
            timestamp=datetime.fromisoformat(str(data["timestamp"])),
            metadata=dict(data.get("metadata", {})),
        )