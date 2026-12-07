"""Tests for CLI module."""

import json
from io import StringIO
from unittest.mock import patch

import pytest

from pc_signal_scout_skill.cli import (
    build_parser,
    handle_add,
    handle_clear,
    handle_config,
    handle_export,
    handle_import,
    handle_list,
    handle_stats,
    main,
)
from pc_signal_scout_skill.core import SignalScout


class TestCLIParser:
    """Tests for argument parser."""

    def test_parser_creation(self) -> None:
        parser = build_parser()
        assert parser is not None

    def test_parse_add_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args([
            "add",
            "--source", "news",
            "--title", "Test Signal",
            "--description", "Test description",
            "--confidence", "0.8",
            "--metadata", '{"key": "value"}',
        ])
        assert args.command == "add"
        assert args.source == "news"
        assert args.title == "Test Signal"
        assert args.description == "Test description"
        assert args.confidence == 0.8
        assert args.metadata == {"key": "value"}

    def test_parse_add_command_minimal(self) -> None:
        parser = build_parser()
        args = parser.parse_args([
            "add",
            "--source", "social",
            "--title", "Minimal",
            "--confidence", "0.7",
        ])
        assert args.command == "add"
        assert args.source == "social"
        assert args.title == "Minimal"
        assert args.description == ""
        assert args.confidence == 0.7
        assert args.metadata == {}

    def test_parse_list_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args([
            "list",
            "--source", "news",
            "--min-confidence", "0.8",
            "--max-age-hours", "12",
            "--json",
        ])
        assert args.command == "list"
        assert args.source == "news"
        assert args.min_confidence == 0.8
        assert args.max_age_hours == 12
        assert args.json is True

    def test_parse_stats_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["stats"])
        assert args.command == "stats"

    def test_parse_clear_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["clear"])
        assert args.command == "clear"

    def test_parse_export_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["export"])
        assert args.command == "export"

    def test_parse_import_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["import"])
        assert args.command == "import"

    def test_parse_config_command_show(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["config"])
        assert args.command == "config"
        assert args.min_confidence is None
        assert args.max_age_hours is None
        assert args.sources is None

    def test_parse_config_command_set(self) -> None:
        parser = build_parser()
        args = parser.parse_args([
            "config",
            "--min-confidence", "0.5",
            "--max-age-hours", "12",
            "--sources", "news,social",
        ])
        assert args.command == "config"
        assert args.min_confidence == 0.5
        assert args.max_age_hours == 12
        assert args.sources == "news,social"


class TestCLIHandlers:
    """Tests for CLI command handlers."""

    def test_handle_add_success(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "source": "news",
            "title": "Test Signal",
            "description": "Test description",
            "confidence": 0.8,
            "metadata": {"key": "value"},
        })()
        result = handle_add(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Added signal:" in captured.out
        assert len(scout._signals) == 1

    def test_handle_add_invalid_source(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "source": "invalid",
            "title": "Test",
            "description": "",
            "confidence": 0.8,
            "metadata": {},
        })()
        result = handle_add(scout, args)
        assert result == 1
        captured = capsys.readouterr()
        assert "Error:" in captured.err

    def test_handle_add_below_min_confidence(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "source": "news",
            "title": "Test",
            "description": "",
            "confidence": 0.5,
            "metadata": {},
        })()
        result = handle_add(scout, args)
        assert result == 1
        captured = capsys.readouterr()
        assert "Error:" in captured.err

    def test_handle_list(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "Desc 1", 0.8)
        scout.add_signal("social", "Signal 2", "Desc 2", 0.9)
        args = type("Args", (), {
            "source": None,
            "min_confidence": None,
            "max_age_hours": None,
            "json": False,
        })()
        result = handle_list(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Signal 1" in captured.out
        assert "Signal 2" in captured.out

    def test_handle_list_json(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "Desc 1", 0.8)
        args = type("Args", (), {
            "source": None,
            "min_confidence": None,
            "max_age_hours": None,
            "json": True,
        })()
        result = handle_list(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert len(data) == 1
        assert data[0]["title"] == "Signal 1"

    def test_handle_list_filter_source(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "News Signal", "", 0.8)
        scout.add_signal("social", "Social Signal", "", 0.9)
        args = type("Args", (), {
            "source": "news",
            "min_confidence": None,
            "max_age_hours": None,
            "json": False,
        })()
        result = handle_list(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "News Signal" in captured.out
        assert "Social Signal" not in captured.out

    def test_handle_stats(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("social", "Signal 2", "", 0.9)
        args = type("Args", (), {})()
        result = handle_stats(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        stats = json.loads(captured.out)
        assert stats["total"] == 2
        assert stats["by_source"] == {"news": 1, "social": 1}

    def test_handle_clear(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Signal 1", "", 0.8)
        scout.add_signal("social", "Signal 2", "", 0.9)
        args = type("Args", (), {})()
        result = handle_clear(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Cleared 2 signals" in captured.out
        assert len(scout._signals) == 0

    def test_handle_export(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Test Signal", "Description", 0.8, {"meta": "data"})
        output = StringIO()
        args = type("Args", (), {"output": output})()
        result = handle_export(scout, args)
        assert result == 0
        data = json.loads(output.getvalue())
        assert len(data) == 1
        assert data[0]["title"] == "Test Signal"

    def test_handle_import(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        json_data = json.dumps([{
            "id": "sig_123",
            "source": "news",
            "title": "Imported",
            "description": "From JSON",
            "confidence": 0.9,
            "timestamp": "2024-01-15T10:30:00",
            "metadata": {"imported": "true"},
        }])
        input_stream = StringIO(json_data)
        args = type("Args", (), {"input": input_stream})()
        result = handle_import(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Imported 1 signals" in captured.out
        assert len(scout._signals) == 1
        assert scout._signals[0].title == "Imported"

    def test_handle_import_duplicate(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        scout.add_signal("news", "Existing", "", 0.8)
        existing_id = scout._signals[0].id
        json_data = json.dumps([{
            "id": existing_id,
            "source": "news",
            "title": "Existing",
            "description": "",
            "confidence": 0.8,
            "timestamp": "2024-01-15T10:30:00",
            "metadata": {},
        }])
        input_stream = StringIO(json_data)
        args = type("Args", (), {"input": input_stream})()
        result = handle_import(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Imported 0 signals" in captured.out

    def test_handle_config_show(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "min_confidence": None,
            "max_age_hours": None,
            "sources": None,
        })()
        result = handle_config(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Current configuration:" in captured.out
        assert "min_confidence: 0.7" in captured.out
        assert "max_age_hours: 24" in captured.out

    def test_handle_config_set(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "min_confidence": 0.5,
            "max_age_hours": 12,
            "sources": "news,social",
        })()
        result = handle_config(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Config updated" in captured.out
        assert "min_confidence: 0.5" in captured.out
        assert "max_age_hours: 12" in captured.out
        assert "sources: ('news', 'social')" in captured.out


class TestCLIMain:
    """Tests for main entry point."""

    def test_main_add(self) -> None:
        with (
            patch("sys.argv", ["pc-signal-scout", "add", "--source", "news", "--title", "Test", "--confidence", "0.8"]),
            patch("pc_signal_scout_skill.cli.create_scout") as mock_create,
        ):
            mock_scout = SignalScout()
            mock_create.return_value = mock_scout
            result = main()
            assert result == 0

    def test_main_unknown_command(self) -> None:
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["unknown"])


class TestCLIEdgeCases:
    """Edge case tests for CLI."""

    def test_handle_list_empty(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        args = type("Args", (), {
            "source": None,
            "min_confidence": None,
            "max_age_hours": None,
            "json": False,
        })()
        result = handle_list(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert captured.out == ""

    def test_handle_export_empty(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        output = StringIO()
        args = type("Args", (), {"output": output})()
        result = handle_export(scout, args)
        assert result == 0
        data = json.loads(output.getvalue())
        assert data == []

    def test_handle_import_empty(self, capsys: pytest.CaptureFixture[str]) -> None:
        scout = SignalScout()
        input_stream = StringIO("[]")
        args = type("Args", (), {"input": input_stream})()
        result = handle_import(scout, args)
        assert result == 0
        captured = capsys.readouterr()
        assert "Imported 0 signals" in captured.out