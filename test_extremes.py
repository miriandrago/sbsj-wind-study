import numpy as np
import pandas as pd
from scipy.stats import genpareto

from extremes import (annual_maxima, decluster, fit_gpd, load_peaks,
                      return_level)


def _frame(times, peaks):
    return pd.DataFrame({"t": pd.to_datetime(times), "peak": peaks})


def test_decluster_keeps_one_max_per_storm():
    d = _frame(["2024-01-01 18:00", "2024-01-01 18:10", "2024-01-01 19:00",
                "2024-01-05 18:00"], [30, 41, 35, 33])
    ev = decluster(d, 28)
    assert list(ev["peak"]) == [41, 33]


def test_decluster_ignores_below_threshold():
    d = _frame(["2024-01-01 12:00", "2024-02-01 12:00"], [10, 12])
    assert decluster(d, 28).empty


def test_return_level_gumbel_limit_matches_closed_form():
    u, sigma, rate, T = 27.5, 5.0, 10.0, 10.0
    assert abs(return_level(u, 0.0, sigma, rate, T) - (u + sigma * np.log(rate * T))) < 1e-9


def test_return_level_increases_with_period():
    levels = [return_level(27.5, -0.1, 5.0, 10.0, T) for T in (1, 2, 5, 10, 25)]
    assert levels == sorted(levels)


def test_fit_gpd_recovers_parameters():
    x = genpareto.rvs(c=0.1, scale=5.0, size=5000, random_state=1)
    xi, sigma = fit_gpd(x)
    assert abs(xi - 0.1) < 0.05 and abs(sigma - 5.0) < 0.5


def test_real_data_properties():
    d = load_peaks()
    assert len(d) == 33106
    assert (d["peak"] >= d["sknt"]).all()
    am = annual_maxima(d)
    assert am[2021] == 51 and am[2020] == 27
    gusts = d.groupby(d["t"].dt.year)["gust"].apply(lambda s: s.notna().sum())
    assert gusts[2020] < 10 < gusts[2023]  # documented 2020 gust-reporting gap
