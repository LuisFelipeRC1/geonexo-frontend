# Intervenções humanas indispensáveis

O Streamlit público permanece no v1. A integração premium/v2 está isolada para validação local e não requer serviço pago.

- **Direitos dos artefatos v2:** confirmar expressamente com o operador os direitos de distribuição dos pesos, metadados e métricas **antes de qualquer upload** ao Hugging Face, mesmo depois de configurar o novo token. A licença comercial do código GeoNexo será decidida posteriormente pela equipe; a licença CC BY 4.0 dos dados WAID não substitui essas decisões.
- **Credencial para publicação futura:** configurar localmente um token temporário do Hugging Face com escrita restrita a `LuisFelipeRC/geonexo-models`. O token anterior recebeu HTTP 401; não o compartilhe no chat nem o adicione ao GitHub. O Docker continua com o bundle local montado somente para leitura.
- **Ativação:** validar visual e funcionalmente o Docker integrado e autorizar o merge dos PRs e o deploy público. Nenhuma mudança na `main` ou no Streamlit público será feita antes disso.
