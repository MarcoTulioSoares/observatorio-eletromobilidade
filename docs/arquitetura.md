# Arquitetura do pipeline

## Visão geral

```mermaid
flowchart LR
  subgraph B[Camada bruta · dados/bruto]
    B1[Base consolidada ABVE/Renavam<br>licenciamentos, DIPVA, PIB, população]
    B2[ANP<br>preços semanais]
    B3[ANEEL<br>tarifas por subgrupo]
    B4[IBGE<br>área territorial]
    B5[ABVE Data<br>recarga 2026 e totais nacionais]
    B6[Consumo por categoria<br>Inmetro, EPE, ICCT]
    M[(MANIFESTO.csv<br>SHA-256 de cada arquivo)]
  end
  subgraph I[Camada intermediária · dados/intermediario]
    I1[licenciamentos.parquet]
    I2[precos_combustiveis.parquet]
    I3[tarifas_energia.parquet]
    I4[dipva, pib, populacao, area]
  end
  subgraph V[Variáveis]
    V1[participação de mercado]
    V2[razão de custo por km]
    V3[recarga: proxy + densidade]
  end
  P[Integração por chave<br>sigla + ano]
  Q{Validação<br>13 regras}
  subgraph F[Camada final · dados/final]
    F1[painel .csv .parquet .dta]
    F2[relatorio_validacao.md]
    F3[resultados_modelo.csv]
  end
  S[site/index.html]

  M -. confere .-> B
  B1 --> I1 & I4
  B2 --> I2
  B3 --> I3
  B4 --> I4
  I1 --> V1 & V2 & V3
  I2 & I3 & B6 --> V2
  B5 --> V3
  V1 & V2 & V3 & I4 --> P --> Q --> F1 & F2
  F1 --> F3
  F1 --> S
```

## Módulos

| Módulo | Responsabilidade |
|---|---|
| `config.py` | Caminhos, recorte temporal e todas as premissas numéricas (pesos de tarifa, faixas de validação) |
| `ufs.py` | Catálogo das 27 UFs e normalização de nomes/siglas; é a chave de todas as junções |
| `manifesto.py` | Hash SHA-256 dos arquivos brutos; o pipeline para se algum mudar sem registro |
| `fontes/base_abve.py` | Extração de licenciamentos (por categoria e combustível), DIPVA, PIB per capita e população |
| `fontes/precos_energia.py` | Preços da ANP (média anual da série semanal), tarifas da ANEEL e tabela de consumo |
| `fontes/territorio_recarga.py` | Área do IBGE, recarga observada (2026), totais nacionais e a proxy estadual 2021–2025 |
| `variaveis.py` | Participação de mercado, densidade de recarga e razão de custo por km |
| `integracao.py` | Monta o painel UF × ano com `merge(..., validate=...)` e calcula a defasagem pela chave |
| `validacao.py` | Esquema pandera e regras de negócio com severidade (erro ou alerta) |
| `conferencia.py` | Compara o painel com a base usada no Stata |
| `estimacao.py` | Efeitos fixos de UF e de ano (linearmodels), erros por cluster e de Driscoll-Kraay |
| `saidas.py` | Grava painel (CSV, Parquet, Stata), relatório, resultados e gera o site |
| `pipeline.py` | Orquestra as etapas; `--estrito` faz o processo falhar se uma regra de erro falhar |

## Decisões de projeto

1. **Arquivos brutos imutáveis.** Nada em `dados/bruto` é editado à mão. Fontes sem API são baixadas manualmente e registradas no manifesto com hash, data e origem.
2. **Junção por chave, nunca por posição.** Toda junção usa `sigla` + `ano` e declara a cardinalidade esperada (`one_to_one`, `many_to_one`). A cópia por posição causou o defeito da versão 2 do artigo.
3. **Defasagem calculada pela chave.** `lag_dens_recarga` do ano *t* é o valor de *t − 1* da mesma UF; não depende da ordem das linhas.
4. **Premissas centralizadas.** Toda constante do estudo fica em `config.py` ou em um CSV de `dados/bruto`, com fonte.
5. **Camadas descartáveis.** As camadas intermediária e final podem ser apagadas e recriadas a qualquer momento (`--refazer`).
6. **Validação como etapa do processo.** As regras rodam a cada execução e no CI; um defeito conhecido vira teste automatizado.
7. **Uma única fonte para o site.** Os dados do site são gerados pelo pipeline, não montados à mão.
