"""Manifesto da camada bruta: registra de onde veio cada arquivo e confere se ele não mudou.

Algumas fontes (ABVE Data, ANFAVEA, legislações estaduais) não oferecem API e são baixadas
manualmente. O manifesto garante a rastreabilidade: se um arquivo bruto for alterado, o
pipeline para antes de produzir qualquer resultado.
"""
import csv
import hashlib
from pathlib import Path

from . import config

FONTES = {
    "abve_base_consolidada_2025.xlsx": (
        "Base consolidada do projeto (Renavam/ANFAVEA por UF, categoria e combustível; DIPVA; PIB per capita; população)",
        "Planilha Vendas_VE_por_Estado_ABVE_Dados_2025.xlsx mantida pelos orientadores",
    ),
    "anp_precos_semanais_estados_desde_2013.xlsx": (
        "ANP - Levantamento de Preços de Combustíveis, série semanal por estado",
        "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/serie-historica-do-levantamento-de-precos",
    ),
    "aneel_tarifas_estado_subgrupo_ano.csv": (
        "ANEEL - Tarifas homologadas (TE+TUSD) por distribuidora, agregadas por UF, subgrupo e ano",
        "Gerado por coleta_legado/energia.py a partir da base de tarifas da ANEEL",
    ),
    "ibge_area_territorial_uf_2024.csv": ("IBGE - Áreas territoriais 2024", "https://www.ibge.gov.br/geociencias/organizacao-do-territorio/estrutura-territorial/15761-areas-dos-municipios.html"),
    "abve_recarga_uf_fev2026.csv": ("ABVE Data / Tupi Mobilidade - Eletropostos por estado, fev/2026", "https://abve.org.br/abve-data/"),
    "recarga_totais_nacionais.csv": ("Totais nacionais de pontos de recarga 2021-2026", "ABVE/Tupi Mobilidade e EPE (PDE 2035)"),
    "consumo_energetico_categorias.csv": ("Eficiência energética por categoria e vetor", "Inmetro/PBEV, EPE, ICCT; linhas 'a confirmar' são premissas"),
}


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def gerar(caminho: Path = config.ARQ_MANIFESTO) -> None:
    """Cria o manifesto a partir dos arquivos presentes. Rodar só quando um bruto novo for adicionado."""
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquivo", "sha256", "bytes", "descricao", "origem"])
        for nome in sorted(FONTES):
            arq = config.BRUTO / nome
            desc, origem = FONTES[nome]
            w.writerow([nome, sha256(arq), arq.stat().st_size, desc, origem])


class ArquivoBrutoAlterado(Exception):
    pass


def conferir(caminho: Path = config.ARQ_MANIFESTO) -> list[str]:
    """Confere cada arquivo do manifesto. Levanta erro se algum faltar ou tiver mudado."""
    problemas = []
    with open(caminho, encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            arq = config.BRUTO / linha["arquivo"]
            if not arq.exists():
                problemas.append(f"{linha['arquivo']}: arquivo ausente")
            elif sha256(arq) != linha["sha256"]:
                problemas.append(f"{linha['arquivo']}: conteúdo diferente do registrado no manifesto")
    if problemas:
        raise ArquivoBrutoAlterado("; ".join(problemas))
    return [l for l in FONTES]
