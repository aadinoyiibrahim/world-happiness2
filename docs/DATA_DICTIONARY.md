# Data dictionary

## World Happiness Report 2026

The workbook in `data/raw/WHR26_Data_Figure_2.1.xlsx` supplies the published scores and decomposition. The names below are the normalized dashboard fields.

| Field | Meaning |
|---|---|
| year | Last year in the three-year scoring window |
| country, iso3 | Canonical name and three-letter identifier. CYN and SOL are project-specific territory identifiers |
| continent, region | Six-continent grouping and ten-region WHR grouping |
| happiness_score | Mean Cantril ladder life evaluation, 0–10 points |
| ci_lower, ci_upper | Published 95% interval bounds, missing when unavailable |
| rank, scope_rank | Published world rank and position within the selected scope, starting at 1 |
| change, rank_change | Score difference and positions gained since the previous available wave |
| gdp_per_capita | Published contribution of log income per capita |
| social_support | Published contribution of social support |
| healthy_life_expectancy | Published contribution of healthy life expectancy |
| freedom | Published contribution of freedom of choice |
| generosity | Published contribution of generosity |
| perceptions_of_corruption | Published contribution associated with perceived absence of corruption |
| dystopia_residual | Dystopia benchmark plus residual |

All contribution fields are in score points. They do not contain the underlying annual measurements.

## World Development Indicators

The extract in `data/raw/wdi.csv` is adapted from World Bank World Development Indicators, source update 16 December 2026. Data are attributed to the World Bank and the original providers listed on the indicator pages. See the [World Bank dataset terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets).

| Field | Meaning |
|---|---|
| iso3 | Country code used for joining |
| indicator_year | Annual measurement year, three years before the score label |
| NY.GDP.PCAP.PP.KD | [GDP per capita at purchasing power parity](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD), constant 2021 international dollars |
| SP.DYN.LE00.IN | [Life expectancy at birth](https://data.worldbank.org/indicator/SP.DYN.LE00.IN), years for both sexes combined |

Only country-year keys needed by the workbook are retained. Empty cells indicate unmatched or missing observations. Download the [GDP archive](https://api.worldbank.org/v2/en/indicator/NY.GDP.PCAP.PP.KD?downloadformat=csv) and [life expectancy archive](https://api.worldbank.org/v2/en/indicator/SP.DYN.LE00.IN?downloadformat=csv), then run `uv run python scripts/prepare_indicators.py gdp.zip life.zip` to refresh. Later vintages may revise historical observations.
