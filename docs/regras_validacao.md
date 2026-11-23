# Regras de validação

| Código | Regra | Severidade | Defeito que previne |
|---|---|---|---|
| R00 | Tipos, domínios e unicidade da chave (esquema pandera) | erro | UF inexistente, ano fora do recorte, participação fora de [0, 1], DIPVA diferente de 0/1 |
| R01 | Chave UF-ano única | erro | Linhas duplicadas em junções |
| R02 | Painel completo: 27 UFs × todos os anos | erro | UF ou ano perdidos na extração |
| R03 | VEs ≤ total licenciado | erro | Colunas trocadas ou somadas em dobro |
| R04 | Participação de mercado presente em 2018–2024 | erro | Lacunas na variável dependente |
| R05 | Recarga só a partir de 2021 | erro | **Defeito real (v2):** coluna colada por posição, valores em anos sem dado |
| R06 | Densidade de recarga entre 0 e 50 pontos/100 km² | erro | **Defeito real (v1):** densidade de VEs usada no lugar da de recarga (DF = 279) |
| R07 | Soma das UFs = total nacional de recarga | erro | Erro no rateio da proxy |
| R08 | DIPVA preenchida em 2018–2024 | erro | UF sem codificação (RO 2024 em outra planilha) |
| R09 | Razão de custo entre 0,05 e 2 | erro | Mistura de unidades (R$/MWh × R$/kWh), razão invertida |
| R10 | PIB per capita sem saltos anuais fora de −25% a +35% | erro | **Defeito real (base):** PIB de 2022–2024 em logaritmo |
| R11 | Anos com licenciamento parcial fora do modelo | alerta | 2025 (jan–abr) misturado a anos completos |
| R12 | Proxy de 2025 até 20% acima da contagem observada de 2026 | alerta | Proxy que superestima a recarga onde há mais VEs |

Cada defeito real tem um teste automatizado em `tests/test_validacao.py` que o reproduz e confirma que a regra o detecta.
