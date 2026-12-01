from __future__ import annotations

import os
import threading
from pathlib import Path

APP_CACHE = Path(__file__).resolve().parent / ".cache"
os.environ.setdefault("HF_HOME", str(APP_CACHE / "huggingface"))

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from geonexo_frontend import load_demo_catalog, resolve_model_config

st.set_page_config(
    page_title="GeoNexo · Da imagem à revisão", page_icon="◈", layout="wide"
)
st.markdown(
    """<style>
.stApp {background:#f4f7f5;color:#183b35}
.block-container {padding-top:2rem;max-width:1480px}
h1,h2,h3 {color:#143e36;letter-spacing:-.025em}
[data-testid="stSidebar"] {background:#e7efea;border-right:1px solid #cdded5}
[data-testid="stMetric"] {background:#fff;border:1px solid #d6e2dc;border-radius:14px;padding:14px 18px}
[data-testid="stMetricLabel"] {color:#526e64}
.hero {background:#123e35;border-radius:22px;padding:30px 36px;margin:0 0 24px;color:#f5faf7}
.hero h1 {color:#fff;font-size:2.9rem;margin:4px 0 10px}
.hero p {color:#c4d9cf;max-width:820px;font-size:1.05rem;margin:0}
.eyebrow {text-transform:uppercase;letter-spacing:.17em;font-size:.75rem;color:#b8dbb5}
.legend {display:flex;gap:18px;flex-wrap:wrap;padding:10px 0 16px;font-size:.86rem}
.legend span {background:white;border:1px solid #d6e2dc;border-radius:20px;padding:6px 13px}
.step {font-size:.78rem;text-transform:uppercase;letter-spacing:.1em;color:#5f7b6d}
</style>""",
    unsafe_allow_html=True,
)


@st.cache_resource(ttl=3600, show_spinner=False)
def cached_catalog():
    return load_demo_catalog(os.getenv("GEONEXO_DATA_CACHE", str(APP_CACHE / "waid")))


@st.cache_resource(ttl=1800, show_spinner=False)
def cached_model(repo_id, revision, token):
    import torch
    from geonexo.model import load_model
    from geonexo.model_hub import download_model_bundle

    torch.set_num_threads(1)
    bundle = download_model_bundle(
        repo_id, revision=revision, token=token, cache_dir=os.getenv("HF_HOME")
    )
    return (
        load_model(bundle.weights_path),
        bundle.metadata,
        bundle.metrics,
        bundle.commit_sha,
        threading.Lock(),
    )


@st.cache_data(ttl=1800, max_entries=8, show_spinner=False)
def cached_lab(
    model_sha, well_id, start, count, kind, fraction, seed, _well, _model, _lock
):
    from geonexo.service import evaluate_interval

    with _lock:
        return evaluate_interval(
            _well,
            _model,
            _well.depth[start : start + count],
            _well.values[start : start + count],
            start,
            kind,
            fraction,
            seed,
        )


@st.cache_data(ttl=1800, max_entries=8, show_spinner=False)
def cached_analysis(model_sha, well_id, start, count, threshold, _well, _model, _lock):
    from geonexo.service import analyze_interval

    with _lock:
        return analyze_interval(
            _well,
            _model,
            _well.depth[start : start + count],
            _well.values[start : start + count],
            start,
            threshold,
        )


def chart(values, depth, title, limits=None, abstained=None, categorical=False):
    fig = go.Figure(
        go.Heatmap(
            z=values,
            y=depth,
            colorscale="Viridis",
            zmin=limits[0] if limits else None,
            zmax=limits[1] if limits else None,
            colorbar=dict(title="dB"),
            hoverongaps=False,
            hovertemplate="Profundidade %{y:.3f}<br>Amostra %{x}<br>%{z:.3f}<extra></extra>",
        )
    )
    if abstained is not None:
        fig.add_trace(
            go.Heatmap(
                z=np.where(np.asarray(abstained), 1, np.nan),
                y=depth,
                colorscale=[[0, "#e5ad50"], [1, "#e5ad50"]],
                showscale=False,
                hoverongaps=False,
                hovertemplate="Mantido em aberto · revisão necessária<extra></extra>",
            )
        )
    if categorical:
        fig.data[0].colorbar.title = "Sinal"
    fig.update_layout(
        title=dict(text=title, font=dict(size=15)),
        height=400,
        margin=dict(l=12, r=10, t=45, b=45),
        paper_bgcolor="white",
        plot_bgcolor="#253b37",
        font=dict(color="#23453c"),
        xaxis_title="Azimute · índice de amostra",
        yaxis_title="Profundidade · unidade da fonte",
        yaxis_autorange="reversed",
        template="plotly_white",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


with st.sidebar:
    st.markdown("## ◈ GeoNexo")
    st.caption("Leitura assistida de imagens acústicas")
    mode = st.radio(
        "Espaço de trabalho",
        [
            "Demonstração guiada",
            "Explorar imagem",
            "IA e incerteza",
            "Alertas",
            "GeoNexo Lab",
        ],
    )
    st.divider()
    st.markdown("**Como ler o resultado**")
    st.caption(
        "Medido: valor preservado. Estimado: proposta do modelo. Em aberto: trecho reservado à revisão do especialista."
    )

st.markdown(
    """<div class="hero"><div class="eyebrow">GeoNexo / interpretação assistida</div>
<h1>Reconstruir. Comparar. Revisar.</h1><p>Veja o que a imagem mede, o que o modelo estima e onde ainda é preciso olhar. A decisão permanece com o especialista.</p></div>""",
    unsafe_allow_html=True,
)
try:
    with st.spinner("Abrindo as amostras reais WAID…"):
        catalog = cached_catalog()
except Exception as exc:
    st.error(f"Não foi possível abrir os dados WAID: {exc}")
    st.stop()

demo = mode == "Demonstração guiada"
lab_mode = demo or mode == "GeoNexo Lab"
if demo:
    well_id, start, count, kind, fraction, seed = "tatu22", 0, 64, "blocks", 0.18, 7
else:
    with st.sidebar:
        with st.form("intervalo"):
            well_id = st.selectbox(
                "Poço", list(catalog), format_func=lambda k: catalog[k].well_name
            )
            start = st.slider("Primeira linha", 0, 176, 0, 8)
            count = st.select_slider("Linhas", options=[32, 64], value=64)
            kind = (
                st.selectbox("Lacuna simulada", ["blocks", "stripes", "scattered"])
                if lab_mode
                else "blocks"
            )
            fraction = (
                st.slider("Fração ocultada (%)", 5, 40, 18) / 100 if lab_mode else 0.18
            )
            seed = st.number_input("Semente", 0, 10000, 7) if lab_mode else 7
            st.form_submit_button("Abrir recorte", use_container_width=True)
well = catalog[well_id]
reference = well.values[start : start + count]
depth = well.depth[start : start + count]
limits = (float(np.nanmin(reference)), float(np.nanmax(reference)))
st.caption(
    f"{well.well_name} · WAID / Petrobras · {count} × 180 amostras · DEPTH {depth[0]:.3f}–{depth[-1]:.3f}"
)

if mode == "Explorar imagem":
    chart(reference, depth, "Imagem original · amostras medidas", limits)
    st.info(
        "As cinco amostras padrão não têm lacunas naturais. Abra a demonstração guiada para observar uma lacuna simulada e a decisão de mantê-la em aberto."
    )
else:
    try:
        try:
            secrets = dict(st.secrets)
        except StreamlitSecretNotFoundError:
            secrets = {}
        repo, rev, token = resolve_model_config(secrets)
        with st.spinner("Preparando o modelo para execução em CPU…"):
            model, metadata, metrics, sha, model_lock = cached_model(repo, rev, token)
    except Exception as exc:
        st.error(
            "Não foi possível carregar o modelo. Você pode explorar a imagem original enquanto isso."
        )
        with st.expander("Detalhes para suporte"):
            st.code(str(exc))
        st.stop()
    if lab_mode:
        st.subheader(
            "Um trecho oculto. Uma decisão visível."
            if demo
            else "GeoNexo Lab · experimente um recorte"
        )
        st.write(
            "Ocultamos amostras de uma imagem real. O modelo recebe somente a entrada mascarada; o original fica guardado para comparação."
        )
        with st.spinner("Reconstruindo o recorte uma vez…"):
            lab = cached_lab(
                sha,
                well_id,
                start,
                count,
                kind,
                fraction,
                int(seed),
                well,
                model,
                model_lock,
            )
        policy = st.radio(
            "Política de revisão",
            ["Maior cobertura", "Mais revisão", "Ajustar manualmente"],
            horizontal=True,
            index=1,
        )
        threshold = {"Maior cobertura": 0.20, "Mais revisão": 0.08}.get(policy, 0.08)
        if policy == "Ajustar manualmente":
            threshold = st.slider(
                "Limiar do sinal para revisão", 0.0, 0.30, 0.08, 0.005
            )
        from geonexo.service import review_lab_result

        result = review_lab_result(lab, threshold)
        missing = int((~np.isfinite(np.asarray(lab["masked"], dtype=float))).sum())
        abstained = int(np.sum(result["abstained_mask"]))
        estimated = int(np.sum(result["estimated_mask"]))
        cols = st.columns(3)
        cols[0].metric("Ocultados no experimento", int(np.sum(lab["artificial_mask"])))
        cols[1].metric("Estimados pelo modelo", estimated)
        cols[2].metric("Em aberto para revisão", abstained)
        st.caption(
            f"Limiar {threshold:.3f} · quanto menor, mais trechos ficam em aberto. Alterar a política reutiliza as mesmas previsões em cache."
        )
        st.markdown(
            '<div class="legend"><span>Medido · preservado</span><span>Estimado · dentro da lacuna</span><span>🟨 Em aberto · revisão</span><span>Fundo escuro · sem valor</span></div>',
            unsafe_allow_html=True,
        )
        reveal = st.toggle("Revelar o original guardado", value=False)
        left, right = st.columns(2)
        with left:
            chart(
                lab["reference"] if reveal else lab["masked"],
                depth,
                "01 / Original revelado"
                if reveal
                else "01 / Entrada com lacuna simulada",
                limits,
            )
        with right:
            chart(
                result["reconstruction"],
                depth,
                "02 / Resultado com política de revisão",
                limits,
                result["abstained_mask"],
            )
        st.info(
            "Sinal para revisão = divergência entre oito previsões do modelo. Não é probabilidade de erro. Amarelo significa que a estimativa foi retirada da saída para revisão humana."
        )
        if st.toggle("Comparar com OpenCV e mostrar o sinal", value=False):
            a, b = st.columns(2)
            with a:
                chart(lab["baseline"], depth, "OpenCV · método tradicional", limits)
            with b:
                chart(
                    lab["uncertainty_score"],
                    depth,
                    "Sinal de divergência · sem calibração",
                    categorical=True,
                )
            st.table(
                {
                    "Método": ["OpenCV", "CNN"],
                    "MAE (dB)": [
                        lab["metrics"]["baseline"]["mae"],
                        lab["metrics"]["model"]["mae"],
                    ],
                    "RMSE (dB)": [
                        lab["metrics"]["baseline"]["rmse"],
                        lab["metrics"]["model"]["rmse"],
                    ],
                }
            )
            st.caption(
                "Métricas calculadas em TODOS os pixels artificialmente ocultados, antes da abstenção. Retirar estimativas da visualização não melhora essas métricas. Este caso demonstrativo não representa uma avaliação independente."
            )
        with st.expander("Roteiro de apresentação · 45 segundos"):
            st.write(
                "1. Mostre a lacuna simulada. 2. Selecione Maior cobertura para ver as estimativas. 3. Selecione Mais revisão para deixar parte do trecho em aberto. 4. Revele o original para comparar. 5. Explique que o sinal ainda não é calibrado e que o geólogo decide."
            )
            st.caption(
                f"Caso reprodutível: {well_id}, primeira linha {start}, {count} linhas, máscara {kind}, fração {fraction}, semente {seed}. Modelo {sha[:12]}."
            )
    else:
        threshold = (
            st.slider("Limiar do sinal para revisão", 0.0, 0.30, 0.08, 0.005)
            if mode == "IA e incerteza"
            else 0.08
        )
        result = cached_analysis(
            sha, well_id, start, count, threshold, well, model, model_lock
        )
        if mode == "Alertas":
            chart(
                result["anomaly_score"],
                depth,
                "Desvios locais · candidatos à revisão",
                categorical=True,
            )
            st.dataframe(result["alerts"], use_container_width=True, hide_index=True)
            st.caption(
                "Score de desvio local, sem classificação ou diagnóstico geológico."
            )
        else:
            chart(
                result["reconstruction"],
                depth,
                "Imagem preservada / estimativas nas lacunas",
                limits,
                result["abstained_mask"],
            )
            if not np.sum(result["natural_missing_mask"]):
                st.info(
                    "Este recorte não tem lacunas naturais: todos os valores são preservados e nenhuma inferência neural é necessária. Na demonstração guiada você pode observar a abstenção sobre uma lacuna simulada."
                )
    with st.sidebar.expander("Modelo e atualização"):
        st.caption(f"{metadata.get('artifact_version', 'CNN')} · CPU · {sha[:12]}")
        if st.button("Buscar modelo atualizado"):
            cached_model.clear()
            cached_lab.clear()
            cached_analysis.clear()
            st.rerun()

st.divider()
with st.expander("O que os testes demonstraram — e o que ainda não demonstraram"):
    st.write(
        "Na validação em ANTILOPE-37, o OpenCV teve menor MAE e RMSE. Em BOTOROSA-47, a CNN teve MAE ligeiramente menor e RMSE ligeiramente maior. Não há ganho geral demonstrado. O sinal de divergência ainda não demonstrou ordenar o erro; é um sinal experimental para revisão."
    )
    st.caption(
        "Dados Petrobras WAID · CC BY 4.0. Profundidade preservada conforme a fonte, cuja unidade não é informada no CSV AMP. Azimute é índice de amostra, não graus. Protótipo de pesquisa, sem diagnóstico geológico."
    )
