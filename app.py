"""
ZakatSight — Streamlit Dashboard
Capstone Coding Camp 2026 (DBS Foundation)
Tim: Virgi & Sahrul

Jalankan:
    streamlit run app.py

Prasyarat (sekali jalan):
    python prepare_data.py        # CSV → optimized Parquet

Arsitektur:
    config/      — settings, theme, konstanta
    data/        — loader + filter logic
    analytics/   — kpi, rfm, alerts (pure functions)
    components/  — UI building blocks (sidebar, cards, charts)
    app.py       — orchestrator (file ini)
"""
from __future__ import annotations
import warnings

import streamlit as st
import pandas as pd
import numpy as np

# Suppress hanya warning yang aman, BUKAN semuanya
warnings.filterwarnings("ignore", category=FutureWarning, module="pandas")
warnings.filterwarnings("ignore", category=UserWarning, module="streamlit")

# ── Imports modul ─────────────────────────────────────────────────────────
from config.settings import APP_NAME, ANNUAL_TARGETS, RFM_SCATTER_SAMPLE_SIZE, ML_API_URL, ML_API_TIMEOUT
from config.theme import CUSTOM_CSS

from data.loader import load_data, get_data_meta, apply_filters

from analytics.kpi import (
    format_rp, format_int, format_pct,
    yearly_summary, monthly_summary, overview_kpis,
    target_progress, channel_summary, program_category_summary,
    ramadan_effect,
)
from analytics.rfm import (
    compute_rfm, score_rfm, segment_donors, segment_summary,
    at_risk_donors, pareto_curve, pareto_thresholds,
)
from analytics.alerts import generate_alerts

from components.ui import (
    metric_card, hero_target_card, section_title,
    insight_box, render_alert_center, sample_note,
)
from components.charts import (
    monthly_trend_chart, yoy_growth_chart, monthly_heatmap_chart,
    segment_treemap_chart, pareto_chart, rfm_scatter_chart,
    program_composition_bar_chart, program_yearly_trend_lines_chart,
    channel_bar_chart, dow_volume_chart, nominal_distribution_chart,
    setoran_comparison_chart,
    daily_series_chart, ramadan_dow_comparison_chart,
)
from components.sidebar import render_sidebar


# ══════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title=f"{APP_NAME} Dashboard",
    page_icon="🕌",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ── Page header bar ───────────────────────────────────────────────────────
st.markdown("""
<div style="
    display:flex;align-items:center;justify-content:space-between;
    padding:10px 0 14px;
    border-bottom:2px solid #F97316;
    margin-bottom:20px;
">
    <div style="display:flex;align-items:center;gap:14px;">
        <div style="
            width:42px;height:42px;border-radius:10px;
            background:linear-gradient(135deg,#F97316,#EA580C);
            display:flex;align-items:center;justify-content:center;
            font-weight:800;font-size:16px;color:white;
            box-shadow:0 3px 12px rgba(249,115,22,0.35);
        ">ZS</div>
        <div>
            <div style="font-size:20px;font-weight:800;color:#1B2B4B;letter-spacing:-0.5px;line-height:1.1;">ZakatSight</div>
            <div style="font-size:12px;color:#94a3b8;font-weight:500;margin-top:1px;">Dashboard Penerimaan ZIS — Capstone Coding Camp 2026</div>
        </div>
    </div>
    <div style="
        background:#F97316;color:white;font-size:12px;font-weight:700;
        padding:6px 14px;border-radius:20px;
        box-shadow:0 2px 8px rgba(249,115,22,0.3);
        letter-spacing:0.3px;
    ">🔴 LIVE</div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# LOAD DATA & SIDEBAR
# ══════════════════════════════════════════════════════════════════════════
df_full = load_data()
meta = get_data_meta(df_full)
filters = render_sidebar(df_full, meta)
df = apply_filters(df_full, **filters)

# Empty-state guard — kalau filter terlalu agresif
if df.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Longgarkan filter di sidebar.")
    st.stop()


# ══════════════════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════════════════
tab_exec, tab_prog, tab_crm, tab_forecast, tab_ops = st.tabs([
    "📊 Overview",
    "📋 Program",
    "👥 CRM & Donor",
    "🤖 Forecast",
    "⚙️ Operasional",
])


# ══════════════════════════════════════════════════════════════════════════
# TAB 1 — EXECUTIVE OVERVIEW
# ══════════════════════════════════════════════════════════════════════════
with tab_exec:
    kpis = overview_kpis(df)
    yearly = yearly_summary(df)
    monthly = monthly_summary(df)

    # ── Hero: progress vs target ─────────────────────────────────────────
    latest_year = kpis["latest_year"]
    target_this_year = ANNUAL_TARGETS.get(latest_year) if latest_year else None
    progress = target_progress(kpis["latest_year_total"] or 0, target_this_year)

    # ── Top row: Hero (left) + Alerts (right) ───────────────────────────
    top_left, top_right = st.columns([2, 1])
    with top_left:
        eta_msg = progress.get("eta_message")
        hero_target_card(
            title=f"Penerimaan {latest_year}",
            actual=kpis["latest_year_total"] or 0,
            target=target_this_year,
            period_label=f"per {meta['date_max'].date()}",
            eta_message=eta_msg,
        )

    with top_right:
        section_title("🔔 Alert & Action Items")

        critical_only = st.toggle(
            "Hanya alert kritikal",
            value=True,
            key="alerts_critical_only",
            help="Tampilkan hanya level bad + warn agar lebih ringkas (deteksi alert tetap sama).",
        )

        # Compute RFM untuk alert (cached di bawah, tapi kita panggil cached call sekali)
        @st.cache_data(show_spinner=False)
        def _alerts_rfm(_df):
            rfm = compute_rfm(_df)
            scored = score_rfm(rfm)
            return segment_donors(scored)

        rfm_segmented_for_alerts = _alerts_rfm(df) if len(df) > 0 else None
        alerts = generate_alerts(df, rfm_segmented_for_alerts)
        if critical_only:
            alerts = [a for a in alerts if a.get("level") in ("bad", "warn")]
        # Lebih ringkas di kolom sempit
        render_alert_center(alerts, max_show=2, n_columns=1)

    st.divider()

    # ── KPI Strip ─────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Total (Filter)", format_rp(kpis["total"]),
                    color="primary",
                    help_text=f"{format_int(kpis['n_tx'])} transaksi")
    with c2:
        metric_card(f"Penerimaan {latest_year}",
                    format_rp(kpis["latest_year_total"]),
                    delta=kpis["yoy_pct"], delta_label="vs tahun lalu",
                    color="good" if (kpis["yoy_pct"] or 0) >= 0 else "bad")
    with c3:
        metric_card("Donor Unik", format_int(kpis["n_donor"]),
                    color="info",
                    help_text=f"Avg {format_rp(kpis['total'] / kpis['n_donor']) if kpis['n_donor'] else '—'} per donor")
    with c4:
        metric_card("Avg per Transaksi", format_rp(kpis["avg_tx"]),
                    color="accent",
                    help_text=f"Median {format_rp(df['nominal'].median())}")
    with c5:
        # Ramadan effect
        rmd = ramadan_effect(df)
        ratio = rmd["ratio"]
        metric_card("Ramadan Effect",
                    f"{ratio:.1f}×" if ratio else "—",
                    color="good",
                    help_text=f"Rata-rata harian saat Ramadan vs hari biasa")

    st.divider()

    # ── Tren Bulanan ─────────────────────────────────────────────────────
    section_title("Tren Penerimaan Bulanan")
    target_monthly = (target_this_year / 12) if target_this_year else None
    st.plotly_chart(monthly_trend_chart(monthly, target_monthly), use_container_width=True, key="monthly_trend")

    if rmd["ratio"]:
        insight_box(
            f"⚡ <b>Ramadan effect ~{rmd['ratio']:.1f}× lipat</b> non-Ramadan "
            f"(Rp {rmd['ramadan_daily']/1e6:.0f} jt/hari vs "
            f"Rp {rmd['non_ramadan_daily']/1e6:.0f} jt/hari). "
            f"<b>Aksi:</b> H-30 Ramadan, gandakan staf customer-care & pre-launch landing page kampanye."
        )

    st.divider()

    # ── RQ2: Faktor Penentu Nominal ──────────────────────────────────────
    section_title("🔬 Faktor Penentu Nominal Donasi  <small style='font-size:13px;color:#6b7280'>(RQ2)</small>")
    insight_box(
        "📐 <b>RQ2 — Faktor berpengaruh terhadap besaran nominal donasi.</b> "
        "Empat faktor dianalisis: periode Ramadan, kategori program, channel pembayaran, "
        "dan hari dalam seminggu. Perbandingan rata-rata nominal per kelompok mengungkap "
        "faktor mana yang paling membedakan perilaku donasi.",
        variant="info"
    )

    import plotly.graph_objects as _go_rq2

    _rq2_cols = st.columns(2)

    # ── Faktor 1: Ramadan vs Non-Ramadan ─────────────────────────────
    with _rq2_cols[0]:
        _rmd_avg = df.groupby("is_ramadan", observed=True)["nominal"].mean().reset_index()
        _rmd_avg["label"] = _rmd_avg["is_ramadan"].map({True: "Ramadan", False: "Non-Ramadan"})
        _rmd_avg["color"] = _rmd_avg["is_ramadan"].map({True: "#16a34a", False: "#64748b"})
        _fig_rmd = _go_rq2.Figure(_go_rq2.Bar(
            x=_rmd_avg["label"], y=_rmd_avg["nominal"] / 1e6,
            marker_color=_rmd_avg["color"],
            text=[f"Rp {v:.2f} jt" for v in _rmd_avg["nominal"] / 1e6],
            textposition="outside",
        ))
        _fig_rmd.update_layout(
            title="Ramadan vs Non-Ramadan",
            yaxis_title="Rata-rata Nominal (Juta Rp)",
            height=320, margin=dict(t=48, b=10, l=10, r=10),
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        )
        st.plotly_chart(_fig_rmd, use_container_width=True, key="rmd")

    # ── Faktor 2: per Kategori Program ───────────────────────────────
    with _rq2_cols[1]:
        _prog_avg = (
            df.groupby("program_cat", observed=True)["nominal"]
            .mean().sort_values(ascending=True).reset_index()
        )
        _fig_prog = _go_rq2.Figure(_go_rq2.Bar(
            x=_prog_avg["nominal"] / 1e6, y=_prog_avg["program_cat"],
            orientation="h", marker_color="#0f766e",
            text=[f"Rp {v:.2f} jt" for v in _prog_avg["nominal"] / 1e6],
            textposition="outside",
        ))
        _fig_prog.update_layout(
            title="per Kategori Program",
            xaxis_title="Rata-rata Nominal (Juta Rp)",
            height=320, margin=dict(t=48, b=10, l=10, r=10),
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        )
        st.plotly_chart(_fig_prog, use_container_width=True, key="prog")

    _rq2_cols2 = st.columns(2)

    # ── Faktor 3: per Channel ─────────────────────────────────────────
    with _rq2_cols2[0]:
        _ch_avg = (
            df.groupby("channel", observed=True)["nominal"]
            .mean().sort_values(ascending=True).reset_index()
            .tail(12)  # top 12 channel
        )
        _fig_ch = _go_rq2.Figure(_go_rq2.Bar(
            x=_ch_avg["nominal"] / 1e6, y=_ch_avg["channel"],
            orientation="h", marker_color="#3b82f6",
            text=[f"Rp {v:.2f} jt" for v in _ch_avg["nominal"] / 1e6],
            textposition="outside",
        ))
        _fig_ch.update_layout(
            title="per Channel Pembayaran",
            xaxis_title="Rata-rata Nominal (Juta Rp)",
            height=340, margin=dict(t=48, b=10, l=10, r=10),
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        )
        st.plotly_chart(_fig_ch, use_container_width=True, key="channel")

    # ── Faktor 4: per Hari dalam Seminggu ────────────────────────────
    with _rq2_cols2[1]:
        from config.settings import DOW_NAMES_ID_FULL as _DOW_NAMES
        _dow_avg = df.groupby("dow", observed=True)["nominal"].mean().reset_index()
        _dow_avg["hari"] = _dow_avg["dow"].apply(
            lambda d: _DOW_NAMES[int(d)] if pd.notna(d) and int(d) < len(_DOW_NAMES) else str(d)
        )
        _fig_dow = _go_rq2.Figure(_go_rq2.Bar(
            x=_dow_avg["hari"], y=_dow_avg["nominal"] / 1e6,
            marker_color="#d97706",
            text=[f"Rp {v:.2f} jt" for v in _dow_avg["nominal"] / 1e6],
            textposition="outside",
        ))
        _fig_dow.update_layout(
            title="per Hari dalam Seminggu",
            yaxis_title="Rata-rata Nominal (Juta Rp)",
            height=340, margin=dict(t=48, b=10, l=10, r=10),
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        )
        st.plotly_chart(_fig_dow, use_container_width=True, key="dow")

    # Ringkasan faktor
    _factors = {
        "Ramadan vs Non-Ramadan": rmd["ratio"] if rmd["ratio"] else 1.0,
    }
    if not df.empty and "program_cat" in df.columns:
        _pc_avg = df.groupby("program_cat", observed=True)["nominal"].mean()
        _factors["Program (max/min)"] = round(_pc_avg.max() / max(_pc_avg.min(), 1), 1)
    if not df.empty and "channel" in df.columns:
        _ch_avg2 = df.groupby("channel", observed=True)["nominal"].mean()
        _factors["Channel (max/min)"] = round(_ch_avg2.max() / max(_ch_avg2.min(), 1), 1)
    _dom_factor = max(_factors, key=_factors.get)
    insight_box(
        f"🔑 <b>Faktor paling dominan: {_dom_factor}</b> "
        f"(rasio {_factors[_dom_factor]:.1f}×). "
        "Temuan ini konsisten dengan literatur perilaku donasi Islami — "
        "momen spiritual seperti Ramadan secara signifikan meningkatkan motivasi berdonasi. "
        "<b>Implikasi model AI:</b> fitur <code>is_ramadan</code> dan "
        "<code>days_to_eid</code> menjadi fitur terpenting dalam prediksi.",
        variant="info"
    )

    st.divider()

    # ── YoY + Heatmap ────────────────────────────────────────────────────
    section_title("YoY Growth per Tahun")
    st.plotly_chart(yoy_growth_chart(yearly), use_container_width=True, key="yoy_growth")

    st.divider()

    section_title("Heatmap Bulanan")
    st.plotly_chart(monthly_heatmap_chart(df), use_container_width=True, key="monthly_heatmap")


# ══════════════════════════════════════════════════════════════════════════
# TAB 2 — DONOR CRM
# ══════════════════════════════════════════════════════════════════════════
with tab_crm:
    # Cache RFM agar tidak dihitung ulang setiap rerun
    @st.cache_data(show_spinner="Menghitung RFM...")
    def _compute_full_rfm(_df):
        rfm = compute_rfm(_df)
        scored = score_rfm(rfm)
        return segment_donors(scored)

    rfm_seg = _compute_full_rfm(df)
    seg_summary = segment_summary(rfm_seg)

    # ── KPI Donor ────────────────────────────────────────────────────────
    n_donors = len(rfm_seg)
    one_time_pct = (rfm_seg["F"] == 1).mean() * 100 if n_donors else 0
    repeat_pct = 100 - one_time_pct
    champion_n = (rfm_seg["segment"] == "🏆 Champion").sum()
    at_risk_n = (rfm_seg["segment"] == "⚠️ At-Risk").sum()
    at_risk_value = rfm_seg.loc[rfm_seg["segment"] == "⚠️ At-Risk", "M"].sum()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Total Donor Unik", format_int(n_donors), color="primary")
    with c2:
        metric_card("One-time Donor", f"{one_time_pct:.1f}%",
                    color="bad" if one_time_pct > 60 else "warn",
                    help_text="Prioritas: convert ke repeat")
    with c3:
        metric_card("Champion", format_int(champion_n),
                    color="good",
                    help_text="Top-tier — relationship manage")
    with c4:
        metric_card("Nilai At-Risk", format_rp(at_risk_value),
                    color="warn",
                    help_text=f"{at_risk_n:,} donor butuh re-engage")

    st.divider()

    # ── Segment Treemap ──────────────────────────────────────────────────
    section_title("Segmentasi Donor — Klik segmen untuk filter")
    col_t, col_table = st.columns([2, 1])
    with col_t:
        st.plotly_chart(segment_treemap_chart(seg_summary),
                        use_container_width=True, key="segment_treemap")
    with col_table:
        st.markdown("**Ringkasan Segmen**")
        display_df = seg_summary[["n_donor", "pct_donor", "pct_value"]].copy()
        display_df.columns = ["Donor", "% Donor", "% Nilai"]
        display_df["% Donor"] = display_df["% Donor"].round(1)
        display_df["% Nilai"] = display_df["% Nilai"].round(1)
        st.dataframe(display_df, use_container_width=True, height=420)

    if one_time_pct > 50:
        insight_box(
            f"🚨 <b>{one_time_pct:.1f}% donor hanya donasi 1×</b> — "
            f"prioritas CRM: konversi ke repeat donor lewat welcome series, "
            f"laporan dampak personal, dan ajakan monthly giving.",
            variant="bad"
        )

    st.divider()

    # ── Pareto ───────────────────────────────────────────────────────────
    section_title("Pareto — Konsentrasi Penerimaan")
    pareto_df = pareto_curve(rfm_seg["M"])
    thresholds = pareto_thresholds(pareto_df, [50, 80])
    col_p, col_pinsight = st.columns([2, 1])
    with col_p:
        st.plotly_chart(pareto_chart(pareto_df, thresholds),
                        use_container_width=True, key="pareto")
    with col_pinsight:
        st.markdown("**Aksi Berdasarkan Pareto**")
        if thresholds[50] is not None:
            top_count = int(n_donors * thresholds[50] / 100)
            st.markdown(f"""
            - **Top {thresholds[50]:.1f}% donor** ({top_count:,} orang) →
              menghasilkan 50% total donasi.
            - **Major-donor program**: 1-on-1 relationship management,
              cultivation visit, laporan personal.
            """)
        if thresholds[80] is not None:
            mid_count = int(n_donors * thresholds[80] / 100)
            st.markdown(f"""
            - **Top {thresholds[80]:.1f}% donor** ({mid_count:,} orang) →
              menghasilkan 80% total donasi.
            - Sisanya (long tail) → otomasi via email/WhatsApp blast.
            """)

    st.divider()

    # ── At-Risk Donor Table — Action List ────────────────────────────────
    section_title("📞 Action List: Donor At-Risk")
    threshold_days = st.slider(
        "Threshold tidak aktif (hari)", 90, 365, 180, step=15,
        help="Donor yang tidak donasi lebih dari X hari masuk daftar prioritas.",
    )
    at_risk_full = at_risk_donors(rfm_seg, threshold_days=threshold_days)

    col_table, col_summary = st.columns([3, 1])
    with col_table:
        show = at_risk_full.head(200).copy()
        show["M"] = show["M"].apply(format_rp)
        show.columns = ["Recency (hari)", "Frekuensi", "Total Donasi",
                        "Pertama", "Terakhir", "Program Favorit", "Channel Favorit",
                        "R Score", "F Score", "M Score", "RFM Total", "Segmen"]
        st.dataframe(show, use_container_width=True, height=400)
        sample_note(f"Menampilkan top-200 dari {len(at_risk_full):,} donor "
                    f"at-risk, sortir by total value.")
    with col_summary:
        st.metric("Total At-Risk", f"{len(at_risk_full):,} donor")
        st.metric("Nilai At-Risk", format_rp(at_risk_full["M"].sum()))
        st.metric("Avg per Donor", format_rp(at_risk_full["M"].mean()))

        # Export CSV
        csv = at_risk_full.head(500).to_csv(index=True).encode("utf-8")
        st.download_button(
            "📥 Export untuk Tim CRM (CSV)",
            data=csv,
            file_name=f"at_risk_donors_{meta['date_max'].date()}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.divider()

    # ── RFM Scatter (didemos saja, sampled) ──────────────────────────────
    section_title("RFM Scatter — Eksplorasi Lanjutan")
    multi = rfm_seg[rfm_seg["F"] >= 2]
    sample = multi.sample(min(RFM_SCATTER_SAMPLE_SIZE, len(multi)), random_state=42)
    st.plotly_chart(rfm_scatter_chart(sample), use_container_width=True, key="rfm_scatter")
    sample_note(
        f"Scatter menampilkan sampel acak {len(sample):,} dari "
        f"{len(multi):,} donor multi-transaksi. "
        f"Donor F=1 (one-time) tidak ditampilkan agar tidak mengaburkan pola."
    )


# ══════════════════════════════════════════════════════════════════════════
# TAB 3 — PROGRAM ANALYTICS
# ══════════════════════════════════════════════════════════════════════════
with tab_prog:
    cat_stats = program_category_summary(df)
    if cat_stats.empty:
        st.warning("Tidak ada data program.")
        st.stop()

    # KPI
    top_cat = cat_stats.index[0]
    top_pct = cat_stats.iloc[0]["pct"]
    zakat_total = cat_stats.loc["Zakat", "total"] if "Zakat" in cat_stats.index else 0
    wakaf_pct = cat_stats.loc["Wakaf", "pct"] if "Wakaf" in cat_stats.index else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Kategori Terbesar", f"{top_cat}",
                    color="primary", help_text=f"{top_pct:.1f}% revenue")
    with c2:
        metric_card("Total Program Aktif", format_int(df["program"].nunique()),
                    color="info")
    with c3:
        metric_card("Total Zakat", format_rp(zakat_total), color="accent")
    with c4:
        metric_card("Median per Tx", format_rp(df["nominal"].median()),
                    color="good")

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        section_title("Komposisi Penerimaan")
        st.plotly_chart(program_composition_bar_chart(cat_stats), use_container_width=True, key="program_comp_bar")
    with col_b:
        section_title("Tren per Kategori")
        st.plotly_chart(program_yearly_trend_lines_chart(df), use_container_width=True, key="program_trend_lines")

    if wakaf_pct < 5 and wakaf_pct > 0:
        insight_box(
            f"📊 <b>Zakat dominan ({top_pct:.1f}%)</b>, <b>Wakaf hanya {wakaf_pct:.1f}%</b>. "
            f"Wakaf adalah area pertumbuhan: instrumen tahan lama dengan dampak multi-generasi. "
            f"<b>Aksi:</b> launching kampanye wakaf produktif dengan target spesifik.",
            variant="info"
        )

    st.divider()

    # ── Top Programs by Avg Nominal ──────────────────────────────────────
    section_title("Top Program by Rata-rata Nominal")
    min_tx = st.slider("Minimum transaksi", 30, 1000, 100, step=10)

    prog_stats = df.groupby("program", observed=True).agg(
        n=("nominal", "count"),
        median=("nominal", "median"),
        mean=("nominal", "mean"),
        total=("nominal", "sum"),
    ).reset_index()
    prog_stats = prog_stats[prog_stats["n"] >= min_tx].sort_values("mean", ascending=False)

    if prog_stats.empty:
        st.info(f"Tidak ada program dengan ≥ {min_tx} transaksi. Turunkan threshold.")
    else:
        top12 = prog_stats.head(12).iloc[::-1]
        import plotly.graph_objects as go
        fig = go.Figure(go.Bar(
            x=top12["mean"] / 1e6, y=top12["program"],
            orientation="h",
            marker_color="#d97706",
            text=[f"Rp {m:.1f} jt (n={n:,})" for m, n in zip(top12["mean"]/1e6, top12["n"])],
            textposition="outside",
        ))
        fig.update_layout(
            height=max(360, len(top12) * 36 + 80),
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis_title="Rata-rata Nominal (Juta Rp)",
            plot_bgcolor="#ffffff",
            title=f"Top {len(top12)} Program by Avg Nominal (min {min_tx} tx)",
        )
        st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════
# TAB 4 — FORECASTING
# ══════════════════════════════════════════════════════════════════════════
with tab_forecast:
    # ── Koneksi ke ML API ────────────────────────────────────────────────
    import requests as _req

    @st.cache_data(ttl=300, show_spinner=False)
    def _fetch_model_info():
        try:
            r = _req.get(f"{ML_API_URL}/forecast/model-info", timeout=ML_API_TIMEOUT)
            r.raise_for_status()
            return r.json(), None
        except Exception as e:
            return None, str(e)

    @st.cache_data(ttl=300, show_spinner=False)
    def _fetch_historical():
        try:
            r = _req.get(
                f"{ML_API_URL}/forecast/historical",
                params={"start_date": "2021-01-01",
                        "end_date": pd.Timestamp.today().date().isoformat()},
                timeout=ML_API_TIMEOUT,
            )
            r.raise_for_status()
            return pd.DataFrame(r.json()["data"]), None
        except Exception as e:
            return None, str(e)

    @st.cache_data(ttl=300, show_spinner=False)
    def _fetch_forecast(n_days: int = 30):
        try:
            r = _req.post(f"{ML_API_URL}/forecast/range",
                          json={"n_days": n_days}, timeout=ML_API_TIMEOUT)
            r.raise_for_status()
            return r.json(), None
        except Exception as e:
            return None, str(e)

    with st.spinner("Menghubungi ML API Railway..."):
        model_info, err_info = _fetch_model_info()
        hist_df,    err_hist = _fetch_historical()
        fc_data,    err_fc   = _fetch_forecast(30)

    api_ok = model_info is not None

    if not api_ok:
        st.warning(
            f"\u26a0\ufe0f ML API tidak dapat dihubungi ({err_info}). "
            "Menampilkan analisis EDA sebagai fallback. "
            "Pastikan Railway service aktif dan URL di `config/settings.py` sudah benar."
        )

    # ══ BAGIAN A: Performa Model (RQ4) ══════════════════════════════════
    section_title("\U0001f3af Performa Model AI  "
                  "<small style='font-size:13px;color:#6b7280'>(RQ4 — Akurasi Prediksi)</small>")

    if api_ok:
        metrics = model_info.get("final_metrics", {})
        arch    = model_info.get("architecture", "\u2014")
        ver     = model_info.get("model_version", "\u2014")
        h_range = model_info.get("history_range", {})

        _mc1, _mc2, _mc3, _mc4 = st.columns(4)
        with _mc1:
            metric_card("R\u00b2 Score",
                        f"{metrics.get('r2', 0):.3f}",
                        color="good" if metrics.get("r2", 0) >= 0.8 else "warn",
                        help_text="Koefisien Determinasi (1.0 = sempurna)")
        with _mc2:
            metric_card("MASE",
                        f"{metrics.get('mase', 0):.4f}",
                        color="good" if metrics.get("mase", 0) <= 1.5 else "warn",
                        help_text="< 1.0 = lebih baik dari naive forecast")
        with _mc3:
            tol = metrics.get("tolerance_acc_30pct")
            metric_card("Akurasi \u00b130%",
                        f"{tol:.1f}%" if tol else "\u2014",
                        color="good" if (tol or 0) >= 25 else "warn",
                        help_text="% prediksi dalam batas \u00b130% dari nilai aktual")
        with _mc4:
            metric_card("Versi Model", ver, color="info", help_text=arch)

        _sm1, _sm2, _sm3 = st.columns(3)
        with _sm1:
            metric_card("MAPE All", f"{metrics.get('mape_all', 0):.1f}%",
                        color="info", help_text="Semua periode")
        with _sm2:
            metric_card("MAPE Ramadan", f"{metrics.get('mape_ramadan', 0):.1f}%",
                        color="good" if metrics.get("mape_ramadan", 100) < 45 else "warn",
                        help_text="Khusus bulan Ramadan")
        with _sm3:
            metric_card("MAPE Non-Ramadan", f"{metrics.get('mape_non_ramadan', 0):.1f}%",
                        color="info", help_text="Di luar Ramadan")

        insight_box(
            f"\U0001f916 <b>Model {arch}</b> (versi {ver}) "
            f"dilatih pada {h_range.get('n_days', '\u2014')} hari data historis "
            f"({h_range.get('start', '\u2014')} \u2192 {h_range.get('end', '\u2014')}). "
            f"R\u00b2 = <b>{metrics.get('r2', 0):.3f}</b> menunjukkan model menjelaskan "
            f"{metrics.get('r2', 0)*100:.1f}% variansi penerimaan harian. "
            f"MAPE lebih rendah di Ramadan karena pola Ramadan lebih konsisten antar tahun.",
            variant="info"
        )
    else:
        # EDA fallback — karakteristik time series
        _daily_local = df.groupby(df["tgl"].dt.normalize(), observed=True)["nominal"].sum()
        if len(_daily_local) > 1:
            _daily_local = _daily_local.reindex(
                pd.date_range(_daily_local.index.min(), _daily_local.index.max(), freq="D"),
                fill_value=0,
            )
        _log_daily = np.log1p(_daily_local)
        section_title("Karakteristik Time Series (EDA Baseline)")
        col_ac, col_ts = st.columns([1, 2])
        with col_ac:
            ac_data = {lag: _log_daily.autocorr(lag) for lag in [1, 7, 14, 30, 90, 365]}
            st.dataframe(pd.DataFrame({
                "Lag (hari)": list(ac_data.keys()),
                "Autocorrelation": [round(v, 3) if v is not None and not pd.isna(v) else None
                                    for v in ac_data.values()],
            }), use_container_width=True, hide_index=True, height=260)
        with col_ts:
            st.plotly_chart(daily_series_chart(_daily_local, log_scale=False), use_container_width=True, key="daily_series_local")

    st.divider()

    # ══ BAGIAN B: Historis + Prediksi 30 Hari ═══════════════════════════
    section_title("\U0001f4c8 Tren Historis & Prediksi 30 Hari ke Depan")

    if api_ok and hist_df is not None and fc_data is not None:
        import plotly.graph_objects as _go_fc

        hist_df["date"] = pd.to_datetime(hist_df["date"])
        fc_df = pd.DataFrame(fc_data["forecasts"])
        fc_df["date"]  = pd.to_datetime(fc_df["date"])

        _fig_fc = _go_fc.Figure()
        _fig_fc.add_trace(_go_fc.Scatter(
            x=hist_df["date"], y=hist_df["total_nominal"] / 1e6,
            name="Historis Aktual",
            line=dict(color="#0f766e", width=1.5), mode="lines",
        ))
        _fig_fc.add_trace(_go_fc.Scatter(
            x=fc_df["date"], y=fc_df["predicted_rupiah"] / 1e6,
            name="Prediksi Model",
            line=dict(color="#d97706", width=2, dash="dash"),
            mode="lines+markers", marker=dict(size=4),
        ))
        _fig_fc.add_vline(
            x=pd.Timestamp.today().normalize().timestamp() * 1000,
            line_dash="dot", line_color="#6b7280",
            annotation_text="Hari Ini", annotation_position="top right",
        )
        _fig_fc.update_layout(
            height=440, margin=dict(l=10, r=10, t=30, b=10),
            yaxis_title="Nominal (Juta Rp)", xaxis_title="",
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            hovermode="x unified",
        )
        st.plotly_chart(_fig_fc, use_container_width=True)

        _total_pred = fc_data.get("total_predicted_rupiah", 0)
        _avg_pred   = fc_data.get("avg_daily_rupiah", 0)
        insight_box(
            f"\U0001f52e <b>Total prediksi 30 hari: Rp {_total_pred/1e9:.2f} M</b> "
            f"(rata-rata Rp {_avg_pred/1e6:.1f} jt/hari). "
            "Prediksi real-time dari ML API Railway.",
            variant="info"
        )
    else:
        _daily_l2 = df.groupby(df["tgl"].dt.normalize(), observed=True)["nominal"].sum()
        if len(_daily_l2) > 1:
            _daily_l2 = _daily_l2.reindex(
                pd.date_range(_daily_l2.index.min(), _daily_l2.index.max(), freq="D"),
                fill_value=0,
            )
        st.plotly_chart(daily_series_chart(_daily_l2, log_scale=False), use_container_width=True, key="daily_series_fallback")

    st.divider()

    # ══ BAGIAN C: Pola Musiman ═══════════════════════════════════════════
    section_title("\U0001f4c5 Pola Musiman: Ramadan vs Non-Ramadan per Hari")
    st.plotly_chart(ramadan_dow_comparison_chart(df), use_container_width=True)
    insight_box(
        "\U0001f4d0 <b>Insight untuk model:</b> "
        "Pola Jumat paling menonjol saat Ramadan. "
        "Fitur <code>is_ramadan \u00d7 dow</code> (interaction term) wajib dimasukkan "
        "untuk menangkap pola ini secara akurat.",
        variant="default"
    )


# ══════════════════════════════════════════════════════════════════════════
# TAB 5 — OPERASIONAL
# ══════════════════════════════════════════════════════════════════════════
with tab_ops:
    # ── Channel Performance ──────────────────────────────────────────────
    section_title("Performa Channel")
    ch_stats = channel_summary(df)

    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.plotly_chart(channel_bar_chart(ch_stats, top_n=15),
                        use_container_width=True)
    with col_b:
        st.markdown("**Tabel Lengkap**")
        ch_display = ch_stats.head(20).copy()
        ch_display["Total"] = ch_display["total"].apply(format_rp)
        ch_display["Avg/Tx"] = ch_display["avg"].apply(format_rp)
        st.dataframe(
            ch_display[["Total", "n_tx", "n_donor", "Avg/Tx"]].rename(columns={
                "n_tx": "N Tx", "n_donor": "Donor"}),
            use_container_width=True, height=400,
        )

    st.divider()

    # ── Setoran Method ───────────────────────────────────────────────────
    section_title("Analisis Metode Setoran")
    st.plotly_chart(setoran_comparison_chart(df), use_container_width=True)

    if "Transfer" in df["setoran"].unique() and "Tunai" in df["setoran"].unique():
        transfer_pct = (df["setoran"] == "Transfer").mean() * 100
        insight_box(
            f"💳 <b>Transfer = {transfer_pct:.1f}% transaksi</b> — "
            f"donor sangat digital. Median Transfer biasanya 2× Tunai → "
            f"donor transfer lebih terencana. "
            f"<b>Aksi:</b> investasi UX donation page & speed payment gateway adalah prioritas.",
            variant="info"
        )

    st.divider()

    # ── Pola Harian & Distribusi ─────────────────────────────────────────
    section_title("Pola Harian & Distribusi Nominal")
    col_x, col_y = st.columns(2)
    with col_x:
        st.plotly_chart(dow_volume_chart(df), use_container_width=True)
    with col_y:
        st.plotly_chart(nominal_distribution_chart(df), use_container_width=True)

    # Insight harian
    dow_totals = df.groupby("dow", observed=True)["nominal"].sum()
    if len(dow_totals) > 0:
        peak_dow = dow_totals.idxmax()
        from config.settings import DOW_NAMES_ID_FULL
        peak_name = DOW_NAMES_ID_FULL[peak_dow]
        insight_box(
            f"📅 Hari dengan total penerimaan tertinggi: <b>{peak_name}</b>. "
            f"Pertimbangkan jadwalkan campaign push & email blast di hari ini.",
            variant="default"
        )

    st.divider()

    # ── RQ1: Performa Relawan ─────────────────────────────────────────────
    section_title("🤝 Performa Relawan  <small style='font-size:13px;color:#6b7280'>(RQ1 — breakdown by relawan)</small>")

    if "relawan" in df.columns and df["relawan"].notna().any():
        import plotly.graph_objects as _go_relawan

        _rel_stats = (
            df.groupby("relawan", observed=True)
            .agg(
                total_nominal=("nominal", "sum"),
                n_transaksi=("nominal", "count"),
                avg_nominal=("nominal", "mean"),
                n_donor=("donatur_id", "nunique"),
            )
            .reset_index()
            .sort_values("total_nominal", ascending=False)
        )
        _top_relawan = _rel_stats.head(20)

        col_rel_a, col_rel_b = st.columns([2, 1])
        with col_rel_a:
            _fig_rel = _go_relawan.Figure(_go_relawan.Bar(
                x=_top_relawan["total_nominal"] / 1e6,
                y=_top_relawan["relawan"],
                orientation="h",
                marker_color="#0f766e",
                text=[f"Rp {v:.1f} jt ({n:,} tx)"
                      for v, n in zip(_top_relawan["total_nominal"]/1e6,
                                      _top_relawan["n_transaksi"])],
                textposition="outside",
            ))
            _fig_rel.update_layout(
                title=f"Top {len(_top_relawan)} Relawan by Total Nominal",
                xaxis_title="Total Nominal (Juta Rp)",
                height=max(360, len(_top_relawan) * 28 + 80),
                margin=dict(l=10, r=10, t=48, b=10),
                plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
            )
            st.plotly_chart(_fig_rel, use_container_width=True)

        with col_rel_b:
            st.markdown("**Tabel Relawan**")
            _rel_disp = _top_relawan.copy()
            _rel_disp["Total"] = _rel_disp["total_nominal"].apply(format_rp)
            _rel_disp["Avg/Tx"] = _rel_disp["avg_nominal"].apply(format_rp)
            st.dataframe(
                _rel_disp[["relawan", "Total", "n_transaksi", "n_donor", "Avg/Tx"]]
                .rename(columns={"relawan": "Relawan",
                                 "n_transaksi": "N Tx", "n_donor": "Donor"}),
                use_container_width=True, hide_index=True, height=400,
            )

        _top_name  = _top_relawan.iloc[0]["relawan"] if len(_top_relawan) else "—"
        _top_total = _top_relawan.iloc[0]["total_nominal"] if len(_top_relawan) else 0
        insight_box(
            f"🏅 Relawan dengan penerimaan terbesar: <b>{_top_name}</b> "
            f"(Rp {_top_total/1e6:.1f} jt). "
            "Analisis performa relawan membantu tim manajemen mengidentifikasi "
            "relawan terbaik untuk diberi insentif dan dijadikan mentor.",
            variant="default"
        )
    else:
        st.info("Kolom 'relawan' tidak tersedia di dataset yang dimuat. "
                "Pastikan data dari penerimaan_clean.csv mengandung kolom relawan.")

    st.divider()

    # ── RQ5: Ringkasan Transparansi ───────────────────────────────────────
    section_title("🔍 Transparansi Penerimaan Dana  <small style='font-size:13px;color:#6b7280'>(RQ5)</small>")
    insight_box(
        "📋 <b>RQ5 — Bagaimana platform mendukung transparansi penyaluran dana?</b><br><br>"
        "Dashboard ini mendukung akuntabilitas lembaga melalui: "
        "<b>(1)</b> semua angka KPI diambil langsung dari data transaksi nyata tanpa aggregasi manual; "
        "<b>(2)</b> tren penerimaan dipublikasikan per channel dan per program secara transparan; "
        "<b>(3)</b> prediksi model AI terbuka metriknya (R², MASE, MAPE) sehingga publik bisa "
        "menilai reliabilitas data; "
        "<b>(4)</b> segmentasi donatur menunjukkan basis donatur yang sehat dan terdiversifikasi; "
        "<b>(5)</b> performa relawan terpantau untuk akuntabilitas internal.",
        variant="info"
    )

    _kpis_rq5 = overview_kpis(df)
    _c1, _c2, _c3, _c4 = st.columns(4)
    with _c1:
        metric_card("Total Dana Dihimpun", format_rp(_kpis_rq5["total"]),
                    color="primary", help_text="Seluruh periode dalam filter aktif")
    with _c2:
        metric_card("Total Transaksi", format_int(_kpis_rq5["n_tx"]),
                    color="info", help_text="Jumlah donasi tercatat")
    with _c3:
        metric_card("Donatur Unik", format_int(_kpis_rq5["n_donor"]),
                    color="accent", help_text="Individu/entitas yang berdonasi")
    with _c4:
        _yoy = _kpis_rq5.get("yoy_pct")
        metric_card("Pertumbuhan YoY",
                    format_pct(_yoy) if _yoy is not None else "—",
                    color="good" if (_yoy or 0) >= 0 else "bad",
                    help_text="Penerimaan tahun ini vs tahun lalu")
