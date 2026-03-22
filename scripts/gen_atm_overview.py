#!/usr/bin/env python3
"""Generate a 4-row atmospheric opacity overview PDF for a gas mixture."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.atm_overview_cli import main_atm_overview


if __name__ == "__main__":
    main_atm_overview()
