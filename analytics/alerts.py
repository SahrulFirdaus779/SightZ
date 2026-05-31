"""
analytics/alerts.py — Generate alert/action items otomatis.

Filosofi: dashboard yang baik tidak hanya tampilkan data, tapi MEMBERITAHU
manajemen apa yang harus dilakukan. Modul ini menerjemahkan pola data
menjadi alert actionable.
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from datetime import date

from config.settings import RAMADAN_PERIODS


def generate_alerts(df: pd.DataFrame, rfm_segmented: pd.DataFrame | None = None) -> list[dict]:
    """Generate list alert dari data terkini.

    Returns: list of {level, icon, title, detail} sorted by severity.
        level: 'bad' (critical) | 'warn' (attention) | 'good' (positive)
    """
    alerts = []
    if df.empty:
        return alerts

    today = pd.Timestamp(df["tgl"].max() + pd.Timedelta(days=1))  # snapshot
    daily = df.groupby(df["tgl"].dt.normalize(), observed=True)["nominal"].sum()

    # ── 1. Channel anomaly: drop >30% week-over-week ─────────────────────
    if "channel" in df.columns:
        recent = df[df["tgl"] >= today - pd.Timedelta(days=14)]
        if len(recent) > 0:
            this_week = recent[recent["tgl"] >= today - pd.Timedelta(days=7)]
            last_week = recent[recent["tgl"] < today - pd.Timedelta(days=7)]
            tw = this_week.groupby("channel", observed=True)["nominal"].sum()
            lw = last_week.groupby("channel", observed=True)["nominal"].sum()
            for ch in tw.index:
                if ch in lw.index and lw[ch] > 5_000_000:  # threshold material
                    delta = (tw[ch] - lw[ch]) / lw[ch] * 100
                    if delta < -30:
                        alerts.append({
                            "level": "warn",
                            "icon": "📉",
                            "title": f"Channel {ch} drop {abs(delta):.0f}%",
                            "detail": f"Minggu ini Rp {tw[ch]/1e6:.1f} jt vs minggu lalu Rp {lw[ch]/1e6:.1f} jt. Cek operasional channel.",
                        })

    # ── 2. At-risk Champion (top donor menjauh) ──────────────────────────
    if rfm_segmented is not None and not rfm_segmented.empty:
        at_risk_champs = rfm_segmented[
            (rfm_segmented["segment"] == "⚠️ At-Risk") &
            (rfm_segmented["M"] > 5_000_000)
        ]
        if len(at_risk_champs) > 0:
            alerts.append({
                "level": "bad",
                "icon": "🚨",
                "title": f"{len(at_risk_champs)} donor major masuk At-Risk",
                "detail": f"Donor dengan total > Rp 5 jt yang sudah lama tidak aktif. Total nilai berisiko: Rp {at_risk_champs['M'].sum()/1e6:.0f} jt. Prioritas re-engage minggu ini.",
            })

    # ── 3. Countdown ke Ramadan berikutnya ───────────────────────────────
    today_date = today.date()
    upcoming_ramadan = None
    for start, end in RAMADAN_PERIODS:
        s = pd.Timestamp(start).date()
        if s > today_date:
            upcoming_ramadan = (s, pd.Timestamp(end).date())
            break

    if upcoming_ramadan:
        s, e = upcoming_ramadan
        days_to = (s - today_date).days
        if 30 <= days_to <= 90:
            alerts.append({
                "level": "warn",
                "icon": "🌙",
                "title": f"H-{days_to} Ramadan {s.year}",
                "detail": f"Mulai siapkan kampanye Ramadan. Tahun lalu rasio Ramadan vs non-Ramadan = 20+ kali lipat. Reserve budget komunikasi & SDM.",
            })
        elif days_to < 30:
            alerts.append({
                "level": "bad",
                "icon": "🌙",
                "title": f"H-{days_to} Ramadan dimulai!",
                "detail": f"Pastikan semua channel siap, staf customer-care bertambah, dan landing-page kampanye live.",
            })

    # ── 4. Hari aktif terakhir: kalau gap > 3 hari, mungkin pipeline mati
    gap = (today - daily.index.max()).days
    if gap > 7:
        alerts.append({
            "level": "bad",
            "icon": "⚠️",
            "title": f"Tidak ada transaksi {gap} hari terakhir",
            "detail": "Cek pipeline data — kemungkinan ETL/sinkronisasi terputus.",
        })

    # ── 5. Positive: bulan ini > rata-rata 6 bulan terakhir ──────────────
    monthly = df.groupby(pd.Grouper(key="tgl", freq="MS"), observed=True)["nominal"].sum()
    if len(monthly) >= 7:
        last_month = monthly.iloc[-1]
        avg_6 = monthly.iloc[-7:-1].mean()
        if last_month > avg_6 * 1.2:
            pct_up = (last_month - avg_6) / avg_6 * 100
            alerts.append({
                "level": "good",
                "icon": "🎉",
                "title": f"Bulan terakhir +{pct_up:.0f}% vs rata-rata 6 bulan",
                "detail": f"Penerimaan bulan ini Rp {last_month/1e6:.0f} jt, di atas baseline. Identifikasi driver-nya & ulang strateginya.",
            })

    # Sort: bad → warn → good
    order = {"bad": 0, "warn": 1, "good": 2}
    alerts.sort(key=lambda x: order.get(x["level"], 3))
    return alerts
