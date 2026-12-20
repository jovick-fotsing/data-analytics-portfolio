# Note de cadrage — Qualité de l'eau du robinet : où investir en priorité ?

> **Statut :** version 1.1, validée par le sponsor le 19/12/2026
> **Rédigée par :** Jovick Fotsing (Data Analyst / Product Owner)
> **Sponsor :** Claire Martin, directrice Qualité de l'eau, AquaNova
>
> ⚠️ **Mise en situation.** AquaNova et ses interlocuteurs sont **fictifs** : ils servent à donner un cadre métier réaliste au projet.
> Les **données sont réelles et publiques** (contrôle sanitaire de l'eau, ministère chargé de la Santé ; populations INSEE).
> Aucun réseau réel n'est attribué à une entreprise réelle.

---

## 1. Contexte

AquaNova exploite des réseaux d'eau potable pour le compte de collectivités dans plusieurs régions.
L'actualité sur les PFAS (« polluants éternels ») et les pesticides inquiète les élus, qui sollicitent de plus en plus l'entreprise.
Depuis le 1er janvier 2026, la recherche de 20 PFAS est intégrée au contrôle sanitaire, avec une limite de qualité de 0,1 µg/L pour leur somme.

Aujourd'hui, chaque direction régionale suit ses résultats d'analyse dans ses propres fichiers.
Il n'existe **aucune vue consolidée**, et l'entreprise apprend parfois une non-conformité après les élus.

## 2. Problème à résoudre

> **AquaNova ne sait pas, de façon objective et comparable, quels réseaux présentent les problèmes de qualité les plus importants,
> ni lesquels doivent être traités en priorité.**

## 3. Décision attendue

Le **comité de direction du 10 mars** arbitre le **plan d'investissement 2027** (traitements, interconnexions, nouvelles ressources).
L'enveloppe ne permet pas de tout financer : il faut **une liste argumentée d'une dizaine de réseaux prioritaires**.

## 4. Objectifs

| # | Objectif | Indicateur de réussite |
|---|---|---|
| O1 | Classer les réseaux du portefeuille selon des critères explicites et partagés | Une liste d'environ 10 réseaux prioritaires, avec la justification de chacun |
| O2 | Situer le portefeuille par rapport au reste de la France | Taux de conformité du portefeuille comparés à la moyenne nationale |
| O3 | Donner aux directeurs régionaux un suivi régulier | Tableau de bord consultable par région, réseau et commune, avec un historique mensuel |
| O4 | Éclairer la question des PFAS sans la surinterpréter | Zoom PFAS 2026 séparé, avec les limites de couverture écrites |

## 5. Parties prenantes

| Profil | Rôle dans le projet | Besoin | Fréquence |
|---|---|---|---|
| Claire Martin, directrice Qualité | Sponsor, valide les livrables | Une liste défendable devant le comité | Ponctuelle (jalons) |
| Comité de direction (8 personnes) | Décideur | Une synthèse en 10 minutes : constats, priorités, impact | Une fois (10 mars) |
| 3 directeurs régionaux | Utilisateurs principaux du tableau de bord | Voir leurs réseaux et communes, suivre l'évolution, anticiper les appels des élus | Mensuelle |
| Équipe qualité (2 personnes) | Utilisatrices expertes | Détail par paramètre et par prélèvement | À la demande |
| Élus (collectivités) | Destinataires indirects | Une information claire sur leur commune | Via une fiche commune (bonus) |
| Ingénieurs d'AquaNova | Hors projet | Chiffrer les investissements sur la liste prioritaire | Après le comité |

## 6. Périmètre

### Dans le périmètre
- **Données :** contrôle sanitaire de l'eau distribuée, **France entière, 2023 à 2025** ; populations communales INSEE 2023.
- **Portefeuille simulé d'AquaNova :** tous les réseaux des régions **Occitanie, Nouvelle-Aquitaine et Auvergne-Rhône-Alpes**. Le reste de la France sert de point de comparaison.
- **Analyse :** conformité aux **limites** de qualité (enjeu sanitaire) et aux **références** de qualité (fonctionnement des installations), lues séparément.
- **Zoom PFAS 2026** (janvier à octobre 2026), séparé de l'analyse principale.
- **Livrables :** note d'une page, 3 à 4 slides, tableau de bord Power BI.

### Hors périmètre
- **Coûts des traitements et retour sur investissement :** aucune donnée financière disponible. Le chiffrage revient aux ingénieurs, sur la liste produite.
- **Score prédictif des non-conformités :** reporté après le comité (phase optionnelle).
- **Accès des élus à l'outil.**
- **Années antérieures à 2023 :** extension possible dans un second temps, la chaîne de traitement étant relançable.

## 7. Priorisation (MoSCoW)

| Priorité | Contenu |
|---|---|
| **Must** | Classement des réseaux du portefeuille et liste prioritaire ; comparaison avec le reste de la France ; note d'une page |
| **Should** | Tableau de bord de suivi mensuel par région, réseau et commune ; zoom PFAS 2026 ; slides |
| **Could** | Fiche par commune pour les élus ; score prédictif simple |
| **Won't** (pas cette fois) | Coûts et retour sur investissement ; historique avant 2023 |

## 8. Hypothèses

1. Le portefeuille d'AquaNova est simulé par l'ensemble des réseaux des 3 régions retenues.
2. La population d'une commune est celle de l'INSEE (population municipale 2023).
3. Une commune alimentée par plusieurs réseaux n'est comptée **qu'une fois** dans les indicateurs de population (règle détaillée dans le dictionnaire des KPI).
4. Les règles officielles de lecture s'appliquent : les limites de qualité portent sur les paramètres à risque sanitaire ; les références sont des indicateurs de fonctionnement.
5. Pour les PFAS, l'absence de mesure ne signifie pas l'absence de pollution : seules les zones réellement mesurées sont interprétées.

## 9. Risques

| Risque | Probabilité | Impact | Mesure |
|---|---|---|---|
| Confusion entre limites et références dans la communication | Élevée | Élevé (alarmisme ou mauvaise priorisation) | Deux familles d'indicateurs toujours séparées, définitions affichées dans le tableau de bord |
| Double comptage de population (communes multi-réseaux) | Élevée | Moyen | Règle de calcul au niveau commune |
| Couverture PFAS incomplète | Certaine | Moyen | Zoom séparé et limite écrite |
| Communes non rattachées à l'INSEE (arrondissements, communes nouvelles) | Certaine | Faible (environ 5 % de la population avant correction) | Table de correspondance |
| Quota de stockage BigQuery gratuit (10 GiB à vie) | Moyenne | Élevé | Traitement local, seules les tables finales dans BigQuery |
| Délai court | Élevée | Élevé | Must d'abord ; Should et Could seulement si le Must est terminé |

## 10. Données personnelles et cadre légal (RGPD)

- Les données sont **publiques**, publiées sous **Licence Ouverte 2.0** (contrôle sanitaire) ; la source est citée dans tous les livrables.
- Elles décrivent des **prélèvements d'eau**, des réseaux et des communes : **aucune donnée personnelle**.
- Les noms d'exploitants et de collectivités réels présents dans les données sont affichés tels quels, sans jamais être rattachés à AquaNova.

## 11. Livrables et jalons

| Jalon | Contenu | Scénario (dates fictives) |
|---|---|---|
| Cadrage validé | Cette note, questions analytiques, dictionnaire des KPI, backlog | — |
| Maquette | Maquette basse fidélité du tableau de bord | 15 janvier |
| Version 1 | Tableau de bord avec les vraies données | 15 février |
| Version finale | Tableau de bord recetté, note d'une page, slides | 1er mars |
| Comité de direction | Présentation par Claire | 10 mars |

*Les dates ci-dessus sont celles du scénario. Le calendrier réel de réalisation du projet est plus court et suivi séparément.*

## 12. Critères de succès

- Le comité de direction **vote le plan** sans demander de reprendre les chiffres.
- Les directeurs régionaux **ouvrent le tableau de bord chaque mois**.
- Dans les 6 mois, **aucune non-conformité n'est apprise par AquaNova après un élu**.

## 13. Question ouverte

**Sur quels critères classer les réseaux ?** Population concernée, fréquence et durée des dépassements, nature sanitaire ou non, évolution dans le temps…
À trancher dans le dictionnaire des KPI, puis à faire valider par le sponsor.
