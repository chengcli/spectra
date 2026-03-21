"""Tools for 1D spectroscopy and radiative-transfer calculations."""

from .config import RunConfig, SpectralBandConfig
from .pipeline import run_reference_case
from .spectrum import AbsorptionSpectrum, compute_absorption_spectrum
from .atmosphere import AtmosphereProfile, build_reference_atmosphere

__all__ = [
    "AbsorptionSpectrum",
    "AtmosphereProfile",
    "SpectralBandConfig",
    "RunConfig",
    "build_reference_atmosphere",
    "compute_absorption_spectrum",
    "run_reference_case",
]
