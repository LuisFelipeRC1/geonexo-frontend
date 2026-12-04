# Responsabilidades de processamento

O frontend não implementa nem duplica os algoritmos WAID, baseline, métricas, inferência, incerteza ou alertas. Usa esses módulos como pacote Python versionado do repositório `LuisFelipeRC1/geonexo-backend`, executando-os no próprio processo Streamlit em CPU.

O FastAPI local continua disponível para clientes externos, mas o app publicado não faz chamadas HTTP e não precisa de uma API hospedada. O dataset WAID é baixado de uma revisão fixada; pesos, metadata e métricas são baixados de uma revisão imutável resolvida no Model Hub.

A UI distingue o score relativo de divergência do V1 do score V2 (`risk_db / 10 dB`, estimativa de erro absoluto escalada). Nenhum dos dois é probabilidade; os alertas são candidatos à revisão, não diagnósticos.
