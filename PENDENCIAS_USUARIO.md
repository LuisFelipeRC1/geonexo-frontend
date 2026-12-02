# Intervenções humanas indispensáveis

## Consolidação do código — 02/12/2026

Os PRs #26 (Copilot) e #27 (integração premium/v2) foram incorporados à `main`, preservando os commits originais. Merge de integração: `f9185e913e2e16ecc483917f34f910889b024b64`. A interface Streamlit clássica e o modelo v1 permanecem como padrão; o merge não ativa o v2 nem a interface premium. O ambiente público pode receber automaticamente o código atualizado da main; a ativação premium/v2 e seu smoke test no Cloud continuam pendentes.

## Pendências reais

- **Direitos dos artefatos v2:** confirmar expressamente os direitos de distribuição dos pesos, metadados e métricas antes de qualquer upload ao Hugging Face. A credencial fine-grained já foi autenticada e teve o escopo de escrita restrito ao Model Repo verificado, conforme o relatório local. A licença comercial do código GeoNexo será decidida com a equipe.
- **Publicação dos pesos:** após autorização, preservar v1, publicar os três artefatos v2, registrar revisão SHA imutável, validar download anônimo e inferência CPU sem montagem local e ajustar o pin.
- **Ativação:** concluir a revisão visual/funcional do Docker integrado, decidir sobre o uso da prévia cilíndrica, preparar o bundle React estático para o Cloud e autorizar explicitamente a ativação premium/v2 no Streamlit. Manter o caminho de rollback v1. Não registrar credenciais no Git.
- **Validação:** os testes locais e CI anteriores ao merge estão registrados em VALIDATION.md; conferir CI da main, rebuild limpo e smoke público antes da ativação. O protocolo amplo BOTOROSA-47 ainda não foi reproduzido integralmente de forma independente.

Orçamento: R$ 0,00.
