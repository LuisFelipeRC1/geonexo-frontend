# GeoNexo

Inspeção assistida de imagens acústicas de poços com reconstrução em CPU, indicação de estimativas em aberto e revisão humana. [Aplicação pública](https://geonexo.streamlit.app/) · [Motor científico](https://github.com/LuisFelipeRC1/geonexo-backend) · [Validação](VALIDATION.md) · [Decisões](DECISIONS.md).

## Fluxo atual

1. **Reconstrução:** selecione poço, arquivo, tipo de análise e intervalo. O início é TATU-22/AMP00, 64 linhas, lacuna simulada em blocos de 18%, semente 7. Clique em **Executar análise** para ver original verdadeiro, entrada incompleta, OpenCV e CNN v1. Imagem completa mostra um único gráfico, sem inferência. ANTILOPE-37/AMP09 contém uma lacuna natural conhecida nas duas últimas linhas; clique em **Executar reconstrução** quando ela estiver no intervalo.
2. **Incerteza:** compare previsão bruta, resultado após revisão, sinal de divergência e erro observado quando existe referência. Escolha maior cobertura, mais revisão ou limiar manual. Cobertura não é precisão. Em zero de cobertura, MAE/RMSE são não aplicáveis. Em lacunas naturais, não há referência verdadeira para calcular erro.
3. **Produtividade:** localize regiões candidatas, registre observação e decisão, consulte a síntese local ou faça perguntas ao provedor Copilot selecionado quando a fonte pública WAID for autorizada. Prepare o PDF, CSV, NPZ, PNG e metadados JSON pelo botão **Relatório**. Todos os artefatos usam o intervalo e parâmetros selecionados.

Controles de intervalo, máscara, fração e semente ficam no painel avançado. Contraste altera somente a apresentação, sem mudar a análise. Zoom por arraste e retorno pela barra do gráfico estão disponíveis. Notas, importações e resultados ficam apenas na sessão; exporte antes de encerrar.

## Importação de CSV

**Importar poço** adiciona um ou mais arquivos autorizados ao seletor da sessão. Use CSV UTF-8, delimitador `;`, cabeçalho `DEPTH;IMG_AMP[0];...;IMG_AMP[179]`, profundidade crescente, 8 a 5.000 linhas e até 12 MiB por arquivo. Célula vazia e código de ausência declarado (padrão `-9999`) são lacunas. Ponto e vírgula separa colunas; os valores podem usar decimal com vírgula ou ponto. A unidade AMP só aparece como dB quando declarada no formulário. Há limite de seis arquivos por sessão; a remoção descarta os resultados relacionados àquele arquivo. [Contrato e exemplos](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/IMPORT_CSV.md).

Não envie dados industriais confidenciais ao aplicativo público. Arquivos importados são processados localmente na sessão Streamlit; seu conteúdo, notas e perguntas livres não são enviados a provedores externos. A importação é transitória, sem persistência corporativa nem autenticação.

## Dados, modelo e limites

Os recortes disponíveis vêm do [Petrobras WAID](https://github.com/petrobras/waid), CSV sob CC BY 4.0, revisão `f8926d060cac24cdee37563546db85daf06a2859`. A auditoria dos 62 arquivos AMP dos cinco poços examinou 560.460 linhas e encontrou 360 valores ausentes nas duas últimas linhas de ANTILOPE-37 AMP09. No app estão disponíveis as primeiras 240 × 180 amostras de cada poço e as últimas 64 × 180 de ANTILOPE-37 AMP09; isso não equivale ao acervo integral. O README WAID confirma AMP como atenuação acústica em dB. A unidade de DEPTH e graus de azimute não estão confirmados; o eixo horizontal mostra índices.

O modelo CNN v1 é experimental, preservado sem alteração de pesos. Sua reconstrução pode suavizar textura e não demonstrou ganho geral sobre OpenCV. O sinal de divergência não é calibrado como probabilidade de erro e, no experimento TATU-22, a política restritiva selecionou estimativas com MAE maior que o conjunto completo. Esses resultados permanecem visíveis. [Relatório para João Victor](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). Alertas não são diagnósticos geológicos; pareceres precisam de revisão especializada.

## Copilot e orçamento

`COPILOT_PROVIDER=groq` seleciona Groq (`GROQ_API_KEY`, modelo padrão `openai/gpt-oss-20b`); `COPILOT_PROVIDER=gemini` seleciona Gemini (`GEMINI_API_KEY`, modelo padrão `gemini-3.1-flash-lite`). Se a variável não existir, o comportamento permanece Gemini para compatibilidade com a aplicação publicada. Não há fallback entre provedores: indisponibilidade, erro de configuração ou credencial ausente gera síntese local. O exemplo de configuração está em `.env.example`.

Somente indicadores qualitativos estruturados do poço público WAID selecionado, até 12 categorias/motivos de alertas sem localizações e uma intenção fixa são enviados ao provedor. Matrizes, arquivos próprios, notas, perguntas livres e credenciais não são enviados. A comparação, evidências, categorias e ações de revisão permanecem determinadas em Python.

A integração não modifica billing e a disponibilidade de um modelo não comprova o tier da conta. Confirme Free em GroqCloud → Dashboard → Usage/Billing antes de chamadas reais; o operador confirmou esse tier no painel para a rodada documentada em [COPILOT.md](./docs/COPILOT.md). A confirmação precisa ser repetida se o plano da conta mudar. Meta de infraestrutura: R$ 0,00; não habilite faturamento.

O backend é instalado como `geonexo-engine` por revisão fixa, no mesmo processo do Streamlit. Pesos públicos vêm de `LuisFelipeRC/geonexo-models`, são armazenados em cache e executados em CPU; não há servidor de inferência separado. `GEONEXO_MODEL_REPO_ID` e `GEONEXO_MODEL_REVISION` permitem apontar para uma nova revisão compatível depois da avaliação científica. O orçamento é R$ 0,00.

## Executar e verificar

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
python -m pytest -q
python validate_app.py
```

```powershell
docker build -t geonexo-frontend:local .
docker run -d --name geonexo-frontend-local -p 127.0.0.1:8501:8501 geonexo-frontend:local
```

Streamlit Community Cloud: `LuisFelipeRC1/geonexo-frontend`, branch `main`, entrada `app.py`. [Resultados e escopo dos testes](VALIDATION.md). A equipe ainda precisa definir a licença do código antes de distribuição comercial. [Intervenções humanas](PENDENCIAS_USUARIO.md).

## Integração premium/v2 em validação local

A branch `integration/premium-v2` preserva a `main` pública. `GEONEXO_PREMIUM=1` ativa as três telas React; sem a variável, o Streamlit anterior continua disponível. O modelo padrão permanece v1. Para o bundle v2 entregue, configure explicitamente `GEONEXO_MODEL_REPO_ID=LuisFelipeRC/geonexo-models`, `GEONEXO_MODEL_FILENAME=geonexo_unet_v2.pt` e uma revisão imutável do Hub após o upload. O token de escrita restrita já está ativo, mas os pesos v2 não serão publicados antes da confirmação dos direitos de distribuição. Até lá, o Docker local monta os três arquivos em `/models` e usa `GEONEXO_MODEL_PATH=/models/geonexo_unet_v2.pt`. O runtime verifica metadados e carrega pesos com `weights_only=True` no motor.

No premium, TATU-22 AMP00 abre com lacuna simulada em 240 linhas e comparação científica já processada em CPU. ANTILOPE-37 AMP09 carrega a lacuna natural e suas estimativas ao selecionar o arquivo. Imagem completa mostra apenas medição real; não cria reconstrução fictícia. O Copilot exibe o modelo científico e, separadamente, o provedor/modelo textual configurado (Groq no Docker local; Gemini permanece configurável), com síntese local quando a resposta externa não é validada.

A ação **Prévia cilíndrica 3D** na tela de Reconstrução abre um protótipo Plotly com a matriz WAID ativa e o resultado revisado do U-Net v2. As camadas mostram textura acústica, posições reconstruídas/em aberto e `risk_db`, com alertas numerados existentes. O cilindro tem raio normalizado 1, altura visual ajustada e amostras distribuídas apenas para navegação; não representa dimensões, ângulos ou estruturas físicas. A prévia não cria uma quarta tela nem altera pesos, métricas ou inferência.

Em Windows PowerShell, na raiz deste repositório:

```powershell
.\build_docker.ps1
docker run -d --name geonexo-integrated-frontend -p 127.0.0.1:8505:8501 --env-file .env.local --mount "type=bind,source=$((Resolve-Path ..\geonexo-backend\models).Path),target=/models,readonly" -e GEONEXO_PREMIUM=1 -e GEONEXO_MODEL_REPO_ID=LuisFelipeRC/geonexo-models -e GEONEXO_MODEL_REVISION=local-sha256-3f1d8db0c0813059884eebad46c9b626409510b9173e9a350f72767622c21df2 -e GEONEXO_MODEL_FILENAME=geonexo_unet_v2.pt -e GEONEXO_MODEL_PATH=/models/geonexo_unet_v2.pt -e COPILOT_PROVIDER=groq -e GROQ_MODEL=openai/gpt-oss-20b geonexo-frontend-premium:local
```

O script baixa a wheel oficial Linux CPU do PyTorch por HTTPS para `docker_wheels/` (ignorada pelo Git), confere SHA-256, compila o React e monta a imagem. Nenhuma credencial entra na imagem. A `.env.local` precisa permanecer local e conter `GROQ_API_KEY` para esta configuração; `GEMINI_API_KEY` continua disponível para seleção explícita. Se o provedor selecionado estiver indisponível, o Copilot usa a síntese local sem chamar o outro automaticamente. O backend opcional de verificação em `http://127.0.0.1:8005` usa o mesmo bundle local; o frontend funciona sem chamá-lo. [Contrato e validações da integração](docs/FRONTEND_PREMIUM.md).
