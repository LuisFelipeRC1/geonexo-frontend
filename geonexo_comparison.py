"""Presentation-only helpers; all reconstruction comes from geonexo-engine."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def comparison_figure(lab, reviewed, depth, limits, show_overlay=True, revision="initial"):
    """Four views of exactly the same cells with linked axes and a common value scale."""
    depth = np.asarray(depth, dtype=float)
    reference = np.asarray(lab["reference"], dtype=float)
    artificial = np.asarray(lab["artificial_mask"], dtype=bool)
    width = reference.shape[1]
    x = np.arange(width)
    matrices = [reference, lab["masked"], lab["model"], reviewed["reconstruction"]]
    fig = make_subplots(
        rows=2, cols=2, shared_xaxes="all", shared_yaxes="all",
        horizontal_spacing=0.09, vertical_spacing=0.13,
        subplot_titles=("01 · Original verdadeiro", "02 · Entrada incompleta",
                        "03 · Previsão bruta da IA", "04 · Resultado após revisão"),
    )
    for i, matrix in enumerate(matrices):
        row, col = divmod(i, 2)
        matrix = np.asarray(matrix, dtype=float)
        if matrix.shape != reference.shape:
            raise ValueError("As quatro imagens devem usar o mesmo recorte.")
        fig.add_trace(go.Heatmap(
            z=matrix, x=x, y=depth, coloraxis="coloraxis", hoverongaps=False,
            hovertemplate="Profundidade %{y:.3f}<br>Amostra %{x}<br>Valor %{z:.3f}<extra></extra>",
        ), row=row+1, col=col+1)
        # A thin contour identifies the artificially hidden cells on original and prediction.
        if i in (0, 2) and artificial.any():
            fig.add_trace(go.Contour(
                z=artificial.astype(float), x=x, y=depth,
                autocontour=False, contours=dict(start=0.5, end=0.5, size=1, coloring="lines"),
                line=dict(color="#ffffff", width=1.5, dash="dot"), showscale=False,
                hoverinfo="skip", showlegend=False,
            ), row=row+1, col=col+1)
    if show_overlay:
        abstained = np.asarray(reviewed["abstained_mask"], dtype=bool)
        fig.add_trace(go.Heatmap(
            z=np.where(abstained, 1.0, np.nan), x=x, y=depth,
            colorscale=[[0, "#e5ad50"], [1, "#e5ad50"]], zmin=0, zmax=1,
            showscale=False, hoverongaps=False,
            hovertemplate="Em aberto para revisão<extra></extra>",
        ), row=2, col=2)
    # Explicit extents ensure no graph starts zoomed to only its finite values.
    pad = abs(float(np.median(np.diff(depth)))) / 2 if len(depth) > 1 else 0.5
    y_range = [float(depth.max()) + pad, float(depth.min()) - pad]
    for i in range(1, 5):
        xname = "xaxis" if i == 1 else f"xaxis{i}"
        yname = "yaxis" if i == 1 else f"yaxis{i}"
        fig.layout[xname].update(range=[-0.5, width-0.5], autorange=False,
                                 matches=None if i == 1 else "x", showticklabels=True,
                                 title="Azimute · índice")
        fig.layout[yname].update(range=y_range, autorange=False,
                                 matches=None if i == 1 else "y", showticklabels=True,
                                 title="Profundidade")
    fig.update_layout(
        height=780, margin=dict(l=15, r=25, t=50, b=35),
        paper_bgcolor="white", plot_bgcolor="#253b37",
        coloraxis=dict(colorscale="Viridis", cmin=limits[0], cmax=limits[1],
                       colorbar=dict(title="Valor acústico", len=0.85)),
        showlegend=False, dragmode="zoom", uirevision=revision,
        font=dict(color="#23453c"), template="plotly_white",
    )
    return fig


def retained_metrics(lab, reviewed):
    """Evaluate only accepted artificial pixels using the backend's existing metric."""
    from geonexo.reconstruction import evaluate

    artificial = np.asarray(lab["artificial_mask"], dtype=bool)
    reference = np.asarray(lab["reference"], dtype=float)
    prediction = np.asarray(reviewed["reconstruction"], dtype=float)
    accepted = artificial & np.asarray(reviewed["estimated_mask"], dtype=bool) & np.isfinite(prediction)
    total = int(artificial.sum())
    count = int(accepted.sum())
    scores = evaluate(reference, prediction, accepted) if count else None
    return total, count, scores
