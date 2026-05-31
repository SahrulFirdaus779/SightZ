"""
config/settings.py — Konstanta dan setting global.

Pisahkan hard-coded values dari business logic supaya mudah di-edit
tanpa nyentuh kode.
"""
from __future__ import annotations
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PARQUET_PATH = DATA_DIR / "penerimaan_clean.parquet"
CSV_FALLBACK_PATH = DATA_DIR / "penerimaan_clean.csv"

# ── Branding ──────────────────────────────────────────────────────────────
APP_NAME = "ZakatSight"
APP_TAGLINE = "Dashboard Penerimaan ZIS — Capstone Coding Camp 2026"
TEAM = "Virgi & Sahrul · DBS Foundation"

# ── Ramadan periods ───────────────────────────────────────────────────────
# Source: hisab kalender Hijriyah Indonesia. 2026 = perkiraan, update saat fix.
RAMADAN_PERIODS = [
    ("2021-04-13", "2021-05-12"),
    ("2022-04-03", "2022-05-01"),
    ("2023-03-23", "2023-04-21"),
    ("2024-03-12", "2024-04-09"),
    ("2025-03-01", "2025-03-30"),
    ("2026-02-18", "2026-03-19"),  # perkiraan
]

# ── Target collection (manajemen bisa edit) ───────────────────────────────
# Format: tahun → target Rupiah. Kalau tidak ada, dashboard skip progress bar.
# Manajemen LAZ dapat mengedit target ini per tahun.
# Contoh: total 2025 = Rp 29 M, jadi target 2026 yang realistis ~Rp 35-40 M.
ANNUAL_TARGETS = {
    2024: 22_000_000_000,
    2025: 30_000_000_000,
    2026: 38_000_000_000,
}

# ── Donor segmentation thresholds ─────────────────────────────────────────
CHAMPION_FREQ_MIN = 50          # transaksi
AT_RISK_DAYS_DEFAULT = 180      # hari sejak last donation
MAJOR_DONOR_TOTAL_MIN = 10_000_000  # Rp per donor lifetime

# ── Display formatting ────────────────────────────────────────────────────
DOW_NAMES_ID_SHORT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
DOW_NAMES_ID_FULL = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTH_ABBR_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
                 "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

# ── ML API (Railway) ─────────────────────────────────────────────────────
# Endpoint FastAPI yang sudah di-deploy. Dipakai Tab Forecasting untuk
# menampilkan prediksi dan metrik model AI secara live.
ML_API_URL = "https://zakatsight-ml.up.railway.app"
ML_API_TIMEOUT = 20   # detik — Railway cold start bisa ~10 detik

# ── Performance ───────────────────────────────────────────────────────────
RFM_SCATTER_SAMPLE_SIZE = 5000  # transparan ke user
CACHE_TTL_SECONDS = 3600        # 1 jam
