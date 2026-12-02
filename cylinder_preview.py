"""Schematic cylindrical view of an existing WAID/U-Net v2 analysis.

This module only maps the active matrices to display coordinates. It does not
estimate a borehole diameter, physical angle, geology, or missing measurements.
"""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go


LAYERS = ('Textura acústica', 'Regiões reconstruídas', 'Incerteza do modelo')


def _closed(array: np.ndarray) -> np.ndarray:
    """Repeat sample zero at the seam without inventing another measurement."""
    return np.concatenate((array, array[:, :1]), axis=1)


def build_cylinder_figure(snapshot: dict, layer: str, show_alerts: bool = True) -> go.Figure:
    if layer not in LAYERS:
        raise ValueError('Camada 3D desconhecida.')
    original = np.asarray(snapshot['original'], dtype=float)
    reviewed = np.asarray(snapshot['reconstruction'], dtype=float)
    estimated = np.asarray(snapshot['estimated_mask'], dtype=bool)
    abstained = np.asarray(snapshot['abstained_mask'], dtype=bool)
    risk = np.asarray(snapshot['risk_db'], dtype=float)
    if original.ndim != 2 or original.shape[0] < 2 or original.shape[1] < 3:
        raise ValueError('A matriz acústica não tem dimensões suficientes para a prévia 3D.')
    if any(item.shape != original.shape for item in (reviewed, estimated, abstained, risk)):
        raise ValueError('Matriz, máscaras e risco devem ter as mesmas dimensões.')
    if not snapshot.get('reconstruction_performed'):
        raise ValueError('A prévia 3D requer uma reconstrução já executada.')

    rows, cols = original.shape
    sample_index = np.arange(cols + 1) % cols
    theta = 2 * np.pi * np.arange(cols + 1) / cols
    x = np.broadcast_to(np.cos(theta), (rows, cols + 1))
    y = np.broadcast_to(np.sin(theta), (rows, cols + 1))
    z = np.broadcast_to(np.arange(rows)[:, None], (rows, cols + 1))
    # The observed samples always come from the input; accepted estimates come
    # from the reviewed v2 output. Abstained positions remain unfilled.
    texture = np.where(np.isfinite(original), original, np.where(estimated, reviewed, np.nan))
    finite = texture[np.isfinite(texture)]
    if not finite.size:
        raise ValueError('Não há textura acústica finita para exibir.')
    limits = snapshot.get('limits')
    cmin, cmax = (float(limits[0]), float(limits[1])) if limits is not None else (float(finite.min()), float(finite.max()))
    if cmax <= cmin:
        cmax = cmin + 1e-9

    fig = go.Figure()
    displayed_texture = _closed(texture)
    fig.add_trace(go.Surface(
        x=x, y=y, z=np.where(np.isfinite(displayed_texture), z, np.nan), surfacecolor=displayed_texture,
        customdata=np.broadcast_to(sample_index, (rows, cols + 1)),
        colorscale='Viridis', cmin=cmin, cmax=cmax,
        colorbar={'title': snapshot.get('value_unit') or 'AMP', 'len': 0.7},
        showscale=layer != 'Incerteza do modelo', connectgaps=False,
        opacity=0.92 if layer == 'Textura acústica' else 0.55,
        hovertemplate='Linha do recorte %{z:.0f}<br>Amostra %{customdata}<br>AMP %{surfacecolor:.2f}<extra></extra>',
        name='Medições e estimativas aceitas',
    ))

    def mask_surface(mask: np.ndarray, color: str, name: str, radius: float) -> None:
        visible = _closed(mask)
        if not np.any(visible):
            return
        fig.add_trace(go.Surface(
            x=x * radius, y=y * radius, z=np.where(visible, z, np.nan),
            surfacecolor=np.ones_like(z, dtype=float),
            colorscale=[[0, color], [1, color]], cmin=0, cmax=1,
            showscale=False, opacity=0.88, connectgaps=False,
            hovertemplate=f'{name}<br>Linha do recorte %{{z:.0f}}<extra></extra>',
            name=name,
        ))

    if layer == 'Regiões reconstruídas':
        mask_surface(estimated, '#18a6ac', 'Estimativa aceita', 1.012)
        mask_surface(abstained, '#f2c14e', 'Mantida em aberto', 1.024)
    elif layer == 'Incerteza do modelo':
        missing = ~np.isfinite(original)
        visible = _closed(missing & np.isfinite(risk))
        finite_risk = risk[missing & np.isfinite(risk)]
        if finite_risk.size:
            fig.add_trace(go.Surface(
                x=x * 1.012, y=y * 1.012, z=np.where(visible, z, np.nan),
                surfacecolor=_closed(risk), colorscale='Magma',
                cmin=0, cmax=max(float(finite_risk.max()), 1e-9),
                colorbar={'title': 'Risco (dB)', 'len': 0.7},
                showscale=True, opacity=0.95, connectgaps=False,
                hovertemplate='Linha do recorte %{z:.0f}<br>Erro absoluto esperado %{surfacecolor:.2f} dB<extra></extra>',
                name='Risco v2 nas lacunas',
            ))
        mask_surface(abstained, '#f2c14e', 'Mantida em aberto', 1.024)

    if show_alerts:
        depth = np.asarray(snapshot['depth'], dtype=float)
        if depth.shape != (rows,):
            raise ValueError('O eixo de profundidade não corresponde às linhas da matriz.')
        points = []
        for number, candidate in enumerate(snapshot.get('candidates', []), 1):
            a = candidate.get('azimuth_from')
            b = candidate.get('azimuth_to')
            lo = candidate.get('depth_from')
            hi = candidate.get('depth_to')
            if any(value is None for value in (a, b, lo, hi)):
                continue
            sample = int(np.clip(round((float(a) + float(b)) / 2), 0, cols - 1))
            row = int(np.argmin(np.abs(depth - (float(lo) + float(hi)) / 2)))
            points.append((number, row, sample, str(candidate.get('label') or candidate.get('region_id') or number)))
        if points:
            fig.add_trace(go.Scatter3d(
                x=[1.09 * np.cos(2 * np.pi * item[2] / cols) for item in points],
                y=[1.09 * np.sin(2 * np.pi * item[2] / cols) for item in points],
                z=[item[1] for item in points],
                mode='markers+text', text=[str(item[0]) for item in points],
                textposition='top center',
                marker={'size': 5, 'color': '#d84d43', 'line': {'width': 1, 'color': '#ffffff'}},
                customdata=[item[3] for item in points],
                hovertemplate='Alerta %{text}: %{customdata}<br>Linha do recorte %{z:.0f}<extra></extra>',
                name='Alertas existentes',
            ))

    fig.update_layout(
        height=480, margin={'l': 0, 'r': 0, 't': 8, 'b': 0},
        paper_bgcolor='#f6f9f7', font={'color': '#153b35'},
        uirevision=str(snapshot.get('analysis_id', 'active')),
        scene={
            'xaxis': {'title': 'X · raio normalizado', 'range': [-1.2, 1.2]},
            'yaxis': {'title': 'Y · raio normalizado', 'range': [-1.2, 1.2]},
            'zaxis': {'title': 'Linha do recorte (índice)', 'range': [0, rows - 1]},
            'aspectmode': 'manual', 'aspectratio': {'x': 1, 'y': 1, 'z': 1.8},
            'camera': {'eye': {'x': 1.6, 'y': 1.45, 'z': 0.85}},
            'dragmode': 'orbit',
        },
    )
    return fig
