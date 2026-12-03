# Validação — 2026-12-01

## Automação

- Base do PR #13: 6 testes aprovados antes das alterações. Versão ampliada: **9 testes aprovados**, Ruff (`--select F`) e compileall aprovados.
- Backend compatível: **23 testes aprovados**, Ruff e compileall aprovados; commit `972a05d33da98ad6a9e0631dd3f17a172573472e`. Nenhum schema HTTP mudou.
- `python validate_app.py`: 5 poços × 3 máscaras × 3 limiares; modelos reais, valores medidos preservados, resultados em [VALIDATION_RESULTS.json](VALIDATION_RESULTS.json).
- AppTest: política inicial, revisão, original revelado, métricas e mapas, cobertura zero, todos os modos, troca para BOTOROSA-47/Faixas e seleção/localização de alerta. Sessões novas em IA sem lacunas e Alertas passaram mesmo com download do modelo proibido por um stub que lança exceção.
- Uma única inferência no Lab durante troca de política/original/mapas. Interação de política em cache: **0.404 s** nesta máquina Windows/Python 3.12; medida pontual, não SLA. Suite integrada: 16.39 s.
- Bundle público: `c18d1a24d48373c64ee9c64f471e9a3510178787`, download anônimo e inferência CPU. Sem alteração de pesos.

## Navegador local real

Em localhost:8501 no Docker, viewport desktop 1440×1000: a demonstração iniciou em Maior cobertura; Mais revisão mostrou 126 mantidos e 1.979 retirados; original foi revelado. Arraste no primeiro painel alterou os quatro eixos para amostras aproximadamente 40–120 e profundidades 2174,26–2174,40. O botão restaurou os quatro para a extensão completa (ticks 0/50/100/150, 2174,20–2174,50).

Explorar imagem: zoom real por arraste e botão de retorno restauraram o recorte completo. Desligar a sobreposição no Lab deixou lacunas escuras, com a previsão bruta preservada ao lado. Alertas: selecionar A01 localizou amostra 126/profundidade 2174,433594 em ambos os mapas, com contorno e contexto. A apresentação inicial também foi inspecionada em largura de 560 px; a comparação de quatro painéis favorece uma tela desktop.

## Evidência científica

TATU-22, blocos, 0,18, seed7: 2.105 pixels ocultados (18,2726%). Limiar 0,20: cobertura 100%; 0,08: cobertura 5,9857%; zero: cobertura zero e métricas ausentes.

| Subconjunto | Método | Pixels | MAE (dB) | RMSE (dB) |
|---|---|---:|---:|---:|
| Toda a lacuna | OpenCV | 2.105 | 0,4049 | 0,6793 |
| Toda a lacuna | CNN | 2.105 | 1,4344 | 1,6283 |
| Mantidos em 0,08 | OpenCV | 126 | 1,2237 | 1,9775 |
| Mantidos em 0,08 | CNN | 126 | 2,3234 | 2,7855 |

A política restritiva não melhora o erro médio deste exemplo de treinamento. MAE/RMSE após revisão usam exatamente os mesmos pixels nos dois métodos. Curva, percentis e histograma são descritivos. Nenhuma calibração, vantagem geral ou diagnóstico é alegado. `ssim_global_approx` aparece apenas no registro bruto como aproximação preexistente, não como SSIM local validado.

AMP em dB confirmado no README WAID; unidade DEPTH e ângulos em graus não confirmados. Revisão do WAID fixada no motor.

## Publicação

Após o merge, a nova interface foi observada em https://geonexo.streamlit.app/ sem login: bundle v1 em CPU, Maior cobertura inicial com 2.105 mantidos; Mais revisão com 126 mantidos/1.979 em aberto, original revelado e quatro painéis. Modo IA sem lacunas exibiu preservação dos valores e botão de reset.

## Exemplo natural auditado — 2026-12-01

Em **IA e incerteza**, ative **Ver lacuna natural · ANTILOPE-37**. A auditoria integral dos 62 arquivos AMP (560.460 linhas) encontrou somente 360 células ausentes: as duas últimas linhas de AMP09. O motor carrega as últimas 64 linhas em cache, sem inventar máscara. Trata-se de lacuna terminal, sem contexto abaixo e sem referência verdadeira: MAE/RMSE não são exibidos. A documentação e o relatório por arquivo estão no backend em `docs/WAID_MISSING_AUDIT.json`.

O backend compatível é `972a05d33da98ad6a9e0631dd3f17a172573472e`, com 23 testes aprovados. AppTest real validou o carregamento e mudança de limiar, inclusive 360 retirados em limiar zero. Suite integrada final: 43,24 s, interação de política em cache 0,371 s nesta máquina; sem novo treinamento.

## Integração confirmada

CI do frontend (run 46694889173) e do backend passaram. PR #13 integrado em `aa2ecd9ba73b13589c70156b319baeb3ea7cbd04`. Recorte natural também observado no navegador local: 261 estimativas mantidas e 99 em aberto no limiar 0,08; nenhuma métrica de erro sem referência.

Validação pública concluída em 2026-12-01: o recorte natural ANTILOPE-37 foi baixado no Cloud e inferido em CPU, exibindo 261 estimativas mantidas e 99 em aberto no limiar 0,08. Sem erro de carregamento ou serviço externo de inferência. A demonstração e o modo completo também foram verificados. Zoom e reset por arraste foram validados localmente; a publicação compartilha o mesmo código integrado.

## Revisão final após testes visuais — 2026-12-01

Títulos dos quatro painéis afastados 22 px da imagem, margem superior 90 px e espaço vertical maior entre linhas; grades e linhas de zero desativadas em todos os eixos acústicos, de erro e de alertas. Marcadores numerados correspondem à fila, com mesma posição nos mapas original/anomalia. Um único botão restaura cada par relacionado (alertas, erros ou lacuna natural); a comparação principal mantém seu reset único. Percentis, histograma e curva estão em expander técnico fechado por padrão, carregados sob demanda.

Auditoria matemática no backend confirma cada ponto contra redução NumPy direta. Em TATU-22, 30 de 31 transições da curva reduzem MAE quando a cobertura aumenta; em 0,08, MAE 2,3234 nos 126 aceitos versus 1,4344 nos 2.105 pixels. O sinal não selecionou necessariamente os menores erros; sem inversão ou ajuste oportunista. Cobertura exatamente zero mostra Não aplicável nas duas métricas dos dois métodos. Mapas de erro usam a mesma referência/interseção artificial finita e escala comum; suas médias e RMS reproduzem as métricas.

Textura: a CNN v1 tem campo receptivo 7×7; em 107 pixels com vizinhança inteiramente oculta a saída é constante, enquanto a referência varia. Diagnóstico reproduzido em TATU-22, ANTILOPE-37 e BOTOROSA-47. A média de oito passes reduz parte da variação, mas passes individuais também mostram suavização. Isso não foi corrigido artificialmente na interface. Relatório completo para o JV: [README_JOAO_VICTOR.md](https://github.com/LuisFelipeRC1/geonexo-backend/blob/main/README_JOAO_VICTOR.md). O usuário fará o encaminhamento.

Unidade confirmada no README oficial WAID, revisão f8926d060cac24cdee37563546db85daf06a2859, seção Basic logs dataset (linha 148 do texto bruto): AMP representa atenuação acústica em dB. DEPTH e graus continuam sem inferência.

Validação: 27 testes backend e 11 frontend aprovados, Ruff/compileall aprovados. AppTest com dados reais passou em 16,51 s, incluindo expander técnico, mapas, nenhum erro aplicável em cobertura zero, um único reset em alertas, seleção/localização, máscaras e poços. Navegador Docker: títulos superiores e inferiores legíveis, sem grades nas lacunas; fila com sete marcadores numerados observada nos dois mapas, botão único de restauração. Verificação em largura 560 e desktop 1280. Publicação desta revisão a verificar após push. Pesos v1, sinais, limiares e orçamento R$0 preservados.

Publicação final confirmada em 2026-12-01 em https://geonexo.streamlit.app/: títulos com folga acima das imagens, expander técnico fechado por padrão, sete marcadores numerados nos mapas original/anomalia e um único botão Restaurar imagens relacionadas. Texto do detector confirma azimute circular e profundidade não periódica. Bundle v1 permanece c18d1a24d483.

## Evolução operacional — 2026-12-01

Base preservada: 27 testes backend + 11 frontend passaram antes das mudanças. Nova suíte: 30 backend + 16 frontend, Ruff F e compileall aprovados. Wheel do motor construído e recurso da auditoria incluído. Contrato HTTP e algoritmos científicos sem alteração.

`validate_app.py`: 15 experimentos reais (cinco poços × três máscaras) em três limiares, todos os módulos, pesquisa no acervo, imagem completa sem inferência, lacuna natural, observações/decisão, geração PDF, exportações e limiar zero sem erro aplicável. Mudança de política e contraste não repetiu a inferência (uma chamada). Execução final pontual: 16,64 s em Windows/Python 3.12 com caches locais; não é SLA do Cloud.

Testes de exportação reabrem CSV/NPZ/JSON e conferem identidade, forma, máscaras e valores medidos. PDF reaberto para verificar texto, imagens, notas e limitações. Texto de fórmulas em CSV é neutralizado. Notas permanecem limitadas à sessão.

Verificação visual real no Docker (1440×1000 e 1280×800): overview, navegação, seleção ANTILOPE-37 AMP09, reconstrução CPU com 261 mantidos/99 em aberto, zoom por arraste nos dois painéis, reset, fila com ausência/abstenção/desvio, observação salva e PDF preparado/baixado. O PDF baixado pelo navegador (`b895e13d555a9a3c`) tem quatro páginas e contém a observação e ID corretos; suas páginas foram renderizadas e inspecionadas. O exemplo AppTest com cobertura100% tem três páginas, também renderizadas e conferidas.

Não se declara melhoria científica ou maturidade empresarial completa: os benefícios operacionais ainda exigem avaliação com especialistas. Limitações v1, escopo pequeno dos recortes e resultados desfavoráveis continuam documentados. Smoke público da nova revisão será registrado após integração.

Proteção de notas: ao atingir seis snapshots, apenas inspeções sem observações salvas podem ser substituídas automaticamente. Quando todas têm notas, a nova captura é bloqueada com orientação para exportar/remover em Relatórios. Teste específico preserva as anotações. IDs e relatórios incluem revisão do motor e versões de Python/NumPy/PyTorch para rastreabilidade.

## Publicação operacional confirmada — 2026-12-01

Backend PR #14 integrado em 83b7f2d; frontend PR #14 integrado em 3302238, após os respectivos CIs aprovarem. A nova Visão geral e os sete módulos foram observados em https://geonexo.streamlit.app/. Reconstrução natural ANTILOPE-37 AMP09 executada no runtime público: 360 ausentes, 261 estimativas mantidas, 99 em aberto.

PDF, CSV e JSON foram gerados e baixados pelo navegador do Cloud. Inspeção `31948ae13577602d`: CSV com 11.520 linhas/posições, sendo 11.160 medidas, 261 estimadas e 99 ausentes. Todos os valores originais medidos coincidem com a saída revisada. JSON registra modelo c18d1a24d48373c64ee9c64f471e9a3510178787, motor 7e699bd566772776c1d369966975fa9a3be764d2, Python3.14.10, NumPy2.5.5, torch2.15.0+cpu. PDF tem quatro páginas, identificação e revisões corretas. Sem erro de instalação/geração no runtime público.

A inicialização isolada da Visão geral em AppTest levou 0,658 s nesta máquina e não importou torch. Medida pontual, sem promessa de latência no Cloud. Última execução integrada: 15,07 s com cache local. Os testes de notebook/desktop e revisão de observações foram feitos localmente; o smoke público cobre estação, inferência e exportações.


## Estação adaptativa e navegação — 2026-12-01

A estação separa imagem completa, lacuna natural ainda não processada e resultado de reconstrução. TATU-22 AMP00, 64 linhas: um gráfico principal, 11.520 medições, nenhuma ausência, sem carregamento de modelo ou controle de limiar. ANTILOPE-37 AMP09: um gráfico com ausência destacada antes da ação explícita; após executar, comparação original/resultado e camadas bruta/divergência/em aberto. Localização das 360 ausências continua nas duas últimas linhas; sem MAE/RMSE para a lacuna natural.

Navegador Docker em 1280×800: menu numerado com seção ativa destacada e nomes completos; seleção compacta de poço/arquivo/intervalo; controles secundários recolhidos; reconstrução natural em CPU com 261 mantidos e 99 em aberto. Central de revisão e Relatórios abriram a mesma inspeção ec09e22688c0b18f de ANTILOPE-37 AMP09. Validação experimental executada e alternada para quatro painéis original/incompleta/OpenCV/CNN; resultados desfavoráveis da CNN permaneceram visíveis.

Testes frontend: 21 aprovados; backend: 30 aprovados. Ruff F, compileall e diff --check aprovados. Testes de fluxo usam dados sintéticos explicitamente restritos à suíte, verificam uma imagem sem lacunas, ausência de inferência precoce e transferência do snapshot mesmo após escolher outro relatório. AppTest integrado com dados reais passou em 18,22 s nesta máquina, incluindo 15 experimentos × três limiares, comparação entre métodos, sete módulos e cache de inferência. Não é SLA do Cloud.

Metadados e PDF identificam se a reconstrução foi realizada. O PDF sem reconstrução tem uma única imagem; página renderizada e inspecionada para TATU-22, análise 0f3282db8873417f. Modelo, sinal, limiares e motor científico preservados; nenhuma nova intervenção humana ou serviço pago. Publicação desta revisão será conferida após CI e integração.


Publicação desta revisão confirmada em 2026-12-01: PR #15 integrado em 14e000a483b47c426b8b2baeb3ddf2efd91bf710 após CI 46735225075 aprovado. O Cloud baixou o código, mas manteve a apresentação anterior até o reinício pelo painel Manage app. Após reiniciar, a nova navegação numerada foi observada no endereço público e no navegador autenticado do proprietário.

Smoke público: TATU-22 AMP00/64 com exatamente um stPlotlyChart, nenhuma reconstrução necessária e parâmetros recolhidos. ANTILOPE-37 AMP09 mostrou ausência destacada e ação explícita, seguida de inferência CPU com 261 mantidos/99 em aberto. Exportar análise abriu a inspeção 31948ae13577602d correspondente. JSON baixado pelo navegador confirma reconstruction_performed=true, forma64×180, 360 ausentes, versão c18d1a24d48373c64ee9c64f471e9a3510178787 e motor 7e699bd566772776c1d369966975fa9a3be764d2. Nenhum erro de instalação ou execução nesta publicação. Os experimentos científicos e a revisão contextual foram exercitados no navegador local; o smoke público cobre navegação, estação adaptativa, inferência e contexto/exportação.


## GeoNexo Copilot · Gemini — 2026-12-01

O ZIP recebido contém um mockup offline e uma especificação que citava Groq; o código publicado não possuía integração Groq nem Copilot funcional. A integração implementada usa o cliente OpenAI compatível com o endpoint Gemini, modelo padrão gemini-3.1-flash-lite e GEMINI_MODEL opcional. Interface, pesos, motor e resultados científicos não foram modificados. A síntese automática local e a conversa por pergunta exibem sua origem. Respostas remotas exigem JSON válido, IDs de evidência permitidos, foco em região existente e texto qualitativo; qualquer falha retorna à síntese local. Matriz, notas, perguntas anteriores e arquivos próprios não entram no payload remoto.

Testes cobrem payload público, rejeição de fonte privada, contrato de resposta, ID inventado, timeout/chave ausente e parecer selecionado no PDF. AppTest confirma o Copilot na revisão com síntese e perguntas; navegador Docker confirmou a síntese local no poço público. A chave GEMINI_API_KEY não está presente no ambiente local nem nos Secrets do repositório; por isso não se declara requisição Gemini real. O teste de requisição e o modo remoto no Cloud dependem da configuração humana da chave gratuita descrita em PENDENCIAS_USUARIO.md. Nenhum serviço pago foi habilitado.

### Smoke público e correção do parecer

PRs #16 e #17 foram integrados com CI aprovado. Após reiniciar o app no painel Streamlit, a pergunta “Por que R01 foi sinalizada?” em TATU-22 AMP00 retornou a mensagem real do alerta e sua coordenada DEPTH, identificada como síntese local. O clique em “Usar síntese revisada no relatório” expôs um erro de estado do Streamlit: a chave de armazenamento coincidia com a chave do botão. A correção separa as duas chaves. AppTest cobre agora o clique sem exceção e a presença do parecer no módulo Relatórios; a suíte completa tem 26 testes aprovados e Ruff F passou. Requisição Gemini real segue pendente da chave, sem atribuir o resultado local ao serviço remoto.

PR #18 integrado em `bb375bfb06814a82330f53ea5f60defd52443851` após CI 46755729499 aprovado. O Streamlit foi reiniciado e o fluxo público repetido: pergunta R01, seleção do parecer sem exceção, módulo Relatórios exibindo o mesmo intervalo TATU-22 AMP00 e a origem “Síntese local”, seguido do botão de baixar PDF disponível após geração. A chamada real ao Gemini continua sem validação por ausência de `GEMINI_API_KEY`; o resultado observado no Cloud é o fallback local.

## Três abas, importação e Gemini — 2026-12-02

Esta seção atualiza o estado das afirmações históricas acima. O proprietário informou que `GEMINI_API_KEY` foi configurada nos Secrets do Streamlit. Depois da correção de leitura de `st.secrets` (PR #19) e da validação de evidências/IDs (PR #20), uma pergunta real “O que revisar primeiro?” no TATU-22 AMP00, em `geonexo.streamlit.app`, retornou **Origem: Gemini** e uma resposta qualitativa sem números ou diagnóstico inventado. A chave não foi exibida nem gravada. O fallback local continua disponível. Não há chamada remota para CSV importado.

O ZIP fornecido foi usado como especificação e referência visual, sem copiar mapas ou métricas do mockup. A nova estação tem exatamente Reconstrução, Incerteza e Produtividade, mais barra global de poço, arquivo, análise, contraste, importação e relatório. O motor científico permanece no backend; o frontend instalou a revisão `e00b2d995120455f750a157ef7a9924052f6c158`, que fornece o parser de CSV. Essa revisão passou 39 testes backend, Ruff F, compileall e CI. Ela exige cabeçalho AMP completo, DEPTH estritamente crescente, máscara explícita de ausência e limites de tamanho; não supõe dB para arquivo próprio.

Validação local do frontend: `python -m pytest -q` (31 testes), Ruff F e compileall. `python validate_app.py` percorreu 15 experimentos reais (cinco poços × três máscaras × três limiares), confirmou preservação das medições e métricas não aplicáveis em cobertura zero, abriu as três abas, analisou a lacuna natural, gerou PDF para imagem completa e lacuna natural e executou o experimento TATU-22. Saída medida: bundle `c18d1a24d48373c64ee9c64f471e9a3510178787`; TATU-22, 64 × 180, blocos 18%, seed7: 2.105 valores ocultados de 11.520. OpenCV MAE/RMSE 0,4049/0,6793 dB; CNN 1,4344/1,6283 dB. O resultado desfavorável da CNN permaneceu visível.

Inspeção no navegador local em 1280 × 800: três abas legíveis, seletor global, único gráfico inicial, 11.520 amostras/2.105 ocultadas/9.415 presentes depois da análise e quatro mapas verdadeiros. O título do Copilot, indicadores e botões foram exercitados por AppTest. A ação principal foi movida para cima do gráfico. Em 560 × 800, a barra global ficou em duas colunas, as abas ficaram legíveis e **Executar análise** coube na primeira tela.

Upload pelo navegador de CSV sintético local (8 × 180, uma célula vazia): apareceu SEAP-01 no seletor, foi escolhido automaticamente o modo lacuna natural e foram mostrados 1.440 pontos, uma ausência e 1.439 valores presentes, com unidade AMP não informada. Esse arquivo de teste não foi publicado nem enviado ao Gemini. Remoção e isolamento do arquivo foram exercitados em AppTest. A publicação da nova interface será registrada após merge e verificação no Cloud.

PR #21 integrado em `44727d38752827218aa45e37c2f8680e54fb65f8` após CI 46864548981 aprovado. A nova interface abriu automaticamente no Streamlit público. A inferência CPU de TATU-22 repetiu 2.105 ocultados, MAE/RMSE 0,4049/0,6793 dB (OpenCV) e 1,4344/1,6283 dB (CNN). Maior cobertura manteve 2.105; Mais revisão manteve 126 e deixou 1.979 em aberto, com MAE 2,3234 nos mantidos. Os quatro mapas e a revisão com 17 regiões candidatas apareceram no Cloud.

Uma pergunta Gemini nesse experimento com vários alertas excedeu o limite de 12 s e acionou o fallback local com motivo explícito. A requisição real bem-sucedida do Gemini em imagem pública completa permanece confirmada; não se afirma sucesso remoto para este experimento. A correção subsequente amplia o tempo de rede para 25 s e esclarece que a categoria `missing` de uma máscara experimental significa valor ocultado para validação, não ausência na fonte. Unidade não declarada de CSV próprio também foi corrigida no texto de limitações. A última suíte local tem 32 testes aprovados e o mesmo smoke científico de 15 experimentos; o comportamento remoto será conferido após publicar a correção.

PR #22 integrado em `26ba9f9928b3941f8916d2f6d8a28174d85d5ee0` após CI 46865435808 aprovado. O Streamlit público ainda servia o processo anterior, então foi reiniciado pelo painel do proprietário. O Cloud clonou `main`, instalou as dependências com pip após o resolvedor uv rejeitar o índice extra de PyTorch, e voltou sem erro de inicialização. Nova inferência TATU-22 exibiu 2.105 ocultados e as mesmas métricas; Produtividade mostrou **“Valor ocultado no experimento”** e **“o original verdadeiro foi guardado”** para R01. O painel de relatório publicou os botões PDF, CSV, NPZ, PNG e JSON após a geração.

No teste remoto repetido com contexto experimental, o Gemini respondeu dentro do novo tempo, porém o texto incluiu um número que não passou pela validação determinística. A interface mostrou **Origem: Síntese local** e **Motivo: Texto numérico sem validação determinística**. Esse resultado é preservado como evidência de fallback seguro; não conta como resposta Gemini validada nesse cenário. A requisição Gemini validada anteriormente usou o poço público sem lacuna simulada. Nenhuma métrica, limite científico ou peso foi ajustado para alterar a resposta.

PR #24 integrou a instrução explícita de resposta qualitativa, sem mudar os validadores ou os indicadores. CI 46867296624 e 32 testes locais passaram. Após reiniciar o app público na revisão `f6105bd84ae838e0ead8ce6ee076af65b6ceb431`, TATU-22 voltou a executar em CPU com 2.105 ocultados e rótulo experimental correto. A pergunta “O que revisar primeiro?” recebeu uma resposta do serviço, mas os IDs de evidência não satisfizeram o contrato: a interface mostrou **Origem: Síntese local** e **Motivo: Resposta sem evidências válidas**. Portanto, o Gemini remoto está comprovado no modo de imagem pública completa, enquanto no experimento padrão a síntese local continua sendo o caminho validado. A regra de evidências não foi afrouxada para melhorar a aparência da demonstração.

## Integração local U-Net v2 e frontend premium — 2026-12-02

Esta validação ocorreu somente nas branches `integration/unet-v2-jv` (backend) e `integration/premium-v2` (frontend), com Docker em 8005/8505. A `main` e o Streamlit público permaneceram no v1. O frontend inclui o Copilot da branch `feat/copilot-insights` e fixa o motor no commit científico `b7ab4596d19d48ca76611b3e4e957b0f1f951620`. O bundle v2 foi montado localmente; não existe ainda revisão imutável v2 no Hugging Face, pois o token local recebeu HTTP 401.

- Backend: 49 testes aprovados, 1 ignorado. Frontend Python: 85 aprovados. React: 15 aprovados; typecheck e build de preview/componente aprovados. AppTest premium sem exceções. Verificações de bundle, SHA, CPU, preservação de medições, importação CSV e separação dos dados constam em [VALIDATION.md do backend](https://github.com/LuisFelipeRC1/geonexo-backend/blob/integration/unet-v2-jv/VALIDATION.md).
- Navegador Edge headless contra o componente Streamlit real: TATU-22 AMP00 completo mostrou uma única imagem medida, sem reconstrução e com 11.520 medições. ANTILOPE-37 AMP09 mostrou 360 posições ausentes em 11.520 amostras; após a ação de reconstruir, 11.160 medições originais foram mantidas, 38 posições ficaram em aberto no preset Equilíbrio e MAE/RMSE permaneceram N/D. Uma observação e o estado “Em aberto” sobreviveram ao rerun. O relatório reteve ANTILOPE-37 AMP09 e gerou PDF/matrizes.
- A lacuna simulada de TATU-22 exibiu imagem original, entrada mascarada, OpenCV, interpolação bidirecional e U-Net v2. Neste recorte de 2.105 pixels ocultados, o modelo apresentou MAE 0,377 dB e RMSE 0,593 dB; são métricas locais do recorte, não os resultados do protocolo completo BOTOROSA-47. O seletor aplicou “Mais revisão” sem alterar pesos nem calibrar limiares. O Groq retornou uma resposta contextual real sobre esse recorte público; insights determinísticos já estavam visíveis antes da pergunta. Nenhum erro grave apareceu no console.
- O teste de navegador reproduzível está em `tests/browser_premium_local.py` (Selenium/Edge, dependência só do host local). Capturas reais: [imagem completa](docs/screenshots/frontend-premium/integrated-productivity.png), [lacuna natural](docs/screenshots/frontend-premium/integrated-natural.png) e [validação experimental](docs/screenshots/frontend-premium/integrated-simulated.png).

O experimento completo do JV com 506.924 pixels de BOTOROSA-47 é **relatado no artefato** e não foi reproduzido aqui: o conjunto integral necessário não estava disponível. Nenhuma métrica foi inferida desse resultado. O token Hugging Face de escrita e a aprovação visual para merge/deploy são as únicas ações pendentes do operador para esta etapa, além da definição de licença para distribuição comercial.

### Revisão visual e fluxo padrão

As alterações locais do usuário no layout de quatro painéis, zoom e janelas 32/64/240 foram preservadas. O modo premium passa a iniciar em **lacuna simulada com 240 linhas** e executa a inferência CPU automaticamente. A análise científica local desse recorte TATU-22 AMP00 tem 43.200 posições, das quais 35.092 são medidas e 8.108 foram ocultadas artificialmente; MAE e RMSE são mostrados somente porque o original foi guardado. Nos mesmos 8.108 pixels e referência, OpenCV teve MAE 0,420858 dB / RMSE 0,655020 dB / SSIM 0,583156; interpolação bidirecional 0,398787 / 0,613262 / 0,608701; U-Net v2 0,397769 / 0,621791 / 0,606957. Portanto, a v2 teve o menor MAE neste recorte, mas a interpolação teve RMSE e SSIM melhores; não há alegação de superioridade geral. Esses valores são do recorte ativo e não substituem a auditoria completa BOTOROSA-47. Ao selecionar ANTILOPE-37 AMP09, a aplicação executa a reconstrução natural e mostra quatro imagens, com 11.160 medições preservadas, 360 ausências naturais e 38 posições em aberto no preset Equilíbrio; o erro observado continua N/D. Imagem completa apresenta somente a medição, sem fabricar saídas de modelo.

O eixo horizontal foi corrigido para **índices de amostra 0–179**; o WAID não declara ângulos. Os marcadores de revisão agora seguem a geometria do PNG do intervalo, inclusive em 240 linhas. O painel de risco foi compactado. O Copilot identifica **U-Net v2 CPU** como motor científico e **Groq / openai/gpt-oss-20b** como IA de texto configurada no Docker; indicadores determinísticos aparecem antes de qualquer pergunta e são rotulados como cálculo local. Respostas locais ficam identificadas como sem IA externa. O clone `geonexo-image-observation` foi inspecionado como referência visual, sem importar suas imagens sintéticas ou métricas ilustrativas.

Verificações após esses ajustes: frontend Python **88 testes aprovados**, React **19 testes aprovados**, typecheck/build aprovados, backend **49 testes aprovados e 1 ignorado**. O teste Edge no componente Streamlit real cobriu zoom e retorno, as três telas, seleção de poço/arquivo, comparação simulada, lacuna natural, relatório PDF, observação e estado de revisão, política “Mais revisão” e resposta contextual Groq. Nenhum erro grave apareceu no console. O script reproduzível e as capturas estão em `tests/browser_premium_local.py` e `docs/screenshots/frontend-premium/`. O Streamlit público e as branches `main` permanecem sem alteração nesta etapa.

### Ambiente local preparado para validação do operador (02/12/2026)

O container integrado em `127.0.0.1:8505` foi reiniciado com `COPILOT_PROVIDER=gemini`; a chamada real ao endpoint OpenAI compatível retornou `model=gemini-3.1-flash-lite` e `OK.` para uma pergunta neutra, sem dados industriais. O teste Edge completo foi repetido e passou com resposta contextual identificada como **“Interpretação da IA · Gemini”**, incluindo imagens simuladas e naturais, imagem completa única, zoom, revisão, PDF, preset e viewport de notebook sem erro grave no console. A rodada Groq acima permanece documentada como evidência histórica, não como configuração atual. O backend v2 em `127.0.0.1:8005` respondeu `status=ok`, `model_available=true` e anunciou `geonexo-unet-v2` em CPU. Ambos os containers montam `geonexo-backend/models` com `RW=false`. O arquivo local de pesos continua com SHA-256 `3f1d8db0c0813059884eebad46c9b626409510b9173e9a350f72767622c21df2`; não existe revisão v2 no Hub. O operador pediu confirmação expressa dos direitos de distribuição antes de qualquer upload; merge e deploy público também dependem da validação visual e funcional dele. Não houve upload, merge nem deploy nesta rodada.

### Ajuste solicitado para a validação local

O operador selecionou novamente Groq para o Docker integrado. O container `8505` foi reiniciado com `COPILOT_PROVIDER=groq` e `GROQ_MODEL=openai/gpt-oss-20b`; uma chamada neutra real retornou `model=openai/gpt-oss-20b` e `OK.`. Gemini continua disponível por configuração explícita e a síntese local permanece como fallback. A seção anterior registra a validação histórica com Gemini, não a configuração atual. O bundle v2 segue local em montagem somente leitura. A prova cilíndrica 3D é isolada no frontend e não altera o motor, os pesos ou as três telas.

### Prévia 3D e pré-publicação dos artefatos

A prévia Plotly usa o snapshot WAID/U-Net v2 ativo. Em coordenadas de **apresentação**, o raio é 1, a posição circular distribui índices de amostra e a altura usa índices de linha com proporção visual 1:1:1,8. Nenhuma dimensão, ângulo físico, orientação ou estrutura geológica é inferida. A textura conserva cada medição de entrada, coloca somente estimativas aceitas do resultado revisado e mantém abstinências sem valor. As outras camadas projetam as máscaras `estimated_mask` e `abstained_mask`, o `risk_db` em dB e os alertas candidatos já calculados. O risco não é probabilidade. A ação abre um diálogo na tela Reconstrução; o número de telas continua três.

Na imagem Docker final, `tests/browser_cylinder_local.py` abriu a prévia com matriz real de TATU-22, confirmou Plotly com rotação orbital e zoom por roda habilitados, alternou reconstruções e risco, exibiu alertas, fechou o diálogo e manteve as três telas sem erro grave no console. A captura está em [cylinder-preview.png](docs/screenshots/frontend-premium/cylinder-preview.png). A regressão completa `tests/browser_premium_local.py` passou novamente com **Groq**: modos completo/simulado/natural, zoom 2D, revisão, PDF, política, resposta contextual e viewport de notebook. Python frontend **91 testes aprovados**, React **20 testes aprovados**, typecheck/build e compileall aprovados; backend **49 aprovados e 1 ignorado**. A visualização 3D não recalcula métricas nem altera inferência.

A nova credencial fine-grained local foi reconhecida sem exposição do token. Não há variável de ambiente antiga sobrescrevendo-a; `whoami` confirma `LuisFelipeRC`, `repo.write` restrito ao Model Repo e token ativo `geonexo-v2-upload`. Os três artefatos v2 foram relidos, seus SHA-256 conferidos e os pesos carregados com `weights_only=True` em CPU. A consulta **anônima** ao Hub ainda mostra apenas o v1 na revisão `c18d1a24d48373c64ee9c64f471e9a3510178787`. Nenhum upload foi realizado: o operador exige confirmação expressa dos direitos de distribuição antes disso. A configuração v2 futura fica preparada com repositório, nome do arquivo e revisão imutável explícitos; o SHA da revisão e o teste de download anônimo do v2 só poderão ser registrados após o upload autorizado. A `main`, o Streamlit público e os pesos v1 permanecem inalterados.
## Consolidação local do v2 — 2026-12-03

Esta seção substitui as indicações históricas acima de que o bundle v2 ainda seria local ou aguardaria autorização. Após a confirmação dos direitos pela equipe, o bundle v2 foi publicado em `LuisFelipeRC/geonexo-models` na revisão imutável `d6bc009d92e2ecd4c0bc56b7123838268954cfc1`. O download anônimo dos três artefatos, os respectivos SHA-256, o carregamento em CPU e a preservação das medições originais foram validados. Os arquivos do v1 permaneceram idênticos no Hub. A aplicação pública continua selecionando v1 e interface clássica por padrão; esta validação é do Docker integrado, sem deploy público.

Antes da limpeza, foi revisada e preservada a alteração recente do operador no Copilot (`bdcbb9e`, equivalente ao commit `98acec1` já incorporado à `main`). Os PRs #27 (frontend) e #16 (backend) já tinham sido incorporados à `main` pelo operador quando esta rodada começou. As branches `release/v2-finalization` e `release/v2-publication` partiram da integração existente e receberam a `main` atual; não houve merge dessas branches na `main`.

Na ponte premium, a mesma imagem PNG da reconstrução bruta é reutilizada nas duas chaves equivalentes do contrato, evitando uma renderização duplicada. Quando não há posição em aberto, a imagem totalmente vazia da camada de abstenção deixa de ser codificada. A limpeza do contexto Docker exclui testes, capturas e fontes React já compiladas da imagem de runtime. O componente compilado continua incluído. Não foram alterados pesos, máscaras, limiares, métricas nem cálculos científicos. A imagem final `geonexo-frontend-premium:local` mede aproximadamente 3,39 GB; a maior parte do tamanho vem das dependências de inferência em CPU, portanto a otimização reduz trabalho redundante sem tornar a imagem pequena.

Depois da reconstrução da imagem, `geonexo-integrated-frontend` em `http://127.0.0.1:8505` e `geonexo-v2-api-b7ab459` em `http://127.0.0.1:8005` iniciaram sem volumes montados e com a revisão HF acima. `/_stcore/health` respondeu 200, `/health` respondeu `model_available=true`, e `/api/v1/models` informou `geonexo-unet-v2`, CPU e a revisão correta. O frontend está configurado para `COPILOT_PROVIDER=groq` e `GROQ_MODEL=openai/gpt-oss-20b`; Gemini permanece configurável. No último teste de navegador, uma tentativa Groq encontrou `connection_error` após duas tentativas e a interface identificou corretamente a síntese local. Assim, esta rodada comprova o fallback, não uma nova resposta remota Groq.

Testes após as alterações: frontend Python **93 aprovados**; React **21 aprovados**; typecheck, build e compileall aprovados; backend **49 aprovados e 1 ignorado**. `tests/browser_cylinder_local.py` passou com rotação orbital, zoom, camadas de reconstrução/risco e retorno às três telas, sem erros graves no console. `tests/browser_premium_local.py` passou no modo simulado padrão, zoom e fechamento, imagem completa sem reconstrução inventada, lacuna natural, revisão, relatório/PDF com intervalo preservado, política de incerteza, Copilot com fallback e viewport de notebook, sem erros graves. A comparação ampla de BOTOROSA-47 informada por João Victor continua apenas documentada; não foi reproduzida nesta máquina.
## Ativação premium/v2 autorizada — validação local de 2026-12-03

O operador autorizou expressamente a ativação pública da interface premium e do U-Net v2, com revisão HF imutável `d6bc009d92e2ecd4c0bc56b7123838268954cfc1`. A `main` consultada já continha as três telas premium e a prévia 3D dos PRs anteriores, mas `app.py` ainda abria a interface clássica e `runtime.py` ainda selecionava o v1 por padrão. Esta alteração passa a abrir premium/v2 por padrão. Após o primeiro deploy, o Streamlit ainda servia v1 por configuração antiga; por isso o perfil padrão `GEONEXO_MODEL_PROFILE=v2` fixa arquivo e revisão e ignora as configurações legadas. O rollback é explícito com `GEONEXO_MODEL_PROFILE=v1`; `GEONEXO_PREMIUM=0` também retorna à interface clássica. O seletor Visão 2D/Visão 3D fica dentro de Reconstrução; 2D é a visualização inicial e 3D abre a mesma análise em diálogo esquemático, sem quarta tela.

Validação anterior à publicação: **94 testes Python aprovados**, **21 testes React aprovados**, TypeScript/Vite build e Docker build aprovados. No Docker recém-criado, sem volumes e sem variáveis de modelo, `runtime.model_config()` selecionou o repositório público, o SHA fixado e `geonexo_unet_v2.pt`; o diretório de cache contém o snapshot desse SHA. `tests/browser_cylinder_local.py` percorreu seletor, rotação orbital, zoom, camadas de reconstrução e risco, retorno a 2D e ausência de erros graves de console. A captura visual atualizada mostra o seletor e o diálogo 3D com explicação da geometria. `tests/browser_premium_local.py` passou no fluxo completo: comparação simulada, zoom 2D, imagem completa, lacuna natural, revisão, PDF do mesmo intervalo, incerteza, Copilot e viewport de notebook.

Na **primeira** execução do teste completo em container vazio, o recorte natural AMP09 ainda não estava disponível após a espera original de 20 s: o arquivo WAID público estava sendo baixado. O arquivo apareceu no cache e a segunda execução passou. O teste de navegador agora admite até 90 s para a primeira carga. Isso é uma limitação de latência de cache frio, não uma validação de inferência falhada. A chamada Groq dessa rodada também caiu para síntese local por erro de conexão; a interface identificou a origem corretamente. A publicação pública só deve ser considerada validada depois de verificar o Streamlit atualizado em navegador.
