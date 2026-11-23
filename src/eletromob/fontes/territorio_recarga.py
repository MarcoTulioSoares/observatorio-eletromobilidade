"""Área territorial (IBGE) e pontos de recarga (ABVE Data / Tupi Mobilidade)."""
import math

import pandas as pd

from .. import config
from ..ufs import SIGLAS, sigla_de


def area(arq=config.ARQ_AREA) -> pd.DataFrame:
    df = pd.read_csv(arq, encoding="utf-8-sig")
    return pd.DataFrame({"sigla": df["Sigla"].map(sigla_de), "area_km2": df["Area_Territorial_UF_km2"]})


def recarga_observada(arq=config.ARQ_RECARGA_2026) -> pd.DataFrame:
    """Contagem observada por UF (fev/2026). TOTAL vazio é recomposto por AC + DC."""
    df = pd.read_csv(arq, sep=";")
    total = pd.to_numeric(df["TOTAL"], errors="coerce")
    total = total.fillna(pd.to_numeric(df["AC"], errors="coerce").fillna(0) + pd.to_numeric(df["DC"], errors="coerce").fillna(0))
    return pd.DataFrame({"sigla": df["UF"].map(sigla_de), "ano": config.ANO_RECARGA_OBSERVADA,
                         "pontos_recarga": total.round().astype(int), "recarga_metodo": "observado"})


def totais_nacionais(arq=config.ARQ_RECARGA_TOTAIS) -> dict[int, int]:
    df = pd.read_csv(arq)
    return dict(zip(df["ano"].astype(int), df["pontos_recarga_brasil"].astype(int)))


def repartir_inteiro(total: int, pesos: dict[str, float]) -> dict[str, int]:
    """Reparte um total inteiro proporcionalmente aos pesos (método dos maiores restos).

    Mesmo algoritmo de coleta_legado/fill_charging_points.py (allocate_integer).
    """
    positivos = {k: max(v, 0.0) for k, v in pesos.items()}
    soma = sum(positivos.values())
    if total <= 0 or soma <= 0:
        return {k: 0 for k in positivos}
    bruto = {k: v / soma * total for k, v in positivos.items()}
    base = {k: math.floor(v) for k, v in bruto.items()}
    resto = total - sum(base.values())
    for _, k in sorted(((bruto[k] - base[k], k) for k in bruto), reverse=True)[:resto]:
        base[k] += 1
    return base


def recarga_proxy(ves_por_uf_ano: pd.DataFrame, totais: dict[int, int]) -> pd.DataFrame:
    """Série estadual 2021-2025 por proxy: total nacional repartido pela participação acumulada
    de cada UF nos licenciamentos de veículos elétricos desde o início da série.

    ATENÇÃO: por construção, esta variável depende dos licenciamentos de VEs (a variável
    dependente do modelo). Ela deve ser tratada como limitação ou em análise de robustez.
    """
    v = ves_por_uf_ano.pivot_table(index="ano", columns="sigla", values="ves", aggfunc="sum").reindex(columns=SIGLAS, fill_value=0).fillna(0)
    acumulado = v.cumsum()
    linhas = []
    for ano, total in sorted(totais.items()):
        if ano >= config.ANO_RECARGA_OBSERVADA or ano not in acumulado.index:
            continue
        alocado = repartir_inteiro(total, acumulado.loc[ano].to_dict())
        linhas += [{"sigla": s, "ano": ano, "pontos_recarga": n, "recarga_metodo": "proxy"} for s, n in alocado.items()]
    return pd.DataFrame(linhas)
