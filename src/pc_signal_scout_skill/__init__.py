"""pc_signal_scout_skill - PyCentric minimal-dependency signal scouting subsystem."""

from .core import SignalScout
from .models import Signal, SignalConfig

__all__ = ["Signal", "SignalConfig", "SignalScout"]
__version__ = "0.1.0"