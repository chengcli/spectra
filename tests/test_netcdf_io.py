from pathlib import Path

import numpy as np
import xarray as xr

from venus_atm_1d.config import SpectralBandConfig, VenusRunConfig
from venus_atm_1d.netcdf_io import build_dataset, write_dataset
from venus_atm_1d.opacity import SpectralOpacity
from venus_atm_1d.venus_reference import build_reference_profile


def _opacity(grid, nlayer):
    shape = (nlayer, grid.size)
    zeros = np.zeros(shape, dtype=np.float64)
    return SpectralOpacity(grid, zeros, zeros, zeros, zeros)


def test_write_dataset_contains_expected_variables(tmp_path: Path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "cache",
        nlevel=4,
        top_altitude_m=3000.0,
        sw_band=SpectralBandConfig("sw", 2000.0, 2002.0, 1.0),
        lw_band=SpectralBandConfig("lw", 20.0, 22.0, 1.0),
    )
    profile = build_reference_profile(config)
    sw = _opacity(config.sw_band.grid(), profile.nlayer)
    lw = _opacity(config.lw_band.grid(), profile.nlayer)

    ds = build_dataset(
        config=config,
        profile=profile,
        sw_opacity=sw,
        lw_opacity=lw,
        sw_flux_up=np.zeros((profile.nlevel, sw.wavenumber_cm1.size)),
        sw_flux_down=np.zeros((profile.nlevel, sw.wavenumber_cm1.size)),
        sw_flux_net=np.zeros((profile.nlevel, sw.wavenumber_cm1.size)),
        lw_flux_up=np.zeros((profile.nlevel, lw.wavenumber_cm1.size)),
        lw_flux_down=np.zeros((profile.nlevel, lw.wavenumber_cm1.size)),
        lw_flux_net=np.zeros((profile.nlevel, lw.wavenumber_cm1.size)),
        cia_source_path=tmp_path / "CO2-CO2_2024.cia",
    )
    write_dataset(ds, config.output_path)

    reopened = xr.load_dataset(config.output_path)
    assert "temperature_level" in reopened
    assert "tau_lw" in reopened
    assert "flux_down_sw" in reopened
