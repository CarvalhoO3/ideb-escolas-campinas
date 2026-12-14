-- As 10 escolas públicas de cada etapa que mais subiram o IDEB de 2019 a 2025,
-- e quanto da subida veio do aprendizado (N) e do fluxo (P).
-- ROW_NUMBER numera dentro de cada etapa; empate desempata pelo IDEB 2025.
WITH escola AS (
    SELECT etapa, id_escola, escola, rede,
           MAX(CASE WHEN ano = 2019 THEN ideb END) AS ideb_2019,
           MAX(CASE WHEN ano = 2025 THEN ideb END) AS ideb_2025,
           MAX(CASE WHEN ano = 2019 THEN nota_padronizada END) AS n_2019,
           MAX(CASE WHEN ano = 2025 THEN nota_padronizada END) AS n_2025,
           MAX(CASE WHEN ano = 2019 THEN rendimento END) AS p_2019,
           MAX(CASE WHEN ano = 2025 THEN rendimento END) AS p_2025
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
    GROUP BY etapa, id_escola, escola, rede
),
ranking AS (
    SELECT *,
           ROUND(ideb_2025 - ideb_2019, 1) AS variacao,
           ROW_NUMBER() OVER (PARTITION BY etapa
                              ORDER BY ideb_2025 - ideb_2019 DESC, ideb_2025 DESC) AS posicao
    FROM escola
    WHERE ideb_2019 IS NOT NULL AND ideb_2025 IS NOT NULL
)
SELECT etapa, posicao, escola, rede, ideb_2019, ideb_2025, variacao,
       ROUND((n_2025 - n_2019) * p_2019, 2) AS parte_aprendizado,
       ROUND((p_2025 - p_2019) * n_2025, 2) AS parte_fluxo
FROM ranking
WHERE posicao <= 10
ORDER BY CASE etapa WHEN 'AI' THEN 1 WHEN 'AF' THEN 2 ELSE 3 END, posicao;
