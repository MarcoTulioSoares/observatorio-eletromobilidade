"""Regras de qualidade do painel.

Cada regra tem um código, uma severidade e o defeito que ela previne. Regras de severidade
"erro" interrompem o pipeline no modo estrito; "alerta" só aparece no relatório.

As regras R05, R06 e R10 foram escritas a partir de defeitos reais encontrados durante o TCC:
- R06: na versão 1 do artigo, a densidade de VEs por 100 km² entrou no modelo como densidade de recarga;
- R05 (e R01): na versão 2, a recarga foi colada por posição e caiu em anos e UFs errados;
- R10: o PIB per capita de 2022-2024 na base está em logaritmo, e o de 2018-2021 em nível.
"""
from dataclasses import dataclass, field

import pandas as pd
import pandera.pandas as pa

from . import config
from .ufs import SIGLAS


@dataclass
class Resultado:
    codigo: str
    regra: str
    severidade: str          # "erro" ou "alerta"
    aprovada: bool
    detalhe: str = ""
    exemplos: list = field(default_factory=list)


ESQUEMA = pa.DataFrameSchema(
    {
        "sigla": pa.Column(str, pa.Check.isin(SIGLAS)),
        "ano": pa.Column(int, pa.Check.in_range(config.ANO_INICIAL_SERIE, config.ANO_FINAL_SERIE)),
        "veiculos_total": pa.Column(float, pa.Check.ge(0), nullable=True, coerce=True),
        "ves": pa.Column(float, pa.Check.ge(0), nullable=True, coerce=True),
        "mktsves": pa.Column(float, pa.Check.in_range(0, 1), nullable=True, coerce=True),
        "dipva": pa.Column(float, pa.Check.isin([0, 1]), nullable=True, coerce=True),
        "area_km2": pa.Column(float, pa.Check.gt(0), coerce=True),
    },
    unique=["sigla", "ano"],
    strict=False,
)


def _esquema(p: pd.DataFrame) -> list[Resultado]:
    try:
        ESQUEMA.validate(p, lazy=True)
        return [Resultado("R00", "Tipos, domínios e unicidade da chave (pandera)", "erro", True)]
    except pa.errors.SchemaErrors as e:
        casos = e.failure_cases
        return [Resultado("R00", "Tipos, domínios e unicidade da chave (pandera)", "erro", False,
                          f"{len(casos)} falha(s)", casos.head(10).to_dict("records"))]


def validar(p: pd.DataFrame, totais_recarga: dict[int, int] | None = None, recarga_obs: pd.DataFrame | None = None) -> list[Resultado]:
    r = _esquema(p)
    anos_modelo = p["ano"].between(config.ANO_INICIAL_MODELO, config.ANO_FINAL_MODELO)

    dup = p[p.duplicated(["sigla", "ano"], keep=False)]
    r.append(Resultado("R01", "Chave UF-ano única", "erro", dup.empty, f"{len(dup)} linha(s) duplicada(s)",
                       dup[["sigla", "ano"]].head(10).to_dict("records")))

    esperado = len(SIGLAS) * (config.ANO_FINAL_SERIE - config.ANO_INICIAL_SERIE + 1)
    r.append(Resultado("R02", "Painel completo: 27 UFs em todos os anos", "erro", len(p) == esperado and p["sigla"].nunique() == 27,
                       f"{len(p)} linhas para {esperado} esperadas"))

    ruins = p[(p["ves"] > p["veiculos_total"])]
    r.append(Resultado("R03", "VEs não excedem o total licenciado", "erro", ruins.empty, f"{len(ruins)} caso(s)",
                       ruins[["sigla", "ano", "ves", "veiculos_total"]].head(10).to_dict("records")))

    falta = p[anos_modelo & p["mktsves"].isna()]
    r.append(Resultado("R04", "Participação de mercado presente em todo o período do modelo", "erro", falta.empty, f"{len(falta)} ausente(s)",
                       falta[["sigla", "ano"]].head(10).to_dict("records")))

    cedo = p[(p["ano"] < config.ANO_INICIAL_RECARGA) & p["dens_recarga"].notna()]
    r.append(Resultado("R05", f"Recarga só existe a partir de {config.ANO_INICIAL_RECARGA}", "erro", cedo.empty,
                       f"{len(cedo)} valor(es) antes de {config.ANO_INICIAL_RECARGA}: indício de desalinhamento",
                       cedo[["sigla", "ano", "dens_recarga"]].head(10).to_dict("records")))

    fora = p[(p["dens_recarga"] < 0) | (p["dens_recarga"] > config.DENSIDADE_RECARGA_MAX)]
    r.append(Resultado("R06", f"Densidade de recarga entre 0 e {config.DENSIDADE_RECARGA_MAX:g} pontos por 100 km²", "erro", fora.empty,
                       f"{len(fora)} valor(es) fora da faixa: indício de variável trocada (ex.: densidade de VEs)",
                       fora[["sigla", "ano", "dens_recarga"]].head(10).to_dict("records")))

    if totais_recarga:
        prox = p[p["recarga_metodo"] == "proxy"].groupby("ano")["pontos_recarga"].sum()
        difs = {int(a): (int(prox[a]), totais_recarga[a]) for a in prox.index if prox[a] != totais_recarga.get(a)}
        r.append(Resultado("R07", "Soma das UFs igual ao total nacional de recarga", "erro", not difs, f"anos divergentes: {difs or 'nenhum'}"))

    nd = p[anos_modelo & p["dipva"].isna()]
    r.append(Resultado("R08", "DIPVA preenchida (0 ou 1) em todo o período do modelo", "erro", nd.empty, f"{len(nd)} ausente(s)",
                       nd[["sigla", "ano"]].to_dict("records")))

    lo, hi = config.RAZAO_CUSTO_FAIXA
    rc = p[anos_modelo & p["razao_custo"].notna() & ~p["razao_custo"].between(lo, hi)]
    r.append(Resultado("R09", f"Razão de custo elétrico/combustão entre {lo:g} e {hi:g}".replace(".", ","), "erro", rc.empty, f"{len(rc)} fora da faixa",
                       rc[["sigla", "ano", "razao_custo"]].head(10).to_dict("records")))

    pib = p[["sigla", "ano", "pib_pc"]].dropna().sort_values(["sigla", "ano"])
    pib["var"] = pib.groupby("sigla")["pib_pc"].pct_change()
    salto = pib[(pib["var"] < -0.25) | (pib["var"] > 0.35)]
    r.append(Resultado("R10", "PIB per capita sem saltos anuais incompatíveis (−25% a +35%)", "erro", salto.empty,
                       (f"{len(salto)} salto(s) em " + ", ".join(f"{a} ({n} UFs)" for a, n in salto["ano"].value_counts().sort_index().items())
                        + ": padrão de mudança de escala (ex.: nível → logaritmo)") if not salto.empty else "nenhum salto",
                       salto.assign(var=lambda d: (d["var"] * 100).round(1)).head(12).to_dict("records")))

    parc = p[p.get("parcial", False) == True]["ano"].unique().tolist()
    r.append(Resultado("R11", "Anos com licenciamento parcial ficam fora do modelo", "alerta", all(a > config.ANO_FINAL_MODELO for a in parc),
                       f"anos parciais: {parc}"))

    if recarga_obs is not None:
        ult = p[(p["ano"] == config.ANO_FINAL_SERIE) & (p["recarga_metodo"] == "proxy")][["sigla", "pontos_recarga"]]
        cmp = ult.merge(recarga_obs[["sigla", "pontos_recarga"]], on="sigla", suffixes=("_proxy", "_obs"))
        cmp = cmp[cmp["pontos_recarga_proxy"] > 1.2 * cmp["pontos_recarga_obs"]]
        r.append(Resultado("R12", f"Proxy de {config.ANO_FINAL_SERIE} não supera em mais de 20% a contagem observada de {config.ANO_RECARGA_OBSERVADA}", "alerta",
                           cmp.empty, f"{len(cmp)} UF(s): a proxy superestima onde há mais VEs", cmp.to_dict("records")))
    return r


def tem_erro(resultados: list[Resultado]) -> bool:
    return any((not x.aprovada) and x.severidade == "erro" for x in resultados)
