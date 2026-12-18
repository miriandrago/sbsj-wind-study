# Wind regime and runway usability at São José dos Campos Airport (SBSJ), 2020–2024

**Author:** Mirian Drago — meteorologist (UFPA), master's student in
Aeronautical Infrastructure Engineering at ITA, Brazil.
**Data:** real METAR wind observations (routine hourly reports plus SPECI specials), 2020–2024 (see §2).
**Code:** Python (standard library only) + SQLite; all numbers below are
reproducible from the raw file in this repository (§7).

---

## 1. Research question

São José dos Campos Airport (SBSJ) operates a single runway, 15/33
(heading ≈ 150°/330°). This study asks three operational questions using
five years of real observations:

1. What is the wind regime at SBSJ — prevailing directions, speeds,
   seasonality and diurnal cycle?
2. How often does the crosswind component on runway 15/33 stay within
   common limits (10, 13 and 20 kt), and how does that compare with the
   95% usability reference used in aerodrome planning (ICAO Annex 14
   recommends a usability factor of not less than 95% for the runway
   system)?
3. When do the strongest wind events occur, and do they threaten the
   crosswind limits?

## 2. Data and coverage audit

### 2.1 Source

METAR wind reports — routine hourly reports plus SPECI special reports issued between them when conditions change significantly — (direction in degrees, sustained speed and gust
in knots) for station SBSJ, 1 Jan 2020 – 31 Dec 2024, retrieved from the
Iowa Environmental Mesonet (IEM) ASOS/METAR archive maintained by Iowa
State University, which redistributes public aviation weather reports.
The raw file is preserved unchanged at
`data/sbsj_metar_wind_2020_2024.csv` (36,476 rows). Retrieval details and
attribution are in `data/README.md`. No synthetic data is used anywhere
in this study.

### 2.2 Cleaning

- Rows with missing direction or speed (coded `M` in the archive):
  **3,370 dropped (9.2%)**, leaving **33,106 valid observations**.
- Calm reports (0 kt, direction coded 0): **1,519 (4.59%)**. They are
  kept for speed and usability statistics; their direction is stored as
  NULL so they cannot distort the direction distribution.
- Gusts are reported in only **226 observations (0.68%)**. METAR reports
  a gust only when it exceeds the sustained wind by a threshold, so a
  missing gust means "no significant gust", not zero.
- No exact duplicate timestamps were found. However, **2,351 valid
  observations (7.1%) fall outside the top of the hour**: these are SPECI
  special reports, issued precisely when weather deteriorates. They are
  kept, because they capture operationally important moments, but they
  mean storm episodes are weighted more heavily than calm periods in any
  per-observation count. Section 4.8 therefore also counts independent
  episodes.

### 2.3 Coverage — read this before trusting any average

Coverage is **not uniform**, and the gaps are informative:

| Year | Valid obs. | Hours in year | Obs./hours | Dropped (missing) |
|---|---|---|---|---|
| 2020 | 7,373 | 8,784 | 83.9% | 30 |
| 2021 | 6,549 | 8,760 | 74.8% | 645 |
| 2022 | 6,251 | 8,760 | 71.4% | 705 |
| 2023 | 6,158 | 8,760 | 70.3% | 879 |
| 2024 | 6,775 | 8,784 | 77.1% | 1,111 |
| **Total** | **33,106** | **43,848** | **75.5%** | **3,370** |

Two distinct gap mechanisms appear:

1. **No report at all** in the archive for many night hours. Between
   02:00 and 08:00 UTC (23:00–05:00 local) there are only ~190–790
   observations per hour-of-day over five years, versus ~1,700–1,870 for
   daytime hours. SBSJ does not operate around the clock, so METARs are
   scarce overnight. Any "daily mean" is therefore biased toward
   operating hours — which, for runway usability, is arguably the
   relevant population, but it must be stated.
2. **Reports present but wind missing** (`M`), growing over time: only
   30 in 2020 but 1,111 in 2024, concentrated in morning hours
   (09:00–17:00 UTC). This is a data-quality degradation in the archive
   feed, not a meteorological signal. The thinnest month is Feb 2022
   with 455 valid observations.

Because of (1), all statistics below describe **reported, mostly
operating-hour conditions**, not a complete climatology. Because of (2),
year-by-year comparisons carry extra uncertainty in 2023–2024.

A note on the coverage metric: the table divides observations by hours,
which overstates true hour coverage because SPECI reports add extra
observations inside already-covered hours. Counting distinct hour slots
with at least one valid report gives **31,214 of 43,848 hours (71.2%)**
actually covered, versus the 75.5% observation ratio.

## 3. Methods

- **Direction distribution:** 16 compass sectors of 22.5°, calms excluded
  (31,587 observations).
- **Crosswind:** for sustained speed *V* and direction *θ*,
  crosswind = |*V* · sin(θ − 150°)|, the component perpendicular to
  runway 15/33. The same value applies to both runway directions.
- **Usability:** share of valid observations with crosswind at or below a
  limit. Sensitivity is reported for 10 kt (light aircraft / training),
  13 kt (a common planning value for smaller aerodromes in the ICAO
  usability table) and 20 kt (larger aircraft). The ICAO Annex 14
  reference is ≥ 95% usability.
- **Percentiles:** nearest-rank on sustained speed.
- **Storage/analysis:** cleaned observations are loaded into SQLite
  (`weather.db`, generated, not committed as source); every table below
  comes from the SQL in `queries.sql` or the equivalent functions in
  `analysis.py`.

## 4. Results

### 4.1 Overall wind regime

Mean sustained speed is **5.07 kt**, median **4 kt**, 75th percentile
7 kt, 90th 10 kt, 95th 12 kt, 99th 16 kt, maximum sustained **29 kt**.
Calms are 4.59% of observations. This is a light-wind regime: half of
all reports are at or below 4 kt.

### 4.2 Direction distribution

| Sector | Obs. | % | Mean speed (kt) |
|---|---|---|---|
| N | 1,956 | 6.19 | 3.82 |
| NNE | 1,955 | 6.19 | 3.93 |
| NE | 2,370 | 7.50 | 4.06 |
| ENE | 2,200 | 6.96 | 4.01 |
| E | 2,480 | 7.85 | 4.30 |
| ESE | 2,166 | 6.86 | 6.40 |
| SE | 3,335 | 10.56 | 8.04 |
| SSE | 2,977 | 9.42 | 6.74 |
| S | 3,741 | 11.84 | 5.05 |
| SSW | 1,964 | 6.22 | 5.26 |
| SW | 1,209 | 3.83 | 4.88 |
| WSW | 1,086 | 3.44 | 4.93 |
| W | 1,732 | 5.48 | 6.00 |
| WNW | 901 | 2.85 | 5.85 |
| NW | 717 | 2.27 | 4.61 |
| NNW | 798 | 2.53 | 4.10 |

The prevailing flow is from the **south through southeast** (S 11.84%,
SE 10.56%, SSE 9.42% — together 31.8% of non-calm reports), consistent
with the sea-breeze / Atlantic inflow regime of the Paraíba Valley.
Crucially, the SE sector is also the **strongest on average (8.04 kt)**,
followed by SSE (6.74 kt) and ESE (6.40 kt): the most frequent winds are
also the most energetic, and they blow roughly **along** the 150° runway
axis. The rarest sectors are NW (2.27%), NNW (2.53%) and WNW (2.85%).

![Wind rose](figures/wind_rose.png)

*Figure 1 — Wind rose by direction sector and speed class. The red line
is the runway 15/33 axis: the dominant S/SE flow runs close to parallel
to it, which is why crosswind usability is so high.*

### 4.3 Seasonality

| Month | Obs. | Mean speed (kt) | Max gust (kt) | Gust reports | Calm % | Usability ≤13 kt % | Exceedances |
|---|---|---|---|---|---|---|---|
| Jan | 2,853 | 4.98 | 37 | 28 | 4.28 | 99.68 | 9 |
| Feb | 2,692 | 5.03 | 43 | 14 | 3.94 | 99.55 | 12 |
| Mar | 2,876 | 4.79 | 51 | 20 | 3.93 | 99.83 | 5 |
| Apr | 2,709 | 4.81 | 32 | 9 | 4.36 | 99.89 | 3 |
| May | 2,804 | 4.31 | 33 | 10 | 6.95 | 99.75 | 7 |
| Jun | 2,683 | 3.60 | 30 | 5 | 9.50 | 99.96 | 1 |
| Jul | 2,742 | 4.13 | 37 | 12 | 8.21 | 99.82 | 5 |
| Aug | 2,727 | 5.07 | 40 | 25 | 5.21 | 99.52 | 13 |
| Sep | 2,651 | 5.56 | 42 | 14 | 3.58 | 99.66 | 9 |
| Oct | 2,847 | 6.24 | 45 | 33 | 1.69 | 99.44 | 16 |
| Nov | 2,711 | 6.24 | 50 | 19 | 1.77 | 99.52 | 13 |
| Dec | 2,811 | 6.02 | 45 | 37 | 1.85 | 99.32 | 19 |

There is a clear annual cycle: the calmest, weakest month is **June
(3.60 kt mean, 9.50% calms)**, and the windiest period is
**October–December (6.02–6.24 kt, calms below 1.9%)**, the austral
spring/early summer. Crosswind exceedances above 13 kt follow the same
cycle: December (19) and October (16) concentrate them; June has
exactly one in five years.

### 4.4 Diurnal cycle

Mean speed rises from **2.5–2.8 kt in the early morning (05:00–10:00
UTC, 02:00–07:00 local)** to a peak of **7.88 kt at 20:00 UTC (17:00
local)**, then decays through the evening (5.48 kt at 23:00 UTC).
Gust reports follow the same curve, peaking at 19:00 UTC (2.22% of
reports). This is the classic convective/sea-breeze afternoon maximum.
Caveat: overnight hours have far fewer reports (§2.3), so the night-time
values rest on a thinner, possibly non-representative sample.

![Mean wind speed by month and hour](figures/heatmap_hour_month.png)

*Figure 2 — Mean sustained speed by month and hour (UTC). The blank
block is the night reporting gap (§2.3); the hot corner is the
October–December late afternoon.*

### 4.5 Runway 15/33 usability

| Crosswind limit | Usability | Exceedances (of 33,106) |
|---|---|---|
| ≤ 10 kt | **98.89%** | 368 |
| ≤ 13 kt | **99.66%** | 112 |
| ≤ 20 kt | **99.97%** | 10 |

Runway 15/33 comfortably exceeds the ICAO 95% usability reference at
every limit tested — even at the strict 10 kt limit, usability is
98.89%. The runway orientation is well matched to the prevailing
SE–S flow (§4.2): the strongest common winds blow along the runway,
not across it. Only 112 observations in five years (0.34%) exceed
13 kt of crosswind, and only 10 exceed 20 kt.

### 4.6 Year-by-year comparison

| Year | Obs. | Mean speed (kt) | Max sustained | Max gust | Calms | Usability ≤13 kt % | Usability ≤10 kt % |
|---|---|---|---|---|---|---|---|
| 2020 | 7,373 | 4.65 | 22 | 27 | 432 | 99.91 | 99.43 |
| 2021 | 6,549 | 5.01 | 26 | 51 | 333 | 99.79 | 99.30 |
| 2022 | 6,251 | 5.28 | 23 | 42 | 316 | 99.62 | 98.62 |
| 2023 | 6,158 | 5.36 | 29 | 45 | 165 | 99.43 | 98.38 |
| 2024 | 6,775 | 5.11 | 29 | 50 | 273 | 99.53 | 98.61 |

Mean speed and exceedances are higher in 2022–2024 than in 2020, but
this must not be read as a climate trend: coverage fell over the same
period (§2.3), and if missing reports are disproportionately calm
morning hours, the remaining sample is biased windy. Five years is also
far too short for trend claims. The safe statement is that usability
stayed between 99.43% and 99.91% at 13 kt in every year.

### 4.7 Extreme events

Strongest reports in the five years (gust, then sustained):

| Timestamp (UTC) | Dir (°) | Sustained (kt) | Gust (kt) | Crosswind (kt) |
|---|---|---|---|---|
| 2021-03-09 22:00 | 240 | 25 | **51** | 25.0 |
| 2024-11-28 20:15 | 270 | 29 | 50 | 25.1 |
| 2024-11-28 20:20 | 240 | 25 | 50 | 25.0 |
| 2023-10-05 19:00 | 280 | 29 | 45 | 22.2 |
| 2023-12-22 20:00 | 070 | 25 | 45 | 24.6 |
| 2023-10-05 18:42 | 270 | 11 | 45 | 9.5 |
| 2024-02-04 18:16 | 100 | 20 | 43 | 15.3 |
| 2022-10-29 17:22 | 330 | 22 | 42 | 0.0 |
| 2024-11-28 20:07 | 290 | 17 | 42 | 10.9 |
| 2023-09-27 13:37 | 260 | 10 | 42 | 9.4 |

The pattern is operationally important: the most violent events come
from the **west/southwest quadrant (240°–290°)**, almost perpendicular
to the runway, in the **late afternoon (18:00–22:00 UTC)** and in
**spring/summer months** — the signature of convective outflows, not of
the prevailing regime. In other words, SBSJ's crosswind risk is not a
steady-state problem; it is an episodic, convective, late-afternoon
problem. Note also 2022-10-29: a 42 kt gust from 330° produced **zero**
crosswind because it blew straight down the runway axis.

### 4.8 Sensitivity: episodes and gust crosswind

Two checks on the exceedance counts, prompted by review:

**Independent episodes.** Because SPECI reports cluster inside storms,
per-observation exceedances overcount single events (the 28 Nov 2024
storm appears three times in the table above). Grouping exceedances
separated by more than 3 hours into episodes: the 368 observations
above 10 kt form **231 episodes** in five years; the 112 above 13 kt
form **81 episodes**; the 10 above 20 kt form **9 episodes**. The
conclusion is unchanged — limit-breaking crosswind is rare and episodic
— but episodes, not observations, are the honest unit for "how often
does this happen".

**Gust crosswind.** Usability above uses sustained wind. Among the 226
reports that include a gust, computing crosswind from the gust instead
gives 176 reports (78%) above 10 kt, 162 (72%) above 13 kt and 86 (38%)
above 20 kt, with a maximum gust crosswind of 51 kt. This does not
contradict the usability result: gust reports exist almost only during
convective events, so they are a selected sample of the worst moments,
not of operating time. It does quantify what a crew can face inside
those episodes.

## 5. Interpretation

1. **The runway is well oriented.** Prevailing and strongest common
   winds (SE–SSE) align with the 150° axis, giving 99.66% usability at
   13 kt — far above the 95% planning reference. Crosswind is not a
   structural constraint at SBSJ.
2. **Risk is episodic.** The handful of limit-breaking events are
   convective outflows from W/SW on spring/summer afternoons. Mitigation
   is therefore about nowcasting and temporary suspension criteria, not
   about infrastructure.
3. **Season and hour matter more than year.** October–December
   afternoons concentrate both mean wind and extremes; June mornings are
   the calmest operating window.
4. **Data quality is part of the finding.** Missing-wind reports grew
   from 30 (2020) to 1,111 (2024). Any operational use of this archive
   feed should monitor that degradation.

## 6. Limitations

- Distinct-hour coverage is 71.2% (75.5% observation ratio) and biased
  toward operating hours;
  overnight conditions are under-sampled (§2.3).
- Crosswind uses sustained wind only. Gust crosswind — operationally
  relevant — cannot be computed for the 99.3% of reports without a gust
  value, and METAR gust reporting is threshold-based.
- Direction is reported in 10° steps and speed in whole knots (METAR
  resolution); sector shares inherit that quantisation.
- Variable-direction (VRB) reports, if any, arrive through the archive
  as missing direction and are dropped with the other `M` rows; their
  count cannot be separated from true missing data in this feed.
- Five years describe recent operations, not a climatological normal;
  no trend conclusion is drawn.
- Usability here is a wind-only factor. A full aerodrome usability
  assessment also includes visibility, ceiling and runway surface
  conditions, which are outside this dataset.

## 7. Reproducibility

```bash
python3 analysis.py          # cleans raw CSV, builds weather.db, prints audit + usability
sqlite3 weather.db < queries.sql   # every table in this report
python3 -m pytest -q         # cleaning, geometry and integrity tests
python3 charts.py            # regenerates figures/ (needs matplotlib)
```

Python 3.10+ standard library only. The raw CSV is committed unchanged;
`weather.db` is a generated artifact. To refresh the data, re-download
from the IEM archive using the URL documented in `data/README.md` and
re-run.

## 8. Conclusion

Over 33,106 real METAR observations from 2020–2024, SBSJ shows a light,
SE–S-dominated wind regime (mean 5.07 kt) well aligned with runway
15/33, yielding 99.66% usability at a 13 kt crosswind limit and 98.89%
even at 10 kt — comfortably above the ICAO 95% reference in every year
and month. The residual risk is concentrated in rare convective
outflows from the west on spring/summer afternoons, exemplified by the
51 kt gust of 9 March 2021. The main caveat is data coverage: night
hours are scarce and missing-wind reports have grown since 2020, so the
results characterise reported operating-hour conditions rather than a
complete climatology.
