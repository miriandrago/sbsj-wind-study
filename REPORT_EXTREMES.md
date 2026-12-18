# Extreme winds and return periods at SBSJ, 2021–2024

**Author:** Mirian Drago · **Companion to:** [REPORT.md](REPORT.md) (wind regime and runway usability)
**Code:** `extremes.py` (numpy, pandas, scipy, matplotlib) · **Tests:** `test_extremes.py`

## 1. Question

The first study showed that São José dos Campos Airport (SBSJ) has a light,
well-aligned wind regime, and that the real risk is rare convective gusts.
This study asks the follow-up question that risk and insurance work cares
about: **how strong a peak wind should be expected once every 1, 5, 10 years,
and how uncertain is that estimate with so few years of data?**

## 2. Data and a problem found on the way

Same raw METAR file as the first study (33,106 valid reports). Peak wind per
report is `max(sustained, gust)`; a missing gust means "no significant gust",
so peak equals sustained in that case.

**Gust reporting is not stable over the archive.**

| Year | Reports with a gust value | Annual maximum peak (kt) |
|---|---|---|
| 2020 | 5 | 27 |
| 2021 | 27 | 51 |
| 2022 | 58 | 42 |
| 2023 | 76 | 45 |
| 2024 | 60 | 50 |

![Gust reports by year](figures/gust_reports_by_year.png)

2020 has almost no gust values, so its low maximum (27 kt) reflects how winds
were reported, not a calm year. Counting storms above 28 kt, 2020 has zero.
A peaks-over-threshold model needs a roughly stationary event rate, so the
**primary analysis uses 2021–2024 (4 years)**. The 2020–2024 fit is kept as a
sensitivity check (§4.2). I could not determine from the data alone whether
the change comes from reporting practice, instrumentation or the archive feed.

No duplicate timestamps exist, but SPECI reports arrive minutes apart during
the same storm (for example three reports within 13 minutes on 2024-11-28),
so reports cannot be treated as independent.

## 3. Method

1. **Declustering.** Reports less than 24 h apart are one storm; only the
   cluster maximum is kept.
2. **Peaks over threshold.** Cluster maxima above a threshold *u* are fitted
   with a Generalized Pareto Distribution (shape ξ, scale σ) and a Poisson
   event rate. METAR winds are whole knots, so exceedances are measured from
   *u* − 0.5; without this correction the fit collapses on exact zeros.
3. **Return level** for *T* years: *x_T = u + σ/ξ · ((λT)^ξ − 1)*, with λ the
   event rate per year.
4. **Uncertainty.** 2,000-sample bootstrap over storm events, with the number
   of events drawn from a Poisson distribution; 95% percentile intervals.
5. **Crosswind.** For runway 15/33, empirical counts only (no extrapolation) of
   storm days with a gust-aware crosswind above a limit, assuming the gust
   has the direction of the sustained wind (METAR does not give gust direction).

## 4. Results

### 4.1 Primary fit: threshold 28 kt, 2021–2024

51 storm clusters (12.8 per year). Shape ξ = −0.10 (95% interval −0.47 to
0.23), so the tail is statistically indistinguishable from exponential.

| Return period | Peak wind (kt) | 95% interval (kt) |
|---|---|---|
| 1 year | 42.9 | 38.8 – 46.1 |
| 2 years | 46.4 | 41.4 – 50.5 |
| 5 years | 50.7 | 43.8 – 59.0 |
| 10 years | 53.7 | 45.1 – 67.4 |
| 25 years | 57.3 | 46.1 – 81.1 |

The observed maximum (51 kt on 2021-03-09) sits close to the fitted
5-year level, which is what one expects from a 4-year record.

![Return levels](figures/return_levels.png)

### 4.2 Sensitivity to threshold and window

Return levels (kt), point estimate:

| Window | Threshold | Storms | 1 yr | 5 yr | 10 yr |
|---|---|---|---|---|---|
| 2021–2024 | 25 kt | 78 | 42.9 | 51.3 | 54.6 |
| 2021–2024 | **28 kt** | 51 | 42.9 | 50.7 | 53.7 |
| 2021–2024 | 30 kt | 36 | 43.3 | 49.7 | 51.8 |
| 2020–2024 | 25 kt | 81 | 41.6 | 50.5 | 54.2 |
| 2020–2024 | 28 kt | 51 | 41.7 | 49.7 | 52.7 |
| 2020–2024 | 30 kt | 36 | 42.2 | 49.0 | 51.2 |

Up to 5 years the estimates agree within about 2 kt across every choice. At
10 years and beyond they depend more on the threshold, and the intervals
grow quickly (25-year upper bound above 80 kt). The shape parameter is
stable in sign across thresholds.

![Threshold stability](figures/threshold_stability.png)

### 4.3 What this means for runway 15/33

Empirical count of storm days (2021–2024) with a gust-aware crosswind
component at or above a limit:

| Crosswind limit | Storm days per year |
|---|---|
| ≥ 15 kt | 23.8 |
| ≥ 20 kt | 14.2 |
| ≥ 25 kt | 7.5 |

This looks very different from the first study's usability of 99.97% at 20 kt,
and both are correct because they measure different things. Usability counts
**the share of reports** (almost all calm or aligned). Here the unit is **storm
days with at least one reported gust** above the limit. Using sustained wind
only, 20 kt of crosswind occurred on 10 days in five years; including gusts,
about 14 days per year. The operational risk is infrequent in hours but
regular in days, concentrated in afternoon convective outflows from W/SW.
Because gust reporting increased after 2020, these counts may partly reflect
more complete reporting.

## 5. Limitations

- **Four years is short.** Return periods beyond about 10 years are
  extrapolation; the intervals say so. This study is not a design value
  and must not be used for structural or certification decisions.
- **Non-stationary reporting.** Gust values went from 5 (2020) to 76 (2023).
  Rates and levels from 2021 onward may still be affected, and a climate trend
  cannot be separated from reporting changes.
- **Coverage gaps.** 75.5% of hours have a valid report, night reports are
  scarce, and missing-wind reports grew to 1,111 in 2024 (see REPORT.md §2.3).
  Convective gusts peak in the afternoon, which is better covered, but events
  hidden in missing reports would be underestimated.
- **Reported gusts are not true instantaneous peaks**, and whole-knot
  rounding limits resolution (handled with the 0.5 kt correction).
- **Gust direction is assumed** equal to the sustained direction in the
  crosswind counts.
- **Declustering gap** of 24 h is a choice; the results were not re-tested
  with other gaps.
- A longer record (more years from the same archive, or a reanalysis used
  only to check the tail shape) is the natural next step.

## 6. Reproduce

```bash
python3 extremes.py          # prints all tables, writes extremes_results.json and figures/
python3 -m pytest -q         # 12 tests (cleaning, geometry, declustering, GPD fit)
```

## 7. Conclusion

At SBSJ, a peak wind near 43 kt is expected about once a year, around 51 kt
about once every five years, and about 54 kt once in ten, with the 10-year
interval already spanning 45 to 67 kt. The tail looks exponential rather
than heavy. The estimates are robust to the choice of threshold up to five
years and fragile beyond, and the archive's changing gust reporting is as
important a finding as the numbers themselves.
