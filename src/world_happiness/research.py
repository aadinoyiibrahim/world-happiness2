"""Descriptive comparisons with one observation per surveyed country and wave."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import WORLD
from .config import TARGET


def window(
    df: pd.DataFrame, scope: str, start: int, end: int, balanced: bool = False
) -> pd.DataFrame:
    years = df.loc[df.year.between(start, end), "year"].unique()
    d = df[df.year.isin(years)]
    if scope != WORLD:
        d = d[d.continent == scope]
    if balanced:
        d = d[d.groupby("iso3").year.transform("nunique") == len(years)]
    return d.sort_values(["year", "rank"])


def spread(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby("year")[TARGET]
    out = g.agg(["count", "mean", "median"])
    out["SD"] = g.std(ddof=0)
    out["P90 − P10"] = g.quantile(0.9) - g.quantile(0.1)
    return out


def stability(d: pd.DataFrame, n: int) -> pd.DataFrame:
    ranks = d.groupby("year")[TARGET].rank(method="min", ascending=False)
    bottom = d.groupby("year")[TARGET].rank(method="min")
    return (
        d.assign(high=ranks <= n, low=bottom <= n)
        .groupby("country")
        .agg(
            waves=("year", "size"),
            mean=(TARGET, "mean"),
            volatility=(TARGET, "std"),
            happiest=("high", "sum"),
            least_happy=("low", "sum"),
            best_world_rank=("rank", "min"),
            worst_world_rank=("rank", "max"),
        )
        .sort_values(["happiest", "mean"], ascending=False)
    )


def lorenz(scores: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    values = np.sort(scores.dropna().to_numpy())
    if not len(values) or values.sum() <= 0:
        raise ValueError("A positive total score is required")
    return np.linspace(0, 1, len(values) + 1), np.r_[0, values.cumsum() / values.sum()]


def endpoints(d: pd.DataFrame, start: int, end: int) -> pd.DataFrame:
    scores = d.pivot(index="iso3", columns="year", values=TARGET)
    pair = scores.reindex(columns=[start, end]).dropna().copy()
    names = d[d.year == end].set_index("iso3").country
    pair.index = pair.index.map(names).rename("country")
    pair.columns = ["start", "end"]
    return pair.assign(change=pair.end - pair.start).sort_values("change", ascending=False)
