import numpy as np

from venus_atm_1d.config import SpectralBandConfig, VenusRunConfig
from venus_atm_1d.disort_rt import run_lw_fluxes, run_sw_fluxes
from venus_atm_1d.opacity import SpectralOpacity
from venus_atm_1d.venus_reference import build_reference_profile


def _mock_opacity(grid):
    tau = np.full((3, grid.size), 0.01, dtype=np.float64)
    zeros = np.zeros_like(tau)
    return SpectralOpacity(
        wavenumber_cm1=grid,
        kappa_line_cm1=zeros,
        kappa_cia_cm1=zeros,
        kappa_total_cm1=zeros,
        tau=tau,
    )


def test_disort_returns_expected_shapes(tmp_path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "cache",
        nlevel=4,
        top_altitude_m=3000.0,
        sw_band=SpectralBandConfig("sw", 2000.0, 2002.0, 1.0),
        lw_band=SpectralBandConfig("lw", 20.0, 22.0, 1.0),
    )
    profile = build_reference_profile(config)

    sw = _mock_opacity(config.sw_band.grid())
    lw = _mock_opacity(config.lw_band.grid())

    sw_up, sw_down, sw_net = run_sw_fluxes(config, profile, sw)
    lw_up, lw_down, lw_net = run_lw_fluxes(config, profile, lw)

    assert sw_up.shape == (profile.nlevel, config.sw_band.grid().size)
    assert sw_down.shape == sw_up.shape
    assert sw_net.shape == sw_up.shape
    assert lw_up.shape == (profile.nlevel, config.lw_band.grid().size)
    assert lw_down.shape == lw_up.shape
    assert lw_net.shape == lw_up.shape
