"""
config/theme.py — Palette warna terpusat.

Tema: Orange (#F97316) + Navy (#1B2B4B) + White — Clean & Professional
Terinspirasi dari desain LAZ Zakat Sukses Dashboard.

Aturan:
- Status colors (green/yellow/red) → untuk indicator sehat/warning/buruk
- Sequential blue → untuk intensitas (volume, total)
- Categorical → STABIL per kategori program di semua chart
"""

# ── Status palette ────────────────────────────────────────────────────────
STATUS = {
    "good":    "#22c55e",  # green 500
    "warn":    "#f59e0b",  # amber 500
    "bad":     "#ef4444",  # red 500
    "neutral": "#94a3b8",  # slate 400
}

# ── Brand primary — Orange + Navy ─────────────────────────────────────────
BRAND = {
    "primary":   "#F97316",  # orange 500 — CTA & accent utama
    "primary_2": "#FB923C",  # orange 400 — hover / lighter
    "navy":      "#1B2B4B",  # navy dark — header, sidebar teks
    "navy_2":    "#243558",  # navy medium
    "accent":    "#F97316",  # sama dengan primary
}

# ── Categorical palette untuk program (STABIL across charts) ──────────────
PROGRAM_COLORS = {
    "Zakat":       "#F97316",  # orange — primer (terbesar)
    "Infaq":       "#1B2B4B",  # navy
    "Sedekah":     "#06b6d4",  # cyan
    "Kemanusiaan": "#ef4444",  # red — urgent
    "Yatim":       "#f59e0b",  # amber
    "Qurban":      "#22c55e",  # green
    "Wakaf":       "#8b5cf6",  # violet
    "Pendidikan":  "#ec4899",  # pink
    "Fidyah":      "#a855f7",  # purple
    "Lainnya":     "#94a3b8",  # slate
}

# ── Ramadan vs Non-Ramadan ────────────────────────────────────────────────
RAMADAN_COLOR = "#F97316"      # orange — highlight kuat
RAMADAN_BAND_ALPHA = 0.15
NON_RAMADAN_COLOR = "#94a3b8"  # slate 400

# ── Background / surface ──────────────────────────────────────────────────
SURFACE = {
    "page":   "#F8F9FB",
    "card":   "#ffffff",
    "muted":  "#F1F5F9",
    "border": "#E2E8F0",
}

# ══════════════════════════════════════════════════════════════════════════
# CUSTOM CSS — Orange + Navy + White Clean Theme
# ══════════════════════════════════════════════════════════════════════════
CUSTOM_CSS = """
<style>
/* ── Google Font: Inter ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* ── Reset & Global ────────────────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}

/* Page background */
.stApp {
    background-color: #F8F9FB !important;
}

/* Main content area */
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
    max-width: 1400px !important;
}

/* ── Sidebar redesign ──────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #1B2B4B !important;
    border-right: none !important;
}

[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}

[data-testid="stSidebar"] .stMarkdown h3 {
    color: #ffffff !important;
    font-size: 18px !important;
    font-weight: 700 !important;
    letter-spacing: -0.3px !important;
}

[data-testid="stSidebar"] .stCaption {
    color: #94a3b8 !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #cbd5e1 !important;
}

/* Sidebar divider */
[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.1) !important;
}

/* Sidebar filter labels */
[data-testid="stSidebar"] label {
    color: #94a3b8 !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.5px !important;
}

/* Sidebar multiselect tags */
[data-testid="stSidebar"] [data-baseweb="tag"] {
    background-color: #F97316 !important;
    color: white !important;
    border-radius: 4px !important;
}

/* Sidebar radio selected */
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-selected="true"] {
    color: #F97316 !important;
}

/* Sidebar success box */
[data-testid="stSidebar"] [data-testid="stAlert"] {
    background: rgba(249,115,22,0.15) !important;
    border: 1px solid rgba(249,115,22,0.4) !important;
    border-radius: 8px !important;
    color: #fed7aa !important;
}

/* Sidebar expander */
[data-testid="stSidebar"] [data-testid="stExpander"] {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 8px !important;
}

/* ── Tabs redesign ─────────────────────────────────────────────────── */
div[data-testid="stTabs"] {
    border-bottom: 2px solid #E2E8F0;
    margin-bottom: 1.5rem;
}

div[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background: transparent !important;
    gap: 0 !important;
}

div[data-testid="stTabs"] [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 3px solid transparent !important;
    color: #64748b !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    padding: 10px 20px !important;
    border-radius: 0 !important;
    margin: 0 !important;
    transition: all 0.2s ease !important;
}

div[data-testid="stTabs"] [data-baseweb="tab"]:hover {
    color: #F97316 !important;
    background: rgba(249,115,22,0.05) !important;
}

div[data-testid="stTabs"] [aria-selected="true"] {
    color: #F97316 !important;
    border-bottom-color: #F97316 !important;
    background: transparent !important;
}

div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background: #F97316 !important;
    height: 3px !important;
}

/* ── Hero Card — Orange gradient ─────────────────────────────────────── */
.hero-card {
    background: linear-gradient(135deg, #F97316 0%, #EA580C 100%);
    color: white;
    border-radius: 14px;
    padding: 24px 28px;
    margin: 0 0 20px 0;
    box-shadow: 0 4px 20px rgba(249,115,22,0.35);
    position: relative;
    overflow: hidden;
}

.hero-card::before {
    content: '';
    position: absolute;
    top: -40px; right: -40px;
    width: 160px; height: 160px;
    background: rgba(255,255,255,0.08);
    border-radius: 50%;
}

.hero-card::after {
    content: '';
    position: absolute;
    bottom: -60px; right: 40px;
    width: 200px; height: 200px;
    background: rgba(255,255,255,0.05);
    border-radius: 50%;
}

.hero-title {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    opacity: 0.85;
    margin: 0;
}

.hero-value {
    font-size: 36px;
    font-weight: 800;
    margin: 6px 0 4px;
    letter-spacing: -1px;
    line-height: 1.1;
}

.hero-bar-track {
    height: 8px;
    background: rgba(255,255,255,0.25);
    border-radius: 4px;
    overflow: hidden;
    margin: 12px 0 8px;
}

.hero-bar-fill {
    height: 100%;
    background: white;
    border-radius: 4px;
    transition: width 0.8s cubic-bezier(0.4, 0, 0.2, 1);
}

.hero-meta {
    font-size: 13px;
    opacity: 0.92;
    margin: 0;
    font-weight: 500;
}

/* ── Metric Cards — Clean white with orange accent ──────────────────── */
.metric-card {
    background: #ffffff;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #F97316;
    border-radius: 10px;
    padding: 16px 18px;
    height: 100%;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}

.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(0,0,0,0.1);
}

/* Color variants — top border */
.metric-card.primary { border-top-color: #F97316; }
.metric-card.good    { border-top-color: #22c55e; }
.metric-card.warn    { border-top-color: #f59e0b; }
.metric-card.bad     { border-top-color: #ef4444; }
.metric-card.info    { border-top-color: #1B2B4B; }
.metric-card.accent  { border-top-color: #F97316; }

.metric-label {
    font-size: 11px;
    font-weight: 700;
    color: #94a3b8;
    margin: 0;
    letter-spacing: 0.6px;
    text-transform: uppercase;
}

.metric-value {
    font-size: 26px;
    font-weight: 800;
    color: #1B2B4B;
    margin: 6px 0 0;
    letter-spacing: -0.5px;
    line-height: 1.1;
}

.metric-delta {
    font-size: 12px;
    font-weight: 600;
    margin: 5px 0 0;
}

.metric-delta.up   { color: #22c55e; }
.metric-delta.down { color: #ef4444; }
.metric-delta.flat { color: #94a3b8; }

.metric-help {
    font-size: 11px;
    color: #94a3b8;
    margin: 3px 0 0;
    font-weight: 500;
}

/* ── Section Titles ─────────────────────────────────────────────────── */
.section-title {
    font-size: 16px;
    font-weight: 700;
    color: #1B2B4B;
    margin: 12px 0 14px;
    padding-bottom: 8px;
    border-bottom: 2px solid #F97316;
    display: inline-block;
    width: 100%;
}

/* ── Insight Boxes ──────────────────────────────────────────────────── */
.insight-box {
    background: #fff7ed;
    border-left: 4px solid #F97316;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 10px 0;
    font-size: 13px;
    color: #7c2d12;
    line-height: 1.6;
}

.insight-box.info {
    background: #eff6ff;
    border-left-color: #1B2B4B;
    color: #1e3a8a;
}

.insight-box.bad {
    background: #fef2f2;
    border-left-color: #ef4444;
    color: #7f1d1d;
}

.insight-box.good {
    background: #f0fdf4;
    border-left-color: #22c55e;
    color: #14532d;
}

/* ── Alert Rows ─────────────────────────────────────────────────────── */
.alert-row {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 12px 14px;
    border-radius: 8px;
    background: #fff7ed;
    border: 1px solid #fed7aa;
    margin: 6px 0;
    font-size: 13px;
    line-height: 1.5;
}

.alert-row.bad  {
    background: #fef2f2;
    border-color: #fca5a5;
}

.alert-row.warn {
    background: #fffbeb;
    border-color: #fde68a;
}

.alert-row.good {
    background: #f0fdf4;
    border-color: #86efac;
}

.alert-icon {
    font-size: 16px;
    flex-shrink: 0;
    margin-top: 1px;
}

.alert-body {
    flex: 1;
    min-width: 0;
}

.alert-title {
    font-weight: 800;
    color: #1B2B4B;
    margin: 0;
}

.alert-detail {
    font-size: 12px;
    color: #64748b;
    margin-top: 2px;
}

/* ── Sample / Disclaimer Note ───────────────────────────────────────── */
.sample-note {
    font-size: 11px;
    color: #94a3b8;
    font-style: italic;
    margin: 6px 0 0;
}

/* ── Streamlit native component overrides ───────────────────────────── */

/* Dataframe / table header */
[data-testid="stDataFrame"] th {
    background: #1B2B4B !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 12px !important;
}

/* Download button */
[data-testid="stDownloadButton"] button {
    background: #F97316 !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 8px 16px !important;
    transition: background 0.2s ease !important;
}

[data-testid="stDownloadButton"] button:hover {
    background: #EA580C !important;
}

/* Slider accent */
[data-testid="stSlider"] [data-testid="stSlider-thumb"] {
    background: #F97316 !important;
}

/* Expander header */
[data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: #1B2B4B !important;
    font-size: 14px !important;
}

/* Metric (built-in st.metric) */
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 28px !important;
    font-weight: 800 !important;
    color: #1B2B4B !important;
}

/* Warning box */
[data-testid="stAlert"][data-type="warning"] {
    background: #fff7ed !important;
    border: 1px solid #fed7aa !important;
    border-left: 4px solid #F97316 !important;
    border-radius: 8px !important;
    color: #7c2d12 !important;
}

/* Info box */
[data-testid="stAlert"][data-type="info"] {
    background: #eff6ff !important;
    border-left: 4px solid #1B2B4B !important;
    border-radius: 8px !important;
}

/* Divider */
hr {
    border-color: #E2E8F0 !important;
    margin: 1rem 0 !important;
}

/* ── Scrollbar ─────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #F1F5F9; }
::-webkit-scrollbar-thumb { background: #F97316; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #EA580C; }

/* ── Card utility ──────────────────────────────────────────────────── */
.card {
    background: #ffffff;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

/* ── Plotly chart container shadow ─────────────────────────────────── */
[data-testid="stPlotlyChart"] {
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 1px 6px rgba(0,0,0,0.06);
}

/* ── Number input ──────────────────────────────────────────────────── */
[data-testid="stNumberInput"] input:focus {
    border-color: #F97316 !important;
    box-shadow: 0 0 0 2px rgba(249,115,22,0.2) !important;
}

/* ── Multiselect ───────────────────────────────────────────────────── */
[data-baseweb="tag"] {
    background-color: #FFF7ED !important;
    color: #EA580C !important;
    border: 1px solid #FED7AA !important;
    border-radius: 4px !important;
    font-weight: 600 !important;
    font-size: 12px !important;
}
</style>
"""
