"""Presentation-only helpers; all reconstruction comes from geonexo-engine."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def comparison_figure(lab, reviewed, depth, limits, show_overlay=True, revision="initial", reveal_original=True, colorscale="Viridis", unit="AMP · dB"):
    """Four views of exactly the same cells with linked axes and a common value scale."""
    depth = np.asarray(depth, dtype=float)
    reference = np.asarray(lab["reference"], dtype=float)
    artificial = np.asarray(lab["artificial_mask"], dtype=bool)
    width = reference.shape[1]
    x = np.arange(width)
    matrices = [reference if reveal_original else np.full_like(reference, np.nan), lab["masked"], lab["model"], reviewed["reconstruction"]]
    fig = make_subplots(
        rows=2, cols=2, shared_xaxes="all", shared_yaxes="all",
        horizontal_spacing=0.13, vertical_spacing=0.23,
        subplot_titles=("01 · Original verdadeiro" if reveal_original else "01 · Original guardado — revele acima", "02 · Entrada incompleta",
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
                line=dict(color="#ffffff", width=2, dash="dot", smoothing=0),
                colorscale=[[0,"#ffffff"],[1,"#ffffff"]], showscale=False,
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
                                 title="Azimute · índice", showgrid=False, zeroline=False)
        fig.layout[yname].update(range=y_range, autorange=False,
                                 matches=None if i == 1 else "y", showticklabels=True,
                                 title="Profundidade", showgrid=False, zeroline=False)
    fig.update_annotations(yshift=22, font=dict(size=13), yanchor="bottom")
    fig.update_layout(
        height=820, margin=dict(l=65, r=80, t=90, b=65),
        paper_bgcolor="white", plot_bgcolor="#253b37",
        coloraxis=dict(colorscale=colorscale, cmin=limits[0], cmax=limits[1],
                       colorbar=dict(title=unit, len=0.85, thickness=14)),
        showlegend=False, dragmode="zoom", uirevision=revision,
        font=dict(color="#23453c"), template="plotly_white",
    )
    return fig


def paired_figure(original, reviewed, depth, limits, revision="initial", abstained=None, colorscale="Viridis", focus=None, alerts=None):
    """Operational comparison with shared axes, scale and reset lifecycle."""
    left=image_figure(original,depth,"",limits,revision=revision,focus=focus,alerts=alerts)
    right=image_figure(reviewed,depth,"",limits,revision=revision,focus=focus,abstained=abstained,alerts=alerts)
    fig=make_subplots(rows=1,cols=2,shared_xaxes='all',shared_yaxes='all',horizontal_spacing=.13,
                      subplot_titles=('Original · medido na fonte','Resultado · após política de revisão'))
    for col,source in enumerate([left,right],1):
        for trace in source.data:
            if trace.type=='heatmap' and trace.showscale is not False:
                trace.update(coloraxis='coloraxis')
            fig.add_trace(trace,row=1,col=col)
        for shape in source.layout.shapes:
            fig.add_shape(shape,row=1,col=col)
    for col in [1,2]:
        fig.update_xaxes(range=left.layout.xaxis.range,autorange=False,showgrid=False,zeroline=False,
                         title_text='Parede · índice',row=1,col=col)
        fig.update_yaxes(range=left.layout.yaxis.range,autorange=False,showgrid=False,zeroline=False,
                         title_text='Profundidade' if col==1 else None,row=1,col=col)
    fig.layout.xaxis2.matches='x';fig.layout.yaxis2.matches='y'
    fig.update_annotations(yshift=18,font=dict(size=13),yanchor='bottom')
    fig.update_layout(height=500,margin=dict(l=65,r=70,t=85,b=55),paper_bgcolor='white',plot_bgcolor='#253b37',
        coloraxis=dict(colorscale=colorscale,cmin=limits[0],cmax=limits[1],colorbar=dict(title='AMP · dB',thickness=12)),
        uirevision=revision,dragmode='zoom',showlegend=False,template='plotly_white')
    return fig


def retained_metrics(lab, reviewed):
    from geonexo.lab_metrics import retained_metrics as backend_metrics
    return backend_metrics(lab, reviewed)


def method_comparison_figure(lab,depth,limits,revision='initial',colorscale='Viridis',unit='AMP · dB'):
    """Scientific view of reference, masked input, OpenCV and raw CNN on shared axes."""
    presentation={**lab,'model':lab['baseline']}
    raw={'reconstruction':lab['model'],'abstained_mask':np.zeros_like(lab['artificial_mask'],dtype=bool)}
    fig=comparison_figure(presentation,raw,depth,limits,False,revision,True,colorscale,unit)
    fig.layout.annotations[2].text='03 · OpenCV · previsão bruta'
    fig.layout.annotations[3].text='04 · CNN · previsão bruta'
    return fig


def image_figure(values, depth, title, limits=None, unit="AMP · dB", revision="initial", focus=None, abstained=None, alerts=None):
    values, depth = np.asarray(values, float), np.asarray(depth, float)
    fig = go.Figure(go.Heatmap(z=values, x=np.arange(values.shape[1]), y=depth,
        colorscale="Viridis" if unit == "AMP · dB" else "Magma", zmin=limits[0] if limits else None,
        zmax=limits[1] if limits else None, colorbar=dict(title=unit, thickness=12), hoverongaps=False,
        hovertemplate="Profundidade %{y:.3f}<br>Amostra %{x}<br>Valor %{z:.4f}<extra></extra>"))
    pad = abs(float(np.median(np.diff(depth)))) / 2 if len(depth) > 1 else .5
    xr, yr = [-.5, values.shape[1]-.5], [float(depth.max())+pad, float(depth.min())-pad]
    if focus:
        x0, x1 = focus["azimuth_from"]-.5, focus["azimuth_to"]+.5
        y0, y1 = focus["depth_from"]-pad, focus["depth_to"]+pad
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=y0, y1=y1, line=dict(color="#ef5da8", width=3))
        xr = [max(xr[0], x0-12), min(xr[1], x1+12)]
        yr = [min(yr[0], y1+pad*10), max(yr[1], y0-pad*10)]
    if abstained is not None:
        fig.add_trace(go.Heatmap(z=np.where(np.asarray(abstained, bool), 1., np.nan), y=depth,
            colorscale=[[0,"#e5ad50"],[1,"#e5ad50"]], showscale=False, hoverongaps=False,
            hovertemplate="Em aberto · revisão necessária<extra></extra>"))
    if alerts:
        fig.add_trace(go.Scatter(x=[a['azimuth_from'] for a in alerts],
            y=[(a['depth_from']+a['depth_to'])/2 for a in alerts],
            text=[str(i) for i in range(1,len(alerts)+1)], mode='markers+text',
            marker=dict(size=23,color='#8a1b60',line=dict(color='white',width=1.5)),
            textfont=dict(color='white',size=12), showlegend=False, cliponaxis=False,
            hovertemplate='Alerta %{text}<br>Profundidade %{y:.3f}<br>Amostra %{x}<extra></extra>'))
    fig.update_layout(title=dict(text=title, font=dict(size=14), y=.97, yanchor='top'), height=430,
        margin=dict(l=65,r=60,t=80,b=60), paper_bgcolor="white", plot_bgcolor="#253b37",
        xaxis=dict(title="Parede do poço · índice de amostra", range=xr, autorange=False,showgrid=False,zeroline=False),
        yaxis=dict(title="Profundidade · unidade da fonte", range=yr, autorange=False,showgrid=False,zeroline=False),
        dragmode="zoom", uirevision=revision, template="plotly_white", font=dict(color="#23453c"))
    return fig
