-- Visão geral por etapa: o IDEB da rede pública de Campinas em 2025, comparado
-- com o estado de São Paulo e o Brasil, com a meta final do 1º ciclo (2021),
-- o resultado de 2019 (última edição antes da pandemia) e o melhor ano da série.
-- "Rede pública" = escolas estaduais + municipais (+ federais) no fundamental;
-- no ensino médio a planilha do estado não traz a linha "Pública", então a
-- comparação usa a rede estadual, que tem quase todas as escolas públicas dessa etapa.
WITH comparavel AS (
    SELECT *
    FROM ideb
    WHERE nivel IN ('municipio', 'uf', 'brasil')
      AND ((etapa IN ('AI', 'AF') AND rede = 'Pública') OR (etapa = 'EM' AND rede = 'Estadual'))
),
campinas AS (
    SELECT etapa,
           MAX(CASE WHEN ano = 2025 THEN ideb END) AS ideb_2025,
           MAX(CASE WHEN ano = 2019 THEN ideb END) AS ideb_2019,
           MAX(CASE WHEN ano = 2021 THEN meta END) AS meta_2021,
           MAX(ideb) AS melhor_ideb,
           -- edições do 1º ciclo (2007-2021) em que a rede pública da cidade bateu a meta
           SUM(CASE WHEN meta IS NOT NULL AND ideb IS NOT NULL THEN 1 ELSE 0 END) AS edicoes_com_meta,
           SUM(CASE WHEN ideb >= meta THEN 1 ELSE 0 END) AS edicoes_meta_batida,
           MAX(CASE WHEN ideb >= meta THEN ano END) AS ultima_meta_batida
    FROM comparavel
    WHERE nivel = 'municipio'
    GROUP BY etapa
),
melhor_ano AS (
    -- primeiro ano em que Campinas chegou ao seu melhor IDEB
    SELECT c.etapa, MIN(c.ano) AS ano_melhor
    FROM comparavel c
    JOIN campinas m ON m.etapa = c.etapa AND c.ideb = m.melhor_ideb
    WHERE c.nivel = 'municipio'
    GROUP BY c.etapa
),
escolas AS (
    SELECT etapa, COUNT(*) AS escolas_com_ideb_2025
    FROM ideb
    WHERE nivel = 'escola' AND rede IN ('Estadual', 'Municipal', 'Federal')
      AND ano = 2025 AND ideb IS NOT NULL
    GROUP BY etapa
)
SELECT c.etapa,
       e.escolas_com_ideb_2025,
       c.ideb_2025 AS campinas_2025,
       (SELECT ideb FROM comparavel WHERE nivel = 'uf' AND etapa = c.etapa AND ano = 2025) AS sp_2025,
       (SELECT ideb FROM comparavel WHERE nivel = 'brasil' AND etapa = c.etapa AND ano = 2025) AS brasil_2025,
       c.ideb_2019 AS campinas_2019,
       c.meta_2021 AS campinas_meta_2021,
       c.edicoes_com_meta,
       c.edicoes_meta_batida,
       c.ultima_meta_batida,
       c.melhor_ideb AS campinas_melhor,
       a.ano_melhor AS campinas_ano_melhor,
       ROUND(c.ideb_2025 - c.ideb_2019, 1) AS variacao_2019_2025,
       ROUND(c.ideb_2025 - c.meta_2021, 1) AS distancia_meta_2021
FROM campinas c
JOIN melhor_ano a USING (etapa)
JOIN escolas e USING (etapa)
ORDER BY CASE c.etapa WHEN 'AI' THEN 1 WHEN 'AF' THEN 2 ELSE 3 END;
