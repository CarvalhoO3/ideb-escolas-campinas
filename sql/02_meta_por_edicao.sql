-- Quantas escolas públicas de Campinas bateram a própria meta em cada edição
-- do 1º ciclo de metas (2007 a 2021). Só entram escolas com IDEB e meta no ano.
-- A linha "Todas" junta as redes estadual, municipal e federal.
WITH base AS (
    SELECT etapa, rede, ano,
           CASE WHEN ideb >= meta THEN 1 ELSE 0 END AS atingiu
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
      AND ideb IS NOT NULL AND meta IS NOT NULL
)
SELECT etapa, rede, ano,
       COUNT(*) AS escolas_com_meta,
       SUM(atingiu) AS atingiram,
       ROUND(100.0 * SUM(atingiu) / COUNT(*), 1) AS pct_atingiu
FROM base
GROUP BY etapa, rede, ano
UNION ALL
SELECT etapa, 'Todas', ano, COUNT(*), SUM(atingiu), ROUND(100.0 * SUM(atingiu) / COUNT(*), 1)
FROM base
GROUP BY etapa, ano
ORDER BY etapa, rede, ano;
