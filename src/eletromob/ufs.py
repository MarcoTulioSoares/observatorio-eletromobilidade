"""Catálogo das 27 unidades da federação: a chave de integração de todas as fontes."""
import unicodedata

import pandas as pd

# id segue a ordem alfabética do nome do estado, a mesma da base consolidada e do .dta do Stata
_UFS = [
    (1, "AC", "Acre", "Norte"), (2, "AL", "Alagoas", "Nordeste"), (3, "AP", "Amapá", "Norte"),
    (4, "AM", "Amazonas", "Norte"), (5, "BA", "Bahia", "Nordeste"), (6, "CE", "Ceará", "Nordeste"),
    (7, "DF", "Distrito Federal", "Centro-Oeste"), (8, "ES", "Espírito Santo", "Sudeste"),
    (9, "GO", "Goiás", "Centro-Oeste"), (10, "MA", "Maranhão", "Nordeste"),
    (11, "MT", "Mato Grosso", "Centro-Oeste"), (12, "MS", "Mato Grosso do Sul", "Centro-Oeste"),
    (13, "MG", "Minas Gerais", "Sudeste"), (14, "PA", "Pará", "Norte"), (15, "PB", "Paraíba", "Nordeste"),
    (16, "PR", "Paraná", "Sul"), (17, "PE", "Pernambuco", "Nordeste"), (18, "PI", "Piauí", "Nordeste"),
    (19, "RJ", "Rio de Janeiro", "Sudeste"), (20, "RN", "Rio Grande do Norte", "Nordeste"),
    (21, "RS", "Rio Grande do Sul", "Sul"), (22, "RO", "Rondônia", "Norte"), (23, "RR", "Roraima", "Norte"),
    (24, "SC", "Santa Catarina", "Sul"), (25, "SP", "São Paulo", "Sudeste"), (26, "SE", "Sergipe", "Nordeste"),
    (27, "TO", "Tocantins", "Norte"),
]

UFS = pd.DataFrame(_UFS, columns=["id", "sigla", "estado", "regiao"])
SIGLAS = list(UFS["sigla"])


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto).strip()).encode("ascii", "ignore").decode()
    return texto.upper()


_POR_NOME = {_normalizar(n): s for s, n in zip(UFS["sigla"], UFS["estado"])}


def sigla_de(valor: str) -> str:
    """Converte nome ou sigla de UF (com ou sem acento, qualquer caixa) para a sigla oficial."""
    v = _normalizar(valor)
    if v in SIGLAS:
        return v
    if v in _POR_NOME:
        return _POR_NOME[v]
    raise ValueError(f"UF não reconhecida: {valor!r}")
