# Observatório da Eletromobilidade: pipeline de dados

Pipeline reprodutível que constrói, valida e analisa o painel de adoção de veículos elétricos nas 27 unidades
da federação brasileiras. Parte do Trabalho de Conclusão de Curso em Engenharia de Software (FCTE/UnB) de
Marco Tulio Soares de Deus.

Com um comando, o pipeline:

1. confere a integridade dos arquivos brutos (hash SHA-256);
2. extrai e padroniza cada fonte (Renavam/ANFAVEA, ANP, ANEEL, IBGE, ABVE Data, legislações de IPVA);
3. calcula as variáveis do modelo (participação de mercado, razão de custo por km, densidade de recarga);
4. integra tudo por UF e ano, sempre pela chave;
5. valida o painel com 13 regras de qualidade;
6. grava o painel em CSV, Parquet e Stata (`.dta`);
7. estima o modelo de efeitos fixos (erros por cluster e de Driscoll-Kraay);
8. gera o site do Observatório (`site/index.html`).

## Antes do primeiro commit

Dois arquivos não puderam ser gravados direto no lugar e estão em `infra/`. Mova-os assim:

- `infra/ci.yml` → `.github/workflows/ci.yml`
- `infra/Makefile.txt` → `Makefile`

## Como rodar

Requer Python 3.11 ou superior.

```bash
python -m pip install -e ".[dev]"
python -m eletromob              # roda tudo (cerca de 30 s do zero)
python -m eletromob --estrito    # falha se alguma regra de erro for reprovada
python -m pytest                 # 23 testes; cobertura de 94%
```

As saídas ficam em `dados/final/`:

| Arquivo | Conteúdo |
|---|---|
| `painel_estado_ano.dta` | Painel para o Stata (nomes de variáveis compatíveis com o do artigo) |
| `painel_estado_ano.csv` / `.parquet` | Mesmo painel em formatos abertos |
| `relatorio_validacao.md` | Situação de cada regra, exemplos das falhas e conferência com a base do Stata |
| `resultados_modelo.csv` | Coeficientes, erros-padrão e p-valores de todas as especificações |

## Estrutura

```
dados/bruto/          arquivos como vieram das fontes + MANIFESTO.csv (não editar à mão)
dados/intermediario/  uma tabela limpa por fonte (cache, recriável)
dados/final/          painel, relatório e resultados
src/eletromob/        código do pipeline
tests/                testes automatizados (unidade, integração, regressão de defeitos reais)
site/                 template e coeficientes do site; index.html é gerado
coleta_legado/        scripts originais de coleta (ANEEL, ANP, recarga), mantidos como referência
docs/                 arquitetura, regras de validação e achados
.github/workflows/    integração contínua e publicação do site no GitHub Pages
```

Veja `docs/arquitetura.md`, `docs/regras_validacao.md` e `docs/achados.md`.

## Atualizar um dado bruto

1. Substitua o arquivo em `dados/bruto/` (mesmo nome) ou adicione o novo e registre-o em `manifesto.py`.
2. Rode `python -c "from eletromob import manifesto; manifesto.gerar()"`.
3. Rode o pipeline e confira o relatório de validação.

## O site

`site/index.html` é gerado pelo pipeline a partir de `site/template.html`, com três blocos de dados:

- o painel por UF (mapa, séries, ranking);
- os coeficientes do simulador, em duas versões que o visitante pode alternar: os do artigo (Stata),
  lidos de `site/modelo_coeficientes.json`, e os estimados pelo próprio pipeline;
- a seção "Qualidade dos dados", com o resultado de cada regra de validação e a conferência com a base do Stata.

Para atualizar os coeficientes do artigo depois de uma reestimação no Stata, edite `site/modelo_coeficientes.json`
(campos `dipva`, `recarga`, `provisorio` e `fonte`) e rode o pipeline. Para o simulador abrir com os coeficientes do
pipeline, troque `"padrao": "stata"` por `"padrao": "pipeline"`.
