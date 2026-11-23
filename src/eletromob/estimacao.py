"""Estimação do modelo de efeitos fixos em Python (replica a especificação do Stata).

Stata:  xtreg mktsves dipva lnpib_pc lnRazão_Custo dens_pontos_recarg_100km2 i.ano, fe vce(cluster estado)
        xtscc  mktsves dipva lnpib_pc lnRazão_Custo dens_pontos_recarg_100km2 i.ano, fe lag(2)
Aqui:   PanelOLS com efeitos fixos de UF e dummies de ano como regressores (como o i.ano do Stata, para que o
        R² within seja comparável); erros agrupados por UF e de Driscoll-Kraay (kernel de Bartlett, banda 2).
"""
from dataclasses import dataclass

import pandas as pd
from linearmodels.panel import PanelOLS

from . import config

ESPECIFICACOES = {
    "principal": ["dipva", "ln_pib_pc", "ln_razao_custo", "dens_recarga"],
    "recarga_defasada": ["dipva", "ln_pib_pc", "ln_razao_custo", "lag_dens_recarga"],
    "sem_recarga": ["dipva", "ln_pib_pc", "ln_razao_custo"],
    "sem_pib": ["dipva", "ln_razao_custo", "dens_recarga"],
    "recarga_defasada_sem_pib": ["dipva", "ln_razao_custo", "lag_dens_recarga"],
}


@dataclass
class Estimativa:
    nome: str
    erro_padrao: str
    n: int
    ufs: int
    anos: list
    r2_within: float
    coeficientes: pd.DataFrame   # coef, ep, t, p


def estimar(painel: pd.DataFrame, regressores: list[str], nome: str, cov: str = "cluster") -> Estimativa:
    d = painel[painel["ano"].between(config.ANO_INICIAL_MODELO, config.ANO_FINAL_MODELO)]
    d = d.dropna(subset=["mktsves", *regressores])
    anos = pd.get_dummies(d["ano"], prefix="ano", drop_first=True).astype(float)
    d = pd.concat([d, anos], axis=1).set_index(["sigla", "ano"])
    mod = PanelOLS(d["mktsves"], d[regressores + list(anos.columns)], entity_effects=True, drop_absorbed=True)
    if cov == "cluster":
        res = mod.fit(cov_type="clustered", cluster_entity=True)
    else:
        res = mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=2)
    tab = pd.DataFrame({"coef": res.params, "ep": res.std_errors, "t": res.tstats, "p": res.pvalues}).loc[regressores]
    return Estimativa(nome, cov, int(res.nobs), int(d.index.get_level_values(0).nunique()),
                      sorted(d.index.get_level_values(1).unique().tolist()), float(res.rsquared), tab)


def estimar_todas(painel: pd.DataFrame) -> list[Estimativa]:
    out = []
    for nome, regs in ESPECIFICACOES.items():
        out.append(estimar(painel, regs, nome, "cluster"))
        if nome == "principal":
            out.append(estimar(painel, regs, nome, "driscoll_kraay"))
    return out


def tabela(estimativas: list[Estimativa]) -> pd.DataFrame:
    linhas = []
    for e in estimativas:
        for var, row in e.coeficientes.iterrows():
            linhas.append({"modelo": e.nome, "erro_padrao": e.erro_padrao, "variavel": var, **row.to_dict(),
                           "n": e.n, "ufs": e.ufs, "anos": f"{min(e.anos)}-{max(e.anos)}", "r2_within": e.r2_within})
    return pd.DataFrame(linhas)
