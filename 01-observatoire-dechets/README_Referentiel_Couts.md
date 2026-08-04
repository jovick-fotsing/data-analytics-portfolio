# Référentiel de coûts — documentation des règles de gestion

## Objet

Ces deux tables de référence permettent de valoriser financièrement les tonnages issus des jeux de données SINOE (ADEME), qui ne contiennent que des volumes. Elles alimentent l'axe économique du tableau de bord.

## Fichier 1 — `Ref_Couts_Flux.csv`

Coût unitaire par flux de déchets, exprimé en euros par tonne.

### Définition retenue

La valeur retenue est le **coût aidé**, c'est-à-dire le coût restant à la charge de la collectivité une fois déduits les soutiens des éco-organismes et les recettes de revente des matériaux. Ce choix est volontaire : c'est l'indicateur de pilotage économique réel.

Le coût complet (charges brutes avant soutiens) n'est pas retenu ici, mais reste disponible dans le référentiel ADEME pour un approfondissement.

### Niveaux de confiance

Trois statuts sont attribués à chaque valeur, et doivent être respectés dans toute lecture du tableau de bord :

- **Publié** — valeur directement issue du référentiel national des coûts de l'ADEME. Fiabilité forte.
- **Estimé** — valeur reconstituée à partir des parts de coût et de tonnage publiées par l'ADEME. Cohérence interne vérifiée, ordre de grandeur fiable.
- **Hypothèse** — valeur de travail construite par extrapolation, en l'absence de publication détaillée. À utiliser pour la démonstration méthodologique, pas pour une décision réelle.

### Limites connues

1. **Millésime** — les valeurs sont ancrées sur le référentiel 2016. Les coûts ont augmenté depuis, notamment sous l'effet de la hausse de la TGAP sur le stockage et l'incinération. Un coefficient d'actualisation peut être appliqué en paramètre.
2. **Moyennes nationales** — aucune différenciation par typologie d'habitat (rural, mixte, urbain), alors que le référentiel ADEME montre des écarts significatifs.
3. **Périmètre** — France métropolitaine. Les DROM-COM font l'objet d'un référentiel distinct avec des coûts sensiblement supérieurs.

## Fichier 2 — `Ref_Decomposition_Couts.csv`

Répartition indicative du coût entre les grandes étapes techniques : collecte, transport, tri et surtri, traitement, stockage.

**Statut : intégralement hypothétique.** Cette table ne provient pas d'une publication ADEME. Elle sert à démontrer la capacité à décomposer un coût par étape de la chaîne, comme le fait la matrice des coûts ADEME. Les parts sont normalisées et somment à 1.

Elle ne doit en aucun cas être présentée comme une donnée de référence.

## Règles d'usage dans le tableau de bord

- Toute valeur de statut « Hypothèse » doit être visuellement signalée dans les restitutions.
- Le millésime doit être affiché à côté de tout indicateur monétaire.
- Les indicateurs de tonnage (données SINOE) et les indicateurs monétaires (ces tables) ne doivent pas être présentés avec le même niveau de confiance.

## Traçabilité

| Élément | Source |
|---|---|
| Tonnages | ADEME / SINOE, via data.gouv.fr, Licence Ouverte |
| Population | INSEE, populations de référence, population municipale |
| Coûts publiés | Référentiel national des coûts du service public de gestion des déchets, ADEME |
| Coûts estimés et hypothèses | Construction propre, documentée ci-dessus |
