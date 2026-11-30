# Decisões técnicas

- Interface Streamlit no frontend; todo processamento fica no backend FastAPI.
- Contrato JSON `/api/v1`, matrizes profundidade × azimute e eixos/unidades conforme `docs/API_CONTRACT.md` do backend; unidade DEPTH é exibida como não especificada pela fonte.
- UI acessa catálogo, intervalos, análise e GeoNexo Lab pelo cliente `geonexo/api_client.py`; sem reprodução de modelos, métricas ou scores locais.
- Score é divergência relativa não calibrada; alertas são candidatos à revisão, não diagnósticos.
