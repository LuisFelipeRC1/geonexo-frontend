# Demonstração para a banca

Abra Demonstração guiada. O caso fixo usa TATU-22, 64 linhas, máscara artificial blocks de fração .18 e semente 7. O original não é entregue ao modelo nos pixels ocultados.

1. Mostre a entrada com lacuna simulada (2.105 pixels).
2. Selecione Maior cobertura: limiar .20, 2.105 estimados, zero em aberto.
3. Selecione Mais revisão: limiar .08, 126 estimados, 1.979 em aberto.
4. Ative Revelar o original guardado. Compare a mesma escala de cores nos dois painéis.
5. Abra a comparação com OpenCV e explique as métricas antes da abstenção.

Diga: “O sinal de divergência indica trechos para revisão. Ele não é uma probabilidade de erro nem confiança calibrada. O especialista distingue medido, estimado e trecho em aberto.”

O caso é demonstrativo, não evidência de superioridade. OpenCV venceu em validação e o resultado no outro poço foi misto. Detalhes em VALIDATION.md no backend.

## Desempenho validado

Cache limitado a oito recortes por função, 30 minutos, chaveada pela revisão imutável do modelo. Trocar a política ou revelar o original não roda inferência novamente. AppTest verificou uma chamada total para o experimento; interação em cache: 0,177 s pontual no Windows. As visualizações extras são criadas sob demanda. Imagens sem lacunas não executam a rede; Explorar imagem não carrega os pesos. O pacote PyTorch e o tamanho da imagem Docker ainda são pesados.

## Docker local

`docker build -t geonexo-frontend:local .`

`docker run -d --name geonexo-frontend-local -p 127.0.0.1:8501:8501 geonexo-frontend:local`

A interface fica em http://localhost:8501. O Dockerfile instala Git apenas durante a montagem para obter o pacote científico. Caches e secrets locais são excluídos do contexto de build.
