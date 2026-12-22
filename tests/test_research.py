import numpy as np
import pandas as pd
import pytest

from world_happiness import cli, research
from world_happiness.analysis import WORLD
from world_happiness.config import TARGET
from world_happiness.model import IndicatorModel


def test_balanced_and_endpoint_panels(dataset):
    d = dataset.df
    reduced = d[~((d.country == "Germany") & (d.year == 2020))]
    fixed = research.window(reduced, WORLD, 2018, 2023, True)
    assert "Germany" not in set(fixed.country)
    assert "Germany" in research.endpoints(reduced, 2018, 2023).index
    assert research.spread(fixed)["count"].eq(8).all()
    assert set(research.window(d, "Europe", 2019, 2020).continent) == {"Europe"}
    stats = research.stability(d, 3)
    assert stats.happiest.sum() == stats.least_happy.sum() == 15
    assert stats.loc["Brazil", "volatility"] == pytest.approx(
        d.loc[d.country == "Brazil", TARGET].std()
    )


def test_lorenz():
    x, y = research.lorenz(pd.Series([3.0, 1.0]))
    assert np.allclose(x, [0, 0.5, 1])
    assert np.allclose(y, [0, 0.25, 1])
    with pytest.raises(ValueError):
        research.lorenz(pd.Series([0.0]))


def test_indicator_features_and_report(settings, dataset, monkeypatch):
    monkeypatch.setenv("WH_ROOT", str(settings.root))
    monkeypatch.setenv("WH_RAW_FILE", settings.raw_file)
    d = dataset.df
    wdi = d[["iso3"]].assign(indicator_year=d.year - 3)
    wdi["NY.GDP.PCAP.PP.KD"] = 10000 + d.year
    wdi["SP.DYN.LE00.IN"] = 70
    model = IndicatorModel(d, wdi)
    assert list(model.x.columns) == ["log_gdp", "SP.DYN.LE00.IN"]
    assert (model.df.indicator_year == model.df.year - 3).all()
    assert len(model.df) == len(d)
    with pytest.raises(ValueError):
        IndicatorModel(d, wdi[wdi.indicator_year < 2020])
    wdi.to_csv(settings.raw_path.with_name("wdi.csv"), index=False)
    cli.main(["report", "--indicators"])
    assert "complete matches" in settings.output("research.md").read_text()
    assert len(pd.read_csv(settings.output("indicator_metrics.csv"))) == 6
    assert pd.read_csv(settings.output("quality.csv")).missing.sum() > 0
    cli.main(["benchmark"])
    assert (pd.read_csv(settings.output("benchmark.csv")).median_ms > 0).all()
