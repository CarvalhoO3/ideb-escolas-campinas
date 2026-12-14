# Only 17 of 117 Campinas public lower secondary schools reached their IDEB target

[Português](README.md) | English

In 2025, 14.5% of the public schools in Campinas (São Paulo, Brazil) that teach grades 6 to 9 had reached the final target INEP set for 2021. The city slipped in all three stages: the public network's IDEB was 6.4 in grades 1 to 5 (6.5 in 2019), 5.0 in grades 6 to 9 (5.2) and 4.3 in high school (4.4). Pass rates barely moved. What fell was the SAEB test score, which alone took 0.21 points off the grades 6 to 9 IDEB.

IDEB is Brazil's official basic education index (0 to 10), published by INEP: the standardized SAEB score in Portuguese and math (N) multiplied by the pass rate (P). The figures come from INEP's official spreadsheets, 2005 to 2025, for 212 public schools, compared with São Paulo state and Brazil. The [dashboard](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html) (in Portuguese) has a search by school name.

![IDEB of the Campinas public network, São Paulo state and Brazil, 2005 to 2025](graficos/serie_ideb.png)

## The test score fell, the pass rate stayed

In grades 6 to 9, the pass rate went from 95.8% to 95.9% between 2019 and 2025, while the 9th grade math average fell from 263.3 to 255.4 on the SAEB scale. Brazil as a whole rose over the same period, pulled by pass rates; Campinas no longer has that lever, with 73.1% of its grades 6 to 9 schools already passing 95% or more of students. Across schools, the test score alone tracks 93% of the IDEB differences and the pass rate 28%.

## State and municipal schools

In grades 1 to 5, state schools averaged 6.8 in 2025 and municipal schools 5.8, a 1.0 point gap. A bootstrap with 5,000 resamples puts it between 0.7 and 1.2 points (95% interval), and a permutation test gives a p-value below 0.001. The test shows the gap is real; it cannot say why, because the two networks serve different neighborhoods and this data has no socioeconomic information.

## How it was done

Eight SQL queries in `sql/` (SQLite), run by `analise.py`, with CTEs and window functions: `LAG` compares each school with its previous edition, `ROW_NUMBER` lists the schools that improved most. The 2021 pandemic edition was the worst: 87.6% of grades 1 to 5 schools fell. Statistics in Python with numpy; dashboard in plain HTML, CSS and JavaScript.

## Limits

Targets end in 2021, so 2025 is measured against the 2021 target. 2021 had relaxed pass rules and fewer test takers. Schools without enough SAEB participation have no IDEB that year. Nothing here explains why a school rose or fell.

## Where to act

Focus on learning in grades 6 to 9, especially math, and on municipal schools in grades 1 to 5, where the gap to the target is largest. With pass rates near the ceiling, future gains have to come from test scores. Before choosing where to act, I would cross these figures with each school's socioeconomic indicator (INSE, also from INEP).

## Source and license

[INEP IDEB results](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), 2025 release (2005 to 2025 series). The two official sources state different licenses, and this project shows both. The footer of the [INEP website](https://www.gov.br/inep/pt-br) states Creative Commons Attribution-NoDerivatives 3.0 (CC BY-ND 3.0). The [dataset page at Brazil's open data portal](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb), published by INEP, states Creative Commons Attribution (CC BY). For that reason the project publishes only aggregated results and a per-school extract (IDEB, target and scores of the Campinas public schools), always citing the source, and does not redistribute the original spreadsheets. Source: INEP.

## Rerun

Python 3.9+ with pandas, numpy, matplotlib and openpyxl. Download the INEP files into `dados/` (PowerShell commands in the [Portuguese README](README.md#para-refazer-as-contas)), then run `python -I analise.py`. It rebuilds `resultados/`, `graficos/` and `painel.html`.
