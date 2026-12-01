# Status — 2026-12-01

- Revisão feita sobre o PR #13 (`fix/synchronized-comparison`), preservando seus quatro painéis e testes.
- Demonstração inicia em Maior cobertura, oferece original revelável, previsão bruta e saída após política, e restaura todos os eixos em um clique.
- Zoom sincronizado, reset dos quatro painéis e reset individual foram exercitados com arraste real no navegador local. Sobreposição desligada mantém os valores retirados ausentes.
- Contagens, cobertura e métricas comparáveis; curva de erro/cobertura e histograma sob demanda. Poços identificados por papel no treinamento v1; máscaras em português.
- Alertas localizáveis com contorno na imagem medida, contexto e mapa próprio.
- Apenas o poço selecionado é baixado. Exploração, alertas e recortes completos dispensam pesos; inferência em CPU e cache por SHA/recorte/máscara.
- 9 testes unitários, Ruff e compileall aprovados. Teste integrado com dados reais: 15 experimentos × 3 limiares, todos os modos, troca de poço/máscara, cobertura zero e navegação de alertas passaram.
- Atualização pública: a verificar após merge. Nenhuma issue encerrada.
- Orçamento R$ 0,00; sem alteração dos pesos, treinamento ou arquitetura v1; sem backend hospedado separadamente.
