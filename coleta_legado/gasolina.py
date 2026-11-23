from pathlib import Path
import unicodedata

import pandas as pd


ARQUIVO_EXCEL = Path(__file__).with_name("semanal-estados-desde-2013.xlsx")
ARQUIVO_CSV = Path(__file__).with_name("preco_medio_revenda_estado_produto_ano.csv")
INDICE_ABA = 0
COLUNAS_MANTIDAS = [
    "DATA INICIAL",
    "DATA FINAL",
    "REGIAO",
    "ESTADO",
    "PRODUTO",
    "UNIDADE DE MEDIDA",
    "PRECO MEDIO REVENDA",
]


def normalizar_texto(texto):
    texto = str(texto).strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return texto.upper()


def carregar_excel_em_dataframe(caminho_arquivo=ARQUIVO_EXCEL):
    """
    Carrega o Excel em um DataFrame.

    A tabela util comeca na linha 18 do arquivo.
    """
    caminho_arquivo = Path(caminho_arquivo)

    if not caminho_arquivo.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_arquivo}")

    dataframe = pd.read_excel(
        caminho_arquivo,
        sheet_name=INDICE_ABA,
        header=17,
        usecols=[0, 1, 2, 3, 4, 6, 7],
    )

    dataframe.columns = [normalizar_texto(coluna) for coluna in dataframe.columns]
    dataframe = dataframe[COLUNAS_MANTIDAS]

    return dataframe.dropna(how="all").reset_index(drop=True)


def valores_unicos(df, coluna):
    coluna_normalizada = normalizar_texto(coluna)

    if coluna_normalizada not in df.columns:
        raise KeyError(
            f"Coluna nao encontrada: {coluna}. Colunas disponiveis: {list(df.columns)}"
        )

    return df[coluna_normalizada].dropna().c.reset_index(drop=True)


def calcular_preco_medio_revenda_por_estado_produto_e_ano(df):
    dataframe = df.copy()
    dataframe["DATA INICIAL"] = pd.to_datetime(dataframe["DATA INICIAL"], errors="coerce")
    dataframe["PRECO MEDIO REVENDA"] = pd.to_numeric(
        dataframe["PRECO MEDIO REVENDA"], errors="coerce"
    )
    dataframe["ANO"] = dataframe["DATA INICIAL"].dt.year

    dataframe = dataframe.dropna(
        subset=["ANO", "ESTADO", "PRODUTO", "PRECO MEDIO REVENDA"]
    )
    dataframe = dataframe[dataframe["ANO"] >= 2013]

    resultado = (
        dataframe.groupby(["ESTADO", "PRODUTO", "ANO"], as_index=False)[
            "PRECO MEDIO REVENDA"
        ]
        .mean()
        .sort_values(["ESTADO", "PRODUTO", "ANO"])
        .reset_index(drop=True)
    )

    resultado["PRECO MEDIO REVENDA"] = resultado["PRECO MEDIO REVENDA"].round(2)

    return resultado


def salvar_dataframe_em_csv(df, caminho_arquivo=ARQUIVO_CSV):
    caminho_arquivo = Path(caminho_arquivo)
    df.to_csv(caminho_arquivo, index=False, encoding="utf-8-sig", sep=";")
    return caminho_arquivo


if __name__ == "__main__":
    df = carregar_excel_em_dataframe()
    preco_medio_por_estado_produto_e_ano = (
        calcular_preco_medio_revenda_por_estado_produto_e_ano(df)
    )
    caminho_csv = salvar_dataframe_em_csv(preco_medio_por_estado_produto_e_ano)
    print(f"CSV salvo em: {caminho_csv}")
