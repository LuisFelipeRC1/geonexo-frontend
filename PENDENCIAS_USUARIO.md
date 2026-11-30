# Pendências do usuário

## Publicação das duas aplicações

**Status:** aguardando configuração de conta/provedor pelo usuário. Não fiz assinatura, compra ou publicação externa.

Para a demo pública sem login, o frontend precisa de um serviço Streamlit e uma URL pública do backend. A API e o frontend já rodam localmente e passaram pela integração HTTP; a hospedagem do backend também precisa de CPU e de acesso ao artefato de pesos. As limitações de provedor e a configuração de backend estão detalhadas em [`geonexo-backend/PENDENCIAS_USUARIO.md`](../geonexo-backend/PENDENCIAS_USUARIO.md).

**Intervenção indispensável:** conectar/autorizar contas nos provedores escolhidos e, caso qualquer alternativa gere custo, confirmar explicitamente antes de contratar. Não envie tokens ou senhas no chat; use secrets do provedor. Depois da configuração, posso ligar `GEONEXO_API_URL`, CORS e testar a demo sem login.

**Alternativa sem publicação:** rodar os dois serviços localmente conforme os READMEs. Nenhuma outra intervenção humana é necessária para usar o MVP local.
