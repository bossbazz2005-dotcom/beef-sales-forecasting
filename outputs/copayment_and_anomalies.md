# Co-payment scheme and unusual days

Made by `R/copayment_and_anomalies.R`. Relative values only.

## 1. Sales after the Nong Khae branch closed (30 May) and the co-payment scheme began (1 June)

### Average daily sales, Jan-May = 100

| | Jan-May | Jun-Oct | Nov |
|---|---|---|---|
| Main branch | 100 | 111.3 | 103.4 |
| Kaeng Khoi | 100 | 96.3 | 99.4 |
| Whole company | 100 | 81.7 | 78.4 |

### After removing calendar effects

`lm(sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + period)`, one model per branch.
Change vs Jan-May in % of Jan-May average sales, with 95% confidence interval.

| Branch | Jun-Oct | Nov | Days |
|---|---|---|---|
| Main branch | +12.7 (+8.4 to +17.1) | +4.8 (-2.7 to +12.3) | 334 |
| Kaeng Khoi | -3.3 (-9.3 to +2.7) | -0.1 (-10.4 to +10.2) | 331 |

### Size of the closed branch

- In Jan-May, Nong Khae's average daily sales were **47.4%** of the main branch's.
- The main branch's rise in Jun-Oct (+12.7%) equals about **26.9%** of Nong Khae's old sales.

### Reading

- Both events happened one day apart, so the data cannot separate them (confounding).
  The rise is **associated with** the co-payment period; it is not shown to be **caused** by it.
- The main branch rose clearly (+12.7%) while Kaeng Khoi did not (-3.3%); their confidence intervals do not overlap.
- In November, when the scheme was nearly over but the branch was still closed, the main branch fell back to +4.8%. This fits a link with the scheme better than with moved customers, but it is one month of data.

## 2. Unusual days (main branch)

Model B fitted on all 334 days; a day is unusual when |residual| > 2.5 x SD. Result: **8 days**.

- **vs model**: actual sales vs the model's expectation (%)
- **Bills vs ledger**: difference between the two records (%; 0 = match)
- **Bills / Avg bill**: vs the average day of the same month (= 100)
- **Largest bill**: the day's biggest bill as % of the day's bills

| Date | Day | vs model (%) | z | Bills vs ledger (%) | Bills | Avg bill | Largest bill (%) | Possible reason |
|---|---|---|---|---|---|---|---|---|
| 30/04 | Thu | +74.6 | +3.8 | +0.0 | 125.1 | 118.7 | 5.6 | Not explained by the data |
| 16/05 | Sat | +59.8 | +3.6 | +0.0 | 121.6 | 149.3 | 15.1 | Unusually large average bill |
| 25/03 | Wed | +64.6 | +3.0 | +0.0 | 107.5 | 123.4 | 5.5 | Not explained by the data |
| 26/11 | Thu | +56.6 | +2.8 | +0.0 | 150.6 | 90.0 | 5.2 | Unusually many customers |
| 10/04 | Fri | -30.6 | -2.7 | +0.0 | 110.6 | 94.4 | 4.9 | Holiday day that sold differently from the rest of the holiday window |
| 25/02 | Wed | +55.6 | +2.6 | +0.0 | 124.4 | 114.9 | 7.8 | Not explained by the data |
| 25/11 | Wed | +54.7 | +2.5 | +0.0 | 142.1 | 87.1 | 8.6 | Unusually many customers |
| 28/08 | Fri | -39.5 | -2.5 | +0.0 | 71.2 | 94.0 | 6.2 | Not explained by the data |

- 6 days above and 2 days below expectation. Bills match the ledger (within 1%) on 8 of 8 days, so these are real sales, not recording errors.
- Reasons come from fixed rules in the code and are hints only. Days the data cannot explain need the owner's knowledge.
