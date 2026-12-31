# Maquette basse fidélité du tableau de bord

> Plan « au crayon » du tableau de bord Power BI, validé avant tout développement.
> Projet fictif AquaNova (scénario pédagogique), données publiques réelles. Indicateurs : voir `03-dictionnaire-kpi.md`. User stories : voir `04-backlog.md`.

**Fil narratif :** vue d'ensemble → où agir → alertes → quand agir → anticiper.

**Filtres communs à toutes les pages** (bandeau du haut) : Année (2023 / 2024 / 2025 / toutes) · Région (Occitanie / Nouvelle-Aquitaine / Auvergne-Rhône-Alpes / tout le portefeuille).
**Règle :** le comparatif « France » n'est jamais filtré par région. Il reste la moyenne nationale, pour garder un point de repère.

---

## Page 1 — Vue d'ensemble (comité de direction) · US2.1, US2.2

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Année ▼]  [Région ▼]                       Données : SISE-Eaux 2023-2025 │
├───────────────────────┬───────────────────────┬──────────────────────┤
│ TAUX DE NON-CONFORMITÉ│ ÉCART AVEC LE RESTE   │ HABITANTS EXPOSÉS     │
│ SANITAIRE (K4)        │ DE LA FRANCE (K11)    │ À ≥ 1 DÉPASSEMENT (K7)│
│   x,xx %              │   +/- xx %            │   xxx xxx hab.        │
│   France : x,xx %     │   vert si < 0         │   soit xx % (K8)      │
├───────────────────────┴───────────────┬───────┴──────────────────────┤
│ K4 PAR MOIS, 2023-2025                │ RÉPARTITION DES DÉPASSEMENTS │
│ ─── portefeuille   - - - France       │ DE LIMITES PAR FAMILLE       │
│   (courbe, 36 mois)                   │ (barres : bactéries,         │
│                                       │  pesticides, nitrates, …)    │
├───────────────────────────────────────┴──────────────────────────────┤
│ Phrase clé : « En 2025, x réseaux en alerte sanitaire ; voir page 3 » │
└──────────────────────────────────────────────────────────────────────┘
```

## Page 2 — Où agir (investissement 2027) · US2.3

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Année ▼]  [Région ▼]                                                 │
├──────────────────────────────────────┬───────────────────────────────┤
│ TOP 10 DES RÉSEAUX — SCORE K12 /100  │ CHAQUE POINT = UN RÉSEAU       │
│ (barres horizontales triées)         │ x : population desservie (K6,  │
│ Réseau A ██████████████ 87           │     échelle logarithmique)     │
│ Réseau B ███████████ 74              │ y : taux non-conformité (K4)   │
│ …                                    │ couleur : top 10 / autres      │
│ survol : détail des 4 critères       │ (lien avec l'hypothèse H1)     │
├──────────────────────────────────────┴───────────────────────────────┤
│ TABLEAU : réseau · région · habitants · K4 · K9 · K5 · score          │
│ Réseaux < 12 prélèvements : « données insuffisantes », listés à part  │
└──────────────────────────────────────────────────────────────────────┘
```

## Page 3 — Alertes sanitaires (directeurs régionaux) · US3.1, US3.2, US3.3, US3.5

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Année ▼]  [Région ▼]                                                 │
├───────────────────────┬──────────────────────────────────────────────┤
│ RÉSEAUX EN ALERTE     │ K4 MENSUEL DE MA RÉGION vs FRANCE             │
│ SANITAIRE (K13)       │ (mois > 2 × France en rouge)                  │
│   xx réseaux          │                                              │
├───────────────────────┴──────────────────────────────────────────────┤
│ LISTE DES RÉSEAUX EN ALERTE (toutes tailles)                          │
│ réseau · communes desservies · habitants · mois en dépassement (K9)   │
├──────────────────────────────────────────────────────────────────────┤
│ PARAMÈTRES EN CAUSE DANS MA RÉGION (barres, dépassements de limites)  │
├──────────────────────────────────────────────────────────────────────┤
│ VIGILANCE BACTÉRIO POUR L'ANNÉE SUIVANTE (K16, ajouté après H5d)      │
│ [ Rouge : xx ]  [ Orange seul : xx ]  [ Normal : xx ] réseaux         │
│ Liste des réseaux « orange » : réseau · habitants (tri décroissant)   │
└──────────────────────────────────────────────────────────────────────┘
```

## Page 4 — Quand agir (saisonnalité) · US3.4

```
┌──────────────────────────────────────────────────────────────────────┐
│ [Région ▼]                                                            │
├──────────────────────────────────────────────────────────────────────┤
│ TAUX BACTÉRIOLOGIQUE (K2) PAR MOIS DE L'ANNÉE (janv. → déc., 3 ans)   │
│ (colonnes ; juin à octobre mis en évidence — résultat H4)             │
├──────────────────────────────────────────────────────────────────────┤
│ Phrase clé : « Le taux d'été est x fois celui de l'hiver »            │
└──────────────────────────────────────────────────────────────────────┘
```

## Page 5 — Anticiper : PFAS 2026 · US4.1 (Should)

```
┌──────────────────────────────────────────────────────────────────────┐
│ ⚠ Contrôle obligatoire depuis le 01/01/2026 : non mesuré ≠ absent      │
├───────────────────────┬──────────────────────────────────────────────┤
│ COUVERTURE (K14)      │ DÉPASSEMENTS > 0,1 µg/L (K15)                 │
│ xx % des réseaux      │ xx prélèvements · liste des réseaux concernés │
│ analysés              │                                              │
└───────────────────────┴──────────────────────────────────────────────┘
```

---

## Règles visuelles

1. Le chiffre le plus important de la page est en haut à gauche, en grand.
2. Un chiffre n'est jamais seul : il a toujours un point de comparaison (France, année précédente).
3. Rouge = dépassement de **limite** (sanitaire) ; orange = dépassement de **référence** (fonctionnement). Ces couleurs ne servent à rien d'autre.
4. Chaque page se termine par une phrase clé, écrite en langage métier.
5. Les nombres sont toujours accompagnés d'un taux.
