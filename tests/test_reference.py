from venus_atm_1d.config import SpectralBandConfig, VenusRunConfig
from venus_atm_1d.venus_reference import build_reference_profile


def test_reference_profile_pressure_decreases_with_altitude(tmp_path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "hitran",
        nlevel=11,
        top_altitude_m=10_000.0,
    )
    profile = build_reference_profile(config)

    assert profile.nlevel == 11
    assert profile.nlayer == 10
    assert profile.pressure_level_pa[0] > profile.pressure_level_pa[-1]
    assert all(profile.pressure_level_pa[i] > profile.pressure_level_pa[i + 1] for i in range(profile.nlevel - 1))


def test_spectral_grid_has_one_cm_resolution() -> None:
    band = SpectralBandConfig(name="lw", wavenumber_min_cm1=20.0, wavenumber_max_cm1=25.0, resolution_cm1=1.0)
    grid = band.grid()
    assert grid.tolist() == [20.0, 21.0, 22.0, 23.0, 24.0, 25.0]
