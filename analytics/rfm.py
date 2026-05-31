"""
analytics/rfm.py — Donor segmentation berbasis RFM.

Lebih dari sekedar scatter plot: menghasilkan SEGMEN yang ACTIONABLE
untuk tim CRM/donor relations.

Referensi: Marketing standard RFM scoring (1-5 quintile per dimension),
dipadukan dengan segmen klasik (Champion, Loyal, At-Risk, Lost, dll).
"""
from __future__ import annotations
import pandas as pd
import numpy as np


# Segmen + aksi yang disarankan
SEGMENT_DEFINITIONS = {
    "🏆 Champion":         {"desc": "Donor paling aktif & generous",
                            "action": "Sapa personal, undang event eksklusif"},
    "💎 Loyal":            {"desc": "Donor reguler dengan kontribusi solid",
                            "action": "Apresiasi rutin, mintai testimoni"},
    "🌱 Potential Loyal":  {"desc": "Donor baru/aktif yang punya potensi besar",
                            "action": "Nurture, ajak ikut program monthly giving"},
    "👋 New Donor":        {"desc": "Baru pertama/kedua kali donasi",
                            "action": "Welcome series, edukasi program"},
    "⚠️ At-Risk":         {"desc": "Dulu aktif, sekarang lama tidak donasi",
                            "action": "PRIORITAS: re-engage via WhatsApp/telepon"},
    "💀 Lost":             {"desc": "Sudah sangat lama tidak donasi",
                            "action": "Win-back campaign atau arsipkan"},
    "😴 Hibernating":      {"desc": "Donor lama-tidak-aktif dengan kontribusi kecil",
                            "action": "Email lite, jangan over-spam"},
    "📦 Lainnya":          {"desc": "Belum masuk segmen mayor",
                            "action": "Monitor, kategorikan ulang quarterly"},
}


def compute_rfm(df: pd.DataFrame, snapshot_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Hitung R, F, M per donor.

    Args:
        df: DataFrame transaksi.
        snapshot_date: Tanggal acuan untuk Recency. Default: max(tgl) + 1 hari.

    Returns:
        DataFrame index=donatur_id, columns=[R, F, M, first_date, last_date,
        program_fav, channel_fav].
    """
    if df.empty:
        return pd.DataFrame()

    if snapshot_date is None:
        snapshot_date = df["tgl"].max() + pd.Timedelta(days=1)

    rfm = df.groupby("donatur_id", observed=True).agg(
        R=("tgl", lambda x: (snapshot_date - x.max()).days),
        F=("nominal", "count"),
        M=("nominal", "sum"),
        first_date=("tgl", "min"),
        last_date=("tgl", "max"),
    )

    # Favorit program & channel — safe terhadap NaN dan empty Series
    def _safe_mode(s):
        s = s.dropna()
        if len(s) == 0:
            return "-"
        m = s.mode()
        return m.iloc[0] if len(m) > 0 else "-"

    rfm["program_fav"] = df.groupby("donatur_id", observed=True)["program"].apply(_safe_mode)
    rfm["channel_fav"] = df.groupby("donatur_id", observed=True)["channel"].apply(_safe_mode)
    return rfm


def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    """Tambahkan R_score, F_score, M_score (1-5 quintile).

    Catatan: Recency dibalik (low R = lebih recent = score 5).
    """
    if rfm.empty:
        return rfm

    out = rfm.copy()

    # qcut dengan duplicates='drop' untuk handle ties di donor dengan F=1
    try:
        out["R_score"] = pd.qcut(out["R"], q=5, labels=[5, 4, 3, 2, 1],
                                  duplicates="drop").astype(int)
    except ValueError:
        out["R_score"] = 3

    try:
        out["F_score"] = pd.qcut(out["F"].rank(method="first"), q=5,
                                  labels=[1, 2, 3, 4, 5]).astype(int)
    except ValueError:
        out["F_score"] = 3

    try:
        out["M_score"] = pd.qcut(out["M"].rank(method="first"), q=5,
                                  labels=[1, 2, 3, 4, 5]).astype(int)
    except ValueError:
        out["M_score"] = 3

    out["RFM_total"] = out["R_score"] + out["F_score"] + out["M_score"]
    return out


def segment_donors(rfm_scored: pd.DataFrame) -> pd.DataFrame:
    """Tag setiap donor dengan segmen actionable.

    Aturan berbasis kombinasi R-F-M score. Bukan satu-satunya cara,
    tapi cukup robust dan mudah dijelaskan ke tim non-teknis.
    """
    if rfm_scored.empty:
        return rfm_scored

    out = rfm_scored.copy()
    R, F, M = out["R_score"], out["F_score"], out["M_score"]

    conditions = [
        # Champion: top di semua dimensi
        (R >= 4) & (F >= 4) & (M >= 4),
        # Loyal: aktif & sering, monetary bisa medium
        (R >= 3) & (F >= 4),
        # At-Risk: dulu sering (F tinggi), tapi sekarang lama (R rendah)
        (R <= 2) & (F >= 3),
        # Potential Loyal: recent + medium frequency
        (R >= 4) & (F.between(2, 3)) & (M >= 3),
        # New Donor: very recent + low frequency
        (R == 5) & (F <= 2),
        # Lost: lama tidak aktif & dulu lumayan
        (R == 1) & (F >= 2),
        # Hibernating: lama + frekuensi rendah + monetary rendah
        (R <= 2) & (F <= 2) & (M <= 2),
    ]
    choices = [
        "🏆 Champion",
        "💎 Loyal",
        "⚠️ At-Risk",
        "🌱 Potential Loyal",
        "👋 New Donor",
        "💀 Lost",
        "😴 Hibernating",
    ]
    out["segment"] = np.select(conditions, choices, default="📦 Lainnya")
    return out


def segment_summary(rfm_segmented: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per segmen: count, total value, % donor, % value."""
    if rfm_segmented.empty:
        return pd.DataFrame()

    out = rfm_segmented.groupby("segment", observed=True).agg(
        n_donor=("M", "count"),
        total_value=("M", "sum"),
        avg_value=("M", "mean"),
        avg_freq=("F", "mean"),
        avg_recency=("R", "mean"),
    )
    out["pct_donor"] = out["n_donor"] / out["n_donor"].sum() * 100
    out["pct_value"] = out["total_value"] / out["total_value"].sum() * 100

    # Tambahkan deskripsi & action
    out["description"] = out.index.map(lambda s: SEGMENT_DEFINITIONS.get(s, {}).get("desc", ""))
    out["action"] = out.index.map(lambda s: SEGMENT_DEFINITIONS.get(s, {}).get("action", ""))

    # Sort: prioritas action (Champion → ... → Hibernating)
    priority = list(SEGMENT_DEFINITIONS.keys())
    out = out.reindex([p for p in priority if p in out.index])
    return out


def at_risk_donors(
    rfm: pd.DataFrame,
    threshold_days: int = 180,
    min_total: float = 0,
) -> pd.DataFrame:
    """Donor at-risk: tidak aktif > threshold_days, sortir by total value desc."""
    if rfm.empty:
        return rfm
    mask = (rfm["R"] > threshold_days) & (rfm["M"] >= min_total)
    return rfm[mask].sort_values("M", ascending=False)


def pareto_curve(donor_totals: pd.Series) -> pd.DataFrame:
    """Pareto: % donor (sortir desc) → % cumulative donasi.

    Returns DataFrame dengan kolom [pct_donor, pct_cumulative].
    """
    if donor_totals.empty:
        return pd.DataFrame(columns=["pct_donor", "pct_cumulative"])

    sorted_tot = donor_totals.sort_values(ascending=False).reset_index(drop=True)
    cumsum_pct = sorted_tot.cumsum() / sorted_tot.sum() * 100
    n_pct = (np.arange(len(sorted_tot)) + 1) / len(sorted_tot) * 100
    return pd.DataFrame({"pct_donor": n_pct, "pct_cumulative": cumsum_pct.values})


def pareto_thresholds(pareto_df: pd.DataFrame, targets: list[int] = [50, 80]) -> dict:
    """Untuk tiap target % donasi, hitung berapa % donor yang menghasilkannya.

    Returns: {target_pct: pct_donor_yang_menghasilkan_target}
    """
    out = {}
    for t in targets:
        mask = pareto_df["pct_cumulative"] >= t
        if mask.any():
            out[t] = float(pareto_df.loc[mask.idxmax(), "pct_donor"])
        else:
            out[t] = None  # target tidak tercapai (data terlalu kecil)
    return out
