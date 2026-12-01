# GeoNexo

Plataforma de inspeção e controle de qualidade de imagens acústicas de poços, com reconstrução assistida e organização da revisão especializada.

[Aplicação pública](https://geonexo.streamlit.app/) · [Motor científico](https://github.com/LuisFelipeRC1/geonexo-backend) · [Validação](VALIDATION.md) · [Decisões](DECISIONS.md)

## Ambiente de trabalho

- **Visão geral:** escopo real da auditoria WAID, recortes disponíveis e inspeções da sessão.
- **Acervo de poços:** pesquisa e filtro dos cinco poços; arquivos auditados separados dos recortes disponíveis.
- **Estação de análise:** seleção compacta de poço, arquivo e intervalo. Imagem completa usa um único gráfico; lacunas são destacadas antes da reconstrução e comparadas após a execução. Camadas e parâmetros ficam recolhidos.
- **Central de revisão:** categorias de ausência, estimativa em aberto e desvio local; localização, observação, decisão e situação por região.
- **GeoNexo Copilot:** síntese local automática da inspeção na Central de revisão; perguntas contextuais via Gemini opcional, localização de alertas válidos e parecer selecionado pelo especialista para o PDF.
- **Relatórios:** relatório de inspeção assistida em PDF; fila e matrizes CSV; metadados JSON; matrizes/máscaras NPZ; imagens PNG.
- **Validação de modelos:** máscaras artificiais, OpenCV/CNN, MAE/RMSE, mapas, percentis, histograma e curva de erro/cobertura.
- **Configurações e governança:** proveniência, licenças, revisão de artefatos, método e limites científicos.

## Fluxo operacional

Localize um poço no acervo e abra seu intervalo. A estação preserva medições e informa ausência. Quando houver lacunas, execute a reconstrução em CPU e ajuste a política de revisão. Localize regiões na central de revisão, salve observações e exporte os resultados em Relatórios.

**Sem lacunas:** nenhuma reconstrução é necessária; investigue regiões atípicas ou exporte a inspeção. **Com lacunas:** clique em Executar reconstrução e consulte previsão bruta, divergência e posições em aberto em Visualização e parâmetros. ANTILOPE-37 AMP09 é identificado como arquivo com lacuna conhecida; somente intervalos que incluem as duas últimas linhas recebem essa indicação. Primeira linha, quantidade de linhas e busca por DEPTH ficam em Ajustar.

Revisar regiões e Exportar análise levam o snapshot exato para o módulo correspondente, preservando poço, intervalo, parâmetros e processamento realizado. O PDF de uma inspeção sem reconstrução contém apenas a imagem original. Experimentos com lacunas artificiais e comparação original/incompleta/OpenCV/CNN ficam em Validação de modelos.

Notas e até seis snapshots ficam **somente na sessão Streamlit**. Reiniciar ou perder a sessão pode apagar esses registros. Exporte para preservá-los. Não há autenticação, histórico persistente, banco de dados ou permissões corporativas implementados. Decisões manuais não alteram matrizes nem convertem estimativas em medições.

## Dados e escopo

Fonte: [Petrobras WAID](https://github.com/petrobras/waid), dados CSV sob CC BY 4.0, revisão `f8926d060cac24cdee37563546db85daf06a2859`. A auditoria dos 62 arquivos AMP dos cinco poços examinou 560.460 linhas e encontrou 360 valores ausentes nas duas últimas linhas de ANTILOPE-37 AMP09. Isso não significa que os arquivos completos estejam carregados ou disponíveis para processamento integral no app.

Disponíveis: primeiras 240 × 180 amostras de cada poço e últimas 64 × 180 de ANTILOPE-37 AMP09. A estação abre 32 ou 64 linhas. Não há upload de dados próprios nesta versão. AMP é atenuação acústica em dB conforme o README oficial WAID; DEPTH mantém a unidade publicada, não confirmada no CSV, e o eixo horizontal contém índices, não graus.

## Integridade científica

O modelo v1 é experimental. A CNN tem campo receptivo 7 × 7, perde textura e pode gerar regiões homogêneas; não demonstrou ganho geral sobre OpenCV. O sinal experimental de divergência não está calibrado nem demonstrou ordenar o erro de forma útil. Cobertura não é precisão. Sem referência verdadeira nas lacunas naturais, o app não calcula MAE/RMSE.

Em TATU-22, blocos 18%, seed7, a política 0,08 mantém 126 de 2.105 estimativas, com MAE 2,3234; toda a lacuna tem MAE 1,4344. Esse resultado desfavorável permanece documentado. TATU-22 é treinamento, não avaliação independente. Consulte o [relatório científico do v1](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). Não são emitidos diagnósticos ou laudos geológicos certificados. Benefícios econômicos e de produtividade são hipóteses ainda não validadas com clientes.

## Arquitetura e execução

O Copilot usa o endpoint Google Gemini compatível com OpenAI e o modelo `gemini-3.1-flash-lite`. Configure `GEMINI_API_KEY` nos Secrets do Streamlit Community Cloud ou no ambiente local; `GEMINI_MODEL` é opcional. Use apenas uma chave de projeto elegível ao nível gratuito, sem ativar faturamento. Sem chave, quota ou rede, a síntese local informa sua origem e mantém a revisão operacional. Só o poço público WAID selecionado, contagens reais, IDs/localização de no máximo 12 alertas e limitações são enviados; matrizes, notas, arquivos privados e tokens não entram no pedido. Perguntas livres são reduzidas a uma intenção fixa antes do envio; perguntas não reconhecidas ficam locais. O texto do modelo é validado contra IDs do contexto, e o especialista seleciona explicitamente o parecer para o PDF. O Copilot não diagnostica geologia.

Streamlit/Plotly renderizam a interface. O pacote `geonexo-engine`, instalado do backend por commit fixado, é responsável por dados, máscaras, métricas, inferência e detecção. PDF é gerado localmente com ReportLab; não há serviço pago de conversão ou inferência.

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

```powershell
docker build -t geonexo-frontend:local .
docker run -d --name geonexo-frontend-local -p 127.0.0.1:8501:8501 geonexo-frontend:local
```

Streamlit Community Cloud: repositório LuisFelipeRC1/geonexo-frontend, branch main, arquivo app.py. Pesos públicos em `LuisFelipeRC/geonexo-models`; revisão efetiva é capturada como SHA imutável. Configure `GEONEXO_MODEL_REVISION` ou use Configurações e governança para verificar nova revisão. Arquiteturas novas exigem carregador compatível no motor. Snapshots existentes preservam o modelo usado em cada análise. Há somente um bundle compatível documentado, portanto não há comparação numérica fictícia entre versões.

Carregamento por poço; pesos apenas quando necessários; inferências em cache por revisão/recorte/máscara; contraste, zoom e política não repetem a rede. Modelo e caches de resultados expiram em 30 minutos; cache limitado a oito resultados por função. Orçamento R$ 0,00. Não é necessário hospedar uma API separada.

## Verificação

```powershell
python -m pytest -q
python validate_app.py
```

A base de 38 testes foi preservada. A evolução inclui testes de integridade, exportações, notas, dados medidos e comparação sincronizada. O script integrado usa dados/artefato reais e percorre todos os módulos. Veja [VALIDATION.md](VALIDATION.md) para distinguir testes locais, navegador e publicação.

## Limitações e licença

P2 ainda não implementado: dados próprios, lotes, histórico persistente, autenticação real, integração empresarial e implantação privada. Não enviar dados industriais privados ao app público. A licença do código GeoNexo ainda precisa ser definida pela equipe antes de distribuição comercial. Licenças dos dados, modelos e bibliotecas são independentes. [Pendências humanas](PENDENCIAS_USUARIO.md).

Inspeções anotadas não são descartadas automaticamente pelo limite de seis snapshots. Exporte e use Gerenciar memória da sessão em Relatórios quando necessário. A proteção não substitui persistência: encerrar a sessão ainda pode perder dados.
