"""Extração da base consolidada do projeto (planilha mantida pelos orientadores).

Abas usadas:
- Planilha1: licenciamentos por UF, ano, categoria e combustível (Renavam/ANFAVEA), formato longo.
- DIPVA: matriz UF × ano com a codificação do incentivo de IPVA (1 = isenção ou redução).
- 2018-2025: PIB per capita usado no modelo.
- 2006_2024: população residente.
"""
import pandas as pd

from .. import config
from ..ufs import sigla_de

CATEGORIAS = {
    "AUTOMÓVEIS": "automovel",
    "COMERCIAIS LEVES": "comercial_leve",
    "CAMINHÕES": "caminhao",
    "ÔNIBUS": "onibus",
}
COMBUSTIVEIS = {
    "Eletrificados": "eletrico", "Flex Fuel": "flex", "Etanol": "etanol",
    "Gasolina": "gasolina", "Diesel": "diesel", "Gás": "gnv",
}


def licenciamentos(arq=config.ARQ_BASE_ABVE) -> pd.DataFrame:
    """Uma linha por UF, ano, categoria e combustível, com o número de veículos licenciados."""
    df = pd.read_excel(arq, sheet_name="Planilha1", header=1).iloc[:, 1:]
    df["parcial"] = df["ANO"].astype(str).str.contains("jan", case=False)
    df["ano"] = df["ANO"].astype(str).str[:4].astype(int)
    df["sigla"] = df["UF"].map(sigla_de)
    df["categoria"] = df["CATEGORIA"].map(CATEGORIAS)
    if df["categoria"].isna().any():
        raise ValueError(f"Categoria desconhecida: {set(df.loc[df.categoria.isna(), 'CATEGORIA'])}")
    longo = df.melt(
        id_vars=["sigla", "ano", "parcial", "categoria"],
        value_vars=list(COMBUSTIVEIS), var_name="combustivel", value_name="veiculos",
    )
    longo["combustivel"] = longo["combustivel"].map(COMBUSTIVEIS)
    # O total por linha da fonte é conferido aqui, antes de descartá-lo
    soma = df[list(COMBUSTIVEIS)].sum(axis=1)
    if (soma != df["Total"]).any():
        raise ValueError("Planilha1: soma dos combustíveis difere da coluna Total em alguma linha")
    return longo.sort_values(["sigla", "ano", "categoria", "combustivel"]).reset_index(drop=True)


def dipva(arq=config.ARQ_BASE_ABVE) -> pd.DataFrame:
    df = pd.read_excel(arq, sheet_name="DIPVA")
    anos = [c for c in df.columns if isinstance(c, int)]
    longo = df.melt(id_vars=["UF"], value_vars=anos, var_name="ano", value_name="dipva")
    longo["sigla"] = longo["UF"].map(sigla_de)
    longo["ano"] = longo["ano"].astype(int)
    return longo[["sigla", "ano", "dipva"]]


def pib_per_capita(arq=config.ARQ_BASE_ABVE) -> pd.DataFrame:
    df = pd.read_excel(arq, sheet_name="2018-2025", header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Sigla", "Ano"])
    df = df[df["Sigla"].astype(str).str.len() == 2]
    out = pd.DataFrame({
        "sigla": df["Sigla"].map(sigla_de),
        "ano": df["Ano"].astype(int),
        "pib_pc": pd.to_numeric(df["PIB_pc"], errors="coerce"),
    })
    return out.dropna(subset=["pib_pc"])


def populacao(arq=config.ARQ_BASE_ABVE) -> pd.DataFrame:
    df = pd.read_excel(arq, sheet_name="2006_2024", header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Sigla", "Ano"])
    return pd.DataFrame({
        "sigla": df["Sigla"].map(sigla_de),
        "ano": df["Ano"].astype(int),
        "populacao": pd.to_numeric(df["PopResid"], errors="coerce"),
    }).dropna(subset=["populacao"])
