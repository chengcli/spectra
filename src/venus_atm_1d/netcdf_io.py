"""NetCDF assembly and persistence."""

from __future__ import annotations

from pathlib import Path

import xarray as xr

from .config import VenusRunConfig
from .opacity import SpectralOpacity
from .venus_reference import AtmosphereProfile


def build_dataset(
    config: VenusRunConfig,
    profile: AtmosphereProfile,
    sw_opacity: SpectralOpacity,
    lw_opacity: SpectralOpacity,
    sw_flux_up,
    sw_flux_down,
    sw_flux_net,
    lw_flux_up,
    lw_flux_down,
    lw_flux_net,
    cia_source_path: Path,
) -> xr.Dataset:
    """Build the output dataset with profile, opacity, and flux data."""
    ds = xr.Dataset(
        coords={
            "level": ("level", range(profile.nlevel)),
            "layer": ("layer", range(profile.nlayer)),
            "wavenumber_sw": ("wavenumber_sw", sw_opacity.wavenumber_cm1),
            "wavenumber_lw": ("wavenumber_lw", lw_opacity.wavenumber_cm1),
            "altitude_level_m": ("level", profile.altitude_level_m),
            "altitude_layer_m": ("layer", profile.altitude_layer_m),
        },
        data_vars={
            "temperature_level": ("level", profile.temperature_level_k),
            "temperature_layer": ("layer", profile.temperature_layer_k),
            "pressure_level": ("level", profile.pressure_level_pa),
            "pressure_layer": ("layer", profile.pressure_layer_pa),
            "kappa_line_sw": (("layer", "wavenumber_sw"), sw_opacity.kappa_line_cm1),
            "kappa_line_lw": (("layer", "wavenumber_lw"), lw_opacity.kappa_line_cm1),
            "kappa_cia_sw": (("layer", "wavenumber_sw"), sw_opacity.kappa_cia_cm1),
            "kappa_cia_lw": (("layer", "wavenumber_lw"), lw_opacity.kappa_cia_cm1),
            "kappa_total_sw": (("layer", "wavenumber_sw"), sw_opacity.kappa_total_cm1),
            "kappa_total_lw": (("layer", "wavenumber_lw"), lw_opacity.kappa_total_cm1),
            "tau_sw": (("layer", "wavenumber_sw"), sw_opacity.tau),
            "tau_lw": (("layer", "wavenumber_lw"), lw_opacity.tau),
            "flux_up_sw": (("level", "wavenumber_sw"), sw_flux_up),
            "flux_down_sw": (("level", "wavenumber_sw"), sw_flux_down),
            "flux_net_sw": (("level", "wavenumber_sw"), sw_flux_net),
            "flux_up_lw": (("level", "wavenumber_lw"), lw_flux_up),
            "flux_down_lw": (("level", "wavenumber_lw"), lw_flux_down),
            "flux_net_lw": (("level", "wavenumber_lw"), lw_flux_net),
        },
        attrs={
            "sw_resolution_cm-1": config.sw_band.resolution_cm1,
            "lw_resolution_cm-1": config.lw_band.resolution_cm1,
            "disort_streams": config.disort_streams,
            "cia_filename": cia_source_path.name,
            "note": "Fixed-profile Venus diagnostic radiative transfer.",
        },
    )
    return ds


def write_dataset(dataset: xr.Dataset, output_path: Path) -> None:
    """Write the dataset to NetCDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_netcdf(output_path)
