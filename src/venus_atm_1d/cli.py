"""Command-line interface for the Venus reference-column workflow."""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import SpectralBandConfig, VenusRunConfig
from .pipeline import run_reference_case


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run the Venus 1D reference-column workflow.")
    run.add_argument("--output", required=True, type=Path)
    run.add_argument("--hitran-dir", required=True, type=Path)
    run.add_argument("--hitran-email", default=None)
    run.add_argument("--hitran-password-env", default=None)
    run.add_argument("--refresh-hitran", action="store_true")
    run.add_argument("--nlevel", type=int, default=121)
    run.add_argument("--top-altitude-m", type=float, default=120_000.0)
    run.add_argument("--sw-min", type=float, default=2000.0)
    run.add_argument("--sw-max", type=float, default=50_000.0)
    run.add_argument("--lw-min", type=float, default=20.0)
    run.add_argument("--lw-max", type=float, default=2500.0)
    run.add_argument("--resolution", type=float, default=1.0)
    return parser


def main() -> None:
    """Run the CLI."""
    args = build_parser().parse_args()
    config = VenusRunConfig(
        output_path=args.output,
        hitran_cache_dir=args.hitran_dir,
        hitran_email=args.hitran_email,
        hitran_password_env=args.hitran_password_env,
        refresh_hitran=args.refresh_hitran,
        nlevel=args.nlevel,
        top_altitude_m=args.top_altitude_m,
        sw_band=SpectralBandConfig("sw", args.sw_min, args.sw_max, args.resolution),
        lw_band=SpectralBandConfig("lw", args.lw_min, args.lw_max, args.resolution),
    )
    run_reference_case(config)


if __name__ == "__main__":
    main()
