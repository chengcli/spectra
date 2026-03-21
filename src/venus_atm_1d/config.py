"""Runtime configuration for the Venus 1D reference-column workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class SpectralBandConfig:
    """Configuration for one spectral band on a regular wavenumber grid."""

    name: str
    wavenumber_min_cm1: float
    wavenumber_max_cm1: float
    resolution_cm1: float = 1.0

    def grid(self) -> np.ndarray:
        """Return the inclusive wavenumber grid."""
        if self.resolution_cm1 <= 0:
            raise ValueError("resolution_cm1 must be positive")
        count = int(round((self.wavenumber_max_cm1 - self.wavenumber_min_cm1) / self.resolution_cm1))
        if count < 0:
            raise ValueError("wavenumber_max_cm1 must be >= wavenumber_min_cm1")
        return self.wavenumber_min_cm1 + np.arange(count + 1, dtype=np.float64) * self.resolution_cm1


@dataclass(frozen=True)
class VenusRunConfig:
    """Top-level configuration for the end-to-end Venus column workflow."""

    output_path: Path
    hitran_cache_dir: Path
    sw_band: SpectralBandConfig = field(
        default_factory=lambda: SpectralBandConfig(
            name="sw",
            wavenumber_min_cm1=2000.0,
            wavenumber_max_cm1=50_000.0,
            resolution_cm1=1.0,
        )
    )
    lw_band: SpectralBandConfig = field(
        default_factory=lambda: SpectralBandConfig(
            name="lw",
            wavenumber_min_cm1=20.0,
            wavenumber_max_cm1=2500.0,
            resolution_cm1=1.0,
        )
    )
    nlevel: int = 121
    top_altitude_m: float = 120_000.0
    surface_pressure_pa: float = 9.2e6
    surface_temperature_k: float = 735.0
    solar_zenith_cosine: float = 0.5
    solar_constant_w_m2: float = 2613.9
    sw_surface_albedo: float = 0.15
    lw_surface_albedo: float = 0.0
    lw_surface_emissivity: float = 1.0
    disort_streams: int = 8
    line_opacity_workers: int = 6
    molecule_id: int = 2
    isotopologue_ids: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7)
    line_table_name: str = "co2_lines"
    cia_pair: str = "CO2-CO2"
    cia_filename: str = "CO2-CO2_2024.cia"
    cia_index_url: str = "https://hitran.org/cia/"
    hitran_email: str | None = None
    hitran_password_env: str | None = None
    refresh_hitran: bool = False

    @property
    def spectral_bands(self) -> tuple[SpectralBandConfig, SpectralBandConfig]:
        return (self.sw_band, self.lw_band)

    def spectral_union_bounds(self) -> tuple[float, float]:
        mins = [band.wavenumber_min_cm1 for band in self.spectral_bands]
        maxs = [band.wavenumber_max_cm1 for band in self.spectral_bands]
        return min(mins), max(maxs)

    def resolved_line_table_name(self) -> str:
        """Return a cache-stable HITRAN table name keyed by spectral bounds."""
        lower, upper = self.spectral_union_bounds()
        lower_tag = str(int(round(lower)))
        upper_tag = str(int(round(upper)))
        return f"{self.line_table_name}_{lower_tag}_{upper_tag}"

    def ensure_directories(self) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.hitran_cache_dir.mkdir(parents=True, exist_ok=True)
        self.absorption_cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def progress_path(self) -> Path:
        """Return the default progress-file path for this run."""
        return self.output_path.with_suffix(".progress.json")

    @property
    def absorption_cache_dir(self) -> Path:
        """Return the directory used for cached absorption coefficient files."""
        return self.output_path.parent

    def line_opacity_cache_path(
        self,
        band: SpectralBandConfig,
        temperature_layer_k: np.ndarray,
        pressure_layer_pa: np.ndarray,
    ) -> Path:
        """Return a stable cache path for computed line opacity."""
        digest = hashlib.sha256()
        digest.update(self.resolved_line_table_name().encode("utf-8"))
        digest.update(band.name.encode("utf-8"))
        digest.update(np.asarray(band.grid(), dtype=np.float64).tobytes())
        digest.update(np.asarray(temperature_layer_k, dtype=np.float64).tobytes())
        digest.update(np.asarray(pressure_layer_pa, dtype=np.float64).tobytes())
        return self.absorption_cache_dir / f"line_opacity_{band.name}_{digest.hexdigest()[:16]}.nc"


def ensure_path(path_like: str | Path) -> Path:
    """Normalize a string or path-like object into a resolved Path."""
    return Path(path_like).expanduser().resolve()


def coerce_isotopologue_ids(values: Iterable[int] | None) -> tuple[int, ...]:
    """Normalize isotopologue ids into a tuple of integers."""
    if values is None:
        return (1, 2, 3, 4, 5, 6, 7)
    return tuple(int(v) for v in values)
