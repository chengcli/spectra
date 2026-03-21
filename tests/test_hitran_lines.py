from venus_atm_1d.config import VenusRunConfig
from venus_atm_1d.hitran_lines import download_hitran_lines


class FakeHapi:
    def __init__(self):
        self.db_dir = None
        self.calls = []

    def db_begin(self, path):
        self.db_dir = path

    def fetch_by_ids(self, table_name, iso_ids, numin, numax):
        self.calls.append((table_name, tuple(iso_ids), numin, numax))


def test_download_hitran_lines_uses_union_bounds(monkeypatch, tmp_path) -> None:
    fake = FakeHapi()
    monkeypatch.setattr("venus_atm_1d.hitran_lines._import_hapi", lambda: fake)
    config = VenusRunConfig(output_path=tmp_path / "out.nc", hitran_cache_dir=tmp_path / "cache")

    db = download_hitran_lines(config)

    assert db.table_name == config.resolved_line_table_name()
    assert fake.db_dir == str(config.hitran_cache_dir)
    assert fake.calls == [
        (
            config.resolved_line_table_name(),
            config.isotopologue_ids,
            config.lw_band.wavenumber_min_cm1,
            config.sw_band.wavenumber_max_cm1,
        )
    ]


def test_download_hitran_lines_skips_fetch_when_cache_exists(monkeypatch, tmp_path) -> None:
    fake = FakeHapi()
    monkeypatch.setattr("venus_atm_1d.hitran_lines._import_hapi", lambda: fake)
    config = VenusRunConfig(output_path=tmp_path / "out.nc", hitran_cache_dir=tmp_path / "cache")
    config.hitran_cache_dir.mkdir(parents=True, exist_ok=True)
    table_name = config.resolved_line_table_name()
    (config.hitran_cache_dir / f"{table_name}.data").write_text("x", encoding="utf-8")
    (config.hitran_cache_dir / f"{table_name}.header").write_text("x", encoding="utf-8")

    download_hitran_lines(config)

    assert fake.calls == []
