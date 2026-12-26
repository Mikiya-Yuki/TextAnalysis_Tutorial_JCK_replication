# ============================================================
# Japanese analysis (LSS): settings shared by every script in jp/
# ============================================================
# Run every script from the package root, after `source env.sh`, e.g.
#   Rscript jp/run_jp.R
# All paths below are relative to the package root.
# ============================================================

if (!file.exists(file.path("jp", "config.R"))) {
  stop("Run the Japanese scripts from the package root (e.g. `Rscript jp/run_jp.R`).")
}

# ------------------------------------------------------------
# Speeches analysed: the ONLY place where the speaker condition is defined
# ------------------------------------------------------------
# data/J_senate_pm_speech.csv holds all 53,146 records returned by the
# Diet record API for the House of Councillors Budget Committee with
# speakerPosition = "内閣総理大臣". The API matches the title partially, so
# the file also contains acting prime ministers (…内閣総理大臣臨時代理),
# secretaries, staff of 内閣総理大臣官房, etc.
#
# A row is a speech by the prime minister if one of the parts of
# speakerPosition separated by "・" is exactly "内閣総理大臣" (50,988 rows).
# This keeps the speeches the PM made while also holding another post
# ("内閣総理大臣・外務大臣" etc., 2,008 rows) and drops acting prime ministers
# ("…・内閣総理大臣臨時代理", "内閣総理大臣臨時代理・…"), secretaries
# (…秘書官), aides (…補佐官), staff of 内閣総理大臣官房, and
# "内閣参事官兼内閣総理大臣" (a Cabinet councillor; 3 rows).
# 01_preprocess.R checks that every kept speech is by a prime minister in
# office on that date (jp/pm_terms.csv).
# (An exact match on "内閣総理大臣" would keep only 48,980 rows and miss the
# 2,008 rows above, e.g. all speeches of 芦田均.)
is_pm_title <- function(position) {
  vapply(strsplit(position, "・", fixed = TRUE),
         function(parts) any(parts %in% "内閣総理大臣"), logical(1))
}
select_pm_speeches <- function(df) {
  dplyr::filter(df, is_pm_title(speakerPosition))
}
SPEAKER_CONDITION <- 'one of the "・"-separated parts of speakerPosition is "内閣総理大臣"'

# ------------------------------------------------------------
# Paths
# ------------------------------------------------------------
JP_DATA_PATH <- file.path("data", "J_senate_pm_speech.csv")
JP_OUT_DIR <- file.path("output", "jp")
JP_LOG_DIR <- file.path(JP_OUT_DIR, "logs")
# Sentence-level DFM written by 01_preprocess.R and read by the later steps
# of the same run (run_jp.R deletes it at the start of every run).
JP_PREP_PATH <- file.path(JP_OUT_DIR, "prep_sentence_dfm.rds")
# LSX caches the SVD of the DFM here (deleted at the start of every run, so
# every run computes the SVD from the data).
options(lss_cache_dir = file.path(JP_OUT_DIR, "lss_cache"))

# ------------------------------------------------------------
# Analysis settings
# ------------------------------------------------------------
RANDOM_SEED <- 42
N_SUBSAMPLES <- 100          # seed-word subsampling runs
SEED_SUBSAMPLE_FRAC <- 0.8   # floor(0.8 * 14) = 11 words per pole
MIN_SENT_COUNT <- 200        # PMs with >= 200 sentences are plotted
LSS_K <- 300                 # number of SVD dimensions
MIN_TERMFREQ <- 5            # drop words that occur < 5 times in the corpus
TARGET_POS <- c("名詞", "動詞", "形容詞", "副詞")
N_TOP_WORDS <- 20            # polarity words reported per pole
SUBSAMPLE_INTERVAL_PROBS <- c(0.025, 0.975)  # percentiles of the subsampling interval
SPEECH_INTERVAL_Z <- 1.96    # Figure 2: mean +/- 1.96 x SE of the speech scores

# Font used in the figures (IPAexGothic, Ubuntu package fonts-ipaexfont-gothic)
font_family_ja <- "IPAexGothic"

# ------------------------------------------------------------
# Seed words (14 candidates per pole)
# ------------------------------------------------------------
seed_reform <- c(
  "改革", "規制緩和", "自由化", "効率化", "生産性",
  "歳出削減", "財政再建", "プライマリーバランス", "緊縮", "規律",
  "民営化", "競争", "小さな政府", "自立"
)
seed_stimulus <- c(
  "成長", "公共事業", "需要創出", "分配", "所得倍増",
  "財政出動", "経済対策", "補正予算", "給付金", "投資",
  "公的介入", "賃上げ", "大きな政府", "セーフティネット"
)
build_seeds <- function(reform, stimulus) {
  as.seedwords(dictionary(list(
    reform_austerity = reform,
    stimulus_growth  = stimulus
  )))
}

# ------------------------------------------------------------
# PM scores: speech scores = predict() on the sentence DFM regrouped by
# speechID; PM score = mean of the speech scores.
# ------------------------------------------------------------
compute_pm_scores <- function(lss_model, dfmat_sent, corp_sent, df) {
  dfmat_doc <- dfm_group(dfmat_sent, groups = docid(corp_sent))
  pred <- predict(lss_model, newdata = dfmat_doc)
  results_df <- data.frame(
    speechID = names(pred),
    fit = as.numeric(pred),
    row.names = NULL
  )
  metadata_df <- df %>% select(speechID, speaker)
  dat <- left_join(results_df, metadata_df, by = "speechID") %>%
    filter(!is.na(fit))
  dat %>%
    group_by(speaker) %>%
    summarise(n = n(), mean_score = mean(fit), .groups = "drop")
}

# ------------------------------------------------------------
# Small helpers (logging of run time, peak memory and key values)
# ------------------------------------------------------------
jp_out <- function(...) file.path(JP_OUT_DIR, ...)

peak_rss_mb <- function() {
  # Peak resident memory of this R process (Linux only; NA elsewhere).
  f <- "/proc/self/status"
  if (!file.exists(f)) return(NA_real_)
  line <- grep("^VmHWM:", readLines(f, warn = FALSE), value = TRUE)
  if (length(line) == 0) return(NA_real_)
  as.numeric(gsub("[^0-9]", "", line)) / 1024
}

log_step <- function(step, started) {
  dir.create(JP_LOG_DIR, recursive = TRUE, showWarnings = FALSE)
  path <- file.path(JP_LOG_DIR, "timing.csv")
  row <- data.frame(
    step = step,
    started = format(started, "%Y-%m-%d %H:%M:%S"),
    elapsed_sec = round(as.numeric(difftime(Sys.time(), started, units = "secs")), 1),
    peak_rss_mb = round(peak_rss_mb(), 1)
  )
  write.table(row, path, sep = ",", row.names = FALSE,
              col.names = !file.exists(path), append = file.exists(path))
  message(sprintf("   [%s] %.1f s, peak memory %.0f MB",
                  step, row$elapsed_sec, row$peak_rss_mb))
}

# Values reported in the paper are collected as key,value pairs
# (unrounded) and merged into output/jp/key_values.csv by 04_key_values.R.
write_kv <- function(kv, file) {
  dir.create(JP_OUT_DIR, recursive = TRUE, showWarnings = FALSE)
  out <- data.frame(key = names(kv),
                    value = vapply(kv, function(v) format(v, digits = 15), ""),
                    row.names = NULL)
  write.csv(out, file, row.names = FALSE, fileEncoding = "UTF-8")
}
