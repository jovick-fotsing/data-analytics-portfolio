# ⚡ Prévision de la consommation électrique française

### Anticiper la demande nationale pour réduire le coût de déséquilibre d'un fournisseur d'électricité

> **En bref** — Modèle de prévision de la consommation électrique française à J+1,
> confronté à la prévision officielle de RTE. **MAPE de 3,1 %** (contre 2,3 % pour RTE),
> soit un coût de déséquilibre **divisé par deux** par rapport à une approche naïve —
> de l'ordre de plusieurs dizaines de millions d'euros évités par an sur un portefeuille moyen.

**Stack :** Python (pandas, NumPy, scikit-learn, Matplotlib) · API REST (ODRÉ/RTE éCO2mix, Open-Meteo) · Power BI · DAX · Git

![Aperçu du dashboard](images/apercu-dashboard.png)

---

## 🎯 Contexte & problématique métier

L'électricité ne se stocke quasiment pas : à chaque instant, la production doit égaler la consommation.
Un **fournisseur d'électricité** doit donc **acheter à l'avance**, sur le marché de gros, l'énergie que
ses clients consommeront le lendemain — sur la base d'une **prévision**. Chaque erreur de prévision
l'oblige à se rééquilibrer en urgence à un prix punitif : c'est le **coût de déséquilibre**.

> **Problématique** — Prévoir la consommation électrique de J+1 pour réduire l'écart avec les prévisions
> d'achat, et donc le coût de déséquilibre supporté par le fournisseur.

**Questions analytiques :**
- Quelles régions consomment le plus, et à quelle période survient le pic annuel ?
- La consommation est-elle influencée par la météo (thermosensibilité) ?
- Peut-on prévoir la consommation de J+1, et avec quelle marge d'erreur ?
- Ce gain de précision se traduit-il en économies pour le fournisseur ?

---

## 📊 Données & sources

| Source | Contenu | Volume |
|---|---|---|
| **ODRÉ / RTE — éCO2mix national** (API) | Consommation réalisée + **prévision J-1 de RTE** + mix de production, pas de 15 min | 140 256 lignes (2022–2025) |
| **ODRÉ / RTE — éCO2mix régional** (API) | Consommation moyenne par région | 12 régions |
| **Open-Meteo — Historical Weather API** | Température quotidienne, 8 grandes villes | 2022–2025 |

Points clés du sourcing :
- Données récupérées **par API REST** (aucun téléchargement manuel), donc reproductibles.
- La **prévision J-1 officielle de RTE** est incluse dans les données : elle sert de **référence (benchmark)** professionnelle.
- Température nationale reconstruite en **moyenne pondérée par la population** de 8 métropoles
  (approche « température de référence France »), car la consommation suit la répartition de la population.

### Fiabilisation
- Agrégation au **pas journalier** (croisement météo simplifié, saisonnalité lisible).
- Nettoyage sur **règle explicite** : un jour valide = 48 relevés demi-horaires. Cette règle a écarté
  automatiquement deux jours tronqués aux bornes de la période (effet de fuseau horaire UTC/heure locale).
- Résultat : **1 460 jours complets et fiables**, sans doublon ni valeur aberrante.

---

## 🔍 Démarche analytique

### 1. Exploration — identifier les moteurs de la consommation

| Facteur | Effet mesuré | Interprétation métier |
|---|---|---|
| **Température** | Corrélation **−0,83**, relation non-linéaire (courbe en « crosse ») | Chauffage électrique (hiver) + climatisation (été) |
| **Jour de la semaine** | **−10,8 %** le week-end vs semaine | Activité économique (bureaux, industrie, commerces) |
| **Jours fériés** | **−17,4 %** vs jour ouvré normal | Jours creux, proches d'un dimanche |

> Contrôle de rigueur : l'écart semaine/week-end a été confirmé après vérification que les
> **températures moyennes des deux groupes étaient comparables** — écartant tout facteur de confusion météo.

### 2. Modélisation — prévision de J+1

- **Modèle : Random Forest** (scikit-learn), choisi car la relation température/consommation est **non-linéaire**
  (une régression linéaire simple aurait mal capté les extrêmes).
- **Variables :** température nationale, jour de la semaine, mois, indicateurs week-end / férié / ponts.
- **Séparation temporelle stricte** pour éviter toute fuite de données (*data leakage*) :
  - Entraînement : **2022–2024** (1 095 jours)
  - Test : **2025** (365 jours, jamais vus par le modèle)
- **Variable dominante :** la température explique **~87 %** de la capacité prédictive — cohérent avec la corrélation observée.

---

## 📈 Résultats chiffrés

### Précision de la prévision (année de test 2025)

| Méthode | MAPE |
|---|---|
| Prévision naïve (« comme il y a 7 jours ») | 6,0 % |
| **Modèle (Random Forest)** | **3,1 %** |
| RTE — prévision officielle (référence) | 2,3 % |

Le modèle se situe **à moins d'un point de la référence RTE**, tout en restant simple et explicable.

### Traduction en valeur métier — coût de déséquilibre

En traduisant l'erreur de prévision en coût pour un fournisseur de taille moyenne
*(hypothèses illustratives : 50 €/MWh, 5 % de part de marché)* :

| Méthode | Coût de déséquilibre annuel |
|---|---|
| Prévision naïve | ~71,7 M€ |
| **Modèle** | **~35,6 M€** |
| RTE | ~24,1 M€ |

> **Impact :** le modèle **divise par deux** le coût de déséquilibre par rapport à une approche naïve,
> soit un ordre de grandeur de **~36 M€ économisés par an**.
> Les montants absolus dépendent des hypothèses ; c'est le **rapport entre méthodes** qui est robuste.

---

## 🖥️ Restitution — dashboard Power BI

Dashboard trois pages, thème « Carnet Technique » (crème / cuivre) :

1. **Vue d'ensemble** — KPI (conso, température, MAPE vs RTE), thermosensibilité, carte régionale.
2. **Analyse** — nuage de points conso/température, effet calendaire, classement régional.
3. **Prévision** — duel Réel vs Modèle vs RTE sur 2025, coûts de déséquilibre.

Mesures **DAX** dédiées (MAPE recalculé à l'identique du Python, filtré sur le périmètre de test),
centralisées dans une table de mesures.

![Duel de prévision 2025](images/duel-prevision.png)

---

## ⚠️ Limites & pistes d'amélioration

- **Température réelle vs prévue** — le modèle utilise la température *observée* du jour. En conditions réelles,
  le fournisseur ne dispose que d'une *prévision* météo ; le MAPE réel intégrerait donc l'erreur météo.
  Le 3,1 % est un **plancher optimiste**, ce qui est assumé.
- **Périmètre national** pour la prévision (le régional sert l'analyse descriptive).
- **Pistes :** variables décalées (inertie thermique via la température de la veille), intégration d'une
  prévision météo réelle, et **industrialisation du pipeline** (entrepôt cloud type BigQuery, transformation dbt, orchestration).

---

## 🗂️ Structure du dépôt

```
04-prevision-consommation-electrique/
├── README.md
├── api.py             # récupération de la consommation nationale (API ODRÉ)
├── regional.py        # récupération de la consommation régionale (API ODRÉ)
├── analyse.py         # fiabilisation, exploration, modèle, valorisation
├── data/              # CSV générés (conso, météo, dashboard, coûts)
├── images/            # captures du dashboard et graphiques
└── dashboard.pbix     # rapport Power BI
```

---

## 🧰 Compétences démontrées

**Analyse :** cadrage métier · exploration statistique · test d'hypothèses · contrôle de facteur de confusion · lecture critique des résultats
**Technique :** Python (pandas, scikit-learn) · API REST · feature engineering · machine learning supervisé · séparation temporelle · Power BI · DAX · Git
**Métier :** compréhension du secteur de l'énergie · benchmark contre une référence · traduction d'un résultat technique en impact financier

---

*Projet réalisé par Jovick Fotsing — Data Analyst BI.*
*Données : Open Data Réseaux Énergies (RTE) & Open-Meteo, sous licences ouvertes.*
