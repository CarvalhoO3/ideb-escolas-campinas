-- De onde veio a variação do IDEB: aprendizado (N, nota SAEB padronizada) ou
-- fluxo (P, aprovação)? Como IDEB = N x P, a variação entre dois anos se divide
-- em duas partes que somam o total:
--   parte do aprendizado = (N_fim - N_inicio) x P_inicio
--   parte do fluxo       = (P_fim - P_inicio) x N_fim
-- Dois períodos: do início da série até 2019 (antes da pandemia) e de 2019 a 2025.
-- O início é 2005 no fundamental e 2017 no ensino médio de Campinas (primeiro ano com dado).
WITH comparavel AS (
    SELECT nivel, etapa, ano, nota_padronizada AS n, rendimento AS p,
           nota_padronizada * rendimento AS ideb_calc
    FROM ideb
    WHERE nivel IN ('municipio', 'uf', 'brasil')
      AND ((etapa IN ('AI', 'AF') AND rede = 'Pública') OR (etapa = 'EM' AND rede = 'Estadual'))
      AND nota_padronizada IS NOT NULL AND rendimento IS NOT NULL
),
inicio AS (
    -- primeiro ano com dado em Campinas, usado para os três locais
    SELECT etapa, MIN(ano) AS ano_inicio FROM comparavel WHERE nivel = 'municipio' GROUP BY etapa
),
periodos AS (
    SELECT etapa, ano_inicio AS de, 2019 AS ate FROM inicio
    UNION ALL
    SELECT etapa, 2019, 2025 FROM inicio
)
SELECT pr.etapa,
       CASE a.nivel WHEN 'municipio' THEN 'Campinas' WHEN 'uf' THEN 'Estado de SP' ELSE 'Brasil' END AS local,
       pr.de || '-' || pr.ate AS periodo,
       ROUND(a.n, 2) AS n_inicio, ROUND(b.n, 2) AS n_fim,
       ROUND(a.p, 3) AS p_inicio, ROUND(b.p, 3) AS p_fim,
       ROUND(b.ideb_calc - a.ideb_calc, 2) AS variacao_ideb,
       ROUND((b.n - a.n) * a.p, 2) AS parte_aprendizado,
       ROUND((b.p - a.p) * b.n, 2) AS parte_fluxo
FROM periodos pr
JOIN comparavel a ON a.etapa = pr.etapa AND a.ano = pr.de
JOIN comparavel b ON b.etapa = pr.etapa AND b.ano = pr.ate AND b.nivel = a.nivel
ORDER BY CASE pr.etapa WHEN 'AI' THEN 1 WHEN 'AF' THEN 2 ELSE 3 END,
         CASE a.nivel WHEN 'municipio' THEN 1 WHEN 'uf' THEN 2 ELSE 3 END, pr.de;
