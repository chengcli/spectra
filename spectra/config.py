"""Runtime configuration for a 1D radiative-transfer workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path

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
class HitranSpecies:
    """Resolved HITRAN metadata for one molecular species."""

    name: str
    molecule_id: int
    isotopologue_ids: tuple[int, ...]
    cia_filename: str | None = None

    @property
    def line_table_prefix(self) -> str:
        """Return the cache prefix used for the species line table."""
        return f"{self.name.lower()}_lines"

    @property
    def cia_pair(self) -> str:
        """Return the self-broadening CIA pair name."""
        return f"{self.name}-{self.name}"


@dataclass(frozen=True)
class HitranCiaPair:
    """Resolved HITRAN CIA metadata for one collisional pair."""

    pair: str
    filename: str


def _normalize_cia_pair_name(pair: str) -> str:
    return "-".join(part.strip().upper() for part in str(pair).split("-") if part.strip())


_HITRAN_CIA_PAIRS_BY_NAME: dict[str, HitranCiaPair] = {
    "CO2-CO2": HitranCiaPair(pair="CO2-CO2", filename="CO2-CO2_2024.cia"),
    "H2-H2": HitranCiaPair(pair="H2-H2", filename="H2-H2_2011.cia"),
    "CH4-CH4": HitranCiaPair(pair="CH4-CH4", filename="CH4-CH4_2011.cia"),
    "N2-N2": HitranCiaPair(pair="N2-N2", filename="N2-N2_2021.cia"),
    "CO2-CH4": HitranCiaPair(pair="CO2-CH4", filename="CO2-CH4_2024.cia"),
    "CO2-H2": HitranCiaPair(pair="CO2-H2", filename="CO2-H2_2024.cia"),
    "H2-HE": HitranCiaPair(pair="H2-He", filename="H2-He_2011.cia"),
    "N2-CH4": HitranCiaPair(pair="N2-CH4", filename="N2-CH4_2024.cia"),
}


_HITRAN_SPECIES_BY_NAME: dict[str, HitranSpecies] = {
    "CO2": HitranSpecies(
        name="CO2",
        molecule_id=2,
        isotopologue_ids=(1, 2, 3, 4, 5, 6, 7),
        cia_filename="CO2-CO2_2024.cia",
    ),
    "H2O": HitranSpecies(
        name="H2O",
        molecule_id=1,
        isotopologue_ids=(1, 2, 3, 4, 5, 6, 7),
        cia_filename=None,
    ),
    "H2": HitranSpecies(
        name="H2",
        molecule_id=45,
        isotopologue_ids=(1, 2),
        cia_filename="H2-H2_2011.cia",
    ),
    "CH4": HitranSpecies(
        name="CH4",
        molecule_id=6,
        isotopologue_ids=(1, 2, 3, 4),
        cia_filename="CH4-CH4_2011.cia",
    ),
    "N2": HitranSpecies(
        name="N2",
        molecule_id=22,
        isotopologue_ids=(1, 2),
        cia_filename="N2-N2_2021.cia",
    ),
}


def resolve_hitran_cia_pair(pair: str) -> HitranCiaPair:
    """Resolve a supported HITRAN CIA pair by name, allowing reversed order."""
    key = _normalize_cia_pair_name(pair)
    resolved = _HITRAN_CIA_PAIRS_BY_NAME.get(key)
    if resolved is not None:
        return resolved
    parts = key.split("-")
    if len(parts) == 2:
        reversed_key = f"{parts[1]}-{parts[0]}"
        resolved = _HITRAN_CIA_PAIRS_BY_NAME.get(reversed_key)
        if resolved is not None:
            return resolved
    supported = ", ".join(sorted(metadata.pair for metadata in _HITRAN_CIA_PAIRS_BY_NAME.values()))
    raise ValueError(f"Unsupported CIA pair {pair!r}. Supported pairs: {supported}.")


def supported_hitran_cia_pairs() -> tuple[HitranCiaPair, ...]:
    """Return the built-in HITRAN CIA pair metadata."""
    return tuple(_HITRAN_CIA_PAIRS_BY_NAME[key] for key in sorted(_HITRAN_CIA_PAIRS_BY_NAME))


def supported_hitran_species_names() -> tuple[str, ...]:
    """Return the built-in HITRAN line-species names."""
    return tuple(sorted(_HITRAN_SPECIES_BY_NAME))


def resolve_hitran_species(name: str) -> HitranSpecies:
    """Resolve a supported HITRAN species by name."""
    key = str(name).upper()
    try:
        return _HITRAN_SPECIES_BY_NAME[key]
    except KeyError as exc:
        supported = ", ".join(sorted(_HITRAN_SPECIES_BY_NAME))
        raise ValueError(f"Unsupported species {name!r}. Supported species: {supported}.") from exc


@dataclass(frozen=True)
class RunConfig:
    """Top-level configuration for the end-to-end column workflow."""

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
    species_name: str = "CO2"
    isotopologue_ids: tuple[int, ...] | None = None
    cia_index_url: str = "https://hitran.org/cia/"
    refresh_hitran: bool = False
    min_line_strength: float = 1.0e-27

    @property
    def spectral_bands(self) -> tuple[SpectralBandConfig, SpectralBandConfig]:
        return (self.sw_band, self.lw_band)

    @property
    def hitran_species(self) -> HitranSpecies:
        """Return the resolved HITRAN species metadata."""
        return resolve_hitran_species(self.species_name)

    @property
    def molecule_id(self) -> int:
        """Return the HITRAN molecule id for the selected species."""
        return self.hitran_species.molecule_id

    @property
    def cia_pair(self) -> str:
        """Return the configured self-CIA pair name."""
        return self.hitran_species.cia_pair

    @property
    def cia_filename(self) -> str:
        """Return the configured CIA filename for the selected species."""
        cia_filename = self.hitran_species.cia_filename
        if cia_filename is None:
            raise ValueError(f"No CIA file is configured for species {self.hitran_species.name}.")
        return cia_filename

    def resolved_isotopologue_ids(self) -> tuple[int, ...]:
        """Return the active local isotopologue ids for the selected species."""
        if self.isotopologue_ids is None:
            return self.hitran_species.isotopologue_ids
        return tuple(int(value) for value in self.isotopologue_ids)

    def spectral_union_bounds(self) -> tuple[float, float]:
        mins = [band.wavenumber_min_cm1 for band in self.spectral_bands]
        maxs = [band.wavenumber_max_cm1 for band in self.spectral_bands]
        return min(mins), max(maxs)

    def resolved_line_table_name(self) -> str:
        """Return a cache-stable HITRAN table name keyed by spectral bounds."""
        lower, upper = self.spectral_union_bounds()
        lower_tag = str(int(round(lower)))
        upper_tag = str(int(round(upper)))
        return f"{self.hitran_species.line_table_prefix}_{lower_tag}_{upper_tag}"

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

