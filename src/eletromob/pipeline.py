"""Orquestração: bruto → intermediário → painel → validação → saídas → estimação → site.

Uso:
    python -m eletromob              # roda tudo e grava o relatório; avisa se houver erro de validação
    python -m eletromob --estrito    # interrompe com código 1 se alguma regra de severidade "erro" falhar
    python -m eletromob --refazer    # ignora o cache da camada intermediária
"""
import argparse
import json
import sys
import time

import pandas as pd

from . import config, conferencia, estimacao, integracao, manifesto, saidas, validacao, variaveis
from .fontes import base_abve, precos_energia, territorio_recarga


def _cache(nome: str, func, refazer: bool) -> pd.DataFrame:
    """Camada intermediária: uma tabela limpa por fonte, em Parquet."""
    config.INTERMEDIARIO.mkdir(parents=True, exist_ok=True)
    arq = config.INTERMEDIARIO / f"{nome}.parquet"
    if arq.exists() and not refazer:
        return pd.read_parquet(arq)
    df = func()
    df.to_parquet(arq, index=False)
    return df


def construir(refazer: bool = False, log=print) -> dict:
    t0 = time.time()
    manifesto.conferir()
    log("[1/6] Manifesto conferido: arquivos brutos íntegros")

    lic = _cache("licenciamentos", base_abve.licenciamentos, refazer)
    dip = _cache("dipva", base_abve.dipva, refazer)
    pib = _cache("pib_per_capita", base_abve.pib_per_capita, refazer)
    pop = _cache("populacao", base_abve.populacao, refazer)
    comb = _cache("precos_combustiveis", precos_energia.combustiveis, refazer)
    tar = _cache("tarifas_energia", precos_energia.tarifas, refazer)
    area = _cache("area", territorio_recarga.area, refazer)
    cons = precos_energia.consumo()
    obs = territorio_recarga.recarga_observada()
    totais = territorio_recarga.totais_nacionais()
    log(f"[2/6] Extração: {len(lic):,} linhas de licenciamento, {len(comb)} UF-anos de preços, {len(tar)} de tarifas")

    agreg = variaveis.agregados_licenciamento(lic)
    proxy = territorio_recarga.recarga_proxy(agreg[["sigla", "ano", "ves"]], totais)
    rec = variaveis.densidade_recarga(proxy, area)
    razao = variaveis.razao_custo(lic, comb, tar, cons)
    pv = variaveis._preco_vetor(comb)
    painel = integracao.montar_painel(agreg, dip, pib, pop, area, pv, tar, razao, rec)
    log(f"[3/6] Painel integrado: {len(painel)} linhas UF-ano, {painel.shape[1]} colunas")

    res = validacao.validar(painel, totais, obs)
    conf = conferencia.conferir(painel)
    saidas.gravar_painel(painel)
    saidas.relatorio_validacao(res, conf)
    falhas = [r for r in res if not r.aprovada]
    log(f"[4/6] Validação: {sum(r.aprovada for r in res)}/{len(res)} regras aprovadas"
        + ("" if not falhas else " — falharam: " + ", ".join(f"{r.codigo} ({r.severidade})" for r in falhas)))

    est = estimacao.estimar_todas(painel)
    tab = estimacao.tabela(est)
    saidas.gravar_resultados(tab)
    log(f"[5/6] Estimação: {len(est)} modelos gravados em dados/final/resultados_modelo.csv")

    modelos = json.loads((config.SITE / "modelo_coeficientes.json").read_text(encoding="utf-8"))
    modelos["pipeline"] = saidas.modelo_pipeline(est, res)
    saidas.gerar_site(saidas.dados_site(painel, obs), modelos, saidas.qualidade(res, conf, painel))
    log(f"[6/6] Site gerado em site/index.html ({time.time() - t0:.1f} s no total)")
    return {"painel": painel, "validacao": res, "conferencia": conf, "estimativas": est, "tabela": tab}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eletromob", description="Pipeline de dados do Observatório da Eletromobilidade")
    ap.add_argument("--estrito", action="store_true", help="sai com código 1 se alguma regra de erro falhar")
    ap.add_argument("--refazer", action="store_true", help="refaz a camada intermediária")
    a = ap.parse_args(argv)
    out = construir(refazer=a.refazer)
    if validacao.tem_erro(out["validacao"]):
        print("\nATENÇÃO: há regras de erro reprovadas. Veja dados/final/relatorio_validacao.md")
        return 1 if a.estrito else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
