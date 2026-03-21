"""DISORT coupling for SW and LW spectral fluxes."""

from __future__ import annotations

import numpy as np
import torch

from .config import VenusRunConfig
from .opacity import SpectralOpacity
from .venus_reference import AtmosphereProfile


def _build_prop_tensor(tau: np.ndarray, nmom: int) -> torch.Tensor:
    """Construct the DISORT optical-property tensor."""
    nwave, nlayer = tau.shape[1], tau.shape[0]
    nprop = 2 + nmom
    prop = torch.zeros((nwave, 1, nlayer, nprop), dtype=torch.float64)
    prop[:, 0, :, 0] = torch.from_numpy(tau.T)
    return prop


def _new_disort(config: VenusRunConfig, wavenumber_cm1: np.ndarray, thermal: bool):
    import pydisort

    nwave = int(wavenumber_cm1.size)
    flags = "onlyfl,lamber,quiet"
    if thermal:
        flags += ",planck"
    op = pydisort.DisortOptions().flags(flags).nwave(int(nwave)).ncol(1)
    if nwave == 1:
        lower = upper = np.asarray(wavenumber_cm1, dtype=np.float64)
    else:
        edges = np.empty(nwave + 1, dtype=np.float64)
        edges[1:-1] = 0.5 * (wavenumber_cm1[:-1] + wavenumber_cm1[1:])
        edges[0] = wavenumber_cm1[0] - 0.5 * (wavenumber_cm1[1] - wavenumber_cm1[0])
        edges[-1] = wavenumber_cm1[-1] + 0.5 * (wavenumber_cm1[-1] - wavenumber_cm1[-2])
        lower = edges[:-1]
        upper = edges[1:]
    op.wave_lower(lower)
    op.wave_upper(upper)
    op.ds().nlyr = config.nlevel - 1
    op.ds().nstr = config.disort_streams
    op.ds().nmom = config.disort_streams
    op.ds().nphase = config.disort_streams
    return pydisort.Disort(op)


def run_sw_fluxes(
    config: VenusRunConfig,
    profile: AtmosphereProfile,
    opacity: SpectralOpacity,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute shortwave upward, downward, and net fluxes."""
    nwave = int(opacity.wavenumber_cm1.size)
    ds = _new_disort(config, wavenumber_cm1=opacity.wavenumber_cm1, thermal=False)
    prop = _build_prop_tensor(opacity.tau, config.disort_streams)

    beam = np.full((nwave, 1), config.solar_constant_w_m2 * config.solar_zenith_cosine, dtype=np.float64)
    albedo = np.full((nwave, 1), config.sw_surface_albedo, dtype=np.float64)
    result = ds.forward(
        prop,
        fbeam=torch.from_numpy(beam),
        umu0=torch.tensor([config.solar_zenith_cosine], dtype=torch.float64),
        phi0=torch.tensor([0.0], dtype=torch.float64),
        albedo=torch.from_numpy(albedo),
    )
    out = result[:, 0].detach().cpu().numpy()
    flux_up = out[:, :, 0].T
    flux_down = out[:, :, 1].T
    flux_net = flux_down - flux_up
    return flux_up, flux_down, flux_net


def run_lw_fluxes(
    config: VenusRunConfig,
    profile: AtmosphereProfile,
    opacity: SpectralOpacity,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute longwave upward, downward, and net fluxes."""
    nwave = int(opacity.wavenumber_cm1.size)
    ds = _new_disort(config, wavenumber_cm1=opacity.wavenumber_cm1, thermal=True)
    prop = _build_prop_tensor(opacity.tau, config.disort_streams)

    out = ds.forward(
        prop,
        temf=torch.from_numpy(profile.temperature_level_k[None, :]),
        albedo=torch.full((nwave, 1), config.lw_surface_albedo, dtype=torch.float64),
        temis=torch.full((nwave, 1), config.lw_surface_emissivity, dtype=torch.float64),
        btemp=torch.tensor([profile.temperature_level_k[0]], dtype=torch.float64),
        ttemp=torch.tensor([0.0], dtype=torch.float64),
    ).detach().cpu().numpy()[:, 0]

    flux_up = out[:, :, 0].T
    flux_down = out[:, :, 1].T
    flux_net = flux_down - flux_up
    return flux_up, flux_down, flux_net
