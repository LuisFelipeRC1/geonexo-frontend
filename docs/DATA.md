# Dados WAID e atribuição

Os dados WAID são mantidos e ingeridos exclusivamente pelo backend. O serviço fornece as primeiras 240 linhas de `AMP00.csv` para cinco poços no [repositório Petrobras WAID](https://github.com/petrobras/waid), branch `main`, obtidas em 2026-11-30: cada amostra mede 240 × 180. O dataset WAID declara licença [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); atribuição: Petrobras, Wellbore Acoustic Image Database (WAID), arquivos WAID `*_AMP00.csv`.

O arquivo de origem usa `;` como separador, vírgula decimal, profundidade na primeira coluna e 180 amostras azimutais nas colunas seguintes. `-9999` é convertido em `null` como sentinela de ausência; não é considerado uma medida. A UI distingue amostras medidas de lacunas artificiais usando o contrato da API.

Para ingestão e script de download, consulte `docs/DATA.md` do backend. A amostra é demonstrativa e não representa todos os poços nem autoriza decisão operacional.
