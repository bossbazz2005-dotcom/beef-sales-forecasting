# How did sales change after the Nong Khae branch closed (30 May)
# and the government co-payment scheme began (1 June)?
#
# Run from the repository root after notebooks/01_cleaning_and_checks.ipynb:
#   Rscript R/copayment.R
#
# Output: outputs/copayment_results.md

weekdays_order <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
dom_order <- c("01-05", "06-10", "11-15", "16-20", "21-25", "26-31")

main <- read.csv("data/processed/daily_main.csv", fileEncoding = "UTF-8-BOM")
main$date <- as.Date(main$date)
main$weekday <- factor(main$weekday, levels = weekdays_order)
main$dom_bucket <- factor(main$dom_bucket, levels = dom_order)

branches <- read.csv("data/processed/daily_sales.csv", fileEncoding = "UTF-8-BOM")
branches$date <- as.Date(branches$date)

stopifnot(
  nrow(main) == 334,
  table(branches$branch)[c("main", "kaeng_khoi", "nong_khae")] == c(334, 331, 147)
)

# Jan-May: before both events. Jun-Oct: branch closed and scheme running.
# Nov: branch still closed, scheme nearly over.
make_period <- function(month) {
  period <- ifelse(month <= 5, "Jan-May", ifelse(month <= 10, "Jun-Oct", "Nov"))
  factor(period, levels = c("Jan-May", "Jun-Oct", "Nov"))
}
main$period <- make_period(main$month)

# Kaeng Khoi gets the same calendar columns as the main branch.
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

# The same comparison after removing weekday, day-of-month and holiday effects.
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

# Results file
f1 <- function(x) formatC(x, format = "f", digits = 1)
signed <- function(x) sprintf("%+.1f", x)
with_ci <- function(e) sprintf("%s (%s to %s)", signed(e$est), signed(e$low), signed(e$high))

report <- c(
  "# Co-payment scheme results",
  "",
  "Made by `R/copayment.R`. Relative values only.",
  "",
  "The Nong Khae branch closed on 30 May. The co-payment scheme began on 1 June.",
  "",
  "## Average daily sales, Jan-May = 100",
  "",
  "| | Jan-May | Jun-Oct | Nov |",
  "|---|---|---|---|",
  sprintf(
    "| %s | 100 | %s | %s |", rownames(raw_index),
    f1(raw_index[, "Jun-Oct"]), f1(raw_index[, "Nov"])
  ),
  "",
  "## After removing calendar effects",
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
  "## Size of the closed branch",
  "",
  sprintf("- In Jan-May, Nong Khae's average daily sales were %s%% of the main branch's.", f1(nong_khae_size)),
  sprintf(
    "- The main branch's rise in Jun-Oct (%s%%) equals about %s%% of Nong Khae's old sales.",
    signed(effect_main["Jun-Oct", "est"]), f1(rise_as_nong_khae)
  ),
  "",
  "## Reading",
  "",
  "- Both events happened one day apart, so the data cannot separate them (confounding).",
  "  The rise is associated with the co-payment period; it is not shown to be caused by it.",
  sprintf(
    "- The main branch rose clearly (%s%%) while Kaeng Khoi did not (%s%%); their confidence intervals do not overlap.",
    signed(effect_main["Jun-Oct", "est"]), signed(effect_kk["Jun-Oct", "est"])
  ),
  sprintf(
    "- In November, when the scheme was nearly over but the branch was still closed, the main branch fell back to %s%%. This fits a link with the scheme better than with moved customers, but it is one month of data.",
    signed(effect_main["Nov", "est"])
  )
)

writeLines(report, "outputs/copayment_results.md")
cat(sprintf(
  "Main Jun-Oct %s%% | Kaeng Khoi %s%%\n",
  signed(effect_main["Jun-Oct", "est"]), signed(effect_kk["Jun-Oct", "est"])
))
