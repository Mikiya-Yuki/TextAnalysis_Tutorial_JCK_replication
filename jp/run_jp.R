#!/usr/bin/env Rscript
# ============================================================
# Japanese analysis (LSS; Section II.1, Figure 2, Appendix 1): entry point
# ============================================================
# Usage (from the package root):
#   source env.sh
#   Rscript jp/run_jp.R
#
# Runs the steps below in order, each in its own R process, and writes all
# results to output/jp/. Every run starts from data/J_senate_pm_speech.csv:
# the results of a previous run (including the intermediate DFM and the
# LSX SVD cache) are deleted first.
#   1. jp/01_preprocess.R     sentences, MeCab tokens, sentence-level DFM
#   2. jp/02_lss_validation.R LSS baseline, top words, LOO, subsampling, split-half
#   3. jp/03_figure2.R        Figure 2 (PNG and PDF)
#   4. jp/04_key_values.R     output/jp/key_values.csv
# Run time and peak memory of each step: output/jp/logs/timing.csv
# ============================================================

source(file.path("jp", "config.R"))

thread_vars <- c("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
unset <- thread_vars[Sys.getenv(thread_vars) != "1"]
if (length(unset) > 0) {
  message("Note: ", paste(unset, collapse = ", "),
          " not set to 1 (run `source env.sh` first); setting them for the steps.")
  do.call(Sys.setenv, as.list(stats::setNames(rep("1", length(unset)), unset)))
}

# Remove every result of a previous run (including the intermediate DFM and
# the LSX SVD cache); output/jp/build/ (optional data download) is kept.
stopifnot(identical(JP_OUT_DIR, file.path("output", "jp")))
old_results <- setdiff(list.files(JP_OUT_DIR, full.names = TRUE, no.. = TRUE),
                       file.path(JP_OUT_DIR, "build"))
unlink(old_results, recursive = TRUE)
dir.create(JP_LOG_DIR, recursive = TRUE, showWarnings = FALSE)

# Record the software environment
env_lines <- c(
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  sprintf("speaker condition: %s", SPEAKER_CONDITION),
  R.version.string,
  sprintf("platform: %s", R.version$platform),
  sprintf("BLAS: %s", extSoftVersion()[["BLAS"]]),
  sprintf("threads: %s", paste(sprintf("%s=%s", thread_vars, Sys.getenv(thread_vars)), collapse = " ")),
  vapply(c("quanteda", "quanteda.textmodels", "LSX", "RMeCab", "RSpectra", "proxyC",
           "Matrix", "stopwords", "stringi", "readr", "dplyr", "stringr",
           "ggplot2", "ragg", "systemfonts", "textshaping", "digest"),
         function(p) sprintf("%s %s", p, as.character(utils::packageVersion(p))), ""),
  sprintf("ICU: %s (system ICU: %s)", stringi::stri_info()$ICU.version, stringi::stri_info()$ICU.system),
  sprintf("MeCab: %s", tryCatch(system2("mecab", "--version", stdout = TRUE)[1], error = function(e) NA)),
  paste("MeCab dictionary:", tryCatch({
    d <- suppressWarnings(system2("mecab", "-D", stdout = TRUE))
    f <- sub("^filename:\\s*", "", grep("^filename:", d, value = TRUE))
    c(sprintf("%s -> %s", f, normalizePath(f)), grep("^(version|charset|size):", d, value = TRUE))
  }, error = function(e) NA)),
  sprintf("figure font: %s -> %s", font_family_ja,
          tryCatch(normalizePath(systemfonts::match_fonts(font_family_ja)$path),
                   error = function(e) NA))
)
writeLines(env_lines, file.path(JP_LOG_DIR, "environment.txt"))

steps <- file.path("jp", c("01_preprocess.R", "02_lss_validation.R",
                           "03_figure2.R", "04_key_values.R"))
rscript <- file.path(R.home("bin"), "Rscript")
t_all <- Sys.time()
for (s in steps) {
  message("==> ", s)
  status <- system2(rscript, s)
  if (status != 0) stop(sprintf("%s failed (exit status %s)", s, status))
}

timing <- read.csv(file.path(JP_LOG_DIR, "timing.csv"))
print(timing, row.names = FALSE)
message(sprintf("Japanese analysis finished in %.1f min. Results: %s",
                as.numeric(difftime(Sys.time(), t_all, units = "mins")), JP_OUT_DIR))
