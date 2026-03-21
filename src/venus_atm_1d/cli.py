"""Command-line interface for the Venus reference-column workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import SpectralBandConfig, VenusRunConfig
from .pipeline import run_reference_case
from .progress import read_progress
from .spectrum import compute_absorption_spectrum, plot_absorption_spectrum, write_spectrum_dataset
from .transmittance import (
    compute_transmittance_from_config,
    plot_transmittance_spectrum,
    write_transmittance_dataset,
)


def project_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[2]


def default_output_path() -> Path:
    """Return the default NetCDF output path inside the project root."""
    return project_root() / "output" / "venus_reference.nc"


def default_hitran_dir() -> Path:
    """Return the default HITRAN cache directory inside the project root."""
    return project_root() / "hitran"


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run the Venus 1D reference-column workflow.")
    run.add_argument("--output", type=Path, default=default_output_path())
    run.add_argument("--hitran-dir", type=Path, default=default_hitran_dir())
    run.add_argument("--hitran-email", default=None)
    run.add_argument("--hitran-password-env", default=None)
    run.add_argument("--refresh-hitran", action="store_true")
    run.add_argument("--nlevel", type=int, default=121)
    run.add_argument("--top-altitude-m", type=float, default=120_000.0)
    run.add_argument("--line-opacity-workers", type=int, default=6)
    run.add_argument("--sw-min", type=float, default=2000.0)
    run.add_argument("--sw-max", type=float, default=50_000.0)
    run.add_argument("--lw-min", type=float, default=20.0)
    run.add_argument("--lw-max", type=float, default=2500.0)
    run.add_argument("--resolution", type=float, default=1.0)

    status = subparsers.add_parser("status", help="Read a run progress file.")
    status.add_argument("--progress", type=Path, default=default_output_path().with_suffix(".progress.json"))

    spectrum = subparsers.add_parser("spectrum", help="Compute and plot absorption at one pressure-temperature state.")
    spectrum.add_argument("--output", type=Path, default=project_root() / "output" / "co2_absorption_300K_1bar.nc")
    spectrum.add_argument("--figure", type=Path, default=project_root() / "output" / "co2_absorption_300K_1bar.png")
    spectrum.add_argument("--hitran-dir", type=Path, default=default_hitran_dir())
    spectrum.add_argument("--hitran-email", default=None)
    spectrum.add_argument("--hitran-password-env", default=None)
    spectrum.add_argument("--refresh-hitran", action="store_true")
    spectrum.add_argument("--temperature-k", type=float, default=300.0)
    spectrum.add_argument("--pressure-bar", type=float, default=1.0)
    spectrum.add_argument("--wn-min", type=float, default=20.0)
    spectrum.add_argument("--wn-max", type=float, default=2500.0)
    spectrum.add_argument("--resolution", type=float, default=1.0)

    transmittance = subparsers.add_parser("transmittance", help="Compute and plot transmittance at one pressure-temperature state.")
    transmittance.add_argument("--output", type=Path, default=project_root() / "output" / "co2_transmittance_300K_1bar_1m.nc")
    transmittance.add_argument("--figure", type=Path, default=project_root() / "output" / "co2_transmittance_300K_1bar_1m.png")
    transmittance.add_argument("--hitran-dir", type=Path, default=default_hitran_dir())
    transmittance.add_argument("--hitran-email", default=None)
    transmittance.add_argument("--hitran-password-env", default=None)
    transmittance.add_argument("--refresh-hitran", action="store_true")
    transmittance.add_argument("--temperature-k", type=float, default=300.0)
    transmittance.add_argument("--pressure-bar", type=float, default=1.0)
    transmittance.add_argument("--path-length-m", type=float, default=1.0)
    transmittance.add_argument("--wn-min", type=float, default=20.0)
    transmittance.add_argument("--wn-max", type=float, default=2500.0)
    transmittance.add_argument("--resolution", type=float, default=1.0)
    return parser


def main() -> None:
    """Run the CLI."""
    args = build_parser().parse_args()
    if args.command == "status":
        print(json.dumps(read_progress(args.progress), indent=2, sort_keys=True))
        return
    if args.command == "spectrum":
        band = SpectralBandConfig("single_state", args.wn_min, args.wn_max, args.resolution)
        config = VenusRunConfig(
            output_path=args.output,
            hitran_cache_dir=args.hitran_dir,
            hitran_email=args.hitran_email,
            hitran_password_env=args.hitran_password_env,
            refresh_hitran=args.refresh_hitran,
            sw_band=band,
            lw_band=band,
        )
        spectrum = compute_absorption_spectrum(
            config=config,
            band=band,
            temperature_k=args.temperature_k,
            pressure_pa=args.pressure_bar * 1.0e5,
        )
        write_spectrum_dataset(spectrum, args.output)
        plot_absorption_spectrum(spectrum, args.figure)
        return
    if args.command == "transmittance":
        band = SpectralBandConfig("single_state", args.wn_min, args.wn_max, args.resolution)
        config = VenusRunConfig(
            output_path=args.output,
            hitran_cache_dir=args.hitran_dir,
            hitran_email=args.hitran_email,
            hitran_password_env=args.hitran_password_env,
            refresh_hitran=args.refresh_hitran,
            sw_band=band,
            lw_band=band,
        )
        transmittance = compute_transmittance_from_config(
            config=config,
            band=band,
            temperature_k=args.temperature_k,
            pressure_pa=args.pressure_bar * 1.0e5,
            path_length_m=args.path_length_m,
        )
        write_transmittance_dataset(transmittance, args.output)
        plot_transmittance_spectrum(transmittance, args.figure)
        return
    config = VenusRunConfig(
        output_path=args.output,
        hitran_cache_dir=args.hitran_dir,
        hitran_email=args.hitran_email,
        hitran_password_env=args.hitran_password_env,
        refresh_hitran=args.refresh_hitran,
        nlevel=args.nlevel,
        top_altitude_m=args.top_altitude_m,
        line_opacity_workers=args.line_opacity_workers,
        sw_band=SpectralBandConfig("sw", args.sw_min, args.sw_max, args.resolution),
        lw_band=SpectralBandConfig("lw", args.lw_min, args.lw_max, args.resolution),
    )
    run_reference_case(config)


if __name__ == "__main__":
    main()
