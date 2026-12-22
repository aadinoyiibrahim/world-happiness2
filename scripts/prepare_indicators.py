"""Build the small WDI extract from two official bulk CSV archives."""

from pathlib import Path
from sys import argv
from zipfile import ZipFile

import pandas as pd

from world_happiness.config import Settings
from world_happiness.data import WHRDataset


def series(path: str, code: str) -> pd.Series:
    with ZipFile(path) as archive:
        csv = next(x for x in archive.namelist() if x.startswith(f"API_{code}_"))
        data = pd.read_csv(archive.open(csv), skiprows=4)
    return (
        data.set_index("Country Code")
        .filter(regex=r"^\d{4}$")
        .rename_axis(index="iso3", columns="indicator_year")
        .stack()
        .rename(code)
    )


if __name__ == "__main__":
    panel = WHRDataset.from_excel(Settings().raw_path).df
    keys = (
        panel[["iso3", "year"]]
        .assign(indicator_year=(panel.year - 3).astype(str))
        .drop(columns="year")
    )
    indicators = pd.concat(
        [series(argv[1], "NY.GDP.PCAP.PP.KD"), series(argv[2], "SP.DYN.LE00.IN")], axis=1
    ).reset_index()
    keys.merge(indicators, how="left", validate="1:1").sort_values(
        ["iso3", "indicator_year"]
    ).to_csv(Path("data/raw/wdi.csv"), index=False)
