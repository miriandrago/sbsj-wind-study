"""Generate the report charts from the raw METAR file.

Requires matplotlib (the analysis itself is standard-library only).
Outputs PNGs into figures/:
  - wind_rose.png        direction frequency by 16 sectors, stacked by speed class
  - heatmap_hour_month.png  mean sustained speed by month and hour (UTC)
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "sbsj_metar_wind_2020_2024.csv"
FIGURES = ROOT / "figures"

SECTORS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
SPEED_CLASSES = [(0, 5, "#9ecae1"), (5, 10, "#4292c6"),
                 (10, 15, "#08519c"), (15, 999, "#08306b")]


def load() -> list[tuple[datetime, float, float]]:
    rows = []
    with open(DATA, newline="") as fh:
        for raw in csv.DictReader(fh):
            try:
                direction = float(raw["drct"])
                speed = float(raw["sknt"])
            except (ValueError, TypeError):
                continue
            rows.append((datetime.strptime(raw["valid"], "%Y-%m-%d %H:%M"),
                         direction, speed))
    return rows


def wind_rose(rows) -> None:
    non_calm = [(d, s) for _, d, s in rows if s > 0]
    total = len(non_calm)
    counts = np.zeros((len(SPEED_CLASSES), 16))
    for direction, speed in non_calm:
        sector = int(((direction + 11.25) % 360) // 22.5)
        for i, (lo, hi, _) in enumerate(SPEED_CLASSES):
            if lo < speed <= hi or (i == 0 and speed <= hi):
                counts[i, sector] += 1
                break
    pct = 100 * counts / total
    theta = np.deg2rad(np.arange(16) * 22.5)
    width = np.deg2rad(20)

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw={"polar": True})
    bottom = np.zeros(16)
    for i, (lo, hi, color) in enumerate(SPEED_CLASSES):
        label = f"{lo}–{hi} kt" if hi < 999 else f">{lo} kt"
        ax.bar(theta, pct[i], width=width, bottom=bottom, color=color,
               edgecolor="white", linewidth=0.5, label=label)
        bottom += pct[i]
    # Runway 15/33 axis (150°/330°)
    for heading in (150, 330):
        ax.plot([np.deg2rad(heading)] * 2, [0, bottom.max() * 1.08],
                color="#d7301f", linewidth=2)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_xticks(theta)
    ax.set_xticklabels(SECTORS)
    ax.set_title("SBSJ wind rose, 2020–2024\n"
                 f"({total:,} non-calm reports; red line = runway 15/33 axis)",
                 pad=24)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.12, -0.08), title="Sustained speed")
    fig.tight_layout()
    fig.savefig(FIGURES / "wind_rose.png", dpi=160)
    plt.close(fig)


def heatmap(rows) -> None:
    sums: dict[tuple[int, int], float] = defaultdict(float)
    ns: dict[tuple[int, int], int] = defaultdict(int)
    for ts, _, speed in rows:
        sums[(ts.month, ts.hour)] += speed
        ns[(ts.month, ts.hour)] += 1
    grid = np.full((12, 24), np.nan)
    for (month, hour), total in sums.items():
        if ns[(month, hour)] >= 20:  # hide cells built on very few reports
            grid[month - 1, hour] = total / ns[(month, hour)]

    fig, ax = plt.subplots(figsize=(10, 5.2))
    img = ax.imshow(grid, aspect="auto", cmap="YlOrRd", vmin=2, vmax=9)
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)])
    ax.set_yticks(range(12))
    ax.set_yticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_xlabel("Hour (UTC) — local time is UTC−3")
    ax.set_title("SBSJ mean sustained wind speed (kt) by month and hour, 2020–2024\n"
                 "(cells with fewer than 20 reports in five years are blank: night gap)")
    fig.colorbar(img, ax=ax, label="Mean speed (kt)")
    fig.tight_layout()
    fig.savefig(FIGURES / "heatmap_hour_month.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    FIGURES.mkdir(exist_ok=True)
    data = load()
    wind_rose(data)
    heatmap(data)
    print(f"Wrote figures from {len(data):,} valid observations")
