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
