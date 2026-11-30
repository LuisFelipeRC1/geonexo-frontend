# Dados WAID e atribuição

O runtime científico do backend baixa as primeiras 240 linhas de `AMP00.csv` para cinco poços do [repositório Petrobras WAID](https://github.com/petrobras/waid), da revisão fixada `f8926d060cac24cdee37563546db85daf06a2859`; cada amostra mede 240 × 180. O dataset WAID declara licença [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); atribuição: Petrobras, Wellbore Acoustic Image Database (WAID), arquivos WAID `*_AMP00.csv`.

O arquivo de origem usa `;` como separador, vírgula decimal, profundidade na primeira coluna e 180 amostras azimutais nas colunas seguintes. `-9999` é convertido em NaN como sentinela de ausência; não é considerado uma medida. A UI distingue amostras medidas de lacunas artificiais usando os objetos de domínio do runtime compartilhado.

Os CSVs são armazenados no cache local do runtime e não são adicionados ao repositório frontend. A amostra é demonstrativa e não representa todos os poços nem autoriza decisão operacional.
