"""HITRAN/HAPI line-download and line-opacity helpers."""

from __future__ import annotations

import importlib
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import VenusRunConfig


def _import_hapi():
    try:
        return importlib.import_module("hapi")
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("HAPI is required for HITRAN line downloads.") from exc


def resolve_hitran_password(config: VenusRunConfig) -> str | None:
    """Resolve the configured HITRAN password environment variable."""
    if not config.hitran_password_env:
        return None
    return os.environ.get(config.hitran_password_env)


@dataclass(frozen=True)
class LineDatabase:
    """Description of the cached HITRAN line table."""

    table_name: str
    cache_dir: Path
    wavenumber_min_cm1: float
    wavenumber_max_cm1: float


class HapiLineProvider:
    """Compute line absorption coefficients from a cached HAPI table."""

    def __init__(
        self,
        table_name: str,
        cache_dir: Path | None = None,
        diluent: dict[str, float] | None = None,
    ) -> None:
        self._hapi = _import_hapi()
        self.table_name = table_name
        self.cache_dir = cache_dir
        self.diluent = diluent or {"self": 1.0}
        if cache_dir is not None:
            self._hapi.db_begin(str(cache_dir))

    def absorption_coefficient_cm1(
        self,
        wavenumber_grid_cm1: np.ndarray,
        temperature_k: float,
        pressure_pa: float,
    ) -> np.ndarray:
        """Return line absorption coefficient on the requested grid."""
        pressure_atm = float(pressure_pa) / 101_325.0
        _, coef = self._hapi.absorptionCoefficient_Voigt(
            SourceTables=self.table_name,
            OmegaGrid=np.asarray(wavenumber_grid_cm1, dtype=np.float64),
            Environment={"T": float(temperature_k), "p": pressure_atm},
            Diluent=self.diluent,
            HITRAN_units=False,
        )
        return np.asarray(coef, dtype=np.float64)

    def cross_section_cm2_molecule(
        self,
        wavenumber_grid_cm1: np.ndarray,
        temperature_k: float,
        pressure_pa: float,
    ) -> np.ndarray:
        """Return line absorption cross section in cm^2/molecule."""
        pressure_atm = float(pressure_pa) / 101_325.0
        _, coef = self._hapi.absorptionCoefficient_Voigt(
            SourceTables=self.table_name,
            OmegaGrid=np.asarray(wavenumber_grid_cm1, dtype=np.float64),
            Environment={"T": float(temperature_k), "p": pressure_atm},
            Diluent=self.diluent,
            HITRAN_units=True,
        )
        return np.asarray(coef, dtype=np.float64)


def download_hitran_lines(config: VenusRunConfig) -> LineDatabase:
    """Fetch the CO2 line table for the spectral range used by the model."""
    config.ensure_directories()
    hapi = _import_hapi()
    bounds_min, bounds_max = config.spectral_union_bounds()
    table_name = config.resolved_line_table_name()
    hapi.db_begin(str(config.hitran_cache_dir))
    data_path = config.hitran_cache_dir / f"{table_name}.data"
    header_path = config.hitran_cache_dir / f"{table_name}.header"
    if config.refresh_hitran or not (data_path.exists() and header_path.exists()):
        hapi.fetch_by_ids(
            table_name,
            list(config.isotopologue_ids),
            bounds_min,
            bounds_max,
        )
    return LineDatabase(
        table_name=table_name,
        cache_dir=config.hitran_cache_dir,
        wavenumber_min_cm1=bounds_min,
        wavenumber_max_cm1=bounds_max,
    )
