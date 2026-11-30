<div align="center">

# 🌍 GeoNexo

### Reconstruir o invisível. Evidenciar a incerteza. Guiar a decisão.

**Inteligência artificial para leitura assistida de imagens acústicas de poços do pré-sal.**

**Hack IA++ · Desafio 07 · Equipe Ctrl + IA**

> **Nem toda lacuna pode ser preenchida. Toda incerteza pode ser mostrada.**

[Projeto](#-o-projeto) · [MVP](#-escopo-do-mvp) · [Arquitetura](#-arquitetura-proposta) · [Roadmap](#-roadmap-e-issues) · [Equipe](#-equipe)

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

> **Em desenvolvimento — MVP para a grande final do Hack IA++.** A interface Streamlit consome o serviço FastAPI do repositório [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend). O backend concentra ingestão, baseline, IA, métricas, incerteza e alertas; este repositório concentra seleção, navegação e visualização.

### Execução local

Inicie o backend conforme o [guia de execução](https://github.com/LuisFelipeRC1/geonexo-backend#execução-local). Em outro terminal:

```bash
python -m pip install -r requirements.txt
GEONEXO_API_URL=http://localhost:8000 streamlit run app.py
```

No PowerShell, configure `$env:GEONEXO_API_URL="http://localhost:8000"` antes de iniciar o Streamlit. O frontend não inicia processamento quando o backend está indisponível; apresenta uma mensagem de conexão.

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

Fonte de dados: [Petrobras — WAID (Wellbore Acoustic Image Database)](https://github.com/petrobras/waid), servida pelo backend. Veja o [contrato versionado da API](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/API_CONTRACT.md) e a [atribuição/licença da amostra](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/docs/DATA.md).

Referência de visualização: [ImageLogViewer](https://github.com/Rodrigo-P/ImageLogViewer).

Antes de incorporar dados, pesos ou código de terceiros, confirmar estrutura, licença, atribuição, formato e possibilidade de redistribuição. Não colocar arquivos pesados no Git sem necessidade; preferir scripts de obtenção e amostras autorizadas.

**Regras de integridade dos dados:**
- Preservar os pixels/amostras originalmente medidos.
- Separar lacunas naturais das máscaras artificiais usadas nos testes.
- Registrar procedência, pré-processamento e versões.
- Evitar vazamento entre treino, validação e teste; quando possível, separar por poço.
- Não apresentar simulações, métricas fictícias ou scores arbitrários como resultados de modelos reais.

## 🏗️ Arquitetura

Frontend: **Python + Streamlit + Plotly**. Backend: **FastAPI + NumPy + OpenCV + PyTorch**. O **Google Colab** é opção para treinamento; deploy público ainda depende da configuração dos provedores.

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

**Arquitetura em dois repositórios:** processamento e API estão em [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend); experiência do jurado fica neste repositório.

## 🧰 Organização atual

```text
geonexo-frontend/
├── app.py               # interface Streamlit
├── geonexo/api_client.py # cliente HTTP fino; sem processamento científico
├── tests/               # testes do cliente
├── docs/                # guia de integração e demonstração
└── requirements.txt     # dependências da interface
```

> O processamento de dados, inferência, métricas e contrato versionado estão no [geonexo-backend](https://github.com/LuisFelipeRC1/geonexo-backend). O frontend não replica essas responsabilidades.

## ✅ Critérios de aceite da grande final

- [ ] Link público acessível sem login, testado fora do ambiente de desenvolvimento (pendente de provedor; veja `PENDENCIAS_USUARIO.md`).
- [x] Exemplo real WAID e navegação por intervalos consumidos pela API.
- [x] Reconstrução executada por modelo treinado, preservação de pixels medidos verificada localmente.
- [x] Comparação visual de original, reconstrução e incerteza.
- [x] Regiões atípicas apresentadas como **alertas para revisão**, sem diagnósticos.
- [x] GeoNexo Lab solicita máscaras e recebe métricas calculadas pelo backend.
- [x] UI apresenta o score de incerteza e a abstenção retornados pelo backend; a incerteza ainda não é calibrada.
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
