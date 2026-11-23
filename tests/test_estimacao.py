"""O estimador recupera coeficientes conhecidos e usa a amostra correta."""
import numpy as np
import pytest

from eletromob import estimacao


def test_estimador_recupera_coeficientes_simulados(painel):
    rng = np.random.default_rng(42)
    p = painel.copy()
    efeito_uf = dict(zip(p["sigla"].unique(), rng.normal(0, 0.02, 27)))
    p["mktsves"] = (0.02 * p["dipva"] + 0.01 * p["dens_recarga"].fillna(0)
                    + p["sigla"].map(efeito_uf) + 0.004 * (p["ano"] - 2018) + rng.normal(0, 0.0005, len(p)))
    e = estimacao.estimar(p, ["dipva", "dens_recarga"], "simulado")
    assert e.coeficientes.loc["dipva", "coef"] == pytest.approx(0.02, abs=0.002)
    assert e.coeficientes.loc["dens_recarga", "coef"] == pytest.approx(0.01, abs=0.001)


def test_modelo_principal_usa_apenas_2021_a_2024(resultado):
    e = next(x for x in resultado["estimativas"] if x.nome == "principal")
    assert e.anos == [2021, 2022, 2023, 2024]
    assert e.n <= 108
