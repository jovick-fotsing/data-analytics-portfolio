# 🗑️ Observatoire des déchets — Dashboard Power BI

> Pilotage **opérationnel et financier** de la gestion des déchets ménagers · France métropolitaine, 2009–2021.

![Dashboard](./images/synthese.png)
<!-- Ajoute ta capture dans le dossier images/ et nomme-la synthese.png -->

## 🎯 Objectif

Croiser deux regards rarement réunis : l'**opérationnel** (tonnages, filières de traitement, taux de valorisation) et le **financier** (coût de traitement, coût par habitant), par territoire et dans le temps.

## 📊 Données

5 jeux de données ouverts (**SINOE / ADEME** et **INSEE**) via [data.gouv.fr](https://data.gouv.fr) : destination des déchets par type de traitement (14 660 lignes, années impaires 2009–2021), population municipale, et deux référentiels de coûts construits.

## 🔧 Démarche

1. Nettoyage et jointures **100 % Power Query (M)**
2. Modèle en **étoile** (`Fact_Tonnages` + dimensions Territoire, Type de déchet, Date + référentiels de coûts)
3. **8 mesures DAX**
4. Dashboard **2 pages** (Synthèse + Méthodologie)

## ⚠️ Défis techniques relevés

- **Décimales françaises** mal typées, multipliant les montants par 100 → corrigées via les paramètres régionaux
- **Réconciliation des codes départements SINOE ↔ INSEE** (Corse 2A/2B, DROM) → 96 = 96, zéro donnée orpheline
- **Enquête bisannuelle** (années impaires) → évolution calculée à **N-2**

## 📈 Résultats

- Taux de valorisation **~49 %** (2021, en progression)
- Coût de gestion **~108 €/habitant**
- Départements touristiques/littoraux = plus gros producteurs par habitant
- Hypothèses de coût et limites **documentées** (statut Publié/Estimé/Hypothèse, millésime affiché)

## 🛠️ Stack

`Power Query (M)` · `DAX` · `Power BI` · `Excel`
