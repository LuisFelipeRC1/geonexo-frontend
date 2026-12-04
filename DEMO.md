# Roteiro da demonstração

> Este é um caso didático histórico da CNN V1 (64 linhas). A aplicação premium pública usa o U-Net V2 e inicia com 240 linhas; veja [AI_CONTEXT.md](AI_CONTEXT.md) para o fluxo atual. Não reutilize os números abaixo como métricas do V2.

Abra **Demonstração guiada**. O caso usa TATU-22, primeira linha 0, 64 × 180 amostras, máscara Blocos, fração solicitada 18%, semente 7. A fração real é 18,27% (2.105 pixels); blocos podem exceder o alvo. TATU-22 foi usado no treinamento: este é um exemplo didático, não teste independente.

1. Explique a imagem: parede cilíndrica do poço aberta, profundidade vertical, posição amostrada horizontal, cor = atenuação acústica em dB.
2. O app abre em **Maior cobertura**: 2.105 estimativas mantidas, nenhuma retirada. Compare entrada incompleta e previsão bruta.
3. Selecione **Mais revisão**: 126 estimativas mantidas (5,99%) e 1.979 pixels em aberto (94,01%). A CNN não executa novamente.
4. Ative **Revelar o original guardado**. Compare os quatro painéis na mesma escala e no mesmo recorte.
5. Arraste sobre uma imagem: as quatro ampliam juntas. Clique **Restaurar zoom dos quatro gráficos** para voltar.
6. Desligue **Destacar regiões em aberto**: as lacunas continuam ausentes; a previsão bruta permanece no painel 03.
7. Leia MAE e RMSE junto com a cobertura. Neste caso, OpenCV é melhor; o subconjunto mantido pela política restritiva tem erro médio maior, não menor.
8. Opcional: abra histograma/curva ou investigue alertas, selecione A01 e use **Localizar na imagem**. O contorno identifica um candidato à revisão, não um diagnóstico.

Fala sugerida: “Nós separamos o que foi medido, o que foi estimado e o que ficou em aberto. O sinal para revisão é experimental; não é probabilidade de erro. A decisão continua com o geólogo.”

## Experimento livre

Em **GeoNexo Lab**, escolha poço, região, máscara em português e fração. Configurações avançadas guardam semente, início e quantidade de linhas. Clique **Executar experimento**. Em Ajustar manualmente, limiar zero demonstra cobertura zero e métricas não aplicáveis. Papéis de treino/validação/teste aparecem junto aos poços.

## Execução local

```powershell
docker build -t geonexo-frontend:local .
docker run -d --name geonexo-frontend-local -p 127.0.0.1:8501:8501 geonexo-frontend:local
```

Acesse http://localhost:8501. O contêiner existente também pode receber os arquivos do frontend e o conteúdo de `geonexo-backend/geonexo` em `/app/geonexo/` para teste local. Uma cópia de diretório em destino já existente deve usar `geonexo/.` para não criar um pacote aninhado. O deploy Cloud usa exclusivamente o commit do motor fixado em requirements.

Sem GPU ou API remota. Cache de oito experimentos por 30 minutos. O modelo PyTorch ainda contribui para o tamanho da instalação; exploração, alertas e imagens completas não carregam seus pesos. Medidas registradas em VALIDATION.md.

## Exemplo natural auditado — 2026-12-01

Em **IA e incerteza**, ative **Ver lacuna natural · ANTILOPE-37**. A auditoria integral dos 62 arquivos AMP (560.460 linhas) encontrou somente 360 células ausentes: as duas últimas linhas de AMP09. O motor carrega as últimas 64 linhas em cache, sem inventar máscara. Trata-se de lacuna terminal, sem contexto abaixo e sem referência verdadeira: MAE/RMSE não são exibidos. A documentação e o relatório por arquivo estão no backend em `docs/WAID_MISSING_AUDIT.json`.

O backend compatível é `972a05d33da98ad6a9e0631dd3f17a172573472e`, com 23 testes aprovados. AppTest real validou o carregamento e mudança de limiar, inclusive 360 retirados em limiar zero. Suite integrada final: 43,24 s, interação de política em cache 0,371 s nesta máquina; sem novo treinamento.
