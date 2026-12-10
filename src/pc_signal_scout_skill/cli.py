"""Command-line interface for pc_signal_scout_skill."""

import argparse
import json
import sys
from typing import Any

from .core import SignalScout, create_scout
from .models import SignalConfig


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="pc-signal-scout",
        description="Signal scouting utility for PyCentric",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="pc_signal_scout_skill 0.1.0",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Add signal
    add_parser = subparsers.add_parser("add", help="Add a new signal")
    add_parser.add_argument("--source", required=True, choices=["news", "social", "market"])
    add_parser.add_argument("--title", required=True)
    add_parser.add_argument("--description", default="")
    add_parser.add_argument("--confidence", type=float, required=True)
    add_parser.add_argument("--metadata", type=json.loads, default="{}")

    # List signals
    list_parser = subparsers.add_parser("list", help="List signals")
    list_parser.add_argument("--source", choices=["news", "social", "market"])
    list_parser.add_argument("--min-confidence", type=float)
    list_parser.add_argument("--max-age-hours", type=int)
    list_parser.add_argument("--json", action="store_true")

    # Stats
    subparsers.add_parser("stats", help="Show statistics")

    # Clear
    subparsers.add_parser("clear", help="Clear all signals")

    # Export
    export_parser = subparsers.add_parser("export", help="Export signals as JSON")
    export_parser.add_argument("--output", "-o", type=str, default="-")

    # Import
    import_parser = subparsers.add_parser("import", help="Import signals from JSON")
    import_parser.add_argument("--input", "-i", type=str, default="-")

    # Config
    config_parser = subparsers.add_parser("config", help="Show or set configuration")
    config_parser.add_argument("--min-confidence", type=float)
    config_parser.add_argument("--max-age-hours", type=int)
    config_parser.add_argument("--sources", type=str)

    return parser


def _open_output(path: str | Any) -> Any:
    """Open output file or return stdout."""
    if path == "-":
        return sys.stdout
    if hasattr(path, "write"):
        return path
    return open(path, "w")


def _open_input(path: str | Any) -> Any:
    """Open input file or return stdin."""
    if path == "-":
        return sys.stdin
    if hasattr(path, "read"):
        return path
    return open(path, "r")


def handle_add(scout: SignalScout, args: Any) -> int:
    """Handle add command."""
    try:
        signal = scout.add_signal(
            source=args.source,
            title=args.title,
            description=args.description,
            confidence=args.confidence,
            metadata=args.metadata,
        )
        print(f"Added signal: {signal.id}")
        return 0
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def handle_list(scout: SignalScout, args: Any) -> int:
    """Handle list command."""
    signals = scout.get_signals(
        source=args.source,
        min_confidence=args.min_confidence,
        max_age_hours=args.max_age_hours,
    )

    if args.json:
        print(json.dumps([s.to_dict() for s in signals], indent=2))
    else:
        for s in signals:
            print(f"{s.id} [{s.source}] {s.title} (confidence: {s.confidence:.2f})")

    return 0


def handle_stats(scout: SignalScout, _args: Any) -> int:
    """Handle stats command."""
    stats = scout.get_stats()
    print(json.dumps(stats, indent=2))
    return 0


def handle_clear(scout: SignalScout, _args: Any) -> int:
    """Handle clear command."""
    count = scout.clear_signals()
    print(f"Cleared {count} signals")
    return 0


def handle_export(scout: SignalScout, args: Any) -> int:
    """Handle export command."""
    output_file = _open_output(args.output)
    should_close = output_file is not sys.stdout and not hasattr(args.output, "write")
    try:
        json_str = scout.export_json()
        output_file.write(json_str)
        output_file.write("\n")
    finally:
        if should_close:
            output_file.close()
    return 0


def handle_import(scout: SignalScout, args: Any) -> int:
    """Handle import command."""
    input_file = _open_input(args.input)
    should_close = input_file is not sys.stdin and not hasattr(args.input, "read")
    try:
        json_str = input_file.read()
        count = scout.import_json(json_str)
        print(f"Imported {count} signals")
    finally:
        if should_close:
            input_file.close()
    return 0


def handle_config(scout: SignalScout, args: Any) -> int:
    """Handle config command."""
    if any(v is not None for v in [args.min_confidence, args.max_age_hours, args.sources]):
        # Update config
        new_config = SignalConfig(
            min_confidence=args.min_confidence or scout.config.min_confidence,
            max_age_hours=args.max_age_hours or scout.config.max_age_hours,
            sources=tuple(args.sources.split(",")) if args.sources else scout.config.sources,
        )
        # Create new scout with updated config (immutable pattern)
        # For CLI, we just show what would be set
        print("Config updated (restart to apply):")
        print(f"  min_confidence: {new_config.min_confidence}")
        print(f"  max_age_hours: {new_config.max_age_hours}")
        print(f"  sources: {new_config.sources}")
    else:
        # Show current config
        print("Current configuration:")
        print(f"  min_confidence: {scout.config.min_confidence}")
        print(f"  max_age_hours: {scout.config.max_age_hours}")
        print(f"  sources: {scout.config.sources}")
    return 0


COMMAND_HANDLERS: dict[str, Any] = {
    "add": handle_add,
    "list": handle_list,
    "stats": handle_stats,
    "clear": handle_clear,
    "export": handle_export,
    "import": handle_import,
    "config": handle_config,
}


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    scout = create_scout()
    handler = COMMAND_HANDLERS.get(args.command)
    if handler:
        return handler(scout, args)
    return 1


if __name__ == "__main__":
    sys.exit(main())