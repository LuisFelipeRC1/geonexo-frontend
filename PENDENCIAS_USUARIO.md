# Pendências do usuário

## Publicar o bundle v1 no Hugging Face

**Status:** bundle preparado; falta autenticação para enviar os arquivos. O Model Repo público `LuisFelipeRC/geonexo-models` existe, mas está vazio além de `.gitattributes`. Não há token Hugging Face autenticado neste ambiente, então não enviei artefatos nem tentei contornar a autenticação.

Depois que os commits forem enviados, no ambiente local onde está `geonexo-backend`:

```powershell
cd geonexo-backend
python -m huggingface_hub.commands.huggingface_cli login
python -m scripts.upload_model_to_hf
```

Use um token Hugging Face com permissão de escrita no prompt local. O script envia somente `geonexo_cnn_v1.pt`, `geonexo_cnn_v1.metadata.json`, `geonexo_cnn_v1.metrics.json` e o Model Card como `README.md`. O token fica no armazenamento local do Hugging Face CLI; não o cole no chat. Não há serviço pago neste fluxo.

## Clicar em Deploy no Streamlit

Depois de confirmar os quatro arquivos na aba Files do Model Repo, selecione no Streamlit Community Cloud o repositório já conectado `LuisFelipeRC1/geonexo-frontend`, branch `main`, arquivo `app.py`; defina o subdomínio `geonexo` para usar `geonexo.streamlit.app` e clique **Deploy**. O Community Cloud usa Python 3.12 por padrão. O app usa por padrão `GEONEXO_MODEL_REPO_ID=LuisFelipeRC/geonexo-models`; não precisa de token se o Model Repo permanecer público. O app verifica a revisão `main`, baixa e mantém os pesos no cache Hugging Face e executa a inferência CPU dentro do próprio Streamlit. Não é necessário publicar nem configurar um backend separado.

Se o modelo passar a privado, configure `HF_TOKEN` em Streamlit Secrets. Não configure nem contrate inferência paga ou hospedagem paga.
