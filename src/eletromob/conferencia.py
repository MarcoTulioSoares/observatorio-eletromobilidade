"""Conferência do painel do pipeline com a base que foi usada no Stata (aba 2018-2025)."""
import pandas as pd

from . import config
from .ufs import sigla_de

PARES = {"FTV": "veiculos_total", "FTVEs": "ves", "MKTSVEs": "mktsves", "DIPVA": "dipva", "PIB_pc": "pib_pc"}


def base_stata(arq=config.ARQ_BASE_ABVE) -> pd.DataFrame:
    df = pd.read_excel(arq, sheet_name="2018-2025", header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Sigla", "Ano"])
    df = df[df["Sigla"].astype(str).str.len() == 2].copy()
    df["sigla"] = df["Sigla"].map(sigla_de)
    df["ano"] = df["Ano"].astype(int)
    return df


def conferir(painel: pd.DataFrame) -> pd.DataFrame:
    b = base_stata()
    b = b[b["ano"].between(config.ANO_INICIAL_MODELO, config.ANO_FINAL_MODELO)]
    m = b.merge(painel, on=["sigla", "ano"], how="left", validate="one_to_one")
    linhas = []
    for col_base, col_p in PARES.items():
        x = pd.to_numeric(m[col_base], errors="coerce")
        y = pd.to_numeric(m[col_p], errors="coerce")
        ok = x.notna() & y.notna()
        dif = (x - y).abs()[ok]
        linhas.append({"variavel_base": col_base, "variavel_pipeline": col_p, "comparadas": int(ok.sum()),
                       "diferentes": int((dif > 1e-9).sum()), "maior_diferenca": float(dif.max()) if len(dif) else None})
    return pd.DataFrame(linhas)
