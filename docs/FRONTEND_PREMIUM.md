# Frontend premium — integração local

> Este documento preserva a sequência da integração e algumas configurações locais da época. Para o estado atual da `main`, leia [AI_CONTEXT.md](../AI_CONTEXT.md) e [README.md](../README.md): o premium é padrão, o V2 público está fixado e a prévia 3D é inline na Reconstrução.

## Status

O React de `frontend_premium/` foi originado da branch `feat/copilot-insights` e integrado ao Streamlit na branch `integration/premium-v2`. O componente premium é o padrão da `main`; `GEONEXO_PREMIUM=0` seleciona o workspace Streamlit clássico. A prévia Vite usa fixtures identificadas, enquanto o Streamlit integrado recebe dados reais do motor.

- Integração local: <http://127.0.0.1:8505> (frontend) e <http://127.0.0.1:8005> (API de verificação).
- A aplicação e o backend anteriores nas portas 8503 e 8003 continuam independentes.
- Custo de infraestrutura: R$ 0,00.

## Arquitetura e arquivos

- `frontend_premium/src/App.tsx`: cabeçalho, navegação interna das três telas, estados sem dados, formulários, fila de revisão e Copilot.
- `frontend_premium/src/styles.css`: estilos extraídos do protótipo aprovado e ajustes responsivos da variante isolada.
- `frontend_premium/src/contracts.ts`: tipos TypeScript para snapshots, campos opcionais do v2, respostas do Copilot e eventos.
- `frontend_premium/src/adapters.ts`: envelope de evento com `event_id`, `analysis_id`, `context_key` e transporte callback/em memória.
- `frontend_premium/src/demoFixture.ts`: única fonte de dados demonstrativos; todos os dados e resultados permanecem rotulados como demonstração.
- `frontend_premium/src/main.tsx` e `index.html`: entrada Vite da prévia no navegador.
- `frontend_premium/src/streamlit.tsx` e `component/index.html`: entrada do componente Streamlit, incluindo `withStreamlitConnection`, eventos e ajuste de altura.
- `frontend_premium/streamlit_component/__init__.py`: wrapper Python isolado que declara o componente servido de `dist/component`.
- `frontend_premium/vite.config.ts` e `vite.component.config.ts`: builds separados para a prévia estática e o bundle do componente.
- `frontend_premium/src/App.test.tsx`: testes de contrato, estados, interação e salvaguardas.
- `frontend_premium/.gitignore`: exclui `node_modules`, `dist`, cache Vite e arquivos tsbuildinfo.

Foi reaproveitado o sistema visual do protótipo Lovable, com React, TypeScript, Vite, Tailwind, Lucide e Radix Select/Dialog. A navegação é local e contém somente Reconstrução, Incerteza e Produtividade. Não foram trazidas dependências de TanStack Start/Router, telemetria Lovable, Supabase ou serviços externos. A fonte Inter é uma preferência local com fallback para Segoe UI/Arial; não há download de fonte.

## Contrato React/Python

O Python continua sendo a fonte de verdade. `AnalysisSnapshot` suporta, entre outros:

- Contexto: `analysis_id`, `well_id`, `source_file`, `interval`, `analysis_mode` e `model`.
- Integridade e referência: `integrity`, `reference_available`, `reference_metrics` e `experimental_metrics`.
- Revisão: `candidates`, `review_policy`, `review_policies`, `limitations` e `deterministic_insights`.
- Imagens de exibição: `images`, com URLs de dados serializáveis para as chaves `original`, `incomplete`, `opencv`, `model`, `raw`, `reviewed`, `uncertainty`, `open` e `deviation`.
- Copilot: `answer`, `summary`, `findings`, `recommended_actions`, `evidence_ids`, `evidence_values`, `focus_region`, `limitations`, `origin`, `fallback_reason` e `diagnostics`.
- Campos v2 opcionais: `risk_db`, `risk_summary`, `reconstruction_class`, `acquisition_suspect_mask`, `high_risk_mask`, `recommended_thresholds` e `model_outputs`.

Os campos científicos novos são opcionais. Não há cálculo de métricas, reconstrução ou interpretação científica no React. Matrizes NumPy não devem ser serializadas indiscriminadamente no componente: o host Python deverá transformar apenas o necessário para exibição, por exemplo em imagens PNG/data URI, e enviar métricas e máscaras validadas separadamente. A camada atual exibe imagens entregues em `images`; se não houver imagem, apresenta um estado vazio, sem inventar substitutos.

`geonexo_premium(...)` recebe `snapshot`, `well_options`, `files_by_well`, `intervals_by_file`, `processing`, `error` e `key`. O snapshot precisa ser JSON-serializável. A ponte usa `setComponentValue` para emitir eventos e `ResizeObserver` para solicitar altura; o host a ativa em `app.py` quando `GEONEXO_PREMIUM=1`, preservando o workspace anterior como fallback.

## Eventos e integração com o host

Os tipos de evento são `select_well`, `select_file`, `select_interval`, `run_analysis`, `change_policy`, `select_region`, `save_note`, `review_region`, `ask_copilot`, `include_copilot_in_report`, `import_csv` e `export_report`.

Cada evento leva identificador único, contexto ativo, tipo, instante e payload. Seleções de poço/arquivo/intervalo e solicitações de nova análise usam `analysis_id: null` para não atribuir uma operação nova à análise anterior. Eventos de revisão e pergunta usam a análise ativa. O host Python deduplica por `event_id`, valida `context_key` e confirma que `analysis_id` ainda corresponde ao snapshot antes de aplicar uma mutação.

## Comportamento e limites

### Reconstrução e incerteza

- A imagem completa mostra somente a imagem medida; não cria reconstruções.
- Métricas MAE/RMSE só aparecem para lacuna simulada com referência verdadeira e métricas recebidas do Python.
- Lacuna natural sem referência não recebe erro observado inventado.
- Políticas e rótulos são lidos de `review_policies`; o React não define limiares científicos.
- Quando disponível, `risk_db` é apresentado como erro absoluto esperado em dB, não como confiança ou probabilidade.
- Matrizes, sobreposições e imagens sincronizadas precisam ser preparadas pelo Python. O navegador não calcula erro ou indicadores.

### Produtividade e Copilot

- Regiões sinalizadas são candidatas à revisão, nunca diagnósticos. O marker no gráfico só é desenhado quando o Python fornece `plot_position_pct`.
- Seleção, observação e estado de revisão são enviados ao host Python, que valida contexto e análise e mantém as alterações na sessão Streamlit; não há persistência durável após encerrar a sessão.
- Insights determinísticos são renderizados assim que chegam no snapshot; evidências numéricas são lidas de `evidence_values`, sem substituir valores por números generativos.
- Respostas só são identificadas por `origin` recebido (`Groq`, `Gemini` ou `Síntese local`). O React não chama provedores nem contém chaves. O host valida perguntas e chama `copilot.answer(...)`, preservando a política de privacidade documentada em [COPILOT.md](./COPILOT.md).
- Os seletores de estados do Copilot são exclusivos da prévia e todos dizem “simulação”. Eles não representam chamadas reais a Groq ou Gemini.
- O transporte atual não fornece atualização intermediária assíncrona de uma mesma execução Python. Assim, o estado “provedor processando” na prévia é simulado; insights determinísticos não devem aguardar a chamada. Para integração simples, renderize o snapshot primeiro e solicite o Copilot como ação separada. Não foram adicionadas threads nem servidores.
- A conversa, as notas e a fila são reiniciadas quando muda o contexto da análise.

### Importação e exportação

A interface restringe a escolha visual a CSV compatível. O host trata `import_csv` com o `file_uploader` e o contrato de validação existentes; o evento não transporta bytes do arquivo. `export_report` e `include_copilot_in_report` encaminham a solicitação ao diálogo existente; o React não gera PDF, CSV científico nem relatório. O host usa os exportadores de `analysis_record.py` e `mvp_workspace.report_dialog()`.

Não há suporte anunciado ou implementado aqui para LAS, PNG, TIFF ou formatos diferentes do CSV científico atual. Nenhuma informação é persistida em `localStorage`.

## Preview, comandos e validação

Na pasta `frontend_premium/`:

```powershell
npm.cmd ci
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
npm.cmd run dev
```

`npm run build` gera o preview estático em `dist/` e o componente em `dist/component/`; o bundle de produção não requer servidor Node. O servidor Vite é apenas para desenvolvimento e usa a porta 8504. Não interromper nem reutilizar as portas 8503/8003.

Validações executadas:

- `npm.cmd ci`: instalação reproduzível pelo lockfile; auditoria do npm sem vulnerabilidades.
- `npm.cmd run typecheck`: aprovado.
- `npm.cmd test`: 15 testes aprovados.
- `npm.cmd run build`: builds de preview e componente Streamlit aprovados.
- `python -m pytest -q`: suíte Python atual, 85 testes aprovados após a integração premium/v2.
- Navegação nas três telas, seleção de poço/região, preservação/limpeza de contexto, estados vazio/carregamento/erro, imagem recebida, métricas condicionadas a referência, política dinâmica, campos opcionais v2, resposta de provedor/fallback e envelopes de eventos foram cobertos por testes.
- Bundle compilado verificado: nenhuma chave Gemini ou token correspondente encontrada.
- Verificação manual no navegador: prévia HTTP 200, console sem erros, nenhuma requisição externa observada e sem overflow horizontal na emulação responsiva.
- Capturas foram registradas em resolução desktop. O clone original tinha URLs de imagem inexistentes (404); as capturas preservam esses estados em vez de fabricar dados visuais.

## Capturas

| Tela | Original Lovable | Variante isolada |
|---|---|---|
| Reconstrução | ![Reconstrução original](./screenshots/frontend-premium/original-reconstruction.png) | ![Reconstrução na prévia](./screenshots/frontend-premium/preview-reconstruction.png) |
| Incerteza | ![Incerteza original](./screenshots/frontend-premium/original-uncertainty.png) | ![Incerteza na prévia](./screenshots/frontend-premium/preview-uncertainty.png) |
| Produtividade | ![Produtividade original](./screenshots/frontend-premium/original-productivity.png) | ![Produtividade na prévia](./screenshots/frontend-premium/preview-productivity.png) |

## Handoff original do protótipo (referência histórica; concluído nesta branch)

A lista abaixo registra os requisitos recebidos para a integração; não representa trabalho pendente. O estado e as validações da implementação estão descritos na seção "Integração científica local" ao final deste documento.

1. **Transportar resultados v2.** Em `mvp_workspace.py`, estender a montagem em `_current(ctx)` e, conforme o contrato científico final, a origem dos resultados em `_run_analysis(ctx)`. Complementar o snapshot serializável produzido por `analysis_record.create_snapshot(...)` sem substituir o snapshot científico usado pelos exportadores. Incluir campos v2 opcionais e `analysis_id` estável; converter matrizes/imagens antes de chamar o componente.
2. **Conectar ao Streamlit.** Usar o wrapper `frontend_premium/streamlit_component/__init__.py::geonexo_premium` a partir do ponto de integração em `mvp_workspace.run()` após `toolbar()` e `_current(ctx)`. Passar listas de poços/arquivos/intervalos, snapshot seguro e estados `processing`/`error`. A entrada `app.py` chama atualmente `mvp_workspace.run()` e pode permanecer como ponto de ativação/rollback.
3. **Integrar gráficos reais.** Em `_figure(...)` e nas telas `reconstruction(...)`, `uncertainty(...)` e `productivity(...)`, preparar as imagens/overlays correspondentes para `snapshot.images`. Enviar profundidade, escalas, máscara de regiões em aberto e posição dos marcadores calculadas no Python. Não recalcular MAE/RMSE ou métricas no navegador.
4. **Integrar revisão.** Tratar `select_region`, `save_note` e `review_region` em `mvp_workspace.run()` usando `ctx['key']`, `snapshot['analysis_id']` e `mvp_notes`. Mapear os estados do componente (`approved`, `open`, `pending`) para o vocabulário de revisão existente; validar região e contexto antes de escrever. Retornar o snapshot atualizado ao componente.
5. **Conectar o Copilot configurado.** Para `ask_copilot`, usar `payload.question` e `payload.selected_region_id` para invocar `copilot.answer(snapshot, question, selected_id)` no Python e devolver a resposta completa em `snapshot.copilot`. Preservar allowlist e política de dados; nunca mover chave ou chamada para o navegador. Use `deterministic_insights` já calculados antes de qualquer pedido generativo e mantenha `origin` (`Groq`, `Gemini` ou `Síntese local`) e diagnósticos seguros. O evento `include_copilot_in_report` fornece resposta, resumo e origem.
6. **Conectar importação e exportação.** Para `import_csv`, abrir/reutilizar `mvp_workspace.import_panel()` e a validação CSV existente; o evento do componente sozinho não contém bytes do arquivo. Para relatório, reutilizar `report_dialog(...)`, `metadata_json`, `candidates_csv`, `matrix_csv` e `matrix_npz` em `analysis_record.py`; ligar `export_report` e `include_copilot_in_report` aos estados/ações existentes.
7. **Ativar o frontend.** Implementar despacho e deduplicação de eventos no host Streamlit e introduzir o componente como opção no fluxo de `mvp_workspace.run()`. Manter React como apresentação e Python como fonte da verdade; não alterar `runtime.py`, motor, pin do backend ou configuração de pesos para ativá-lo.
8. **Rollback.** Preservar o fluxo atual de tabs em `mvp_workspace.run()` como caminho de fallback e tornar a seleção do componente reversível no próprio ponto de integração. Se o bundle ou o contrato falhar, voltar ao fluxo existente sem remover o wrapper ou os artefatos do preview.

Os oito itens acima descrevem o handoff recebido. A implementação e os testes de navegador da integração estão registrados na seção seguinte; a prévia em 8504 permanece separada do app integrado em 8505.

## Integração científica local — 2026-12-02

Na branch `integration/premium-v2`, `GEONEXO_PREMIUM=1` ativa o host `premium_workspace.py`; sem essa variável, `app.py` mantém o workspace Streamlit anterior. O componente compilado usa `premium_bridge.py` para receber imagens PNG do intervalo real, métricas do motor, máscaras e candidatos à revisão. O bundle de produção não importa `demoFixture.ts`; a prévia Vite continua separada e rotulada como simulação.

O motor está fixado no commit backend `b7ab4596d19d48ca76611b3e4e957b0f1f951620`. `runtime.py` exige explicitamente repositório, revisão, nome dos pesos e metadados compatíveis; a identidade dos caches de análise inclui a revisão resolvida e o arquivo dos pesos. `GEONEXO_MODEL_PATH` permite montar localmente o bundle entregue enquanto o upload Hugging Face permanece bloqueado por HTTP 401. O padrão segue v1; `GEONEXO_MODEL_FILENAME=geonexo_unet_v2.pt` seleciona v2. Os presets vêm do JSON do bundle, sem valores inventados no React.

O snapshot Python usado por relatórios e Copilot transporta `risk_db`, `reconstruction_class`, `high_risk_mask`, `acquisition_suspect_mask`, `recommended_thresholds` e métricas da interpolação. O componente recebe uma versão serializável desse mesmo snapshot; ele não calcula inferência ou erro. MAE/RMSE aparecem apenas em experimento com referência. Arquivo próprio aciona a proteção de privacidade já existente no Copilot e usa síntese local. Eventos do React têm IDs únicos, são deduplicados pelo host e operações sobre análise existente exigem `analysis_id` e contexto compatíveis. Notas e estado de revisão ficam na sessão Python; exportações existentes geram PDF, CSV, JSON, NPZ e PNG do intervalo ativo.

Na visualização integrada, as janelas disponíveis são de 32, 64 ou até 240 linhas, limitadas ao tamanho real do arquivo. O premium abre em TATU-22 AMP00 com lacuna simulada de 240 linhas e executa a análise em CPU. AMP09 carrega a lacuna natural e sua reconstrução ao ser selecionado; para CSV próprio, a ação de reconstruir permanece explícita. As imagens mantêm a proporção da matriz acústica; cada painel com imagem pode ser ampliado e fechado sem deformação. Em intervalos completos, somente a imagem medida é exibida: os outros painéis explicam que não houve reconstrução nem inferência. Os rótulos horizontais são índices de amostra 0–179, pois o WAID não informa ângulos em graus.

O Docker local usa wheel Linux CPU oficial do PyTorch 2.15.0+cpu, obtida por HTTPS no host e verificada por SHA-256 (`0955c7e3446326293f48af18fad67872fa31dee5a36a87690eb9e5be8b465be3`). `build_docker.ps1` baixa a wheel quando ausente, executa o build React e constrói a imagem. O arquivo fica ignorado pelo Git. Essa etapa é necessária porque o download TLS da wheel falhou dentro do container nesta máquina; nenhuma verificação TLS foi desativada. O bundle React estático entra na imagem, sem servidor Node em produção.

Validação integrada após a revisão visual: backend 49 testes aprovados e 1 ignorado; frontend Python 88 aprovados, React 19 aprovados, typecheck e ambos os builds aprovados. O teste Edge contra `8505` percorreu as três telas, zoom com retorno, imagem completa sem reconstrução, lacuna natural com reconstrução, simulação com referência, revisão, relatório, políticas e uma resposta real do Groq; não registrou erros graves no console. O Copilot identifica separadamente o motor científico em CPU, o provedor/modelo da IA textual e os indicadores locais que não passaram por IA generativa. Arquivos próprios continuam restritos à síntese local. Os marcadores recebem a geometria do PNG gerado em Python, inclusive em 240 linhas. Os indicadores vieram do bundle local v2, e o teste da ponte confirmou `risk_db`, classes, máscaras, presets e ausência de métricas indevidas para lacuna natural. O repositório `geonexo-image-observation` foi consultado apenas como referência visual: seus dados e resultados são demonstrativos e não foram usados como evidência científica. O protocolo amplo BOTOROSA-47 de 506.924 pixels consta somente no artefato do JV; não foi reproduzido nesta máquina. O bundle v2 ainda não está no Hugging Face: o container usa a revisão local content-addressed `local-sha256-3f1d8db0c0813059884eebad46c9b626409510b9173e9a350f72767622c21df2`. A publicação pública e o merge na `main` aguardam aprovação; a credencial Hugging Face de escrita continua pendente.

Configuração local atual para a validação do operador: `COPILOT_PROVIDER=gemini`, modelo `gemini-3.1-flash-lite`. Uma requisição real neutra e o fluxo completo do Copilot no navegador responderam com Gemini; a síntese local continua disponível. As referências a Groq no parágrafo anterior documentam a rodada anterior, já substituída no container `8505`. Os dois containers v2 mantêm o bundle em montagem somente leitura. Antes do upload dos pesos v2, os direitos de distribuição dos artefatos deverão ser confirmados expressamente com o operador. Posteriormente, a equipe autorizou a publicação dos pesos; o código deste repositório passou a usar a licença [MIT](../LICENSE).

Após a escolha do operador, o Docker integrado em `8505` voltou a selecionar `COPILOT_PROVIDER=groq` e `GROQ_MODEL=openai/gpt-oss-20b`. Uma requisição real neutra ao Groq respondeu com esse modelo. A validação Gemini acima permanece como evidência da alternativa configurável, não como estado atual. A síntese local continua como fallback sem troca automática de provedor.

### Prévia cilíndrica 3D, isolada e reversível

`cylinder_preview.py` apenas mapeia o snapshot científico ativo a coordenadas de apresentação: raio unitário, posição circular derivada do **índice de amostra** (não de um ângulo físico) e altura baseada no índice da linha. A proporção visual `1:1:1,8` também é esquemática. A superfície acústica copia os valores medidos da entrada, inclui somente estimativas aceitas da reconstrução revisada e deixa abstinências sem textura. As camadas adicionais usam diretamente `estimated_mask`, `abstained_mask` e `risk_db` do motor; os marcadores numerados usam os candidatos existentes. Não há nova inferência, georreferenciamento, dimensão de poço ou interpretação geológica. Plotly já era dependência do frontend.

A prévia aparece como diálogo acionado **dentro da tela Reconstrução** somente para snapshot WAID público com v2 já executado. Não há quarta tela nem seletor 2D/3D permanente. O diálogo permite girar, aproximar, escolher textura/reconstruções/risco e mostrar ou ocultar alertas. A remoção do commit da prévia restaura a interface anterior sem migração de dados. `tests/test_cylinder_preview.py` confere coordenadas, preservação dos valores, costura, máscaras, risco e rejeição de formas incompatíveis; `tests/browser_cylinder_local.py` percorre o diálogo real.
## Estado de entrega local — 2026-12-03

O bundle público v2 está fixado em `LuisFelipeRC/geonexo-models` na revisão `d6bc009d92e2ecd4c0bc56b7123838268954cfc1`. O Docker integrado baixa os pesos anonimamente, mantém cache e executa em CPU sem volume de artefatos. A interface premium continua com três telas e prévia cilíndrica 3D em diálogo; a aplicação pública não foi alterada nesta rodada. A `main` contém a implementação dos PRs #27/#16 incorporada pelo operador, e a consolidação está nas branches de release, sem merge de volta.

O commit de otimização da ponte evita renderizar duas vezes o mesmo PNG bruto e não codifica um PNG totalmente vazio quando a máscara de regiões em aberto não tem pixels. O build Docker inclui o componente React compilado e exclui fontes, testes e capturas do contexto de runtime. O contrato de imagens e os resultados científicos seguem os mesmos. Testes locais finais e a falha transitória de conexão Groq com fallback identificado estão em `VALIDATION.md`.
## Estado público — 2026-12-03

Após autorização do operador e os PRs #28/#29, as três telas premium e o U-Net v2 estão ativos em `geonexo.streamlit.app`. Reconstrução abre em Visão 2D; o controle Visão 3D abre o diálogo Plotly da mesma análise com camadas de textura, reconstrução e risco, alertas numerados, comando de restaurar visão e exportação PNG pela barra do gráfico. O perfil `GEONEXO_MODEL_PROFILE=v2` fixa pesos e revisão HF; `v1` retorna ao modelo anterior, e `GEONEXO_PREMIUM=0` retorna também à interface clássica. A revisão pública observada e o teste de PDF/Copilot estão em `VALIDATION.md`.

### Visualização 3D integrada à Reconstrução — 2026-12-03

O seletor 2D/3D agora substitui as quatro imagens 2D por um painel 3D de largura total na mesma tela. Não abre modal nem cria uma quarta tela. O painel oferece camadas de textura, reconstrução e incerteza; alertas numerados opcionais; controles acessíveis por teclado para girar, aproximar, afastar, restaurar e exportar PNG; e retorno explícito ao 2D. O Python continua gerando a figura com as matrizes e máscaras da análise ativa. O módulo Plotly GL3D é carregado sob demanda somente após selecionar 3D; a geometria continua esquemática e sem interpretação física.
