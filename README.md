# Sales Analysis and Forecasting for a Beef Shop

## What I did

My family has a small beef shop in Saraburi, Thailand. I used the shop's sales records from January to November 2026.
I cleaned the data with Python (pandas), looked for sales patterns, and built a simple forecast model in R.

## Data

- 12 Excel files of daily bills from the main branch. One row is one bill.
- 13 Excel files of the shop's accounting book. I used only the sales lines.
- After cleaning: 18,296 bills on 315 days, and daily sales for 334 days.
- The files were typed by hand, so I fixed dates, extra tables, empty sheets and one duplicated day.
- I checked the bills against the accounting book. They match on 294 of 315 days (93.3%).
- The data is private, so it is not here. All results use an index (average = 100) or percentages.

## What I found

1. Saturday is the best day. It is 18% above the month average. Monday to Thursday are about 8% below.
   Days 1–5 of the month are 6% above average, and days 16–20 are 8% below.
2. The two days before Songkran (11–12 April) sold 74% and 82% more than a normal April day.
3. After a nearby branch closed and a government co-payment scheme started in June, the main branch sold 12.7% more than in January–May.
   The two events started one day apart, so I cannot say which one caused it.
4. Chut lap (larb set) is the top product. It is in 37.5% of all bills.

![Sales by day of week](outputs/figures/02_weekday.png)

## Forecasting

I used linear regression in R with the weekday, day of month, holidays and the co-payment period.
I compared it with a simple baseline: the average of the same weekday in the last 4 weeks.
I chose the model with July–September data, and I tested it only once on October–November.

| Test: October–November | MAPE |
|---|---|
| Baseline | 17.4% |
| My model | 16.2% |

The model's average error is 6.1% lower than the baseline. This is a small gain.
Daily sales in a small shop change a lot because of things I do not have in the data, like events and weather.

![Forecast vs actual](outputs/figures/07_forecast_vs_actual.png)

## Limitations

- Only 11 months from one shop. Songkran and New Year happen only once in the data.
- There is no weight, price or customer data.
- Many bills have several products in one cell, so I cannot split sales by product.

## How to run

1. Put the private raw files in `data/raw/sales/` and `data/raw/ledger/`, then `pip install -r requirements.txt`
2. Run `notebooks/01_cleaning_and_checks.ipynb`, then `notebooks/02_eda.ipynb`
3. From the main folder: `Rscript R/forecast_model.R` and `Rscript R/copayment_and_anomalies.R`

I used Claude Code (an AI assistant) to help write the code. The analysis decisions and checks are my own.

## สรุปภาษาไทย

โปรเจกต์นี้ใช้ข้อมูลยอดขายจริงของร้านเนื้อวัวของครอบครัวในสระบุรี (ม.ค.–พ.ย. 2026) ทำความสะอาดข้อมูลที่พิมพ์ด้วยมือ หาแพทเทิร์นยอดขาย และสร้างโมเดลพยากรณ์ยอดรายวัน

ผลที่พบ: วันเสาร์ขายดีที่สุด ต้นเดือนขายดีกว่ากลางเดือน และสองวันก่อนสงกรานต์ขายดีกว่าวันปกติมาก โมเดลทายพลาดน้อยกว่าวิธีง่ายๆ 6.1%

เครื่องมือ: Python (pandas, NumPy, Matplotlib), R (lm, ggplot2) และ Git
