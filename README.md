pc_signal_scout_skill
=====================

PyCentric minimal-dependency white-room subsystem: signal scouting.

Quickstart
----------

Install
~~~~~~~

::

    uv sync

Run
~~~~

::

    uv run pc-signal-scout list --json

Expected JSON output
~~~~~~~~~~~~~~~~~~~~

::

    [
      {
        "id": "sig_abc123456789",
        "source": "news",
        "title": "Western Cape cloud tender",
        "description": "Market signal from news",
        "confidence": 0.9,
        "timestamp": "2026-01-15T10:30:00",
        "metadata": {
          "url": "https://example.gov.za/tender/wc-cloud"
        }
      }
    ]

Time-to-first-success: under 5 minutes from a fresh shell.