"""SBSJ extreme winds: peaks-over-threshold analysis and return periods.

Question: how often should São José dos Campos Airport expect a peak wind
(sustained or gust, in knots) above a given level, and how uncertain is
that estimate with only five years of METAR data?

Method (see REPORT_EXTREMES.md)
-------------------------------
1. Peak wind per report = max(sustained, gust). A missing gust means "no
   significant gust" in METAR, so peak = sustained in that case.
2. Decluster: reports separated by less than GAP_HOURS belong to the same
   storm; keep only the cluster maximum. This removes SPECI clustering.
3. Peaks-over-threshold: fit a Generalized Pareto Distribution (GPD) to
   cluster maxima above a threshold u, with a Poisson event rate.
4. Return level for T years: x_T = u + sigma/xi * ((rate*T)**xi - 1).
5. Uncertainty: bootstrap over events (non-parametric), with the number of
   events per bootstrap sample drawn from a Poisson distribution.
6. Empirical crosswind exceedance rates (no extrapolation) for runway 15/33.

Standard scientific stack only: numpy, pandas, scipy, matplotlib.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import genpareto

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "sbsj_metar_wind_2020_2024.csv"
RUNWAY_HEADING_DEG = 150.0
GAP_HOURS = 24
YEARS = 5.0  # 2020-01-01 .. 2024-12-31
RETURN_PERIODS = (1, 2, 5, 10, 25)
SEED = 20260218


def load_peaks(path: Path = DATA_FILE) -> pd.DataFrame:
    """Valid reports with peak wind and gust-aware crosswind (knots)."""
    d = pd.read_csv(path, na_values=["M"])
    d["t"] = pd.to_datetime(d["valid"])
    d = d.dropna(subset=["drct", "sknt"]).copy()
    d["peak"] = d[["sknt", "gust"]].max(axis=1)
    # Gust direction is not reported: assume it equals the sustained direction.
    d["xwind_peak"] = (d["peak"] * np.sin(np.radians(d["drct"] - RUNWAY_HEADING_DEG))).abs()
    return d.sort_values("t").reset_index(drop=True)


def decluster(d: pd.DataFrame, threshold: float, col: str = "peak",
              gap_hours: float = GAP_HOURS) -> pd.DataFrame:
    """One row per storm cluster: the report with the largest `col`."""
    ex = d[d[col] >= threshold].sort_values("t")
    if ex.empty:
        return ex
    cluster = (ex["t"].diff() > pd.Timedelta(hours=gap_hours)).cumsum()
    idx = ex.groupby(cluster)[col].idxmax()
    return ex.loc[idx].sort_values("t")


def fit_gpd(excess: np.ndarray) -> tuple[float, float]:
    """Return (xi, sigma) for exceedances over the threshold (loc fixed at 0)."""
    xi, _, sigma = genpareto.fit(excess, floc=0)
    return float(xi), float(sigma)


def return_level(u: float, xi: float, sigma: float, rate: float, T: float) -> float:
    m = rate * T
    if abs(xi) < 1e-6:
        return u + sigma * np.log(m)
    return u + sigma / xi * (m ** xi - 1)


def bootstrap_return_levels(excess: np.ndarray, u: float, years: float,
                            periods=RETURN_PERIODS, n_boot: int = 2000,
                            seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    n = len(excess)
    rate = n / years
    out = {T: [] for T in periods}
    xis = []
    for _ in range(n_boot):
        k = max(int(rng.poisson(n)), 10)
        sample = rng.choice(excess, size=k, replace=True)
        try:
            xi, sigma = fit_gpd(sample)
        except Exception:
            continue
        if not np.isfinite(xi) or xi >= 1.0 or sigma <= 0:
            continue  # degenerate fit (infinite mean); counted via n_ok
        xis.append(xi)
        for T in periods:
            out[T].append(return_level(u, xi, sigma, k / years, T))
    res = {T: tuple(np.percentile(v, [2.5, 97.5])) for T, v in out.items()}
    return {"ci": res, "xi_ci": tuple(np.percentile(xis, [2.5, 97.5])), "n_ok": len(xis)}


def analyse(d: pd.DataFrame, threshold: float, years: float = YEARS,
            n_boot: int = 2000) -> dict:
    """POT/GPD analysis. METAR winds are whole knots, so a report of `u` kt
    stands for the interval [u-0.5, u+0.5): exceedances are measured from
    u-0.5 to avoid a spike of exact zeros that breaks the GPD fit."""
    ev = decluster(d, threshold)
    u_eff = threshold - 0.5
    excess = (ev["peak"] - u_eff).to_numpy()
    xi, sigma = fit_gpd(excess)
    rate = len(ev) / years
    levels = {T: return_level(u_eff, xi, sigma, rate, T) for T in RETURN_PERIODS}
    boot = bootstrap_return_levels(excess, u_eff, years, n_boot=n_boot)
    return {"threshold": threshold, "events": len(ev), "rate_per_year": rate,
            "xi": xi, "sigma": sigma, "levels": levels, **boot, "excess": excess}


def crosswind_event_table(d: pd.DataFrame, years: float, limits=(15, 20, 25)) -> list[dict]:
    """Empirical (no extrapolation) rate of storm clusters above each limit."""
    rows = []
    for lim in limits:
        ev = decluster(d, lim, col="xwind_peak")
        rows.append({"limit_kt": lim, "storm_days": len(ev),
                     "per_year": round(len(ev) / years, 1)})
    return rows


def annual_maxima(d: pd.DataFrame) -> dict:
    return d.groupby(d["t"].dt.year)["peak"].max().to_dict()


# Primary analysis: threshold 28 kt, 2021-2024 (gust reporting in 2020 is too
# sparse for a stationary event rate; see REPORT_EXTREMES.md section 2).
PRIMARY_U = 28
PRIMARY_FROM_YEAR = 2021


def make_figures(d: pd.DataFrame, outdir: Path = BASE / "figures") -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outdir.mkdir(exist_ok=True)
    sub = d[d["t"].dt.year >= PRIMARY_FROM_YEAR]
    yrs = 2024 - PRIMARY_FROM_YEAR + 1
    r = analyse(sub, PRIMARY_U, years=yrs, n_boot=2000)

    # 1. Return level plot
    Ts = np.logspace(0, np.log10(50), 60)
    u_eff = PRIMARY_U - 0.5
    lv = [return_level(u_eff, r["xi"], r["sigma"], r["rate_per_year"], T) for T in Ts]
    boot = bootstrap_return_levels(r["excess"], u_eff, yrs, periods=tuple(np.round(Ts, 3)),
                                   n_boot=1000)
    lo = [boot["ci"][round(T, 3)][0] for T in Ts]
    hi = [boot["ci"][round(T, 3)][1] for T in Ts]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.fill_between(Ts, lo, hi, alpha=0.25, label="95% bootstrap interval")
    ax.plot(Ts, lv, lw=2, label="GPD fit (threshold 28 kt)")
    ev = decluster(sub, PRIMARY_U).sort_values("peak", ascending=False)
    n = len(ev)
    emp_T = (yrs / np.arange(1, n + 1))
    ax.scatter(emp_T, ev["peak"].to_numpy(), s=14, color="k", zorder=3,
               label="observed storm maxima")
    ax.set_xscale("log")
    ax.set_xlabel("Return period (years)")
    ax.set_ylabel("Peak wind (kt)")
    ax.set_title("SBSJ peak wind return levels, 2021-2024")
    ax.axvline(yrs, ls=":", color="gray")
    ax.text(yrs * 1.05, ax.get_ylim()[0] + 1, "record length", fontsize=8, color="gray")
    ax.legend(); ax.grid(alpha=0.3, which="both")
    fig.tight_layout(); fig.savefig(outdir / "return_levels.png", dpi=150); plt.close(fig)

    # 2. Threshold stability of xi
    us = np.arange(22, 36, 1)
    xs, los, his, ns = [], [], [], []
    for u in us:
        rr = analyse(sub, int(u), years=yrs, n_boot=300)
        xs.append(rr["xi"]); los.append(rr["xi_ci"][0]); his.append(rr["xi_ci"][1]); ns.append(rr["events"])
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.errorbar(us, xs, yerr=[np.array(xs) - np.array(los), np.array(his) - np.array(xs)],
                fmt="o", capsize=3)
    ax.axhline(0, color="gray", ls=":")
    ax.set_xlabel("Threshold (kt)"); ax.set_ylabel("GPD shape xi")
    ax.set_title("Threshold stability of the shape parameter")
    ax.grid(alpha=0.3); fig.tight_layout()
    fig.savefig(outdir / "threshold_stability.png", dpi=150); plt.close(fig)

    # 3. Data-quality: gust reports and storm counts per year
    fig, ax = plt.subplots(figsize=(7, 4))
    g = d.groupby(d["t"].dt.year)["gust"].apply(lambda s: s.notna().sum())
    ax.bar(g.index, g.values)
    ax.set_xlabel("Year"); ax.set_ylabel("Reports with a gust value")
    ax.set_title("Gust reporting in the archive (2020 is nearly empty)")
    fig.tight_layout(); fig.savefig(outdir / "gust_reports_by_year.png", dpi=150); plt.close(fig)


def main() -> None:
    d = load_peaks()
    print(f"valid reports: {len(d)}")
    print("annual maxima (kt):", annual_maxima(d))
    print("reports with a gust, by year:",
          d.groupby(d['t'].dt.year)['gust'].apply(lambda s: int(s.notna().sum())).to_dict())

    out = {}
    for label, sub, yrs in (("2020-2024", d, 5.0),
                            ("2021-2024", d[d["t"].dt.year >= PRIMARY_FROM_YEAR], 4.0)):
        print(f"\n===== window {label} =====")
        out[label] = {}
        for u in (25, 28, 30):
            r = analyse(sub, u, years=yrs, n_boot=1000)
            print(f"u={u}: events={r['events']} rate={r['rate_per_year']:.1f}/yr "
                  f"xi={r['xi']:.3f} (95% {r['xi_ci'][0]:.2f}..{r['xi_ci'][1]:.2f})")
            for T in RETURN_PERIODS:
                lo, hi = r["ci"][T]
                print(f"   T={T:>2} yr: {r['levels'][T]:5.1f} kt  [{lo:5.1f}, {hi:5.1f}]")
            out[label][str(u)] = {
                "events": r["events"], "rate_per_year": r["rate_per_year"],
                "xi": r["xi"], "xi_ci": list(map(float, r["xi_ci"])), "sigma": r["sigma"],
                "levels": {str(T): float(v) for T, v in r["levels"].items()},
                "ci": {str(T): [float(x) for x in v] for T, v in r["ci"].items()}}

    sub = d[d["t"].dt.year >= PRIMARY_FROM_YEAR]
    print("\n-- empirical gust-aware crosswind storm days, runway 15/33 (2021-2024) --")
    tab = crosswind_event_table(sub, years=4.0)
    for row in tab:
        print(row)
    out["crosswind_storm_days_2021_2024"] = tab
    (BASE / "extremes_results.json").write_text(json.dumps(out, indent=2))
    make_figures(d)
    print("\nfigures written to figures/")


if __name__ == "__main__":
    main()
