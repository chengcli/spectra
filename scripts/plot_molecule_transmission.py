#!/usr/bin/env python3
"""Compute and plot molecular transmission over a fixed path length."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.molecule_plot_cli import main_transmission


if __name__ == "__main__":
    main_transmission()
