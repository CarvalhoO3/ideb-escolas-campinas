# Só 17 de 117 escolas públicas de anos finais de Campinas chegaram à meta do IDEB

Português | [English](README.en.md)

Em 2025, 14,5% das escolas públicas de Campinas que atendem do 6º ao 9º ano tinham alcançado a meta final que o INEP marcou para 2021. A cidade andou para trás nas três etapas: o IDEB da rede pública ficou em 6,4 nos anos iniciais (6,5 em 2019), 5,0 nos anos finais (5,2) e 4,3 no ensino médio (4,4). A aprovação quase não se mexeu. O que caiu foi a nota da prova SAEB, que sozinha tirou 0,21 ponto do IDEB dos anos finais.

Os números saem das planilhas oficiais do INEP, de 2005 a 2025, para 212 escolas públicas da cidade, comparadas com o estado de São Paulo e o Brasil. No [painel](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html) dá para buscar cada escola pelo nome e filtrar por etapa e rede.

![IDEB da rede pública de Campinas, do estado de SP e do Brasil, de 2005 a 2025, nas três etapas](graficos/serie_ideb.png)

## A prova caiu; a aprovação ficou onde estava

O IDEB vai de 0 a 10 e é a multiplicação de duas partes: a nota padronizada do SAEB em português e matemática (N) e a taxa de aprovação (P). Como é um produto, dá para separar quanto da variação veio de cada parte, e a consulta [`sql/04_decomposicao.sql`](sql/04_decomposicao.sql) faz essa conta.

Nos anos finais, de 2019 a 2025, a aprovação foi de 95,8% para 95,9%. A nota padronizada caiu de 5,45 para 5,23. No 9º ano, a média de matemática na escala SAEB desceu de 263,3 para 255,4, e a de português de 263,5 para 258,4. A nota caiu também nos anos iniciais e no ensino médio.

O Brasil subiu no mesmo período, mas puxado pela aprovação nos anos finais e no ensino médio. Campinas já não tem essa alavanca: 97,0% das escolas de anos iniciais e 73,1% das de anos finais aprovam 95% ou mais dos alunos.

Escola por escola, o retrato é o mesmo. Entre as de anos finais, a nota sozinha acompanha 93% da diferença de IDEB de uma escola para outra, e a aprovação 28% (correlação ao quadrado, em `resultados/08_estatistica.csv`). De 2019 a 2025, a correlação entre a variação do IDEB e a variação da nota foi de 0,93 (intervalo de 95%: 0,89 a 0,96), contra 0,26 com a variação da aprovação (0,11 a 0,40).

## A meta ficou para trás há anos

A rede pública da cidade bateu a meta do IDEB em 2 das 8 edições com meta nos anos iniciais, a última em 2017, e em 2 de 8 nos anos finais, a última em 2009. O ensino médio, que só teve meta em 2019 e 2021, bateu as duas.

O INEP não fixou metas para 2023 e 2025, então a régua de 2025 é a meta final do ciclo, a de 2021. Por ela, 46,3% das escolas de anos iniciais e 44,0% das de ensino médio estavam na meta em 2025, além dos 14,5% dos anos finais.

Em 2005, os anos iniciais de Campinas tinham IDEB 5,0, e os do estado, 4,5. Vinte anos depois a cidade está um pouco abaixo: 6,4 contra 6,5.

## Edição a edição, quantas escolas caíram

Para contar quantas escolas subiram ou caíram de uma edição para a seguinte, a consulta [`sql/05_variacao_por_edicao.sql`](sql/05_variacao_por_edicao.sql) busca, com `LAG`, o IDEB de cada escola na edição anterior. Só entram pares de edições seguidas, com dois anos de distância:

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

O trecho está resumido (o arquivo também conta as que ficaram iguais). A pior edição foi a de 2021, ano da pandemia: 87,6% das escolas de anos iniciais caíram em relação a 2019. Nos anos finais, 2023 teve 58,5% de escolas em queda. As oito consultas da pasta `sql/` rodam pelo `analise.py`; outra delas, a `06_escolas_que_mais_melhoraram.sql`, usa `ROW_NUMBER() OVER (PARTITION BY etapa ...)` para listar as escolas que mais subiram em cada etapa.

## Estaduais e municipais: a distância é real, a causa fica em aberto

Nos anos iniciais, 57,4% das escolas estaduais estavam na meta em 2025, contra 12,1% das municipais (4 de 33). A média de IDEB foi 6,8 nas estaduais e 5,8 nas municipais, 1,0 ponto de diferença.

Para saber se essa diferença poderia ser acaso, o script sorteou as escolas de novo, com reposição, 5.000 vezes: em 95% dos sorteios a diferença ficou entre 0,7 e 1,2 ponto. Depois embaralhou os rótulos "estadual" e "municipal" outras 5.000 vezes, e uma diferença do tamanho da real quase nunca apareceu (valor-p menor que 0,001). Nos anos finais a distância é menor, 0,3 ponto, com intervalo de 0,1 a 0,5 (`resultados/09_estadual_x_municipal.csv`).

O teste mostra que a distância existe. O porquê ele não alcança: as duas redes atendem bairros e públicos diferentes, e esta base não traz o nível socioeconômico dos alunos.

## O que esses números não dizem

O 1º ciclo de metas terminou em 2021. Medir 2025 pela meta de 2021 é uma escolha deste projeto, porque não existe meta oficial mais nova.

2021 teve aprovação mais flexível e menos alunos na prova, por causa da pandemia. As comparações principais usam 2019 e 2025.

Escola sem participação suficiente no SAEB fica sem IDEB naquele ano e sai das contas daquele ano.

No ensino médio, a planilha do estado não traz a linha "Pública". A comparação dessa etapa usa a rede estadual, que tem quase todas as escolas públicas do ensino médio.

As planilhas de 2025 têm dois cabeçalhos com código errado (um repetido na planilha das UFs, um faltando na do Brasil). O script corrige pelo título da coluna e mostra a correção na tela. Ele também refaz IDEB = N × P em todas as linhas que têm as três colunas e confere com o IDEB publicado.

Nada aqui explica por que uma escola subiu ou caiu. O painel lista as escolas por nome e pela variação de 2019 a 2025, sem ranking pelas outras colunas e sem juízo sobre escolas ou profissionais.

## Onde agir

Concentrar o esforço no aprendizado dos anos finais (6º ao 9º ano), em especial matemática, e nas escolas municipais de anos iniciais, onde a distância até a meta é maior. Com a aprovação perto do teto, o ganho daqui para a frente precisa vir da nota. Antes de decidir onde agir, eu cruzaria estes números com o nível socioeconômico de cada escola (o indicador INSE, também do INEP), para comparar escolas que atendem públicos parecidos.

## Fonte e licença

[Resultados do IDEB no site do INEP](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), edição 2025 (série de 2005 a 2025): planilhas por escola e por município para as três etapas, mais as de Brasil e de regiões e UFs. O recorte são as escolas de Campinas (código IBGE 3509502) das redes estadual, municipal e federal, o município, o estado de São Paulo e o Brasil.

As duas fontes oficiais indicam licenças diferentes, e as duas ficam registradas aqui. O rodapé do [site do INEP](https://www.gov.br/inep/pt-br) traz Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0). A [página do conjunto "Índice de Desenvolvimento da Educação Básica (Ideb)" no Portal de Dados Abertos](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb), publicada pelo INEP, indica Creative Commons Atribuição (CC BY). Por isso o projeto publica só resultados agregados e um recorte por escola (o IDEB, a meta e as notas das escolas públicas de Campinas), sempre com a fonte citada, e não redistribui as planilhas originais. Como dado aberto federal, vale também o [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) (art. 2º, III, e art. 3º, IV): reuso livre, citando a fonte. Fonte citada: INEP.

## Para refazer as contas

Python 3.9 ou mais novo, com pandas, numpy, matplotlib e openpyxl (`python -m pip install pandas numpy matplotlib openpyxl`). Baixe as planilhas para `dados/` (PowerShell, na pasta do projeto, cerca de 270 MB) e rode o script:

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
python -I analise.py
```

Se o INEP trocar os arquivos, os links novos ficam na [página de resultados](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), aba "2005 | 2025". O script lê os zips sem extrair, grava só o recorte de Campinas num SQLite em `dados/`, roda as consultas, faz a estatística em Python e reescreve `resultados/` (com `numeros.json` e `conclusoes.md`), `graficos/` e `painel.html`. Com o banco já montado, `--reaproveitar` pula a leitura das planilhas. Se o `-I` esconder o pandas instalado só para o seu usuário, use um ambiente virtual.
