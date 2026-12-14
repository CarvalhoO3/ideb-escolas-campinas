# Campinas municipal schools in grades 1 to 5 lost, on average, 0.35 IDEB points through test scores between 2019 and 2025

[Português](README.md) | English

IDEB is Brazil's official basic education index (0 to 10), published by INEP: the standardized SAEB test score in Portuguese and math (N) multiplied by the pass rate (P). The question I asked: if the city government of Campinas (São Paulo, Brazil) wants to recover the IDEB lost since 2019, should it look at pass rates or at learning, and in which schools?

I compared every public school with itself between 2019 and 2025 and split its IDEB change into the part that came from the test score and the part that came from the pass rate. In grades 1 to 5, the average municipal school lost **0.35 IDEB points through the test score (95% interval: 0.20 to 0.50; 32 schools; p-value below 0.001)**. In grades 6 to 9 the loss was 0.37 (0.19 to 0.55; 21 schools). The pass rate part stayed between 0.00 and 0.08 points in every group. State schools in grades 1 to 5 came out at +0.13 with an interval from 0.00 to 0.27, which is consistent with no change.

The [dashboard](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html) (in Portuguese) has a search by school name.

![Per-school average of the test score part and the pass rate part of the 2019 to 2025 IDEB change, by stage and network, with 95% intervals](graficos/parte_da_nota_por_rede.png)

## The query behind the main number

[`sql/10_decomposicao_por_escola.sql`](sql/10_decomposicao_por_escola.sql) runs inside `analise.py`. A CTE keeps each school's 2019 and 2025 rows, `LAG(...) OVER (PARTITION BY etapa, id_escola ORDER BY ano)` brings the 2019 values onto the 2025 row, and `AVG(...) OVER (PARTITION BY etapa)` places each school next to its stage average. The split is exact: test score part = (N 2025 − N 2019) × P 2019, pass rate part = (P 2025 − P 2019) × N 2025. Group means, bootstrap intervals (5,000 resamples) and sign-flip p-values are computed in Python and saved in [`resultados/11_nota_ou_aprovacao.csv`](resultados/11_nota_ou_aprovacao.csv).

## Municipal against state schools

The 2025 level gap in grades 1 to 5 is 1.0 point (6.8 state, 5.8 municipal), but the two networks serve different neighborhoods. The comparison I rely on is the trajectory: from 2019 to 2025, the test score part was 0.48 points worse in municipal schools than in state schools (95% interval: 0.28 to 0.69; permutation p-value below 0.001). In grades 6 to 9 the gap was 0.27 (0.07 to 0.49; p-value 0.027). Comparing a school with itself removes what stayed fixed over six years, such as location. What changed inside each school is outside this data.

## The city as a whole

The IDEB of Campinas public schools in 2025 was below 2019 in grades 1 to 5 (6.4 against 6.5) and in grades 6 to 9 (5.0 against 5.2), and equal in high school (4.4 against 4.4). In grades 6 to 9 the pass rate went from 95.8% to 95.9% and the test score took 0.21 points off. Only 17 of 117 public schools in grades 6 to 9 (14.5%) had reached the 2021 target by 2025; INEP set no targets after 2021, so using the 2021 target for 2025 is my choice.

## Limits

Means are per school, not weighted by enrollment. In grades 6 to 9 the per-school loss (0.15, 106 schools with IDEB in both 2019 and 2025) is smaller than the network figure (0.21). The two numbers use different groups: the per-school mean keeps only schools with IDEB in both years, and the network figure is INEP's for the whole city. One likely explanation is that the network figure gives more weight to large schools, but without enrollment per school I could not test it. Schools without enough SAEB participation have no IDEB that year and drop out. A change in which students took the test also moves the score, and the spreadsheets cannot separate that. Municipal schools are few, so their intervals are wide. 2021 had relaxed pass rules during the pandemic, so the main comparison is 2019 against 2025.

## Decisions I made

The first version opened with "17 of 117 schools on target". It is true, but it does not tell anyone where to act, so I replaced it with a question that has an owner: the city government runs the municipal schools. I first compared networks by their 2025 level and could not tell how much of the gap came from the student population, so I moved to each school's change against itself. I did not write that state schools improved, because their interval touches zero. The 2025 spreadsheets had two wrong header codes; the script checks every code against the column title and prints the fix. Without scipy available, I wrote the bootstrap and permutation tests in numpy with a fixed seed, and two clean runs give the same numbers.

## Next

Cross each school's change with INEP's socioeconomic indicator (INSE) and SAEB participation rates, weight the averages by enrollment from the School Census, and look at the municipal schools that gained through test scores.

## Source and license

[INEP IDEB results](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), 2025 release (2005 to 2025 series). The two official sources state different licenses: the footer of the [INEP website](https://www.gov.br/inep/pt-br) states CC BY-ND 3.0, and the [dataset page at Brazil's open data portal](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb) states CC BY. As federal open data, reuse with attribution is also covered by [Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm). This repository publishes only aggregated results and a per-school extract, citing the source, and does not redistribute the original spreadsheets. Source: INEP. Code under the [MIT License](LICENSE).

## Rerun

Python 3.9+ with pandas, numpy, matplotlib and openpyxl. Download the INEP files into `dados/` (PowerShell commands in the [Portuguese README](README.md#para-refazer-as-contas)), then run `python -I analise.py`. It rebuilds `resultados/`, `graficos/` and `painel.html`.
