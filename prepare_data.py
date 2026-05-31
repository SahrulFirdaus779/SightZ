"""
prepare_data.py — One-shot preprocessing: CSV → optimized Parquet.

Jalankan SEKALI sebelum app pertama kali dijalankan, atau setiap kali
data CSV diperbarui:

    python prepare_data.py

Hasil: data/penerimaan_clean.parquet (jauh lebih kecil, dtype dioptimasi)
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
CSV_PATH = ROOT / "data" / "penerimaan_clean.csv"
PARQUET_PATH = ROOT / "data" / "penerimaan_clean.parquet"

# Kategorikan program ke bucket — vectorized (jauh lebih cepat dari .apply per-row)
PROGRAM_RULES = [
    ("Zakat",       ["zakat"]),
    ("Infaq",       ["infaq", "infak"]),
    ("Sedekah",     ["sedekah"]),
    ("Kemanusiaan", ["kemanusiaan", "palestina", "gempa", "bencana"]),
    ("Yatim",       ["yatim"]),
    ("Qurban",      ["qurban", "kurban"]),
    ("Wakaf",       ["wakaf"]),
    ("Pendidikan",  ["beasiswa", "pendidikan"]),
    ("Fidyah",      ["fidyah"]),
]


def categorize_programs(program_series: pd.Series) -> pd.Series:
    """Vectorized program categorization — O(n) bukan O(n × rules)."""
    s = program_series.fillna("").astype(str).str.lower()
    out = pd.Series("Lainnya", index=program_series.index, dtype="object")
    for cat, keywords in PROGRAM_RULES:
        mask = False
        for kw in keywords:
            mask = mask | s.str.contains(kw, na=False, regex=False)
        out = out.mask(mask & (out == "Lainnya"), cat)
    return out


def main() -> int:
    if not CSV_PATH.exists():
        print(f"CSV not found at {CSV_PATH}", file=sys.stderr)
        return 1

    print(f"Loading {CSV_PATH.name} ...")
    # Auto-detect separator — penerimaan_clean.csv dari pipeline_runner pakai ";"
    # tapi file lain mungkin pakai ",". Deteksi dari 2KB pertama.
    with open(CSV_PATH, "rb") as _f:
        _sample = _f.read(2048).decode("utf-8", errors="replace")
    _sep = ";" if _sample.count(";") > _sample.count(",") else ","
    df = pd.read_csv(CSV_PATH, sep=_sep, low_memory=False)
    print(f"   Separator terdeteksi: '{_sep}'"  )
    # If the CSV does not contain a 'program' column, skip categorization
    if "program" not in df.columns:
        df["program"] = pd.NA
    n0 = len(df)
    size0_mb = CSV_PATH.stat().st_size / 1e6
    print(f"   {n0:,} baris, {size0_mb:.1f} MB CSV")

    # Ensure date columns exist; parse if present, otherwise create as NaT
    for col in ["tgl_entry", "tgl", "tgl_transfer"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
        else:
            df[col] = pd.NaT
    

    # ── 2. Tipe numerik ──────────────────────────────────────────────
    # Convert numeric columns if present
    if "nominal" in df.columns:
        df["nominal"] = pd.to_numeric(df["nominal"], errors="coerce")
    else:
        df["nominal"] = pd.NA
    

    # ── 3. Filter outlier tanggal (tgl di luar window entry — data salah) ─
    if "tgl_entry" in df.columns and df["tgl_entry"].notna().any():
        lo = df["tgl_entry"].min().normalize() - pd.Timedelta(days=30)
        hi = df["tgl_entry"].max().normalize() + pd.Timedelta(days=1)
        before = len(df)
        df = df[df["tgl"].between(lo, hi)].copy()
        print(f"   - filter tgl outlier: {before - len(df):,} baris dibuang")

    # Ensure required date column for later filters
    if "tgl" not in df.columns:
        df["tgl"] = pd.NaT
    

    # ── 4. Drop kolom yang tidak dipakai dashboard ───────────────────
    drop_cols = ["email", "alamat", "keterangan", "lembaga",
                 "_source_file", "donatur_id_original",
                 "_donor_consolidated", "telp_is_synthetic"]
    df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # ── 5. Feature engineering yang reusable ─────────────────────────
    # Safely extract date components, handling missing dates (NaT)
    df["year"] = pd.to_numeric(df["tgl"].dt.year, errors="coerce").astype("Int16")
    df["month"] = pd.to_numeric(df["tgl"].dt.month, errors="coerce").astype("Int8")
    df["dow"] = pd.to_numeric(df["tgl"].dt.dayofweek, errors="coerce").astype("Int8")
    df["ym"] = df["tgl"].dt.to_period("M").dt.to_timestamp()
    # Categorize programs only if the column exists
    if "program" in df.columns:
        df["program_cat"] = categorize_programs(df["program"])
    else:
        df["program_cat"] = pd.NA

    # ── 6. Optimasi dtype (hemat memory 50-70%) ──────────────────────
    df["nominal"] = df["nominal"].astype("float32")
    for col in ["channel", "setoran", "program_cat", "bulan",
                "user", "grup", "kode_relawan", "relawan",
                "bank", "program"]:
        if col in df.columns:
            df[col] = df[col].astype("category")

    # ── 7. Simpan parquet ────────────────────────────────────────────
    df.to_parquet(PARQUET_PATH, compression="snappy", index=False)
    size1_mb = PARQUET_PATH.stat().st_size / 1e6
    print(f"Saved: {PARQUET_PATH.name}")
    print(f"   {len(df):,} rows, {size1_mb:.1f} MB Parquet")
    print(f"   Compression: {size0_mb:.0f} MB -> {size1_mb:.0f} MB ({size1_mb/size0_mb*100:.0f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
