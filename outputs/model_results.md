# Forecasting results

Made by `R/forecast_model.R`. Target: daily sales of the main branch (ledger), January-November 2026.
MAE is shown as % of the baseline MAE, so below 100 means better than the baseline.

## Model selection (train Jan-Jun, validate Jul-Sep)

| Method | MAPE (%) | MAE as % of baseline |
|---|---|---|
| Baseline (same weekday, last 4 weeks) | 16.5 | 100.0 |
| Model A: calendar | 14.7 | 97.2 |
| Model B: calendar + co-payment period | 14.1 | 83.7 |

Rule fixed before running: choose the lowest validation MAPE. Chosen: **Model B**.

## Final test (refit on Jan-Sep, tested once on Oct-Nov)

| Period | Days | Baseline MAPE (%) | Model MAPE (%) | Model MAE as % of baseline |
|---|---|---|---|---|
| Oct-Nov | 61 | 17.4 | 16.2 | 93.9 |
| Oct | 31 | 17.3 | 17.2 | 97.0 |
| Nov | 30 | 17.4 | 15.2 | 90.7 |

## Effects in the final model

% of average daily sales (Jan-Sep). Reference: Monday, days 1-5, a normal day.

| Term | Effect (%) |
|---|---|
| Tuesday | 1.2 |
| Wednesday | 2.4 |
| Thursday | -1.6 |
| Friday | 11.7 |
| Saturday | 25.5 |
| Sunday | 15.5 |
| Days 6-10 | -4.4 |
| Days 11-15 | -5.4 |
| Days 16-20 | -14.4 |
| Days 21-25 | -15.4 |
| Days 26-31 | -6.6 |
| 1-2 January | 24.6 |
| 10-12 April (before Songkran) | 53.1 |
| 13-18 April (Songkran) | -5.8 |
| Co-payment period (Jun-Oct) | 12.1 |

## Notes

- The co-payment term shows an association, not a causal effect: a nearby branch closed one day before the scheme started.
- The branch-closure flag is not in the model: it starts one day before the co-payment flag, so the two are almost collinear.
- The baseline uses the latest actual sales; the model uses only the calendar, so it can forecast weeks ahead.
