# GeoNexo

Inspeção assistida de imagens acústicas de poços com reconstrução em CPU, indicação de estimativas em aberto e revisão humana. [Aplicação pública](https://geonexo.streamlit.app/) · [Contexto para colaboradores e IA](AI_CONTEXT.md) · [Motor científico](https://github.com/LuisFelipeRC1/geonexo-backend) · [Validação](VALIDATION.md) · [Decisões](DECISIONS.md).

## Fluxo atual

1. **Reconstrução:** selecione poço, arquivo, tipo de análise e intervalo. A interface premium abre TATU-22/AMP00 com 240 linhas, lacuna simulada em blocos de 18% e semente 7; a análise é executada em CPU para mostrar referência verdadeira, entrada incompleta, OpenCV e U-Net v2. Imagem completa mostra um único gráfico, sem reconstrução. ANTILOPE-37/AMP09 contém uma lacuna natural conhecida nas duas últimas linhas. A prévia 3D esquemática fica nesta tela, com 2D como padrão.
2. **Incerteza:** compare previsão bruta, resultado após revisão, sinal de divergência e erro observado quando existe referência. Escolha maior cobertura, mais revisão ou limiar manual. Cobertura não é precisão. Em zero de cobertura, MAE/RMSE são não aplicáveis. Em lacunas naturais, não há referência verdadeira para calcular erro.
3. **Produtividade:** localize regiões candidatas, registre observação e decisão, consulte a síntese local ou faça perguntas ao provedor Copilot selecionado quando a fonte pública WAID for autorizada. Prepare o PDF, CSV, NPZ, PNG e metadados JSON pelo botão **Relatório**. Todos os artefatos usam o intervalo e parâmetros selecionados.

Controles de intervalo, máscara, fração e semente ficam no painel avançado. Contraste altera somente a apresentação, sem mudar a análise. Zoom por arraste e retorno pela barra do gráfico estão disponíveis. Notas, importações e resultados ficam apenas na sessão; exporte antes de encerrar.

## Importação de CSV

**Importar poço** adiciona um ou mais arquivos autorizados ao seletor da sessão. Use CSV UTF-8, delimitador `;`, cabeçalho `DEPTH;IMG_AMP[0];...;IMG_AMP[179]`, profundidade crescente, 8 a 5.000 linhas e até 12 MiB por arquivo. Célula vazia e código de ausência declarado (padrão `-9999`) são lacunas. Ponto e vírgula separa colunas; os valores podem usar decimal com vírgula ou ponto. A unidade AMP só aparece como dB quando declarada no formulário. Há limite de seis arquivos por sessão; a remoção descarta os resultados relacionados àquele arquivo. [Contrato e exemplos](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/IMPORT_CSV.md).

Não envie dados industriais confidenciais ao aplicativo público nem às perguntas do Copilot. Arquivos importados são processados na sessão Streamlit; seu conteúdo e notas não são enviados aos provedores generativos. Nessas análises, o Copilot usa síntese local. Em análises WAID públicas autorizadas, a pergunta sanitizada pode ser enviada ao provedor selecionado; a sanitização não garante remoção de todo dado sensível. A importação é transitória, sem persistência corporativa nem autenticação.

## Dados, modelo e limites

Os recortes disponíveis vêm do [Petrobras WAID](https://github.com/petrobras/waid), CSV sob CC BY 4.0, revisão `f8926d060cac24cdee37563546db85daf06a2859`. A auditoria dos 62 arquivos AMP dos cinco poços examinou 560.460 linhas e encontrou 360 valores ausentes nas duas últimas linhas de ANTILOPE-37 AMP09. No app estão disponíveis as primeiras 240 × 180 amostras de cada poço e as últimas 64 × 180 de ANTILOPE-37 AMP09; isso não equivale ao acervo integral. O README WAID confirma AMP como atenuação acústica em dB. A unidade de DEPTH e graus de azimute não estão confirmados; o eixo horizontal mostra índices.

O U-Net v2 é o modelo ativo; o CNN v1 permanece como alternativa de rollback. O v1 pode suavizar textura e não demonstrou ganho geral sobre OpenCV. Seu sinal de divergência não é calibrado como probabilidade de erro e, no experimento TATU-22, a política restritiva selecionou estimativas com MAE maior que o conjunto completo. No v2, `risk_db` é uma estimativa de erro absoluto, também não uma probabilidade. Os resultados e limites permanecem documentados em [VALIDATION.md](VALIDATION.md) e no [relatório para João Victor](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). Alertas não são diagnósticos geológicos; pareceres precisam de revisão especializada.

## Copilot e orçamento

`COPILOT_PROVIDER=groq` seleciona Groq (`GROQ_API_KEY`, modelo padrão `openai/gpt-oss-20b`); `COPILOT_PROVIDER=gemini` seleciona Gemini (`GEMINI_API_KEY`, modelo padrão `gemini-3.1-flash-lite`). Se a variável não existir, o comportamento permanece Gemini para compatibilidade com a aplicação publicada. Não há fallback entre provedores: indisponibilidade, erro de configuração ou credencial ausente gera síntese local. O exemplo de configuração está em `.env.example`.

Para WAID público autorizado, o provedor recebe indicadores qualitativos estruturados, até 12 categorias/motivos de alertas sem localizações, uma orientação de intenção e a pergunta sanitizada. Matrizes, arquivos próprios, notas e credenciais não são enviados. A comparação, evidências, categorias e ações de revisão permanecem determinadas em Python. O contrato detalhado está em [docs/COPILOT.md](docs/COPILOT.md).

A integração não modifica billing e a disponibilidade de um modelo não comprova o tier da conta. Confirme Free em GroqCloud → Dashboard → Usage/Billing antes de chamadas reais; o operador confirmou esse tier no painel para a rodada documentada em [COPILOT.md](./docs/COPILOT.md). A confirmação precisa ser repetida se o plano da conta mudar. Meta de infraestrutura: R$ 0,00; não habilite faturamento.

O backend é instalado como `geonexo-engine` por revisão fixa, no mesmo processo do Streamlit. Pesos públicos vêm de `LuisFelipeRC/geonexo-models`, são armazenados em cache e executados em CPU; não há servidor de inferência separado. No perfil padrão `v2`, a revisão é fixada em [runtime.py](runtime.py); o perfil `custom` permite indicar outra revisão compatível após avaliação científica. O orçamento é R$ 0,00.

## Executar e verificar

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

Para executar a suíte local, instale também as dependências de desenvolvimento (PDF e pytest):

Em instalação limpa, o commit `geonexo-engine` apontado em `requirements.txt` exige acesso de leitura ao repositório backend, privado em 2026-12-04. O CI do frontend falhou sem essa permissão; veja [PENDENCIAS_USUARIO.md](PENDENCIAS_USUARIO.md). Não coloque credenciais no arquivo de dependências.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python validate_app.py
```

```powershell
docker build -t geonexo-frontend:local .
docker run -d --name geonexo-frontend-local -p 127.0.0.1:8501:8501 geonexo-frontend:local
```

Streamlit Community Cloud: `LuisFelipeRC1/geonexo-frontend`, branch `main`, entrada `app.py`. [Resultados e escopo dos testes](VALIDATION.md). O código e a documentação originais deste repositório estão sob a [licença MIT](LICENSE). Dados WAID, pesos de modelos e dependências de terceiros mantêm suas próprias licenças; veja [fontes e atribuições](docs/DATA.md). [Intervenções humanas](PENDENCIAS_USUARIO.md).

## Integração premium/v2

O código das três telas React já está na `main`. A ativação autorizada seleciona a interface premium e o U-Net v2 por padrão; o runtime fixa a revisão imutável `d6bc009d92e2ecd4c0bc56b7123838268954cfc1` de `LuisFelipeRC/geonexo-models`, baixa os pesos públicos, mantém cache e executa em CPU. O perfil padrão `GEONEXO_MODEL_PROFILE=v2` ignora configurações antigas de arquivo/revisão v1 no Streamlit. Para rollback, configure `GEONEXO_MODEL_PROFILE=v1`; acrescente `GEONEXO_PREMIUM=0` se também desejar a interface clássica. O perfil `custom` permite uma futura revisão compatível com arquivo e SHA explícitos. Não use `GEONEXO_MODEL_PATH` na nuvem.

No premium, TATU-22 AMP00 abre com lacuna simulada em 240 linhas e comparação científica já processada em CPU. ANTILOPE-37 AMP09 carrega a lacuna natural e suas estimativas ao selecionar o arquivo. Imagem completa mostra apenas medição real; não cria reconstrução fictícia. O Copilot exibe o modelo científico e, separadamente, o provedor/modelo textual configurado (Groq no Docker local; Gemini permanece configurável), com síntese local quando a resposta externa não é validada.

Na tela Reconstrução, **Visão 2D** é o padrão e **Visão 3D** substitui a comparação 2D no mesmo painel, sem abrir diálogo. As camadas mostram textura acústica, posições reconstruídas/em aberto e `risk_db`, com alertas numerados existentes. Há controles de rotação, zoom, restauração e exportação acessíveis por teclado, além do retorno à visão 2D. O cilindro tem raio normalizado 1, altura visual ajustada e amostras distribuídas apenas para navegação; não representa dimensões, ângulos ou estruturas físicas. A prévia não cria uma quarta tela nem altera pesos, métricas ou inferência.

Em Windows PowerShell, na raiz deste repositório:

```powershell
.\build_docker.ps1
docker run -d --name geonexo-integrated-frontend -p 127.0.0.1:8505:8501 --env-file .env.local -e GEONEXO_PREMIUM=1 -e GEONEXO_MODEL_REPO_ID=LuisFelipeRC/geonexo-models -e GEONEXO_MODEL_REVISION=d6bc009d92e2ecd4c0bc56b7123838268954cfc1 -e GEONEXO_MODEL_FILENAME=geonexo_unet_v2.pt -e COPILOT_PROVIDER=groq -e GROQ_MODEL=openai/gpt-oss-20b geonexo-frontend-premium:local
```

O script baixa a wheel oficial Linux CPU do PyTorch por HTTPS para `docker_wheels/` (ignorada pelo Git), confere SHA-256, compila o React e monta a imagem. Nenhuma credencial do Hugging Face é necessária para baixar o bundle público. A `.env.local` precisa permanecer local e conter `GROQ_API_KEY` para esta configuração; `GEMINI_API_KEY` continua disponível para seleção explícita. Se o provedor selecionado estiver indisponível, o Copilot usa a síntese local sem chamar o outro automaticamente. O backend opcional de verificação em `http://127.0.0.1:8005` baixa a mesma revisão pública; o frontend funciona sem chamá-lo. [Contrato e validações da integração](docs/FRONTEND_PREMIUM.md).
