#!/usr/bin/env python3
"""Fetch and plot a HITRAN CIA attenuation coefficient spectrum in 1/m."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spectra.hitran_cia import load_cia_dataset, plot_cia_attenuation_coefficient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hitran-dir", type=Path, default=Path("hitran"))
    parser.add_argument("--filename", default="H2-H2_2011.cia")
    parser.add_argument("--pair", default="H2-H2")
    parser.add_argument("--temperature-k", type=float, default=300.0)
    parser.add_argument("--pressure-bar", type=float, default=1.0)
    parser.add_argument("--wn-min", type=float, default=20.0)
    parser.add_argument("--wn-max", type=float, default=10000.0)
    parser.add_argument("--resolution", type=float, default=1.0)
    parser.add_argument("--figure", type=Path, default=Path("output/h2_h2_cia_attenuation_300K_1bar.png"))
    parser.add_argument("--refresh", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.resolution <= 0.0:
        raise ValueError("resolution must be positive")
    if args.wn_max < args.wn_min:
        raise ValueError("wn-max must be >= wn-min")

    count = int(round((args.wn_max - args.wn_min) / args.resolution))
    grid = args.wn_min + np.arange(count + 1, dtype=np.float64) * args.resolution
    dataset = load_cia_dataset(
        cache_dir=args.hitran_dir,
        filename=args.filename,
        pair=args.pair,
        refresh=args.refresh,
    )
    attenuation_m1 = plot_cia_attenuation_coefficient(
        dataset,
        temperature_k=args.temperature_k,
        pressure_pa=args.pressure_bar * 1.0e5,
        wavenumber_grid_cm1=grid,
        figure_path=args.figure,
    )
    positive = attenuation_m1[attenuation_m1 > 0.0]
    print(f"CIA file: {dataset.source_path}")
    print(f"Temperatures in file: {dataset.temperatures_k.min():.1f}..{dataset.temperatures_k.max():.1f} K ({dataset.temperatures_k.size} sets)")
    print(f"Grid points: {grid.size}")
    print(f"Attenuation min/max: {positive.min():.3e} .. {positive.max():.3e} 1/m")


if __name__ == "__main__":
    main()
