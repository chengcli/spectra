from venus_atm_1d.config import VenusRunConfig, resolve_hitran_species


def test_resolve_hitran_species_is_case_insensitive() -> None:
    species = resolve_hitran_species("co2")
    assert species.name == "CO2"
    assert species.molecule_id == 2
    assert species.cia_pair == "CO2-CO2"


def test_config_derives_species_dependent_names(tmp_path) -> None:
    config = VenusRunConfig(
        output_path=tmp_path / "out.nc",
        hitran_cache_dir=tmp_path / "hitran",
        species_name="co2",
    )
    assert config.hitran_species.name == "CO2"
    assert config.molecule_id == 2
    assert config.resolved_isotopologue_ids() == (1, 2, 3, 4, 5, 6, 7)
    assert config.cia_pair == "CO2-CO2"
    assert config.cia_filename == "CO2-CO2_2024.cia"
    assert config.resolved_line_table_name().startswith("co2_lines_")


def test_resolve_hitran_species_supports_h2o() -> None:
    species = resolve_hitran_species("H2O")
    assert species.name == "H2O"
    assert species.molecule_id == 1
    assert species.cia_filename is None
