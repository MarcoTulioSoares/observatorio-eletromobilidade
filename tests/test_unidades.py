"""Testes unitários das funções de transformação, com dados pequenos calculados à mão."""
import pandas as pd
import pytest

from eletromob.fontes.territorio_recarga import repartir_inteiro, recarga_proxy
from eletromob.ufs import sigla_de
from eletromob import variaveis


@pytest.mark.parametrize("entrada,esperado", [("Distrito Federal", "DF"), ("SAO PAULO", "SP"), ("são paulo", "SP"),
                                              ("Espirito Santo", "ES"), ("rj", "RJ"), ("Ceará", "CE")])
def test_sigla_de_aceita_variacoes(entrada, esperado):
    assert sigla_de(entrada) == esperado


def test_sigla_de_rejeita_uf_inexistente():
    with pytest.raises(ValueError):
        sigla_de("Guanabara")


def test_repartir_inteiro_preserva_total_e_proporcao():
    r = repartir_inteiro(10, {"A": 1, "B": 1, "C": 2})
    assert sum(r.values()) == 10
    assert r == {"A": 2, "B": 3, "C": 5} or r == {"A": 3, "B": 2, "C": 5}


def test_repartir_inteiro_sem_peso_retorna_zero():
    assert repartir_inteiro(100, {"A": 0, "B": 0}) == {"A": 0, "B": 0}


def test_densidade_recarga_por_100km2():
    rec = pd.DataFrame({"sigla": ["DF"], "ano": [2024], "pontos_recarga": [868], "recarga_metodo": ["proxy"]})
    area = pd.DataFrame({"sigla": ["DF"], "area_km2": [5760.783]})
    d = variaveis.densidade_recarga(rec, area)
    assert d["dens_recarga"].iloc[0] == pytest.approx(868 / 5760.783 * 100)


def test_razao_custo_calculada_a_mao():
    lic = pd.DataFrame({
        "sigla": ["XX"] * 3, "ano": [2024] * 3, "parcial": [False] * 3, "categoria": ["automovel"] * 3,
        "combustivel": ["eletrico", "gasolina", "flex"], "veiculos": [10, 30, 70],
    })
    precos = pd.DataFrame({"sigla": ["XX"], "ano": [2024], "gasolina": [6.0], "gasolina_aditivada": [6.0],
                           "etanol": [3.6], "diesel": [6.0], "diesel_s10": [6.1], "gnv": [5.0]})
    tar = pd.DataFrame({"sigla": ["XX"], "ano": [2024], "tarifa_b1": [800.0], "tarifa_b3": [800.0], "tarifa_a4": [800.0]})
    cons = pd.DataFrame({"categoria": ["automovel"] * 4, "vetor": ["gasolina", "etanol", "eletricidade", "gnv"],
                         "eficiencia": [12, 9, 6.2, 13.2]})
    cons["consumo_km"] = 1 / cons["eficiencia"]
    r = variaveis.razao_custo(lic, precos, tar, cons).iloc[0]
    custo_ve = 0.8 / 6.2                                  # R$/kWh × kWh/km
    custo_gas = 6.0 / 12                                  # 0,50 R$/km
    custo_flex = min(6.0 / 12, 3.6 / 9)                   # etanol mais barato: 0,40 R$/km
    custo_comb = (30 * custo_gas + 70 * custo_flex) / 100
    assert r["razao_custo"] == pytest.approx(custo_ve / custo_comb)


def test_proxy_soma_o_total_nacional():
    ves = pd.DataFrame({"sigla": ["AC", "DF", "SP"] * 2, "ano": [2020] * 3 + [2021] * 3, "ves": [1, 10, 89, 1, 20, 179]})
    p = recarga_proxy(ves, {2021: 800})
    assert p["pontos_recarga"].sum() == 800
    assert set(p["ano"]) == {2021}
