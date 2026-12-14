-- Uma linha por escola pública e etapa, para a busca do painel e para a
-- estatística: IDEB de 2019 a 2025, meta final do ciclo (2021), nota padronizada
-- (N), rendimento (P) e notas SAEB de 2025.
SELECT etapa, id_escola, escola, rede,
       MAX(CASE WHEN ano = 2019 THEN ideb END) AS ideb_2019,
       MAX(CASE WHEN ano = 2021 THEN ideb END) AS ideb_2021,
       MAX(CASE WHEN ano = 2023 THEN ideb END) AS ideb_2023,
       MAX(CASE WHEN ano = 2025 THEN ideb END) AS ideb_2025,
       MAX(CASE WHEN ano = 2021 THEN meta END) AS meta_2021,
       ROUND(MAX(CASE WHEN ano = 2019 THEN nota_padronizada END), 2) AS n_2019,
       ROUND(MAX(CASE WHEN ano = 2025 THEN nota_padronizada END), 2) AS n_2025,
       ROUND(MAX(CASE WHEN ano = 2019 THEN rendimento END), 3) AS p_2019,
       ROUND(MAX(CASE WHEN ano = 2025 THEN rendimento END), 3) AS p_2025,
       ROUND(MAX(CASE WHEN ano = 2025 THEN nota_mat END), 1) AS mat_2025,
       ROUND(MAX(CASE WHEN ano = 2025 THEN nota_por END), 1) AS por_2025
FROM ideb
WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
GROUP BY etapa, id_escola, escola, rede
ORDER BY etapa, escola;
