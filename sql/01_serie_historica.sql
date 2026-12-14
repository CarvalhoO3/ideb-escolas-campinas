-- Série histórica de 2005 a 2025 para Campinas, o estado de São Paulo e o Brasil,
-- por etapa e rede: IDEB, meta do 1º ciclo, nota padronizada (N, aprendizado),
-- indicador de rendimento (P, fluxo/aprovação) e notas SAEB.
-- Edições sem IDEB (por falta de participação no SAEB) ficam vazias.
SELECT etapa,
       CASE nivel WHEN 'municipio' THEN 'Campinas' WHEN 'uf' THEN 'Estado de SP' ELSE 'Brasil' END AS local,
       rede,
       ano,
       ideb,
       meta,
       ROUND(nota_padronizada, 2) AS nota_padronizada,
       ROUND(rendimento, 3) AS rendimento,
       ROUND(nota_mat, 1) AS nota_mat,
       ROUND(nota_por, 1) AS nota_por
FROM ideb
WHERE nivel IN ('municipio', 'uf', 'brasil')
  AND rede IN ('Pública', 'Estadual', 'Municipal')
ORDER BY etapa, nivel, rede, ano;
