"""Parâmetros do pipeline. Toda premissa numérica do estudo fica aqui, num só lugar."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
BRUTO = RAIZ / "dados" / "bruto"
INTERMEDIARIO = RAIZ / "dados" / "intermediario"
FINAL = RAIZ / "dados" / "final"
SITE = RAIZ / "site"

# Arquivos brutos (nunca editados à mão; conferidos pelo manifesto de hashes)
ARQ_BASE_ABVE = BRUTO / "abve_base_consolidada_2025.xlsx"
ARQ_ANP = BRUTO / "anp_precos_semanais_estados_desde_2013.xlsx"
ARQ_ANEEL = BRUTO / "aneel_tarifas_estado_subgrupo_ano.csv"
ARQ_AREA = BRUTO / "ibge_area_territorial_uf_2024.csv"
ARQ_RECARGA_2026 = BRUTO / "abve_recarga_uf_fev2026.csv"
ARQ_RECARGA_TOTAIS = BRUTO / "recarga_totais_nacionais.csv"
ARQ_CONSUMO = BRUTO / "consumo_energetico_categorias.csv"
ARQ_MANIFESTO = BRUTO / "MANIFESTO.csv"

# Recorte temporal
ANO_INICIAL_SERIE = 2006
ANO_FINAL_SERIE = 2025
ANO_INICIAL_MODELO = 2018
ANO_FINAL_MODELO = 2024          # 2025 tem licenciamentos parciais (jan-abr) na fonte
ANO_INICIAL_RECARGA = 2021       # não há série estadual de recarga antes de 2021
ANO_RECARGA_OBSERVADA = 2026     # único ano com contagem observada por UF

# Faixas plausíveis usadas na validação
DENSIDADE_RECARGA_MAX = 50.0     # pontos por 100 km²; o máximo observado (DF 2026) é ~14
RAZAO_CUSTO_FAIXA = (0.05, 2.0)  # custo/km elétrico ÷ custo/km combustão

# Tarifa de energia para recarga: 75% residencial (B1), 25% comercial (média de B3 e A4)
PESO_TARIFA_RESIDENCIAL = 0.75
PESO_TARIFA_COMERCIAL = 0.25

# Na ANP, preços em R$/litro (GNV em R$/m³). Na ANEEL, tarifas em R$/MWh.
FATOR_MWH_PARA_KWH = 1 / 1000
