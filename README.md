# World Happiness Atlas

<p align="center">
  <a href="https://world-happiness-atlas.streamlit.app">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/happiness_world_timeline_dark.gif">
    <img alt="Animated world map of life evaluations 2011–2025, top and bottom 5 countries ringed"
         src="docs/assets/happiness_world_timeline_light.gif" width="100%">
  </picture>
  </a>
</p>

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://world-happiness-atlas.streamlit.app)
[![CI](https://github.com/aadinoyiibrahim/world-happiness2/actions/workflows/ci.yml/badge.svg)](https://github.com/aadinoyiibrahim/world-happiness2/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/aadinoyiibrahim/world-happiness2/graph/badge.svg)](https://codecov.io/gh/aadinoyiibrahim/world-happiness2)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.12-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/github/license/aadinoyiibrahim/world-happiness2)](LICENSE)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)

**▶ Live app: [world-happiness-atlas.streamlit.app](https://world-happiness-atlas.streamlit.app)**

An interactive Streamlit dashboard and a tested Python package for the World Happiness
Report (WHR) 2026 *Data for Figure 2.1*: life evaluations for 167 countries, 2011–2025.

## Goals and objectives

The atlas asks how life evaluations vary across countries and over time, and which
parts of the published WHR breakdown account for the differences.

- Compare rankings alongside uncertainty and changes in survey coverage.
- Track countries against the unweighted world mean and compare continents.
- Separate changes in scores from changes in rank.
- Evaluate how well the six published contributions reconstruct scores for unseen
  countries and later survey periods. See the [model card](MODEL_CARD.md) for limitations.

## Explore the dashboard

- **Global overview** shows 😊 happiest and 😔 least happy countries. Select 3, 5 or 10,
  search the map to highlight a country, and compare world rank and score changes.
  The timeline and globe have independent playback. Use the dashboard year for rankings.
- **Countries** compares up to four countries against the world mean, with published
  uncertainty bands and a table for the selected year.
- **Continents** compares distributions, ranges and ranked country lists.
- **Trends** opens with an interactive comparison of countries surveyed at both endpoints.
  **Net change** positions each dot by the change in score. Vertical spacing separates
  nearby dots. **Paths over time** follows each country relative to its starting score.
  Select a country to see its original scores beside the sample mean. Use the arrow keys
  to step through countries or download the interactive HTML to explore offline.
  Additional analyses include convergence, dispersion, a Lorenz curve,
  rank stability, volatility, a heatmap, regional trends and a coverage sensitivity check.
  Switch on the balanced sample to follow the same countries across waves.
- **Why the gaps?** breaks down differences between continents and within a continent
  using the six WHR contributions and residual.

Open **Data, downloads and methodology** below any section for the underlying panel
and CSV export. Use **Reset filters** to restore defaults in the current section.
The address bar preserves the section, scope, ranking, year and map settings.

## Research and reproducibility

Read the [research results](docs/RESEARCH.md), [methodology](METHODOLOGY.md),
[data dictionary](docs/DATA_DICTIONARY.md) and [model card](MODEL_CARD.md).

```bash
uv run wh report                          # quality, coverage and descriptive results
uv run --extra ml wh report --indicators  # include the lagged World Bank experiment
uv run wh benchmark                       # five runs per operation, median milliseconds
```

Generated reports and CSVs go to `outputs/`. Benchmark timings depend on the machine.
Run `uv run --extra export python scripts/check_layout.py` with Chrome installed to
compare desktop, phone and country comparison screenshots. The script starts a local
server on port 18634. Check `outputs/screenshots/` for differences. Regenerate
reviewed baselines with `--update`. Fonts and browser versions can affect comparisons.

## Download figures

Use the chart toolbar for a high-resolution PNG. For on-demand PNG, SVG and PDF
downloads below each static chart, install Chrome and run `uv run --extra export wh explore`.
These exports use the active theme and a 1,200-pixel layout, doubled for PNG.
The animated map has a separate GIF export.

## Animated map for READMEs and slides

GitHub cannot run the live map's JavaScript, so it is exported as a GIF. Each frame is the
same Plotly figure the app shows, rendered by Kaleido (which uses Chrome) and joined with
Pillow.

```bash
uv sync --extra export
uv run --extra export wh export-map                                    # world, timeline, dark
uv run --extra export wh export-map --theme light                      # light variant
uv run --extra export wh export-map --mode globe --scope Europe        # rocking globe over Europe
```

Files land in `docs/assets/` as `happiness_<scope>_<mode>_<theme>.gif`. The world timeline
is about 1 MB; a 36-frame globe is about 3.5 MB. Regenerate the GIFs when the data changes.

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # dashboard only (lean: no ML libraries)
uv run wh explore                # http://localhost:8501
```

The modelling pipeline and the Dash results app are optional extras:

```bash
uv sync --all-extras             # + scikit-learn, xgboost, dash, dowhy
uv run --all-extras wh run                    # data -> features -> model -> causal, writes outputs/
uv run --all-extras wh results                # Dash results on http://localhost:8050
```

## Deploy

| Target | How |
|---|---|
| **Streamlit Community Cloud** (live at [world-happiness-atlas.streamlit.app](https://world-happiness-atlas.streamlit.app)) | New app → this repo, branch `main`, main file `streamlit_app.py`. It installs the core dependencies from `uv.lock`; the theme comes from `.streamlit/config.toml`. |
| **Docker / any VM** | `docker compose up --build -d dashboard` serves on port 8501, restarts automatically and has a health check. `docker compose up --build` also runs the pipeline and the Dash results app. |
| **Render / Fly / Cloud Run** | Build the `Dockerfile`; the default command starts the dashboard on port 8501. |

The map loads Plotly's JavaScript and country shapes from `cdn.plot.ly`, so the viewer's
browser needs internet access.

## Layout

```
streamlit_app.py      Deployment entry point (runs apps/dashboard.py)
.streamlit/           Theme and server settings
src/world_happiness/
  config.py           Settings (paths, env overrides) and column names
  countries.py        name -> ISO3 -> continent (6) and WHR region (10)
  data.py             WHRDataset: load, harmonise, validate (pandera schema)
  analysis.py         Explorer: scoped rankings, continent summaries, gap decomposition
  insights.py         Plain-language reading of a gap decomposition
  livemap.py/.html    The animated map: frames built in Python, looped in the browser
  charts.py, theme.py Dashboard charts and the light/dark colour system
  apps/dashboard.py   Streamlit app (apps/why.py = the "Why the gaps?" tab)
  features.py, model.py, causal.py, pipeline.py, plots.py, apps/results.py
                      Modelling pipeline and Dash results app (the `ml` and `causal` extras)
  cli.py              `wh` command
tests/                pytest suite: synthetic fixtures, one real-data test, Streamlit AppTest
```

## Development

```bash
uv sync --all-extras
uv run pre-commit install        # ruff lint + format on every commit
uv run pytest                    # tests + coverage
uv run ruff check . && uv run mypy
```

CI (`.github/workflows/ci.yml`) runs these checks:

- lint and type checks;
- tests on Python 3.10 and 3.12;
- a *dashboard-only* job that installs exactly what Streamlit Cloud installs and boots the app;
- a Docker smoke test.

## Data and caveats

- **Source:** `data/raw/WHR26_Data_Figure_2.1.xlsx` comes from
  [worldhappiness.report/data-sharing](https://www.worldhappiness.report/data-sharing/).
- **Score:** the Cantril-ladder life evaluation (0–10), averaged over three years. `year` is
  the last of those years, and there is no 2013.
- **Rankings:** whiskers on the dots show available 95% confidence intervals. Countries whose
  intervals overlap are not reliably ordered.
- **Continents:** the seven-continent split, without Antarctica.
  - North America includes Central America and the Caribbean.
  - Russia counts as Europe and Türkiye as Asia.
  - Oceania holds only Australia and New Zealand.
- **Means over time:** each mean covers the countries surveyed that year, and that set
  changes from year to year.
- **Model and causal results:** read [MODEL_CARD.md](MODEL_CARD.md) before interpreting them.

## Citation

See [CITATION.cff](CITATION.cff). Code licence: MIT. See the [data dictionary](docs/DATA_DICTIONARY.md) for data sources.
