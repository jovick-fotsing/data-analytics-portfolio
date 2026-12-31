# Dictionnaire des KPI

> **But :** que chaque indicateur soit calculé de façon unique et vérifiable, quel que soit l'outil ou la personne.
> *Validé par le sponsor le 20/12/2026.* Les règles marquées **[à confirmer en phase 4]** seront vérifiées sur les données réelles.

---

## 1. Objets de base

| Objet | Définition | Source (colonnes) |
|---|---|---|
| **Prélèvement** | Un prélèvement d'eau distinct, identifié par sa référence. Un même prélèvement apparaît sur plusieurs lignes (une par réseau qu'il concerne, quand il est fait en amont) : dans les totaux, on le compte **une seule fois**. | PLV : `referenceprel` |
| **Réseau** (unité de distribution) | Ensemble de canalisations où l'eau est considérée comme homogène. Le réseau d'un prélèvement est celui indiqué dans le fichier des prélèvements. **[à confirmer en phase 4 : un prélèvement est-il toujours rattaché à un seul réseau ?]** | PLV : `cdreseau` ; DIS_COM_UDI : `cdreseau`, `nomreseau` |
| **Commune** | Code commune INSEE à 5 caractères. Paris, Lyon et Marseille : arrondissements regroupés. Communes nouvelles : rattachées via la table des communes déléguées. | DIS_COM_UDI : `inseecommune` ; INSEE : `COM` |
| **Mois** | Mois civil de la date de prélèvement. | PLV : `dateprel` |
| **Portefeuille** | Tous les réseaux dont au moins une commune desservie appartient aux régions Occitanie, Nouvelle-Aquitaine ou Auvergne-Rhône-Alpes (hypothèse de simulation). | INSEE : `REG` |
| **Reste de la France** | Tous les autres réseaux. | — |

## 2. Codes de conformité utilisés

| Code | Sens | Traitement |
|---|---|---|
| `C` | Conforme | Compté au dénominateur |
| `N` | Non conforme | Compté au numérateur et au dénominateur |
| `D` | Conforme dans le cadre d'une dérogation (chimie seulement) : la limite est dépassée, mais autorisée temporairement | **Compté non conforme** (décision du sponsor, 29/12/2026 : la limite est réellement dépassée) ; drapeau séparé `nc_chimique_derogation` pour retrouver le taux officiel |
| `S` | Sans objet : aucun paramètre de ce type n'a été mesuré (documentation officielle) | **Exclu** des taux (ni conforme ni non conforme) |
| vide | Paramètre non contrôlé dans ce prélèvement | Exclu |

Familles (définitions officielles, sante.fr) :
- **Limites de qualité** = paramètres à risque sanitaire → colonnes `plvconformitebacterio`, `plvconformitechimique`.
- **Références de qualité** = indicateurs de fonctionnement des installations → colonnes `plvconformitereferencebact`, `plvconformitereferencechim`.

## 3. Indicateurs

| ID | Indicateur | Définition | Formule | Granularité de calcul | Seuil d'alerte |
|---|---|---|---|---|---|
| K1 | Prélèvements contrôlés | Nombre de prélèvements distincts | `COUNT(DISTINCT referenceprel)` | Réseau × mois | — |
| K2 | Taux de non-conformité bactériologique (limites) | Part des prélèvements dépassant une limite bactériologique | `prélèvements avec plvconformitebacterio = 'N'` ÷ `prélèvements avec plvconformitebacterio ∈ {C, N}` | Réseau × mois, agrégeable | Orange : > moyenne France ; rouge : > 2 × moyenne France |
| K3 | Taux de non-conformité chimique (limites) | Part des prélèvements dépassant une limite chimique | Idem avec `plvconformitechimique` | Réseau × mois | Idem |
| K4 | **Taux de non-conformité sanitaire** | Part des prélèvements dépassant au moins une limite (bactériologique **ou** chimique) | `prélèvements avec K2 = N ou K3 = N` ÷ `prélèvements avec au moins une conclusion C/N` | Réseau × mois | Idem |
| K5 | **Taux de non-conformité de fonctionnement** | Part des prélèvements dépassant au moins une référence de qualité | Idem avec `plvconformitereferencebact` et `plvconformitereferencechim` | Réseau × mois | Orange : > moyenne France |
| K6 | **Population desservie par réseau** | Habitants rattachés au réseau | Somme, sur les communes desservies, de `population municipale ÷ nombre de réseaux desservant la commune` | Réseau | — |
| K7 | Population exposée à un dépassement sanitaire | Habitants des communes desservies par au moins un réseau ayant eu au moins un dépassement de limite sur la période. **Chaque commune n'est comptée qu'une fois.** | `SUM(population)` sur les communes **distinctes** concernées | Périmètre × période | — |
| K8 | Part de la population exposée | K7 rapportée à la population du périmètre | `K7 ÷ population totale du périmètre` | Portefeuille, région, France | — |
| K9 | **Répétition des dépassements** | Nombre de mois distincts avec au moins un dépassement de limite | `COUNT(DISTINCT mois)` où K4 > 0 | Réseau, sur 36 mois | Alerte sanitaire si ≥ 3 mois |
| K10 | Taux de dépassement par paramètre | Part des analyses d'un paramètre qui dépassent son seuil réglementaire | `SOMME(nb_depassements)` ÷ `SOMME(nb_analyses)` dans `agg_analyses_limite` (jamais la moyenne de taux mensuels) ; dépassement = `valtraduite` au-delà du seuil lu dans `limitequal` | Paramètre × périmètre | — |
| K11 | Écart portefeuille / reste de la France | Écart relatif entre les taux de non-conformité sanitaire | `(K4 portefeuille − K4 reste) ÷ K4 reste` | Période | Hypothèse H3 : écart < 20 % |
| K12 | **Score de priorité** (sur 100) | Classement des réseaux pour l'investissement 2027 | voir § 4 | Réseau, sur 2023-2025 | Les ~10 premiers = liste prioritaire |
| K13 | **Alerte sanitaire** | Réseau signalé quelle que soit sa taille | `K9 ≥ 3` | Réseau | Oui / non |
| K14 | Couverture PFAS 2026 | Part des réseaux ayant au moins une analyse de la somme des 20 PFAS | `réseaux analysés ÷ réseaux du périmètre` | Périmètre, 2026 | — |
| K15 | Dépassement PFAS 2026 | Part des prélèvements analysés dépassant 0,1 µg/L pour la somme des 20 PFAS | `prélèvements > 0,1 µg/L ÷ prélèvements analysés` (paramètre `SPFAS`, « Somme de 20 substances perfluoroalkylées ») | Réseau, 2026 | Tout dépassement |
| K16 | **Niveau d'alerte bactériologique** *(ajouté le 31/12/2026 après l'analyse H5d)* | Niveau de vigilance d'un réseau pour l'année suivante, d'après ses résultats bactériologiques de l'année | `Rouge` si au moins un dépassement de limite bactériologique dans l'année ; sinon `Orange` si au moins un dépassement de référence bactériologique ; sinon `Normal` | Réseau × année civile | Rouge = priorité 1 (risque l'année suivante ≈ 7 fois celui d'un réseau « Normal ») ; Orange = priorité 2 (≈ 2 fois) |

## 4. Score de priorité (K12)

Chaque réseau du portefeuille reçoit une note de 0 à 100 par critère, égale à son **rang en centile** parmi les réseaux du portefeuille
(100 = le plus défavorable). Le score est la moyenne pondérée de ces notes.

| Critère | Indicateur | Coefficient |
|---|---|---|
| Gravité sanitaire | K4 (taux de non-conformité sanitaire, 2023-2025) | **45** *(40 avant le 31/12/2026)* |
| Habitants concernés | K6 (population desservie) | **33** *(30)* |
| Répétition | K9 (mois avec dépassement, sur 36) | **22** *(20)* |
| ~~Signal de fonctionnement~~ | K5 (taux de non-conformité de fonctionnement) | **0** *(10) — retiré, décision D11* |

`Score = 0,45 × centile(K4) + 0,33 × centile(K6) + 0,22 × centile(K9)`

**Décision du 31/12/2026 (D11, sponsor)** : le critère « fonctionnement » est retiré et ses 10 points sont répartis sur les trois autres en gardant leurs proportions. Raisons : H5 a montré que le taux global de références n'annonce pas les dépassements sanitaires, et l'analyse de sensibilité a montré que ce critère départageait pourtant le top 10. Le signal utile (alerte bactériologique K16) reste suivi sur la page « Alertes ».

**Règle de robustesse :** un réseau avec **moins de 12 prélèvements sur 2023-2025** n'est pas classé (son taux serait trop instable) ;
il est listé à part, en « données insuffisantes ». S'il a des dépassements de limites, il reste visible dans la liste d'alerte sanitaire (K13).

## 5. Deux listes pour le comité de direction

| Liste | Règle | Décision associée |
|---|---|---|
| **Alerte sanitaire** | K13 = oui (au moins 3 mois avec dépassement de limite sur 36), quelle que soit la taille | Action rapide de l'exploitation |
| **Investissement 2027** | Les ~10 réseaux au score K12 le plus élevé | Chiffrage par les ingénieurs, arbitrage au comité |

## 6. Hypothèses de calcul

1. La population d'une commune desservie par plusieurs réseaux est répartie **à parts égales** entre ces réseaux (approximation : la répartition réelle n'est pas connue).
2. Population municipale INSEE 2023, appliquée aux 3 années.
3. Les seuils d'alerte sont **relatifs** (comparés à la moyenne France) plutôt qu'absolus, faute de cible officielle par réseau.
4. Les coefficients du score sont un choix métier du sponsor : 40 / 30 / 20 / 10 en phase 2, puis 45 / 33 / 22 / 0 depuis le 31/12/2026, après l'analyse de sensibilité (annexe de `docs/05-resultats-analyse.md`) : le classement tient quand on déplace les poids des trois critères principaux, mais il dépendait fortement du critère « fonctionnement », disqualifié par H5.
