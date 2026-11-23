import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture(scope="session")
def resultado():
    """Roda o pipeline uma vez por sessão de testes (usa o cache da camada intermediária)."""
    from eletromob import pipeline
    return pipeline.construir(log=lambda *_: None)


@pytest.fixture(scope="session")
def painel(resultado):
    return resultado["painel"]
