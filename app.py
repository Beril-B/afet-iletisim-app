from pathlib import Path
import sys

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from core import (
    METHODS,
    SCENARIOS,
    calculate_kpis,
    compare_methods,
    create_schedule,
    prepare_scenario,
)


SAMPLE_DATA = APP_DIR / "data" / "sample_stations.csv"
TEAM_COLORS = {
    "Ekip 1": "#ff5a7a",
    "Ekip 2": "#6c63ff",
    "Ekip 3": "#00a896",
    "Ekip 4": "#f4a261",
    "Ekip 5": "#457b9d",
    "Ekip 6": "#9b5de5",
}


st.set_page_config(
    page_title="Afet İletişim Planlayıcısı",
    page_icon="📡",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {background: linear-gradient(180deg, #fff9fb 0%, #f7f8ff 100%);}
    .hero {
        padding: 1.25rem 1.5rem;
        border-radius: 22px;
        background: linear-gradient(120deg, #ff6687 0%, #7667ff 100%);
        color: white;
        box-shadow: 0 12px 30px rgba(91, 76, 180, .18);
        margin-bottom: 1rem;
    }
    .hero h1 {margin: 0; font-size: 2rem;}
    .hero p {margin: .35rem 0 0; opacity: .92;}
    .note {
        border-left: 4px solid #7667ff;
        padding: .65rem .9rem;
        border-radius: 8px;
        background: rgba(118, 103, 255, .08);
    }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, .8);
        border: 1px solid rgba(118, 103, 255, .12);
        padding: .8rem;
        border-radius: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1>📡 Afet İletişim Planlayıcısı</h1>
      <p>Baz istasyonlarını önceliklendir, ekipleri görevlendir ve geri kazanımı haritada izle.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_sample_data() -> pd.DataFrame:
    return pd.read_csv(SAMPLE_DATA)


with st.sidebar:
    st.header("⚙️ Senaryo ayarları")
    scenario = st.selectbox("Afet senaryosu", list(SCENARIOS), index=1)
    team_count = st.slider("Teknik ekip sayısı", 1, 6, 3)
    road_closure = st.slider("Yol kapanma oranı", 0, 80, 25, step=5)
    method = st.selectbox("Planlama yöntemi", METHODS, index=0)
    st.divider()
    uploaded = st.file_uploader("İstersen kendi CSV dosyanı yükle", type="csv")
    st.caption("Dosya yüklenmezse İstanbul için temsili örnek veri kullanılır.")

try:
    raw_data = pd.read_csv(uploaded) if uploaded is not None else load_sample_data()

    with st.expander("🧾 İstasyon verilerini gör veya küçük düzeltmeler yap"):
        edited_data = st.data_editor(
            raw_data,
            hide_index=True,
            width="stretch",
            disabled=["station_id", "district", "latitude", "longitude"],
            column_config={
                "station_id": "İstasyon",
                "district": "İlçe",
                "population": st.column_config.NumberColumn(
                    "Hizmet verilen nüfus", min_value=0, step=1000
                ),
                "critical_facilities": st.column_config.NumberColumn(
                    "Kritik tesis", min_value=0, step=1
                ),
                "damage_level": st.column_config.NumberColumn(
                    "Hasar (1–5)", min_value=1, max_value=5, step=1
                ),
                "repair_hours": st.column_config.NumberColumn(
                    "Onarım (saat)", min_value=0.25, step=0.25, format="%.2f"
                ),
                "alternative_coverage_pct": st.column_config.NumberColumn(
                    "Alternatif kapsama (%)", min_value=0, max_value=100, step=5
                ),
                "travel_time_min": st.column_config.NumberColumn(
                    "Ulaşım (dk)", min_value=0, step=5
                ),
            },
        )

    scenario_data = prepare_scenario(edited_data, scenario, road_closure)
    schedule = create_schedule(scenario_data, team_count, method)
    kpis = calculate_kpis(schedule)

except Exception as exc:
    st.error(f"Veri okunamadı: {exc}")
    st.stop()

st.subheader("Bugünün planı")
st.markdown(
    f'<div class="note"><b>{method}</b> yöntemiyle {team_count} ekip için '
    f'<b>{len(schedule)}</b> istasyon planlandı.</div>',
    unsafe_allow_html=True,
)

metric_cols = st.columns(5)
metric_cols[0].metric(
    "Nüfus ağırlıklı kesinti", f"{kpis['population_weighted_outage']:.1f} saat"
)
metric_cols[1].metric(
    "Kritik tesis geri dönüşü", f"{kpis['critical_recovery']:.1f} saat"
)
metric_cols[2].metric(
    "8 saatte geri dönen nüfus", f"%{kpis['restored_population_8h_pct']:.0f}"
)
metric_cols[3].metric("Planın bitişi", f"{kpis['total_duration']:.1f} saat")
metric_cols[4].metric("Ekip yük farkı", f"{kpis['workload_gap']:.1f} saat")

map_col, table_col = st.columns([1.05, 1.45])

with map_col:
    st.subheader("🗺️ Görev haritası")
    map_data = schedule[
        ["latitude", "longitude", "team", "priority_score", "population"]
    ].copy()
    map_data["color"] = map_data["team"].map(TEAM_COLORS).fillna("#444444")
    map_data["marker_size"] = 35 + map_data["priority_score"] * 1.2
    st.map(
        map_data,
        latitude="latitude",
        longitude="longitude",
        color="color",
        size="marker_size",
        zoom=9,
        width="stretch",
    )
    legend = " · ".join(
        f"<span style='color:{TEAM_COLORS.get(team, '#444')};'>●</span> {team}"
        for team in sorted(schedule["team"].unique())
    )
    st.markdown(legend, unsafe_allow_html=True)

with table_col:
    st.subheader("🚐 Ekip görev sırası")
    display = schedule[
        [
            "team",
            "route_order",
            "station_id",
            "district",
            "priority_score",
            "start_hour",
            "completion_hour",
        ]
    ].rename(
        columns={
            "team": "Ekip",
            "route_order": "Sıra",
            "station_id": "İstasyon",
            "district": "İlçe",
            "priority_score": "Öncelik",
            "start_hour": "Başlangıç",
            "completion_hour": "Bitiş",
        }
    )
    st.dataframe(
        display,
        hide_index=True,
        width="stretch",
        column_config={
            "Öncelik": st.column_config.ProgressColumn(
                "Öncelik", min_value=0, max_value=100, format="%.1f"
            ),
            "Başlangıç": st.column_config.NumberColumn(format="%.1f saat"),
            "Bitiş": st.column_config.NumberColumn(format="%.1f saat"),
        },
    )

st.subheader("📊 Yöntem karşılaştırması")
comparison = compare_methods(scenario_data, team_count).rename(
    columns={
        "method": "Yöntem",
        "population_weighted_outage": "Nüfus ağırlıklı kesinti (saat)",
        "critical_recovery": "Kritik tesis geri dönüşü (saat)",
        "restored_population_8h_pct": "8 saatte geri dönen nüfus (%)",
        "total_duration": "Planın bitişi (saat)",
        "workload_gap": "Ekip yük farkı (saat)",
    }
)
numeric_cols = comparison.select_dtypes("number").columns
comparison[numeric_cols] = comparison[numeric_cols].round(2)
st.dataframe(comparison, hide_index=True, width="stretch")

download_cols = [
    "team",
    "route_order",
    "station_id",
    "district",
    "priority_score",
    "start_hour",
    "completion_hour",
]
st.download_button(
    "⬇️ Planı CSV olarak indir",
    schedule[download_cols].to_csv(index=False).encode("utf-8-sig"),
    file_name="afet_iletisim_gorev_plani.csv",
    mime="text/csv",
)

st.caption(
    "Bu ekran küçük ölçekli bir karar destek prototipidir. Görev sırası şeffaf bir "
    "öncelik skoru ve hızlı çizelgeleme sezgiseliyle üretilir; araştırmada geliştirilecek "
    "nihai MILP modelinin sonucu olarak sunulmamalıdır."
)
