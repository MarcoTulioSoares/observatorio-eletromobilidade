"""Preços de combustíveis (ANP) e tarifas de energia elétrica (ANEEL), por UF e ano."""
import unicodedata

import pandas as pd

from .. import config
from ..ufs import sigla_de

PRODUTOS_ANP = {
    "GASOLINA COMUM": "gasolina", "GASOLINA ADITIVADA": "gasolina_aditivada",
    "ETANOL HIDRATADO": "etanol", "OLEO DIESEL": "diesel", "OLEO DIESEL S10": "diesel_s10",
    "GNV": "gnv", "GLP": "glp",
}


def _norm(texto) -> str:
    return unicodedata.normalize("NFKD", str(texto).strip()).encode("ascii", "ignore").decode().upper()


def combustiveis(arq=config.ARQ_ANP) -> pd.DataFrame:
    """Média anual do preço médio de revenda por UF e produto (R$/l; GNV em R$/m³).

    Porta a lógica de coleta_legado/gasolina.py: a tabela útil começa na linha 18 da planilha da ANP.
    """
    df = pd.read_excel(arq, sheet_name=0, header=17, usecols=[0, 1, 2, 3, 4, 6, 7])
    df.columns = [_norm(c) for c in df.columns]
    col_preco = next(c for c in df.columns if "PRECO MEDIO REVENDA" in c)
    col_data = next(c for c in df.columns if "DATA INICIAL" in c)
    df["ano"] = pd.to_datetime(df[col_data], errors="coerce").dt.year
    df["preco"] = pd.to_numeric(df[col_preco], errors="coerce")
    df["produto"] = df["PRODUTO"].map(_norm).map(PRODUTOS_ANP)
    df = df.dropna(subset=["ano", "preco", "produto", "ESTADO"])
    df["sigla"] = df["ESTADO"].map(sigla_de)
    anual = df.groupby(["sigla", "ano", "produto"], as_index=False)["preco"].mean()
    anual["ano"] = anual["ano"].astype(int)
    return anual.pivot_table(index=["sigla", "ano"], columns="produto", values="preco").reset_index()


def tarifas(arq=config.ARQ_ANEEL) -> pd.DataFrame:
    """Tarifa total (TE + TUSD) em R$/MWh por UF, ano e subgrupo B1, B3 e A4."""
    df = pd.read_csv(arq, sep=";", decimal=",", encoding="utf-8-sig")
    df = df[df["SUBGRUPO"].isin(["B1", "B3", "A4"])]
    df["sigla"] = df["ESTADO"].map(sigla_de)
    t = df.pivot_table(index=["sigla", "ANO"], columns="SUBGRUPO", values="TOTAL").reset_index()
    return t.rename(columns={"ANO": "ano", "B1": "tarifa_b1", "B3": "tarifa_b3", "A4": "tarifa_a4"})


def consumo(arq=config.ARQ_CONSUMO) -> pd.DataFrame:
    """Consumo por km de cada categoria e vetor. Eficiência (km/unidade) vira consumo (unidade/km)."""
    df = pd.read_csv(arq)
    df["consumo_km"] = 1 / df["eficiencia"]
    return df
