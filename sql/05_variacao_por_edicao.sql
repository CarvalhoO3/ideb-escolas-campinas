-- Edição a edição, quantas escolas públicas de Campinas subiram, ficaram iguais
-- ou caíram no IDEB em relação à edição imediatamente anterior (2 anos antes).
-- LAG pega o IDEB anterior de cada escola; a mediana da variação sai no Python.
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
      AND ano - ano_anterior = 2          -- só edições seguidas, para comparar igual com igual
)
SELECT etapa, ano,
       COUNT(*) AS escolas,
       SUM(delta > 0) AS subiram,
       SUM(delta = 0) AS iguais,
       SUM(delta < 0) AS cairam,
       ROUND(100.0 * SUM(delta > 0) / COUNT(*), 1) AS pct_subiram,
       ROUND(100.0 * SUM(delta < 0) / COUNT(*), 1) AS pct_cairam,
       ROUND(AVG(delta), 2) AS variacao_media
FROM variacao
GROUP BY etapa, ano
ORDER BY etapa, ano;
