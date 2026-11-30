# Responsabilidades de processamento

O frontend não baixa nem transforma WAID, não calcula baseline ou métricas, não treina modelo e não cria alertas. Todas essas operações pertencem ao serviço FastAPI em `LuisFelipeRC1/geonexo-backend`.

Este app consulta `GET /api/v1/wells` e `/wells/{id}/intervals`, e usa `POST /api/v1/analyze` e `/lab/evaluate` para apresentar resultados. As regras de eixos, unidades, máscara, incerteza e limitações estão no contrato versionado [`API_CONTRACT.md`](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/API_CONTRACT.md).

A UI trata score de incerteza como divergência relativa não calibrada e os alertas como candidatos à revisão. Não os apresenta como probabilidades ou diagnósticos.
