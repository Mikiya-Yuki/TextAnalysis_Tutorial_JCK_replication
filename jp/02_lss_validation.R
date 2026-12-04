#!/usr/bin/env Rscript
# ============================================================
# Step 2: LSS baseline and validation (Appendix 1)
# ============================================================
# The DFM comes from step 1 of the same run, and all outputs go to output/jp/.
#
#   A: polarity words with the highest/lowest scores (face validity)
#   B: seed-word leave-one-out (28 models)
#   C: seed-word subsampling (100 runs, 11 of 14 words per pole)
#   D: split-half reliability
#
# Output (output/jp/):
#   lss_top_polarity_words.csv
#   lss_seed_loo.csv
#   lss_seed_loo_speaker_scores.csv (PM scores and ranks of every LOO model)
#   lss_seed_subsampling.csv / lss_seed_subsampling_runs.csv
#   lss_split_half.csv
#   lss_validation_summary.txt, lss_validation_values.csv
# ============================================================

suppressPackageStartupMessages({
  library(quanteda)
  library(quanteda.textmodels)
  library(LSX)
  library(readr)
  library(dplyr)
  library(stringr)
})
source(file.path("jp", "config.R"))
started <- Sys.time()
set.seed(RANDOM_SEED)

if (!file.exists(JP_PREP_PATH)) stop("Run jp/01_preprocess.R first (or jp/run_jp.R).")
message("[2] 前処理済みの DFM を読み込み (同じ実行の step 1 の出力)...")
prep <- readRDS(JP_PREP_PATH)
df <- prep$df
corp_sent <- prep$corp_sent
dfmat_sent <- prep$dfmat_sent

seeds_baseline <- build_seeds(seed_reform, seed_stimulus)

# 200文以上のPMを固定セットとして決定
speakers_keep <- docvars(corp_sent) %>%
  count(speaker, name = "sentence_count") %>%
  filter(sentence_count >= MIN_SENT_COUNT) %>%
  pull(speaker)
message(sprintf("   対象PM数 (≥%d文): %d", MIN_SENT_COUNT, length(speakers_keep)))

# ============================================================
# ベースライン LSS
# ============================================================
message("   ベースライン LSS モデルを学習...")
tmod_base <- textmodel_lss(dfmat_sent, seeds = seeds_baseline, k = LSS_K, cache = TRUE)
pm_base <- compute_pm_scores(tmod_base, dfmat_sent, corp_sent, df) %>%
  filter(speaker %in% speakers_keep) %>%
  arrange(desc(mean_score))

# ============================================================
# 実験A: Polarity 上位語 Face Validity
# ============================================================
message("   実験A: Polarity 上位語 Face Validity...")
coefs <- sort(coef(tmod_base), decreasing = TRUE)
top_reform <- head(coefs, N_TOP_WORDS)
top_stimulus <- tail(coefs, N_TOP_WORDS)

face_validity_df <- data.frame(
  rank = seq_len(N_TOP_WORDS),
  reform_word = names(top_reform),
  reform_score = round(as.numeric(top_reform), 4),
  stimulus_word = rev(names(top_stimulus)),
  stimulus_score = round(rev(as.numeric(top_stimulus)), 4)
)
face_validity_df$reform_is_seed <- face_validity_df$reform_word %in% seed_reform
face_validity_df$stimulus_is_seed <- face_validity_df$stimulus_word %in% seed_stimulus

write_csv(face_validity_df, jp_out("lss_top_polarity_words.csv"))

# ============================================================
# 実験B: Leave-One-Out 感度分析
# ============================================================
message("   実験B: Seed 語 Leave-One-Out 感度分析...")

all_seeds <- c(
  lapply(seq_along(seed_reform),   function(i) list(pole="reform",   dropped=seed_reform[i],   r=seed_reform[-i], s=seed_stimulus)),
  lapply(seq_along(seed_stimulus), function(i) list(pole="stimulus", dropped=seed_stimulus[i], r=seed_reform,     s=seed_stimulus[-i]))
)

loo_correlations <- numeric(length(all_seeds))
loo_records <- list()
loo_scores <- list(pm_base %>% mutate(pole = "baseline", dropped_seed = "none"))
for (i in seq_along(all_seeds)) {
  cfg <- all_seeds[[i]]
  seeds_i <- build_seeds(cfg$r, cfg$s)
  tmod_i <- tryCatch(
    textmodel_lss(dfmat_sent, seeds = seeds_i, k = LSS_K, cache = TRUE),
    error = function(e) NULL
  )
  if (is.null(tmod_i)) {
    loo_correlations[i] <- NA_real_
    next
  }
  pm_i <- compute_pm_scores(tmod_i, dfmat_sent, corp_sent, df) %>%
    filter(speaker %in% speakers_keep)
  merged <- inner_join(pm_base %>% select(speaker, base = mean_score),
                       pm_i    %>% select(speaker, drop = mean_score),
                       by = "speaker")
  rho <- suppressWarnings(cor(merged$base, merged$drop, method = "spearman"))
  loo_correlations[i] <- rho
  loo_records[[i]] <- data.frame(
    pole = cfg$pole,
    dropped_seed = cfg$dropped,
    spearman_rho = round(rho, 4),
    spearman_rho_unrounded = rho
  )
  loo_scores[[length(loo_scores) + 1]] <- pm_i %>% mutate(pole = cfg$pole, dropped_seed = cfg$dropped)
  if (i %% 5 == 0) message(sprintf("   LOO %d/%d 完了", i, length(all_seeds)))
}
loo_df <- bind_rows(loo_records)
write_csv(loo_df, jp_out("lss_seed_loo.csv"))
# PM scores and ranks (1 = highest score among the plotted PMs) of the
# baseline and of every LOO model
loo_speaker_scores <- bind_rows(loo_scores) %>%
  group_by(pole, dropped_seed) %>%
  mutate(rank = rank(-mean_score, ties.method = "min")) %>%
  ungroup() %>%
  select(pole, dropped_seed, speaker, n, mean_score, rank)
write_csv(loo_speaker_scores, jp_out("lss_seed_loo_speaker_scores.csv"))

# Summary statistics (computed from the rounded column); the unrounded
# versions go to lss_validation_values.csv.
loo_summary <- list(
  min = min(loo_df$spearman_rho, na.rm = TRUE),
  median = median(loo_df$spearman_rho, na.rm = TRUE),
  mean = mean(loo_df$spearman_rho, na.rm = TRUE),
  max = max(loo_df$spearman_rho, na.rm = TRUE)
)
message(sprintf("   LOO Spearman ρ: min=%.4f, median=%.4f, mean=%.4f, max=%.4f",
                loo_summary$min, loo_summary$median, loo_summary$mean, loo_summary$max))

# ============================================================
# 実験C: Seed Subsampling 感度分析
# ============================================================
message(sprintf("   実験C: Seed Subsampling (N=%d)...", N_SUBSAMPLES))

set.seed(RANDOM_SEED)
n_r <- length(seed_reform)
n_s <- length(seed_stimulus)
k_r <- max(2, floor(SEED_SUBSAMPLE_FRAC * n_r))
k_s <- max(2, floor(SEED_SUBSAMPLE_FRAC * n_s))

subsample_matrix <- matrix(NA_real_, nrow = N_SUBSAMPLES, ncol = length(speakers_keep))
colnames(subsample_matrix) <- speakers_keep
subsample_seeds <- character(N_SUBSAMPLES)

for (b in 1:N_SUBSAMPLES) {
  r_sub <- sample(seed_reform,   k_r, replace = FALSE)
  s_sub <- sample(seed_stimulus, k_s, replace = FALSE)
  subsample_seeds[b] <- paste(paste(r_sub, collapse = " "), "|", paste(s_sub, collapse = " "))
  seeds_b <- build_seeds(r_sub, s_sub)
  tmod_b <- tryCatch(
    textmodel_lss(dfmat_sent, seeds = seeds_b, k = LSS_K, cache = TRUE),
    error = function(e) NULL
  )
  if (is.null(tmod_b)) next
  pm_b <- compute_pm_scores(tmod_b, dfmat_sent, corp_sent, df) %>%
    filter(speaker %in% speakers_keep)
  idx <- match(colnames(subsample_matrix), pm_b$speaker)
  subsample_matrix[b, ] <- pm_b$mean_score[idx]
  if (b %% 50 == 0) message(sprintf("   Subsampling %d/%d 完了", b, N_SUBSAMPLES))
}

subsample_summary <- data.frame(
  speaker = speakers_keep,
  subsample_mean = apply(subsample_matrix, 2, mean, na.rm = TRUE),
  interval_lower = apply(subsample_matrix, 2, quantile, probs = SUBSAMPLE_INTERVAL_PROBS[1], na.rm = TRUE),
  interval_upper = apply(subsample_matrix, 2, quantile, probs = SUBSAMPLE_INTERVAL_PROBS[2], na.rm = TRUE)
) %>%
  left_join(pm_base %>% select(speaker, base_mean = mean_score), by = "speaker") %>%
  arrange(subsample_mean)
write_csv(subsample_summary, jp_out("lss_seed_subsampling.csv"))
write_csv(
  bind_cols(data.frame(run = seq_len(N_SUBSAMPLES), seeds = subsample_seeds),
            as.data.frame(subsample_matrix, check.names = FALSE)),
  jp_out("lss_seed_subsampling_runs.csv")
)

# ============================================================
# 実験D: Split-Half 信頼性
# ============================================================
message("   実験D: Split-Half 信頼性...")

set.seed(RANDOM_SEED)
n_sent <- ndoc(dfmat_sent)
half1_idx <- sample(seq_len(n_sent), size = floor(n_sent / 2))
half2_idx <- setdiff(seq_len(n_sent), half1_idx)

dfm_h1 <- dfmat_sent[half1_idx, ]
dfm_h2 <- dfmat_sent[half2_idx, ]
corp_h1 <- corp_sent[half1_idx]
corp_h2 <- corp_sent[half2_idx]

tmod_h1 <- textmodel_lss(dfm_h1, seeds = seeds_baseline, k = LSS_K, cache = TRUE)
tmod_h2 <- textmodel_lss(dfm_h2, seeds = seeds_baseline, k = LSS_K, cache = TRUE)

pm_h1 <- compute_pm_scores(tmod_h1, dfm_h1, corp_h1, df) %>% filter(speaker %in% speakers_keep)
pm_h2 <- compute_pm_scores(tmod_h2, dfm_h2, corp_h2, df) %>% filter(speaker %in% speakers_keep)

split_merged <- inner_join(
  pm_h1 %>% select(speaker, half1 = mean_score),
  pm_h2 %>% select(speaker, half2 = mean_score),
  by = "speaker"
)
split_rho <- suppressWarnings(cor(split_merged$half1, split_merged$half2, method = "spearman"))
split_pearson <- suppressWarnings(cor(split_merged$half1, split_merged$half2, method = "pearson"))
split_merged$spearman_rho <- round(split_rho, 4)
split_merged$pearson_r <- round(split_pearson, 4)
write_csv(split_merged, jp_out("lss_split_half.csv"))
message(sprintf("   Split-Half Spearman ρ = %.4f, Pearson r = %.4f", split_rho, split_pearson))

# ============================================================
# 要約
# ============================================================
interval_width_median <- median(subsample_summary$interval_upper - subsample_summary$interval_lower,
                                na.rm = TRUE)
summary_lines <- c(
  "=== LSS Validation Summary ===",
  sprintf("対象PM数: %d", length(speakers_keep)),
  "",
  "[実験B] Seed Leave-One-Out Spearman ρ:",
  sprintf("  min    = %.4f", loo_summary$min),
  sprintf("  median = %.4f", loo_summary$median),
  sprintf("  mean   = %.4f", loo_summary$mean),
  sprintf("  max    = %.4f", loo_summary$max),
  "",
  "[実験C] Seed Subsampling 95% descriptive interval (幅の中央値):",
  sprintf("  interval width median = %.4f", interval_width_median),
  "",
  "[実験D] Split-Half 信頼性:",
  sprintf("  Spearman ρ = %.4f", split_rho),
  sprintf("  Pearson  r = %.4f", split_pearson)
)
writeLines(summary_lines, jp_out("lss_validation_summary.txt"))
cat(paste(summary_lines, collapse = "\n"), "\n")

top_list <- function(words) paste(words, collapse = "|")
write_kv(list(
  jp.loo_n_models = sum(!is.na(loo_correlations)),
  jp.loo_rho_min = min(loo_df$spearman_rho_unrounded, na.rm = TRUE),
  jp.loo_rho_median = median(loo_df$spearman_rho_unrounded, na.rm = TRUE),
  jp.loo_rho_mean = mean(loo_df$spearman_rho_unrounded, na.rm = TRUE),
  # smallest rho among the models other than the one with the minimum
  jp.loo_rho_second_min = sort(loo_df$spearman_rho_unrounded)[2],
  jp.loo_min_dropped_seed = paste(loo_df$dropped_seed[loo_df$spearman_rho_unrounded ==
                                                        min(loo_df$spearman_rho_unrounded, na.rm = TRUE)],
                                  collapse = "|"),
  jp.subsample_n_runs = sum(stats::complete.cases(subsample_matrix)),
  jp.subsample_k_reform = k_r,
  jp.subsample_k_stimulus = k_s,
  jp.subsample_interval_width_median = interval_width_median,
  jp.split_half_n_sentences = n_sent,
  jp.split_half_spearman = split_rho,
  jp.split_half_pearson = split_pearson,
  jp.top20_reform_words = top_list(face_validity_df$reform_word),
  jp.top20_stimulus_words = top_list(face_validity_df$stimulus_word)
), jp_out("lss_validation_values.csv"))

log_step("02_lss_validation", started)
