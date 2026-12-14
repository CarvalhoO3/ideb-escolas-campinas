-- A pergunta principal do projeto, escola por escola: de 2019 a 2025, quanto do
-- IDEB cada escola pública ganhou ou perdeu pela nota do SAEB (N) e quanto pela
-- aprovação (P)? Mesma conta da 04_decomposicao.sql, agora no nível da escola:
--   parte da nota      = (N_2025 - N_2019) x P_2019
--   parte da aprovação = (P_2025 - P_2019) x N_2025
-- As duas somam N_2025 x P_2025 - N_2019 x P_2019 (o IDEB sem arredondar).
-- Só entram escolas com N e P publicados nos dois anos: a comparação é sempre
-- da escola com ela mesma. O intervalo de confiança sai no Python (bootstrap).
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
           n_2019, n AS n_2025, p_2019, p AS p_2025,
           (n - n_2019) * p_2019 AS parte_nota,
           (p - p_2019) * n      AS parte_aprovacao
    FROM pareado
    WHERE ano = 2025 AND ano_anterior = 2019
)
SELECT etapa, rede, id_escola, escola,
       ROUND(n_2019, 2) AS n_2019, ROUND(n_2025, 2) AS n_2025,
       ROUND(p_2019, 3) AS p_2019, ROUND(p_2025, 3) AS p_2025,
       ROUND(parte_nota + parte_aprovacao, 3) AS variacao_ideb,
       ROUND(parte_nota, 3) AS parte_nota,
       ROUND(parte_aprovacao, 3) AS parte_aprovacao,
       -- média da etapa ao lado de cada escola, para ver quem fugiu do padrão
       ROUND(AVG(parte_nota) OVER (PARTITION BY etapa), 3) AS media_etapa_parte_nota,
       ROUND(AVG(parte_aprovacao) OVER (PARTITION BY etapa), 3) AS media_etapa_parte_aprovacao
FROM partes
ORDER BY CASE etapa WHEN 'AI' THEN 1 WHEN 'AF' THEN 2 ELSE 3 END, parte_nota;
