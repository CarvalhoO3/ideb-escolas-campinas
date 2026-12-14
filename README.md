# Escolas municipais de anos iniciais de Campinas perderam, em média, 0,35 ponto de IDEB pela nota do SAEB entre 2019 e 2025

Português | [English](README.en.md)

Se a prefeitura de Campinas quer recuperar o IDEB que a cidade perdeu desde 2019, onde está o buraco: na aprovação ou no aprendizado, e em quais escolas? Comparei cada escola pública com ela mesma, de 2019 para 2025, e separei a variação do IDEB nas duas partes que o formam. A resposta aponta para a nota da prova nas escolas municipais. A escola municipal de anos iniciais perdeu em média **0,35 ponto de IDEB pela nota (intervalo de 95%: 0,20 a 0,50; 32 escolas; valor-p menor que 0,001)**. Nos anos finais, a perda foi de 0,37 (0,19 a 0,55; 21 escolas). A aprovação mexeu pouco em todos os grupos: a parte dela ficou entre 0,00 e 0,08 ponto.

As estaduais de anos iniciais ficaram em +0,13 pela nota, com intervalo de 0,00 a 0,27. Esse resultado é compatível com nenhuma mudança, então eu não digo que elas melhoraram.

[Abrir o painel](https://carvalhoo3.github.io/ideb-escolas-campinas/painel.html), com busca por escola e filtro por etapa e rede.

![Média por escola da parte da nota e da parte da aprovação na variação do IDEB de 2019 a 2025, por etapa e rede, com intervalos de 95%](graficos/parte_da_nota_por_rede.png)

## Cada escola contra ela mesma

O IDEB vai de 0 a 10 e é a nota padronizada do SAEB em português e matemática (N) vezes o indicador de aprovação (P). Como é um produto, a variação entre dois anos se divide em duas partes que somam o total: a parte da nota, (N 2025 menos N 2019) vezes P 2019, e a parte da aprovação, (P 2025 menos P 2019) vezes N 2025.

A consulta [`sql/10_decomposicao_por_escola.sql`](sql/10_decomposicao_por_escola.sql) faz essa conta para cada escola. Ela roda dentro do `analise.py`, que grava o resultado em `resultados/10_decomposicao_por_escola.csv`:

```sql
WITH dois_anos AS (
    SELECT etapa, rede, id_escola, escola, ano,
           nota_padronizada AS n, rendimento AS p
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
      AND ano IN (2019, 2025)
      AND nota_padronizada IS NOT NULL AND rendimento IS NOT NULL
),
pareado AS (
    -- LAG traz, na linha de 2025, o N e o P da mesma escola em 2019
    SELECT *,
           LAG(n)   OVER (PARTITION BY etapa, id_escola ORDER BY ano) AS n_2019,
           LAG(p)   OVER (PARTITION BY etapa, id_escola ORDER BY ano) AS p_2019,
           LAG(ano) OVER (PARTITION BY etapa, id_escola ORDER BY ano) AS ano_anterior
    FROM dois_anos
),
partes AS (
    SELECT etapa, rede, id_escola, escola,
           (n - n_2019) * p_2019 AS parte_nota,
           (p - p_2019) * n      AS parte_aprovacao
    FROM pareado
    WHERE ano = 2025 AND ano_anterior = 2019
)
SELECT etapa, rede, escola, parte_nota, parte_aprovacao,
       AVG(parte_nota) OVER (PARTITION BY etapa) AS media_etapa_parte_nota
FROM partes;
```

O trecho está encurtado (o arquivo arredonda as colunas e traz N e P dos dois anos). Só entram escolas com N e P publicados em 2019 e em 2025. A média de cada grupo e o intervalo de 95% saem no Python, com 5.000 reamostragens das escolas (bootstrap). O valor-p vem de um teste de troca de sinal: se a mudança média fosse zero, cada escola teria a mesma chance de ter subido ou caído o tanto que mudou. Os resultados ficam em [`resultados/11_nota_ou_aprovacao.csv`](resultados/11_nota_ou_aprovacao.csv).

Nas municipais de anos iniciais, 24 das 32 escolas (75,0%) perderam IDEB pela nota. Nas municipais de anos finais foram 17 de 21 (81,0%). Nos anos iniciais, a parte da aprovação somou +0,07 ponto de IDEB nessas escolas (intervalo de 0,03 a 0,10), longe de compensar a nota.

## A distância entre as redes cresceu

Em 2025, nos anos iniciais, o IDEB médio foi 6,8 nas escolas estaduais e 5,8 nas municipais. Essa diferença de nível mistura muita coisa, porque as duas redes atendem bairros e públicos diferentes. Por isso a comparação que eu uso para a decisão é a da trajetória: de 2019 a 2025, a parte da nota foi 0,48 ponto pior nas municipais que nas estaduais (intervalo de 95%: 0,28 a 0,69; valor-p por permutação menor que 0,001). Nos anos finais, a diferença foi de 0,27 ponto (0,07 a 0,49; valor-p 0,027), em [`resultados/12_trajetoria_por_rede.csv`](resultados/12_trajetoria_por_rede.csv).

Comparar a escola com ela mesma tira da conta o que não mudou nela em seis anos, como o bairro e o prédio. Os dados não mostram o que mudou dentro de cada escola, então o motivo da queda continua fora do alcance desta análise.

## A cidade como um todo

Somando as escolas, o retrato da rede pública confirma o das escolas. Em 2025, o IDEB da rede pública de Campinas ficou abaixo do de 2019 nos anos iniciais (6,4 contra 6,5) e nos anos finais (5,0 contra 5,2), e igual no ensino médio (4,4 contra 4,4). Nos anos finais, a aprovação foi de 95,8% para 95,9% e a nota tirou 0,21 ponto do IDEB ([`sql/04_decomposicao.sql`](sql/04_decomposicao.sql)). No 9º ano, a média de matemática na escala SAEB caiu de 263,3 para 255,4.

O Brasil subiu no mesmo período, puxado pela aprovação nos anos finais e no ensino médio. Campinas já não tem essa saída: 97,0% das escolas de anos iniciais e 73,1% das de anos finais aprovam 95% ou mais dos alunos.

Pela meta, a cidade está longe. O INEP fixou metas só até 2021, então usei a meta final do ciclo como régua para 2025: chegaram a ela 17 das 117 escolas públicas de anos finais (14,5%) e 12,1% das municipais de anos iniciais, contra 57,4% das estaduais. A rede pública da cidade bateu a meta de anos finais pela última vez em 2009.

A consulta [`sql/05_variacao_por_edicao.sql`](sql/05_variacao_por_edicao.sql) usa `LAG` para comparar cada escola com a edição anterior. A pior edição foi a de 2021, ano da pandemia: 87,6% das escolas de anos iniciais caíram em relação a 2019.

## Até onde esses números vão

A média é por escola, sem peso pelo número de alunos. Nos anos finais, a perda média pela nota por escola (0,15 ponto, 106 escolas com IDEB em 2019 e em 2025) é menor que a da rede inteira (0,21). Os dois números não usam o mesmo grupo: a média por escola fica só com as escolas que têm IDEB nos dois anos, e a conta da rede é a do INEP para a cidade inteira. Uma explicação provável é que a conta da rede pesa mais as escolas grandes, mas sem o número de alunos de cada escola não consegui testar. Uso cada número para a sua pergunta: a média por escola para dizer em que escolas olhar, a conta da rede para falar da cidade.

Escola sem participação suficiente no SAEB fica sem IDEB naquele ano e sai da comparação. Se a turma que fez a prova em 2025 era diferente da de 2019, a nota muda por isso também, e as planilhas não permitem separar esse efeito.

As escolas municipais são poucas (32 nos anos iniciais e 21 nos anos finais). Os intervalos já levam isso em conta e saem largos.

2021 teve aprovação mais flexível e menos alunos na prova, por causa da pandemia. As comparações principais usam 2019 e 2025.

No ensino médio, as planilhas não trazem escola municipal de Campinas com IDEB, e a planilha do estado não tem a linha "Pública". Por isso a comparação de Campinas com o estado e o Brasil nessa etapa usa a rede estadual. Os números de 2019 e 2025 da rede pública da cidade, mais acima, saem da linha "Pública", que existe na planilha de Campinas.

## Como eu cheguei aqui

A primeira versão deste projeto abria com "17 de 117 escolas de anos finais na meta". O número é verdadeiro, mas ele não diz a ninguém onde agir, e a régua (meta de 2021 aplicada a 2025) foi uma escolha minha. Troquei a abertura por uma pergunta que tem um dono: a prefeitura responde pelas escolas municipais.

Também comecei comparando estaduais e municipais pelo nível de 2025, com bootstrap e permutação. O teste deu uma diferença clara de 1,0 ponto, mas eu não conseguia dizer quanto dela vinha do público de cada rede, porque estas planilhas não trazem o nível socioeconômico. Passar para a variação de cada escola contra ela mesma não resolve tudo, mas tira da conta o que é fixo da escola. Mantive a comparação de nível no projeto, com esse aviso.

O resultado das estaduais de anos iniciais me tentou a escrever que elas melhoraram. O intervalo encosta no zero e o valor-p é 0,068, então fica como "sem mudança clara".

As planilhas de 2025 vieram com dois cabeçalhos com código errado: um repetido na planilha das UFs e um faltando na do Brasil. Em vez de corrigir à mão, fiz o script conferir cada código contra o título da coluna e mostrar a correção na tela. Ele também refaz IDEB = N × P em todas as linhas com as três colunas e confere com o IDEB publicado.

O ambiente que eu uso não tem scipy, então escrevi o bootstrap e os testes de permutação com numpy, com semente fixa. Rodando o script duas vezes do zero, os números saem iguais.

No painel, a tabela de escolas só ordena por nome e pela variação de 2019 a 2025. Deixei sem ordenação pelas outras colunas para a tabela não virar um ranking de escolas.

## O que eu faria a seguir

Cruzaria a variação de cada escola com o indicador de nível socioeconômico do INEP (INSE) e com a taxa de participação no SAEB, para ver se a queda das municipais se concentra em escolas com algum perfil comum.

Pesaria as médias pelo número de matrículas do Censo Escolar, para ter a mesma pergunta respondida do ponto de vista do aluno.

Olharia as municipais que fugiram do padrão, as que ganharam IDEB pela nota de 2019 a 2025. A coluna `media_etapa_parte_nota` da consulta 10 já deixa cada escola ao lado da média da etapa para isso.

## Fonte, licença e código

[Resultados do IDEB no site do INEP](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), edição 2025 (série de 2005 a 2025): planilhas por escola e por município para as três etapas, mais as de Brasil e de regiões e UFs. O recorte são as escolas públicas de Campinas (código IBGE 3509502), o município, o estado de São Paulo e o Brasil.

As duas fontes oficiais indicam licenças diferentes, e as duas ficam registradas aqui. O rodapé do [site do INEP](https://www.gov.br/inep/pt-br) traz Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0). A [página do conjunto no Portal de Dados Abertos](https://dados.gov.br/dados/conjuntos-dados/inep-indicador-educacional-da-educacao-basica-indice-de-desenvolvimento-da-educacao-basica-ideb), publicada pelo INEP, indica Creative Commons Atribuição (CC BY). Como dado aberto federal, vale também o [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) (art. 2º, III, e art. 3º, IV): reuso livre, citando a fonte. Por isso o repositório publica só resultados agregados e um recorte por escola, com a fonte citada, e não redistribui as planilhas originais. Fonte: INEP.

O código está sob a [licença MIT](LICENSE).

## Para refazer as contas

Python 3.9 ou mais novo, com pandas, numpy, matplotlib e openpyxl. Baixe as planilhas para `dados/` (PowerShell, na pasta do projeto, cerca de 270 MB) e rode o script:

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

Se o INEP trocar os arquivos, os links novos ficam na [página de resultados](https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados), aba "2005 | 2025". O script lê os zips sem extrair, grava o recorte de Campinas num SQLite em `dados/`, roda as consultas da pasta `sql/`, faz a estatística e reescreve `resultados/`, `graficos/` e `painel.html`. Com o banco já montado, `--reaproveitar` pula a leitura das planilhas.
