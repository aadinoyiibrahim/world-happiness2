# World Happiness Atlas · 2011–2025

Source workbook: WHR26_Data_Figure_2.1.xlsx. 2116 source rows yielded 2116 validated rows covering 167 countries across 14 waves.
The validated panel has 0 duplicate keys and 1094 incomplete intervals.
1013 complete breakdowns give maximum absolute reconstruction error 0.0030 points.

## Changes in scores

The unweighted mean moved from 5.39 to 5.65. The middle 80% spanned 3.00 and 2.77 points.
141 countries appear at both endpoints. 89 increased and 52 decreased.
The change-on-start slope was -0.181. Regression to the mean can produce a negative association even without convergence.
Among 129 countries present in every wave, the mean changed by +0.26 points.

Survey windows overlap. These are descriptive country comparisons. See METHODOLOGY.md for assumptions and definitions.

## Lagged World Bank indicators

2053 complete matches, including 144 in 2025. Excluded 63 rows with missing inputs.

~~~
  scheme         model     r2  rmse   mae
 grouped        linear  0.612 0.669 0.532
 grouped training_mean -0.084 1.134 0.947
 grouped       xgboost  0.595 0.682 0.543
temporal        linear  0.621 0.695 0.528
temporal training_mean -0.035 1.149 0.996
temporal       xgboost  0.682 0.637 0.495
~~~
