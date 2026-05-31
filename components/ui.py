"""
components/ui.py — Komponen UI reusable.

Filosofi: HTML/CSS dipusatkan di sini supaya tab-tab cuma panggil fungsi.
"""
from __future__ import annotations
import streamlit as st
from typing import Literal, Callable

from analytics.kpi import format_rp, format_pct
from config.theme import STATUS


ColorVariant = Literal["good", "warn", "bad", "info", "accent", "primary"]


def metric_card(
    label: str,
    value: str,
    delta: float | None = None,
    delta_label: str = "vs periode sebelumnya",
    help_text: str | None = None,
    color: ColorVariant = "primary",
) -> None:
    """Render KPI card berwarna konsisten.

    Args:
        label: Judul metrik (ALL CAPS small).
        value: Nilai utama sebagai string (formatted).
        delta: Persentase change (positif/negatif). None untuk skip.
        delta_label: Teks kecil di sebelah delta.
        help_text: Tooltip / penjelasan kecil di bawah.
        color: Variant warna border kiri.
    """
    delta_html = ""
    if delta is not None and not _isnan(delta):
        cls = "up" if delta >= 0 else "down"
        arrow = "▲" if delta >= 0 else "▼"
        delta_html = (
            f'<p class="metric-delta {cls}">'
            f'{arrow} {abs(delta):.1f}% {delta_label}'
            f'</p>'
        )
    elif delta is None:
        delta_html = '<p class="metric-delta flat">—</p>'

    help_html = f'<p class="metric-help">{help_text}</p>' if help_text else ""

    st.markdown(f"""
    <div class="metric-card {color}">
        <p class="metric-label">{label}</p>
        <p class="metric-value">{value}</p>
        {delta_html}
        {help_html}
    </div>
    """, unsafe_allow_html=True)


def hero_target_card(
    title: str,
    actual: float,
    target: float | None,
    period_label: str,
    eta_message: str | None = None,
) -> None:
    """Hero card dengan progress bar terhadap target — untuk Executive Overview."""
    if target and target > 0:
        pct = min((actual / target) * 100, 100)
        gap = max(target - actual, 0)
        meta = f"📍 {pct:.1f}% dari target {format_rp(target)} · gap {format_rp(gap)}"
        if eta_message:
            meta += f" · {eta_message}"
        bar_fill = f'<div class="hero-bar-fill" style="width: {pct}%;"></div>'
    else:
        meta = "Target tahunan belum di-set di config/settings.py"
        bar_fill = ""

    st.markdown(f"""
    <div class="hero-card">
        <p class="hero-title">{title.upper()} · {period_label}</p>
        <p class="hero-value">{format_rp(actual)}</p>
        <div class="hero-bar-track">{bar_fill}</div>
        <p class="hero-meta">{meta}</p>
    </div>
    """, unsafe_allow_html=True)


def section_title(text: str) -> None:
    """Section header konsisten."""
    st.markdown(f'<p class="section-title">{text}</p>', unsafe_allow_html=True)


def insight_box(
    text: str,
    variant: Literal["default", "info", "good", "bad"] = "default",
) -> None:
    """Box informasi/insight dengan variant warna."""
    cls = "insight-box" + (f" {variant}" if variant != "default" else "")
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)
def card(render: Callable[[], None]) -> None:
    """Render konten di dalam container kartu bergaya.
    
    Args:
        render: Callable yang mengeksekusi Streamlit UI yang ingin dibungkus.
    """
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    render()
    st.markdown("</div>", unsafe_allow_html=True)

def alert_row(level: str, icon: str, title: str, detail: str) -> None:
    """Satu baris alert di alert center."""
    cls = "alert-row" + (f" {level}" if level in ("bad", "warn", "good") else "")
    st.markdown(f"""
    <div class="{cls}">
        <span class="alert-icon">{icon}</span>
        <div class="alert-body">
            <div class="alert-title">{title}</div>
            <div class="alert-detail">{detail}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_alert_center(alerts: list[dict], max_show: int = 4, n_columns: int = 2) -> None:
    """Render alert center dengan layout lebih rapi.

    - Top alerts ditampilkan dalam grid 2 kolom.
    - Sisanya ditaruh di expander (tetap, tapi dengan label lebih jelas).
    """
    if not alerts:
        st.markdown(
        """
        <div class="alert-row good">
            <span class="alert-icon">✅</span>
            <div><strong>Tidak ada alert</strong><br>
            <span style="font-size:12px;opacity:0.9">Semua metrik dalam batas normal.</span></div>
        </div>
        """, unsafe_allow_html=True)
        return

    top = alerts[:max_show]
    rest = alerts[max_show:]

    # Show top alerts (grid)
    n_columns = max(int(n_columns or 1), 1)
    cols = st.columns(n_columns)
    for i, a in enumerate(top):
        with cols[i % n_columns]:
            alert_row(a["level"], a["icon"], a["title"], a["detail"])

    # If more alerts, show in expander
    if rest:
        with st.expander(f"Lihat {len(rest)} alert lainnya"):
            cols2 = st.columns(n_columns)
            for i, a in enumerate(rest):
                with cols2[i % n_columns]:
                    alert_row(a["level"], a["icon"], a["title"], a["detail"])


def sample_note(text: str) -> None:
    """Disclaimer kecil untuk chart yang menggunakan sample/subset."""
    st.markdown(f'<p class="sample-note">ℹ️ {text}</p>', unsafe_allow_html=True)


def _isnan(x) -> bool:
    try:
        import math
        return math.isnan(x)
    except (TypeError, ValueError):
        return False
