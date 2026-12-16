# PL_Ingestion — pipeline Data Factory

> Configuration relevée le 16/12/2026. Captures : `captures/40` à `45`.
> Le pipeline n'a pas d'export en un clic ; ce fichier le remplace.

## Le canevas

```
                    ┌─ Archiver_sessions ──────→ Charger_bronze_sessions
Definir_date ──────┤
  (Définir une      └─ Archiver_marche_energie → Charger_marche_energie
   variable)
```

**Paramètre du pipeline** : `p_date`, type *Chaîne*, **sans valeur par défaut**.
**Variable** : `v.date` (avec un point, pas un tiret bas), alimentée par `Definir_date`.

Les deux branches partent en parallèle de `Definir_date` ; à l'intérieur de chaque
branche, le chargement **attend la réussite** de l'archivage (flèche verte).

---

## Le principe : deux étages, deux formats

| Étage | Format | Rôle |
|---|---|---|
| **Archiver** | `Binary` | Recopie les octets **sans les lire** |
| **Charger** | `DelimitedText` | Parse le CSV et écrit la table |

**C'est la décision la plus importante du pipeline.** Une copie binaire ne parse rien :
elle ne peut donc ni perdre une ligne, ni mal interpréter un séparateur, ni tronquer
une valeur. L'archive est **la preuve** de ce qui a été livré ce jour-là.

Le parsing, lui, n'arrive qu'au second étage. S'il se trompe, l'original est intact
dans `raw/` et on peut rejouer.

---

## Archiver_sessions

### Source

| Paramètre | Valeur |
|---|---|
| Connexion | `LH_Bronze (NEOBORNE_DEV)` |
| Dossier racine | **Fichiers** |
| Type de chemin | **Chemin de fichier générique** |
| Chemins génériques | `landing/sessions` **/** `*.csv` |
| Recursively | ✅ |
| Format de fichier | **Binary** |

### Destination

| Paramètre | Valeur |
|---|---|
| Connexion | `LH_Bronze (NEOBORNE_DEV)` |
| Dossier racine | **Fichiers** |
| Chemin d'accès au fichier | `raw/sessions/date_chargement=@{variables('v.date')}` |
| Format de fichier | **Binary** |

**Le `date_chargement=` dans le nom du dossier n'est pas décoratif.** C'est une
partition au format Hive : Spark la reconnaît et crée automatiquement une colonne
`date_chargement` quand il lit `raw/sessions/`. C'est elle qui, au chapitre 4.2,
permet de dédoublonner en gardant **le chargement le plus récent** :

```python
Window.partitionBy("session_id").orderBy(F.desc("date_chargement"))
```

> ⚠️ Le caractère `=` est **refusé par l'interface de dépôt de fichiers** de Fabric
> (erreur HTTP 400). D'où la fonction `installer()` des notebooks : déposer où
> l'interface accepte, ranger en Python où Spark attend. Voir `anomalies.md`, partie D.

---

## Charger_bronze_sessions

### Source

| Paramètre | Valeur |
|---|---|
| Dossier racine | **Fichiers** |
| Chemins génériques | `raw/sessions` **/** `*.csv` |
| Recursively | ✅ |
| Format de fichier | **DelimitedText** |

`Recursively` coché est indispensable : les fichiers sont dans des sous-dossiers
`date_chargement=...`. Sans lui, le chargement ne trouverait rien — et **réussirait
quand même**, en écrivant une table vide.

### Destination

| Paramètre | Valeur |
|---|---|
| Dossier racine | **Tables** |
| Table | `dbo.bronze_sessions` |
| Action de table | **Remplacer** |

**Remplacer, pas Ajouter.** Chaque exécution relit *tout* `raw/sessions/` et réécrit
la table entière. Le pipeline est donc **idempotent** : le relancer dix fois donne le
même résultat. C'est la même propriété que le Dataflow `DF_Tarifs`, la procédure
`charger_gold` et les notebooks silver.

Ajouter aurait doublé les lignes à chaque passage.

### Mappage

**Vide** — aucun mappage explicite, donc mappage automatique par nom de colonne.

C'est voulu ici : toutes les colonnes bronze sont en texte, et un mappage figé
casserait dès qu'une colonne apparaît à la source. Le prix à payer est qu'un
changement de schéma passe sans alerte.

---

## Le point faible connu, et ce qu'on en a appris

### Le compteur n'est pas le même selon le format

| Activité | Format | Compteur à surveiller |
|---|---|---|
| `Archiver_*` | Binary | **`filesWritten`** |
| `Charger_*` | DelimitedText | **`rowsCopied`** |

`rowsCopied` **n'existe pas** sur une copie binaire. Une activité d'archivage qui
réussit sans rien copier n'a donc aucun compteur de lignes à zéro pour le trahir —
elle est simplement verte.

### Ce qui est arrivé le 22/11/2026

`Archiver_marche_energie` cherchait `*.csv` alors que le fichier était un `.parquet`.
L'activité a été **verte pendant plusieurs exécutions, en ne copiant rien.**

Cause racine plus profonde encore : le fichier n'avait jamais été déposé dans
`landing/marche_energie`.

> **« Réussi » ne veut pas dire « a fait quelque chose ».**
> C'est devenu le fil rouge du projet — et le sujet du premier post LinkedIn.

### Les garde-fous conçus mais non implémentés

Le correctif est écrit dans `notes/architecture.md` : une activité **Échec** derrière
chaque copie, déclenchée par une condition sur le compteur.

```
@equals(activity('Archiver_sessions').output.filesWritten, 0)
→ branche Vraie : activité Échec
   message : @concat('Archivage vide : aucun fichier copie depuis landing/sessions le ', variables('v.date'))
   code    : ARCHIVAGE_VIDE

@less(activity('Charger_bronze_sessions').output.rowsCopied, 1)
→ branche Vraie : activité Échec
   code    : CHARGEMENT_VIDE
```

Chaîne cible :
`Definir_date → Archiver_X → Verif_archivage_X → Charger_X → Verif_chargement_X`

Non posés faute de temps avant l'expiration de l'essai. **C'est la première chose à
refaire si le projet est repris** — et l'idée vient d'un échange LinkedIn avec un
Tech Lead Data Cloud après la publication du post.
