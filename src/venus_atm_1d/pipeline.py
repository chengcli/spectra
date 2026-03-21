"""End-to-end Venus reference-column workflow."""

from __future__ import annotations

import xarray as xr

from .config import VenusRunConfig
from .disort_rt import run_lw_fluxes, run_sw_fluxes
from .hitran_cia import download_cia_file, parse_cia_file
from .hitran_lines import HapiLineProvider, download_hitran_lines
from .netcdf_io import build_dataset, write_dataset
from .opacity import compute_band_opacity, get_or_compute_line_opacity
from .progress import ProgressTracker
from .venus_reference import build_reference_profile


def run_reference_case(config: VenusRunConfig) -> xr.Dataset:
    """Run the full reference-column spectroscopy and RT workflow."""
    config.ensure_directories()
    progress = ProgressTracker(config.progress_path)
    progress.start(config.output_path)
    try:
        progress.update(stage="reference-profile", stage_progress=0.0)
        profile = build_reference_profile(config)
        progress.update(stage="reference-profile", stage_progress=1.0)

        progress.update(stage="hitran-lines", stage_progress=0.0)
        line_db = download_hitran_lines(config)
        line_provider = HapiLineProvider(line_db.table_name, cache_dir=line_db.cache_dir)
        progress.update(stage="hitran-lines", stage_progress=1.0)

        progress.update(stage="hitran-cia", stage_progress=0.0)
        cia_path = download_cia_file(config)
        cia_dataset = parse_cia_file(cia_path, config.cia_pair)
        progress.update(stage="hitran-cia", stage_progress=1.0)

        sw_kappa_line = get_or_compute_line_opacity(config, config.sw_band, profile, line_provider, progress=progress)
        lw_kappa_line = get_or_compute_line_opacity(config, config.lw_band, profile, line_provider, progress=progress)

        progress.update(stage="band-opacity", stage_progress=0.0)
        sw_opacity = compute_band_opacity(profile, config.sw_band.grid(), cia_dataset, sw_kappa_line)
        lw_opacity = compute_band_opacity(profile, config.lw_band.grid(), cia_dataset, lw_kappa_line)
        progress.update(stage="band-opacity", stage_progress=1.0)

        progress.update(stage="disort-sw", stage_progress=0.0)
        sw_flux_up, sw_flux_down, sw_flux_net = run_sw_fluxes(config, profile, sw_opacity)
        progress.update(stage="disort-sw", stage_progress=1.0)

        progress.update(stage="disort-lw", stage_progress=0.0)
        lw_flux_up, lw_flux_down, lw_flux_net = run_lw_fluxes(config, profile, lw_opacity)
        progress.update(stage="disort-lw", stage_progress=1.0)

        progress.update(stage="netcdf-write", stage_progress=0.0)
        dataset = build_dataset(
            config=config,
            profile=profile,
            sw_opacity=sw_opacity,
            lw_opacity=lw_opacity,
            sw_flux_up=sw_flux_up,
            sw_flux_down=sw_flux_down,
            sw_flux_net=sw_flux_net,
            lw_flux_up=lw_flux_up,
            lw_flux_down=lw_flux_down,
            lw_flux_net=lw_flux_net,
            cia_source_path=cia_path,
        )
        write_dataset(dataset, config.output_path)
        progress.complete()
        return dataset
    except Exception as exc:
        progress.fail(str(exc))
        raise
