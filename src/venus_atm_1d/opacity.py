"""Assemble line and CIA opacity on the model spectral grid."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import xarray as xr

from .config import SpectralBandConfig, VenusRunConfig
from .hitran_cia import CiaDataset
from .hitran_lines import HapiLineProvider
from .progress import ProgressTracker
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


_WORKER_PROVIDER: HapiLineProvider | None = None


def _init_line_opacity_worker(
    table_name: str,
    cache_dir: str | None,
    diluent: dict[str, float],
) -> None:
    """Initialize one worker-local HAPI provider."""
    global _WORKER_PROVIDER
    _WORKER_PROVIDER = HapiLineProvider(
        table_name=table_name,
        cache_dir=Path(cache_dir) if cache_dir is not None else None,
        diluent=diluent,
    )


def _compute_line_opacity_for_layer(
    layer_index: int,
    wavenumber_grid_cm1: np.ndarray,
    temperature_k: float,
    pressure_pa: float,
) -> tuple[int, np.ndarray]:
    """Compute line opacity for a single layer inside a worker process."""
    if _WORKER_PROVIDER is None:
        raise RuntimeError("Line-opacity worker provider is not initialized.")
    coef = _WORKER_PROVIDER.absorption_coefficient_cm1(
        wavenumber_grid_cm1=wavenumber_grid_cm1,
        temperature_k=temperature_k,
        pressure_pa=pressure_pa,
    )
    return layer_index, coef


def compute_line_opacity(
    config: VenusRunConfig,
    band: SpectralBandConfig,
    profile: AtmosphereProfile,
    wavenumber_grid_cm1: np.ndarray,
    line_provider: LineProviderProtocol,
    progress: ProgressTracker | None = None,
) -> np.ndarray:
    """Compute line-only opacity for one band."""
    nlayer = profile.nlayer
    nwave = int(wavenumber_grid_cm1.size)
    kappa_line_cm1 = np.zeros((nlayer, nwave), dtype=np.float64)

    use_parallel = (
        config.line_opacity_workers > 1
        and isinstance(line_provider, HapiLineProvider)
        and line_provider.cache_dir is not None
        and nlayer > 1
    )
    if not use_parallel:
        for layer in range(nlayer):
            kappa_line_cm1[layer] = line_provider.absorption_coefficient_cm1(
                wavenumber_grid_cm1=wavenumber_grid_cm1,
                temperature_k=float(profile.temperature_layer_k[layer]),
                pressure_pa=float(profile.pressure_layer_pa[layer]),
            )
            if progress is not None:
                progress.update(
                    stage=f"line-opacity:{band.name}",
                    stage_progress=float(layer + 1) / float(nlayer),
                    completed_layers=layer + 1,
                    total_layers=nlayer,
                )
        return kappa_line_cm1

    with ProcessPoolExecutor(
        max_workers=min(config.line_opacity_workers, nlayer),
        mp_context=get_context("spawn"),
        initializer=_init_line_opacity_worker,
        initargs=(
            line_provider.table_name,
            str(line_provider.cache_dir),
            dict(line_provider.diluent),
        ),
    ) as executor:
        futures = [
            executor.submit(
                _compute_line_opacity_for_layer,
                layer,
                np.asarray(wavenumber_grid_cm1, dtype=np.float64),
                float(profile.temperature_layer_k[layer]),
                float(profile.pressure_layer_pa[layer]),
            )
            for layer in range(nlayer)
        ]
        completed = 0
        for future in futures:
            layer_index, coef = future.result()
            kappa_line_cm1[layer_index] = coef
            completed += 1
            if progress is not None:
                progress.update(
                    stage=f"line-opacity:{band.name}",
                    stage_progress=float(completed) / float(nlayer),
                    completed_layers=completed,
                    total_layers=nlayer,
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
    progress: ProgressTracker | None = None,
) -> np.ndarray:
    """Reuse cached line opacity if available, otherwise compute and persist it."""
    cache_path = config.line_opacity_cache_path(
        band=band,
        temperature_layer_k=profile.temperature_layer_k,
        pressure_layer_pa=profile.pressure_layer_pa,
    )
    if cache_path.exists():
        if progress is not None:
            progress.update(
                stage=f"line-opacity:{band.name}",
                stage_progress=1.0,
                cache_hit=True,
                cache_path=str(cache_path),
            )
        return load_line_opacity_cache(cache_path)
    if progress is not None:
        progress.update(
            stage=f"line-opacity:{band.name}",
            stage_progress=0.0,
            cache_hit=False,
            cache_path=str(cache_path),
            completed_layers=0,
            total_layers=profile.nlayer,
        )
    kappa_line_cm1 = compute_line_opacity(config, band, profile, band.grid(), line_provider, progress=progress)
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
        cia_binary_xsec = cia_dataset.interpolate_to_grid(
            temperature_k=float(profile.temperature_layer_k[layer]),
            wavenumber_grid_cm1=wavenumber_grid_cm1,
        )
        kappa_cia_cm1[layer] = cia_binary_xsec * profile.number_density_layer_cm3[layer] ** 2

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
