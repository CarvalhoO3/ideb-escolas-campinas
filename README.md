# IDEB das escolas públicas de Campinas: a meta e onde a melhora travou

Português | [English](README.en.md)

**Pergunta:** as escolas públicas de Campinas estão batendo a meta do IDEB e, se não estão, o que segura a nota?

**Resultado em 30 segundos** (INEP, IDEB de 2005 a 2025):

- Em 2025, só **14,5% das 117 escolas públicas de anos finais** (6º ao 9º ano) tinham chegado à meta final do ciclo, a de 2021.
- O IDEB da rede pública ficou abaixo do de 2019 nas **3 etapas**: 6,4 contra 6,5 nos anos iniciais, 5,0 contra 5,2 nos anos finais e 4,3 contra 4,4 no ensino médio.
- A aprovação quase não mudou (95,8% para 95,9% nos anos finais). O que caiu foi a nota SAEB: só ela tirou 0,21 ponto do IDEB dos anos finais.

**[Ver o painel](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html)**

![IDEB da rede pública de Campinas, do estado de SP e do Brasil, de 2005 a 2025, nas três etapas](graficos/serie_ideb.png)

Projeto de portfólio de análise de dados com as planilhas oficiais do IDEB publicadas pelo INEP: 212 escolas públicas de Campinas, comparadas com o estado de São Paulo e o Brasil, com SQL, Python, estatística e um painel interativo com busca por escola.

## Pergunta de negócio

Para quem planeja a educação da cidade: as escolas públicas de Campinas estão batendo a meta do IDEB, e onde a melhora travou?

1. Quantas vezes a rede pública da cidade bateu a meta de 2007 a 2021.
2. Quantas escolas já estavam, em 2025, na meta final do ciclo (2021).
3. Como Campinas se compara com o estado e o Brasil.
4. De onde veio a variação de 2019 a 2025: da nota (aprendizado) ou da aprovação (fluxo).
5. Escolas estaduais e municipais têm resultados diferentes?

O IDEB vai de 0 a 10 e é a nota padronizada do SAEB (N, o aprendizado em português e matemática) multiplicada pelo indicador de rendimento (P, a aprovação). Essa conta é o que permite separar as duas partes.

## Dados

- **Fonte:** [Resultados do IDEB no site do INEP](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), edição 2025 (série de 2005 a 2025). Planilhas por escola e por município para anos iniciais, anos finais e ensino médio, mais as de Brasil e de regiões e UFs.
- **Licença:** as duas fontes oficiais indicam licenças diferentes, e este projeto mostra as duas. O rodapé do [site do INEP](https://www.gov.br/inep/pt-br) traz Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0). Já a [página do conjunto "Índice de Desenvolvimento da Educação Básica (Ideb)" no Portal de Dados Abertos](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb), publicada pelo INEP, indica Creative Commons Atribuição (CC BY). Por isso o projeto publica só resultados agregados e um recorte por escola (o IDEB, a meta e as notas das escolas públicas de Campinas), sempre com a fonte citada, e não redistribui as planilhas originais. Como dado aberto federal, também vale o [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) (art. 2º, III, e art. 3º, IV): reuso livre, citando a fonte. Fonte citada: INEP.
- **Recorte:** as escolas de Campinas (código IBGE 3509502) das redes estadual, municipal e federal; o município de Campinas, o estado de São Paulo e o Brasil.
- **Formato:** zip com xlsx. O `analise.py` lê as planilhas sem extrair, confere cada uma e grava só o recorte num banco SQLite em `dados/` (fora do Git). As planilhas originais não vão para o repositório; só os resultados agregados.

## O que foi feito

O `analise.py` confere as planilhas, monta o banco, roda as consultas da pasta `sql/`, salva cada resultado em `resultados/` e faz a estatística em Python:

- `00_visao_geral.sql`: IDEB 2025 de Campinas, do estado e do Brasil, a meta de 2021 e o melhor ano da série.
- `01_serie_historica.sql`: a série de 2005 a 2025 com IDEB, meta, nota padronizada, aprovação e notas SAEB.
- `02_meta_por_edicao.sql`: quantas escolas bateram a própria meta em cada edição de 2009 a 2021 (as planilhas de escola trazem meta a partir de 2009).
- `03_meta_final_em_2025.sql`: quantas escolas já estavam, em 2025, na meta final do ciclo (2021).
- `04_decomposicao.sql`: quanto da variação do IDEB veio da nota e quanto da aprovação.
- `05_variacao_por_edicao.sql`: quantas escolas subiram ou caíram em relação à edição anterior.
- `06_escolas_que_mais_melhoraram.sql`: as 10 escolas de cada etapa que mais subiram de 2019 a 2025.
- `07_escolas.sql`: uma linha por escola e etapa, base da busca do painel e da estatística.
- Em Python: `08_estatistica.csv` (correlações) e `09_estadual_x_municipal.csv` (diferença entre as redes).

## SQL em destaque

Edição a edição, quantas escolas subiram ou caíram, com CTE (`WITH`) e função de janela (`LAG() OVER (PARTITION BY ...)`). Arquivo em [`sql/05_variacao_por_edicao.sql`](sql/05_variacao_por_edicao.sql), executado pelo `analise.py`.

O `LAG` busca, para cada escola, o IDEB da edição anterior. Só entram pares de edições seguidas (dois anos de distância), para comparar igual com igual.

```sql
WITH serie AS (
    SELECT etapa, rede, id_escola, ano, ideb,
           LAG(ideb) OVER (PARTITION BY etapa, id_escola ORDER BY ano) AS ideb_anterior,
           LAG(ano)  OVER (PARTITION BY etapa, id_escola ORDER BY ano) AS ano_anterior
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
      AND ideb IS NOT NULL
),
variacao AS (
    SELECT etapa, ano, ROUND(ideb - ideb_anterior, 1) AS delta
    FROM serie
    WHERE ideb_anterior IS NOT NULL
      AND ano - ano_anterior = 2
)
SELECT etapa, ano,
       COUNT(*) AS escolas,
       SUM(delta > 0) AS subiram,
       SUM(delta < 0) AS cairam,
       ROUND(100.0 * SUM(delta < 0) / COUNT(*), 1) AS pct_cairam,
       ROUND(AVG(delta), 2) AS variacao_media
FROM variacao
GROUP BY etapa, ano
ORDER BY etapa, ano;
```

(Versão resumida; o arquivo também conta as escolas que ficaram iguais.) Outra consulta com janela é a `06_escolas_que_mais_melhoraram.sql`, que usa `ROW_NUMBER() OVER (PARTITION BY etapa ...)` para listar as que mais subiram em cada etapa.

## Estatística em Python

**Escolas estaduais e municipais têm IDEB diferente?** Nos anos iniciais, a média de 2025 foi 6,8 nas escolas estaduais e 5,8 nas municipais: diferença de 1,0 ponto. Para saber se essa diferença pode ser só acaso, o script faz dois testes simples (em `resultados/09_estadual_x_municipal.csv`):

- **Intervalo de 95% por reamostragem (bootstrap):** sorteia as escolas de novo, com reposição, 5.000 vezes e recalcula a diferença. Em 95% das vezes ela ficou entre 0,7 e 1,2 ponto.
- **Teste de permutação:** embaralha os rótulos "estadual" e "municipal" ao acaso, 5.000 vezes. Uma diferença do tamanho da real quase nunca aparece (valor-p menor que 0,001). Ou seja, a diferença não é sorte do sorteio.

Nos anos finais a diferença é menor: 0,3 ponto (intervalo de 0,1 a 0,5).

O teste diz que a diferença existe, mas não diz por quê. As duas redes atendem bairros e públicos diferentes, e esta base não traz o nível socioeconômico dos alunos. Não dá para concluir que uma rede ensina melhor que a outra.

**Nota ou aprovação: qual anda junto com o IDEB?** Entre as escolas de anos finais, a nota sozinha acompanha 93% da diferença de IDEB entre elas, e a aprovação 28% (correlação ao quadrado, em `resultados/08_estatistica.csv`). De 2019 a 2025, a correlação entre a variação do IDEB e a variação da nota foi 0,93, contra 0,26 com a variação da aprovação. Correlação mostra o que anda junto, sem provar causa. Aqui ela bate com a própria conta do IDEB: com a aprovação perto do teto, a diferença entre as escolas está na nota.

## Cuidados nas contas

- **Metas só até 2021.** O 1º ciclo de metas do INEP terminou em 2021; não há meta para 2023 e 2025. Por isso a régua de 2025 é a meta final do ciclo, a de 2021.
- **2021 foi o ano da pandemia**, com aprovação mais flexível e menos alunos na prova. As comparações principais usam 2019 (antes da pandemia) e 2025.
- **Escola sem IDEB.** Escola sem participação suficiente no SAEB fica sem nota naquele ano e sai das contas daquele ano.
- **Rede de comparação.** No fundamental, Campinas, estado e Brasil são comparados pela rede pública. No ensino médio, a planilha do estado não traz a linha "Pública", então a comparação usa a rede estadual, que tem quase todas as escolas públicas dessa etapa.
- **Defeitos nas planilhas de 2025.** Dois cabeçalhos vêm com código errado (um repetido na planilha das UFs, um faltando na do Brasil). O script corrige pelo título da coluna e mostra a correção na tela.
- **Conferência da conta.** O script refaz IDEB = N × P em todas as linhas com as três colunas e confere com o IDEB publicado.
- **Associação, não causa.** Nenhum número aqui mostra por que uma escola subiu ou caiu. O painel lista escolas pela subida de 2019 a 2025 e tem busca por nome, sem juízo sobre escolas ou profissionais.

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md`):

<!-- CONCLUSOES:INICIO -->
1. Meta: a rede pública de Campinas só bateu a meta do IDEB em 2 de 8 edições nos anos iniciais (a última em 2017) e em 2 de 8 nos anos finais (a última em 2009). No ensino médio, que só tem meta em 2019 e 2021, bateu em 2 de 2.
2. Melhora travada: em 2025 o IDEB da rede pública ficou abaixo do de 2019 nas três etapas: 6,4 contra 6,5 nos anos iniciais, 5,0 contra 5,2 nos anos finais e 4,3 contra 4,4 no ensino médio. O estado de SP teve 6,5, 5,2 e 4,3, e o Brasil 6,1, 5,0 e 4,3. Em 2005, Campinas tinha 5,0 nos anos iniciais e o estado 4,5: a cidade começou na frente e hoje está um pouco abaixo (6,4 contra 6,5).
3. Escolas na meta: o INEP não fixou metas para 2023 e 2025. Usando a meta final do ciclo (a de 2021) como régua, só 14,5% das 117 escolas públicas de anos finais tinham chegado a ela em 2025. Nos anos iniciais foram 46,3%: 57,4% das estaduais e 12,1% das municipais. No ensino médio, 44,0%.
4. Onde travou: de 2019 a 2025 a nota SAEB padronizada (aprendizado) de Campinas caiu nas três etapas e tirou 0,21 ponto do IDEB dos anos finais; a aprovação (fluxo) quase não mudou (95,8% para 95,9%). No 9º ano, a média de matemática foi de 263,3 para 255,4 na escala SAEB, e a de português de 263,5 para 258,4. O Brasil subiu no mesmo período, puxado pela aprovação (anos finais e ensino médio).
5. Estatística: entre as escolas, a aprovação já está perto do teto (97,0% das escolas de anos iniciais e 73,1% das de anos finais aprovam 95% ou mais). Sozinha, a nota acompanha 93% da diferença de IDEB entre escolas de anos finais, e a aprovação 28%. De 2019 a 2025, a correlação entre a variação do IDEB e a variação da nota foi 0,93 nos anos finais, contra 0,26 com a variação da aprovação.
6. Redes: nos anos iniciais, as escolas estaduais tiveram IDEB médio 6,8 em 2025 e as municipais 5,8, diferença de 1,0 ponto (intervalo de 95%: 0,7 a 1,2; valor-p por permutação menor que 0,001). Nos anos finais a diferença foi de 0,3 ponto. A maior subida de 2019 a 2025 nos anos iniciais foi da escola Bernardo Caro (5,5 para 8,4).
7. Recomendação: concentrar o esforço no aprendizado dos anos finais (6º ao 9º ano), em especial matemática, e nas escolas municipais de anos iniciais. As escolas municipais são onde a distância até a meta é maior, mas isso não prova que a causa seja a rede: as duas redes atendem bairros diferentes, e estes dados não trazem o nível socioeconômico das escolas. A aprovação já não tem espaço para puxar o IDEB: o ganho daqui para a frente precisa vir da nota.
<!-- CONCLUSOES:FIM -->

## O que eu faria com isso

Concentraria o esforço no aprendizado dos anos finais (6º ao 9º ano), em especial matemática, e nas escolas municipais de anos iniciais. As escolas municipais são onde a distância até a meta é maior, mas isso não prova que a causa seja a rede: as duas redes atendem bairros diferentes, e estes dados não trazem o nível socioeconômico das escolas. A aprovação já chega a 95% ou mais em 97,0% das escolas de anos iniciais e em 73,1% das de anos finais, e quase não tem espaço para puxar o IDEB: o ganho daqui para a frente precisa vir da nota. Antes de decidir onde agir, cruzaria estes números com o nível socioeconômico de cada escola (indicador INSE, também do INEP), para comparar escolas que atendem públicos parecidos.

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas, numpy, matplotlib e openpyxl:

```
python -m pip install pandas numpy matplotlib openpyxl
```

O `-I` no comando abaixo faz o Python ignorar pacotes instalados só para o seu usuário. Se aparecer "No module named pandas", instale num ambiente virtual (`python -m venv .venv`, ative e rode o pip de novo) ou rode sem o `-I`.

Baixe as planilhas do INEP para a pasta `dados/` (PowerShell, dentro da pasta do projeto, cerca de 270 MB):

```powershell
mkdir dados
$base = "https://download.inep.gov.br/ideb/resultados"
foreach ($e in "anos_iniciais", "anos_finais", "ensino_medio") {
  foreach ($t in "escolas", "municipios") {
    curl.exe -L -o "dados\${e}_${t}_2025.zip" "$base/divulgacao_${e}_${t}_2025.zip"
  }
}
curl.exe -L -o "dados\divulgacao_brasil_ideb_2025.zip" "$base/divulgacao_brasil_ideb_2025.zip"
curl.exe -L -o "dados\divulgacao_regioes_ufs_ideb_2025.zip" "$base/divulgacao_regioes_ufs_ideb_2025.zip"
```

Se o INEP trocar os arquivos, os links novos ficam na [página de resultados](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), aba "2005 | 2025". Depois:

```
python -I analise.py
```

Leva alguns minutos (as planilhas de escolas são grandes). Ele imprime a conferência de cada planilha e as conclusões, e atualiza `resultados/` (CSVs, `numeros.json`, `conclusoes.md`), `graficos/` e `painel.html` (a partir de `painel_modelo.html`). O bloco de conclusões deste README é copiado de `resultados/conclusoes.md`.

## Ferramentas

- **SQL (SQLite):** CTEs, funções de janela (`LAG`, `ROW_NUMBER`), `UNION ALL` e agregação condicional.
- **Python:** openpyxl e pandas (leitura e conferência), numpy (bootstrap e teste de permutação), matplotlib (gráficos).
- **Painel:** HTML, CSS e JavaScript sem biblioteca, com os dados embutidos em JSON, filtro por etapa e rede, busca por escola e tabela ordenável.
