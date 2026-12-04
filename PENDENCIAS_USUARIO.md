# Intervenções humanas indispensáveis

O Streamlit público usava a interface premium e o U-Net v2 na revisão imutável `d6bc009d92e2ecd4c0bc56b7123838268954cfc1` na última verificação funcional. O 2D é padrão e o 3D está integrado em Reconstrução. O v1 permanece disponível pelo perfil `GEONEXO_MODEL_PROFILE=v1`.

O código deste repositório está sob [MIT](LICENSE), conforme decisão informada em 2026-12-04. Dados WAID e pesos v2 permanecem sob CC BY 4.0. Nenhuma intervenção humana é necessária para aplicar esta licença ao repositório.

- **Acesso de leitura ao backend privado:** em 2026-12-04, o CI do frontend falhou em `pip install -r requirements-dev.txt` porque `geonexo-backend` está privado e o runner não conseguiu clonar o commit fixado (`could not read Username`). Uma instalação limpa no Streamlit também precisa ler esse repositório. Decidir entre manter o backend privado e configurar credenciais de leitura restritas nos ambientes de build/deploy, ou torná-lo público. Não compartilhar token no chat nem gravá-lo em `requirements.txt`. Após a decisão, repetir CI e uma inicialização limpa do Streamlit antes de considerar a publicação validada.
