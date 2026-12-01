# Status — 2026-12-01

- Revisão feita sobre o PR #13 (`fix/synchronized-comparison`), preservando seus quatro painéis e testes.
- Demonstração inicia em Maior cobertura, oferece original revelável, previsão bruta e saída após política, e restaura todos os eixos em um clique.
- Zoom sincronizado, reset dos quatro painéis e reset individual foram exercitados com arraste real no navegador local. Sobreposição desligada mantém os valores retirados ausentes.
- Contagens, cobertura e métricas comparáveis; curva de erro/cobertura e histograma sob demanda. Poços identificados por papel no treinamento v1; máscaras em português.
- Alertas localizáveis com contorno na imagem medida, contexto e mapa próprio.
- Apenas o poço selecionado é baixado. Exploração, alertas e recortes completos dispensam pesos; inferência em CPU e cache por SHA/recorte/máscara.
- 9 testes unitários, Ruff e compileall aprovados. Teste integrado com dados reais: 15 experimentos × 3 limiares, todos os modos, troca de poço/máscara, cobertura zero e navegação de alertas passaram.
- PR #13 integrado após CI aprovado, merge `aa2ecd9`. Nova interface observada no Streamlit público, incluindo início em Maior cobertura, original revelável e 1.979 retirados em Mais revisão. Nenhuma issue encerrada.
- Orçamento R$ 0,00; sem alteração dos pesos, treinamento ou arquitetura v1; sem backend hospedado separadamente.

## Exemplo natural auditado — 2026-12-01

Em **IA e incerteza**, ative **Ver lacuna natural · ANTILOPE-37**. A auditoria integral dos 62 arquivos AMP (560.460 linhas) encontrou somente 360 células ausentes: as duas últimas linhas de AMP09. O motor carrega as últimas 64 linhas em cache, sem inventar máscara. Trata-se de lacuna terminal, sem contexto abaixo e sem referência verdadeira: MAE/RMSE não são exibidos. A documentação e o relatório por arquivo estão no backend em `docs/WAID_MISSING_AUDIT.json`.

O backend compatível é `972a05d33da98ad6a9e0631dd3f17a172573472e`, com 23 testes aprovados. AppTest real validou o carregamento e mudança de limiar, inclusive 360 retirados em limiar zero. Suite integrada final: 43,24 s, interação de política em cache 0,371 s nesta máquina; sem novo treinamento.

Validação pública concluída em 2026-12-01: o recorte natural ANTILOPE-37 foi baixado no Cloud e inferido em CPU, exibindo 261 estimativas mantidas e 99 em aberto no limiar 0,08. Sem erro de carregamento ou serviço externo de inferência. A demonstração e o modo completo também foram verificados. Zoom e reset por arraste foram validados localmente; a publicação compartilha o mesmo código integrado.
