"""Single-state absorption spectrum utilities and plotting."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import tempfile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "venus_atm_1d_matplotlib"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

from .config import SpectralBandConfig, VenusRunConfig
from .hitran_cia import CiaDataset, download_cia_file, parse_cia_file
from .hitran_lines import HapiLineProvider, download_hitran_lines
from .venus_reference import LOSCHMIDT_CM3, K_BOLTZMANN


@dataclass(frozen=True)
class AbsorptionSpectrum:
    """Absorption coefficient terms for one pressure-temperature state."""

    wavenumber_cm1: np.ndarray
    kappa_line_cm1: np.ndarray
    kappa_cia_cm1: np.ndarray
    kappa_total_cm1: np.ndarray
    temperature_k: float
    pressure_pa: float


def amagat_from_pressure_temperature(pressure_pa: float, temperature_k: float) -> float:
    """Convert thermodynamic state to amagat number density."""
    number_density_cm3 = pressure_pa / (K_BOLTZMANN * temperature_k) / 1.0e6
    return float(number_density_cm3 / LOSCHMIDT_CM3)


def compute_absorption_spectrum_from_sources(
    *,
    wavenumber_grid_cm1: np.ndarray,
    temperature_k: float,
    pressure_pa: float,
    line_provider: HapiLineProvider,
    cia_dataset: CiaDataset,
) -> AbsorptionSpectrum:
    """Compute line, CIA, and total absorption coefficients on one grid."""
    wavenumber_grid_cm1 = np.asarray(wavenumber_grid_cm1, dtype=np.float64)
    kappa_line_cm1 = line_provider.absorption_coefficient_cm1(
        wavenumber_grid_cm1=wavenumber_grid_cm1,
        temperature_k=temperature_k,
        pressure_pa=pressure_pa,
    )
    cia_xsec_cm1_amagat2 = cia_dataset.interpolate_to_grid(
        temperature_k=temperature_k,
        wavenumber_grid_cm1=wavenumber_grid_cm1,
    )
    amagat = amagat_from_pressure_temperature(pressure_pa=pressure_pa, temperature_k=temperature_k)
    kappa_cia_cm1 = cia_xsec_cm1_amagat2 * amagat**2
    return AbsorptionSpectrum(
        wavenumber_cm1=wavenumber_grid_cm1,
        kappa_line_cm1=np.asarray(kappa_line_cm1, dtype=np.float64),
        kappa_cia_cm1=np.asarray(kappa_cia_cm1, dtype=np.float64),
        kappa_total_cm1=np.asarray(kappa_line_cm1 + kappa_cia_cm1, dtype=np.float64),
        temperature_k=float(temperature_k),
        pressure_pa=float(pressure_pa),
    )


def compute_absorption_spectrum(
    config: VenusRunConfig,
    band: SpectralBandConfig,
    temperature_k: float,
    pressure_pa: float,
) -> AbsorptionSpectrum:
    """Download/load spectroscopy inputs and compute one-state absorption."""
    config.ensure_directories()
    line_db = download_hitran_lines(config)
    line_provider = HapiLineProvider(line_db.table_name, cache_dir=line_db.cache_dir)
    cia_path = download_cia_file(config)
    cia_dataset = parse_cia_file(cia_path, config.cia_pair)
    return compute_absorption_spectrum_from_sources(
        wavenumber_grid_cm1=band.grid(),
        temperature_k=temperature_k,
        pressure_pa=pressure_pa,
        line_provider=line_provider,
        cia_dataset=cia_dataset,
    )


def spectrum_to_dataset(spectrum: AbsorptionSpectrum) -> xr.Dataset:
    """Convert a single-state absorption spectrum to an xarray dataset."""
    return xr.Dataset(
        coords={"wavenumber_cm1": ("wavenumber_cm1", spectrum.wavenumber_cm1)},
        data_vars={
            "kappa_line_cm1": ("wavenumber_cm1", spectrum.kappa_line_cm1),
            "kappa_cia_cm1": ("wavenumber_cm1", spectrum.kappa_cia_cm1),
            "kappa_total_cm1": ("wavenumber_cm1", spectrum.kappa_total_cm1),
        },
        attrs={
            "temperature_k": spectrum.temperature_k,
            "pressure_pa": spectrum.pressure_pa,
            "pressure_bar": spectrum.pressure_pa / 1.0e5,
        },
    )


def write_spectrum_dataset(spectrum: AbsorptionSpectrum, output_path: Path) -> None:
    """Write a single-state absorption spectrum dataset to NetCDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dataset = spectrum_to_dataset(spectrum)
    dataset.to_netcdf(output_path)
    dataset.close()


def plot_absorption_spectrum(spectrum: AbsorptionSpectrum, figure_path: Path) -> None:
    """Plot line, CIA, and total absorption coefficients."""
    figure_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(spectrum.wavenumber_cm1, spectrum.kappa_line_cm1, label="Line")
    ax.plot(spectrum.wavenumber_cm1, spectrum.kappa_cia_cm1, label="CIA")
    ax.plot(spectrum.wavenumber_cm1, spectrum.kappa_total_cm1, label="Total", linewidth=2.0)
    ax.set_yscale("log")
    ax.set_xlabel("Wavenumber [cm$^{-1}$]")
    ax.set_ylabel("Absorption coefficient [cm$^{-1}$]")
    ax.set_title(
        f"CO2 absorption at T={spectrum.temperature_k:.1f} K, "
        f"p={spectrum.pressure_pa / 1.0e5:.3f} bar"
    )
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(figure_path, dpi=150)
    plt.close(fig)
