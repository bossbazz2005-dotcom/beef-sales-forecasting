# Sales Analysis and Forecasting for a Beef Shop

This project uses real sales records from my family's beef shop in Saraburi, Thailand (January–November 2026). The goal is to see which days sell more, and to test if daily sales can be forecast.

## Data

- 25 Excel files, typed by hand: daily bills and the shop's accounting book
- After cleaning: 18,296 bills on 315 days
- Daily totals from the two sources match on 93.3% of days
- The data is private, so it is not in this repo. Results are shown as an index or %.

## Results

- Saturday is the best day, 18% above average.

  <img src="outputs/figures/02_weekday.png" alt="Sales by day of week" width="450">

- The two days before Songkran sold 74% and 82% more than an average April day.
- Main branch sales were 12.7% higher in June–October than in January–May, after adjusting for calendar effects. Another branch closed and a government co-payment scheme started at almost the same time, so I cannot say which one caused it.
- A linear regression model had 6.1% lower error than a simple baseline. This small gain depends on knowing that the co-payment scheme was almost over in November. Without this, the gain was only about 0.5%.

More charts are in [notebooks/02_eda.ipynb](notebooks/02_eda.ipynb).

## What the shop could do

- Prepare more stock for Friday to Sunday, and for the two days before Songkran.
- Order a little less on days 16–25 of the month, when sales are 6–8% below average.

## Tools

Python (pandas, Matplotlib) for cleaning and charts. R (lm, ggplot2) for the model.

## Files

- `src/`: data cleaning (Python)
- `notebooks/`: data checks and charts (Python)
- `R/`: forecast model and co-payment analysis
- `outputs/`: charts and result tables
