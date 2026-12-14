-- O INEP não publicou metas para 2023 e 2025 (o 1º ciclo de metas terminou em 2021).
-- Como régua, esta consulta pergunta: em 2025 a escola já tinha chegado à sua meta
-- final do ciclo, a de 2021? Só entram escolas públicas com IDEB 2025 e meta 2021.
WITH escola AS (
    SELECT etapa, rede, id_escola,
           MAX(CASE WHEN ano = 2025 THEN ideb END) AS ideb_2025,
           MAX(CASE WHEN ano = 2021 THEN meta END) AS meta_2021
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
    GROUP BY etapa, rede, id_escola
),
com_regua AS (
    SELECT *, CASE WHEN ideb_2025 >= meta_2021 THEN 1 ELSE 0 END AS chegou
    FROM escola
    WHERE ideb_2025 IS NOT NULL AND meta_2021 IS NOT NULL
)
SELECT etapa, rede,
       COUNT(*) AS escolas,
       SUM(chegou) AS chegaram_a_meta_2021,
       ROUND(100.0 * SUM(chegou) / COUNT(*), 1) AS pct_chegou,
       ROUND(AVG(ideb_2025 - meta_2021), 2) AS distancia_media
FROM com_regua
GROUP BY etapa, rede
UNION ALL
SELECT etapa, 'Todas', COUNT(*), SUM(chegou), ROUND(100.0 * SUM(chegou) / COUNT(*), 1),
       ROUND(AVG(ideb_2025 - meta_2021), 2)
FROM com_regua
GROUP BY etapa
ORDER BY etapa, rede;
