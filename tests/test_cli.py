from venus_atm_1d.cli import default_hitran_dir, default_output_path, project_root


def test_default_paths_are_inside_project_root() -> None:
    root = project_root()
    assert default_output_path().is_relative_to(root)
    assert default_hitran_dir().is_relative_to(root)
    assert default_output_path().name == "venus_reference.nc"
    assert default_hitran_dir().name == "hitran_cache"
