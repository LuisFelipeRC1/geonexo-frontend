# Intervenções humanas indispensáveis

O Streamlit público permanece no v1. A integração premium/v2 está isolada para validação local e não requer serviço pago.

- **Distribuição comercial:** a equipe deve definir a licença do código GeoNexo e confirmar os direitos de distribuição. A licença CC BY 4.0 dos dados WAID não substitui essa decisão. Não impede o uso e a validação da versão atual.
- **Publicação do v2:** configurar localmente um token temporário do Hugging Face com escrita restrita a `LuisFelipeRC/geonexo-models`. O token salvo recebeu HTTP 401; não o compartilhe no chat nem o adicione ao GitHub. Até a publicação, o Docker usa o bundle entregue em montagem local somente leitura.
- **Ativação:** validar visual e funcionalmente o Docker integrado e autorizar o merge dos PRs e o deploy público. Nenhuma mudança na `main` ou no Streamlit público será feita antes disso.
