# How to interpret the atlas

## Questions and working hypotheses

1. **Are country scores becoming more similar?** A narrowing gap between the 90th and 10th percentiles and a falling standard deviation would support this hypothesis. Compare both measures across the full interval.
2. **Do countries with lower initial scores gain more?** A negative slope in the change-versus-starting-score plot is consistent with catch-up. Measurement error in the starting score can produce the same pattern.
3. **Does changing survey coverage explain the trend?** If the change in the full sample differs substantially from the change among continuously observed countries, investigate which countries entered and left.
4. **Do earlier economic and health indicators help estimate later scores?** Evaluate the indicator models against a training-mean baseline on the same held-out rows.

These are exploratory hypotheses. The atlas reports descriptive estimates without significance claims.

## Units and coverage

The [WHR workbook](https://www.worldhappiness.report/data-sharing/) labels three-year averages by their last survey year. There are 14 waves from 2011 to 2025. No 2013 wave is supplied. Consecutive windows can share two survey years. Each surveyed country or territory counts once regardless of population. The average therefore describes countries, not the typical individual worldwide.

The loader standardizes names, assigns geographic identifiers and retains the first record for each country and year. It validates ranges and uniqueness. Missing factor contributions remain missing. Published score intervals appear where available. Overlap alone cannot establish whether a pairwise difference is significant.

## Comparisons

- **Rankings** use the reported world rank or the score order in the chosen scope. Rank gain equals the previous available wave's rank minus the current rank. A missing previous observation yields a blank. The faces label the selected group and have no diagnostic meaning.
- **Map** uses a fixed colour range within each scope. In small groups the top outlines take priority over bottom outlines. Pink marks a searched country when its shape is available. The map scrubber is independent of the dashboard year.
- **Matched changes** use the intersection of country codes observed at both endpoints. The balanced option additionally requires a score in every available wave in the interval. This selects countries with sustained coverage and can introduce selection bias.
- **Coverage sensitivity** shows both samples side by side. The overview chart above the analysis always uses all available countries and shows a global reference independent of continent filters.
- **Dispersion** uses the population standard deviation of observed country means and the interpolated 90th minus 10th percentile. The Lorenz chart orders countries by score and divides cumulative scores by their total. Its shape changes if the scale origin changes. It cannot measure inequality among individuals.
- **Convergence** uses ordinary least squares with an intercept on matched endpoints. The horizontal axis is the starting score and the vertical axis is the signed score change.
- **Stability** counts appearances among the highest and lowest N scores in the selected sample. Boundary ties share the minimum rank. Groups can overlap for small samples. The bump chart follows published world ranks. Volatility uses the sample standard deviation over observed waves, left blank for one observation.
- **Regions** use the project's ten WHR region assignments. Selecting a continent restricts each region to countries in that continent. The heatmap uses one fixed 0–10 scale and leaves unavailable cells blank.
- **Factor breakdowns** sum the six published contributions and the residual. See the [model card](MODEL_CARD.md) for decomposition assumptions, clustered effect intervals and validation limits.

## Reproduction

Run `uv run --extra ml wh report --indicators` to recreate the [research summary](docs/RESEARCH.md) in `outputs/research.md`. The CSV outputs include missingness, coverage, endpoint changes, stability, regional trends and indicator results. Use `uv run wh report` to omit the indicator experiment. The [data dictionary](docs/DATA_DICTIONARY.md) describes the source fields and refresh procedure.
