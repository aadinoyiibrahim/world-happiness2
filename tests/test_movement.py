import json
import re

import pytest

from world_happiness.analysis import WORLD
from world_happiness.movement import movement_data, movement_html


def test_matched_panel(dataset):
    d = dataset.df
    subset = d[
        ~((d.country == "Germany") & (d.year == 2020))
        & ~((d.country == "Finland") & (d.year == 2018))
    ]
    panel = movement_data(subset, "Europe", 2018, 2023)
    assert panel["years"] == [2018, 2019, 2020, 2021, 2023]
    assert "Finland" not in {r["name"] for r in panel["rows"]}
    assert next(r for r in panel["rows"] if r["name"] == "Germany")["scores"][2] is None
    changes = [r["change"] for r in panel["rows"]]
    assert changes == sorted(changes)
    for r in panel["rows"]:
        assert r["change"] == pytest.approx(r["scores"][-1] - r["scores"][0], abs=1e-8)


def test_portable_chart(dataset):
    d = dataset.df.copy()
    d.loc[d.country == "Brazil", "country"] = "</script><img>"
    panel = movement_data(d, WORLD, 2018, 2023)
    html = movement_html(panel, "light")
    assert html.count("</script>") == 1 and 'data-theme="light"' in html
    assert json.loads(re.search(r"const data=(.*);", html).group(1)) == panel
    with pytest.raises(ValueError):
        movement_data(d, WORLD, 2023, 2018)
    with pytest.raises(ValueError):
        movement_html(movement_data(d, "Oceania", 2018, 2023))
