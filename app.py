from __future__ import annotations

import os
from pathlib import Path

# Keep app caches inside this repository's runtime directory, outside Git.
APP_CACHE = Path(__file__).resolve().parent / ".cache"
os.environ.setdefault("HF_HOME", str(APP_CACHE / "huggingface"))

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import torch
from streamlit.errors import StreamlitSecretNotFoundError

from geonexo.model import load_model
from geonexo.model_hub import download_model_bundle
from geonexo.service import analyze_interval, evaluate_interval
from geonexo_frontend import load_demo_catalog, resolve_model_config

st.set_page_config(page_title="GeoNexo · Imagens acústicas", page_icon="🌍", layout="wide")
st.markdown("""<style>
.stApp { background: #f6f9f7; }
[data-testid="stMetric"] { background: white; border: 1px solid #dfe9e3; padding: 14px; border-radius: 12px; }
h1,h2,h3 { color: #164c3c; }
</style>""", unsafe_allow_html=True)
st.title("🌍 GeoNexo")
st.caption("Leitura assistida de imagem acústica · alertas para revisão especializada, sem diagnóstico geológico")


@st.cache_resource(ttl=3600, show_spinner=False)
def cached_catalog():
    data_dir = os.getenv("GEONEXO_DATA_CACHE", str(APP_CACHE / "waid"))
    return load_demo_catalog(data_dir)


@st.cache_resource(ttl=1800, show_spinner=False)
def cached_model(repo_id: str, revision: str, token: str | None):
    if torch.cuda.is_available():
        raise RuntimeError("Esta aplicação foi configurada para inferência somente em CPU.")
    torch.set_num_threads(1)
    cache_dir = os.getenv("HF_HOME")
    bundle = download_model_bundle(repo_id, revision=revision, token=token, cache_dir=cache_dir)
    model = load_model(bundle.weights_path)
    return model, bundle.metadata, bundle.metrics, bundle.commit_sha


with st.sidebar:
    st.header("Modelo")
    try:
        secrets = dict(st.secrets)
    except StreamlitSecretNotFoundError:
        secrets = {}
    model_repo_id, model_revision, hf_token = resolve_model_config(secrets)
    st.caption(f"Model ID: `{model_repo_id}` · revisão `{model_revision}`")
    if st.button("Verificar atualização do modelo", use_container_width=True):
        cached_model.clear()
        st.rerun()
    st.caption("A revisão é consultada novamente a cada 30 min. O botão força a verificação agora.")

try:
    with st.spinner("Carregando amostras WAID (primeira execução)…"):
        catalog = cached_catalog()
except Exception as exc:
    st.error(f"Não foi possível carregar as amostras WAID: {exc}")
    st.stop()

model = model_metadata = model_metrics = model_sha = None
model_error = None
try:
    with st.spinner("Carregando o modelo do Hugging Face para inferência CPU…"):
        model, model_metadata, model_metrics, model_sha = cached_model(model_repo_id, model_revision, hf_token)
    with st.sidebar:
        st.success(f"Modelo pronto · {model_metadata.get('artifact_version', 'versão não informada')}")
        st.caption(f"Commit do modelo: `{model_sha[:12]}`")
except Exception as exc:
    model_error = str(exc)
    with st.sidebar:
        st.error("Pesos ainda indisponíveis no Hugging Face.")
        st.caption("Envie os três arquivos listados em PENDENCIAS_USUARIO.md e recarregue o app.")

with st.sidebar:
    st.header("Navegação")
    selected_id = st.selectbox("Poço", list(catalog), format_func=lambda well_id: f"{catalog[well_id].well_name} · {well_id}")
    selected_well = catalog[selected_id]
    mode = st.radio("Visualização", ["Original", "IA e incerteza", "Alertas", "GeoNexo Lab"])
    row_count = st.slider("Linhas de profundidade", 8, min(256, len(selected_well.depth)), min(128, len(selected_well.depth)), 8)
    row_start = st.slider("Início do intervalo", 0, max(0, len(selected_well.depth) - row_count), 0, 1)
    threshold = st.slider("Limiar de abstenção", 0.0, 0.5, 0.08, 0.01)

depth = selected_well.depth[row_start:row_start + row_count]
source_values = selected_well.values[row_start:row_start + row_count].copy()
azimuth = list(range(source_values.shape[1]))
st.markdown(f"**{selected_well.well_name} · WAID** · DEPTH {depth[0]:.3f}–{depth[-1]:.3f} ({selected_well.depth_unit}) · {len(depth)} × {len(azimuth)} pixels")
st.caption(selected_well.source + " · amplitudes dB · unidade DEPTH não informada no CSV · eixo horizontal é índice de amostra, não graus.")

analysis = None
lab = None
if mode in ("IA e incerteza", "Alertas", "GeoNexo Lab"):
    if model is None:
        st.warning(f"Inferência indisponível até o upload do bundle de pesos. {model_error or ''}")
        st.stop()

if mode in ("IA e incerteza", "Alertas"):
    with st.spinner("Executando inferência em CPU…"):
        analysis = analyze_interval(selected_well, model, depth, source_values, row_start, threshold, seed=7)
elif mode == "GeoNexo Lab":
    with st.sidebar:
        fraction = st.slider("Lacunas artificiais (%)", 5, 45, 18, 1)
        mask_kind = st.selectbox("Padrão", ["blocks", "stripes", "scattered"])
        seed = st.number_input("Semente", 0, 100000, 7)
        layer = st.selectbox("Resultado", ["Referência", "Máscara", "Baseline", "Modelo", "Erro do modelo"])
    with st.spinner("Executando experimento local…"):
        lab = evaluate_interval(selected_well, model, depth, source_values, row_start, mask_kind, fraction / 100, int(seed))

if mode == "Original":
    matrix = source_values
    title, scale = "Imagem acústica original · valores medidos", "Turbo"
elif mode == "IA e incerteza":
    matrix = analysis["reconstruction"]
    title = f"Reconstrução · {model_metadata.get('artifact_version', 'GeoNexo CNN')} · sombreado representa abstenção"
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
    fig.add_trace(go.Heatmap(z=np.where(abstained > 0, 1, np.nan), x=azimuth, y=depth, colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(20,20,20,.8)"]], showscale=False, name="Abstenção"))
fig.update_layout(title=title, height=620, margin=dict(l=10, r=10, t=65, b=10), xaxis_title="Azimute (índice de amostra)", yaxis_title=f"Profundidade ({selected_well.depth_unit})", yaxis_autorange="reversed", template="plotly_white")
selected_row = st.slider("Navegar por profundidade", 0, len(depth) - 1, len(depth) // 2, format="linha %d")
fig.add_hline(y=float(depth[selected_row]), line_color="#ffdb4d", line_width=2, annotation_text=f"{depth[selected_row]:.3f}")
st.plotly_chart(fig, use_container_width=True)

if mode == "IA e incerteza":
    cols = st.columns(3)
    cols[0].metric("Pixels abstidos", f"{np.asarray(analysis['abstained_mask']).sum():,}")
    cols[1].metric("Inferência CPU", f"{analysis['inference_ms']:.1f} ms")
    cols[2].metric("Versão do modelo", model_metadata.get("artifact_version", "não informada"))
    st.caption(analysis["uncertainty_interpretation"])
elif mode == "Alertas":
    alerts = analysis["alerts"]
    st.subheader("Intervalos candidatos à revisão")
    if alerts:
        chosen = st.selectbox("Navegar até candidato", alerts, format_func=lambda item: f"{item['depth_from']:.3f}–{item['depth_to']:.3f} ({selected_well.depth_unit}) · score {item['score']:.2f}")
        st.info(chosen["message"])
        st.dataframe(alerts, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum intervalo ultrapassou o critério de priorização neste recorte.")
elif mode == "GeoNexo Lab":
    st.subheader("Resultados calculados na máscara artificial")
    cols = st.columns(4)
    cols[0].metric("MAE baseline", f"{lab['metrics']['baseline']['mae']:.3f} dB")
    cols[1].metric("MAE modelo", f"{lab['metrics']['model']['mae']:.3f} dB")
    cols[2].metric("RMSE modelo", f"{lab['metrics']['model']['rmse']:.3f} dB")
    cols[3].metric("Inferência CPU", f"{lab['inference_ms']:.1f} ms")
    st.caption(lab["limitations"])

if model_metrics:
    validation = model_metrics.get("validation", {}).get("metrics", {})
    if validation and validation.get("model", {}).get("mae", 0) > validation.get("baseline", {}).get("mae", 0):
        st.warning("No experimento de validação registrado, a CNN teve MAE superior ao baseline tradicional. Confira os resultados e limitações no Model Card.")

st.divider()
st.caption("GeoNexo é um protótipo de pesquisa. Estimativas e alertas não substituem validação nem revisão por geólogos/petrofísicos.")
