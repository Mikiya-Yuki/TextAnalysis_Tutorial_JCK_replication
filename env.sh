# Source this file before running any analysis script: `source env.sh`
# Fixes hashing and thread counts so that every run gives identical results.
export PYTHONHASHSEED=0
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
