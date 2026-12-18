# DF_Tarifs — Dataflow Gen2

> Code M des 5 requêtes, récupéré le 16/12/2026 via l'Éditeur avancé.
> Source unique : `tarifs_offres.xlsx` (4 onglets), déposé dans `Files/raw/tarifs/`.
> Destination : **LH_Bronze**, schéma `dbo`, méthode **Remplacer**, mappage
> automatique avec changement de schéma autorisé.

Le Dataflow est le seul objet du projet qui n'a pas d'export en un clic.
Ce fichier le remplace : il suffit de recoller chaque script dans l'Éditeur
avancé d'un nouveau Dataflow pour le reconstruire à l'identique.

## Architecture : une source, quatre sorties

`Classeur_tarifs` est une **requête source partagée** : elle ouvre le classeur une
fois, et les quatre requêtes bronze s'y branchent. Un seul point à changer si le
fichier bouge.

```
Classeur_tarifs  (Excel.Workbook)
   ├── bronze_offres      ← onglet « Offres »
   ├── bronze_grille      ← onglet « Grille tarifaire »
   ├── bronze_heures      ← onglet « Heures creuses »
   └── bronze_objectifs   ← onglet « Objectifs 2026 »
```

---

## Classeur_tarifs

```m
Excel.Workbook(#"Navigation 6", null, true)
```

---

## bronze_offres

```m
let
  Source = Classeur_tarifs,
  Navigation = Source{[Item = "Offres", Kind = "Sheet"]}[Data],
  #"Type de colonne changé" = Table.TransformColumnTypes(Navigation, {{"Column1", type text}, {"Column2", type text}, {"Column6", type text}}, "fr"),
  #"Premières lignes supprimées" = Table.Skip(#"Type de colonne changé", each [Column1]<> "code_offre"),
  #"En-têtes promus" = Table.PromoteHeaders(#"Premières lignes supprimées", [PromoteAllScalars = true]),
  #"Type de colonne changé 1" = Table.TransformColumnTypes(#"En-têtes promus", {{"abonnement_mensuel_ttc_eur", type number}, {"remise_kwh_pct", Int64.Type}, {"frais_session_ttc_eur", type number}}, "fr")
in
  #"Type de colonne changé 1"
```

## bronze_grille

```m
let
  Source = Classeur_tarifs,
  Navigation = Source{[Item = "Grille tarifaire", Kind = "Sheet"]}[Data],
  #"Type de colonne changé" = Table.TransformColumnTypes(Navigation, {{"Column1", type text}, {"Column2", type text}, {"Column3", type text}, {"Column6", type text}, {"Column7", type text}}, "fr"),
  #"Premières lignes supprimées" = Table.Skip(#"Type de colonne changé", each [Column1]<> "code_offre"),
  #"En-têtes promus" = Table.PromoteHeaders(#"Premières lignes supprimées", [PromoteAllScalars = true]),
  #"Type de colonne changé 1" = Table.TransformColumnTypes(#"En-têtes promus", {{"prix_kwh_hp_ttc", type number}, {"prix_kwh_hc_ttc", type number}, {"date_debut_validite", type date}, {"date_fin_validite", type date}}, "fr"),
  #"Colonne personnalisée ajoutée" = Table.AddColumn(#"Type de colonne changé 1", "_date_chargement", each Date.ToText(Date.From(DateTimeZone.UtcNow()), "yyyy-MM-dd")),
  #"Type de colonne changé 2" = Table.TransformColumnTypes(#"Colonne personnalisée ajoutée", {{"_date_chargement", type text}}),
  #"Colonne personnalisée ajoutée 1" = Table.AddColumn(#"Type de colonne changé 2", "_fichier_racine", each "raw/tarifs/tarifs_offres.xls"),
  #"Type de colonne changé 3" = Table.TransformColumnTypes(#"Colonne personnalisée ajoutée 1", {{"_fichier_racine", type text}}),
  #"Colonnes renommées" = Table.RenameColumns(#"Type de colonne changé 3", {{"_fichier_racine", "_fichier_source"}})
in
  #"Colonnes renommées"
```

## bronze_heures

```m
let
  Source = Classeur_tarifs,
  Navigation = Source{[Item = "Heures creuses", Kind = "Sheet"]}[Data],
  #"En-têtes promus" = Table.PromoteHeaders(Navigation, [PromoteAllScalars = true]),
  #"Type de colonne changé" = Table.TransformColumnTypes(#"En-têtes promus", {{"periode", type text}, {"heure_debut", type time}, {"heure_fin", type time}, {"jours", type text}}, "fr")
in
  #"Type de colonne changé"
```

## bronze_objectifs

```m
let
  Source = Classeur_tarifs,
  Navigation = Source{[Item = "Objectifs 2026", Kind = "Sheet"]}[Data],
  #"Type de colonne changé" = Table.TransformColumnTypes(Navigation, {{"Column1", type text}, {"Column4", type text}}, "fr"),
  #"Premières lignes supprimées" = Table.Skip(#"Type de colonne changé", each [Column1]<> "type_site"),
  #"En-têtes promus" = Table.PromoteHeaders(#"Premières lignes supprimées", [PromoteAllScalars = true]),
  #"Type de colonne changé 1" = Table.TransformColumnTypes(#"En-têtes promus", {{"objectif_sessions_mois", type text}, {"objectif_ca_mois_eur", type text}}, "fr")
in
  #"Type de colonne changé 1"
```

---

## Ce que ce code dit, et qu'une capture n'aurait pas montré

### 1. La technique du `Table.Skip` conditionnel

```m
Table.Skip(source, each [Column1] <> "code_offre")
```

Les onglets Excel commencent par des lignes de titre et de commentaire avant le vrai
tableau. La solution naïve est `Table.Skip(source, 3)` — **elle casse dès que quelqu'un
ajoute une ligne de commentaire dans le classeur.**

Ici on saute les lignes **tant que** la première colonne ne vaut pas `code_offre`.
Le nombre de lignes d'en-tête peut changer : le code continue de marcher.

C'est la même philosophie que les garde-fous du pipeline : ne pas dépendre d'une
position, dépendre d'un repère.

### 2. La traçabilité n'est posée que sur une requête sur quatre

| Requête | `_date_chargement` | `_fichier_source` |
|---|---|---|
| `bronze_grille` | oui | oui |
| `bronze_offres` | **non** | **non** |
| `bronze_heures` | **non** | **non** |
| `bronze_objectifs` | **non** | **non** |

Les trois autres n'ont aucune colonne de traçabilité. C'est pour ça que la fonction
`lire_bronze()` des notebooks silver existe : elle ajoute ces colonnes à vide quand
elles manquent, au lieu de planter.

Un outil visuel n'impose aucune convention : **ce qui n'est pas fait à la main n'est
pas fait.** Un notebook, lui, partage une fonction `ecrire_bronze()` qui pose les deux
colonnes systématiquement, sur les quatre sources.

### 3. Le chemin de traçabilité est faux

```m
each "raw/tarifs/tarifs_offres.xls"
```

Le fichier réel est `tarifs_offres.**xlsx**`. La colonne `_fichier_source` de
`bronze_grille` pointe donc vers un fichier qui n'existe pas.

Et c'est une **chaîne écrite en dur** : si le fichier change de nom ou de dossier,
la colonne ment sans que rien ne le signale. Une traçabilité codée en dur n'est pas
une traçabilité, c'est un commentaire.

Dans les notebooks, `_fichier_source` est **dérivé du chemin réellement lu** — il ne
peut pas se désynchroniser.

### 4. Le nom de la table, c'est le nom de la requête

Il n'y a pas de réglage séparé : la destination reprend le nom de la requête.
C'est pourquoi la table s'appelle `bronze_grille` et non `bronze_grille_tarifaire`,
ce qui a cassé le chapitre 4.4 un mois plus tard (voir partie D-bis d'`anomalies.md`).

### 5. Les objectifs restent en texte, volontairement

```m
{{"objectif_sessions_mois", type text}, {"objectif_ca_mois_eur", type text}}
```

C'est le bon choix : l'onglet contient `185 000 €`, `112000`, `24 000 €` — trois
écritures différentes (anomalie A6). Les convertir ici ferait échouer le type et
**viderait silencieusement les valeurs**. On garde le texte en bronze, on nettoie
en silver, où l'échec est détectable.

---

## Destination des données (identique pour les 4)

| Paramètre | Valeur |
|---|---|
| Espace de travail | `NEOBORNE_DEV` |
| Lakehouse | `LH_Bronze` |
| Schéma | `dbo` |
| Méthode de mise à jour | **Remplacer** |
| Mappage de colonnes | Automatique, changement de schéma autorisé |

**Remplacer** et non Ajouter : le Dataflow est donc **idempotent**. Le relancer dix
fois donne le même résultat — la même propriété que la procédure `charger_gold` du 5.2
et que les notebooks silver.
