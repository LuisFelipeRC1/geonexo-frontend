# Contexto para colaboradores e assistentes de IA — frontend

Atualizado em 2026-12-04. Este documento descreve a implementação atual e aponta para as fontes detalhadas. Leia [AGENTS.md](AGENTS.md) antes de editar e confira o código e os testes quando uma nota histórica divergir do estado atual. O repositório científico parceiro é [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend); não copie algoritmos científicos para cá.

## Produto e estado atual

GeoNexo ajuda a inspecionar imagens acústicas de poços. A interface pública em [geonexo.streamlit.app](https://geonexo.streamlit.app/) tem três telas: **Reconstrução**, **Incerteza** e **Produtividade**. A interface premium React roda dentro do Streamlit; a visualização 3D é um modo da Reconstrução, com 2D como padrão. A primeira análise usa TATU-22 AMP00, 240 linhas e lacunas simuladas. Uma imagem completa mostra somente as medições; ANTILOPE-37 AMP09 permite examinar a lacuna natural conhecida. Revisão, notas e exportações pertencem a este repositório e duram somente a sessão.

O perfil padrão é `GEONEXO_MODEL_PROFILE=v2`. [runtime.py](runtime.py) fixa o U-Net v2 (`geonexo_unet_v2.pt`) na revisão Hugging Face `d6bc009d92e2ecd4c0bc56b7123838268954cfc1`. A inferência PyTorch roda em CPU **no processo Streamlit**, usando o pacote `geonexo-engine` instalado pelo commit exato declarado em [requirements.txt](requirements.txt). O Hugging Face fornece os artefatos e o cache; não executa a inferência. O FastAPI do backend é opcional para uso local e não é chamado pela aplicação pública. `GEONEXO_MODEL_PROFILE=v1` seleciona o V1; `GEONEXO_PREMIUM=0` restaura também a interface clássica. Para outro bundle compatível, o perfil `custom` exige arquivo e revisão explícitos. Não mude o pin do motor ou do modelo sem validar contrato, resultados e rollback.

**Acesso ao motor em 2026-12-04:** `LuisFelipeRC1/geonexo-backend` está privado. Uma instalação limpa do frontend pelo GitHub Actions falhou ao clonar o commit do motor (`could not read Username`); uma publicação nova no Streamlit também precisa de acesso de leitura para instalar essa dependência. Colaboradores e assistentes externos precisam de permissão no backend. A decisão de acesso/visibilidade está em [PENDENCIAS_USUARIO.md](PENDENCIAS_USUARIO.md). Não comite token nem inclua credencial na URL de `requirements.txt`.

## Onde cada responsabilidade vive

| Arquivo | Papel |
|---|---|
| [app.py](app.py), [premium_workspace.py](premium_workspace.py) | Entrada Streamlit, sessão e eventos da interface premium. |
| [mvp_workspace.py](mvp_workspace.py), [runtime.py](runtime.py) | Seleção de intervalo, cache de dados/pesos e chamadas ao motor científico instalado. |
| [premium_bridge.py](premium_bridge.py), [frontend_premium/src/contracts.ts](frontend_premium/src/contracts.ts) | Snapshot serializável e contrato do componente; não recalcular métricas no navegador. |
| [frontend_premium/src/App.tsx](frontend_premium/src/App.tsx), [frontend_premium/src/CylinderView.tsx](frontend_premium/src/CylinderView.tsx) | Três telas React e prévia cilíndrica esquemática. O bundle de produção fica em `frontend_premium/dist/component/`. |
| [copilot.py](copilot.py), [reporting.py](reporting.py), [analysis_record.py](analysis_record.py) | Respostas assistidas, exportações e identidade rastreável da análise. |
| [tests/](tests/) | Contratos e regressões Python; `frontend_premium/src/App.test.tsx` cobre a interface React. |

O backend é a fonte de verdade para ingestão WAID, máscaras, OpenCV/interpolação, U-Net, risco, alertas e métricas. O contrato HTTP opcional está em [docs/API_CONTRACT.md](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/API_CONTRACT.md); o app publicado usa principalmente as funções Python do pacote. Mudanças em campos como `risk_db`, `reconstruction_class`, `high_risk_mask`, `acquisition_suspect_mask` e `recommended_thresholds` exigem coordenação com o backend. Veja o snapshot e a fronteira do Copilot em [docs/FRONTEND_PREMIUM.md](docs/FRONTEND_PREMIUM.md) e [docs/COPILOT.md](docs/COPILOT.md); essas páginas também preservam etapas históricas, então confirme a implementação atual no código.

## Dados, privacidade e interpretação

- Dados de demonstração: Petrobras WAID, cinco poços, licença CC BY 4.0; [docs/DATA.md](docs/DATA.md) registra origem e limites. Não invente ausências: a auditoria encontrou 360 células ausentes nas duas últimas linhas de ANTILOPE-37 AMP09. Lacunas simuladas têm referência guardada; lacunas naturais não têm valor verdadeiro para MAE/RMSE.
- `DEPTH` não tem unidade confirmada; azimute é índice de amostra 0–179, sem ângulos fornecidos. AMP WAID é dB. O cilindro 3D usa raio normalizado e geometria esquemática.
- Medição, estimativa mantida, alto risco e região em aberto são estados diferentes. Cobertura não é precisão; `risk_db` é estimativa de erro absoluto, não probabilidade nem diagnóstico. Alertas são candidatos à revisão humana. Não altere pesos, limiares ou métricas para melhorar a apresentação.
- `COPILOT_PROVIDER` aceita `gemini` ou `groq`; sem valor, o código escolhe Gemini. Para uma análise WAID pública autorizada, a pergunta **sanitizada** e contexto qualitativo limitado podem ser enviados ao provedor configurado. Não insira dados confidenciais na pergunta: sanitização não garante remoção completa. Arquivos importados e dados não autorizados usam síntese local. Falha do provedor também usa síntese local. Números, ações e seleção de alertas vêm do Python; [docs/COPILOT.md](docs/COPILOT.md) especifica o contrato.
- Não comite `.env.local`, tokens, arquivos importados, pesos ou dados industriais. Orçamento: R$ 0,00. Código original sob [MIT](LICENSE); WAID e pesos têm licenças próprias.

## Executar e verificar

Na raiz do frontend, use Python compatível com [requirements.txt](requirements.txt). Primeira carga pode baixar dados WAID e o bundle público para o cache.

```powershell
python -m pip install -r requirements-dev.txt
streamlit run app.py
python -m pytest -q
python -m compileall -q app.py runtime.py premium_workspace.py mvp_workspace.py tests
cd frontend_premium
npm.cmd ci
npm.cmd test
npm.cmd run build
```

O build React recompila o componente usado pelo Streamlit. Para Docker, veja [README.md](README.md); o build local usa uma wheel CPU conferida por SHA. Para testar o fluxo completo no navegador, use `tests/browser_premium_local.py` com o app local disponível. Não considere HTTP 200 da página inicial prova de inferência concluída. A suíte Python, a React, o build e os testes de navegador têm escopos diferentes; registre precisamente o que foi executado.

## Leitura recomendada por tarefa

- **Fluxo e instalação:** [README.md](README.md); **evidências e limitações:** [VALIDATION.md](VALIDATION.md).
- **Contrato com o motor:** [docs/FRONTEND_PREMIUM.md](docs/FRONTEND_PREMIUM.md), [docs/METHOD.md](docs/METHOD.md) e [contrato backend](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/API_CONTRACT.md).
- **Copilot e privacidade:** [docs/COPILOT.md](docs/COPILOT.md); **WAID e atribuição:** [docs/DATA.md](docs/DATA.md).
- **Decisões:** [DECISIONS.md](DECISIONS.md). [STATUS.md](STATUS.md), [PLAN.md](PLAN.md) e [DEMO.md](DEMO.md) incluem registros históricos; não substituem o código nem este resumo para o estado atual.
- **Intervenções realmente humanas:** [PENDENCIAS_USUARIO.md](PENDENCIAS_USUARIO.md). Não feche issues antes de validar os critérios de aceite; faça commits convencionais sem sobrescrever alterações de outras pessoas.
