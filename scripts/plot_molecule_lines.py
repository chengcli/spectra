#!/usr/bin/env python3
"""Fetch and plot molecular HITRAN line positions and strengths."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.molecule_plot_cli import main_line_positions


if __name__ == "__main__":
    main_line_positions()
