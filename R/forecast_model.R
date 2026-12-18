# Daily sales forecast for the main branch: linear models vs a naive baseline.
#
# Run from the repository root after notebooks/01_cleaning_and_checks.ipynb:
#   Rscript R/forecast_model.R
#
# Output: outputs/model_results.md, outputs/figures/07_forecast_vs_actual.png

library(ggplot2)

invisible(Sys.setlocale("LC_TIME", "C"))  # English month names on the chart

weekdays_order <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
dom_order <- c("01-05", "06-10", "11-15", "16-20", "21-25", "26-31")

sales <- read.csv("data/processed/daily_main.csv", fileEncoding = "UTF-8-BOM")
sales$date <- as.Date(sales$date)
sales <- sales[order(sales$date), ]
sales$weekday <- factor(sales$weekday, levels = weekdays_order)
sales$dom_bucket <- factor(sales$dom_bucket, levels = dom_order)

stopifnot(
  nrow(sales) == 334,
  all(diff(sales$date) == 1),
  all(sales$sales > 0),
  !anyNA(sales$weekday),
  !anyNA(sales$dom_bucket)
)

# Baseline: mean of the same weekday over the previous four weeks.
# There are no missing days, so a lag in rows is a lag in days.
lag_rows <- function(x, k) c(rep(NA, k), head(x, -k))
sales$baseline <- (lag_rows(sales$sales, 7) + lag_rows(sales$sales, 14) +
  lag_rows(sales$sales, 21) + lag_rows(sales$sales, 28)) / 4

mae <- function(actual, pred) mean(abs(actual - pred))
mape <- function(actual, pred) mean(abs(actual - pred) / actual) * 100

# Time-based split. The test months are used once, after the model is chosen.
train <- sales[sales$month <= 6, ]
validate <- sales[sales$month %in% 7:9, ]
train_final <- sales[sales$month <= 9, ]
test <- sales[sales$month >= 10, ]
stopifnot(nrow(train) == 181, nrow(validate) == 92, nrow(test) == 61)

formulas <- list(
  A = sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran,
  B = sales ~ weekday + dom_bucket + new_year + pre_songkran + songkran + copayment
)
# nong_khae_closed is left out: the branch closed one day before the scheme
# started, so the two flags are almost collinear.

# Model selection: lowest validation MAPE, a rule fixed before running.
validation <- data.frame(
  method = c("Baseline", "A", "B"),
  mape = NA_real_,
  mae_pct = NA_real_
)
baseline_mae <- mae(validate$sales, validate$baseline)
validation[1, c("mape", "mae_pct")] <- c(mape(validate$sales, validate$baseline), 100)
for (name in names(formulas)) {
  pred <- predict(lm(formulas[[name]], data = train), newdata = validate)
  row <- validation$method == name
  validation$mape[row] <- mape(validate$sales, pred)
  validation$mae_pct[row] <- mae(validate$sales, pred) / baseline_mae * 100
}
candidates <- validation[validation$method != "Baseline", ]
chosen <- candidates$method[which.min(candidates$mape)]

# Refit on January-September and test once on October-November.
fit <- lm(formulas[[chosen]], data = train_final)
test$pred <- predict(fit, newdata = test)

score <- function(d, label) {
  data.frame(
    period = label,
    days = nrow(d),
    baseline_mape = mape(d$sales, d$baseline),
    model_mape = mape(d$sales, d$pred),
    mae_pct = mae(d$sales, d$pred) / mae(d$sales, d$baseline) * 100
  )
}
test_scores <- rbind(
  score(test, "Oct-Nov"),
  score(test[test$month == 10, ], "Oct"),
  score(test[test$month == 11, ], "Nov")
)

# Extra check: copayment = 0 in November was decided after looking at the
# November data. Here November is set to 1, as if I did not know that the
# scheme was almost over. This check is not used to choose or change the model.
test_nov1 <- test
test_nov1$copayment[test_nov1$month == 11] <- 1
test_nov1$pred <- predict(fit, newdata = test_nov1)
check_scores <- rbind(
  score(test, "November = 0 (main result)"),
  score(test_nov1, "November = 1 (extra check)")
)

# Coefficients as % of average daily sales, so no amounts are shown.
average_sales <- mean(train_final$sales)
effects <- coef(fit)[-1] / average_sales * 100

# Chart: actual vs forecast in the test period, Jan-Sep average = 100.
series_names <- c(
  "Actual",
  paste("Model", chosen),
  "Baseline (same weekday, last 4 weeks)"
)
plot_data <- data.frame(
  date = rep(test$date, 3),
  value = c(test$sales, test$pred, test$baseline),
  series = factor(rep(series_names, each = nrow(test)), levels = series_names)
)
plot_data$index <- plot_data$value / average_sales * 100

chart <- ggplot(plot_data, aes(x = date, y = index, colour = series)) +
  geom_hline(yintercept = 100, colour = "grey70", linetype = "dashed") +
  geom_line(linewidth = 0.7) +
  geom_point(data = plot_data[plot_data$series == "Actual", ], size = 1.2) +
  scale_colour_manual(values = c("black", "#0072B2", "#E69F00")) +
  scale_x_date(date_breaks = "1 week", date_labels = "%d %b") +
  labs(
    title = "Main branch daily sales: forecast vs actual (test period Oct-Nov)",
    subtitle = "Index: average daily sales Jan-Sep = 100",
    x = NULL,
    y = "Sales index",
    colour = NULL
  ) +
  theme_minimal(base_size = 11) +
  theme(legend.position = "bottom")

ggsave(
  "outputs/figures/07_forecast_vs_actual.png", chart,
  width = 9, height = 5, dpi = 150, bg = "white"
)

# The text in the results file relies on this result.
stopifnot(check_scores$model_mape[2] > check_scores$baseline_mape[2])

# Results file
f1 <- function(x) formatC(x, format = "f", digits = 1)
term_labels <- c(
  weekdayTue = "Tuesday", weekdayWed = "Wednesday", weekdayThu = "Thursday",
  weekdayFri = "Friday", weekdaySat = "Saturday", weekdaySun = "Sunday",
  `dom_bucket06-10` = "Days 6-10", `dom_bucket11-15` = "Days 11-15",
  `dom_bucket16-20` = "Days 16-20", `dom_bucket21-25` = "Days 21-25",
  `dom_bucket26-31` = "Days 26-31", new_year = "1-2 January",
  pre_songkran = "10-12 April (before Songkran)", songkran = "13-18 April (Songkran)",
  copayment = "Co-payment period (Jun-Oct)"
)
method_labels <- c(
  Baseline = "Baseline (same weekday, last 4 weeks)",
  A = "Model A: calendar",
  B = "Model B: calendar + co-payment period"
)

report <- c(
  "# Forecasting results",
  "",
  "Made by `R/forecast_model.R`. Target: daily sales of the main branch (ledger), January-November 2026.",
  "MAE is shown as % of the baseline MAE, so below 100 means better than the baseline.",
  "",
  "## Model selection (train Jan-Jun, validate Jul-Sep)",
  "",
  "| Method | MAPE (%) | MAE as % of baseline |",
  "|---|---|---|",
  sprintf("| %s | %s | %s |", method_labels[validation$method], f1(validation$mape), f1(validation$mae_pct)),
  "",
  paste0("Rule fixed before running: choose the lowest validation MAPE. Chosen: **Model ", chosen, "**."),
  "",
  "## Final test (refit on Jan-Sep, tested once on Oct-Nov)",
  "",
  "| Period | Days | Baseline MAPE (%) | Model MAPE (%) | Model MAE as % of baseline |",
  "|---|---|---|---|---|",
  sprintf(
    "| %s | %d | %s | %s | %s |", test_scores$period, test_scores$days,
    f1(test_scores$baseline_mape), f1(test_scores$model_mape), f1(test_scores$mae_pct)
  ),
  "",
  "## Extra check: what if the November change was not known?",
  "",
  "The main result sets the co-payment flag to 0 in November. I decided this after looking at the November data,",
  "which showed that the scheme was almost over. A real forecast made at the end of September would not have this information.",
  "So I ran the same model again with the flag set to 1 in November. I did not use this check to choose or change the model.",
  "",
  "| Co-payment flag | Baseline MAPE (%) | Model MAPE (%) | Model MAE as % of baseline |",
  "|---|---|---|---|",
  sprintf(
    "| %s | %s | %s | %s |", check_scores$period,
    f1(check_scores$baseline_mape), f1(check_scores$model_mape), f1(check_scores$mae_pct)
  ),
  "",
  sprintf(
    "Without the November information, the gain in MAE falls from %s%% to %s%%, and the model's MAPE is higher than the baseline's.",
    f1(100 - check_scores$mae_pct[1]), f1(100 - check_scores$mae_pct[2])
  ),
  "",
  "## Effects in the final model",
  "",
  "% of average daily sales (Jan-Sep). Reference: Monday, days 1-5, a normal day.",
  "",
  "| Term | Effect (%) |",
  "|---|---|",
  sprintf("| %s | %s |", term_labels[names(effects)], f1(effects)),
  "",
  "## Notes",
  "",
  "- The co-payment term shows an association, not a causal effect: a nearby branch closed one day before the scheme started.",
  "- The branch-closure flag is not in the model: it starts one day before the co-payment flag, so the two are almost collinear.",
  "- The baseline uses the latest actual sales; the model uses the calendar and the co-payment flag, so it also needs to know if the scheme is still running."
)

writeLines(report, "outputs/model_results.md")
cat(sprintf(
  "Chosen model %s | test MAPE %s%% vs baseline %s%% | MAE %s%% of baseline\n",
  chosen, f1(test_scores$model_mape[1]), f1(test_scores$baseline_mape[1]), f1(test_scores$mae_pct[1])
))
