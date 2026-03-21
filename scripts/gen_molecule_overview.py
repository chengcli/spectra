#!/usr/bin/env python3
"""Generate a combined multi-page molecular overview PDF."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.molecule_plot_cli import main_overview_batch


if __name__ == "__main__":
    main_overview_batch()
