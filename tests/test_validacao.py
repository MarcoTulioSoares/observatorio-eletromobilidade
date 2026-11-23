"""As regras de validação aprovam o painel correto e detectam os defeitos reais encontrados no TCC."""
import numpy as np

from eletromob import validacao
from eletromob.fontes import territorio_recarga


def _regra(resultados, codigo):
    return next(r for r in resultados if r.codigo == codigo)


def test_painel_atual_passa_nas_regras_estruturais(painel):
    res = validacao.validar(painel, territorio_recarga.totais_nacionais())
    for cod in ["R00", "R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09"]:
        assert _regra(res, cod).aprovada, f"{cod} falhou: {_regra(res, cod).detalhe}"


def test_defeito_v1_densidade_de_ves_no_lugar_de_recarga_e_detectado(painel):
    """Versão 1 do artigo: a coluna de VEs por 100 km² entrou no modelo como densidade de recarga."""
    p = painel.copy()
    p["dens_recarga"] = p["ves"] / p["area_km2"] * 100
    res = validacao.validar(p)
    assert not _regra(res, "R06").aprovada      # DF 2024 = 279 pontos/100 km², fora da faixa
    assert not _regra(res, "R05").aprovada      # há valores antes de 2021


def test_defeito_v2_recarga_colada_por_posicao_e_detectado(painel):
    """Versão 2 do artigo: a coluna da aba 2018-2025 (8 linhas por UF) foi colada por posição
    num painel 2018-2024 (7 linhas por UF), deslocando valores entre UFs e anos."""
    p = painel.copy().sort_values(["id", "ano"]).reset_index(drop=True)
    origem = p[p["ano"].between(2018, 2025)]["dens_recarga"].to_numpy()          # 8 por UF
    alvo = p.index[p["ano"].between(2018, 2024)]                                  # 7 por UF
    p["dens_recarga"] = np.nan
    p.loc[alvo, "dens_recarga"] = origem[: len(alvo)]
    res = validacao.validar(p)
    assert not _regra(res, "R05").aprovada


def test_defeito_pib_per_capita_em_escalas_diferentes_e_detectado(painel):
    """Na base consolidada, o PIB per capita de 2022-2024 está em logaritmo e o de 2018-2021 em nível."""
    res = validacao.validar(painel)
    r10 = _regra(res, "R10")
    assert not r10.aprovada
    assert {e["ano"] for e in r10.exemplos} == {2022}


def test_pib_em_escala_unica_passa(painel):
    p = painel.copy()
    p["pib_pc"] = 20.0 * 1.03 ** (p["ano"] - 2006)      # série suave e plausível
    assert _regra(validacao.validar(p), "R10").aprovada
