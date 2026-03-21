import numpy as np
from venus_atm_1d.config import VenusRunConfig
from venus_atm_1d.hitran_lines import download_hitran_lines


class FakeHapi:
    def __init__(self):
        self.db_dir = None
        self.calls = []
        self.storage_calls = []
        self.LOCAL_TABLE_CACHE = {}
        self.ISO_INDEX = {"id": 0}
        self.ISO = {
            (2, 1): (7,),
            (2, 2): (8,),
            (2, 3): (9,),
            (2, 4): (10,),
            (2, 5): (11,),
            (2, 6): (12,),
            (2, 7): (13,),
        }

    def db_begin(self, path):
        self.db_dir = path

    def fetch_by_ids(self, table_name, iso_ids, numin, numax):
        self.calls.append((table_name, tuple(iso_ids), numin, numax))

    def storage2cache(self, table_name):
        self.storage_calls.append(table_name)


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
            (7, 8, 9, 10, 11, 12, 13),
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
    fake.LOCAL_TABLE_CACHE[table_name] = {"data": {"molec_id": [2, 2, 2]}}

    download_hitran_lines(config)

    assert fake.calls == []
    assert fake.storage_calls == [table_name]


def test_download_hitran_lines_refetches_contaminated_cache(monkeypatch, tmp_path) -> None:
    fake = FakeHapi()
    monkeypatch.setattr("venus_atm_1d.hitran_lines._import_hapi", lambda: fake)
    config = VenusRunConfig(output_path=tmp_path / "out.nc", hitran_cache_dir=tmp_path / "cache")
    config.hitran_cache_dir.mkdir(parents=True, exist_ok=True)
    table_name = config.resolved_line_table_name()
    (config.hitran_cache_dir / f"{table_name}.data").write_text("x", encoding="utf-8")
    (config.hitran_cache_dir / f"{table_name}.header").write_text("x", encoding="utf-8")
    fake.LOCAL_TABLE_CACHE[table_name] = {"data": {"molec_id": [1, 2]}}

    download_hitran_lines(config)

    assert fake.storage_calls == [table_name]
    assert fake.calls == [
        (
            table_name,
            (7, 8, 9, 10, 11, 12, 13),
            config.lw_band.wavenumber_min_cm1,
            config.sw_band.wavenumber_max_cm1,
        )
    ]


from venus_atm_1d.hitran_lines import HitranLineList, plot_hitran_line_positions


def test_plot_hitran_line_positions_writes_png(tmp_path):
    line_list = HitranLineList(
        species_name="H2",
        table_name="mock",
        wavenumber_cm1=np.array([20.0, 100.0, 1000.0]),
        line_intensity=np.array([1.0e-30, 1.0e-25, 1.0e-20]),
    )
    figure_path = tmp_path / "h2_lines.png"
    plot_hitran_line_positions(line_list, figure_path)
    assert figure_path.exists()
