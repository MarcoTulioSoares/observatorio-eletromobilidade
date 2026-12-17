"""Gravação das saídas: painel (CSV, Parquet, Stata), relatório de validação, resultados e dados do site."""
import json
from datetime import datetime

import pandas as pd

from . import config
from .validacao import Resultado

COLUNAS_STATA = {
    "id": "id", "sigla": "sigla", "estado": "estado", "regiao": "regiao", "ano": "ano",
    "veiculos_total": "ftv", "ves": "ftves", "mktsves": "mktsves", "dipva": "dipva",
    "pib_pc": "pib_pc", "ln_pib_pc": "lnpib_pc", "populacao": "pop", "area_km2": "area_km2",
    "p_gasolina": "p_gasolina", "p_etanol": "p_etanol", "p_diesel": "p_diesel", "p_gnv": "p_gnv",
    "tarifa_b1": "tarifa_b1", "tarifa_b3": "tarifa_b3", "tarifa_a4": "tarifa_a4", "tarifa_kwh": "tarifa_kwh",
    "custo_km_ve": "custo_km_ve", "custo_km_comb": "custo_km_comb", "razao_custo": "razao_custo",
    "ln_razao_custo": "lnrazao_custo", "pontos_recarga": "pontos_rec", "dens_recarga": "dens_rec_100km2",
    "lag_dens_recarga": "lag_dens_rec_100km2", "ves_por_10mil_hab": "ves_10mil_hab",
}


def gravar_painel(p: pd.DataFrame) -> dict:
    config.FINAL.mkdir(parents=True, exist_ok=True)
    arqs = {
        "csv": config.FINAL / "painel_estado_ano.csv",
        "parquet": config.FINAL / "painel_estado_ano.parquet",
        "dta": config.FINAL / "painel_estado_ano.dta",
    }
    p.to_csv(arqs["csv"], index=False, encoding="utf-8")
    p.to_parquet(arqs["parquet"], index=False)
    st = p[list(COLUNAS_STATA)].rename(columns=COLUNAS_STATA).copy()
    st["recarga_proxy"] = (p["recarga_metodo"] == "proxy").astype("Int8")
    st.to_stata(arqs["dta"], write_index=False, version=118,
                variable_labels={"mktsves": "Participação dos VEs nos licenciamentos (fração)",
                                 "dens_rec_100km2": "Pontos de recarga por 100 km2 (2021-2025: proxy)",
                                 "razao_custo": "Custo/km elétrico ÷ custo/km combustão"})
    return arqs


def relatorio_validacao(resultados: list[Resultado], conferencia: pd.DataFrame | None = None) -> str:
    l = [f"# Relatório de validação do painel", "", f"Gerado em {datetime.now():%d/%m/%Y %H:%M}.", "",
         "| Código | Regra | Severidade | Situação | Detalhe |", "|---|---|---|---|---|"]
    for r in resultados:
        sit = "aprovada" if r.aprovada else "sinalizada"
        l.append(f"| {r.codigo} | {r.regra} | {r.severidade} | {sit} | {r.detalhe} |")
    for r in resultados:
        if not r.aprovada and r.exemplos:
            l += ["", f"## {r.codigo}: exemplos", "", "```", pd.DataFrame(r.exemplos).to_string(index=False), "```"]
    if conferencia is not None:
        l += ["", "## Conferência com a base usada no Stata (aba 2018-2025)", "",
              "Diferenças entre o painel gerado pelo pipeline e a base consolidada, por variável (2018–2024):", "",
              conferencia.to_markdown(index=False)]
    texto = "\n".join(l) + "\n"
    (config.FINAL / "relatorio_validacao.md").write_text(texto, encoding="utf-8")
    return texto


def gravar_resultados(tab: pd.DataFrame) -> None:
    tab.to_csv(config.FINAL / "resultados_modelo.csv", index=False)


def dados_site(p: pd.DataFrame, recarga_obs: pd.DataFrame) -> list[dict]:
    """Estrutura compacta usada pelo site (mesmo formato do Observatório)."""
    anos = list(range(config.ANO_INICIAL_SERIE, config.ANO_FINAL_MODELO + 1))
    obs = dict(zip(recarga_obs["sigla"], recarga_obs["pontos_recarga"]))
    out = []
    for (sig, est, reg), g in p.groupby(["sigla", "estado", "regiao"], sort=True):
        g = g.set_index("ano")
        rec = {str(a): (None if pd.isna(g.loc[a, "pontos_recarga"]) else int(g.loc[a, "pontos_recarga"]))
               for a in range(config.ANO_INICIAL_RECARGA, config.ANO_FINAL_SERIE + 1)}
        rec[str(config.ANO_RECARGA_OBSERVADA)] = int(obs[sig])
        out.append({
            "s": sig, "n": est, "r": reg, "area": round(float(g["area_km2"].iloc[0]), 1),
            "pop": int(g.loc[config.ANO_FINAL_MODELO, "populacao"]),
            "ve": [int(g.loc[a, "ves"]) for a in anos], "tot": [int(g.loc[a, "veiculos_total"]) for a in anos],
            "ipva": {str(a): (None if pd.isna(g.loc[a, "dipva"]) else int(g.loc[a, "dipva"]))
                     for a in range(config.ANO_INICIAL_MODELO, config.ANO_FINAL_MODELO + 1)},
            "rec": rec,
        })
    return out


def modelo_pipeline(estimativas, resultados: list[Resultado]) -> dict:
    """Coeficientes do modelo principal (cluster por UF) estimados pelo próprio pipeline, para o simulador."""
    e = next(x for x in estimativas if x.nome == "principal" and x.erro_padrao == "cluster")
    falhas = [r.codigo for r in resultados if not r.aprovada and r.severidade == "erro"]
    return {
        "provisorio": bool(falhas),
        "fonte": f"Pipeline em Python, efeitos fixos com cluster por UF ({e.n} observações, {min(e.anos)}–{max(e.anos)})",
        "aviso": (f"A validação reprovou {', '.join(falhas)}; os coeficientes valem como verificação, não como resultado final."
                  if falhas else ""),
        "dipva": float(e.coeficientes.loc["dipva", "coef"]),
        "recarga": float(e.coeficientes.loc["dens_recarga", "coef"]),
    }


def qualidade(resultados: list[Resultado], conferencia: pd.DataFrame, painel: pd.DataFrame) -> dict:
    nomes = {"veiculos_total": "Veículos licenciados", "ves": "VEs licenciados", "mktsves": "Participação de mercado",
             "dipva": "DIPVA", "pib_pc": "PIB per capita"}
    return {
        "gerado_em": f"{datetime.now():%d/%m/%Y %H:%M}",
        "linhas": int(len(painel)),
        "ano_ini": int(painel["ano"].min()),
        "ano_fim": int(painel["ano"].max()),
        "anos_parciais": sorted(int(a) for a in painel.loc[painel.get("parcial", False) == True, "ano"].unique()),
        "regras": [{"codigo": r.codigo, "regra": r.regra, "severidade": r.severidade, "aprovada": bool(r.aprovada),
                    "detalhe": r.detalhe} for r in resultados],
        "conferencia": [{"variavel": nomes.get(c.variavel_pipeline, c.variavel_pipeline), "comparadas": int(c.comparadas),
                         "diferentes": int(c.diferentes)} for c in conferencia.itertuples()],
    }


def gerar_site(ufs: list[dict], modelos: dict, qual: dict) -> str:
    tpl = (config.SITE / "template.html").read_text(encoding="utf-8")
    html = tpl.replace("__DATA__", json.dumps(ufs, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__MODELOS__", json.dumps(modelos, ensure_ascii=False, indent=2))
    html = html.replace("__QUALIDADE__", json.dumps(qual, ensure_ascii=False))
    (config.SITE / "index.html").write_text(html, encoding="utf-8")
    return html
