# Decisões técnicas

## Runtime e responsabilidades

Streamlit e Plotly renderizam a experiência. `geonexo-engine`, importado do backend por commit fixado, possui ingestão, máscaras, baseline, CNN, métricas e scores. FastAPI continua disponível para integração, mas não é necessário ao app gratuito. Nenhum algoritmo científico foi duplicado no frontend; `retained_metrics` é apenas uma ponte de compatibilidade para o PR #13.

## Comparação e navegação

Os quatro painéis são subplots de uma única figura com eixos `matches`, intervalos explícitos e uma `coloraxis`. A chave da figura e `uirevision` mudam ao restaurar zoom ou trocar o experimento, mantendo zoom ao trocar a política. O original pode ser revelado sem mudar previsões. A sobreposição não reintegra valores retirados. Gráficos individuais também têm botão de retorno e duplo clique.

O contraste P2–P98 muda somente o mapeamento de cores; a interface avisa sobre saturação. Escala acústica comum, dois mapas de erro com escala comum entre si e escalas próprias para divergência/anomalia. AMP em dB é confirmado pelo README WAID; DEPTH permanece na unidade publicada e índices azimutais não são graus.

## Métricas e comunicação científica

Contagens se referem à máscara artificial, separada de lacunas naturais. Métodos são comparados sobre exatamente os mesmos pixels finitos. Métricas de cobertura zero ficam ausentes. Histogramas e curvas reaplicam políticas às previsões em cache sem treinamento ou nova inferência. Não se afirma que rejeitar mais melhora o erro. TATU-22/ANTILOPE-25/COALA-88 são treinamento; ANTILOPE-37 validação; BOTOROSA-47 teste do modelo v1.

A fila de alertas descreve o detector existente: desvio padronizado local, janela 11×11, bordas periódicas nos dois eixos e agrupamento por linhas. O contorno marca o pico e o intervalo de profundidade; não desenha uma estrutura geológica inexistente.

## Atualização e custo

Downloads públicos anônimos, cache Hugging Face por revisão imutável, inferência CPU, sem serviço pago. O controle avançado aceita branch/tag/commit. Uma arquitetura futura diferente exige um carregador compatível no backend; o app exibe erro explícito em vez de interpretar pesos novos como SmallDenoiser. O v1 não foi alterado.

## Revisão final após testes visuais — 2026-12-01

Títulos dos quatro painéis afastados 22 px da imagem, margem superior 90 px e espaço vertical maior entre linhas; grades e linhas de zero desativadas em todos os eixos acústicos, de erro e de alertas. Marcadores numerados correspondem à fila, com mesma posição nos mapas original/anomalia. Um único botão restaura cada par relacionado (alertas, erros ou lacuna natural); a comparação principal mantém seu reset único. Percentis, histograma e curva estão em expander técnico fechado por padrão, carregados sob demanda.

Auditoria matemática no backend confirma cada ponto contra redução NumPy direta. Em TATU-22, 30 de 31 transições da curva reduzem MAE quando a cobertura aumenta; em 0,08, MAE 2,3234 nos 126 aceitos versus 1,4344 nos 2.105 pixels. O sinal não selecionou necessariamente os menores erros; sem inversão ou ajuste oportunista. Cobertura exatamente zero mostra Não aplicável nas duas métricas dos dois métodos. Mapas de erro usam a mesma referência/interseção artificial finita e escala comum; suas médias e RMS reproduzem as métricas.

Textura: a CNN v1 tem campo receptivo 7×7; em 107 pixels com vizinhança inteiramente oculta a saída é constante, enquanto a referência varia. Diagnóstico reproduzido em TATU-22, ANTILOPE-37 e BOTOROSA-47. A média de oito passes reduz parte da variação, mas passes individuais também mostram suavização. Isso não foi corrigido artificialmente na interface. Relatório completo para o JV: [README_JOAO_VICTOR.md](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). O usuário fará o encaminhamento.

Unidade confirmada no README oficial WAID, revisão f8926d060cac24cdee37563546db85daf06a2859, seção Basic logs dataset (linha 148 do texto bruto): AMP representa atenuação acústica em dB. DEPTH e graus continuam sem inferência.

Validação: 27 testes backend e 11 frontend aprovados, Ruff/compileall aprovados. AppTest com dados reais passou em 16,51 s, incluindo expander técnico, mapas, nenhum erro aplicável em cobertura zero, um único reset em alertas, seleção/localização, máscaras e poços. Navegador Docker: títulos superiores e inferiores legíveis, sem grades nas lacunas; fila com sete marcadores numerados observada nos dois mapas, botão único de restauração. Verificação em largura 560 e desktop 1280. Publicação desta revisão a verificar após push. Pesos v1, sinais, limiares e orçamento R$0 preservados.
