"""Generate inspectable research outputs from the validated workbook."""

from __future__ import annotations

from statistics import median
from time import perf_counter

import pandas as pd

from .analysis import WORLD, Explorer
from .config import FACTORS, RESIDUAL, TARGET, Settings
from .data import WHRDataset
from .research import endpoints, spread, stability, window


def generate(settings: Settings, indicators: bool = False) -> None:
    raw = pd.read_excel(settings.raw_path)
    df = WHRDataset.from_excel(settings.raw_path).df
    start, end = int(df.year.min()), int(df.year.max())
    fixed = window(df, WORLD, start, end, True)
    pair = endpoints(df, start, end)
    stats = spread(df)
    complete = df.dropna(subset=[*FACTORS, RESIDUAL])
    residual = (complete[TARGET] - complete[[*FACTORS, RESIDUAL]].sum(axis=1)).abs()
    quality = df.isna().sum().rename("missing").to_frame()
    quality["observed"] = len(df) - quality.missing
    quality.to_csv(settings.output("quality.csv"))
    pd.concat({"available": stats, "balanced": spread(fixed)}, axis=1).to_csv(
        settings.output("coverage.csv")
    )
    stability(df, 5).to_csv(settings.output("stability.csv"))
    pair.to_csv(settings.output("changes.csv"))
    Explorer(df).regional_trend().to_csv(settings.output("regions.csv"), index=False)
    lines = [
        f"# World Happiness Atlas · {start}–{end}",
        "",
        f"Source workbook: {settings.raw_file}. {len(raw)} source rows yielded {len(df)} "
        f"validated rows covering {df.iso3.nunique()} countries across {df.year.nunique()} waves.",
        f"The validated panel has {df.duplicated(['iso3', 'year']).sum()} duplicate keys and "
        f"{df[['ci_lower', 'ci_upper']].isna().any(axis=1).sum()} incomplete intervals.",
        f"{len(complete)} complete breakdowns give maximum absolute reconstruction "
        f"error {residual.max():.4f} points.",
        "",
        "## Changes in scores",
        "",
        f"The unweighted mean moved from {stats.loc[start, 'mean']:.2f} to "
        f"{stats.loc[end, 'mean']:.2f}. The middle 80% spanned "
        f"{stats.loc[start, 'P90 − P10']:.2f} and {stats.loc[end, 'P90 − P10']:.2f} points.",
        f"{len(pair)} countries appear at both endpoints. "
        f"{(pair.change > 0).sum()} increased and {(pair.change < 0).sum()} decreased.",
    ]
    if len(pair) >= 3 and pair.start.nunique() > 1:
        slope = pair.start.cov(pair.change) / pair.start.var()
        lines.append(
            f"The change-on-start slope was {slope:+.3f}. Regression to the mean "
            "can produce a negative association even without convergence."
        )
    if not fixed.empty:
        means = spread(fixed)["mean"]
        lines.append(
            f"Among {fixed.iso3.nunique()} countries present in every wave, "
            f"the mean changed by {means.loc[end] - means.loc[start]:+.2f} points."
        )
    lines += [
        "",
        "Survey windows overlap. These are descriptive country comparisons. "
        "See METHODOLOGY.md for assumptions and definitions.",
    ]
    if indicators:
        from .model import IndicatorModel

        model = IndicatorModel(df, pd.read_csv(settings.raw_path.with_name("wdi.csv")))
        metrics = model.evaluate()
        metrics.to_csv(settings.output("indicator_metrics.csv"), index=False)
        model.df.groupby("year").size().rename("matched").to_csv(
            settings.output("indicator_counts.csv")
        )
        lines += [
            "",
            "## Lagged World Bank indicators",
            "",
            f"{len(model.df)} complete matches, including {(model.df.year == end).sum()} "
            f"in {end}. Excluded {len(df) - len(model.df)} rows with missing inputs.",
            "",
            "~~~",
            metrics.round(3).to_string(index=False),
            "~~~",
        ]
    settings.output("research.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def benchmark(settings: Settings) -> None:
    from .livemap import build_frames

    df = WHRDataset.from_excel(settings.raw_path).df
    results = []
    for name, run in [
        ("map frames", lambda: build_frames(df, WORLD, 5)),
        ("score dispersion", lambda: spread(df)),
        ("rank stability", lambda: stability(df, 5)),
    ]:
        times = []
        for _ in range(5):
            then = perf_counter()
            run()
            times.append(1000 * (perf_counter() - then))
        results.append({"operation": name, "rows": len(df), "median_ms": round(median(times), 2)})
    pd.DataFrame(results).to_csv(settings.output("benchmark.csv"), index=False)
