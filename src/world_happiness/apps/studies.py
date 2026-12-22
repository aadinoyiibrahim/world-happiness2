"""On-demand research views for the Trends section."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from world_happiness import research as R
from world_happiness import theme as T
from world_happiness.analysis import Explorer
from world_happiness.apps.figures import figure
from world_happiness.config import TARGET

VIEWS = (
    "Score changes",
    "Convergence",
    "Inequality",
    "Lorenz curve",
    "Rank stability",
    "Score heatmap",
    "Regional trends",
    "Coverage sensitivity",
)


def chart(
    d: pd.DataFrame, view: str, start: int, end: int, n: int, pal: T.Palette
) -> tuple[go.Figure, str]:
    colors = pal.categorical
    fig = go.Figure()
    title = f"{view} · {start}–{end}"
    caption = ""
    height = 450
    xaxis = "Year"
    yaxis = "Life evaluation (0–10)"
    pair = R.endpoints(d, start, end)
    if view == "Score changes":
        rows = pd.concat([pair[pair.change > 0].head(n), pair[pair.change < 0].tail(n)]).iloc[::-1]
        height = max(height, len(rows) * 34 + 135)
        for name, row in rows.iterrows():
            fig.add_scatter(
                x=[row.start, row.end],
                y=[name, name],
                mode="lines",
                line={"color": pal.muted},
                showlegend=False,
                hoverinfo="skip",
            )
        for i, col in enumerate(("start", "end")):
            fig.add_scatter(
                x=rows[col],
                y=rows.index,
                name=str((start, end)[i]),
                mode="markers",
                marker={"color": colors[i], "size": 11, "symbol": i},
                hovertemplate="%{y} · %{x:.2f}",
            )
        xaxis, yaxis = yaxis, ""
        caption = f"Showing up to {n} increases and decreases among {len(pair)} matched countries."
        if rows.empty:
            caption = "No nonzero changes with both endpoints available."
    elif view == "Convergence":
        xaxis = f"Score in {start}"
        yaxis = f"Change to {end} (points)"
        fig.add_scatter(
            x=pair.start,
            y=pair.change,
            text=pair.index,
            mode="markers",
            marker={"color": colors[0], "size": 9},
            hovertemplate="%{text} · %{x:.2f} → change %{y:+.2f}<extra></extra>",
        )
        fig.add_hline(y=0, line_color=pal.muted)
        caption = "Too few distinct scores to estimate a slope."
        if len(pair) >= 3 and pair.start.nunique() > 1:
            slope, offset = np.polyfit(pair.start, pair.change, 1)
            x = np.array([pair.start.min(), pair.start.max()])
            fig.add_scatter(x=x, y=slope * x + offset, mode="lines", line={"color": colors[1]})
            caption = (
                f"Across {len(pair)} countries, each extra starting point is associated "
                f"with {slope:+.2f} points of change. Starting scores also enter the change "
                "calculation, so regression to the mean can mimic catch-up."
            )
        fig.update_layout(showlegend=False)
    elif view == "Inequality":
        stats = R.spread(d)
        for i, col in enumerate(("SD", "P90 − P10")):
            fig.add_scatter(
                x=stats.index,
                y=stats[col],
                name=col,
                mode="lines+markers",
                line={"color": colors[i], "dash": ["solid", "dash"][i]},
            )
        yaxis = "Spread (points)"
        caption = (
            "SD measures dispersion across country scores. The percentile gap covers "
            "the middle 80%. Neither measures inequality within countries."
        )
    elif view == "Lorenz curve":
        xaxis, yaxis = "Cumulative share of countries", "Cumulative share of score total"
        fig.add_scatter(
            x=[0, 1], y=[0, 1], name="Equality", line={"dash": "dot", "color": pal.muted}
        )
        for i, year in enumerate((start, end)):
            scores = d.loc[d.year == year, TARGET]
            if scores.sum() > 0:
                x, y = R.lorenz(scores)
                fig.add_scatter(x=x, y=y, name=str(year), mode="lines", line={"color": colors[i]})
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(tickformat=".0%")
        caption = (
            "Illustrative only. The ladder has no absolute zero of well-being. "
            "This curve depends on the scale origin and counts countries equally."
        )
    elif view in ("Rank stability", "Score heatmap"):
        if view == "Rank stability":
            names = R.stability(d, n).head(n).index
            for i, name in enumerate(names):
                g = d[d.country == name].set_index("year").reindex(sorted(d.year.unique()))
                fig.add_scatter(
                    x=g.index,
                    y=g["rank"],
                    mode="lines+markers",
                    name=name,
                    line={"color": colors[i % len(colors)], "dash": "dash" if i >= 6 else "solid"},
                    marker={"symbol": i},
                )
            yaxis = "World rank"
            fig.update_yaxes(autorange="reversed")
            caption = f"Up to {n} countries with the most top-{n} appearances in this scope."
        else:
            scores = d.pivot(index="country", columns="year", values=TARGET)
            scores = scores.loc[scores.mean(axis=1).sort_values().index]
            height = max(420, 22 * len(scores) + 130)
            fig.add_heatmap(
                z=scores.to_numpy(),
                x=scores.columns,
                y=scores.index,
                colorscale=list(pal.sequential),
                zmin=0,
                zmax=10,
                hoverongaps=False,
                hovertemplate="%{y} · %{x} · %{z:.2f}<extra></extra>",
            )
            yaxis = ""
            caption = "Countries ordered by mean score. Blank cells indicate missing surveys."
    else:
        regions = sorted(d.region.unique())
        rows = (len(regions) + 1) // 2
        fig = make_subplots(
            rows=rows,
            cols=2,
            subplot_titles=regions,
            shared_yaxes="all",
            vertical_spacing=0.09 if rows > 1 else 0.05,
        )
        for i, region in enumerate(regions):
            means = d[d.region == region].groupby("year")[TARGET].mean()
            fig.add_scatter(
                x=means.index,
                y=means,
                mode="lines+markers",
                name=region,
                line={"color": colors[i % len(colors)]},
                showlegend=False,
                row=i // 2 + 1,
                col=i % 2 + 1,
            )
        fig.update_yaxes(range=[0, 10], gridcolor=pal.grid)
        fig.update_annotations(font_size=11)
        height = 240 * rows + 130
        caption = "Unweighted country means within each WHR region represented in the selection."
        xaxis = yaxis = ""
    fig.update_layout(
        **T.layout(
            pal,
            title={"text": title},
            height=height,
            xaxis={"title": xaxis},
            yaxis={"title": yaxis},
            legend={"y": -0.12, "orientation": "h"},
        )
    )
    return fig, caption


def explore(ex: Explorer, scope: str, start: int, end: int, n: int, pal: T.Palette) -> None:
    view = st.selectbox("Analysis", VIEWS, key="study")
    full = R.window(ex.df, scope, start, end)
    fixed = R.window(ex.df, scope, start, end, True)
    if view == "Coverage sensitivity":
        stats = pd.concat(
            {"All surveyed": R.spread(full), "Same countries": R.spread(fixed)}, axis=1
        )
        fig = go.Figure()
        for i, name in enumerate(("All surveyed", "Same countries")):
            fig.add_scatter(
                x=stats.index,
                y=stats[name]["mean"],
                name=name,
                line={"color": pal.categorical[i], "dash": ["solid", "dash"][i]},
            )
        fig.update_layout(
            **T.layout(
                pal,
                title={"text": "Mean score by sample"},
                yaxis={"title": "Life evaluation"},
                height=400,
            )
        )
        figure(fig, pal, "sensitivity", f"{fixed.iso3.nunique()} countries appear in every wave.")
        st.dataframe(stats.round(2))
        return
    balanced = st.toggle("Use only countries surveyed in every wave", key="balanced")
    d = fixed if balanced else full
    if d.empty:
        st.info("No countries meet this coverage requirement.")
        return
    if view == "Score heatmap":
        names = sorted(d.country.unique())
        picked = st.multiselect("Heatmap countries", names, default=names[:15], max_selections=30)
        if not picked:
            return
        d = d[d.country.isin(picked)]
    fig, caption = chart(d, view, start, end, n, pal)
    figure(fig, pal, "study-" + view.lower().replace(" ", "-"), f"{scope} · {caption}")
    if view == "Rank stability":
        st.caption(
            "😊 and 😔 count appearances in each group. Volatility is the sample "
            "standard deviation of scores across available waves."
        )
        st.dataframe(
            R.stability(d, n)
            .rename(columns={"happiest": f"😊 Top {n}", "least_happy": f"😔 Bottom {n}"})
            .round(2)
        )

    if view != "Score changes":
        return
    year = end
    changes = R.endpoints(d, start, end).reset_index()
    st.markdown(f"#### {scope} · {start} to {year}")
    if changes.empty:
        st.info("No countries were surveyed in both years.")
        return
    st.caption(
        f"{len(changes)} countries have both scores. Differences are in points on the "
        "0–10 scale. Small moves may reflect survey uncertainty."
    )
    for col, name, rows in zip(
        st.columns(2),
        ["Largest increases", "Largest decreases"],
        [changes[changes.change > 0].head(n), changes[changes.change < 0].tail(n).iloc[::-1]],
        strict=True,
    ):
        col.markdown(f"**{name}**")
        if rows.empty:
            col.caption("No changes in this direction.")
            continue
        col.dataframe(
            rows.rename(
                columns={
                    "country": "Country",
                    "start": str(start),
                    "end": str(year),
                    "change": "Change",
                }
            ).round(2),
            hide_index=True,
        )
