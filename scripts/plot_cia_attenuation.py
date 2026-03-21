#!/usr/bin/env python3
"""Fetch and plot a HITRAN CIA attenuation coefficient spectrum in 1/m."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.cia_plot_cli import main_attenuation


if __name__ == "__main__":
    main_attenuation()
