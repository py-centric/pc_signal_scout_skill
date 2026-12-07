"""Core signal scouting logic for pc_signal_scout_skill."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

from .models import Signal, SignalConfig


class SignalScout:
    """Scout for detecting and filtering signals from various sources."""

    def __init__(self, config: SignalConfig | None = None) -> None:
        self.config = config or SignalConfig()
        self._signals: list[Signal] = []

    def add_signal(
        self,
        source: str,
        title: str,
        description: str,
        confidence: float,
        metadata: dict[str, str] | None = None,
    ) -> Signal:
        """Add a new signal."""
        if source not in self.config.sources:
            raise ValueError(f"source '{source}' not in configured sources")

        if not self.config.min_confidence <= confidence <= 1.0:
            raise ValueError(f"confidence {confidence} below minimum {self.config.min_confidence}")

        signal_id = self._generate_id(source, title)
        signal = Signal(
            id=signal_id,
            source=source,
            title=title,
            description=description,
            confidence=confidence,
            timestamp=datetime.now(),
            metadata=metadata or {},
        )
        self._signals.append(signal)
        return signal

    def get_signals(
        self,
        source: str | None = None,
        min_confidence: float | None = None,
        max_age_hours: int | None = None,
    ) -> list[Signal]:
        """Get filtered signals."""
        max_age = max_age_hours or self.config.max_age_hours
        min_conf = min_confidence or self.config.min_confidence

        filtered = [
            s
            for s in self._signals
            if (source is None or s.source == source)
            and s.confidence >= min_conf
            and not s.is_stale(max_age)
        ]
        return sorted(filtered, key=lambda s: s.confidence, reverse=True)

    def get_signal_by_id(self, signal_id: str) -> Signal | None:
        """Get a signal by its ID."""
        for signal in self._signals:
            if signal.id == signal_id:
                return signal
        return None

    def clear_signals(self) -> int:
        """Clear all signals and return count cleared."""
        count = len(self._signals)
        self._signals.clear()
        return count

    def get_stats(self) -> dict[str, Any]:
        """Get statistics about current signals."""
        if not self._signals:
            return {
                "total": 0,
                "by_source": {},
                "avg_confidence": 0.0,
                "oldest": None,
                "newest": None,
            }

        by_source: dict[str, int] = {}
        for s in self._signals:
            by_source[s.source] = by_source.get(s.source, 0) + 1

        timestamps = [s.timestamp for s in self._signals]
        return {
            "total": len(self._signals),
            "by_source": by_source,
            "avg_confidence": sum(s.confidence for s in self._signals) / len(self._signals),
            "oldest": min(timestamps).isoformat(),
            "newest": max(timestamps).isoformat(),
        }

    def export_json(self) -> str:
        """Export all signals as JSON string."""
        data = [s.to_dict() for s in self._signals]
        return json.dumps(data, indent=2)

    def import_json(self, json_str: str) -> int:
        """Import signals from JSON string. Returns count imported."""
        data = json.loads(json_str)
        count = 0
        for item in data:
            signal = Signal.from_dict(item)
            if not any(s.id == signal.id for s in self._signals):
                self._signals.append(signal)
                count += 1
        return count

    def _generate_id(self, source: str, title: str) -> str:
        """Generate a deterministic ID from source and title."""
        content = f"{source}:{title}".encode()
        hash_part = hashlib.sha256(content).hexdigest()[:12]
        return f"sig_{hash_part}"


def create_scout(
    min_confidence: float = 0.7,
    max_age_hours: int = 24,
    sources: tuple[str, ...] = ("news", "social", "market"),
) -> SignalScout:
    """Factory function to create a SignalScout with custom config."""
    config = SignalConfig(
        min_confidence=min_confidence,
        max_age_hours=max_age_hours,
        sources=sources,
    )
    return SignalScout(config)