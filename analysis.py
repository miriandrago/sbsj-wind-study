"""SBSJ wind study: real METAR data, cleaning, SQLite loading and analysis.

Data: METAR wind observations (routine hourly + SPECI specials) (direction, sustained speed, gust)
for São José dos Campos Airport (SBSJ), Brazil, 2020-2024, retrieved from
the Iowa Environmental Mesonet (IEM) ASOS/METAR archive, Iowa State
University, which redistributes public aviation weather reports.
Raw file: data/sbsj_metar_wind_2020_2024.csv

Cleaning rules
--------------
- Rows with missing direction or speed (coded "M" by IEM) are dropped and
  counted in the coverage audit.
- Calm reports (speed 0 kt, direction coded 0) are kept for speed and
  usability statistics, but their direction is stored as NULL so they do
  not distort the direction distribution.
- Gust is NULL when not reported (METAR only reports gusts above a
  threshold relative to sustained wind, so absence is not zero).
- SPECI special reports between routine METARs are kept (they capture
  deteriorating weather); exact duplicate timestamps are counted in the
  audit. Off-hour reports overweight storm episodes in per-observation
  counts, so the report also counts independent episodes.
"""
from __future__ import annotations

import csv
import math
import sqlite3
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "sbsj_metar_wind_2020_2024.csv"
RUNWAY_HEADING_DEG = 150.0  # SBSJ runway 15/33
SECTORS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]


def crosswind_kt(speed_kt: float, wind_dir_deg: float,
                 runway_heading_deg: float = RUNWAY_HEADING_DEG) -> float:
    """Crosswind component relative to a runway heading."""
    return abs(speed_kt * math.sin(math.radians(wind_dir_deg - runway_heading_deg)))


def sector_index(wind_dir_deg: float) -> int:
    """16-sector compass index (0=N, 1=NNE, ..., 15=NNW)."""
    return int(((wind_dir_deg + 11.25) % 360) // 22.5)


def load_raw(path: Path = DATA_FILE) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def clean(raw_rows: list[dict]) -> tuple[list[dict], dict]:
    """Apply cleaning rules; return (observations, audit)."""
    audit = {"raw_rows": len(raw_rows), "dropped_missing": 0,
             "calm": 0, "gust_reported": 0}
    timestamps = Counter(r["valid"] for r in raw_rows)
    audit["duplicate_timestamps"] = sum(c - 1 for c in timestamps.values() if c > 1)

    observations: list[dict] = []
    for raw in raw_rows:
        try:
            speed = float(raw["sknt"])
            direction = float(raw["drct"])
        except (ValueError, TypeError, KeyError):
            audit["dropped_missing"] += 1
            continue
        try:
            gust: float | None = float(raw["gust"])
        except (ValueError, TypeError, KeyError):
            gust = None
        if gust is not None:
            audit["gust_reported"] += 1
        if speed == 0:
            audit["calm"] += 1
        ts = raw["valid"]  # "YYYY-MM-DD HH:MM" UTC
        observations.append({
            "timestamp": ts,
            "year": int(ts[0:4]),
            "month": int(ts[5:7]),
            "hour_utc": int(ts[11:13]),
            "wind_dir_deg": None if speed == 0 else direction,
            "sector": None if speed == 0 else sector_index(direction),
            "wind_speed_kt": speed,
            "gust_kt": gust,
            "crosswind_kt": round(crosswind_kt(speed, direction), 2),
        })
    audit["valid_rows"] = len(observations)
    return observations, audit


def load_database(db_path: str | Path = BASE / "weather.db") -> tuple[int, dict]:
    observations, audit = clean(load_raw())
    con = sqlite3.connect(db_path)
    con.execute("DROP TABLE IF EXISTS observations")
    con.execute(
        """CREATE TABLE observations (
               timestamp TEXT, year INTEGER, month INTEGER, hour_utc INTEGER,
               wind_dir_deg REAL, sector INTEGER, wind_speed_kt REAL,
               gust_kt REAL, crosswind_kt REAL)"""
    )
    con.executemany(
        "INSERT INTO observations VALUES (:timestamp, :year, :month, :hour_utc,"
        " :wind_dir_deg, :sector, :wind_speed_kt, :gust_kt, :crosswind_kt)",
        observations,
    )
    con.execute("CREATE INDEX idx_obs_year_month ON observations(year, month)")
    con.commit()
    con.close()
    return len(observations), audit


def query(db_path: str | Path, sql: str, params: tuple = ()) -> list[tuple]:
    con = sqlite3.connect(db_path)
    rows = con.execute(sql, params).fetchall()
    con.close()
    return rows


def usability(db_path: str | Path, limit_kt: float) -> float:
    """Share (%) of observations with crosswind at or below the limit."""
    return query(
        db_path,
        "SELECT ROUND(100.0*AVG(crosswind_kt <= ?), 2) FROM observations",
        (limit_kt,),
    )[0][0]


if __name__ == "__main__":
    n, audit = load_database()
    print(f"Raw rows: {audit['raw_rows']} | dropped (missing): "
          f"{audit['dropped_missing']} | valid: {n}")
    print(f"Calm: {audit['calm']} | gust reported: {audit['gust_reported']} | "
          f"duplicate timestamps: {audit['duplicate_timestamps']}")
    for limit in (10, 13, 20):
        print(f"Runway 15/33 usability (crosswind <= {limit} kt): "
              f"{usability(BASE / 'weather.db', limit)}%")
