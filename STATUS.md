# Status — ambiente operacional

> Registro cronológico iniciado em 2026-12-01. Para o estado atual da `main` (interface premium, V2 e contrato de dados), leia [AI_CONTEXT.md](AI_CONTEXT.md) e [README.md](README.md); referências a branches e pendências abaixo pertencem às rodadas descritas.

Atualizado em 2026-12-01. Desenvolvimento na branch `feat/professional-workspace`; motor parceiro em `feat/inspection-workflow`, PR backend #14 integrado após CI.

Implementados P0: design consistente, sete módulos funcionais, central de operações com escopo auditado, acervo pesquisável, estação com integridade e camadas, revisão categorizada. Implementados P1: notas/situações de sessão, PDF, CSV, JSON, NPZ, PNG, snapshots por revisão e validação científica reorganizada.

Persistência limitada à sessão, até seis inspeções; exportações sob demanda. Sem histórico inventado, clientes, ganhos econômicos ou percentuais de confiança. V1, treinamento e resultados científicos preservados. Serviços gratuitos; nenhuma API hospedada separadamente.

Validação local: 30 testes backend e 16 frontend passaram, Ruff e compileall passaram; AppTest real percorreu sete módulos e 15 experimentos × três limiares. Mudança de contraste/política reutilizou uma única inferência natural. PDF renderizado em três páginas e conferido; download pelo navegador produziu quatro páginas para o caso com 99 abstidos, com observação e ID verificados.

Navegador Docker: overview, reconstrução natural (261 mantidos/99 em aberto), comparação com arraste sincronizado, reset, revisão, nota salva e PDF baixado. Layout conferido em 1440×1000 e 1280×800.

PR frontend #14 integrado em 3302238 após CI aprovado; backend #14 integrado em 83b7f2d. Publicação pública validada em https://geonexo.streamlit.app/. Nenhuma issue encerrada.

Proteção de notas: ao atingir seis snapshots, apenas inspeções sem observações salvas podem ser substituídas automaticamente. Quando todas têm notas, a nova captura é bloqueada com orientação para exportar/remover em Relatórios. Teste específico preserva as anotações. IDs e relatórios incluem revisão do motor e versões de Python/NumPy/PyTorch para rastreabilidade.

Smoke público concluído: inspeção 31948ae13577602d, Python 3.14.10, PyTorch 2.15.0+cpu. CSV baixado contém 11.520 posições: 11.160 medidas preservadas, 261 estimativas e 99 ausentes. PDF de quatro páginas e JSON identificam o modelo c18d1a24d483 e motor 7e699bd. Nenhum serviço pago.


Revisão de usabilidade em fix/adaptive-station-navigation: estação adaptativa, seleção compacta, contexto explícito entre módulos, relatório sem imagem duplicada quando não há reconstrução e menu lateral redesenhado. 21 testes frontend e 30 backend aprovados; AppTest real 18,22 s; navegador Docker 1280×800 validou os três fluxos e contexto. V1/limiares preservados; publicação pendente de CI e smoke público.


Revisão adaptativa publicada: PR #15, merge 14e000a, CI aprovado. Reinício do Cloud pelo painel autenticado concluiu a atualização da apresentação. Menu novo e imagem única TATU-22 observados publicamente; reconstrução natural em CPU e contexto de relatório/JSON conferidos (31948ae13577602d, 261 mantidos/99 em aberto). Nenhuma intervenção humana nova ou serviço pago.
