# Plan de recette

> Liste des tests écrite **avant** le développement. Chaque test se passe en phase 4 (données) ou en phase 7 (tableau de bord).
> Projet fictif AquaNova (scénario pédagogique), données publiques réelles. Références : `03-dictionnaire-kpi.md`, `04-backlog.md`, `05-maquette.md`.

**Statuts :** À faire · ✅ Passé · ❌ Échoué · 🔁 Corrigé puis repassé
**Méthode de vérification « par deux chemins » :** chaque chiffre affiché est recalculé par une requête SQL indépendante, écrite séparément du modèle Power BI. Les deux résultats doivent être identiques (écart toléré : 0).

---

## A. Tests des données (phase 4)

| ID | User story | Action | Résultat attendu | Statut |
|---|---|---|---|---|
| R01 | US1.1 | Lancer le chargement des 3 années | Un rapport donne le nombre de prélèvements par année ; aucune année à 0 | À faire |
| R02 | US1.1 | Compter les `referenceprel` en double dans la table des prélèvements | 0 doublon | À faire |
| R03 | US1.3 | Compter les analyses sans prélèvement correspondant (orphelines) | 0 orpheline | À faire |
| R04 | US1.3 | Lister les codes de conformité présents | Seulement C, N, S ou vide | À faire |
| R05 | US1.2 | Calculer la part de population rattachée à l'INSEE | ≥ 99 % ; communes non trouvées listées dans un fichier | À faire |
| R06 | US1.2 | Sommer la population des communes desservies d'un réseau qui partage des communes | Population répartie à parts égales ; la somme sur tous les réseaux = population des communes desservies (pas de double comptage) | À faire |
| R07 | K12 | Lister les réseaux de moins de 12 prélèvements | Aucun n'a de score ; ils sont dans la liste « données insuffisantes » | À faire |

## B. Tests du tableau de bord (phase 7)

| ID | User story | Action | Résultat attendu | Statut |
|---|---|---|---|---|
| R08 | US2.1 | Ouvrir la page 1 sans filtre | K4 portefeuille, K4 France et K11 affichés ; valeurs identiques à la requête SQL de contrôle | ✅ 01/01/2027 (portefeuille 4,53 / 4,38 / 3,40 %, France 5,77 / 6,00 / 4,80 %, K11 −30,41 / −37,09 / −39,56 % = SQL ; valeurs contrôlées en matrice, à revérifier sur les cartes de la page 1) |
| R09 | US3.1 | Choisir la région Occitanie | K4 change et vaut le K4 Occitanie de la requête de contrôle ; **la valeur France ne change pas** | ✅ 01/01/2027 (K4 Occitanie 4,97 / 5,29 / 4,03 % = SQL ; France inchangée) |
| R10 | US3.1 | Choisir Occitanie puis l'année 2024 | K4 = valeur Occitanie 2024 ; France = valeur France 2024 | ✅ 01/01/2027 (5,29 % et 6,00 %) |
| R11 | US2.2 | Ouvrir la page 1 | K7 = somme des populations des communes distinctes concernées (requête de contrôle) ; K8 ≤ 100 % | ✅ 01/01/2027 (K7 14 572 313 hab., K8 71,2 % = SQL ; K13 1 595) |
| R12 | US2.3 | Ouvrir la page 2 | 10 réseaux, triés par score décroissant, scores entre 0 et 100, identiques au calcul de contrôle | À faire |
| R13 | US2.3 | Survoler la 1re barre du top 10 | Les 3 notes de critères s'affichent ; 0,45 × n1 + 0,33 × n2 + 0,22 × n3 = score affiché *(poids modifiés le 31/12/2026, décision D11)* | À faire |
| R14 | US3.1 | Repérer un mois où le taux régional dépasse 2 × France | Ce mois apparaît en rouge, et seulement lui | À faire |
| R15 | US3.2 | Ouvrir la page 3 sur une région | Tous les réseaux avec K9 ≥ 3 sont listés, **y compris les plus petits** (vérifier un réseau < 500 habitants s'il existe) | À faire |
| R16 | US3.3 | Ouvrir les paramètres en cause | La somme des barres = nombre total de dépassements de limites de la région | À faire |
| R17 | US3.4 | Ouvrir la page 4 | 12 colonnes (janvier à décembre) ; les mois de juin à octobre sont mis en évidence | À faire |
| R18 | US4.1 | Ouvrir la page 5 | L'avertissement « non mesuré ≠ absent » est visible ; K14 entre 0 et 100 % | À faire |
| R19 | Toutes | Choisir une région sans donnée pour une année (si le cas existe) | Message « pas de donnée » plutôt qu'une case vide ou un 0 trompeur | À faire |
| R20 | Toutes | Relire chaque page | Aucun nombre sans taux ou sans point de comparaison ; rouge réservé aux limites, orange aux références | À faire |
| R21 | US3.5 | Ouvrir la page 3 sur une région et une année | Rouge + orange seul + normal = nombre de réseaux suivis de la région ; un réseau avec un dépassement de limite bactério dans l'année est classé rouge, jamais orange (requête de contrôle) | À faire |

## C. Suivi des anomalies

| N° | Test | Constat | Cause | Correction | Date |
|---|---|---|---|---|---|
| | | | | | |

## Critère de fin de recette

La recette est validée quand tous les tests **Must** (R01 à R15) sont ✅ ou 🔁, et que les anomalies restantes sont notées avec leur décision (corrigée plus tard ou acceptée).
