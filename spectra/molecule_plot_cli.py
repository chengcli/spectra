"""Shared CLI helpers for molecular absorption plotting scripts."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .config import RunConfig, SpectralBandConfig
from .spectrum import compute_absorption_spectrum, plot_absorption_spectrum, plot_attenuation_spectrum
from .transmittance import compute_transmittance_from_config, plot_transmittance_spectrum


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--hitran-dir", type=Path, default=Path("hitran"))
    parser.add_argument("--species", default="H2O")
    parser.add_argument("--temperature-k", type=float, default=300.0)
    parser.add_argument("--pressure-bar", type=float, default=1.0)
    parser.add_argument("--wn-min", type=float, default=20.0)
    parser.add_argument("--wn-max", type=float, default=2500.0)
    parser.add_argument("--resolution", type=float, default=1.0)
    parser.add_argument("--refresh-hitran", action="store_true")


def _build_band_and_config(args: argparse.Namespace) -> tuple[SpectralBandConfig, RunConfig]:
    if args.resolution <= 0.0:
        raise ValueError("resolution must be positive")
    if args.wn_max < args.wn_min:
        raise ValueError("wn-max must be >= wn-min")
    band = SpectralBandConfig("single_state", args.wn_min, args.wn_max, args.resolution)
    config = RunConfig(
        output_path=Path("output") / "unused.nc",
        hitran_cache_dir=args.hitran_dir,
        species_name=args.species,
        refresh_hitran=args.refresh_hitran,
        sw_band=band,
        lw_band=band,
    )
    return band, config


def _print_spectrum_summary(spectrum, label: str, values: np.ndarray, unit: str) -> None:
    positive = np.asarray(values, dtype=np.float64)
    positive = positive[positive > 0.0]
    print(f"Species: {spectrum.species_name}")
    print(f"Grid points: {spectrum.wavenumber_cm1.size}")
    print(f"{label} min/max: {positive.min():.3e} .. {positive.max():.3e} {unit}")


def build_xsection_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute and plot molecular absorption cross section.")
    _add_common_arguments(parser)
    parser.add_argument("--figure", type=Path, default=Path("output/molecule_xsection_300K_1bar.png"))
    return parser


def main_xsection() -> None:
    args = build_xsection_parser().parse_args()
    band, config = _build_band_and_config(args)
    spectrum = compute_absorption_spectrum(
        config=config,
        band=band,
        temperature_k=args.temperature_k,
        pressure_pa=args.pressure_bar * 1.0e5,
    )
    plot_absorption_spectrum(spectrum, args.figure)
    _print_spectrum_summary(spectrum, "Cross section", spectrum.sigma_total_cm2_molecule, "cm^2 / molecule")


def build_attenuation_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute and plot molecular attenuation coefficient.")
    _add_common_arguments(parser)
    parser.add_argument("--figure", type=Path, default=Path("output/molecule_attenuation_300K_1bar.png"))
    return parser


def main_attenuation() -> None:
    args = build_attenuation_parser().parse_args()
    band, config = _build_band_and_config(args)
    spectrum = compute_absorption_spectrum(
        config=config,
        band=band,
        temperature_k=args.temperature_k,
        pressure_pa=args.pressure_bar * 1.0e5,
    )
    plot_attenuation_spectrum(spectrum, args.figure)
    _print_spectrum_summary(spectrum, "Attenuation", spectrum.attenuation_total_m1, "1/m")


def build_transmission_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute and plot molecular transmission over a fixed path length.")
    _add_common_arguments(parser)
    parser.add_argument("--path-length-km", type=float, default=1.0)
    parser.add_argument("--figure", type=Path, default=Path("output/molecule_transmission_300K_1bar_1km.png"))
    return parser


def main_transmission() -> None:
    args = build_transmission_parser().parse_args()
    if args.path_length_km <= 0.0:
        raise ValueError("path-length-km must be positive")
    band, config = _build_band_and_config(args)
    transmittance = compute_transmittance_from_config(
        config=config,
        band=band,
        temperature_k=args.temperature_k,
        pressure_pa=args.pressure_bar * 1.0e5,
        path_length_m=args.path_length_km * 1000.0,
    )
    plot_transmittance_spectrum(transmittance, args.figure)
    print(f"Species: {transmittance.species_name}")
    print(f"Grid points: {transmittance.wavenumber_cm1.size}")
    print(
        f"Transmission min/max: {transmittance.transmittance_total.min():.3e} .. "
        f"{transmittance.transmittance_total.max():.3e}"
    )
