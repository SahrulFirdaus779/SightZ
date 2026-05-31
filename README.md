# ZakatSight Dashboard — Refactored

Dashboard analitik penerimaan ZIS untuk Lembaga Amil Zakat.
Capstone Coding Camp 2026 (DBS Foundation) · Tim Virgi & Sahrul.

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Pastikan data CSV ada
ls data/penerimaan_clean.csv

# 3. Convert CSV → Parquet sekali (5x lebih cepat untuk load)
python prepare_data.py

# 4. Run dashboard
streamlit run app.py
```

## Struktur Project

```
zakatsight/
├── app.py                    # ← Entry point (~400 baris, dari 709)
├── prepare_data.py           # CSV → Parquet (jalankan sekali)
├── requirements.txt
│
├── config/
│   ├── settings.py           # Path, RAMADAN_PERIODS, ANNUAL_TARGETS
│   └── theme.py              # Palette warna + CSS
│
├── data/
│   ├── loader.py             # @st.cache_data, apply_filters()
│   ├── penerimaan_clean.csv  # raw
│   └── penerimaan_clean.parquet  # optimized (auto-built)
│
├── analytics/                # Pure functions, no Streamlit
│   ├── kpi.py                # format_rp, yearly_summary, target_progress
│   ├── rfm.py                # Recency-Frequency-Monetary + segmentation
│   └── alerts.py             # Auto-generated action items
│
└── components/               # UI building blocks
    ├── ui.py                 # metric_card, hero, insight_box
    ├── charts.py             # Plotly chart factories
    └── sidebar.py            # Filter sidebar
```

## Apa yang Berubah dari Versi Lama

### Performa
| | Sebelum | Sesudah |
|---|---|---|
| Data file | CSV 101 MB | Parquet 19 MB (5.4×) |
| Load awal | ~3-5 detik | <1 detik |
| Memory footprint | ~250 MB | ~80 MB |
| Chart engine | matplotlib (static) | Plotly (interaktif) |

### Arsitektur
- **app.py** turun dari 709 baris jadi ~400 baris (orchestrator saja)
- **Logika bisnis** dipisah ke `analytics/` → bisa di-test unit
- **UI komponen** di `components/` → DRY, reusable
- **Config** terpusat → manajemen edit target/ramadan tanpa nyentuh kode

### Fitur Baru
- ✅ **Hero card dengan progress bar terhadap target tahunan**
- ✅ **Alert Center otomatis** (channel drop, at-risk champion, countdown Ramadan)
- ✅ **Donor segmentation actionable** (Champion / Loyal / At-Risk / dst dengan saran aksi)
- ✅ **Export CSV daftar at-risk donor** untuk tim CRM
- ✅ **Insight box dinamis** (angka follow filter, bukan hardcoded)
- ✅ **Filter sidebar lengkap**: tahun, channel, kategori, setoran, Ramadan toggle, range nominal
- ✅ **Preset cepat**: "12 bulan terakhir", "YTD", "Ramadan only"
- ✅ **Empty-state guard** kalau filter terlalu agresif
- ✅ **Color palette konsisten** untuk kategori program di semua chart
- ✅ **Sample disclaimer** di scatter chart (transparency)

### Bug Fixes
- ❌ Removed: `text_input("data_path")` di sidebar (debug feature, security risk)
- ❌ Removed: `warnings.filterwarnings("ignore")` global (di-scope per-warning)
- ✅ Fixed: `mode()[0]` crash di donor dengan semua-NaN program
- ✅ Fixed: YoY = 0 ditampilkan padahal seharusnya hidden saat data 1 tahun
- ✅ Fixed: `idxmax()` di Pareto saat target tidak tercapai
- ✅ Fixed: Hardcoded angka insight ("26x", "71.7%") sekarang dinamis

## Roadmap Selanjutnya

Lihat dokumen evaluasi lengkap untuk Sprint 2-4:
- **Sprint 2**: Cohort retention analysis, full color migration ke Plotly
- **Sprint 3**: Tab Laporan BAZNAS (PSAK 109), target setting UI, integrasi LSTM
- **Sprint 4**: Auth + role-based access, public transparency page, CI/CD

## Untuk Developer

Tambah filter baru:
1. Edit `data/loader.py::apply_filters()` — tambah parameter
2. Edit `components/sidebar.py::render_sidebar()` — tambah UI widget
3. Pasti masuk ke return dict

Tambah chart baru:
1. Tulis pure function di `components/charts.py` yang return `plotly.graph_objects.Figure`
2. Import di `app.py`, panggil dengan `st.plotly_chart(fig, use_container_width=True)`

Tambah analytics baru:
1. Pure function di `analytics/*.py` (input DataFrame, output DataFrame/dict)
2. Bisa di-test dengan pytest tanpa Streamlit
