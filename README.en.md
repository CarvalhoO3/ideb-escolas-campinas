# IDEB of Campinas public schools: the targets and where progress stalled

[Português](README.md) | English

**Question:** are the public schools of Campinas (São Paulo, Brazil) meeting their IDEB targets, and if not, what is holding the score back?

IDEB is Brazil's official basic education index (0 to 10), published by INEP. It is the standardized SAEB test score (N, learning in Portuguese and math) multiplied by the pass rate indicator (P).

**Result in 30 seconds** (INEP, IDEB 2005 to 2025):

- In 2025, only **14.5% of the 117 public lower secondary schools** (grades 6 to 9) had reached the final target of the cycle, set for 2021.
- The public network's IDEB was below its 2019 level in **all 3 stages**: 6.4 vs 6.5 in grades 1 to 5, 5.0 vs 5.2 in grades 6 to 9 and 4.3 vs 4.4 in high school.
- Pass rates barely moved (95.8% to 95.9% in grades 6 to 9). The test score fell, and it alone took 0.21 points off the grades 6 to 9 IDEB.

**[Open the dashboard](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html)** (in Portuguese)

![IDEB of the Campinas public network, São Paulo state and Brazil, 2005 to 2025](graficos/serie_ideb.png)

## Data

- **Source:** [INEP IDEB results](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), 2025 release (2005 to 2025 series), by school, municipality, state and country.
- **License:** the two official sources state different licenses, and this project shows both. The footer of the [INEP website](https://www.gov.br/inep/pt-br) states Creative Commons Attribution-NoDerivatives 3.0 (CC BY-ND 3.0). The [dataset page at Brazil's open data portal](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb), published by INEP, states Creative Commons Attribution (CC BY). For that reason the project publishes only aggregated results and a per-school extract (IDEB, target and scores of the Campinas public schools), always citing the source, and does not redistribute the original spreadsheets. Source: INEP.
- **Scope:** 212 state, municipal and federal public schools in Campinas, compared with São Paulo state and Brazil.

## What was done

- **SQL (SQLite):** eight queries in `sql/`, run by `analise.py`, with CTEs and window functions (`LAG` to compare each school with its previous edition, `ROW_NUMBER` to list the schools that improved most).
- **Statistics (Python, numpy):** bootstrap confidence intervals and permutation tests. In grades 1 to 5, state schools averaged 6.8 and municipal schools 5.8 in 2025, a 1.0 point gap (95% interval 0.7 to 1.2; permutation p-value below 0.001). The test shows the gap is real, not why it exists: the two networks serve different neighborhoods and this data has no socioeconomic information.
- **Decomposition:** since IDEB = N × P, the 2019 to 2025 change splits into a learning part and a pass rate part.
- **Dashboard:** plain HTML, CSS and JavaScript, with filters by stage and network and a school search.

## What I would do with this

Focus on learning in grades 6 to 9, especially math, and on municipal schools in grades 1 to 5. Municipal schools are where the gap to the target is largest, but that does not prove the network is the cause: the two networks serve different neighborhoods and this data has no socioeconomic information. Pass rates are already near the ceiling, so future gains have to come from test scores.

## How to run

Python 3.9+ with pandas, numpy, matplotlib and openpyxl. Download the INEP files into `dados/` (PowerShell commands in the [Portuguese README](README.md#como-rodar)), then:

```
python -I analise.py
```

It rebuilds `resultados/` (CSVs, `numeros.json`), `graficos/` and `painel.html`.
