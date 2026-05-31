"""
components/sidebar.py — Sidebar filter terpusat.

Render filter umum dan return dict yang dipakai oleh apply_filters().
State disimpan di st.session_state supaya konsisten antar interaksi.
"""
from __future__ import annotations
import streamlit as st
import pandas as pd

from config.settings import APP_NAME, APP_TAGLINE, TEAM


def render_sidebar(df: pd.DataFrame, meta: dict) -> dict:
    """Render sidebar + return filter dict siap ke apply_filters().

    Args:
        df: DataFrame full (untuk populate options).
        meta: dict dari get_data_meta() — untuk display info.
    """
    with st.sidebar:
        # ── Header ───────────────────────────────────────────────────────
        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:12px;padding:4px 0 12px;">
            <div style="
                width:44px;height:44px;border-radius:10px;
                background:linear-gradient(135deg,#F97316,#EA580C);
                display:flex;align-items:center;justify-content:center;
                font-weight:800;font-size:16px;color:white;
                box-shadow:0 3px 10px rgba(249,115,22,0.4);
                flex-shrink:0;
            ">ZS</div>
            <div>
                <div style="color:#ffffff;font-weight:700;font-size:15px;line-height:1.2;">
                    {APP_NAME}
                </div>
                <div style="color:#94a3b8;font-size:11px;line-height:1.3;margin-top:1px;">
                    Dashboard Penerimaan ZIS
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<hr style='border-color:rgba(255,255,255,0.1);margin:0 0 12px;'>", unsafe_allow_html=True)

        # ── Data status ──────────────────────────────────────────────────
        st.markdown(f"""
        <div style="
            background:rgba(249,115,22,0.12);
            border:1px solid rgba(249,115,22,0.3);
            border-radius:8px;padding:10px 12px;margin-bottom:8px;
        ">
            <div style="color:#fed7aa;font-size:12px;font-weight:600;">
                ✅ {meta['n_transactions']:,} transaksi &nbsp;·&nbsp; {meta['n_donors']:,} donor
            </div>
            <div style="color:#94a3b8;font-size:11px;margin-top:3px;">
                {meta['date_min'].date()} → {meta['date_max'].date()}
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<hr style='border-color:rgba(255,255,255,0.1);margin:8px 0 12px;'>", unsafe_allow_html=True)

        # ── Filter section ───────────────────────────────────────────────
        st.markdown("""
        <div style="color:#94a3b8;font-size:11px;font-weight:700;
             text-transform:uppercase;letter-spacing:0.8px;margin-bottom:8px;">
             🔍 Filter Data
        </div>
        """, unsafe_allow_html=True)

        # Quick presets
        preset = st.radio(
            "Preset cepat",
            ["Semua data", "12 bulan terakhir", "YTD", "Ramadan only", "Custom"],
            horizontal=False, key="preset",
        )

        # Tahun
        years_available = sorted(df["year"].unique())
        if preset == "Semua data":
            default_years = years_available
        elif preset == "12 bulan terakhir":
            cutoff = meta["date_max"] - pd.Timedelta(days=365)
            default_years = sorted(df[df["tgl"] >= cutoff]["year"].unique())
        elif preset == "YTD":
            default_years = [int(meta["date_max"].year)]
        else:  # Ramadan only / Custom
            default_years = years_available

        sel_years = st.multiselect(
            "Tahun", years_available,
            default=default_years,
            key="filter_years",
        )

        # Ramadan toggle
        ramadan_mode_label = st.radio(
            "Periode Ramadan",
            ["Semua", "Ramadan saja", "Non-Ramadan saja"],
            horizontal=True, key="filter_ramadan",
            index=1 if preset == "Ramadan only" else 0,
        )
        ramadan_mode = {
            "Semua": "all",
            "Ramadan saja": "ramadan_only",
            "Non-Ramadan saja": "non_ramadan",
        }[ramadan_mode_label]

        # Channel
        channels_all = sorted(df["channel"].dropna().unique().tolist())
        sel_channels = st.multiselect(
            "Channel", channels_all,
            default=[], key="filter_channels",
            placeholder="Semua channel",
            help="Kosongkan untuk semua channel",
        )

        # Program category
        prog_cats_all = sorted(df["program_cat"].dropna().unique().tolist())
        sel_progcats = st.multiselect(
            "Kategori Program", prog_cats_all,
            default=[], key="filter_progcat",
            placeholder="Semua kategori",
            help="Kosongkan untuk semua kategori",
        )

        # Setoran method
        setoran_all = sorted(df["setoran"].dropna().unique().tolist())
        sel_setoran = st.multiselect(
            "Metode Setoran", setoran_all,
            default=[], key="filter_setoran",
            placeholder="Semua metode",
        )

        # ── Advanced (collapsible) ──────────────────────────────────────
        with st.expander("⚙️ Filter Lanjutan"):
            min_nom = st.number_input(
                "Min nominal (Rp)", min_value=0, value=0, step=10_000,
                key="filter_min_nom",
            )
            max_nom = st.number_input(
                "Max nominal (Rp, 0 = tanpa batas)", min_value=0, value=0, step=100_000,
                key="filter_max_nom",
            )

        st.markdown("<hr style='border-color:rgba(255,255,255,0.1);margin:8px 0 10px;'>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="color:#64748b;font-size:11px;text-align:center;padding-bottom:4px;">
            👥 {TEAM}
        </div>
        """, unsafe_allow_html=True)

    return {
        "years": sel_years if sel_years else None,
        "channels": sel_channels if sel_channels else None,
        "program_cats": sel_progcats if sel_progcats else None,
        "setoran": sel_setoran if sel_setoran else None,
        "ramadan_mode": ramadan_mode,
        "min_nominal": min_nom if min_nom > 0 else None,
        "max_nominal": max_nom if max_nom > 0 else None,
    }
