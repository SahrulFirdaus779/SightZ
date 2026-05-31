"""
analytics/kpi.py — Hitungan KPI dasar.

Semua fungsi: pure (input DataFrame, output dict/Series) — tidak ada st.*
supaya bisa di-test unit dan reusable lintas tab.
"""
from __future__ import annotations
import pandas as pd
import numpy as np


def format_rp(x: float | None) -> str:
    """Format Rupiah singkat: 1500000 → 'Rp 1.5 jt'."""
    if x is None or pd.isna(x):
        return "—"
    x = float(x)
    if x < 0:
        return "-" + format_rp(-x)
    if x >= 1e12: return f"Rp {x/1e12:.1f} T"
    if x >= 1e9:  return f"Rp {x/1e9:.2f} M"
    if x >= 1e6:  return f"Rp {x/1e6:.1f} jt"
    if x >= 1e3:  return f"Rp {x/1e3:.0f} rb"
    return f"Rp {x:.0f}"


def format_int(x: float | None) -> str:
    """1234 → '1,234'."""
    if x is None or pd.isna(x):
        return "—"
    return f"{int(x):,}".replace(",", ".")


def format_pct(x: float | None, decimals: int = 1) -> str:
    """0.123 → '12.3%'."""
    if x is None or pd.isna(x):
        return "—"
    return f"{x:.{decimals}f}%"


def yearly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per tahun + YoY growth.

    Returns DataFrame index=year, columns=[total, n_tx, n_donor, yoy_pct].

    Catatan:
        YoY akan dibuat NaN bila total tahun sebelumnya terlalu kecil (baseline tidak material)
        agar tidak menghasilkan spike persentase yang menyesatkan dan merusak visualisasi.
    """
    if df.empty:
        return pd.DataFrame(columns=["total", "n_tx", "n_donor", "yoy_pct"])

    out = df.groupby("year", observed=True).agg(
        total=("nominal", "sum"),
        n_tx=("nominal", "count"),
        n_donor=("donatur_id", "nunique"),
    ).sort_index()

    prev_total = out["total"].shift(1)
    yoy_pct = out["total"].pct_change() * 100

    # Baseline guard: kalau tahun sebelumnya terlalu kecil, %YoY jadi tidak bermakna.
    # Threshold ini sengaja konservatif supaya chart tetap informatif.
    MIN_YOY_BASE = 50_000_000  # Rp 50 jt
    yoy_pct = yoy_pct.where(prev_total >= MIN_YOY_BASE)

    out["yoy_pct"] = yoy_pct
    return out


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per bulan (ym = first day of month)."""
    if df.empty:
        return pd.DataFrame(columns=["ym", "total", "n_tx", "n_donor"])
    return df.groupby("ym", observed=True).agg(
        total=("nominal", "sum"),
        n_tx=("nominal", "count"),
        n_donor=("donatur_id", "nunique"),
    ).reset_index()


def overview_kpis(df: pd.DataFrame) -> dict:
    """KPI utama untuk Executive Overview.

    Output:
    {
        'total': total nominal,
        'n_tx': transaksi count,
        'n_donor': donor unik,
        'avg_tx': rata-rata per tx,
        'latest_year': tahun terakhir,
        'latest_year_total': total tahun terakhir,
        'yoy_pct': growth vs tahun sebelum (atau None),
        'mom_pct': growth bulan terakhir vs sebelumnya (atau None),
    }
    """
    if df.empty:
        return {k: None for k in ["total", "n_tx", "n_donor", "avg_tx",
                                  "latest_year", "latest_year_total",
                                  "yoy_pct", "mom_pct"]}

    yearly = yearly_summary(df)
    monthly = monthly_summary(df).set_index("ym").sort_index()

    latest_year = int(yearly.index.max())
    latest_year_total = float(yearly.loc[latest_year, "total"])
    yoy_pct = yearly.loc[latest_year, "yoy_pct"]
    yoy_pct = None if pd.isna(yoy_pct) else float(yoy_pct)

    mom_pct = None
    if len(monthly) >= 2:
        last, prev = monthly["total"].iloc[-1], monthly["total"].iloc[-2]
        if prev > 0:
            mom_pct = (last - prev) / prev * 100

    return {
        "total": float(df["nominal"].sum()),
        "n_tx": int(len(df)),
        "n_donor": int(df["donatur_id"].nunique()),
        "avg_tx": float(df["nominal"].mean()),
        "latest_year": latest_year,
        "latest_year_total": latest_year_total,
        "yoy_pct": yoy_pct,
        "mom_pct": mom_pct,
    }


def target_progress(actual: float, target: float | None) -> dict:
    """Progress vs target tahunan.

    Returns: {pct, status, eta_message}
    """
    if not target or target <= 0:
        return {"pct": None, "status": "no_target", "eta_message": None}

    pct = (actual / target) * 100
    if pct >= 100:
        status, msg = "achieved", "🎉 Target tercapai!"
    elif pct >= 80:
        status, msg = "on_track", "On track"
    elif pct >= 50:
        status, msg = "behind", "Tertinggal — butuh akselerasi"
    else:
        status, msg = "critical", "Kritis — gap besar dari target"

    return {"pct": pct, "status": status, "eta_message": msg, "target": target}


def channel_summary(df: pd.DataFrame, top_n: int | None = None) -> pd.DataFrame:
    """Performa per channel."""
    if df.empty:
        return pd.DataFrame()
    out = df.groupby("channel", observed=True).agg(
        total=("nominal", "sum"),
        n_tx=("nominal", "count"),
        n_donor=("donatur_id", "nunique"),
        avg=("nominal", "mean"),
        median=("nominal", "median"),
    ).sort_values("total", ascending=False)
    if top_n:
        out = out.head(top_n)
    return out


def program_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Komposisi penerimaan per kategori program."""
    if df.empty:
        return pd.DataFrame()
    out = df.groupby("program_cat", observed=True).agg(
        total=("nominal", "sum"),
        n_tx=("nominal", "count"),
        n_donor=("donatur_id", "nunique"),
        avg=("nominal", "mean"),
    ).sort_values("total", ascending=False)
    out["pct"] = out["total"] / out["total"].sum() * 100
    return out


def ramadan_effect(df: pd.DataFrame) -> dict:
    """Bandingkan rata-rata harian Ramadan vs Non-Ramadan."""
    if df.empty or "is_ramadan" not in df.columns:
        return {"ramadan_daily": 0, "non_ramadan_daily": 0, "ratio": None}

    by_day = df.groupby([df["tgl"].dt.normalize(), "is_ramadan"], observed=True)["nominal"].sum()
    by_day = by_day.reset_index()

    ramadan_avg = by_day[by_day["is_ramadan"]]["nominal"].mean() or 0
    non_ramadan_avg = by_day[~by_day["is_ramadan"]]["nominal"].mean() or 0

    ratio = (ramadan_avg / non_ramadan_avg) if non_ramadan_avg > 0 else None
    return {
        "ramadan_daily": float(ramadan_avg),
        "non_ramadan_daily": float(non_ramadan_avg),
        "ratio": ratio,
    }
