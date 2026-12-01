# Intervenções humanas indispensáveis

A versão atual pode ser executada e avaliada gratuitamente, inclusive com síntese local. Hugging Face público e Streamlit já configurados.

Para ativar as respostas remotas do GeoNexo Copilot e permitir uma requisição real de validação, configure `GEMINI_API_KEY` nos Secrets de `geonexo.streamlit.app` com chave de um projeto Google AI Studio elegível ao nível gratuito, sem faturamento. Opcional: `GEMINI_MODEL="gemini-3.1-flash-lite"`. Não envie a chave no chat nem faça commit dela. Enquanto isso, a síntese local funciona. Esta é a única intervenção nova indispensável; uma requisição real Gemini não pode ser declarada validada antes da chave estar disponível.

Antes de distribuição/comercialização do código GeoNexo, a equipe precisa definir a licença do próprio código e os direitos de distribuição. A licença CC BY 4.0 dos dados WAID não resolve essa decisão. Isso não impede testar a aplicação atual.

Uma futura evolução do modelo depende da entrega científica de um bundle e avaliação pelo responsável: arquitetura, pré-processamento, licenças, split e calibração. Não bloqueia o v1. O diagnóstico já está disponível em README_JOAO_VICTOR.md no backend.
