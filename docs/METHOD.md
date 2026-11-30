# Responsabilidades de processamento

O frontend não implementa nem duplica os algoritmos WAID, baseline, métricas, inferência, incerteza ou alertas. Usa esses módulos como pacote Python versionado do repositório `LuisFelipeRC1/geonexo-backend`, executando-os no próprio processo Streamlit em CPU.

O FastAPI local continua disponível para clientes externos, mas o app publicado não faz chamadas HTTP e não precisa de uma API hospedada. O dataset WAID é baixado de uma revisão fixada; pesos, metadata e métricas são baixados de uma revisão imutável resolvida no Model Hub.

A UI trata score de incerteza como divergência relativa não calibrada e os alertas como candidatos à revisão. Não os apresenta como probabilidades ou diagnósticos.
