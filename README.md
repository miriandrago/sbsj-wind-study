# SBSJ Wind Study — five years of real METAR data (2020–2024)

Wind regime and runway usability analysis for São José dos Campos
Airport (SBSJ), Brazil, built end to end on real public data:
33,106 valid METAR wind observations (routine hourly reports plus SPECI specials), cleaned in Python, stored
in SQLite and analysed with SQL. No synthetic data.

![Wind rose](figures/wind_rose.png)

## Headline results

- **Prevailing wind:** south through southeast (S 11.84%, SE 10.56%,
  SSE 9.42% of non-calm reports); the SE sector is also the strongest
  on average (8.04 kt). Mean speed overall: 5.07 kt, median 4 kt.
- **Runway 15/33 usability** (crosswind within limit): **99.66%** at
  13 kt, 98.89% at 10 kt, 99.97% at 20 kt — comfortably above the
  ICAO 95% planning reference in every year and month.
- **Seasonality:** calmest in June (3.60 kt mean, 9.50% calms);
  windiest October–December (up to 6.24 kt), which also concentrates
  crosswind exceedances.
- **Diurnal cycle:** afternoon maximum of 7.88 kt at 20:00 UTC
  (17:00 local), versus 2.5–2.8 kt in the early morning.
- **Extremes are episodic:** the strongest event was a 51 kt gust from
  240° on 2021-03-09 — convective outflows from W/SW on spring/summer
  afternoons, almost perpendicular to the runway, are the real
  crosswind risk; the steady regime is not.
- **Data-quality finding:** distinct-hour coverage is 71.2% (75.5% observation ratio) (night reports
  are scarce) and missing-wind reports grew from 30 in 2020 to 1,111
  in 2024. The report audits this before drawing conclusions.

Full analysis, tables, methods and limitations: **[REPORT.md](REPORT.md)**.

## Repository layout

| Path | Contents |
|---|---|
| `data/sbsj_metar_wind_2020_2024.csv` | Raw METAR wind file, exactly as retrieved |
| `data/README.md` | Source, retrieval parameters, attribution |
| `analysis.py` | Cleaning rules, SQLite loading, crosswind/usability functions |
| `queries.sql` | SQL behind every table in the report |
| `test_analysis.py` | Geometry, cleaning and data-integrity tests |
| `REPORT.md` | Complete study: question, audit, methods, results, limits |

## Run it

```bash
python3 analysis.py                # builds weather.db, prints audit + usability
sqlite3 weather.db < queries.sql   # reproduce the report tables
python3 -m pytest -q               # tests
```

Python 3.10+ standard library only; no external dependencies.

## About

Mirian Drago — meteorologist (UFPA), master's student in Aeronautical
Infrastructure Engineering at ITA. Weather data, statistical modelling,
aviation safety and applied AI. Python, R, SQL.
