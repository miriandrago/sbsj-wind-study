from analysis import (SECTORS, clean, crosswind_kt, load_database,
                      load_raw, sector_index, usability)


def test_crosswind_aligned_is_zero():
    assert crosswind_kt(20, 150) == 0
    assert abs(crosswind_kt(20, 330)) < 1e-9  # reciprocal runway direction


def test_crosswind_perpendicular_equals_speed():
    assert abs(crosswind_kt(20, 240) - 20) < 1e-9


def test_sector_index_cardinal_points():
    assert SECTORS[sector_index(0)] == "N"
    assert SECTORS[sector_index(90)] == "E"
    assert SECTORS[sector_index(180)] == "S"
    assert SECTORS[sector_index(270)] == "W"
    assert SECTORS[sector_index(150)] == "SSE"


def test_cleaning_rules_on_synthetic_rows():
    raw = [
        {"valid": "2024-01-01 00:00", "drct": "120.00", "sknt": "8.00", "gust": "M"},
        {"valid": "2024-01-01 01:00", "drct": "0.00", "sknt": "0.00", "gust": "M"},
        {"valid": "2024-01-01 02:00", "drct": "M", "sknt": "M", "gust": "M"},
        {"valid": "2024-01-01 03:00", "drct": "240.00", "sknt": "15.00", "gust": "25.00"},
    ]
    obs, audit = clean(raw)
    assert audit["raw_rows"] == 4
    assert audit["dropped_missing"] == 1
    assert audit["valid_rows"] == 3
    assert audit["calm"] == 1
    assert audit["gust_reported"] == 1
    calm = [o for o in obs if o["wind_speed_kt"] == 0][0]
    assert calm["wind_dir_deg"] is None and calm["sector"] is None
    gusty = [o for o in obs if o["gust_kt"] == 25.0][0]
    assert gusty["crosswind_kt"] == 15.0  # perpendicular to runway 15


def test_real_dataset_integrity():
    raw = load_raw()
    obs, audit = clean(raw)
    assert audit["valid_rows"] > 30000
    assert audit["valid_rows"] + audit["dropped_missing"] == audit["raw_rows"]
    years = {o["year"] for o in obs}
    assert years == {2020, 2021, 2022, 2023, 2024}
    assert all(0 <= o["wind_speed_kt"] <= 60 for o in obs)
    assert all(o["wind_dir_deg"] is None or 0 < o["wind_dir_deg"] <= 360
               for o in obs)


def test_database_and_usability(tmp_path):
    db = tmp_path / "weather.db"
    n, _ = load_database(db)
    assert n > 30000
    u10, u13, u20 = (usability(db, limit) for limit in (10, 13, 20))
    assert 0 < u10 <= u13 <= u20 <= 100
