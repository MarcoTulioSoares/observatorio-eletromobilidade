# Relatório de validação do painel

Gerado em 23/11/2026 19:48.

| Código | Regra | Severidade | Situação | Detalhe |
|---|---|---|---|---|
| R00 | Tipos, domínios e unicidade da chave (pandera) | erro | aprovada |  |
| R01 | Chave UF-ano única | erro | aprovada | 0 linha(s) duplicada(s) |
| R02 | Painel completo: 27 UFs em todos os anos | erro | aprovada | 540 linhas para 540 esperadas |
| R03 | VEs não excedem o total licenciado | erro | aprovada | 0 caso(s) |
| R04 | Participação de mercado presente em todo o período do modelo | erro | aprovada | 0 ausente(s) |
| R05 | Recarga só existe a partir de 2021 | erro | aprovada | 0 valor(es) antes de 2021: indício de desalinhamento |
| R06 | Densidade de recarga entre 0 e 50 pontos por 100 km² | erro | aprovada | 0 valor(es) fora da faixa: indício de variável trocada (ex.: densidade de VEs) |
| R07 | Soma das UFs igual ao total nacional de recarga | erro | aprovada | anos divergentes: nenhum |
| R08 | DIPVA preenchida (0 ou 1) em todo o período do modelo | erro | aprovada | 0 ausente(s) |
| R09 | Razão de custo elétrico/combustão entre 0,05 e 2 | erro | aprovada | 0 fora da faixa |
| R10 | PIB per capita sem saltos anuais incompatíveis (−25% a +35%) | erro | **FALHOU** | 15 salto(s) em 2022 (15 UFs): padrão de mudança de escala (ex.: nível → logaritmo) |
| R11 | Anos com licenciamento parcial ficam fora do modelo | alerta | aprovada | anos parciais: [2025] |
| R12 | Proxy de 2025 não supera em mais de 20% a contagem observada de 2026 | alerta | atenção | 3 UF(s): a proxy superestima onde há mais VEs |

## R10: exemplos

```
sigla  ano    pib_pc   var
   AM 2022 10.513987 -26.9
   DF 2022 11.667473 -73.0
   ES 2022 10.770987 -49.1
   GO 2022 10.717878 -38.6
   MG 2022 10.695280 -42.8
   MS 2022 11.008165 -52.9
   MT 2022 11.153948 -63.5
   PA 2022 10.278322 -26.5
   PR 2022 10.891354 -50.8
   RJ 2022 11.182336 -55.9
   RO 2022 10.651312 -28.8
   RS 2022 10.907038 -53.9
```

## R12: exemplos

```
sigla  pontos_recarga_proxy  pontos_recarga_obs
   DF                1257.0                 821
   ES                 470.0                 389
   MS                 208.0                 155
```

## Conferência com a base usada no Stata (aba 2018-2025)

Diferenças entre o painel gerado pelo pipeline e a base consolidada, por variável (2018–2024):

| variavel_base   | variavel_pipeline   |   comparadas |   diferentes |   maior_diferenca |
|:----------------|:--------------------|-------------:|-------------:|------------------:|
| FTV             | veiculos_total      |          189 |            0 |                 0 |
| FTVEs           | ves                 |          189 |            0 |                 0 |
| MKTSVEs         | mktsves             |          189 |            0 |                 0 |
| DIPVA           | dipva               |          189 |            0 |                 0 |
| PIB_pc          | pib_pc              |          189 |            0 |                 0 |
