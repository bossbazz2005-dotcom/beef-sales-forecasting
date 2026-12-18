# Co-payment scheme results

Made by `R/copayment.R`. Relative values only.

The Nong Khae branch closed on 30 May. The co-payment scheme began on 1 June.

## Average daily sales, Jan-May = 100

| | Jan-May | Jun-Oct | Nov |
|---|---|---|---|
| Main branch | 100 | 111.3 | 103.4 |
| Kaeng Khoi | 100 | 96.3 | 99.4 |
| Whole company | 100 | 81.7 | 78.4 |

## After removing calendar effects

`lm(sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + period)`, one model per branch.
Change vs Jan-May in % of Jan-May average sales, with 95% confidence interval.

| Branch | Jun-Oct | Nov | Days |
|---|---|---|---|
| Main branch | +12.7 (+8.4 to +17.1) | +4.8 (-2.7 to +12.3) | 334 |
| Kaeng Khoi | -3.3 (-9.3 to +2.7) | -0.1 (-10.4 to +10.2) | 331 |

## Size of the closed branch

- In Jan-May, Nong Khae's average daily sales were 47.4% of the main branch's.
- The main branch's rise in Jun-Oct (+12.7%) equals about 26.9% of Nong Khae's old sales.

## Reading

- Both events happened one day apart, so the data cannot separate them (confounding).
  The rise is associated with the co-payment period; it is not shown to be caused by it.
- The main branch rose clearly (+12.7%) while Kaeng Khoi did not (-3.3%); their confidence intervals do not overlap.
- In November, when the scheme was nearly over but the branch was still closed, the main branch fell back to +4.8%. This fits a link with the scheme better than with moved customers, but it is one month of data.
