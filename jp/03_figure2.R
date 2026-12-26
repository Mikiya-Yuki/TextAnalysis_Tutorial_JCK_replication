#!/usr/bin/env Rscript
# ============================================================
# Step 3: Figure 2 (PM mean LSS scores with speech-level 95% intervals)
# ============================================================
# The DFM comes from step 1 of the same run, and the point estimates are
# checked against the baseline of step 2 of the same run. A PDF version of
# the figure is also written.
#
# Output (output/jp/):
#   figure2_lss.png  (2598 x 2010 px, 300 dpi, ragg; as in the paper)
#   figure2_lss.pdf  (same size, cairo_pdf)
#   lss_figure2_speech_level_intervals.csv
#   figure2_values.csv  (key values: PM order, n of PMs)
# ============================================================

suppressPackageStartupMessages({
  library(quanteda)
  library(quanteda.textmodels)
  library(LSX)
  library(readr)
  library(dplyr)
  library(ggplot2)
  library(ragg)
})
source(file.path("jp", "config.R"))
started <- Sys.time()
set.seed(RANDOM_SEED)

if (!file.exists(JP_PREP_PATH)) stop("Run jp/01_preprocess.R first (or jp/run_jp.R).")
message("[3] 図2 を作成...")
prep <- readRDS(JP_PREP_PATH)
df <- prep$df
corp_sent <- prep$corp_sent
dfmat_sent <- prep$dfmat_sent

seeds_economy <- build_seeds(seed_reform, seed_stimulus)

tmod_lss_economy <- textmodel_lss(
  dfmat_sent,
  seeds = seeds_economy,
  k = LSS_K,
  cache = TRUE
)
dfmat_doc <- dfm_group(dfmat_sent, groups = docid(corp_sent))
pred_economy <- predict(tmod_lss_economy, newdata = dfmat_doc)
results_df <- data.frame(
  speechID = names(pred_economy),
  fit_economy = as.numeric(pred_economy),
  row.names = NULL
)
metadata_df <- df %>% select(speechID, speaker)
dat <- left_join(results_df, metadata_df, by = "speechID") %>%
  filter(!is.na(fit_economy))

speakers_to_plot <- docvars(corp_sent) %>%
  count(speaker, name = "sentence_count") %>%
  filter(sentence_count >= MIN_SENT_COUNT)
dat_summary <- dat %>%
  filter(speaker %in% speakers_to_plot$speaker) %>%
  group_by(speaker) %>%
  summarise(
    n = n(),
    mean_score = mean(fit_economy, na.rm = TRUE),
    se = sd(fit_economy, na.rm = TRUE) / sqrt(n),
    interval_lower = mean_score - SPEECH_INTERVAL_Z * se,
    interval_upper = mean_score + SPEECH_INTERVAL_Z * se,
    .groups = "drop"
  )

# The plotted point estimates must equal the baseline PM scores of step 2.
step2 <- read_csv(jp_out("lss_seed_subsampling.csv"), show_col_types = FALSE) %>%
  select(speaker, step2_base_mean = base_mean)
comparison <- inner_join(dat_summary, step2, by = "speaker")
if (nrow(comparison) != nrow(dat_summary)) {
  stop("The step-2 baseline does not cover every Figure 2 speaker")
}
max_abs_difference <- max(
  abs(comparison$mean_score - comparison$step2_base_mean),
  na.rm = TRUE
)
if (max_abs_difference > 1e-10) {
  stop(sprintf("Figure 2 point estimates differ from step 2: max |difference| = %.12g", max_abs_difference))
}

write_csv(dat_summary, jp_out("lss_figure2_speech_level_intervals.csv"))

p_mean_scores <- ggplot(
  dat_summary,
  aes(x = reorder(speaker, mean_score), y = mean_score)
) +
  geom_hline(yintercept = 0, linetype = "dashed", color = "gray50") +
  geom_errorbar(
    aes(ymin = interval_lower, ymax = interval_upper),
    width = 0.25,
    color = "gray30",
    linewidth = 0.8
  ) +
  geom_point(size = 4, color = "black", fill = "white", shape = 21, stroke = 1) +
  coord_flip() +
  labs(
    title = "国会議事録にみる歴代内閣総理大臣の経済政策",
    subtitle = "（平均スコアと発言単位スコアの標準誤差に基づく95%区間）",
    x = "発言者",
    y = "LSSスコア (負: 財政出動寄り ⇔ 正: 構造改革寄り)",
    caption = "※発言センテンス数が200以上の発言者のみ対象"
  ) +
  theme_minimal(base_family = font_family_ja) +
  theme(
    plot.title = element_text(hjust = 0.5, size = 16),
    plot.subtitle = element_text(hjust = 0.5, size = 12),
    axis.text.y = element_text(size = 10)
  )

FIG_W_PX <- 2598
FIG_H_PX <- 2010
FIG_RES <- 300
ragg::agg_png(
  jp_out("figure2_lss.png"),
  width = FIG_W_PX,
  height = FIG_H_PX,
  units = "px",
  res = FIG_RES
)
print(p_mean_scores)
invisible(dev.off())

grDevices::cairo_pdf(
  jp_out("figure2_lss.pdf"),
  width = FIG_W_PX / FIG_RES,
  height = FIG_H_PX / FIG_RES,
  family = font_family_ja
)
print(p_mean_scores)
invisible(dev.off())

message(sprintf(
  "   図2: %d 人; 点推定と step 2 の差の最大値 = %.3g",
  nrow(dat_summary), max_abs_difference
))

# PM order as displayed in the figure (top = highest score)
fig_order <- dat_summary %>% arrange(desc(mean_score)) %>% pull(speaker)
write_kv(list(
  jp.fig2_n_pm = nrow(dat_summary),
  jp.fig2_order = paste(fig_order, collapse = ">")
), jp_out("figure2_values.csv"))

log_step("03_figure2", started)
