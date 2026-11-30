# Status

Atualizado em 2026-11-30.

- `app.py` implementa interface Streamlit consumidora da API backend.
- `geonexo/api_client.py` é o único módulo de integração; ingestão, baseline, IA, incerteza, alertas e métricas são responsabilidade de `geonexo-backend`.
- UI permite selecionar poço/intervalo, visualizar camadas, explorar candidatos e chamar GeoNexo Lab.
- Testes do cliente HTTP e workflow CI adicionados.
- URL pública não configurada; `GEONEXO_API_URL` deve apontar para uma API publicada.
