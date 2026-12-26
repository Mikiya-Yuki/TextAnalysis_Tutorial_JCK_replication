#!/usr/bin/env Rscript
# ============================================================
# Step 4: collect the Japanese values reported in the paper
# ============================================================
# Writes output/jp/key_values.csv (columns key,value; values unrounded).
# The keys are defined in checks/expected_jp.csv. Expected values are not
# written here: the comparison with the paper is done by the checking script.
# ============================================================

source(file.path("jp", "config.R"))
started <- Sys.time()

read_kv <- function(file) {
  path <- jp_out(file)
  if (!file.exists(path)) stop("Missing ", path, ": run the earlier steps first.")
  read.csv(path, colClasses = "character", encoding = "UTF-8")
}

# Analysis settings that the paper states
settings <- list(
  jp.seed_candidates_per_pole = unique(c(length(seed_reform), length(seed_stimulus))),
  jp.seed_candidates_total = length(seed_reform) + length(seed_stimulus),
  jp.lss_k = LSS_K,
  jp.min_termfreq = MIN_TERMFREQ,
  jp.min_sentences_plot = MIN_SENT_COUNT,
  jp.random_seed = RANDOM_SEED,
  jp.top_words_n = N_TOP_WORDS,
  jp.subsample_interval_percentiles = paste(100 * SUBSAMPLE_INTERVAL_PROBS, collapse = "・"),
  jp.subsample_interval_level = round(100 * diff(SUBSAMPLE_INTERVAL_PROBS)),
  jp.fig2_interval_level = round(100 * (2 * stats::pnorm(SPEECH_INTERVAL_Z) - 1)),
  jp.lsx_version = as.character(utils::packageVersion("LSX"))
)
settings_df <- data.frame(
  key = names(settings),
  value = vapply(settings, function(v) format(v, digits = 15), ""),
  row.names = NULL
)

# Values about individual PMs (Appendix 1): rank in Figure 2, rank in the LOO
# model without the seed 「自立」 and width of the seed-subsampling interval
# (the scores in that LOO model are reference values).
REPORTED_PMS <- c(yoshida = "吉田茂", ashida = "芦田均")
REPORTED_LOO_SEEDS <- c(jiritsu = "自立")
read_out <- function(file) read.csv(jp_out(file), encoding = "UTF-8", stringsAsFactors = FALSE)
pm_value <- function(tab, pm, col) {
  v <- tab[[col]][tab$speaker == pm]
  if (length(v) == 1) v else NA
}
fig2 <- read_out("lss_figure2_speech_level_intervals.csv")
fig2$rank <- rank(-fig2$mean_score, ties.method = "min")
loo_scores <- read_out("lss_seed_loo_speaker_scores.csv")
subsampling <- read_out("lss_seed_subsampling.csv")
pm_kv <- list()
for (k in names(REPORTED_PMS)) {
  pm <- REPORTED_PMS[[k]]
  pm_kv[[paste0("jp.base_rank_", k)]] <- pm_value(fig2, pm, "rank")
  for (s in names(REPORTED_LOO_SEEDS)) {
    loo_s <- loo_scores[loo_scores$dropped_seed == REPORTED_LOO_SEEDS[[s]], ]
    pm_kv[[sprintf("jp.loo_drop_%s_rank_%s", s, k)]] <- pm_value(loo_s, pm, "rank")
    pm_kv[[sprintf("jp.loo_drop_%s_score_%s", s, k)]] <- pm_value(loo_s, pm, "mean_score")
  }
  pm_kv[[paste0("jp.subsample_width_", k)]] <-
    pm_value(subsampling, pm, "interval_upper") - pm_value(subsampling, pm, "interval_lower")
}
pm_df <- data.frame(
  key = names(pm_kv),
  value = vapply(pm_kv, function(v) format(v, digits = 15), ""),
  row.names = NULL
)

kv <- rbind(
  read_kv("corpus_counts.csv"),
  settings_df,
  read_kv("lss_validation_values.csv"),
  read_kv("figure2_values.csv"),
  pm_df
)
if (anyDuplicated(kv$key)) stop("Duplicated keys: ", paste(kv$key[duplicated(kv$key)], collapse = ", "))
write.csv(kv, jp_out("key_values.csv"), row.names = FALSE, fileEncoding = "UTF-8")
message(sprintf("[4] %d 個の値を %s に書き出しました", nrow(kv), jp_out("key_values.csv")))

log_step("04_key_values", started)
