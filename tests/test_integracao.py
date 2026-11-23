"""O painel do pipeline reproduz a base usada no Stata e a série de recarga legada."""
import pandas as pd

from eletromob import config, manifesto


def test_manifesto_confere_arquivos_brutos():
    assert manifesto.conferir()


def test_painel_bate_com_a_base_usada_no_stata(resultado):
    conf = resultado["conferencia"]
    assert (conf["comparadas"] == 189).all()
    assert (conf["diferentes"] == 0).all(), conf.to_string()


def test_recarga_2021_2024_identica_ao_script_legado(painel):
    leg = pd.read_csv(config.RAIZ / "tests" / "fixtures" / "recarga_legado.csv", sep=";")
    leg = leg.rename(columns={"UF": "sigla", "ANO": "ano", "PONTOS_RECARGA": "legado"})
    m = leg[leg["ano"].between(2021, 2024)].merge(painel, on=["sigla", "ano"])
    assert len(m) == 108
    assert (m["legado"] == m["pontos_recarga"]).all()


def test_defasagem_respeita_a_chave_uf_ano(painel):
    df = painel.set_index(["sigla", "ano"])
    assert df.loc[("DF", 2024), "lag_dens_recarga"] == df.loc[("DF", 2023), "dens_recarga"]
    assert pd.isna(df.loc[("DF", 2021), "lag_dens_recarga"])
    assert pd.isna(df.loc[("AC", 2006), "lag_dens_recarga"])


def test_site_gerado_com_dados_modelos_e_qualidade(resultado):
    html = (config.SITE / "index.html").read_text(encoding="utf-8")
    for marcador in ("__DATA__", "__MODELOS__", "__QUALIDADE__"):
        assert marcador not in html
    assert '"pipeline"' in html and '"stata"' in html
    assert '"R10"' in html                      # a seção de qualidade traz as regras
