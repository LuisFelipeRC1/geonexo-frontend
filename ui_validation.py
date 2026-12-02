import numpy as np
import plotly.graph_objects as go
import streamlit as st
from ui_common import chart, reset_control, PLOT_CONFIG

def display_metrics(lab, report, threshold, depth, identity, unit='dB'):
    from geonexo.lab_metrics import error_maps, risk_coverage, signal_distribution
    st.subheader('Erro de reconstrução e cobertura')
    st.write('O original guardado permite medir o erro onde ocultamos dados. MAE é o erro absoluto médio; RMSE dá mais peso aos erros grandes. Menores são melhores.')
    rows = []
    for stage, label, n in [('before','Toda a lacuna',report['before_count']), ('after','Apenas pixels mantidos',report['after_count'])]:
        for method, name in [('baseline','OpenCV'), ('model','CNN')]:
            scores = report[stage][method]
            rows.append({'Avaliação': label, 'Método': name, 'Pixels comparados': n,
                         f'MAE ({unit})': f"{scores['mae']:.4f}" if scores else 'Não aplicável',
                         f'RMSE ({unit})': f"{scores['rmse']:.4f}" if scores else 'Não aplicável'})
    st.table(rows)
    if not report['after_count']:
        st.info('Não aplicável — nenhuma estimativa mantida para comparação. Ausência de erro calculável não significa erro zero.')
    st.caption('OpenCV e CNN usam exatamente os mesmos pixels em cada etapa. A política é aplicada à CNN; o OpenCV é avaliado nesse mesmo subconjunto para comparação justa. Menor cobertura não garante menor erro.')
    with st.expander('Análise técnica · percentis, histograma e erro versus cobertura', expanded=False):
        show_technical = st.checkbox('Carregar gráficos técnicos')
        if show_technical:
            distribution = signal_distribution(lab)
            st.dataframe([{'Percentil':k, 'Sinal':v} for k,v in distribution['quantiles'].items()], hide_index=True, use_container_width=True)
            edges = np.asarray(distribution['edges'])
            if edges.size:
                fig = go.Figure(go.Bar(x=(edges[:-1]+edges[1:])/2, y=distribution['histogram'], marker_color='#26765d'))
                fig.add_vline(x=threshold, line_color='#b44823', annotation_text='Limiar atual')
                fig.update_layout(height=270, xaxis_title='Sinal para revisão', yaxis_title='Pixels ocultados', margin=dict(t=30,b=40))
                st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
            st.caption(f"{report['rejected']} pixels retirados no limiar {threshold:.3f}; {distribution['invalid']} sinais não finitos. Sinal = divergência entre oito previsões, normalizada pelo intervalo P99–P1 da entrada medida. Não é probabilidade de erro.")
            curve = risk_coverage(lab, threshold)
            fig = go.Figure()
            for metric in ['mae','rmse']:
                fig.add_trace(go.Scatter(x=[p['coverage'] for p in curve],
                    y=[p['after']['model'][metric] if p['after']['model'] else None for p in curve],
                    customdata=[[p['threshold'],p['abstention']] for p in curve], mode='lines+markers', name=metric.upper(),
                    hovertemplate=f'Mantido %{{x:.1f}}%<br>Erro %{{y:.4f}} {unit}<br>Limiar %{{customdata[0]:.4f}}<br>Retirado %{{customdata[1]:.1f}}%<extra>%{{fullData.name}}</extra>'))
            fig.add_vline(x=report['coverage'], line_dash='dot', annotation_text='Política atual')
            fig.update_layout(height=330, xaxis_title='Cobertura da lacuna (%)', yaxis_title=f'Erro nos pixels mantidos ({unit})', margin=dict(t=30,b=40))
            st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG)
            st.caption('Cada ponto reaplica um limiar às mesmas previsões em cache. Não há nova inferência. A curva descreve este experimento; não escolhe uma política ótima nem demonstra calibração.')
    if st.checkbox('Abrir mapas de erro e divergência'):
        errors = error_maps(lab)
        maximum = max(float(np.nanmax(values)) for values in errors.values())
        shared = reset_control(f'errors-reset-{identity}', 'Restaurar mapas de erro')
        a,b = st.columns(2)
        with a:
            chart(errors['baseline'], depth, 'Erro absoluto · OpenCV', (0,maximum), 'Erro · '+unit, identity, shared_reset=shared)
        with b:
            chart(errors['model'], depth, 'Erro absoluto · CNN', (0,maximum), 'Erro · '+unit, identity, shared_reset=shared)
        signal = np.where(np.asarray(lab['artificial_mask'],bool), np.asarray(lab['uncertainty_score'],float), np.nan)
        chart(signal, depth, 'Divergência entre previsões', unit='Sinal relativo', identity=identity)
        st.caption('Os dois mapas de erro compartilham sua escala, separada da escala acústica. A divergência tem escala própria e não mede erro observado.')

