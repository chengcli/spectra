"""Reference atmosphere construction utilities."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import RunConfig


R_GAS = 8.31446261815324
K_BOLTZMANN = 1.380649e-23
REFERENCE_GRAVITY_M_S2 = 8.87
CO2_MOLAR_MASS_KG_MOL = 44.01e-3
LOSCHMIDT_CM3 = 2.686780111e19


@dataclass(frozen=True)
class AtmosphereProfile:
    """Geometric, thermodynamic, and composition state on a 1D column."""

    altitude_level_m: np.ndarray
    altitude_layer_m: np.ndarray
    thickness_layer_m: np.ndarray
    temperature_level_k: np.ndarray
    temperature_layer_k: np.ndarray
    pressure_level_pa: np.ndarray
    pressure_layer_pa: np.ndarray
    number_density_layer_cm3: np.ndarray
    amagat_layer: np.ndarray

    @property
    def nlevel(self) -> int:
        return int(self.altitude_level_m.size)

    @property
    def nlayer(self) -> int:
        return int(self.altitude_layer_m.size)


def reference_temperature_profile(altitude_m: np.ndarray, surface_temperature_k: float) -> np.ndarray:
    """Piecewise temperature profile used by the default reference atmosphere."""
    z_km = altitude_m / 1000.0
    temp = np.empty_like(z_km, dtype=np.float64)

    seg0 = z_km <= 60.0
    seg1 = (z_km > 60.0) & (z_km <= 75.0)
    seg2 = (z_km > 75.0) & (z_km <= 100.0)
    seg3 = z_km > 100.0

    temp[seg0] = surface_temperature_k + (230.0 - surface_temperature_k) * (z_km[seg0] / 60.0)
    temp[seg1] = 230.0 + (205.0 - 230.0) * ((z_km[seg1] - 60.0) / 15.0)
    temp[seg2] = 205.0 + (170.0 - 205.0) * ((z_km[seg2] - 75.0) / 25.0)
    temp[seg3] = 170.0 + (140.0 - 170.0) * ((z_km[seg3] - 100.0) / 20.0)
    return np.clip(temp, 135.0, surface_temperature_k)


def hydrostatic_pressure_profile(
    altitude_level_m: np.ndarray,
    temperature_level_k: np.ndarray,
    surface_pressure_pa: float,
) -> np.ndarray:
    """Integrate hydrostatic balance upward on the level grid."""
    pressure = np.empty_like(temperature_level_k, dtype=np.float64)
    pressure[0] = surface_pressure_pa
    scale = REFERENCE_GRAVITY_M_S2 * CO2_MOLAR_MASS_KG_MOL / R_GAS
    for idx in range(1, altitude_level_m.size):
        dz = altitude_level_m[idx] - altitude_level_m[idx - 1]
        tbar = 0.5 * (temperature_level_k[idx] + temperature_level_k[idx - 1])
        pressure[idx] = pressure[idx - 1] * np.exp(-scale * dz / tbar)
    return pressure


def build_reference_atmosphere(config: RunConfig) -> AtmosphereProfile:
    """Build the default 1D reference atmosphere."""
    if config.nlevel < 2:
        raise ValueError("nlevel must be at least 2")

    altitude_level_m = np.linspace(0.0, config.top_altitude_m, config.nlevel, dtype=np.float64)
    altitude_layer_m = 0.5 * (altitude_level_m[:-1] + altitude_level_m[1:])
    thickness_layer_m = np.diff(altitude_level_m)

    temperature_level_k = reference_temperature_profile(altitude_level_m, config.surface_temperature_k)
    pressure_level_pa = hydrostatic_pressure_profile(
        altitude_level_m=altitude_level_m,
        temperature_level_k=temperature_level_k,
        surface_pressure_pa=config.surface_pressure_pa,
    )

    temperature_layer_k = 0.5 * (temperature_level_k[:-1] + temperature_level_k[1:])
    pressure_layer_pa = np.sqrt(pressure_level_pa[:-1] * pressure_level_pa[1:])
    number_density_layer_cm3 = pressure_layer_pa / (K_BOLTZMANN * temperature_layer_k) / 1.0e6
    amagat_layer = number_density_layer_cm3 / LOSCHMIDT_CM3

    return AtmosphereProfile(
        altitude_level_m=altitude_level_m,
        altitude_layer_m=altitude_layer_m,
        thickness_layer_m=thickness_layer_m,
        temperature_level_k=temperature_level_k,
        temperature_layer_k=temperature_layer_k,
        pressure_level_pa=pressure_level_pa,
        pressure_layer_pa=pressure_layer_pa,
        number_density_layer_cm3=number_density_layer_cm3,
        amagat_layer=amagat_layer,
    )
