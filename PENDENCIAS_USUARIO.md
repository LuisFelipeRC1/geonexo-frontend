# Pendências do usuário

## Clicar em Deploy no Streamlit Community Cloud

**Status:** versão integrada pronta e validada localmente; aguarda somente o clique de publicação do usuário. O bundle público `LuisFelipeRC/geonexo-models` já foi carregado e testado na revisão `c18d1a24d48373c64ee9c64f471e9a3510178787`.

No Streamlit Community Cloud, selecione o repositório conectado `LuisFelipeRC1/geonexo-frontend`, branch `main`, arquivo `app.py`; defina o subdomínio `geonexo` para usar `geonexo.streamlit.app` e clique **Deploy** ou reinicie o app que falhou para instalar o commit atualizado. O app suporta Python 3.11–3.15, incluindo o Python 3.14 indicado no log de falha. O app usa `GEONEXO_MODEL_REPO_ID=LuisFelipeRC/geonexo-models`, baixa/cacheia pesos, metadados e métricas e executa inferência em CPU no mesmo processo; não requer backend separado nem secrets enquanto o repo permanecer público.

Não configure nem contrate inferência, GPU ou hospedagem pagas. Após o deploy, valide o log de inicialização e selecione “IA e incerteza” e “GeoNexo Lab”.

## Revogar o token Hugging Face compartilhado no chat

O upload do modelo já foi concluído e o repositório é público. Revogue o token que foi colado na conversa em Hugging Face → Settings → Access Tokens. O app não precisa de token enquanto o model repo permanecer público; crie outro somente se for necessário fazer upload de novos artefatos.
