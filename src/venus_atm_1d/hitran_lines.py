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


def _resolve_global_isotopologue_ids(hapi, config: VenusRunConfig) -> tuple[int, ...]:
    """Translate molecule-local isotope numbers to HITRAN global isotope ids."""
    iso_index = hapi.ISO_INDEX["id"]
    global_ids: list[int] = []
    for local_iso_id in config.isotopologue_ids:
        try:
            global_ids.append(int(hapi.ISO[(config.molecule_id, int(local_iso_id))][iso_index]))
        except KeyError as exc:
            raise ValueError(
                f"Unsupported isotopologue {(config.molecule_id, int(local_iso_id))} "
                "for the configured molecule."
            ) from exc
    return tuple(global_ids)


def _cache_matches_requested_molecule(hapi, table_name: str, molecule_id: int) -> bool:
    """Return True when the cached HAPI table contains only the requested molecule."""
    try:
        hapi.storage2cache(table_name)
    except Exception:
        return False
    try:
        molec_ids = hapi.LOCAL_TABLE_CACHE[table_name]["data"]["molec_id"]
    except Exception:
        return False
    return {int(value) for value in molec_ids} == {int(molecule_id)}


def download_hitran_lines(config: VenusRunConfig) -> LineDatabase:
    """Fetch the CO2 line table for the spectral range used by the model."""
    config.ensure_directories()
    hapi = _import_hapi()
    bounds_min, bounds_max = config.spectral_union_bounds()
    table_name = config.resolved_line_table_name()
    global_iso_ids = _resolve_global_isotopologue_ids(hapi, config)
    hapi.db_begin(str(config.hitran_cache_dir))
    data_path = config.hitran_cache_dir / f"{table_name}.data"
    header_path = config.hitran_cache_dir / f"{table_name}.header"
    cache_is_valid = (
        data_path.exists()
        and header_path.exists()
        and _cache_matches_requested_molecule(hapi, table_name, config.molecule_id)
    )
    if config.refresh_hitran or not cache_is_valid:
        hapi.fetch_by_ids(
            table_name,
            list(global_iso_ids),
            bounds_min,
            bounds_max,
        )
    return LineDatabase(
        table_name=table_name,
        cache_dir=config.hitran_cache_dir,
        wavenumber_min_cm1=bounds_min,
        wavenumber_max_cm1=bounds_max,
    )
