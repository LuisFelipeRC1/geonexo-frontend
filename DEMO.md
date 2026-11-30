# Roteiro da demonstração

1. Inicie com `streamlit run app.py` e use o exemplo TATU-22 já preparado.
2. Em **Original**, explique que linhas são profundidade, colunas são azimute e os valores são amplitudes WAID.
3. Em **Máscara e baseline**, altere padrão/percentual/semente. Observe as métricas calculadas apenas nas células ocultadas e os pixels medidos preservados.
4. Em **IA e incerteza**, após treinar o artefato, ajuste o limiar. A área sombreada é abstenção pela divergência relativa MC Dropout.
5. Em **Alertas**, navegue para um candidato à revisão. Reforce que é uma pontuação local, sem classificação de feição.

Tempo esperado: cerca de dois minutos. Se o modelo não estiver treinado, a aplicação informa isso e não apresenta uma execução simulada.
