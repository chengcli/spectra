"""Shared CLI helpers for molecular absorption plotting scripts."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .config import RunConfig, SpectralBandConfig
from .hitran_cia import load_cia_dataset
from .hitran_lines import HapiLineProvider, download_hitran_lines, load_hitran_line_list, plot_hitran_line_positions
from .spectrum import compute_absorption_spectrum, compute_absorption_spectrum_from_sources, plot_absorption_spectrum, plot_attenuation_spectrum
from .transmittance import compute_transmittance_spectrum, plot_transmittance_spectrum


def _add_common_arguments(parser: argparse.ArgumentParser, *, include_state: bool = True) -> None:
    parser.add_argument("--hitran-dir", type=Path, default=Path("hitran"))
    parser.add_argument("--species", default="H2O")
    if include_state:
        parser.add_argument("--temperature-k", type=float, default=300.0)
        parser.add_argument("--pressure-bar", type=float, default=1.0)
    parser.add_argument("--wn-min", type=float, default=20.0)
    parser.add_argument("--wn-max", type=float, default=2500.0)
    parser.add_argument("--resolution", type=float, default=1.0)
    parser.add_argument("--refresh-hitran", action="store_true")


def _add_external_cia_arguments(parser: argparse.ArgumentParser, *, required: bool = False) -> None:
    parser.add_argument("--cia-filename", required=required)
    parser.add_argument("--cia-pair", default=None)
    parser.add_argument("--cia-index-url", default="https://hitran.org/cia/")
    parser.add_argument("--refresh-cia", action="store_true")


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


def _print_positive_summary(values: np.ndarray, label: str, unit: str) -> None:
    positive = np.asarray(values, dtype=np.float64)
    positive = positive[positive > 0.0]
    if positive.size == 0:
        print(f"{label}: all values are zero")
        return
    print(f"{label} min/max: {positive.min():.3e} .. {positive.max():.3e} {unit}")


def _print_bounded_summary(values: np.ndarray, label: str) -> None:
    bounded = np.asarray(values, dtype=np.float64)
    print(f"{label} min/max: {bounded.min():.3e} .. {bounded.max():.3e}")


def _resolve_cia_pair(args: argparse.Namespace, config: RunConfig) -> str:
    return str(args.cia_pair or f"{config.hitran_species.name}-{config.hitran_species.name}")


def _compute_requested_absorption_spectrum(args: argparse.Namespace):
    band, config = _build_band_and_config(args)
    temperature_k = float(args.temperature_k)
    pressure_pa = float(args.pressure_bar) * 1.0e5
    if getattr(args, "cia_filename", None):
        line_db = download_hitran_lines(config)
        line_provider = HapiLineProvider(line_db.table_name, cache_dir=line_db.cache_dir)
        cia_dataset = load_cia_dataset(
            cache_dir=args.hitran_dir,
            filename=str(args.cia_filename),
            pair=_resolve_cia_pair(args, config),
            index_url=str(args.cia_index_url),
            refresh=bool(args.refresh_cia),
        )
        spectrum = compute_absorption_spectrum_from_sources(
            species_name=config.hitran_species.name,
            wavenumber_grid_cm1=band.grid(),
            temperature_k=temperature_k,
            pressure_pa=pressure_pa,
            line_provider=line_provider,
            cia_dataset=cia_dataset,
        )
    else:
        spectrum = compute_absorption_spectrum(
            config=config,
            band=band,
            temperature_k=temperature_k,
            pressure_pa=pressure_pa,
        )
    return band, config, spectrum


def _print_spectrum_summary(spectrum, *, include_components: bool = False) -> None:
    print(f"Species: {spectrum.species_name}")
    print(f"Grid points: {spectrum.wavenumber_cm1.size}")
    if include_components:
        _print_positive_summary(spectrum.attenuation_line_m1, "Line attenuation", "1/m")
        _print_positive_summary(spectrum.attenuation_cia_m1, "CIA / Continuum attenuation", "1/m")
        _print_positive_summary(spectrum.attenuation_total_m1, "Total attenuation", "1/m")


def _print_transmittance_summary(transmittance, *, include_components: bool = False) -> None:
    print(f"Species: {transmittance.species_name}")
    print(f"Grid points: {transmittance.wavenumber_cm1.size}")
    if include_components:
        _print_bounded_summary(transmittance.transmittance_line, "Line transmission")
        _print_bounded_summary(transmittance.transmittance_cia, "CIA / Continuum transmission")
    _print_bounded_summary(transmittance.transmittance_total, "Total transmission")


def build_xsection_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute and plot molecular absorption cross section.")
    _add_common_arguments(parser)
    _add_external_cia_arguments(parser, required=False)
    parser.add_argument("--figure", type=Path, default=Path("output/molecule_xsection_300K_1bar.png"))
    return parser


def main_xsection() -> None:
    args = build_xsection_parser().parse_args()
    _, _, spectrum = _compute_requested_absorption_spectrum(args)
    plot_absorption_spectrum(spectrum, args.figure)
    print(f"Species: {spectrum.species_name}")
    print(f"Grid points: {spectrum.wavenumber_cm1.size}")
    _print_positive_summary(spectrum.sigma_line_cm2_molecule, "Line cross section", "cm^2 / molecule")
    _print_positive_summary(spectrum.sigma_cia_cm2_molecule, "CIA / Continuum cross section", "cm^2 / molecule")
    _print_positive_summary(spectrum.sigma_total_cm2_molecule, "Total cross section", "cm^2 / molecule")


def build_attenuation_parser(*, require_external_cia: bool = False, description: str | None = None, default_figure: Path | None = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=description or "Compute and plot molecular attenuation coefficient."
    )
    _add_common_arguments(parser)
    _add_external_cia_arguments(parser, required=require_external_cia)
    parser.add_argument(
        "--figure",
        type=Path,
        default=default_figure or Path("output/molecule_attenuation_300K_1bar.png"),
    )
    return parser


def main_attenuation() -> None:
    args = build_attenuation_parser().parse_args()
    _, _, spectrum = _compute_requested_absorption_spectrum(args)
    plot_attenuation_spectrum(spectrum, args.figure)
    _print_spectrum_summary(spectrum, include_components=True)


def main_attenuation_with_cia() -> None:
    args = build_attenuation_parser(
        require_external_cia=True,
        description="Compute and plot molecular line, CIA, and total attenuation on one graph.",
        default_figure=Path("output/molecule_plus_cia_attenuation_300K_1bar.png"),
    ).parse_args()
    _, _, spectrum = _compute_requested_absorption_spectrum(args)
    plot_attenuation_spectrum(spectrum, args.figure)
    _print_spectrum_summary(spectrum, include_components=True)


def build_transmission_parser(*, require_external_cia: bool = False, description: str | None = None, default_figure: Path | None = None) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=description or "Compute and plot molecular transmission over a fixed path length."
    )
    _add_common_arguments(parser)
    _add_external_cia_arguments(parser, required=require_external_cia)
    parser.add_argument("--path-length-km", type=float, default=1.0)
    parser.add_argument(
        "--figure",
        type=Path,
        default=default_figure or Path("output/molecule_transmission_300K_1bar_1km.png"),
    )
    return parser


def _compute_requested_transmittance(args: argparse.Namespace):
    if args.path_length_km <= 0.0:
        raise ValueError("path-length-km must be positive")
    _, _, spectrum = _compute_requested_absorption_spectrum(args)
    transmittance = compute_transmittance_spectrum(
        spectrum=spectrum,
        path_length_m=float(args.path_length_km) * 1000.0,
    )
    return spectrum, transmittance


def main_transmission() -> None:
    args = build_transmission_parser().parse_args()
    _, transmittance = _compute_requested_transmittance(args)
    plot_transmittance_spectrum(transmittance, args.figure)
    _print_transmittance_summary(transmittance, include_components=True)


def main_transmission_with_cia() -> None:
    args = build_transmission_parser(
        require_external_cia=True,
        description="Compute and plot molecular line, CIA, and total transmission on one graph.",
        default_figure=Path("output/molecule_plus_cia_transmission_300K_1bar_1km.png"),
    ).parse_args()
    _, transmittance = _compute_requested_transmittance(args)
    plot_transmittance_spectrum(transmittance, args.figure)
    _print_transmittance_summary(transmittance, include_components=True)


def build_line_positions_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch and plot molecular HITRAN line positions and strengths.")
    _add_common_arguments(parser, include_state=False)
    parser.add_argument("--figure", type=Path, default=Path("output/molecule_lines.png"))
    return parser


def main_line_positions() -> None:
    args = build_line_positions_parser().parse_args()
    band, config = _build_band_and_config(args)
    line_list = load_hitran_line_list(config)
    plot_hitran_line_positions(
        line_list,
        args.figure,
        wavenumber_min_cm1=band.wavenumber_min_cm1,
        wavenumber_max_cm1=band.wavenumber_max_cm1,
    )
    print(f"Species: {line_list.species_name}")
    print(f"Table: {line_list.table_name}")
    print(f"Lines: {line_list.wavenumber_cm1.size}")
    _print_positive_summary(line_list.line_intensity, "Line strength", "cm^-1 / (molecule cm^-2)")
