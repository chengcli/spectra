"""Assemble line and CIA opacity on the model spectral grid."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import xarray as xr

from .config import SpectralBandConfig, VenusRunConfig
from .hitran_cia import CiaDataset
from .venus_reference import AtmosphereProfile


@dataclass(frozen=True)
class SpectralOpacity:
    """Opacity terms for one spectral band."""

    wavenumber_cm1: np.ndarray
    kappa_line_cm1: np.ndarray
    kappa_cia_cm1: np.ndarray
    kappa_total_cm1: np.ndarray
    tau: np.ndarray


class LineProviderProtocol:
    """Typed protocol subset for line-opacity providers."""

    def absorption_coefficient_cm1(
        self,
        wavenumber_grid_cm1: np.ndarray,
        temperature_k: float,
        pressure_pa: float,
    ) -> np.ndarray:
        raise NotImplementedError

    @property
    def table_name(self) -> str:
        raise NotImplementedError


def compute_line_opacity(
    profile: AtmosphereProfile,
    wavenumber_grid_cm1: np.ndarray,
    line_provider: LineProviderProtocol,
) -> np.ndarray:
    """Compute line-only opacity for one band."""
    nlayer = profile.nlayer
    nwave = int(wavenumber_grid_cm1.size)
    kappa_line_cm1 = np.zeros((nlayer, nwave), dtype=np.float64)
    for layer in range(nlayer):
        kappa_line_cm1[layer] = line_provider.absorption_coefficient_cm1(
            wavenumber_grid_cm1=wavenumber_grid_cm1,
            temperature_k=float(profile.temperature_layer_k[layer]),
            pressure_pa=float(profile.pressure_layer_pa[layer]),
        )
    return kappa_line_cm1


def write_line_opacity_cache(
    path: Path,
    band: SpectralBandConfig,
    profile: AtmosphereProfile,
    line_provider: LineProviderProtocol,
    kappa_line_cm1: np.ndarray,
) -> None:
    """Persist line-only opacity to NetCDF for reuse in later runs."""
    ds = xr.Dataset(
        coords={
            "layer": ("layer", range(profile.nlayer)),
            "wavenumber": ("wavenumber", band.grid()),
        },
        data_vars={
            "temperature_layer": ("layer", profile.temperature_layer_k),
            "pressure_layer": ("layer", profile.pressure_layer_pa),
            "kappa_line_cm1": (("layer", "wavenumber"), kappa_line_cm1),
        },
        attrs={
            "band": band.name,
            "table_name": line_provider.table_name,
            "resolution_cm-1": band.resolution_cm1,
        },
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(path)


def load_line_opacity_cache(path: Path) -> np.ndarray:
    """Load cached line opacity from a NetCDF file."""
    ds = xr.load_dataset(path)
    try:
        return np.asarray(ds["kappa_line_cm1"].values, dtype=np.float64)
    finally:
        ds.close()


def get_or_compute_line_opacity(
    config: VenusRunConfig,
    band: SpectralBandConfig,
    profile: AtmosphereProfile,
    line_provider: LineProviderProtocol,
) -> np.ndarray:
    """Reuse cached line opacity if available, otherwise compute and persist it."""
    cache_path = config.line_opacity_cache_path(
        band=band,
        temperature_layer_k=profile.temperature_layer_k,
        pressure_layer_pa=profile.pressure_layer_pa,
    )
    if cache_path.exists():
        return load_line_opacity_cache(cache_path)
    kappa_line_cm1 = compute_line_opacity(profile, band.grid(), line_provider)
    write_line_opacity_cache(cache_path, band, profile, line_provider, kappa_line_cm1)
    return kappa_line_cm1


def compute_band_opacity(
    profile: AtmosphereProfile,
    wavenumber_grid_cm1: np.ndarray,
    cia_dataset: CiaDataset,
    kappa_line_cm1: np.ndarray,
) -> SpectralOpacity:
    """Compute line, CIA, total opacity, and optical depth for one band."""
    nlayer = profile.nlayer
    nwave = int(wavenumber_grid_cm1.size)
    kappa_cia_cm1 = np.zeros((nlayer, nwave), dtype=np.float64)

    thickness_cm = profile.thickness_layer_m * 100.0
    for layer in range(nlayer):
        cia_xsec = cia_dataset.interpolate_to_grid(
            temperature_k=float(profile.temperature_layer_k[layer]),
            wavenumber_grid_cm1=wavenumber_grid_cm1,
        )
        kappa_cia_cm1[layer] = cia_xsec * profile.amagat_layer[layer] ** 2

    if kappa_line_cm1.shape != (nlayer, nwave):
        raise ValueError("kappa_line_cm1 shape must match (nlayer, nwave)")
    kappa_total_cm1 = kappa_line_cm1 + kappa_cia_cm1
    tau = kappa_total_cm1 * thickness_cm[:, None]
    return SpectralOpacity(
        wavenumber_cm1=np.asarray(wavenumber_grid_cm1, dtype=np.float64),
        kappa_line_cm1=kappa_line_cm1,
        kappa_cia_cm1=kappa_cia_cm1,
        kappa_total_cm1=kappa_total_cm1,
        tau=tau,
    )
