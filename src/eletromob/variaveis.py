"""Construção das variáveis do modelo a partir das tabelas limpas de cada fonte."""
import numpy as np
import pandas as pd

from . import config


def agregados_licenciamento(lic: pd.DataFrame) -> pd.DataFrame:
    """VEs licenciados, total de veículos e participação de mercado por UF e ano."""
    total = lic.groupby(["sigla", "ano", "parcial"], as_index=False)["veiculos"].sum().rename(columns={"veiculos": "veiculos_total"})
    ves = lic[lic["combustivel"] == "eletrico"].groupby(["sigla", "ano"], as_index=False)["veiculos"].sum().rename(columns={"veiculos": "ves"})
    out = total.merge(ves, on=["sigla", "ano"], how="left", validate="one_to_one")
    out["mktsves"] = out["ves"] / out["veiculos_total"]
    return out


def densidade_recarga(recarga: pd.DataFrame, area: pd.DataFrame) -> pd.DataFrame:
    """Pontos de recarga por 100 km² de área territorial."""
    df = recarga.merge(area, on="sigla", how="left", validate="many_to_one")
    df["dens_recarga"] = df["pontos_recarga"] / df["area_km2"] * 100
    return df[["sigla", "ano", "pontos_recarga", "recarga_metodo", "dens_recarga"]]


def _preco_vetor(precos: pd.DataFrame) -> pd.DataFrame:
    """Preço por vetor energético usado no custo por km.

    - gasolina: média da comum e da aditivada (como no artigo);
    - diesel: S10 quando disponível, senão diesel comum;
    - gnv: quando a ANP não pesquisa a UF, usa a média nacional do ano.
    """
    p = precos.copy()
    p["p_gasolina"] = p[["gasolina", "gasolina_aditivada"]].mean(axis=1)
    p["p_etanol"] = p["etanol"]
    p["p_diesel"] = p["diesel_s10"].fillna(p["diesel"])
    p["p_gnv"] = p["gnv"].fillna(p.groupby("ano")["gnv"].transform("mean"))
    return p[["sigla", "ano", "p_gasolina", "p_etanol", "p_diesel", "p_gnv"]]


def razao_custo(lic: pd.DataFrame, precos: pd.DataFrame, tarifas: pd.DataFrame, consumo: pd.DataFrame) -> pd.DataFrame:
    """Razão entre o custo por km do veículo elétrico e o do veículo a combustão (R$/km ÷ R$/km).

    custo_km_ve   = tarifa (R$/kWh) × Σ_j w_j × consumo_ve_j          (w_j: participação da categoria j nos VEs)
    custo_km_comb = Σ_{j,c} w_jc × preço_c × consumo_jc              (w_jc: participação de categoria e combustível na frota a combustão)
    Veículos flex usam o combustível mais barato por km (gasolina ou etanol).
    Valores < 1: rodar com o elétrico é mais barato.
    """
    cons = consumo.pivot_table(index="categoria", columns="vetor", values="consumo_km")
    pv = _preco_vetor(precos)
    t = tarifas.copy()
    t["tarifa_kwh"] = (config.PESO_TARIFA_RESIDENCIAL * t["tarifa_b1"]
                       + config.PESO_TARIFA_COMERCIAL * t[["tarifa_b3", "tarifa_a4"]].mean(axis=1)) * config.FATOR_MWH_PARA_KWH

    # Elétricos: consumo médio ponderado pelas categorias
    ve = lic[lic["combustivel"] == "eletrico"].copy()
    ve["kwh_km"] = ve["categoria"].map(cons["eletricidade"]) * ve["veiculos"]
    ve = ve.groupby(["sigla", "ano"], as_index=False)[["kwh_km", "veiculos"]].sum()
    # Sem VE licenciado no ano, usa a composição de automóveis (consumo de automóvel elétrico)
    ve["kwh_km_medio"] = np.where(ve["veiculos"] > 0, ve["kwh_km"] / ve["veiculos"].where(ve["veiculos"] > 0), cons.loc["automovel", "eletricidade"])

    # Combustão: custo por km de cada célula categoria × combustível
    cb = lic[lic["combustivel"] != "eletrico"].merge(pv, on=["sigla", "ano"], how="left")
    def custo_linha(r):
        c = cons.loc[r["categoria"]]
        if r["combustivel"] == "flex":
            return min(r["p_gasolina"] * c["gasolina"], r["p_etanol"] * c["etanol"])
        vetor = {"gasolina": "gasolina", "etanol": "etanol", "diesel": "diesel", "gnv": "gnv"}[r["combustivel"]]
        return r[f"p_{vetor}"] * c[vetor]
    cb["custo_km"] = cb.apply(custo_linha, axis=1)
    cb["custo_x_veic"] = cb["custo_km"] * cb["veiculos"]
    comb = cb.groupby(["sigla", "ano"], as_index=False)[["custo_x_veic", "veiculos"]].sum()
    comb["custo_km_comb"] = comb["custo_x_veic"] / comb["veiculos"]

    out = ve[["sigla", "ano", "kwh_km_medio"]].merge(t[["sigla", "ano", "tarifa_kwh"]], on=["sigla", "ano"], how="inner")
    out = out.merge(comb[["sigla", "ano", "custo_km_comb"]], on=["sigla", "ano"], how="inner")
    out["custo_km_ve"] = out["tarifa_kwh"] * out["kwh_km_medio"]
    out["razao_custo"] = out["custo_km_ve"] / out["custo_km_comb"]
    return out[["sigla", "ano", "tarifa_kwh", "custo_km_ve", "custo_km_comb", "razao_custo"]]
