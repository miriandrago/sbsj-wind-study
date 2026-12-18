# Data provenance

`sbsj_metar_wind_2020_2024.csv` — hourly METAR wind observations for
São José dos Campos Airport (SBSJ), Brazil, 1 Jan 2020 to 31 Dec 2024.

- **Source:** Iowa Environmental Mesonet (IEM) ASOS/METAR archive,
  Iowa State University — a redistribution of public aviation weather
  reports. https://mesonet.agron.iastate.edu/request/download.phtml
- **Retrieval:** IEM `asos.py` request with `station=SBSJ`,
  `data=drct&data=sknt&data=gust`, `format=onlycomma`, UTC,
  report types 3 (routine METAR) and 4 (SPECI), missing coded `M`.
- **Columns:** `station`, `valid` (UTC timestamp), `drct` (wind direction,
  degrees), `sknt` (sustained speed, knots), `gust` (gust, knots;
  `M` = not reported).
- **Rows:** 36,476 raw; 33,106 valid after cleaning (see `../REPORT.md` §2).
- The file is committed exactly as retrieved; all cleaning happens in
  `../analysis.py` so the transformation is auditable.
