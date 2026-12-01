<div align="center">

# 🌍 GeoNexo

### Reconstruir o invisível. Evidenciar a incerteza. Guiar a decisão.

**Inteligência artificial para leitura assistida de imagens acústicas de poços do pré-sal.**

**Hack IA++ · Desafio 07 · Equipe Ctrl + IA**

> **Nem toda lacuna pode ser preenchida. Toda incerteza pode ser mostrada.**

[Projeto](#-o-projeto) · [MVP](#-escopo-do-mvp) · [Arquitetura](#-arquitetura) · [Roadmap](#-roadmap-e-issues) · [Equipe](#-equipe)

</div>

---

## 🎯 O projeto

Imagens acústicas de paredes de poços podem apresentar lacunas e regiões de difícil interpretação. A análise manual de perfis extensos exige que geólogos e petrofísicos distingam falhas de aquisição, dados estimados e possíveis feições geológicas.

A **GeoNexo** é uma proposta de visualizador interativo com IA para **estimar lacunas, comunicar a incerteza e priorizar trechos atípicos para revisão humana**. A ferramenta **não produz diagnósticos geológicos automáticos**.

### Nossa proposta de valor

| Reconstruir | Evidenciar a incerteza | Priorizar a revisão |
|---|---|---|
| Estimar dados ausentes sem alterar os dados originalmente medidos | Diferenciar dado medido, estimado e não recuperável; permitir abstenção | Destacar intervalos atípicos e navegar até eles sem confundir alerta com diagnóstico |

**Usuários principais:** geólogos e petrofísicos. **Potenciais compradores a validar:** operadoras, prestadores de serviços e consultorias do setor de óleo e gás.

## 🚀 Estado do projeto

> **MVP integrado para a grande final do Hack IA++.** O app Streamlit importa o pacote científico versionado do [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend), executando ingestão, baseline, IA, métricas, incerteza e alertas no mesmo processo em CPU. Não requer API FastAPI hospedada separadamente.

### Execução local

Na raiz deste repositório:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

O app baixa as amostras WAID de uma revisão fixada e os pesos/metadata/métricas do Model Repo público `LuisFelipeRC/geonexo-models`. O `huggingface_hub` mantém arquivos em cache; o Streamlit mantém catálogo/modelo em cache de recursos. A revisão `main` é verificada a cada 30 minutos e a barra lateral tem um botão para verificar uma atualização na hora. Para um modelo privado, configure `HF_TOKEN` em Streamlit Secrets.

No Community Cloud, `.streamlit/config.toml` desativa o file watcher, que não é necessário entre deploys e pode falhar ao inspecionar `torch.classes`. `pyarrow<25` acompanha o ajuste aplicado pelo Cloud para evitar a versão com falha conhecida em Python 3.14.

O bundle atual está publicado em `LuisFelipeRC/geonexo-models`. A entrada padrão é a Demonstração guiada, com lacuna artificial, duas políticas de revisão e original revelável. Veja o [roteiro e medidas de desempenho](DEMO.md).

### Comparar e voltar ao recorte completo

A demonstração abre em **Maior cobertura**. Os quatro painéis mostram original revelável, entrada incompleta, previsão bruta e resultado após revisão, com zoom sincronizado e escala comum. Use **Restaurar zoom dos quatro gráficos** para voltar; cada gráfico individual também tem **Restaurar imagem completa**.

As métricas mostram erro junto com cobertura e comparam CNN/OpenCV nos mesmos pixels. Histograma, curva de cobertura e mapas extras são abertos sob demanda. Zero cobertura significa métrica não aplicável. Alertas podem ser localizados na imagem original com contorno e contexto.

O app baixa apenas o poço escolhido. Exploração, alertas e imagens sem lacunas não carregam os pesos. Veja [validação técnica e visual](VALIDATION.md), [decisões](DECISIONS.md) e [roteiro para a banca](DEMO.md). TATU-22 é treinamento do modelo v1; o caso não demonstra generalização ou superioridade.

O foco é uma experiência **funcional, interativa, publicada e acessível sem login**, na qual jurados possam experimentar o sistema.

## 🧪 Escopo do MVP

1. **Carregamento e visualização:** exemplos de poços e imagens acústicas reais, exibidas por profundidade × azimute; upload opcional.
2. **Reconstrução assistida por IA:** geração/seleção de máscaras de lacunas, inferência de modelo treinado e baseline tradicional; preservar dados medidos.
3. **Incerteza e abstenção:** mapa de incerteza do modelo, limiar ajustável e áreas declaradas sem informação suficiente.
4. **Anomalias:** sinalização de regiões atípicas e fila de intervalos clicáveis para revisão especializada.
5. **GeoNexo Lab:** ocultar trechos conhecidos, reconstruí-los e comparar estimativa com a referência real.
6. **Validação:** MAE/RMSE/SSIM nas áreas ocultadas, comparação com baseline, inspeção de falhas e documentação das limitações.
7. **Deploy:** endereço público testado em navegação anônima, com casos de demonstração preparados.

**Fora do MVP:** interpretação geológica conclusiva, laudos automáticos, integração com outros sensores, autenticação, cobrança e sistema corporativo completo.

## 🗃️ Dados e referências

Fonte de dados: [Petrobras — WAID (Wellbore Acoustic Image Database)](https://github.com/petrobras/waid), baixada diretamente de uma revisão fixada pelo runtime científico do backend. Veja [atribuição/licença e revisão](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/DATA.md), [resultados experimentais](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/VALIDATION.md) e [Model Card](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/MODEL_CARD.md).

Referência de visualização: [ImageLogViewer](https://github.com/Rodrigo-P/ImageLogViewer).

Antes de incorporar dados, pesos ou código de terceiros, confirmar estrutura, licença, atribuição, formato e possibilidade de redistribuição. Não colocar arquivos pesados no Git sem necessidade; preferir scripts de obtenção e amostras autorizadas.

**Regras de integridade dos dados:**
- Preservar os pixels/amostras originalmente medidos.
- Separar lacunas naturais das máscaras artificiais usadas nos testes.
- Registrar procedência, pré-processamento e versões.
- Evitar vazamento entre treino, validação e teste; quando possível, separar por poço.
- Não apresentar simulações, métricas fictícias ou scores arbitrários como resultados de modelos reais.

## 🏗️ Arquitetura

Interface: **Python + Streamlit + Plotly**. Runtime científico único: **NumPy + OpenCV + PyTorch CPU**, importado como pacote do repositório backend. O FastAPI permanece disponível para integração local, mas não é necessário ao app publicado. Treinamento ocorre fora do runtime e os artefatos são versionados no Hugging Face.

```text
Dados acústicos (WAID)
          │
          ▼
Leitura → limpeza → matriz profundidade × azimute → máscara de lacunas
                                                       │
                                                       ▼
                                      baseline + modelo de IA
                                                       │
                             ┌─────────────────────────┼───────────────────┐
                             ▼                         ▼                   ▼
                        reconstrução               incerteza          anomalias
                             └─────────────────────────┼───────────────────┘
                                                       ▼
                                      GeoNexo (visualizador interativo)
                                                       │
                                                       ▼
                                          revisão por especialista
```

**Arquitetura em dois repositórios:** processamento científico fica em [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend); o Streamlit importa esse pacote e reúne UI + execução CPU no app publicado.

## 🧰 Organização atual

```text
geonexo-frontend/
├── app.py                 # UI Streamlit + chamada do runtime científico
├── geonexo_frontend.py    # configuração do Model Hub e ingestão/cache WAID
├── tests/                 # testes de configuração e cache de catálogo
├── docs/                  # método, dados e demonstração
└── requirements.txt       # runtime CPU e pacote científico do backend
```

> O processamento de dados, inferência e métricas são implementados apenas no [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend), instalado como dependência Git com versão fixada. O frontend não replica esses algoritmos.

## ✅ Critérios de aceite da grande final

- [ ] Link público acessível sem login, testado fora do ambiente de desenvolvimento (bundle pronto; aguarda clique Deploy e validação pública; veja `PENDENCIAS_USUARIO.md`).
- [x] Exemplo real WAID e navegação por intervalo no runtime Python.
- [x] Reconstrução executada por modelo treinado, preservação de pixels medidos verificada localmente.
- [x] Comparação visual de original, reconstrução e incerteza.
- [x] Regiões atípicas apresentadas como **alertas para revisão**, sem diagnósticos.
- [x] GeoNexo Lab envia máscaras ao runtime compartilhado e apresenta métricas calculadas pelo backend.
- [x] UI apresenta score de incerteza e abstenção do backend; a incerteza ainda não é calibrada.
- [x] Dados, métricas, limitações, licença e origem documentados nos dois repositórios.

## 🗺️ Roadmap e issues

A execução é organizada em prioridades:

- **P0 — essenciais:** dados, visualização, IA real, incerteza, anomalias, interface interativa e deploy.
- **P1 — diferenciais competitivos:** laboratório de validação, métricas, explicações metodológicas e UX avançada.
- **P2 — opcionais:** exportação e melhorias secundárias.

Acompanhe as tarefas em **[Issues](https://github.com/LuisFelipeRC1/geonexo-frontend/issues)**. Cada issue inclui critérios de aceite verificáveis para implementação pelo Codex.

## 👥 Equipe — Ctrl + IA

| Integrante | Foco |
|---|---|
| Luis Felipe Ramalho | Dados e validação |
| Vinicius Jesus | IA e reconstrução |
| João Victor | IA e reconstrução, incerteza e anomalias |
| João Pedro | Produto e negócios |

As issues são tarefas técnicas; responsáveis no GitHub poderão ser atribuídos quando seus nomes de usuário forem confirmados.

## ⚖️ Limitações e responsabilidade

GeoNexo é um **protótipo de pesquisa e demonstração**, não uma ferramenta certificada para decisões operacionais. Reconstruções são estimativas, mapas de incerteza dependem de calibração e detecção de anomalias não equivale à identificação segura de estruturas geológicas. Qualquer uso real deve passar por validação adicional e revisão de especialistas.

## 📜 Licenciamento

**Licença do código deste repositório: a definir pela equipe.** Licenças de datasets, modelos e dependências externos devem ser respeitadas separadamente; nenhuma licença de terceiros é automaticamente transferida ao código GeoNexo.

---

<div align="center">

**GeoNexo · Equipe Ctrl + IA · Hack IA++**

*Nem toda lacuna pode ser preenchida. Toda incerteza pode ser mostrada.*

</div>

## Exemplo natural auditado — 2026-12-01

Em **IA e incerteza**, ative **Ver lacuna natural · ANTILOPE-37**. A auditoria integral dos 62 arquivos AMP (560.460 linhas) encontrou somente 360 células ausentes: as duas últimas linhas de AMP09. O motor carrega as últimas 64 linhas em cache, sem inventar máscara. Trata-se de lacuna terminal, sem contexto abaixo e sem referência verdadeira: MAE/RMSE não são exibidos. A documentação e o relatório por arquivo estão no backend em `docs/WAID_MISSING_AUDIT.json`.

O backend compatível é `972a05d33da98ad6a9e0631dd3f17a172573472e`, com 23 testes aprovados. AppTest real validou o carregamento e mudança de limiar, inclusive 360 retirados em limiar zero. Suite integrada final: 43,24 s, interação de política em cache 0,371 s nesta máquina; sem novo treinamento.

### Relatório científico para João Victor

[README com auditoria da curva, textura, métricas e reprodução](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). O v1 permanece preservado; os resultados desfavoráveis estão documentados. Gráficos avançados ficam em uma seção técnica expansível.
