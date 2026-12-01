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

## Revisão final após testes visuais — 2026-12-01

Títulos dos quatro painéis afastados 22 px da imagem, margem superior 90 px e espaço vertical maior entre linhas; grades e linhas de zero desativadas em todos os eixos acústicos, de erro e de alertas. Marcadores numerados correspondem à fila, com mesma posição nos mapas original/anomalia. Um único botão restaura cada par relacionado (alertas, erros ou lacuna natural); a comparação principal mantém seu reset único. Percentis, histograma e curva estão em expander técnico fechado por padrão, carregados sob demanda.

Auditoria matemática no backend confirma cada ponto contra redução NumPy direta. Em TATU-22, 30 de 31 transições da curva reduzem MAE quando a cobertura aumenta; em 0,08, MAE 2,3234 nos 126 aceitos versus 1,4344 nos 2.105 pixels. O sinal não selecionou necessariamente os menores erros; sem inversão ou ajuste oportunista. Cobertura exatamente zero mostra Não aplicável nas duas métricas dos dois métodos. Mapas de erro usam a mesma referência/interseção artificial finita e escala comum; suas médias e RMS reproduzem as métricas.

Textura: a CNN v1 tem campo receptivo 7×7; em 107 pixels com vizinhança inteiramente oculta a saída é constante, enquanto a referência varia. Diagnóstico reproduzido em TATU-22, ANTILOPE-37 e BOTOROSA-47. A média de oito passes reduz parte da variação, mas passes individuais também mostram suavização. Isso não foi corrigido artificialmente na interface. Relatório completo para o JV: [README_JOAO_VICTOR.md](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). O usuário fará o encaminhamento.

Unidade confirmada no README oficial WAID, revisão f8926d060cac24cdee37563546db85daf06a2859, seção Basic logs dataset (linha 148 do texto bruto): AMP representa atenuação acústica em dB. DEPTH e graus continuam sem inferência.

Validação: 27 testes backend e 11 frontend aprovados, Ruff/compileall aprovados. AppTest com dados reais passou em 16,51 s, incluindo expander técnico, mapas, nenhum erro aplicável em cobertura zero, um único reset em alertas, seleção/localização, máscaras e poços. Navegador Docker: títulos superiores e inferiores legíveis, sem grades nas lacunas; fila com sete marcadores numerados observada nos dois mapas, botão único de restauração. Verificação em largura 560 e desktop 1280. Publicação desta revisão a verificar após push. Pesos v1, sinais, limiares e orçamento R$0 preservados.

Publicação final confirmada em 2026-12-01 em https://geonexo.streamlit.app/: títulos com folga acima das imagens, expander técnico fechado por padrão, sete marcadores numerados nos mapas original/anomalia e um único botão Restaurar imagens relacionadas. Texto do detector confirma azimute circular e profundidade não periódica. Bundle v1 permanece c18d1a24d483.
