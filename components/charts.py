"""
components/charts.py — Chart factory.

Default: Plotly Express untuk interaktivitas (hover, zoom, click).
Matplotlib dipakai SELEKTIF hanya kalau Plotly tidak natural
(misal: complex heatmap dengan annotation), itupun kepala ke depan
diharapkan migrasi.
"""
from __future__ import annotations
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from config.theme import (
    PROGRAM_COLORS, BRAND, STATUS,
    RAMADAN_COLOR, RAMADAN_BAND_ALPHA,
)
from config.settings import RAMADAN_PERIODS, MONTH_ABBR_ID, DOW_NAMES_ID_SHORT


# ── Layout defaults yang konsisten ───────────────────────────────────────────────────────
def _apply_layout(fig: go.Figure, height: int = 380, show_legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=44, b=10),
        plot_bgcolor="#ffffff",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", size=12, color="#1B2B4B"),
        hoverlabel=dict(bgcolor="white", bordercolor="#E2E8F0", font=dict(family="Inter", size=12)),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
        xaxis=dict(gridcolor="#F1F5F9", showline=True, linecolor="#E2E8F0",
                   tickfont=dict(size=11)),
        yaxis=dict(gridcolor="#F1F5F9", showline=False,
                   tickfont=dict(size=11)),
    )
    return fig


def _add_ramadan_bands(fig: go.Figure, date_min, date_max) -> None:
    """Tambahkan vertical bands hijau untuk semua Ramadan dalam range."""
    for i, (start, end) in enumerate(RAMADAN_PERIODS):
        s, e = pd.Timestamp(start), pd.Timestamp(end)
        if e < date_min or s > date_max:
            continue
        fig.add_vrect(
            x0=max(s, date_min), x1=min(e, date_max),
            fillcolor=RAMADAN_COLOR, opacity=RAMADAN_BAND_ALPHA,
            layer="below", line_width=0,
            annotation_text="Ramadan" if i == 0 else None,
            annotation_position="top left",
            annotation=dict(font=dict(size=10, color=RAMADAN_COLOR)),
        )


# ══════════════════════════════════════════════════════════════════════════
# TIME SERIES
# ══════════════════════════════════════════════════════════════════════════
def monthly_trend_chart(
    monthly_df: pd.DataFrame,
    target_monthly: float | None = None,
) -> go.Figure:
    """Tren bulanan dengan Ramadan highlighting + optional target line."""
    fig = go.Figure()

    if monthly_df.empty:
        return _apply_layout(fig, height=380)

    fig.add_trace(go.Scatter(
        x=monthly_df["ym"], y=monthly_df["total"] / 1e9,
        mode="lines+markers",
        line=dict(color=BRAND["primary"], width=2.5),
        marker=dict(size=7, color=BRAND["primary"],
                    line=dict(width=2, color="white")),
        fill="tozeroy",
        fillcolor="rgba(249,115,22,0.08)",
        name="Penerimaan",
        hovertemplate="<b>%{x|%b %Y}</b><br>Total: Rp %{y:.2f} M<extra></extra>",
    ))

    if target_monthly:
        fig.add_hline(
            y=target_monthly / 1e9,
            line=dict(color=STATUS["warn"], width=1.5, dash="dash"),
            annotation_text=f"Target bulanan ≈ Rp {target_monthly/1e9:.2f} M",
            annotation_position="top right",
            annotation=dict(font=dict(size=10, color=STATUS["warn"])),
        )

    _add_ramadan_bands(fig, monthly_df["ym"].min(), monthly_df["ym"].max())

    fig.update_layout(
        title=dict(text="<b>Tren Penerimaan Bulanan</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        yaxis_title="Miliar Rp",
        xaxis_title="",
    )
    return _apply_layout(fig, height=400, show_legend=False)


def yoy_growth_chart(yearly_df: pd.DataFrame) -> go.Figure:
    """Bar chart YoY growth, hijau = positif, merah = negatif."""
    yoy = yearly_df["yoy_pct"].dropna()
    if yoy.empty:
        return _apply_layout(go.Figure(), height=340)

    colors = [STATUS["good"] if v >= 0 else STATUS["bad"] for v in yoy.values]

    fig = go.Figure(go.Bar(
        x=yoy.index.astype(str),
        y=yoy.values,
        marker_color=colors,
        text=[f"{v:+.0f}%" for v in yoy.values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>YoY: %{y:+.1f}%<extra></extra>",
    ))
    fig.add_hline(y=0, line=dict(color="#1c1917", width=0.8))
    fig.update_layout(
        bargap=0.35,
        yaxis=dict(title="Growth", ticksuffix="%", tickformat="+.0f"),
        xaxis=dict(title=""),
        margin=dict(l=10, r=10, t=56, b=10),
    )
    return _apply_layout(fig, height=340, show_legend=False)


def monthly_heatmap_chart(df: pd.DataFrame) -> go.Figure:
    """Heatmap Year × Month dalam Miliar Rp."""
    if df.empty:
        return _apply_layout(go.Figure(), height=300)

    heat = df.groupby(["year", "month"], observed=True)["nominal"].sum().unstack() / 1e9
    if heat.empty:
        return _apply_layout(go.Figure(), height=300)

    # Kalau terlalu banyak tahun, angka di setiap sel bikin padat → tampilkan via hover saja.
    show_text = len(heat.index) <= 5
    heatmap_kwargs = dict(
        z=heat.values,
        x=MONTH_ABBR_ID,
        y=heat.index.astype(str),
        colorscale=[[0, "#fff7ed"], [0.4, "#F97316"], [1, "#1B2B4B"]],
        colorbar=dict(title="Miliar Rp", thickness=12),
        hovertemplate="<b>%{y} - %{x}</b><br>%{z:.2f} M<extra></extra>",
        xgap=2,
        ygap=2,
    )
    if show_text:
        heatmap_kwargs.update(
            text=heat.round(2).values,
            texttemplate="%{text}",
            textfont=dict(size=10),
        )
    fig = go.Figure(go.Heatmap(**heatmap_kwargs))
    fig.update_layout(
        yaxis=dict(autorange="reversed", title=""),
        xaxis=dict(title=""),
    )
    return _apply_layout(fig, height=max(320, len(heat) * 52 + 90), show_legend=False)


# ══════════════════════════════════════════════════════════════════════════
# DONOR / RFM
# ══════════════════════════════════════════════════════════════════════════
def segment_treemap_chart(segment_summary: pd.DataFrame) -> go.Figure:
    """Treemap segmen donor: ukuran = jumlah donor, warna = nilai/donor."""
    if segment_summary.empty:
        return _apply_layout(go.Figure(), height=400)

    fig = go.Figure(go.Treemap(
        labels=segment_summary.index,
        parents=[""] * len(segment_summary),
        values=segment_summary["n_donor"],
        marker=dict(
            colors=segment_summary["avg_value"],
            colorscale="Viridis",
            colorbar=dict(title="Avg Rp/donor", thickness=12),
        ),
        text=[
            f"<b>{seg}</b><br>{row['n_donor']:,} donor<br>"
            f"{row['pct_donor']:.1f}% donor · {row['pct_value']:.1f}% nilai<br>"
            f"<i>{row['action']}</i>"
            for seg, row in segment_summary.iterrows()
        ],
        textinfo="text",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Jumlah donor: %{value:,}<br>"
            "Avg nilai: Rp %{color:,.0f}<extra></extra>"
        ),
    ))
    fig.update_layout(
        title=dict(text="<b>Segmen Donor — klik untuk detail</b>",
                   font=dict(size=14), x=0, xanchor="left"),
    )
    return _apply_layout(fig, height=420, show_legend=False)


def pareto_chart(pareto_df: pd.DataFrame, thresholds: dict) -> go.Figure:
    """Kurva Pareto + markers di 50% dan 80% donasi kumulatif."""
    fig = go.Figure()
    if pareto_df.empty:
        return _apply_layout(fig, height=380)

    fig.add_trace(go.Scatter(
        x=pareto_df["pct_donor"], y=pareto_df["pct_cumulative"],
        mode="lines",
        line=dict(color=BRAND["primary"], width=2.5),
        fill="tozeroy",
        fillcolor="rgba(249,115,22,0.08)",
        hovertemplate="Top %{x:.1f}% donor → %{y:.1f}% donasi<extra></extra>",
    ))

    for target_pct, donor_pct in thresholds.items():
        if donor_pct is None:
            continue
        fig.add_shape(type="line", x0=0, x1=donor_pct,
                      y0=target_pct, y1=target_pct,
                      line=dict(color=STATUS["bad"], width=1, dash="dot"))
        fig.add_shape(type="line", x0=donor_pct, x1=donor_pct,
                      y0=0, y1=target_pct,
                      line=dict(color=STATUS["bad"], width=1, dash="dot"))
        fig.add_annotation(
            x=donor_pct, y=target_pct,
            text=f" {donor_pct:.1f}% donor<br> → {target_pct}% donasi",
            showarrow=False, xanchor="left", yanchor="bottom",
            font=dict(size=11, color=STATUS["bad"]),
        )

    fig.update_layout(
        title=dict(text="<b>Pareto: Konsentrasi Donasi</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        xaxis=dict(title="% Donor (descending by donasi)", range=[0, 100]),
        yaxis=dict(title="% Kumulatif Donasi", range=[0, 105]),
    )
    return _apply_layout(fig, height=380, show_legend=False)


def rfm_scatter_chart(rfm_sample: pd.DataFrame) -> go.Figure:
    """R vs F dengan warna = M. Interaktif: hover lihat donor id."""
    if rfm_sample.empty:
        return _apply_layout(go.Figure(), height=400)

    fig = go.Figure(go.Scattergl(
        x=rfm_sample["R"],
        y=np.log1p(rfm_sample["F"]),
        mode="markers",
        marker=dict(
            size=6,
            color=np.log1p(rfm_sample["M"]),
            colorscale=[[0,"#fff7ed"],[0.5,"#F97316"],[1,"#1B2B4B"]],
            colorbar=dict(title="log Monetary", thickness=12),
            opacity=0.6,
            line=dict(width=0),
        ),
        text=rfm_sample.index,
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Recency: %{x} hari<br>"
            "Frequency (log): %{y:.2f}<extra></extra>"
        ),
    ))
    fig.update_layout(
        title=dict(text="<b>RFM Scatter — Recency × Frequency × Monetary</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        xaxis_title="Recency (hari sejak donasi terakhir)",
        yaxis_title="log(1 + Frequency)",
    )
    return _apply_layout(fig, height=420, show_legend=False)


# ══════════════════════════════════════════════════════════════════════════
# PROGRAM
# ══════════════════════════════════════════════════════════════════════════
def program_donut_chart(program_cat: pd.DataFrame) -> go.Figure:
    """(Deprecated visual) Komposisi kategori program.

    Dipertahankan untuk backward compatibility. Untuk visual yang lebih
    mudah dibaca, pakai `program_composition_bar_chart()`.
    """
    if program_cat.empty:
        return _apply_layout(go.Figure(), height=380)

    return program_composition_bar_chart(program_cat)


def program_composition_bar_chart(program_cat: pd.DataFrame, top_n: int = 8) -> go.Figure:
    """Komposisi kategori program dalam bar horizontal (lebih mudah dibaca)."""
    if program_cat.empty:
        return _apply_layout(go.Figure(), height=360)

    s = program_cat["total"].copy()
    s.index = s.index.astype(str)
    s = s.sort_values(ascending=False)

    if len(s) > top_n:
        top = s.head(top_n)
        rest = s.iloc[top_n:]
        lainnya_total = float(rest.sum())
        if "Lainnya" in top.index:
            top["Lainnya"] = float(top["Lainnya"]) + lainnya_total
        else:
            top["Lainnya"] = lainnya_total
        s = top

    total = float(s.sum()) if len(s) else 0.0
    pct = (s / total * 100) if total > 0 else s * 0

    disp = (
        pd.DataFrame({"total": s, "pct": pct})
        .sort_values("total", ascending=False)
    )
    colors = [PROGRAM_COLORS.get(c, BRAND["primary"]) for c in disp.index]

    fig = go.Figure(go.Bar(
        x=disp["pct"],
        y=disp.index,
        orientation="h",
        marker_color=colors,
        text=[f"{p:.0f}%" for p in disp["pct"].values],
        textposition="outside",
        cliponaxis=False,
        customdata=np.stack([disp["total"].values], axis=-1),
        hovertemplate=(
            "<b>%{y}</b><br>Share: %{x:.1f}%<br>"
            "Total: Rp %{customdata[0]:,.0f}<extra></extra>"
        ),
    ))
    fig.update_layout(
        xaxis=dict(title="Share", ticksuffix="%", range=[0, max(5, float(disp["pct"].max()) * 1.15)]),
        yaxis=dict(title="", autorange="reversed"),
        margin=dict(l=10, r=10, t=10, b=10),
    )
    return _apply_layout(fig, height=max(360, len(disp) * 34 + 120), show_legend=False)

    # ── Group long-tail categories into 'Lainnya' ──────────────────────
    s = program_cat["total"].copy()
    s.index = s.index.astype(str)
    s = s.sort_values(ascending=False)

    TOP_N = 7  # keep top-N, group the rest
    if len(s) > TOP_N:
        top = s.head(TOP_N)
        rest = s.iloc[TOP_N:]
        lainnya_total = float(rest.sum())
        if "Lainnya" in top.index:
            top["Lainnya"] = float(top["Lainnya"]) + lainnya_total
        else:
            top["Lainnya"] = lainnya_total
        s = top

    labels = s.index.tolist()
    values = s.values
    total = float(s.sum()) if len(s) else 0.0
    pct = (values / total * 100) if total > 0 else np.zeros_like(values)

    # Tampilkan persentase hanya untuk slice yang cukup besar
    slice_text = [f"{p:.0f}%" if p >= 6 else "" for p in pct]

    colors = [PROGRAM_COLORS.get(c, "#94a3b8") for c in labels]
    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.55,
        marker=dict(colors=colors, line=dict(color="white", width=2)),
        text=slice_text,
        textinfo="text",
        textposition="inside",
        insidetextorientation="radial",
        hovertemplate="<b>%{label}</b><br>Rp %{value:,.0f}<br>%{percent}<extra></extra>",
    ))

    # Tidak pakai title internal (judul sudah disediakan oleh section_title di app)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="left", x=0),
        margin=dict(l=10, r=10, t=10, b=50),
    )
    return _apply_layout(fig, height=420, show_legend=True)


def program_yearly_stacked_chart(df: pd.DataFrame, top_n: int = 7) -> go.Figure:
    """(Legacy) Tren kategori program.

    Dipertahankan untuk compatibility. Untuk visual lebih mudah dibaca,
    pakai `program_yearly_trend_lines_chart()`.
    """
    if df.empty:
        return _apply_layout(go.Figure(), height=380)

    return program_yearly_trend_lines_chart(df, top_n=top_n)


def program_yearly_trend_lines_chart(df: pd.DataFrame, top_n: int = 6) -> go.Figure:
    """Tren kategori per tahun dalam line chart (lebih mudah dibandingkan)."""
    if df.empty:
        return _apply_layout(go.Figure(), height=380)

    cat_yearly = (
        df.groupby(["year", "program_cat"], observed=True)["nominal"]
          .sum().unstack(fill_value=0) / 1e9
    )

    # Group long-tail categories into 'Lainnya'
    if len(cat_yearly.columns) > top_n:
        totals = cat_yearly.sum().sort_values(ascending=False)
        keep = totals.head(top_n).index.tolist()
        rest = [c for c in cat_yearly.columns if c not in keep]
        if rest:
            cat_yearly = cat_yearly.copy()
            cat_yearly["Lainnya"] = cat_yearly.get("Lainnya", 0) + cat_yearly[rest].sum(axis=1)
            cat_yearly = cat_yearly.drop(columns=rest)

    fig = go.Figure()
    cat_order = cat_yearly.sum().sort_values(ascending=False).index.tolist()
    for cat in cat_order:
        color = PROGRAM_COLORS.get(cat, "#94a3b8")
        fig.add_trace(go.Scatter(
            x=cat_yearly.index,
            y=cat_yearly[cat],
            name=cat,
            mode="lines+markers",
            line=dict(width=2, color=color),
            marker=dict(size=6),
            hovertemplate=f"<b>{cat}</b><br>%{{x}}: %{{y:.2f}} M<extra></extra>",
        ))

    fig.update_layout(
        hovermode="x unified",
        xaxis_title="",
        yaxis_title="Miliar Rp",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
    )
    return _apply_layout(fig, height=420)


# ══════════════════════════════════════════════════════════════════════════
# CHANNEL / OPERATIONAL
# ══════════════════════════════════════════════════════════════════════════
def channel_bar_chart(channel_df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Horizontal bar top channel by total penerimaan."""
    if channel_df.empty:
        return _apply_layout(go.Figure(), height=400)

    top = channel_df.head(top_n).iloc[::-1]  # reverse for top-down view
    fig = go.Figure(go.Bar(
        x=top["total"] / 1e9, y=top.index,
        orientation="h",
        marker_color=BRAND["primary"],
        text=[f"{v:.2f} M ({d:,} donor)" for v, d in zip(top["total"]/1e9, top["n_donor"])],
        textposition="outside",
        hovertemplate=(
            "<b>%{y}</b><br>Total: Rp %{x:.2f} M<br>"
            "%{customdata[0]:,} transaksi · %{customdata[1]:,} donor unik<extra></extra>"
        ),
        customdata=top[["n_tx", "n_donor"]].values,
    ))
    fig.update_layout(
        title=dict(text=f"<b>Top {top_n} Channel by Total Penerimaan</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        xaxis_title="Miliar Rp", yaxis_title="",
    )
    return _apply_layout(fig, height=max(360, top_n * 32 + 80), show_legend=False)


def dow_volume_chart(df: pd.DataFrame) -> go.Figure:
    """Volume transaksi per hari (Sen-Min), weekend ditandai warna beda."""
    if df.empty:
        return _apply_layout(go.Figure(), height=320)

    counts = df.groupby("dow", observed=True).size().reindex(range(7), fill_value=0)
    colors = [BRAND["primary"]] * 5 + [BRAND["accent"]] * 2  # weekend = accent

    fig = go.Figure(go.Bar(
        x=DOW_NAMES_ID_SHORT, y=counts.values,
        marker_color=colors,
        text=[f"{v:,}" for v in counts.values],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>%{y:,} transaksi<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text="<b>Volume Transaksi per Hari (oranye = weekend)</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        yaxis_title="Jumlah Transaksi", xaxis_title="",
    )
    return _apply_layout(fig, height=320, show_legend=False)


def nominal_distribution_chart(df: pd.DataFrame) -> go.Figure:
    """Histogram log10(nominal) untuk lihat distribusi donasi."""
    if df.empty:
        return _apply_layout(go.Figure(), height=320)

    log_vals = np.log10(df["nominal"].clip(lower=1))
    median, p90 = df["nominal"].median(), df["nominal"].quantile(0.9)

    fig = go.Figure(go.Histogram(
        x=log_vals, nbinsx=60,
        marker_color=BRAND["primary"],
        opacity=0.80,
        hovertemplate="log10: %{x:.1f}<br>Frekuensi: %{y:,}<extra></extra>",
    ))
    # Reference lines untuk milestone
    for val, lbl in [(3, "1k"), (4, "10k"), (5, "100k"), (6, "1jt"), (7, "10jt")]:
        fig.add_vline(x=val, line=dict(color="#a8a29e", width=0.5, dash="dot"))
        fig.add_annotation(x=val, y=1, yref="paper",
                           text=lbl, showarrow=False,
                           font=dict(size=9, color="#78716c"),
                           yanchor="bottom")

    fig.update_layout(
        title=dict(
            text=f"<b>Distribusi Nominal (log10) — median Rp {median:,.0f} · p90 Rp {p90:,.0f}</b>",
            font=dict(size=14), x=0, xanchor="left"),
        xaxis_title="log10(Nominal)", yaxis_title="Frekuensi",
    )
    return _apply_layout(fig, height=320, show_legend=False)


def setoran_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """Bar: Transfer vs Tunai — % transaksi, % nominal, median nominal."""
    if df.empty or "setoran" not in df.columns:
        return _apply_layout(go.Figure(), height=360)

    stats = df.groupby("setoran", observed=True).agg(
        n=("nominal", "count"),
        total=("nominal", "sum"),
        median=("nominal", "median"),
    )
    stats["pct_n"] = stats["n"] / stats["n"].sum() * 100
    stats["pct_total"] = stats["total"] / stats["total"].sum() * 100

    fig = go.Figure()
    methods = stats.index.tolist()
    fig.add_trace(go.Bar(
        name="% Transaksi", x=methods, y=stats["pct_n"],
        marker_color=BRAND["primary"],
        text=[f"{v:.1f}%" for v in stats["pct_n"]], textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="% Nominal", x=methods, y=stats["pct_total"],
        marker_color=BRAND["accent"],
        text=[f"{v:.1f}%" for v in stats["pct_total"]], textposition="outside",
    ))
    fig.update_layout(
        title=dict(text="<b>Transfer vs Tunai</b>", font=dict(size=14), x=0, xanchor="left"),
        barmode="group", yaxis_title="%",
    )
    return _apply_layout(fig, height=340)


# ══════════════════════════════════════════════════════════════════════════
# FORECASTING
# ══════════════════════════════════════════════════════════════════════════
def daily_series_chart(daily_total: pd.Series, log_scale: bool = False) -> go.Figure:
    """Time series harian + Ramadan bands."""
    if daily_total.empty:
        return _apply_layout(go.Figure(), height=320)

    y = np.log1p(daily_total.values) if log_scale else daily_total.values / 1e6
    y_title = "log1p(Rp)" if log_scale else "Juta Rp"

    fig = go.Figure(go.Scattergl(
        x=daily_total.index, y=y,
        mode="lines",
        line=dict(color=BRAND["primary"], width=1),
        fill="tozeroy",
        fillcolor="rgba(249,115,22,0.06)",
        hovertemplate="<b>%{x|%Y-%m-%d}</b><br>" + y_title + ": %{y:.2f}<extra></extra>",
    ))
    _add_ramadan_bands(fig, daily_total.index.min(), daily_total.index.max())
    fig.update_layout(
        title=dict(
            text="<b>Time Series Harian " + ("(log1p)" if log_scale else "") + "</b>",
            font=dict(size=14), x=0, xanchor="left"),
        yaxis_title=y_title, xaxis_title="",
    )
    return _apply_layout(fig, height=320, show_legend=False)


def ramadan_dow_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """Pola mingguan Ramadan vs Non-Ramadan."""
    if df.empty:
        return _apply_layout(go.Figure(), height=360)

    def _dow_avg(subset):
        if subset.empty:
            return pd.Series([0] * 7, index=range(7))
        daily = subset.groupby([subset["tgl"].dt.normalize(), "dow"], observed=True)["nominal"].sum()
        return daily.groupby("dow", observed=True).mean().reindex(range(7), fill_value=0)

    nr = _dow_avg(df[~df["is_ramadan"]]) / 1e6
    r  = _dow_avg(df[df["is_ramadan"]]) / 1e6

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Non-Ramadan", x=DOW_NAMES_ID_SHORT, y=nr.values,
        marker_color="#94a3b8",
        text=[f"{v:.0f}" for v in nr.values], textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="Ramadan", x=DOW_NAMES_ID_SHORT, y=r.values,
        marker_color=RAMADAN_COLOR,
        text=[f"{v:.0f}" for v in r.values], textposition="outside",
    ))
    fig.update_layout(
        title=dict(text="<b>Pola Mingguan: Ramadan vs Non-Ramadan</b>",
                   font=dict(size=14), x=0, xanchor="left"),
        barmode="group", yaxis_title="Juta Rp per hari (rata-rata)",
    )
    return _apply_layout(fig, height=360)
