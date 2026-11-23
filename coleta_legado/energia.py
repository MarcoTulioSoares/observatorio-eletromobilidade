from pathlib import Path
import unicodedata

import pandas as pd


ARQUIVO_EXCEL = Path(__file__).with_name("energia.xlsx")
ARQUIVO_MAPA = Path(__file__).with_name("mapa_distribuidora_estado.csv")
ARQUIVO_OUVIDORIA = Path(__file__).with_name("aneel_ouvidoria_sigagente_uf_counts.csv")
ARQUIVO_CSV = Path(__file__).with_name("preco_medio_te_tusd_estado_subgrupo_ano.csv")
ARQUIVO_MAPA_NACIONAL = Path(__file__).with_name("mapa_sigagente_estado_nacional.csv")
URL_CSV_TARIFAS_ANEEL = (
    "https://dadosabertos.aneel.gov.br/dataset/"
    "5a583f3e-1646-4f67-bf0f-69db4203e89e/resource/"
    "fcf2906c-7c32-4b9b-a637-054e7a5234f4/download/"
    "tarifas-homologadas-distribuidoras-energia-eletrica.csv"
)

COLUNA_DATA = "Início Vigência"
COLUNA_SUBGRUPO = "Subgrupo"
COLUNAS_PRECO = ["TUSD", "TE"]

LIMIAR_MIN_QTD_OUVIDORIA = 200
LIMIAR_MIN_PARTICIPACAO_UF = 0.95
LIMIAR_MAX_SEGUNDA_UF = 0.02

SIGLAS_IGNORADAS = {""}
CHAVES_IGNORADAS = {"NAO INFORMADO"}

OVERRIDES_MANUAIS = {
    "CASTRO-DIS": {
        "estados": "PR",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Alias nacional da Castro-DIS.",
    },
    "CERAL-DIS": {
        "estados": "PR",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Alias nacional da Ceral DIS.",
    },
    "CERSAD DISTRIBUI": {
        "estados": "SC",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Nome truncado da Cersad.",
    },
    "CERTEL ENERGIA": {
        "estados": "RS",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Alias nacional da Certel.",
    },
    "CPFL LESTE PAULI": {
        "estados": "SP",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Nome truncado da CPFL Leste Paulista.",
    },
    "CPFL SUL PAULIST": {
        "estados": "SP",
        "origem": "manual_alias_mapa_curado",
        "observacao": "Nome truncado da CPFL Sul Paulista.",
    },
    "CPFL JAGUARI": {
        "estados": "SP",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "UF dominante na ouvidoria e concessao paulista.",
    },
    "EBO": {
        "estados": "PB",
        "origem": "manual_fonte_oficial_aneel",
        "observacao": "Energisa Borborema, concessao na Paraiba.",
    },
    "EEB": {
        "estados": "MG|SP",
        "origem": "manual_fonte_oficial_aneel",
        "observacao": "Empresa Eletrica Bragantina, concessao em SP e MG.",
    },
    "ENF": {
        "estados": "RJ",
        "origem": "manual_fonte_oficial_aneel",
        "observacao": "Energisa Nova Friburgo, concessao no Rio de Janeiro.",
    },
    "EFLJC": {
        "estados": "SC",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "Empresa Forca e Luz Joao Cesa, concentrada em Santa Catarina.",
    },
    "EFLUL": {
        "estados": "SC",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "Empresa Forca e Luz de Urussanga, concentrada em Santa Catarina.",
    },
    "ELEKTRO": {
        "estados": "MS|SP",
        "origem": "manual_multi_uf",
        "observacao": "Concessao historica da Elektro em Sao Paulo e Mato Grosso do Sul.",
    },
    "EMR": {
        "estados": "MG|RJ",
        "origem": "manual_multi_uf",
        "observacao": "Alias de Energisa Minas-Rio.",
    },
    "ESS": {
        "estados": "MG|SP",
        "origem": "manual_multi_uf",
        "observacao": "Alias de Energisa Sul-Sudeste com cobertura material em SP e MG.",
    },
    "MUXENERGIA": {
        "estados": "RS",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "UF dominante na ouvidoria.",
    },
    "PACTO ENERGIA PR": {
        "estados": "PR",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "UF dominante na ouvidoria.",
    },
    "SULGIPE": {
        "estados": "SE",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "Companhia sul-sergipana, concentrada em Sergipe.",
    },
    "UHENPAL": {
        "estados": "RS",
        "origem": "manual_ouvidoria_dominante",
        "observacao": "UF dominante na ouvidoria.",
    },
    "NAO INFORMADO": {
        "estados": "",
        "origem": "ignorado",
        "observacao": "Sigla residual sem distribuidora identificavel.",
    },
}


def reparar_mojibake(texto):
    if not isinstance(texto, str):
        return texto

    if not any(marca in texto for marca in ("\u00c3", "\u00c2", "\ufffd")):
        return texto

    try:
        return texto.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


def normalizar_texto(valor):
    if pd.isna(valor):
        return ""

    texto = reparar_mojibake(str(valor).strip())
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return " ".join(texto.upper().split())


def converter_coluna_data(serie):
    serie_sem_nulos = serie.dropna()

    if serie_sem_nulos.empty:
        return pd.to_datetime(serie, errors="coerce")

    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_datetime(serie, unit="D", origin="1899-12-30", errors="coerce")

    return pd.to_datetime(serie, errors="coerce")


def normalizar_valor_monetario(serie):
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce")

    texto = serie.astype(str).str.strip()
    texto = texto.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})
    texto = texto.str.replace(".", "", regex=False)
    texto = texto.str.replace(",", ".", regex=False)
    texto = texto.str.replace(r"^\.([0-9]+)$", r"0.\1", regex=True)
    return pd.to_numeric(texto, errors="coerce")


def carregar_excel_em_dataframe(caminho_arquivo=ARQUIVO_EXCEL):
    caminho_arquivo = Path(caminho_arquivo)

    if not caminho_arquivo.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_arquivo}")

    return pd.read_excel(caminho_arquivo)


def carregar_tarifas_nacionais_aneel(caminho_arquivo=URL_CSV_TARIFAS_ANEEL):
    return pd.read_csv(
        caminho_arquivo,
        sep=";",
        encoding="cp1252",
        low_memory=False,
        usecols=["SigAgente", "DatInicioVigencia", "DscSubGrupo", "VlrTUSD", "VlrTE"],
    )


def padronizar_dataframe_tarifas(df):
    if {"SigAgente", "DatInicioVigencia", "DscSubGrupo", "VlrTUSD", "VlrTE"}.issubset(df.columns):
        dataframe = df.rename(
            columns={
                "SigAgente": "SIGLA",
                "DatInicioVigencia": "DATA_INICIO",
                "DscSubGrupo": "SUBGRUPO",
                "VlrTUSD": "TUSD",
                "VlrTE": "TE",
            }
        )
    elif {"Sigla", "Início Vigência", "Subgrupo", "TUSD", "TE"}.issubset(df.columns):
        dataframe = df.rename(
            columns={
                "Sigla": "SIGLA",
                "Início Vigência": "DATA_INICIO",
                "Subgrupo": "SUBGRUPO",
            }
        )
    else:
        raise ValueError("Colunas esperadas nao encontradas na base tarifaria.")

    dataframe = dataframe[["SIGLA", "DATA_INICIO", "SUBGRUPO", "TUSD", "TE"]].copy()
    dataframe["SIGLA_CHAVE"] = dataframe["SIGLA"].map(normalizar_texto)
    dataframe["DATA_INICIO"] = converter_coluna_data(dataframe["DATA_INICIO"])
    dataframe["SUBGRUPO"] = dataframe["SUBGRUPO"].astype(str).str.strip()
    dataframe["TUSD"] = normalizar_valor_monetario(dataframe["TUSD"])
    dataframe["TE"] = normalizar_valor_monetario(dataframe["TE"])
    return dataframe


def carregar_mapa_distribuidora_estado(caminho_arquivo=ARQUIVO_MAPA):
    caminho_arquivo = Path(caminho_arquivo)

    if not caminho_arquivo.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_arquivo}")

    mapa = pd.read_csv(caminho_arquivo, encoding="utf-8-sig")
    mapa["SIGLA_CHAVE"] = mapa["SIGLA_PLANILHA"].map(normalizar_texto)

    duplicadas = mapa[mapa["SIGLA_CHAVE"].duplicated(keep=False)]
    if not duplicadas.empty:
        siglas = sorted(duplicadas["SIGLA_PLANILHA"].unique())
        raise ValueError(f"Siglas duplicadas no mapa auxiliar: {siglas}")

    return mapa


def carregar_mapa_curado_por_chave(caminho_arquivo=ARQUIVO_MAPA):
    mapa = carregar_mapa_distribuidora_estado(caminho_arquivo)
    registros = []

    for _, linha in mapa.iterrows():
        for coluna_sigla in ("SIGLA_PLANILHA", "SIGLA_OFICIAL"):
            chave = normalizar_texto(linha[coluna_sigla])
            if not chave:
                continue
            registros.append(
                {
                    "SIGLA_CHAVE": chave,
                    "ESTADOS": linha["ESTADOS"],
                    "ORIGEM_MAPEAMENTO": "mapa_curado",
                    "OBSERVACAO_MAPEAMENTO": f"Referencia: {linha[coluna_sigla]}",
                }
            )

    mapa_expandido = pd.DataFrame(registros).drop_duplicates("SIGLA_CHAVE", keep="first")
    conflitos = mapa_expandido.groupby("SIGLA_CHAVE")["ESTADOS"].nunique()
    conflitos = conflitos[conflitos > 1]
    if not conflitos.empty:
        raise ValueError(f"Conflitos no mapa curado expandido: {sorted(conflitos.index)}")
    return mapa_expandido


def adicionar_estado_por_distribuidora(
    df, caminho_mapa=ARQUIVO_MAPA, explodir_multiplos_estados=True
):
    dataframe = df.copy()
    mapa = carregar_mapa_distribuidora_estado(caminho_mapa)

    dataframe["SIGLA_CHAVE"] = dataframe["Sigla"].map(normalizar_texto)

    colunas_mapa = [
        "SIGLA_CHAVE",
        "SIGLA_OFICIAL",
        "ESTADOS",
        "FONTE",
        "CONFIANCA",
        "OBSERVACAO",
    ]
    dataframe = dataframe.merge(
        mapa[colunas_mapa],
        on="SIGLA_CHAVE",
        how="left",
        validate="m:1",
    )

    faltantes = sorted(dataframe.loc[dataframe["ESTADOS"].isna(), "Sigla"].drop_duplicates())
    if faltantes:
        raise ValueError(f"Distribuidoras sem estado mapeado: {faltantes}")

    if explodir_multiplos_estados:
        dataframe["ESTADO"] = dataframe["ESTADOS"].map(lambda valor: valor.split("|"))
        dataframe = dataframe.explode("ESTADO", ignore_index=True)

    return dataframe.drop(columns=["SIGLA_CHAVE"])


def carregar_fallback_ouvidoria(caminho_arquivo=ARQUIVO_OUVIDORIA):
    caminho_arquivo = Path(caminho_arquivo)

    if not caminho_arquivo.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_arquivo}")

    dataframe = pd.read_csv(caminho_arquivo)
    dataframe = dataframe.dropna(subset=["SigAgente", "SigUF"])
    dataframe["SIGLA_CHAVE"] = dataframe["SigAgente"].map(normalizar_texto)

    agregada = (
        dataframe.groupby(["SIGLA_CHAVE", "SigUF"], as_index=False)["qtd"]
        .sum()
        .sort_values(["SIGLA_CHAVE", "qtd", "SigUF"], ascending=[True, False, True])
        .reset_index(drop=True)
    )

    registros = []
    for chave, grupo in agregada.groupby("SIGLA_CHAVE", sort=False):
        total = grupo["qtd"].sum()
        primeira = grupo.iloc[0]
        segunda_qtd = grupo.iloc[1]["qtd"] if len(grupo) > 1 else 0
        participacao = primeira["qtd"] / total if total else 0
        participacao_segunda = segunda_qtd / total if total else 0

        if (
            total >= LIMIAR_MIN_QTD_OUVIDORIA
            and participacao >= LIMIAR_MIN_PARTICIPACAO_UF
            and participacao_segunda <= LIMIAR_MAX_SEGUNDA_UF
        ):
            registros.append(
                {
                    "SIGLA_CHAVE": chave,
                    "ESTADOS": primeira["SigUF"],
                    "ORIGEM_MAPEAMENTO": "ouvidoria_dominante",
                    "OBSERVACAO_MAPEAMENTO": (
                        f"UF dominante={primeira['SigUF']}; share={participacao:.4f}; total={int(total)}"
                    ),
                }
            )

    return pd.DataFrame(registros)


def carregar_overrides_manuais():
    registros = []
    for chave, definicao in OVERRIDES_MANUAIS.items():
        registros.append(
            {
                "SIGLA_CHAVE": chave,
                "ESTADOS": definicao["estados"],
                "ORIGEM_MAPEAMENTO": definicao["origem"],
                "OBSERVACAO_MAPEAMENTO": definicao["observacao"],
            }
        )
    return pd.DataFrame(registros)


def construir_mapa_sigagente_estado_nacional(siglas, caminho_saida=None):
    curado = carregar_mapa_curado_por_chave()
    fallback = carregar_fallback_ouvidoria()
    overrides = carregar_overrides_manuais()

    curado_por_chave = curado.set_index("SIGLA_CHAVE").to_dict("index")
    fallback_por_chave = fallback.set_index("SIGLA_CHAVE").to_dict("index")
    overrides_por_chave = overrides.set_index("SIGLA_CHAVE").to_dict("index")

    registros = []
    faltantes = []

    for sigla in sorted({sigla for sigla in siglas.dropna().astype(str)}):
        chave = normalizar_texto(sigla)
        if chave in SIGLAS_IGNORADAS:
            continue

        registro = {
            "SIGLA_ANEEL": sigla,
            "SIGLA_CHAVE": chave,
            "ESTADOS": "",
            "ORIGEM_MAPEAMENTO": "",
            "OBSERVACAO_MAPEAMENTO": "",
        }

        if chave in overrides_por_chave:
            override = overrides_por_chave[chave]
            registro["ESTADOS"] = override["ESTADOS"]
            registro["ORIGEM_MAPEAMENTO"] = override["ORIGEM_MAPEAMENTO"]
            registro["OBSERVACAO_MAPEAMENTO"] = override["OBSERVACAO_MAPEAMENTO"]
        elif chave in curado_por_chave:
            curado_registro = curado_por_chave[chave]
            registro["ESTADOS"] = curado_registro["ESTADOS"]
            registro["ORIGEM_MAPEAMENTO"] = curado_registro["ORIGEM_MAPEAMENTO"]
            registro["OBSERVACAO_MAPEAMENTO"] = curado_registro["OBSERVACAO_MAPEAMENTO"]
        elif chave in fallback_por_chave:
            fallback_registro = fallback_por_chave[chave]
            registro["ESTADOS"] = fallback_registro["ESTADOS"]
            registro["ORIGEM_MAPEAMENTO"] = fallback_registro["ORIGEM_MAPEAMENTO"]
            registro["OBSERVACAO_MAPEAMENTO"] = fallback_registro["OBSERVACAO_MAPEAMENTO"]

        if not registro["ESTADOS"] and chave not in CHAVES_IGNORADAS:
            faltantes.append(sigla)

        registros.append(registro)

    if faltantes:
        raise ValueError(f"Agentes sem estado mapeado: {sorted(faltantes)}")

    mapa = pd.DataFrame(registros)
    mapa = mapa.sort_values(["SIGLA_CHAVE", "SIGLA_ANEEL"]).drop_duplicates("SIGLA_CHAVE", keep="first")

    if caminho_saida:
        caminho_saida = Path(caminho_saida)
        mapa.to_csv(caminho_saida, index=False, encoding="utf-8-sig", sep=";")

    return mapa


def agregar_tarifas_por_estado_subgrupo_e_ano(dataframe):
    dataframe = dataframe.copy()
    dataframe["ANO"] = dataframe["DATA_INICIO"].dt.year
    dataframe = dataframe.dropna(subset=["ESTADO", "SUBGRUPO", "ANO", "TUSD", "TE"])
    dataframe = dataframe[dataframe["ANO"] >= 2013]
    dataframe = dataframe[dataframe["ESTADO"].astype(str).str.strip() != ""]

    resultado = (
        dataframe.groupby(["ESTADO", "SUBGRUPO", "ANO"], as_index=False)[["TUSD", "TE"]]
        .mean()
        .sort_values(["ESTADO", "SUBGRUPO", "ANO"])
        .reset_index(drop=True)
    )

    for coluna in COLUNAS_PRECO:
        resultado[coluna] = resultado[coluna].round(2)

    resultado["TOTAL"] = (resultado["TUSD"] + resultado["TE"]).round(2)
    return resultado


def calcular_preco_medio_te_tusd_por_estado_subgrupo_e_ano(df):
    if {"SigAgente", "DatInicioVigencia", "DscSubGrupo", "VlrTUSD", "VlrTE"}.issubset(df.columns):
        dataframe = padronizar_dataframe_tarifas(df)
        mapa = construir_mapa_sigagente_estado_nacional(
            dataframe["SIGLA"], caminho_saida=ARQUIVO_MAPA_NACIONAL
        )
        dataframe = dataframe.merge(
            mapa[["SIGLA_CHAVE", "ESTADOS"]],
            on="SIGLA_CHAVE",
            how="left",
            validate="m:1",
        )
        dataframe["ESTADO"] = dataframe["ESTADOS"].map(lambda valor: str(valor).split("|"))
        dataframe = dataframe.explode("ESTADO", ignore_index=True)
        return agregar_tarifas_por_estado_subgrupo_e_ano(dataframe)

    dataframe = adicionar_estado_por_distribuidora(df)
    dataframe = dataframe.rename(
        columns={
            "Sigla": "SIGLA",
            "Início Vigência": "DATA_INICIO",
            "Subgrupo": "SUBGRUPO",
        }
    )
    dataframe["DATA_INICIO"] = converter_coluna_data(dataframe["DATA_INICIO"])

    for coluna in COLUNAS_PRECO:
        dataframe[coluna] = normalizar_valor_monetario(dataframe[coluna])

    return agregar_tarifas_por_estado_subgrupo_e_ano(dataframe)


def salvar_dataframe_em_csv(df, caminho_arquivo=ARQUIVO_CSV):
    caminho_arquivo = Path(caminho_arquivo)
    df.to_csv(caminho_arquivo, index=False, encoding="utf-8-sig", sep=";", decimal=",")
    return caminho_arquivo


if __name__ == "__main__":
    df = carregar_tarifas_nacionais_aneel()
    resultado = calcular_preco_medio_te_tusd_por_estado_subgrupo_e_ano(df)
    caminho_csv = salvar_dataframe_em_csv(resultado)
    print(f"CSV salvo em: {caminho_csv}")
    print(f"Mapa salvo em: {ARQUIVO_MAPA_NACIONAL}")
