"""
data/loader.py — Load data dengan caching layered.

Strategy:
- Parquet kalau ada (10x lebih cepat dari CSV)
- Auto-build parquet dari CSV kalau belum ada
- Cache via @st.cache_data — invalidasi otomatis kalau file berubah
"""
from __future__ import annotations
from pathlib import Path
import streamlit as st
import pandas as pd

from config.settings import (
    PARQUET_PATH, CSV_FALLBACK_PATH, RAMADAN_PERIODS, CACHE_TTL_SECONDS
)


def _build_parquet_from_csv() -> None:
    """Fallback: bangun parquet di-tempat dari CSV (kalau prepare_data.py
    belum pernah dijalankan)."""
    import subprocess, sys
    script = Path(__file__).resolve().parent.parent / "prepare_data.py"
    with st.spinner("Mengoptimalkan data (sekali jalan, ~10 detik)..."):
        result = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True, text=True
        )
    if result.returncode != 0:
        st.error("Gagal preprocess data:\n" + result.stderr)
        st.stop()


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Memuat data...")
def load_data() -> pd.DataFrame:
    """Load dataset utama dengan optimasi dtype.

    Returns:
        DataFrame dengan kolom feature engineering (year, month, dow, ym,
        program_cat, is_ramadan) sudah ditambahkan.
    """
    # ── Auto-build parquet kalau belum ada ────────────────────────────────
    if not PARQUET_PATH.exists():
        if not CSV_FALLBACK_PATH.exists():
            st.error(
                f"❌ Data tidak ditemukan.\n\n"
                f"Pastikan file berikut ada:\n"
                f"- `{PARQUET_PATH}` (preferred), atau\n"
                f"- `{CSV_FALLBACK_PATH}` (akan auto-convert)"
            )
            st.stop()
        _build_parquet_from_csv()

    df = pd.read_parquet(PARQUET_PATH)

    # is_ramadan dihitung di sini supaya kalau RAMADAN_PERIODS di-update
    # via settings.py, cache otomatis invalid (parameter berubah).
    df["is_ramadan"] = False
    for start, end in RAMADAN_PERIODS:
        df.loc[df["tgl"].between(start, end), "is_ramadan"] = True

    return df


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_data_meta(df: pd.DataFrame) -> dict:
    """Metadata yang sering ditampilkan: range tanggal, total transaksi.

    Argument df di-pass supaya cache invalidate kalau data berubah.
    """
    return {
        "n_transactions": len(df),
        "n_donors": df["donatur_id"].nunique(),
        "date_min": df["tgl"].min(),
        "date_max": df["tgl"].max(),
        "n_programs": df["program"].nunique(),
        "n_channels": df["channel"].nunique(),
        "total_amount": float(df["nominal"].sum()),
    }


def apply_filters(
    df: pd.DataFrame,
    years: list[int] | None = None,
    channels: list[str] | None = None,
    program_cats: list[str] | None = None,
    setoran: list[str] | None = None,
    date_range: tuple[pd.Timestamp, pd.Timestamp] | None = None,
    ramadan_mode: str = "all",  # "all" | "ramadan_only" | "non_ramadan"
    min_nominal: float | None = None,
    max_nominal: float | None = None,
) -> pd.DataFrame:
    """Apply semua filter dari sidebar. Pure function — gampang di-test."""
    out = df

    if years:
        out = out[out["year"].isin(years)]
    if date_range:
        lo, hi = date_range
        out = out[(out["tgl"] >= pd.Timestamp(lo)) & (out["tgl"] <= pd.Timestamp(hi))]
    if channels:
        out = out[out["channel"].isin(channels)]
    if program_cats:
        out = out[out["program_cat"].isin(program_cats)]
    if setoran:
        out = out[out["setoran"].isin(setoran)]
    if ramadan_mode == "ramadan_only":
        out = out[out["is_ramadan"]]
    elif ramadan_mode == "non_ramadan":
        out = out[~out["is_ramadan"]]
    if min_nominal is not None:
        out = out[out["nominal"] >= min_nominal]
    if max_nominal is not None:
        out = out[out["nominal"] <= max_nominal]

    return out
