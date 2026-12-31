# Backlog produit

> Projet fictif AquaNova (scénario pédagogique), données publiques réelles.
> Validé par le sponsor le 20/12/2026. Les indicateurs cités (K1 à K15) sont définis dans `03-dictionnaire-kpi.md`.

**Priorisation MoSCoW :** **Must** (indispensable pour le comité du 10 mars) · **Should** (important, si le temps le permet) · **Could** (bonus) · **Won't** (pas cette fois).

---

## Epic 1 — Données fiables

| ID | User story | Critère d'acceptation (Étant donné / Quand / Alors) | MoSCoW | Sprint |
|---|---|---|---|---|
| US1.1 | **En tant qu'**équipe qualité, **je veux** charger automatiquement les fichiers du contrôle sanitaire 2023-2025, **afin de** ne pas refaire le travail à la main chaque année. | Étant donné les fichiers PLV, RESULT et COM_UDI téléchargés, quand je lance le script de chargement, alors les 3 années sont chargées sans doublon de prélèvement et un rapport indique le nombre de lignes par année. | Must | S1 |
| US1.2 | **En tant qu'**équipe qualité, **je veux** que chaque commune soit rattachée à sa population INSEE, **afin de** compter les habitants concernés. | Étant donné la table des communes desservies, quand je fais la jointure avec l'INSEE (arrondissements de Paris, Lyon, Marseille et communes nouvelles corrigés), alors au moins 99 % de la population est rattachée, et les communes non trouvées sont listées. | Must | S1 |
| US1.3 | **En tant qu'**analyste, **je veux** des tests automatiques de qualité, **afin d'**être alerté si un nouveau fichier est incomplet ou incohérent. | Étant donné un chargement terminé, quand les tests s'exécutent, alors ils vérifient l'unicité des prélèvements, l'absence d'orphelins et les codes de conformité autorisés, et tout échec est affiché en clair. | Must | S1 |

## Epic 2 — Vue d'ensemble pour le comité de direction

| ID | User story | Critère d'acceptation | MoSCoW | Sprint |
|---|---|---|---|---|
| US2.1 | **En tant que** comité de direction, **je veux** voir le taux de non-conformité sanitaire du portefeuille comparé au reste de la France, **afin de** savoir en un coup d'œil si nous faisons mieux ou moins bien. | Étant donné la période 2023-2025, quand j'ouvre la page « Vue d'ensemble », alors je vois K4 portefeuille, K4 reste de la France et l'écart K11, en moins de 10 secondes de lecture. | Must | S3 |
| US2.2 | **En tant que** comité de direction, **je veux** connaître le nombre d'habitants exposés à au moins un dépassement de limite, **afin de** mesurer l'enjeu humain. | Étant donné le portefeuille, quand j'ouvre la page « Vue d'ensemble », alors je vois K7 et K8, chaque commune n'étant comptée qu'une fois. | Must | S3 |
| US2.3 | **En tant que** comité de direction, **je veux** la liste des ~10 réseaux au score de priorité le plus élevé, **afin de** décider où investir en 2027. | Étant donné le score K12 calculé, quand j'ouvre la page « Où agir », alors je vois les 10 premiers réseaux, triés par score, avec le détail des 4 critères et la population desservie. | Must | S3 |
| US2.4 | **En tant que** comité de direction, **je veux** une note de synthèse d'une page, **afin de** décider sans ouvrir le tableau de bord. | Étant donné les résultats de l'analyse, quand je lis la note, alors j'y trouve 3 constats, 3 recommandations et leur impact chiffré. | Must | S4 |

## Epic 3 — Pilotage régional

| ID | User story | Critère d'acceptation | MoSCoW | Sprint |
|---|---|---|---|---|
| US3.1 | **En tant que** directeur régional, **je veux** suivre chaque mois le taux de non-conformité sanitaire de ma région comparé à la moyenne nationale, **afin de** savoir si ma région décroche. | Étant donné que je filtre sur ma région, quand je regarde la courbe mensuelle 2023-2025, alors je vois K4 de ma région et la moyenne France, et un mois au-dessus de 2 × la moyenne France apparaît en rouge. | Must | S3 |
| US3.2 | **En tant que** directeur régional, **je veux** la liste des réseaux de ma région en alerte sanitaire, **afin de** déclencher une action rapide de l'exploitation, même sur un petit réseau. | Étant donné que je filtre sur ma région, quand j'ouvre la page « Alertes », alors je vois tous les réseaux avec K13 = oui, quelle que soit leur taille, avec le nombre de mois en dépassement et les communes desservies. | Must | S3 |
| US3.3 | **En tant que** directeur régional, **je veux** voir quels paramètres causent les dépassements dans ma région, **afin de** savoir quel type de traitement prévoir. | Étant donné que je filtre sur ma région, quand j'ouvre le détail des dépassements, alors je vois les paramètres classés par nombre de dépassements de limites (bactéries, pesticides, nitrates…). | Should | S3 |
| US3.4 | **En tant que** directeur régional, **je veux** voir à quelle période de l'année les dépassements bactériologiques sont les plus fréquents, **afin de** renforcer la surveillance au bon moment. | Étant donné les 3 années, quand j'ouvre la page « Quand agir », alors je vois le taux K2 par mois de l'année (janvier à décembre, 3 ans cumulés), avec la période à risque **juin à octobre** mise en évidence *(période corrigée le 31/12/2026 après l'analyse H4 : pic en septembre-octobre)*. | Should | S3 |
| US3.5 | **En tant que** directeur régional, **je veux** le niveau d'alerte bactériologique de chaque réseau de ma région (rouge, orange seul, normal), **afin de** programmer contrôles et entretien avant que les dépassements n'arrivent. *(ajoutée le 31/12/2026 après l'analyse H5d)* | Étant donné que je filtre sur ma région et une année, quand j'ouvre la page « Alertes », alors je vois le nombre de réseaux par niveau K16 et la liste des réseaux « orange » (avec leurs habitants), triée par population. | Should | S3 |

## Epic 4 — Anticiper

| ID | User story | Critère d'acceptation | MoSCoW | Sprint |
|---|---|---|---|---|
| US4.1 | **En tant que** comité de direction, **je veux** un premier état des PFAS en 2026, **afin d'**anticiper la nouvelle obligation de contrôle. | Étant donné les données 2026 disponibles, quand j'ouvre la page « Anticiper », alors je vois la couverture K14 et le taux de dépassement K15, avec un avertissement : « non mesuré ne veut pas dire absent ». | Should | S4 |
| US4.2 | **En tant qu'**élu local, **je veux** une fiche de ma commune, **afin de** répondre aux questions des habitants. | Étant donné une commune choisie, quand j'ouvre sa fiche, alors je vois ses réseaux, son taux de conformité et ses dépassements sur 3 ans. | Could | — |
| US4.3 | **En tant que** comité de direction, **je veux** un score prédictif des réseaux à risque, **afin d'**agir avant les dépassements. | — | Could (après mars) | — |
| US4.4 | **En tant que** comité de direction, **je veux** le coût et le retour sur investissement des travaux. | — | Won't (pas de données financières) | — |
| US4.5 | **En tant qu'**équipe qualité, **je veux** l'historique avant 2023. | — | Won't (hors périmètre) | — |

---

## Découpage en sprints

Rythme réel : 9 à 10 h par semaine. Un sprint ≈ 1 à 2 semaines.

| Sprint | Contenu | Phase du projet | Résultat attendu |
|---|---|---|---|
| S1 | US1.1, US1.2, US1.3 | Phases 3 et 4 (conception, ingestion) | Tables propres dans BigQuery, tests au vert |
| S2 | Calcul des indicateurs K1 à K13, test des hypothèses H1 à H5 | Phase 5 (analyse) | Résultats chiffrés, synthèse d'analyse |
| S3 | US2.1 à US2.3, US3.1 à US3.5 | Phase 7 (restitution) | Tableau de bord Power BI V1 |
| S4 | US2.4, US4.1, recette | Phase 7 (fin) | Note de synthèse, page PFAS, recette passée |

## Définition de « terminé »

Une user story est terminée quand : son critère d'acceptation est vérifié, le chiffre a été recoupé avec une requête indépendante, et le code ou la capture est poussé sur GitHub.
