import os

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from geonexo.api_client import GeoNexoAPI, GeoNexoAPIError

st.set_page_config(page_title="GeoNexo · Imagens acústicas", page_icon="🌍", layout="wide")
st.markdown("""<style>
.stApp { background: #f6f9f7; }
[data-testid="stMetric"] { background: white; border: 1px solid #dfe9e3; padding: 14px; border-radius: 12px; }
h1,h2,h3 { color: #164c3c; }
</style>""", unsafe_allow_html=True)
st.title("🌍 GeoNexo")
st.caption("Leitura assistida de imagem acústica · alertas para revisão especializada, sem diagnóstico geológico")

api = GeoNexoAPI(os.getenv("GEONEXO_API_URL", "http://localhost:8000"))
try:
    catalog = api.wells()
except GeoNexoAPIError as exc:
    st.error(f"Backend indisponível: {exc}")
    st.code("uvicorn app.main:app --reload", language="bash")
    st.stop()
if not catalog:
    st.warning("O backend está ativo, mas ainda não há poços no catálogo.")
    st.stop()

with st.sidebar:
    st.header("Navegação")
    selected = st.selectbox("Poço", catalog, format_func=lambda well: f"{well['well_name']} · {well['well_id']}")
    mode = st.radio("Visualização", ["Original", "IA e incerteza", "Alertas", "GeoNexo Lab"])
    row_count = st.slider("Linhas de profundidade", 8, min(256, selected["rows"]), min(128, selected["rows"]), 8)
    row_start = st.slider("Início do intervalo", 0, max(0, selected["rows"] - row_count), 0, 1)
    threshold = st.slider("Limiar de abstenção", 0.0, 0.5, 0.08, 0.01)

try:
    interval = api.intervals(selected["well_id"], row_start, row_count)
except GeoNexoAPIError as exc:
    st.error(f"Não foi possível carregar o intervalo: {exc}")
    st.stop()

depth = interval["depth"]
azimuth = interval["azimuth_index"]
source_values = interval["values"]
st.markdown(f"**{selected['well_name']} · WAID** · DEPTH {depth[0]:.3f}–{depth[-1]:.3f} ({selected['depth_unit']}) · {len(depth)} × {len(azimuth)} pixels")
st.caption(interval["source"] + " · amplitudes dB · unidade DEPTH não informada no CSV · azimute é índice de amostra, não graus.")

analysis = None
lab = None
if mode in ("IA e incerteza", "Alertas"):
    try:
        with st.spinner("Executando inferência CPU…"):
            analysis = api.analyze(selected["well_id"], row_start, row_count, threshold)
    except GeoNexoAPIError as exc:
        st.error(f"Inferência indisponível: {exc}")
        st.stop()
elif mode == "GeoNexo Lab":
    with st.sidebar:
        fraction = st.slider("Lacunas artificiais (%)", 5, 45, 18, 1)
        mask_kind = st.selectbox("Padrão", ["blocks", "stripes", "scattered"])
        seed = st.number_input("Semente", 0, 100000, 7)
        layer = st.selectbox("Resultado", ["Referência", "Máscara", "Baseline", "Modelo", "Erro do modelo"])
    try:
        with st.spinner("Executando experimento no backend…"):
            lab = api.evaluate(selected["well_id"], row_start, row_count, mask_kind, fraction / 100, int(seed))
    except GeoNexoAPIError as exc:
        st.error(f"Experimento indisponível: {exc}")
        st.stop()

if mode == "Original":
    matrix = source_values
    title, scale = "Imagem acústica original · valores medidos", "Turbo"
elif mode == "IA e incerteza":
    matrix = analysis["reconstruction"]
    title = f"Reconstrução · {analysis['model_id']} · sombreado representa abstenção"
    scale = "Turbo"
elif mode == "Alertas":
    matrix = analysis["anomaly_score"]
    title = "Desvio local · candidatos à revisão, sem classificação geológica"
    scale = "YlOrRd"
else:
    matrix = {
        "Referência": lab["reference"], "Máscara": lab["masked"],
        "Baseline": lab["baseline"], "Modelo": lab["model"],
        "Erro do modelo": np.where(np.asarray(lab["artificial_mask"]), np.abs(np.asarray(lab["model"], dtype=float) - np.asarray(lab["reference"], dtype=float)), np.nan),
    }[layer]
    title, scale = f"GeoNexo Lab · {layer}", ("RdBu" if layer == "Erro do modelo" else "Turbo")

fig = go.Figure(go.Heatmap(z=matrix, x=azimuth, y=depth, colorscale=scale, colorbar=dict(title="Score" if mode == "Alertas" else "dB")))
if mode == "IA e incerteza":
    abstained = np.asarray(analysis["abstained_mask"], dtype=float)
    fig.add_trace(go.Heatmap(z=np.where(abstained > 0, 1, np.nan), x=azimuth, y=depth, colorscale=[[0,"rgba(0,0,0,0)"],[1,"rgba(20,20,20,.8)"]], showscale=False, name="Abstenção"))
fig.update_layout(title=title, height=620, margin=dict(l=10, r=10, t=65, b=10), xaxis_title="Azimute (índice de amostra)", yaxis_title="Profundidade (m)", yaxis_autorange="reversed", template="plotly_white")
selected_row = st.slider("Navegar por profundidade", 0, len(depth) - 1, len(depth) // 2, format="linha %d")
fig.add_hline(y=float(depth[selected_row]), line_color="#ffdb4d", line_width=2, annotation_text=f"{depth[selected_row]:.3f}")
st.plotly_chart(fig, use_container_width=True)

if mode == "IA e incerteza":
    cols = st.columns(3)
    cols[0].metric("Pixels abstidos", f"{np.asarray(analysis['abstained_mask']).sum():,}")
    cols[1].metric("Inferência", f"{analysis['inference_ms']:.1f} ms")
    cols[2].metric("Versão do modelo", analysis["model_version"])
    st.caption(analysis["uncertainty_interpretation"])
elif mode == "Alertas":
    alerts = analysis["alerts"]
    st.subheader("Intervalos candidatos à revisão")
    if alerts:
        chosen = st.selectbox("Navegar até candidato", alerts, format_func=lambda a: f"{a['depth_from']:.3f}–{a['depth_to']:.3f} ({selected['depth_unit']}) · score {a['score']:.2f}")
        st.info(chosen["message"])
        st.dataframe(alerts, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum intervalo ultrapassou o critério de priorização neste recorte.")
elif mode == "GeoNexo Lab":
    st.subheader("Resultados calculados pelo backend, somente na máscara artificial")
    cols = st.columns(4)
    cols[0].metric("MAE baseline", f"{lab['metrics']['baseline']['mae']:.3f} dB")
    cols[1].metric("MAE modelo", f"{lab['metrics']['model']['mae']:.3f} dB")
    cols[2].metric("RMSE modelo", f"{lab['metrics']['model']['rmse']:.3f} dB")
    cols[3].metric("Inferência", f"{lab['inference_ms']:.1f} ms")
    st.caption(lab["limitations"])

st.divider()
st.caption("GeoNexo é um protótipo de pesquisa. Estimativas e alertas não substituem validação nem revisão por geólogos/petrofísicos.")
