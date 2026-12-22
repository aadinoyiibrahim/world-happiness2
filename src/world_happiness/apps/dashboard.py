from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from world_happiness import charts
from world_happiness import theme as T
from world_happiness.analysis import WORLD, Explorer
from world_happiness.apps import studies, why
from world_happiness.apps.figures import figure
from world_happiness.charts import PART_LABELS
from world_happiness.config import FACTORS, RESIDUAL, TARGET, Settings
from world_happiness.countries import CONTINENTS
from world_happiness.data import WHRDataset
from world_happiness.livemap import render_html
from world_happiness.movement import movement_data, movement_html

REPO_RAW = Path(__file__).resolve().parents[3] / "data" / "raw"
SIZES = (3, 5, 10)
MAP_MODES = {"timeline": "▶ Timeline", "globe": "◍ Globe"}

CSS = """
<style>
  .block-container { padding-top: 2.2rem; max-width: 1400px; }
  h1 { letter-spacing: -0.03em; margin-bottom: 0 !important; }
  .lede { color: __INK2__; margin: 0 0 .25rem; }
  div[data-testid="stMetric"] { background: __SURFACE__; border: 1px solid __LINE__;
      border-radius: 12px; padding: 9px 14px; }
  div[data-testid="stMetricLabel"] p { color: __MUTED__; text-transform: uppercase;
      letter-spacing: .05em; font-size: 12px; }
  .st-key-summary [data-testid="stMetric"] { min-height:124px; }
  @media (max-width:640px) {
    h1 { font-size:1.55rem !important; }
    .st-key-summary [data-testid="stHorizontalBlock"] {
      display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px;
    }
    .st-key-summary [data-testid="stColumn"] { width:100% !important; min-width:0; }
    .st-key-summary [data-testid="stMetric"] { min-height:100px; padding:8px; }
    .st-key-summary [data-testid="stMetricValue"] > div {
      font-size:1.15rem; white-space:normal; line-height:1.25;
    }
  }
  .note { color: __MUTED__; font-size: 13px; }
</style>
"""

TOGGLE = """<!doctype html><html><head><style>
  html, body { margin:0; background:__PAGE__; display:flex; justify-content:flex-end; }
  button { font: 13px system-ui, -apple-system, "Segoe UI", sans-serif; color:__INK__;
           background:__SURFACE__; border:1px solid __LINE__; border-radius:999px;
           padding:7px 14px; cursor:pointer; }
  button:hover { border-color:__ACCENT__; }
</style></head><body>
<button id="t" title="Switch the whole app to the __TARGET__ theme">__LABEL__</button>
<script>
document.getElementById('t').onclick = () => {
  try {
    const w = window.parent;
    w.localStorage.setItem('stActiveTheme-' + w.location.pathname + '-v2',
                           JSON.stringify('__TARGET_CAP__'));
    w.location.reload();
  } catch (e) {
    document.getElementById('t').textContent = 'Use ⋮ → Settings → Theme';
  }
};
</script></body></html>
"""

COLUMN_LABELS = {
    "year": "Year",
    "rank": "World rank",
    "country": "Country",
    "iso3": "ISO3",
    "continent": "Continent",
    "region": "WHR region",
    TARGET: "Life evaluation",
    "ci_lower": "CI low",
    "ci_upper": "CI high",
    **{p: f"Explained by: {PART_LABELS[p]}" for p in FACTORS},
    RESIDUAL: PART_LABELS[RESIDUAL],
}


def current_palette() -> T.Palette:
    """
    The palette matching the theme the viewer sees (dark until the browser reports one).
    """
    mode = getattr(getattr(st.context, "theme", None), "type", None)
    return T.palette(mode)


def _fill(template: str, pal: T.Palette, **extra: str) -> str:
    subs = {
        "__PAGE__": pal.page,
        "__SURFACE__": pal.surface,
        "__LINE__": pal.line,
        "__INK__": pal.ink,
        "__INK2__": pal.ink_2,
        "__MUTED__": pal.muted,
        "__ACCENT__": pal.categorical[0],
        **extra,
    }
    for k, v in subs.items():
        template = template.replace(k, v)
    return template


def theme_toggle(pal: T.Palette) -> None:
    target = "light" if pal.mode == "dark" else "dark"
    label = "☀ Light mode" if target == "light" else "☾ Dark mode"
    html = _fill(
        TOGGLE, pal, __TARGET_CAP__=target.capitalize(), __TARGET__=target, __LABEL__=label
    )
    st.iframe(html, height=40)


@st.cache_data(show_spinner="Loading the World Happiness Report…")
def load_panel() -> pd.DataFrame:
    """
    Validated panel straight from the raw WHR file (no pipeline run needed).
    """
    path = Settings().raw_path
    if not path.exists():  # e.g. launched from another working directory
        path = REPO_RAW / Settings().raw_file
    return WHRDataset.from_excel(path).df


@st.cache_data(show_spinner=False)
def live_map(
    df: pd.DataFrame, scope: str, n: int, year: int, mode: str, theme: str, focus: str | None = None
) -> str:
    return render_html(
        df,
        focus=focus,
        height=510,
        scope=scope,
        n=n,
        year=year,
        mode="globe" if mode == "globe" else "timeline",
        theme=theme,
    )


def _param(key: str, allowed: list[str] | tuple[str, ...], default: str) -> str:
    value = st.query_params.get(key, default)
    return value if value in allowed else default


PAGES = ("Global overview", "Countries", "Continents", "Trends", "Why the gaps?")


def reset_filters() -> None:
    for key in list(st.session_state):
        if key != "section":
            del st.session_state[key]
    st.query_params.clear()


def inline(label: str) -> st.delta_generator.DeltaGenerator:
    row = st.container(
        horizontal=True,
        width={"Year": 276, "Map": 242}.get(label, "content"),
        wrap=label == "Where",
        vertical_alignment="center",
    )
    row.markdown(f"**{label}**", width="content")
    return row


def controls(years: list[int], page: str) -> tuple[str, bool, int, int, str]:
    scopes = [WORLD, *CONTINENTS]
    scope = _param("scope", scopes, WORLD)
    show = _param("show", ["top", "worst"], "top")
    n = int(_param("n", [str(i) for i in SIZES], "5"))
    mode = _param("map", list(MAP_MODES), "timeline")
    year = int(_param("year", [str(y) for y in years], str(years[-1])))
    overview = page == PAGES[0]
    if overview or page == "Trends":
        scope = (
            inline("Where").segmented_control(
                "Where",
                scopes,
                default=scope,
                format_func=lambda s: "🌍 World" if s == WORLD else s,
                label_visibility="collapsed",
                wrap=True,
                required=True,
                key="scope",
            )
            or WORLD
        )
    with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
        if overview or page == "Continents":
            show = (
                inline("Show").segmented_control(
                    "Show",
                    ["top", "worst"],
                    default=show,
                    format_func=lambda s: "😊 Top" if s == "top" else "😔 Least happy",
                    label_visibility="collapsed",
                    required=True,
                    key="show",
                )
                or "top"
            )
        if overview or page in ("Continents", "Trends"):
            n = (
                inline("How many").segmented_control(
                    "How many",
                    SIZES,
                    default=n,
                    required=True,
                    label_visibility="collapsed",
                    key="n",
                )
                or 5
            )
        year = inline("Year").select_slider(
            "Year", years, value=year, width=225, label_visibility="collapsed", key="year"
        )
        if overview:
            mode = (
                inline("Map").segmented_control(
                    "Map",
                    list(MAP_MODES),
                    wrap=False,
                    default=mode,
                    format_func=lambda m: MAP_MODES[m],
                    required=True,
                    label_visibility="collapsed",
                    key="map",
                )
                or "timeline"
            )
        st.button("Reset filters", on_click=reset_filters, key="reset")
    st.query_params.from_dict(
        {"scope": scope, "show": show, "n": str(n), "year": str(year), "map": mode, "view": page}
    )
    return (
        scope if overview or page == "Trends" else WORLD,
        show == "worst",
        int(n),
        int(year),
        mode,
    )


def kpis(ex: Explorer, scope: str, year: int) -> None:
    d = ex.scope(scope, year)
    world = ex.scope(WORLD, year)
    cols = st.columns(4)
    cols[0].metric("Countries surveyed", len(d))
    delta = d[TARGET].mean() - world[TARGET].mean()
    cols[1].metric(
        "Mean life evaluation",
        f"{d[TARGET].mean():.2f}",
        None if scope == WORLD else f"{delta:+.2f} vs world",
    )
    for col, label, i in ((cols[2], "😊 Happiest", 0), (cols[3], "😔 Least happy", -1)):
        col.metric(
            label,
            d.country.iat[i],
            f"{d[TARGET].iat[i]:.2f} / 10",
            delta_color="off",
            delta_arrow="off",
        )


def ranking_table(ex: Explorer, ranked: pd.DataFrame, year: int) -> pd.DataFrame:
    """
    Ranked rows plus the change since the previous WHR year for each country.
    """
    prev_years = [y for y in ex.years if y < year]
    out = ranked[["scope_rank", "country", "continent", "rank", TARGET]].assign(
        ci=[
            f"{lo:.2f} – {hi:.2f}" if pd.notna(lo) else "–"
            for lo, hi in zip(ranked.ci_lower, ranked.ci_upper, strict=True)
        ]
    )
    if prev_years:
        prev = ex.df[ex.df.year == prev_years[-1]].set_index("iso3")
        out = out.assign(
            change=ranked[TARGET] - ranked.iso3.map(prev[TARGET]),
            rank_change=ranked.iso3.map(prev["rank"]) - ranked["rank"],
        )
    return out


def tab_rankings(
    ex: Explorer, scope: str, worst: bool, n: int, year: int, mode: str, pal: T.Palette
) -> None:

    available = ex.df if scope == WORLD else ex.df[ex.df.continent == scope]
    focus = st.selectbox(
        "Find a country",
        sorted(available.country.unique()),
        index=None,
        placeholder="Search this map by country",
        label_visibility="collapsed",
        key="focus",
    )
    if focus and focus not in set(available.country):
        focus = None
    if focus:
        selected = available[(available.country == focus) & (available.year == year)]
        if selected.empty:
            st.caption(f"{focus} has no survey for {year}.")
        else:
            st.caption(
                f"{focus} · {year} · {selected[TARGET].iat[0]:.2f} / 10 · "
                f"World rank {selected['rank'].iat[0]} · Pink outline where mapped"
            )
    st.iframe(live_map(ex.df, scope, n, year, mode, pal.mode, focus), height=516)
    st.markdown(
        f'<p class="note">Teal outlines mark the highest scores and orange the lowest. '
        f"Grey means outside the selection or no survey. Hover or drag to pause. "
        f"The map plays independently. Rankings below stay on {year}.</p>",
        unsafe_allow_html=True,
    )
    ranked = ex.top(n, year, bottom=worst, scope=scope)
    where = "the world" if scope == WORLD else scope
    title = f"{'😔 Least happy' if worst else '😊 Happiest'} {len(ranked)} in {where}, {year}"
    left, right = st.columns([1.15, 1])
    with left:
        spread = ranked[TARGET].max() - ranked[TARGET].min()
        figure(
            charts.ranking_dots(ranked, worst, title, pal),
            pal,
            "rankings",
            f"These scores span {spread:.2f} points. Whiskers show published 95% intervals "
            "where available.",
        )
    with right:
        previous = max((y for y in ex.years if y < year), default=None)
        if previous:
            st.caption(f"Changes since {previous}. Positive rank changes mean moving up worldwide.")
        table = ranking_table(ex, ranked, year)
        table["country"] = ("😔 " if worst else "😊 ") + table.country
        st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            column_config={
                "scope_rank": st.column_config.NumberColumn("#", width="small"),
                "country": "Country",
                "continent": "Continent",
                "rank": st.column_config.NumberColumn("World rank", width="small"),
                TARGET: st.column_config.NumberColumn("Score", format="%.2f"),
                "ci": st.column_config.TextColumn("95% CI"),
                "change": st.column_config.NumberColumn(
                    "Δ score", format="%+.2f", help="Change since the previous WHR year"
                ),
                "rank_change": st.column_config.NumberColumn("Δ rank", format="%+d"),
            },
        )
        total = len(ex.scope(scope, year))
        if total < n:
            st.info(f"{where} has only {total} surveyed countries in {year}; all are shown.")
        elif total < 2 * n:
            st.caption(f"{where} has {total} countries, so top and bottom {n} overlap.")


def tab_compare(ex: Explorer, worst: bool, n: int, year: int, pal: T.Palette) -> None:
    picked = st.pills(
        "Continents to compare",
        CONTINENTS,
        selection_mode="multi",
        default=list(CONTINENTS),
        key="compare",
    )
    picked = [c for c in CONTINENTS if c in picked] or list(CONTINENTS)
    summary = ex.continent_summary(year)
    summary = summary[summary.continent.isin(picked)]
    world = ex.scope(WORLD, year)

    if summary.empty:
        st.info("No surveys for these continents in the selected year.")
        return
    widest = summary.loc[summary.gap.idxmax()]
    scores = world.loc[world.continent.isin(picked), TARGET]
    a, b = st.columns(2)
    with a:
        figure(
            charts.continent_range(summary, pal).update_layout(
                title_text=f"Within-continent ranges · {year}"
            ),
            pal,
            "ranges",
            f"{widest.continent} has the widest selected range at {widest.gap:.2f} points.",
        )
    with b:
        figure(
            charts.continent_distribution(world, picked, pal).update_layout(
                title_text=f"Country score distributions · {year}"
            ),
            pal,
            "distribution",
            f"The median across {len(scores)} surveyed countries is {scores.median():.2f}.",
        )
    st.markdown(
        f"#### {'😔 Least happy' if worst else '😊 Happiest'} {n} in each continent, {year}"
    )
    cols = st.columns(3)
    for i, c in enumerate(picked):
        r = ex.top(n, year, bottom=worst, scope=c)
        r = r.assign(country=("😔 " if worst else "😊 ") + r.country)
        with cols[i % 3]:
            st.markdown(
                f"<span style='color:{pal.continent_colors[c]}'>●</span> **{c}**",
                unsafe_allow_html=True,
            )
            st.dataframe(
                r[["scope_rank", "country", "rank", TARGET]],
                hide_index=True,
                width="stretch",
                column_config={
                    "scope_rank": st.column_config.NumberColumn("#", width="small"),
                    "country": "Country",
                    "rank": st.column_config.NumberColumn("World", width="small"),
                    TARGET: st.column_config.NumberColumn("Score", format="%.2f"),
                },
            )

    with st.expander("Continent summary table"):
        st.dataframe(summary.round(2), hide_index=True, width="stretch")


def tab_countries(ex: Explorer, year: int, pal: T.Palette) -> None:
    world = ex.scope(WORLD, year)
    choices = sorted(ex.df.country.unique())
    selected = st.multiselect(
        "Compare up to four countries across all continents",
        choices,
        default=list(ex.scope(WORLD, ex.latest_year).country.iloc[[0, -1]]),
        max_selections=4,
        key="countries",
    )
    if not selected:
        st.info("Select a country to see its scores.")
        return
    mean = ex.df.groupby("year")[TARGET].mean().reset_index(name="mean")
    current = world[world.country.isin(selected)]
    label = f"World mean in {year} was {world[TARGET].mean():.2f}."
    if len(current) >= 2:
        label += (
            f" {current.country.iat[0]} scored "
            f"{current[TARGET].iat[0] - current[TARGET].iat[-1]:.2f} points above "
            f"{current.country.iat[-1]} among the selected countries."
        )
    figure(
        charts.country_trends(ex.df, selected, mean, pal, "World mean"),
        pal,
        "country-comparison",
        label,
    )
    table = ranking_table(ex, current, year).drop(columns="scope_rank")
    table["vs_world"] = current[TARGET] - world[TARGET].mean()
    st.dataframe(
        table.set_index("country")
        .reindex(selected)
        .rename(
            columns={
                **COLUMN_LABELS,
                "change": "Score change",
                "rank_change": "Rank gain",
                "ci": "95% CI",
                "vs_world": "vs world",
            }
        )
        .round(2)
    )
    st.caption(f"{year} · Blank cells indicate unavailable data. Changes use the previous report.")


def tab_trends(ex: Explorer, scope: str, year: int, n: int, pal: T.Palette) -> None:
    earlier = [y for y in ex.years if y < year]
    if earlier:
        start = st.selectbox("Compare from", earlier, index=0, key="trend_start", width=180)
        panel = movement_data(ex.df, scope, start, year)
        if panel["rows"]:
            html = movement_html(panel, pal.mode)
            st.iframe(html, height="content", tab_index=0)
            st.download_button(
                "Download interactive chart",
                html,
                f"life-evaluations-{scope}-{start}-{year}.html",
                "text/html",
                on_click="ignore",
            )
    else:
        st.info("Select a later year to compare changes.")
    st.markdown("#### Continent averages")
    picked = st.multiselect(
        "Continents to plot", CONTINENTS, default=list(CONTINENTS), key="trends"
    )
    world = ex.df.groupby("year")[TARGET].mean()
    figure(
        charts.continent_trends(ex.continent_trend(), picked, pal),
        pal,
        "continent-trends",
        f"In {year} the world mean was {world.loc[year]:.2f}. The dashed line weights "
        "countries equally. Survey coverage varies by year.",
    )
    if earlier:
        studies.explore(ex, scope, start, year, n, pal)


def tab_data(ex: Explorer, scope: str, year: int) -> None:
    """
    The panel, filtered by the same scope and year as the rest of the app.
    """
    all_years = st.toggle("All years", value=False, key="data_all_years")
    d = ex.df if all_years else ex.df[ex.df.year == year]
    if scope != WORLD:
        d = d[d.continent == scope]
    section = st.session_state.get("section")
    if section == "Countries" and st.session_state.get("countries"):
        d = d[d.country.isin(st.session_state.countries)]
    if section == "Continents" and st.session_state.get("compare"):
        d = d[d.continent.isin(st.session_state.compare)]
    if d.empty:
        st.info("No surveys for this selection. Try including all years.")
        return
    d = d.sort_values(["year", TARGET], ascending=[True, False])
    empty = [c for c in d.columns if d[c].isna().all()]
    d = d.drop(columns=empty)
    where = "the world" if scope == WORLD else scope
    if section == "Countries" and st.session_state.get("countries"):
        where = "selected countries"
    if section == "Continents" and st.session_state.get("compare"):
        where = "selected continents"
    when = f"{ex.years[0]}–{ex.years[-1]}" if all_years else str(year)
    st.caption(f"{len(d)} country-years · {where} · {when}")
    if empty:
        st.info(
            f"Hidden because they are empty for this selection: {len(empty)} columns. WHR "
            f"publishes the *explained by* factor breakdown only from {ex.factor_years[0]} "
            "onwards. Confidence intervals are also missing in some years."
        )
    st.dataframe(
        d,
        hide_index=True,
        width="stretch",
        height=440,
        column_config={
            k: st.column_config.NumberColumn(v, format="%.3f")
            if k in (TARGET, "ci_lower", "ci_upper", RESIDUAL, *FACTORS)
            else v
            for k, v in COLUMN_LABELS.items()
            if k in d.columns
        },
    )
    st.download_button(
        "⬇ Download CSV",
        d.to_csv(index=False),
        f"world_happiness_{where.replace(' ', '_')}_{when}.csv",
        "text/csv",
    )
    st.markdown(
        "**About the data.** World Happiness Report 2026, *Data for Figure 2.1*: the Cantril "
        "ladder life evaluation (0-10), as a 3-year average, where `year` is the last survey "
        "year. There is no 2013. `rank` is the WHR world rank; `#` in the rankings is the "
        "rank inside the selected scope. Continents use the seven-continent split (Americas "
        "split into North, including Central America and the Caribbean, and South). Source: "
        "[worldhappiness.report](https://www.worldhappiness.report/data-sharing/)."
    )


def main() -> None:
    st.set_page_config(page_title="World Happiness Atlas", page_icon="🌍", layout="wide")
    pal = current_palette()
    st.markdown(_fill(CSS, pal), unsafe_allow_html=True)
    df = load_panel()
    ex = Explorer(df)

    head, toggle = st.columns([5, 1], vertical_alignment="center", gap=None)
    head.title("World Happiness Atlas")
    with toggle:
        theme_toggle(pal)
    st.markdown(
        f'<p class="lede">How people in {df.iso3.nunique()} countries rate their lives, '
        f"{df.year.min()}–{df.year.max()} · World Happiness Report 2026</p>",
        unsafe_allow_html=True,
    )
    page = (
        st.pills(
            "Explore",
            PAGES,
            required=True,
            wrap=True,
            default=_param("view", PAGES, PAGES[0]),
            key="section",
            label_visibility="collapsed",
        )
        or PAGES[0]
    )
    scope, worst, n, year, mode = controls(ex.years, page)
    if page == PAGES[0]:
        with st.container(key="summary"):
            kpis(ex, scope, year)
        tab_rankings(ex, scope, worst, n, year, mode, pal)
    elif page == "Countries":
        tab_countries(ex, year, pal)
    elif page == "Continents":
        tab_compare(ex, worst, n, year, pal)
    elif page == "Trends":
        tab_trends(ex, scope, year, n, pal)
    else:
        why.render(ex, year, pal)
    with st.expander("Data, downloads and methodology"):
        st.markdown(
            "Scores are three-year averages. Country means weight each surveyed "
            "country equally. Changes in coverage can shift an average. "
            "Factor contributions describe the reported score and cannot establish causation."
        )
        tab_data(ex, scope, year)


if __name__ == "__main__":
    main()
