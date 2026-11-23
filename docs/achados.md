# Achados do pipeline sobre a base atual

Resultado da primeira execução completa (16/11/2026). O painel gerado bate com a aba `2018-2025` da base
usada no Stata em todas as 189 observações de licenciamentos, VEs, participação de mercado, DIPVA e PIB per capita.
As diferenças estão nas variáveis que eram montadas fora da base.

## 1. PIB per capita em duas escalas (regra R10: falhou)

Na aba `2018-2025`, o PIB per capita de 2018–2021 está em nível (ex.: DF 43,3 em 2021) e o de 2022–2024
está em **logaritmo** (DF 11,67 em 2022, que é ln de cerca de R$ 117 mil). O modelo então tira o log de novo.
A queda artificial em 2022, justamente quando a participação dos VEs dispara, explica o coeficiente negativo e
significativo da renda nas versões 1 e 2 do artigo.

**Correção:** baixar a tabela 5938 do SIDRA/IBGE (PIB per capita por UF) e colocá-la em `dados/bruto`.
Até lá, a renda deve ser lida como não confiável.

## 2. Recarga desalinhada no Stata (versão 2)

O pipeline une a recarga pela chave `sigla` + `ano`. A amostra do modelo principal fica em 2021–2024, com
107 observações; uma não tem razão de custo. Na versão 2, havia 116 observações e anos de 2019 e 2020,
o que só é possível com a coluna deslocada. O teste `test_defeito_v2_recarga_colada_por_posicao_e_detectado`
reproduz esse defeito e mostra que a regra R05 o detecta.

## 3. Razão de custo com valor implausível no artigo

Calculada pelo pipeline em R$/km dos dois lados (tarifa da ANEEL convertida de R$/MWh para R$/kWh), a razão
custo elétrico ÷ custo combustão fica entre 0,12 e 0,31, com média de 0,21: rodar com o elétrico custa
cerca de 1/5 do combustível. A média de 18,99 do artigo é incompatível com qualquer uma das duas direções da
razão e sugere mistura de unidades.

## 4. A proxy de recarga superestima onde há mais VEs (regra R12: alerta)

Em 2025, a proxy atribui ao DF 1.257 pontos, contra 821 contados em 2026; ES e MS também ficam mais de 20%
acima. É a evidência direta de que a proxy concentra pontos onde já há mais VEs.

Os valores de 2021–2024 são idênticos aos do script legado `fill_charging_points.py`. Os de 2025 diferem porque
os licenciamentos de 2025 na base são parciais (jan–abr).

## 5. DIPVA difere entre as planilhas do projeto

A aba `DIPVA` da base usada no Stata codifica MA e RS com incentivo desde 2006, CE de 2021 a 2025, RJ desde 2023
e RR em 2024. A coluna `DIPVA` de `Licenciamento_Veiculos_Brasil_2006_2026.xlsx`, usada no Quadro 1 do TCC 2, é
diferente. O pipeline usa a aba `DIPVA` da base do Stata. O Quadro 1 do TCC precisa ser atualizado.

## Resultados do modelo com os dados alinhados

Saída de `dados/final/resultados_modelo.csv`. A razão de custo é a do pipeline, e o PIB é o da base, com o
problema do item 1.

| Modelo | Erro-padrão | Variável | Coef. | EP | p | N | Anos |
|---|---|---|---|---|---|---|---|
| principal | cluster | dipva | 0,01665 | 0,00621 | 0,009 | 107 | 2021-2024 |
| principal | cluster | ln_pib_pc | -0,00156 | 0,00424 | 0,714 | 107 | 2021-2024 |
| principal | cluster | ln_razao_custo | 0,01091 | 0,02242 | 0,628 | 107 | 2021-2024 |
| principal | cluster | dens_recarga | 0,00938 | 0,00048 | 0,000 | 107 | 2021-2024 |
| principal | driscoll_kraay | dipva | 0,01665 | 0,00094 | 0,000 | 107 | 2021-2024 |
| principal | driscoll_kraay | dens_recarga | 0,00938 | 0,00065 | 0,000 | 107 | 2021-2024 |
| recarga_defasada | cluster | dipva | 0,01517 | 0,00610 | 0,016 | 80 | 2022-2024 |
| recarga_defasada | cluster | lag_dens_recarga | 0,03490 | 0,00160 | 0,000 | 80 | 2022-2024 |
| sem_recarga | cluster | dipva | 0,01915 | 0,00580 | 0,001 | 188 | 2018-2024 |
| sem_pib | cluster | dipva | 0,01658 | 0,00624 | 0,010 | 107 | 2021-2024 |

O efeito do IPVA fica entre 1,5 e 1,9 p.p. em todas as especificações. A renda deixa de ser significativa
quando a recarga está alinhada. O R² *within* do linearmodels exclui os efeitos de ano e por isso é menor
que o do Stata; os coeficientes são os mesmos.
