-- H5d : le voyant orange apporte-t-il une information EN PLUS du voyant rouge ?
-- Doute à lever (H5c) : les réseaux qui avaient un voyant orange bactério en 2023 avaient peut-être
-- déjà un voyant rouge bactério la même année. L'orange ne ferait alors que signaler un réseau déjà fragile.
-- Méthode : trois groupes selon ce qui s'est passé en 2023 (bactériologie seule) :
--   R = au moins un dépassement de LIMITE bactério en 2023 (déjà rouge) ;
--   O = au moins un dépassement de RÉFÉRENCE bactério, mais aucune limite dépassée (orange seul) ;
--   N = ni l'un ni l'autre.
-- Résultat : taux de dépassement des limites bactério en 2024-2025 pour chaque groupe.
-- Le test clé est O ÷ N : si le rapport reste au moins à 2, l'orange annonce le rouge
-- même chez des réseaux qui n'avaient encore jamais été « rouges » en 2023.
-- Réseaux retenus (comme H5c) : au moins 4 prélèvements avec une référence bactério mesurée en 2023
-- et au moins 8 prélèvements avec une bactériologie mesurée en 2024-2025.
WITH reseaux AS (
  SELECT
    cd_reseau,
    CASE
      WHEN population_desservie < 500    THEN '1. Moins de 500 hab.'
      WHEN population_desservie <= 10000 THEN '2. De 500 à 10 000 hab.'
      ELSE                                    '3. Plus de 10 000 hab.'
    END AS classe_taille
  FROM `p07-qualite-eau.eau_marts.dim_reseau`
  WHERE population_desservie > 0
),
p AS (
  SELECT reference_prel, cd_reseau, DIV(date_key, 10000) AS annee,
         mesure_ref_bacterio, nc_bacterio_reference, mesure_bacterio, nc_bacterio_limite
  FROM `p07-qualite-eau.eau_marts.fait_prelevement`
),
situation_2023 AS (
  SELECT
    p.cd_reseau, r.classe_taille,
    CASE
      WHEN LOGICAL_OR(p.nc_bacterio_limite)    THEN 'R'
      WHEN LOGICAL_OR(p.nc_bacterio_reference) THEN 'O'
      ELSE                                          'N'
    END AS groupe
  FROM p JOIN reseaux AS r USING (cd_reseau)
  WHERE p.annee = 2023
  GROUP BY p.cd_reseau, r.classe_taille
  HAVING COUNTIF(p.mesure_ref_bacterio) >= 4
),
suivis_apres AS (
  SELECT cd_reseau FROM p WHERE annee IN (2024, 2025)
  GROUP BY cd_reseau HAVING COUNTIF(mesure_bacterio) >= 8
),
groupes AS (
  SELECT s.* FROM situation_2023 AS s JOIN suivis_apres USING (cd_reseau)
),
resultat AS (
  SELECT g.groupe, g.classe_taille, g.cd_reseau, p.reference_prel, p.mesure_bacterio, p.nc_bacterio_limite
  FROM groupes AS g JOIN p USING (cd_reseau)
  WHERE p.annee IN (2024, 2025)
),
calcul AS (
  SELECT 'Toutes tailles' AS classe_taille, groupe,
         COUNT(DISTINCT cd_reseau) AS nb_reseaux,
         SAFE_DIVIDE(COUNT(DISTINCT IF(nc_bacterio_limite, reference_prel, NULL)),
                     COUNT(DISTINCT IF(mesure_bacterio,    reference_prel, NULL))) AS taux
  FROM resultat GROUP BY groupe
  UNION ALL
  SELECT classe_taille, groupe,
         COUNT(DISTINCT cd_reseau),
         SAFE_DIVIDE(COUNT(DISTINCT IF(nc_bacterio_limite, reference_prel, NULL)),
                     COUNT(DISTINCT IF(mesure_bacterio,    reference_prel, NULL)))
  FROM resultat GROUP BY classe_taille, groupe
)
SELECT
  classe_taille,
  MAX(IF(groupe = 'R', nb_reseaux, NULL)) AS nb_reseaux_rouge_2023,
  MAX(IF(groupe = 'O', nb_reseaux, NULL)) AS nb_reseaux_orange_seul_2023,
  MAX(IF(groupe = 'N', nb_reseaux, NULL)) AS nb_reseaux_aucun_2023,
  ROUND(100 * MAX(IF(groupe = 'R', taux, NULL)), 2) AS taux_2024_2025_rouge_pct,
  ROUND(100 * MAX(IF(groupe = 'O', taux, NULL)), 2) AS taux_2024_2025_orange_seul_pct,
  ROUND(100 * MAX(IF(groupe = 'N', taux, NULL)), 2) AS taux_2024_2025_aucun_pct,
  ROUND(SAFE_DIVIDE(MAX(IF(groupe = 'O', taux, NULL)), MAX(IF(groupe = 'N', taux, NULL))), 2) AS rapport_orange_seul_sur_aucun,
  ROUND(SAFE_DIVIDE(MAX(IF(groupe = 'R', taux, NULL)), MAX(IF(groupe = 'N', taux, NULL))), 2) AS rapport_rouge_sur_aucun
FROM calcul
GROUP BY classe_taille
ORDER BY classe_taille = 'Toutes tailles' DESC, classe_taille;
