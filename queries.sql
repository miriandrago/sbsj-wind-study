-- SBSJ wind study 2020-2024: analysis queries (SQLite)
-- Table `observations` is built by analysis.py from the raw METAR file.

-- 1. Coverage audit: valid observations by year and month
SELECT year, month, COUNT(*) AS valid_observations
FROM observations
GROUP BY year, month
ORDER BY year, month;

-- 2. Year-by-year summary
SELECT year,
       COUNT(*)                              AS observations,
       ROUND(AVG(wind_speed_kt), 2)          AS mean_speed_kt,
       MAX(wind_speed_kt)                    AS max_speed_kt,
       MAX(gust_kt)                          AS max_gust_kt,
       SUM(wind_speed_kt = 0)                AS calm_obs,
       ROUND(100.0 * AVG(crosswind_kt <= 13), 2) AS usability_13kt_pct
FROM observations
GROUP BY year
ORDER BY year;

-- 3. Wind direction distribution, 16 sectors (calms excluded)
SELECT sector,
       COUNT(*) AS observations,
       ROUND(100.0 * COUNT(*) /
             (SELECT COUNT(*) FROM observations WHERE sector IS NOT NULL), 2) AS pct,
       ROUND(AVG(wind_speed_kt), 2) AS mean_speed_kt
FROM observations
WHERE sector IS NOT NULL
GROUP BY sector
ORDER BY sector;

-- 4. Monthly seasonality (all years pooled)
SELECT month,
       COUNT(*)                     AS observations,
       ROUND(AVG(wind_speed_kt), 2) AS mean_speed_kt,
       MAX(gust_kt)                 AS max_gust_kt,
       SUM(gust_kt IS NOT NULL)     AS gust_reports,
       ROUND(100.0 * AVG(wind_speed_kt = 0), 2) AS calm_pct
FROM observations
GROUP BY month
ORDER BY month;

-- 5. Diurnal cycle by UTC hour (local time = UTC-3)
SELECT hour_utc,
       COUNT(*)                     AS observations,
       ROUND(AVG(wind_speed_kt), 2) AS mean_speed_kt,
       ROUND(100.0 * AVG(gust_kt IS NOT NULL), 2) AS gust_report_pct
FROM observations
GROUP BY hour_utc
ORDER BY hour_utc;

-- 6. Runway 15/33 usability sensitivity to crosswind limit
SELECT 10 AS limit_kt, ROUND(100.0 * AVG(crosswind_kt <= 10), 2) AS usability_pct
FROM observations
UNION ALL
SELECT 13, ROUND(100.0 * AVG(crosswind_kt <= 13), 2) FROM observations
UNION ALL
SELECT 20, ROUND(100.0 * AVG(crosswind_kt <= 20), 2) FROM observations;

-- 7. Usability by month at 13 kt (worst months for crosswind)
SELECT month,
       SUM(crosswind_kt > 13) AS exceedance_obs,
       ROUND(100.0 * AVG(crosswind_kt <= 13), 2) AS usability_pct
FROM observations
GROUP BY month
ORDER BY usability_pct;

-- 8. Strongest wind events 2020-2024
SELECT timestamp, wind_dir_deg, wind_speed_kt, gust_kt, crosswind_kt
FROM observations
ORDER BY COALESCE(gust_kt, wind_speed_kt) DESC, wind_speed_kt DESC
LIMIT 15;

-- 9. Speed distribution percentiles (nearest-rank via ordered offset)
SELECT wind_speed_kt AS p50_kt FROM observations
ORDER BY wind_speed_kt LIMIT 1 OFFSET (SELECT COUNT(*) * 50 / 100 FROM observations);
SELECT wind_speed_kt AS p90_kt FROM observations
ORDER BY wind_speed_kt LIMIT 1 OFFSET (SELECT COUNT(*) * 90 / 100 FROM observations);
SELECT wind_speed_kt AS p99_kt FROM observations
ORDER BY wind_speed_kt LIMIT 1 OFFSET (SELECT COUNT(*) * 99 / 100 FROM observations);
