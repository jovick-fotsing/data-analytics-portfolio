-- H5c : même question que H5, mais en BACTÉRIOLOGIE SEULE.
-- Piste à tester (H5, question I4) : les dépassements de limites sont souvent des pesticides,
-- qui viennent de la ressource en eau et n'allument aucun voyant orange. Ils peuvent masquer
-- un lien qui existerait entre références bactériologiques et limites bactériologiques.
-- Voyant orange : référence bactériologique dépassée (bactéries « témoins » d'un mauvais fonctionnement).
-- Voyant rouge  : limite bactériologique dépassée (E. coli, entérocoques).
-- Deux tests, chacun toutes tailles confondues puis par classe de taille :
--   1. Même période : groupes et résultat sur 2023-2025 (réseaux avec au moins 12 prélèvements).
--   2. Annonce : groupes faits sur 2023, résultat mesuré sur 2024-2025.
-- Une ligne par test et par classe : taux du groupe A (au-dessus de la médiane), du groupe B, rapport A ÷ B.
-- Attention : si la médiane vaut 0, le groupe A = réseaux ayant eu au moins un dépassement de référence.
WITH reseaux AS (
  SELECT
    cd_reseau, donnees_suffisantes,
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
-- Taux de références bactériologiques dépassées par réseau, pour chaque test
ref_test AS (
  SELECT '1. Même période (2023-2025)' AS test, p.cd_reseau, r.classe_taille,
         SAFE_DIVIDE(COUNTIF(p.nc_bacterio_reference), COUNTIF(p.mesure_ref_bacterio)) AS taux_ref
  FROM p JOIN reseaux AS r USING (cd_reseau)
  WHERE r.donnees_suffisantes
  GROUP BY p.cd_reseau, r.classe_taille
  HAVING COUNTIF(p.mesure_ref_bacterio) > 0
  UNION ALL
  SELECT '2. Annonce (2023 -> 2024-2025)', p.cd_reseau, r.classe_taille,
         SAFE_DIVIDE(COUNTIF(p.nc_bacterio_reference), COUNTIF(p.mesure_ref_bacterio))
  FROM p JOIN reseaux AS r USING (cd_reseau)
  WHERE p.annee = 2023
  GROUP BY p.cd_reseau, r.classe_taille
  HAVING COUNTIF(p.mesure_ref_bacterio) >= 4
),
-- Pour le test d'annonce : garder les réseaux assez suivis en 2024-2025
suivis_apres AS (
  SELECT cd_reseau FROM p WHERE annee IN (2024, 2025)
  GROUP BY cd_reseau HAVING COUNTIF(mesure_bacterio) >= 8
),
retenus AS (
  SELECT * FROM ref_test WHERE test LIKE '1.%'
  UNION ALL
  SELECT t.* FROM ref_test AS t JOIN suivis_apres USING (cd_reseau) WHERE t.test LIKE '2.%'
),
mediane AS (
  SELECT test, APPROX_QUANTILES(taux_ref, 100)[OFFSET(50)] AS mediane_ref
  FROM retenus GROUP BY test
),
groupes AS (
  SELECT rt.test, rt.cd_reseau, rt.classe_taille,
         IF(rt.taux_ref > m.mediane_ref, 'A', 'B') AS groupe
  FROM retenus AS rt JOIN mediane AS m USING (test)
),
-- Prélèvements servant au résultat : toute la période pour le test 1, 2024-2025 pour le test 2
resultat AS (
  SELECT g.test, g.groupe, g.classe_taille, g.cd_reseau, p.reference_prel, p.mesure_bacterio, p.nc_bacterio_limite
  FROM groupes AS g
  JOIN p USING (cd_reseau)
  WHERE g.test LIKE '1.%' OR p.annee IN (2024, 2025)
),
calcul AS (
  SELECT test, 'Toutes tailles' AS classe_taille, groupe,
         COUNT(DISTINCT cd_reseau) AS nb_reseaux,
         SAFE_DIVIDE(COUNT(DISTINCT IF(nc_bacterio_limite, reference_prel, NULL)),
                     COUNT(DISTINCT IF(mesure_bacterio,    reference_prel, NULL))) AS taux
  FROM resultat GROUP BY test, groupe
  UNION ALL
  SELECT test, classe_taille, groupe,
         COUNT(DISTINCT cd_reseau),
         SAFE_DIVIDE(COUNT(DISTINCT IF(nc_bacterio_limite, reference_prel, NULL)),
                     COUNT(DISTINCT IF(mesure_bacterio,    reference_prel, NULL)))
  FROM resultat GROUP BY test, classe_taille, groupe
)
SELECT
  c.test,
  c.classe_taille,
  MAX(IF(c.groupe = 'A', c.nb_reseaux, NULL)) AS nb_reseaux_A,
  MAX(IF(c.groupe = 'B', c.nb_reseaux, NULL)) AS nb_reseaux_B,
  ROUND(100 * MAX(IF(c.groupe = 'A', c.taux, NULL)), 2) AS taux_limite_A_pct,
  ROUND(100 * MAX(IF(c.groupe = 'B', c.taux, NULL)), 2) AS taux_limite_B_pct,
  ROUND(SAFE_DIVIDE(MAX(IF(c.groupe = 'A', c.taux, NULL)), MAX(IF(c.groupe = 'B', c.taux, NULL))), 2) AS rapport_A_sur_B,
  ROUND(100 * ANY_VALUE(m.mediane_ref), 2) AS mediane_ref_bacterio_pct
FROM calcul AS c
JOIN mediane AS m USING (test)
GROUP BY c.test, c.classe_taille
ORDER BY c.test, c.classe_taille = 'Toutes tailles' DESC, c.classe_taille;
