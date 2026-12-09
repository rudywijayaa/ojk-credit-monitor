#!/usr/bin/env bash
# Pipeline lengkap: uji, bangun data, jalankan query, tulis laporan.
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p logs
LOG="logs/run_$(date +%Y%m%d_%H%M%S).log"
log() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }

log "1/3 Uji domain dan kualitas data"
python3 -m unittest discover -s tests -t . 2>&1 | tee -a "$LOG"

log "2/3 Bangun data dan laporan"
python3 -m ojk_monitor 2>&1 | tee -a "$LOG"

log "3/3 Selesai. Laporan di reports/, log di $LOG"
