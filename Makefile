# Atalhos (Linux/macOS/Git Bash). No Windows sem make, use os comandos python equivalentes do README.
.PHONY: instalar pipeline estrito refazer testes manifesto limpar

instalar:
	python -m pip install -e ".[dev]"

pipeline:
	python -m eletromob

estrito:
	python -m eletromob --estrito

refazer:
	python -m eletromob --refazer

testes:
	python -m pytest --cov=eletromob --cov-report=term-missing

manifesto:   ## só ao adicionar ou substituir um arquivo bruto de propósito
	python -c "from eletromob import manifesto; manifesto.gerar()"

limpar:
	rm -rf dados/intermediario/*.parquet dados/final/* site/index.html
