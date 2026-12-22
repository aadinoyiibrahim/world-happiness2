"""Portable, linked distribution and time series for matched countries."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import TARGET
from .research import window


def movement_data(df: pd.DataFrame, scope: str, start: int, end: int) -> dict:
    if start >= end:
        raise ValueError("Choose an earlier start year")
    d = window(df, scope, start, end)
    years = sorted(int(y) for y in df.year.unique() if start <= y <= end)
    scores = d.pivot(index="iso3", columns="year", values=TARGET).reindex(columns=years)
    scores = scores.dropna(subset=[start, end])
    names = d[d.year == end].set_index("iso3")
    rows = []
    for iso, values in scores.iterrows():
        rows.append(
            dict(
                name=names.at[iso, "country"],
                continent=names.at[iso, "continent"],
                change=round(float(values[end] - values[start]), 9),
                scores=[float(v) if pd.notna(v) else None for v in values],
            )
        )
    return dict(scope=scope, years=years, rows=sorted(rows, key=lambda r: r["change"]))


def movement_html(data: dict, theme: str = "dark") -> str:
    if not data["rows"]:
        raise ValueError("No matching countries")
    template = Path(__file__).with_name("movement.html").read_text(encoding="utf-8")
    payload = json.dumps(data, allow_nan=False, ensure_ascii=False).replace("<", "\\u003c")
    return template.replace("__THEME__", "light" if theme == "light" else "dark").replace(
        "__PANEL__", payload
    )
