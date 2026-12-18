# Part 1: how sales changed after a branch closed and a co-payment scheme began.
# Part 2: days whose sales the calendar model could not explain.
#
# Run from the repository root after notebooks/01_cleaning_and_checks.ipynb:
#   Rscript R/copayment_and_anomalies.R
#
# Output: outputs/copayment_and_anomalies.md

weekdays_order <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
dom_order <- c("01-05", "06-10", "11-15", "16-20", "21-25", "26-31")

read_csv_utf8 <- function(path) read.csv(path, fileEncoding = "UTF-8-BOM")

main <- read_csv_utf8("data/processed/daily_main.csv")
main$date <- as.Date(main$date)
main <- main[order(main$date), ]
main$weekday <- factor(main$weekday, levels = weekdays_order)
main$dom_bucket <- factor(main$dom_bucket, levels = dom_order)

branches <- read_csv_utf8("data/processed/daily_sales.csv")
branches$date <- as.Date(branches$date)

bills <- read_csv_utf8("data/processed/bills.csv")
bills$date <- as.Date(bills$date)
bills <- bills[as.logical(bills$is_valid_bill), ]

stopifnot(
  nrow(main) == 334,
  table(branches$branch)[c("main", "kaeng_khoi", "nong_khae")] == c(334, 331, 147),
  nrow(bills) == 18296
)

# Jan-May: before both events. Jun-Oct: branch closed and scheme running.
# Nov: branch still closed, scheme nearly over.
make_period <- function(month) {
  period <- ifelse(month <= 5, "Jan-May", ifelse(month <= 10, "Jun-Oct", "Nov"))
  factor(period, levels = c("Jan-May", "Jun-Oct", "Nov"))
}
main$period <- make_period(main$month)


# Part 1 ------------------------------------------------------------------

calendar_cols <- c(
  "date", "weekday", "dom_bucket", "new_year", "pre_songkran", "songkran", "month", "period"
)
kaeng_khoi <- merge(
  branches[branches$branch == "kaeng_khoi", c("date", "sales")],
  main[, calendar_cols],
  by = "date"
)
nong_khae <- branches[branches$branch == "nong_khae", ]
stopifnot(max(nong_khae$date) == as.Date("2026-05-30"))

company <- aggregate(sales ~ date, data = branches, FUN = sum)
company$period <- make_period(as.integer(format(company$date, "%m")))

# Average daily sales per period, Jan-May = 100.
period_index <- function(d) {
  means <- tapply(d$sales, d$period, mean)
  means / means[["Jan-May"]] * 100
}
raw_index <- rbind(
  `Main branch` = period_index(main),
  `Kaeng Khoi` = period_index(kaeng_khoi),
  `Whole company` = period_index(company)
)

# Same comparison after removing weekday, day-of-month and holiday effects.
period_effect <- function(d) {
  fit <- lm(
    sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + period,
    data = d
  )
  base <- mean(d$sales[d$period == "Jan-May"])
  terms <- c("periodJun-Oct", "periodNov")
  ci <- confint(fit)[terms, ] / base * 100
  data.frame(
    est = coef(fit)[terms] / base * 100,
    low = ci[, 1],
    high = ci[, 2],
    row.names = c("Jun-Oct", "Nov")
  )
}
effect_main <- period_effect(main)
effect_kk <- period_effect(kaeng_khoi)

# If some Nong Khae customers moved to the main branch, how many would explain the rise?
nong_khae_size <- mean(nong_khae$sales) / mean(main$sales[main$period == "Jan-May"]) * 100
rise_as_nong_khae <- effect_main["Jun-Oct", "est"] / nong_khae_size * 100

# The text below relies on these two results.
stopifnot(
  effect_main["Jun-Oct", "low"] > effect_kk["Jun-Oct", "high"],
  effect_main["Nov", "est"] < effect_main["Jun-Oct", "est"]
)


# Part 2 ------------------------------------------------------------------

# Model B from the forecast, fitted on all days: the goal is to find odd days,
# not to forecast, so every day gets the same kind of residual.
fit_all <- lm(
  sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + copayment,
  data = main
)
main$pred <- fitted(fit_all)
main$z <- residuals(fit_all) / sd(residuals(fit_all))
main$diff_pct <- (main$sales / main$pred - 1) * 100
main$z_prev <- c(NA, head(main$z, -1))
main$z_next <- c(tail(main$z, -1), NA)

# Bill details per day, to suggest possible reasons.
per_day <- do.call(data.frame, aggregate(
  amount ~ date,
  data = bills,
  FUN = function(x) c(total = sum(x), n = length(x), max = max(x))
))
names(per_day) <- c("date", "bill_total", "n_bills", "max_bill")
main <- merge(main, per_day, by = "date", all.x = TRUE)
main <- main[order(main$date), ]

main$has_bills <- !is.na(main$n_bills)
main$recon_pct <- (main$bill_total / main$sales - 1) * 100
main$avg_bill <- main$bill_total / main$n_bills
month_mean <- function(x) ave(x, main$month, FUN = function(v) mean(v, na.rm = TRUE))
main$bills_index <- main$n_bills / month_mean(main$n_bills) * 100
main$avg_bill_index <- main$avg_bill / month_mean(main$avg_bill) * 100
main$max_bill_share <- main$max_bill / main$bill_total * 100

z_limit <- 2.5
unusual <- main[abs(main$z) > z_limit, ]
unusual <- unusual[order(-abs(unusual$z)), ]

holiday_dates <- main$date[main$new_year == 1 | main$pre_songkran == 1 | main$songkran == 1]
change_dates <- as.Date(c("2026-05-30", "2026-06-01", "2026-10-31", "2026-11-01"))
is_near <- function(day, dates, days = 2) any(abs(as.numeric(day - dates)) <= days)

# Rule-based hints from the data only; they are not confirmed causes.
possible_reason <- function(r) {
  reasons <- character()
  bills_match <- r$has_bills && abs(r$recon_pct) <= 1

  if (!r$has_bills) {
    reasons <- c(reasons, "No bill data for this day")
  } else {
    if (abs(r$recon_pct) > 1) {
      reasons <- c(reasons, sprintf("Bills differ from ledger by %+.1f%%: possible recording error", r$recon_pct))
    }
    if (r$bills_index >= 130) reasons <- c(reasons, "Unusually many customers")
    if (r$bills_index <= 70) reasons <- c(reasons, "Unusually few customers")
    if (r$avg_bill_index >= 130) reasons <- c(reasons, "Unusually large average bill")
    if (r$avg_bill_index <= 70) reasons <- c(reasons, "Unusually small average bill")
    if (r$max_bill_share >= 20) reasons <- c(reasons, "One large bill (possible bulk order)")
  }

  # A swap between days only makes sense if the bills do not confirm the ledger.
  opposite <- function(z) !is.na(z) && abs(z) > 1.5 && sign(z) != sign(r$z)
  if ((opposite(r$z_prev) || opposite(r$z_next)) && !bills_match) {
    reasons <- c(reasons, "Next to a day that is unusual the other way: possibly booked on the wrong day")
  }

  if (r$new_year == 1 || r$pre_songkran == 1 || r$songkran == 1) {
    reasons <- c(reasons, "Holiday day that sold differently from the rest of the holiday window")
  } else if (is_near(r$date, holiday_dates)) {
    reasons <- c(reasons, "Near New Year or Songkran")
  }
  if (is_near(r$date, change_dates)) {
    reasons <- c(reasons, "Near the branch closure or the start/end of the scheme")
  }

  if (length(reasons) == 0) reasons <- "Not explained by the data"
  paste(reasons, collapse = "; ")
}
unusual$reason <- vapply(seq_len(nrow(unusual)), function(k) possible_reason(unusual[k, ]), "")


# Results file ------------------------------------------------------------

f1 <- function(x) ifelse(is.na(x), "-", formatC(x, format = "f", digits = 1))
signed <- function(x) ifelse(is.na(x), "-", sprintf("%+.1f", x))
with_ci <- function(e) sprintf("%s (%s to %s)", signed(e$est), signed(e$low), signed(e$high))

n_match <- sum(unusual$has_bills & abs(unusual$recon_pct) <= 1, na.rm = TRUE)

report <- c(
  "# Co-payment scheme and unusual days",
  "",
  "Made by `R/copayment_and_anomalies.R`. Relative values only.",
  "",
  "## 1. Sales after the Nong Khae branch closed (30 May) and the co-payment scheme began (1 June)",
  "",
  "### Average daily sales, Jan-May = 100",
  "",
  "| | Jan-May | Jun-Oct | Nov |",
  "|---|---|---|---|",
  sprintf(
    "| %s | 100 | %s | %s |", rownames(raw_index),
    f1(raw_index[, "Jun-Oct"]), f1(raw_index[, "Nov"])
  ),
  "",
  "### After removing calendar effects",
  "",
  "`lm(sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + period)`, one model per branch.",
  "Change vs Jan-May in % of Jan-May average sales, with 95% confidence interval.",
  "",
  "| Branch | Jun-Oct | Nov | Days |",
  "|---|---|---|---|",
  sprintf(
    "| Main branch | %s | %s | %d |",
    with_ci(effect_main["Jun-Oct", ]), with_ci(effect_main["Nov", ]), nrow(main)
  ),
  sprintf(
    "| Kaeng Khoi | %s | %s | %d |",
    with_ci(effect_kk["Jun-Oct", ]), with_ci(effect_kk["Nov", ]), nrow(kaeng_khoi)
  ),
  "",
  "### Size of the closed branch",
  "",
  sprintf("- In Jan-May, Nong Khae's average daily sales were **%s%%** of the main branch's.", f1(nong_khae_size)),
  sprintf(
    "- The main branch's rise in Jun-Oct (%s%%) equals about **%s%%** of Nong Khae's old sales.",
    signed(effect_main["Jun-Oct", "est"]), f1(rise_as_nong_khae)
  ),
  "",
  "### Reading",
  "",
  "- Both events happened one day apart, so the data cannot separate them (confounding).",
  "  The rise is **associated with** the co-payment period; it is not shown to be **caused** by it.",
  sprintf(
    "- The main branch rose clearly (%s%%) while Kaeng Khoi did not (%s%%); their confidence intervals do not overlap.",
    signed(effect_main["Jun-Oct", "est"]), signed(effect_kk["Jun-Oct", "est"])
  ),
  sprintf(
    "- In November, when the scheme was nearly over but the branch was still closed, the main branch fell back to %s%%. This fits a link with the scheme better than with moved customers, but it is one month of data.",
    signed(effect_main["Nov", "est"])
  ),
  "",
  "## 2. Unusual days (main branch)",
  "",
  sprintf(
    "Model B fitted on all %d days; a day is unusual when |residual| > %s x SD. Result: **%d days**.",
    nrow(main), z_limit, nrow(unusual)
  ),
  "",
  "- **vs model**: actual sales vs the model's expectation (%)",
  "- **Bills vs ledger**: difference between the two records (%; 0 = match)",
  "- **Bills / Avg bill**: vs the average day of the same month (= 100)",
  "- **Largest bill**: the day's biggest bill as % of the day's bills",
  "",
  "| Date | Day | vs model (%) | z | Bills vs ledger (%) | Bills | Avg bill | Largest bill (%) | Possible reason |",
  "|---|---|---|---|---|---|---|---|---|",
  sprintf(
    "| %s | %s | %s | %s | %s | %s | %s | %s | %s |",
    format(unusual$date, "%d/%m"), unusual$weekday, signed(unusual$diff_pct), signed(unusual$z),
    signed(unusual$recon_pct), f1(unusual$bills_index), f1(unusual$avg_bill_index),
    f1(unusual$max_bill_share), unusual$reason
  ),
  "",
  sprintf(
    "- %d days above and %d days below expectation. Bills match the ledger (within 1%%) on %d of %d days, so these are real sales, not recording errors.",
    sum(unusual$z > 0), sum(unusual$z < 0), n_match, nrow(unusual)
  ),
  "- Reasons come from fixed rules in the code and are hints only. Days the data cannot explain need the owner's knowledge."
)

writeLines(report, "outputs/copayment_and_anomalies.md")
cat(sprintf(
  "Main Jun-Oct %s%% | Kaeng Khoi %s%% | unusual days %d\n",
  signed(effect_main["Jun-Oct", "est"]), signed(effect_kk["Jun-Oct", "est"]), nrow(unusual)
))
