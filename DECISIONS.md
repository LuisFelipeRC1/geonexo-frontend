# Decisões da plataforma operacional

## Infraestrutura e divisão de responsabilidades

Manter Streamlit Community Cloud, Hub público e inferência CPU integrada. Migrar de framework não é necessário para os fluxos implementados. O backend é a única fonte de algoritmos, métricas, máscaras e scores; o frontend organiza o trabalho, guarda notas de sessão e produz documentos. Sem alteração no contrato HTTP v1; integração direta no pacote fixado.

## Organização e identidade

Sete módulos operacionais com CSS comum, tipografia gratuita de sistema e paleta verde institucional. Sem banner promocional, roteiro, equipe ou competição na UI. Indicadores de status não afirmam precisão. O acervo separa poço, arquivo auditado e recorte disponível; não promete processar toda a extensão.

## Rastreabilidade e estado

Snapshot tem identificador derivado de poço/arquivo, hash da matriz original/profundidade, parâmetros, versão SHA do modelo e escala visual. Captura da criação em UTC, até seis inspeções por sessão. Notas são vinculadas a analysis_id + region_id; mudar política/modelo/contraste produz snapshot distinto. A fila agrupa linhas contíguas para ausência/abstenção e preserva detector local; não faz segmentação geológica. Uma revisão manual não muda valores.

Cache limita oito resultados e 30 minutos por função; contraste, zoom e política reaproveitam previsões. Página inicial, acervo e imagens completas não carregam pesos. Sessão não é banco de dados: encerrá-la pode perder notas. Exportar é obrigatório para preservação local do trabalho.

## Visualização e exportação

Dois painéis ligados por eixos e coloraxis na estação, quatro na comparação detalhada/validação. Restaurar muda uirevision e chave. Escala completa ou percentis P2–P98 apenas visual, com saturação informada. Erro e divergência usam escalas próprias.

ReportLab e Pillow geram PDF/PNG gratuitamente no processo; sem conversor pago ou browser remoto. PDF contém fonte/revisão, modelo, parâmetros, integridade, imagens, candidatos, notas e limites. CSV/NPZ mantêm matrizes e máscaras; ausências ficam vazias/NaN. JSON usa null, sem NaN inválido. CSV da fila neutraliza fórmulas em texto do usuário. Exportações preparadas são invalidadas quando as notas mudam. Arquivos fonte não são sobrescritos.

## Evolução científica e produto

V1 preservado: campo receptivo 7×7, perda de textura, desempenho misto e sinal não calibrado. Métricas pós-política usam os mesmos pixels nos métodos; cobertura zero é não aplicável. Nenhum ajuste oportunista de sinal/limiar. Uma arquitetura futura exige carregador e pré-processamento compatíveis. A aplicação rejeita arquitetura desconhecida, identifica cada resultado por versão e oferece exportação reproduzível para futura comparação. Não existe segundo modelo compatível publicado para inventar comparativos.

Sem alegação de economia, precisão operacional, certificação ou valor financeiro comprovado. Uso industrial privado, autenticação e histórico persistente exigem evolução própria. O código GeoNexo está sob [MIT](LICENSE); os dados WAID e os pesos publicados mantêm CC BY 4.0.

Inspeções anotadas não são descartadas automaticamente pelo limite de seis snapshots. Exporte e use Gerenciar memória da sessão em Relatórios quando necessário. A proteção não substitui persistência: encerrar a sessão ainda pode perder dados.


## Estação adaptativa e navegação compacta

Ausência é obtida da matriz do intervalo efetivo. Sem lacunas, a estação apresenta uma imagem e não oferece reconstrução/limiar. Lacunas naturais são destacadas antes da inferência, acionada explicitamente; somente depois há comparação e política. Experimentos artificiais permanecem em Validação. station_presentation.py monta figuras a partir do snapshot, sem reproduzir algoritmos do motor.

Poço, arquivo e intervalo são seletores primários; parâmetros de linha/DEPTH ficam em Ajustar e camadas/contraste/política em Visualização e parâmetros. Revisão e exportação recebem analysis_id explícito e seletor próprio por módulo, impedindo que a escolha anterior de outro relatório substitua o intervalo enviado. reconstruction_performed diferencia inspeção de reconstrução em JSON e PDF; inspeções completas não duplicam a imagem no relatório.

Menu lateral mantém os controles radio nativos e seus nomes acessíveis, com numeração, destaque de seleção e foco, rótulos completos, identidade GeoNexo e status compacto. O CSS é de apresentação e não muda regras científicas.
