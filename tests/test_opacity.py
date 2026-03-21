import numpy as np

from venus_atm_1d.config import SpectralBandConfig, VenusRunConfig
from venus_atm_1d.hitran_cia import CiaBlock, CiaDataset
from venus_atm_1d.opacity import compute_band_opacity, get_or_compute_line_opacity
from venus_atm_1d.venus_reference import build_reference_profile


class FakeLineProvider:
    table_name = "fake_lines"
    cache_dir = None
    diluent = {"self": 1.0}

    def __init__(self) -> None:
        self.calls = 0

    def absorption_coefficient_cm1(self, wavenumber_grid_cm1, temperature_k, pressure_pa):
        del temperature_k, pressure_pa
        self.calls += 1
        return np.full_like(wavenumber_grid_cm1, 1.0e-6, dtype=np.float64)


def test_total_opacity_is_nonnegative_and_additive(tmp_path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "cache",
        nlevel=4,
        top_altitude_m=3000.0,
    )
    profile = build_reference_profile(config)
    cia = CiaDataset(
        pair="CO2-CO2",
        source_path=tmp_path / "mock.cia",
        blocks=(
            CiaBlock(
                temperature_k=200.0,
                wavenumber_cm1=np.array([20.0, 21.0, 22.0]),
                binary_cross_section_cm5_molecule2=np.array([1.0e-46, 1.0e-46, 1.0e-46]),
            ),
            CiaBlock(
                temperature_k=800.0,
                wavenumber_cm1=np.array([20.0, 21.0, 22.0]),
                binary_cross_section_cm5_molecule2=np.array([2.0e-46, 2.0e-46, 2.0e-46]),
            ),
        ),
    )
    kappa_line = np.full((profile.nlayer, 3), 1.0e-6, dtype=np.float64)
    opacity = compute_band_opacity(profile, np.array([20.0, 21.0, 22.0]), cia, kappa_line)

    assert np.all(opacity.kappa_total_cm1 >= 0.0)
    assert np.allclose(opacity.kappa_total_cm1, opacity.kappa_line_cm1 + opacity.kappa_cia_cm1)
    assert np.all(opacity.tau >= 0.0)


def test_line_opacity_cache_is_reused(tmp_path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "cache",
        nlevel=4,
        top_altitude_m=3000.0,
        lw_band=SpectralBandConfig("lw", 20.0, 22.0, 1.0),
    )
    profile = build_reference_profile(config)
    provider = FakeLineProvider()

    first = get_or_compute_line_opacity(config, config.lw_band, profile, provider)
    second = get_or_compute_line_opacity(config, config.lw_band, profile, provider)

    assert provider.calls == profile.nlayer
    assert np.allclose(first, second)
    cache_path = config.line_opacity_cache_path(
        config.lw_band,
        profile.temperature_layer_k,
        profile.pressure_layer_pa,
    )
    assert cache_path.exists()
    assert cache_path.parent == config.output_path.parent
