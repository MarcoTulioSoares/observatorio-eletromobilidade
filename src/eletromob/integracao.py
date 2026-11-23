"""Integração de todas as fontes em um painel UF × ano.

Regra de projeto: toda junção é feita pela chave (sigla, ano) com `validate=`, nunca por posição
de linha. Foi uma cópia por posição que desalinhou a variável de recarga na versão 2 do artigo.
"""
import numpy as np
import pandas as pd

from . import config
from .ufs import UFS


def montar_painel(agreg, dipva, pib, pop, area, precos_vetor, tarifas, razao, recarga) -> pd.DataFrame:
    anos = range(config.ANO_INICIAL_SERIE, config.ANO_FINAL_SERIE + 1)
    grade = UFS.merge(pd.DataFrame({"ano": list(anos)}), how="cross")

    p = grade.merge(agreg, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(dipva, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(pib, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(pop, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(area, on="sigla", how="left", validate="many_to_one")
    p = p.merge(precos_vetor, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(tarifas, on=["sigla", "ano"], how="left", validate="one_to_one")
    p = p.merge(razao[["sigla", "ano", "tarifa_kwh", "custo_km_ve", "custo_km_comb", "razao_custo"]],
                on=["sigla", "ano"], how="left", validate="one_to_one")
    rec = recarga[recarga["ano"] <= config.ANO_FINAL_SERIE]
    p = p.merge(rec, on=["sigla", "ano"], how="left", validate="one_to_one")

    p = p.sort_values(["id", "ano"]).reset_index(drop=True)
    p["ln_pib_pc"] = np.log(p["pib_pc"])
    p["ln_razao_custo"] = np.log(p["razao_custo"])
    # Defasagem pela chave: só aceita o valor do ano imediatamente anterior da mesma UF
    anterior = p[["sigla", "ano", "dens_recarga"]].assign(ano=lambda d: d["ano"] + 1).rename(columns={"dens_recarga": "lag_dens_recarga"})
    p = p.merge(anterior, on=["sigla", "ano"], how="left", validate="one_to_one")
    p["ves_por_10mil_hab"] = p["ves"] / p["populacao"] * 1e4
    return p
