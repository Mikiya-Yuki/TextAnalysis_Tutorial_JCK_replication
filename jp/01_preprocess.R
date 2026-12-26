#!/usr/bin/env Rscript
# ============================================================
# Step 1: read the speeches, split them into sentences, tokenise with
#         MeCab (RMeCab) and build the sentence-level DFM.
# ============================================================
# The speeches analysed are selected by the condition in jp/config.R, and the
# analysed speakers and dates are checked against the PMs' terms of office
# (jp/pm_terms.csv). The DFM is always rebuilt from the data (it is saved to
# output/jp/ only for the later steps of the same run).
#
# Output (output/jp/):
#   prep_sentence_dfm.rds        df, corp_sent, dfmat_sent (for steps 2-3)
#   corpus_counts.csv            counts used in the paper
#   speaker_position_counts.csv  speakerPosition x analysed or not
#   analysed_speeches_by_position.csv  analysed speeches by title and speaker
#   pm_terms_check.csv           every analysed speaker is a PM and every
#                                speech falls in his term (jp/pm_terms.csv)
#   sentences_by_speaker.csv     speeches and sentences per speaker
#   seed_words_in_dfm.csv        which seed candidates are DFM features
# ============================================================

suppressPackageStartupMessages({
  library(quanteda)
  library(LSX)
  library(readr)
  library(dplyr)
  library(RMeCab)
  library(stringr)
})
source(file.path("jp", "config.R"))
started <- Sys.time()
dir.create(JP_OUT_DIR, recursive = TRUE, showWarnings = FALSE)
set.seed(RANDOM_SEED)

message("[1] データ読み込みと前処理...")
df_raw <- readr::read_csv(
  JP_DATA_PATH,
  col_select = c("speechID", "speech", "date", "speaker", "speakerPosition"),
  show_col_types = FALSE
)
df <- df_raw %>%
  select_pm_speeches() %>%
  mutate(speech = str_replace(speech, "^.*君\\）", ""))
message(sprintf("   取得件数: %d 発言 / 分析対象: %d 発言 (%s)",
                nrow(df_raw), nrow(df), SPEAKER_CONDITION))

# ------------------------------------------------------------
# Check: every analysed speech is by a prime minister in office that day
# (jp/pm_terms.csv: one row per continuous term, from the list of cabinets of
# the Prime Minister's Office, https://www.kantei.go.jp/jp/rekidainaikaku/index.html)
# ------------------------------------------------------------
pm_terms <- readr::read_csv(file.path("jp", "pm_terms.csv"), show_col_types = FALSE,
                            col_types = readr::cols(term_start = "D", term_end = "D", .default = "c"))
spk <- df %>%
  transmute(speechID, speaker, speakerPosition, date = as.Date(date))
in_term <- spk %>%
  inner_join(pm_terms, by = "speaker", relationship = "many-to-many") %>%
  group_by(speechID) %>%
  summarise(in_term = any(date >= term_start & date <= term_end), .groups = "drop")
spk <- spk %>%
  left_join(in_term, by = "speechID") %>%
  mutate(is_pm = speaker %in% pm_terms$speaker,
         in_term = coalesce(in_term, FALSE))
terms_text <- pm_terms %>%
  group_by(speaker) %>%
  summarise(terms = paste(term_start, term_end, sep = " to ", collapse = "; "), .groups = "drop")
pm_check <- spk %>%
  group_by(speaker) %>%
  summarise(n_speeches = n(),
            n_title_pm_only = sum(speakerPosition == "内閣総理大臣"),
            n_title_with_other_post = sum(speakerPosition != "内閣総理大臣"),
            first_date = min(date), last_date = max(date),
            listed_as_pm = all(is_pm),
            n_outside_term = sum(!in_term), .groups = "drop") %>%
  left_join(terms_text, by = "speaker") %>%
  arrange(first_date)
write_csv(pm_check, jp_out("pm_terms_check.csv"))
write_csv(df %>% count(speakerPosition, speaker, name = "n_speeches") %>%
            arrange(desc(speakerPosition == "内閣総理大臣"), speakerPosition, desc(n_speeches)),
          jp_out("analysed_speeches_by_position.csv"))
if (!all(spk$is_pm) || !all(spk$in_term)) {
  stop(sprintf("%d analysed speeches are not by a listed PM, %d fall outside the PM's term; see %s",
               sum(!spk$is_pm), sum(!spk$in_term), jp_out("pm_terms_check.csv")))
}
message(sprintf("   話者の確認: %d 人の首相、全 %d 発言が在任期間内", nrow(pm_check), nrow(spk)))

corp <- corpus(df, text_field = "speech", docid_field = "speechID")
corp_sent <- corpus_reshape(corp, to = "sentences")
message(sprintf("   分析対象文: %d 文", ndoc(corp_sent)))

toks_list <- lapply(as.character(corp_sent), function(txt) {
  if (nchar(txt) == 0) return(character(0))
  res_list <- RMeCab::RMeCabC(txt)
  unlisted_res <- unlist(res_list)
  pos_info <- names(unlisted_res)
  target_pos <- TARGET_POS
  keep_flags <- str_starts(pos_info, paste(target_pos, collapse = "|"))
  unlisted_res[keep_flags]
})
toks_sent <- as.tokens(toks_list, docvars = docvars(corp_sent))

toks_sent_cleaned <- toks_sent %>%
  tokens_remove(stopwords("ja", source = "stopwords-iso")) %>%
  tokens_remove(pattern = "^[[:punct:][:digit:]]+$", valuetype = "regex")

dfmat_sent <- dfm(toks_sent_cleaned) %>%
  dfm_trim(min_termfreq = MIN_TERMFREQ, termfreq_type = "count")
message(sprintf("   DFM: %d 文 x %d 語", ndoc(dfmat_sent), nfeat(dfmat_sent)))

saveRDS(list(df = df, corp_sent = corp_sent, dfmat_sent = dfmat_sent), JP_PREP_PATH)

# ------------------------------------------------------------
# Counts and diagnostics
# ------------------------------------------------------------
sent_by_speaker <- docvars(corp_sent) %>%
  count(speaker, name = "sentence_count")
speech_by_speaker <- df %>% count(speaker, name = "speech_count")
by_speaker <- full_join(speech_by_speaker, sent_by_speaker, by = "speaker") %>%
  mutate(sentence_count = coalesce(sentence_count, 0L),
         plotted = sentence_count >= MIN_SENT_COUNT) %>%
  arrange(desc(sentence_count))
write_csv(by_speaker, jp_out("sentences_by_speaker.csv"))

pos_counts <- df_raw %>%
  count(speakerPosition, name = "n_rows") %>%
  mutate(analysed = speakerPosition %in% unique(df$speakerPosition)) %>%
  arrange(desc(n_rows))
write_csv(pos_counts, jp_out("speaker_position_counts.csv"))

seed_in_dfm <- data.frame(
  pole = rep(c("reform", "stimulus"), c(length(seed_reform), length(seed_stimulus))),
  seed_word = c(seed_reform, seed_stimulus)
) %>%
  mutate(in_dfm = seed_word %in% featnames(dfmat_sent))
write_csv(seed_in_dfm, jp_out("seed_words_in_dfm.csv"))

counts <- list(
  jp.n_speeches_collected = nrow(df_raw),
  jp.n_speeches_analysis = nrow(df),
  jp.n_sentences = ndoc(corp_sent),
  jp.n_features = nfeat(dfmat_sent),
  jp.n_speakers_analysis = n_distinct(df$speaker),
  jp.n_pm_plot = sum(by_speaker$plotted),
  jp.n_seeds_effective_reform = sum(seed_in_dfm$in_dfm & seed_in_dfm$pole == "reform"),
  jp.n_seeds_effective_stimulus = sum(seed_in_dfm$in_dfm & seed_in_dfm$pole == "stimulus"),
  jp.first_year = as.integer(format(min(as.Date(df$date)), "%Y")),
  jp.last_year = as.integer(format(max(as.Date(df$date)), "%Y")),
  jp.n_speeches_concurrent_posts = sum(df$speakerPosition != "内閣総理大臣")
)
write_kv(counts, jp_out("corpus_counts.csv"))
message(sprintf("   対象PM数 (>=%d文): %d", MIN_SENT_COUNT, counts$jp.n_pm_plot))

log_step("01_preprocess", started)
