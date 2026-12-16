# SM_NeoBorne — modele semantique Direct Lake

> Documentation du modele semantique construit aux chapitres 5.3 et 5.4.
> **Direct Lake sur OneLake**, 7 tables, 7 relations, 12 mesures.
> Les 7 tables viennent du Warehouse `WH_Gold` (voir `../sql/`).

> **Note :** apres le renommage metier du 5.4, Power BI a mis a jour le code des mesures.
> Les references `fait_sessions` / `fait_maintenance` / `dim_date` ci-dessous sont les
> noms **techniques** d'origine ; dans le modele livre elles s'ecrivent `Sessions`,
> `Maintenance` et `Date`. Le code reste valable tel quel si on recree le modele avant
> renommage.

---

## 1. Tables et mode de stockage

| Table (metier) | Table (technique) | Lignes | Role |
|---|---|---|---|
| Sessions | `fait_sessions` | 382 312 | Fait — une session de charge |
| Maintenance | `fait_maintenance` | 6 729 | Fait — une intervention |
| Date | `dim_date` | 1 096 | Dimension partagee, marquee table de dates |
| Point de charge | `dim_point_de_charge` | 1 046 | Dimension partagee |
| Abonne | `dim_abonne` | 13 829 | Dimension SCD 2 |
| Offre | `dim_offre` | 5 | Dimension |
| Panne | `dim_panne` | 9 | Dimension |

`EVALUATE TABLETRAITS()` : les 7 en `DirectLake`, aucune bascule.

La vue `v_marge_sessions` est **volontairement exclue** : une vue SQL n'est pas une
table Delta et ferait sortir le modele du Direct Lake.

## 2. Les 7 relations

Toutes en **plusieurs a un (`*:1`)**, **filtre croise unique**, actives.

| Depuis | Vers |
|---|---|
| `fait_sessions[date_key]` | `dim_date[date_key]` |
| `fait_sessions[point_key]` | `dim_point_de_charge[point_key]` |
| `fait_sessions[abonne_key]` | `dim_abonne[abonne_key]` |
| `fait_sessions[offre_key]` | `dim_offre[offre_key]` |
| `fait_maintenance[date_key]` | `dim_date[date_key]` |
| `fait_maintenance[point_key]` | `dim_point_de_charge[point_key]` |
| `fait_maintenance[panne_key]` | `dim_panne[panne_key]` |

**Aucune relation entre les deux faits.** Le croisement passe par les deux dimensions
partagees (`Date` et `Point de charge`). Filtre unique et non bidirectionnel : le
bidirectionnel creerait des chemins ambigus des qu'une dimension touche deux faits.

---

## 3. Les 12 mesures

### Dossier « Activite »

```dax
Nombre de sessions = COUNTROWS ( fait_sessions )
```
*Format : nombre entier avec separateur.*
Nombre de sessions de charge, y compris les sessions interrompues et les echecs de
demarrage (0 kWh). Une session = un vehicule branche sur un point de charge.

```dax
Énergie delivree (kWh) = SUM ( fait_sessions[energie_kwh] )
```
*Format : nombre entier avec separateur.*
Energie electrique delivree aux vehicules pendant les sessions, en kilowattheures.
1 000 kWh = 1 MWh.

```dax
Nombre d'interventions = COUNTROWS ( fait_maintenance )
```
*Table : `fait_maintenance`. Format : nombre entier.*
Nombre d'interventions de maintenance, preventives et correctives.

### Dossier « Finance »

```dax
Chiffre d'affaires TTC = SUM ( fait_sessions[montant_ttc_eur] )
```
*Format : devise EUR, 0 decimale.*
Montant facture aux clients pour les sessions de charge, toutes taxes comprises.
N'inclut pas les abonnements mensuels.

```dax
Prix moyen HT par kWh =
DIVIDE ( SUM ( fait_sessions[montant_ht_eur] ), [Énergie delivree (kWh)] )
```
*Format : devise EUR, 3 decimales.*
Prix moyen paye par les clients pour un kWh, hors taxes (TVA 20 % retiree).

> `DIVIDE` et non `/` : renvoie une case vide au lieu d'une erreur quand le denominateur
> vaut zero. Et on ne stocke jamais un ratio dans un fait : on le calcule dans une mesure,
> ce qui le rend juste a tous les niveaux d'agregation.

```dax
Marge energie HT = SUM ( fait_sessions[marge_energie_ht_eur] )
```
*Format : devise EUR, 0 decimale.*
Chiffre d'affaires HT moins le cout d'achat de l'electricite au prix spot de l'heure de
debut de session. **Ce n'est PAS la marge de l'entreprise** : reseau, taxes sur
l'energie, maintenance et amortissement des bornes ne sont pas deduits. Vide pour les
sessions sans montant ou sans prix spot.

```dax
Marge energie par kWh =
DIVIDE (
    [Marge energie HT],
    CALCULATE ( [Énergie delivree (kWh)], NOT ISBLANK ( fait_sessions[marge_energie_ht_eur] ) )
)
```
*Format : devise EUR, 3 decimales.*
Marge sur l'energie pour un kWh vendu, hors taxes. **Calculee uniquement sur les
sessions dont la marge est connue.**

> Le `CALCULATE` du denominateur est essentiel : sans lui, les 3 076 sessions sans marge
> (1 535 sans montant + 1 541 sans prix spot) feraient baisser le resultat a tort.

```dax
Chiffre d'affaires TTC N-1 =
CALCULATE ( [Chiffre d'affaires TTC], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```
*Format : devise EUR, 0 decimale.*
Chiffre d'affaires TTC sur la meme periode un an plus tot.

> Fonctionne **parce que** `dim_date` est marquee comme table de dates. Sans ce marquage,
> la mesure renverrait des resultats faux sans prevenir.

```dax
Évolution du CA vs N-1 =
IF (
    NOT ISBLANK ( [Chiffre d'affaires TTC] ),
    DIVIDE ( [Chiffre d'affaires TTC] - [Chiffre d'affaires TTC N-1], [Chiffre d'affaires TTC N-1] )
)
```
*Format : pourcentage, 1 decimale.*
Variation du chiffre d'affaires TTC par rapport a la meme periode de l'annee precedente.
Vide s'il n'y a pas de donnees sur l'une des deux periodes.

> **Le `IF` est ma correction, pas celle du cours.** Sans lui, l'annee 2026 — presente
> au calendrier mais sans aucune session — affichait **−1, soit −100 %**. Dans un
> rapport, un directeur y aurait lu un effondrement du chiffre d'affaires.

### Dossier « Exploitation »

```dax
Heures disponibles =
VAR DernierJour = CALCULATE ( MAX ( fait_sessions[debut_utc] ), REMOVEFILTERS () )
RETURN
SUMX (
    FILTER ( VALUES ( dim_date[date] ), dim_date[date] <= DernierJour ),
    VAR Jour = dim_date[date]
    RETURN
        24 * COUNTROWS (
            FILTER (
                dim_point_de_charge,
                NOT ISBLANK ( dim_point_de_charge[date_mise_en_service] )
                    && dim_point_de_charge[date_mise_en_service] <= Jour
            )
        )
)
```
**Mesure masquee** — outil pour les deux suivantes, pas un indicateur metier.

Trois details :
- `NOT ISBLANK` ecarte le membre `-1 / Inconnu`. **En DAX, une date vide est inferieure
  a toutes les autres** : sans ce filtre, le point inconnu serait compte en service
  depuis toujours.
- `dim_date[date] <= DernierJour` s'arrete au dernier jour avec des donnees
  (31/12/2025 ici). Sans lui, toute l'annee 2026 du calendrier serait comptee et les
  taux chuteraient d'un tiers.
- `FILTER ( dim_point_de_charge, ... )` respecte les filtres du visuel.

```dax
Taux d'utilisation = DIVIDE ( SUM ( fait_sessions[duree_min] ) / 60, [Heures disponibles] )
```
*Format : pourcentage, 2 decimales.*
Part du temps pendant laquelle les points de charge sont occupes par un vehicule.
Un point mis en service en cours de periode n'est compte qu'a partir de sa date de mise
en service.

```dax
Disponibilite =
1 - DIVIDE (
    CALCULATE ( SUM ( fait_maintenance[duree_h] ), fait_maintenance[type_intervention] = "Corrective" ),
    [Heures disponibles]
)
```
*Table : `fait_maintenance`. Format : pourcentage, 2 decimales.*
Part du temps pendant laquelle les points de charge ne sont pas en panne. Les
interventions preventives et les pannes non cloturees ne sont pas comptees.

> **⚠️ Defaut connu et quantifie.** `Heures disponibles` s'arrete au 31/12/2025
> (dernier jour des sessions) mais la duree des pannes compte janvier 2026 inclus :
> numerateur sur 25 mois, denominateur sur 24. L'indisponibilite est surestimee
> d'environ **4,5 %**, de facon identique sur les quatre constructeurs — le classement
> n'est pas affecte, le niveau absolu est legerement pessimiste.
> Correction possible : prendre le maximum des deux faits dans `DernierJour`.

---

## 4. Valeurs de controle (16/12/2026)

| Mesure | Valeur |
|---|---|
| Nombre de sessions | **382 312** |
| Énergie delivree (kWh) | **11 587 814,79** |
| Chiffre d'affaires TTC | **5 981 756,10 EUR** |
| Prix moyen HT par kWh | **0,430 EUR** |
| Marge energie HT | **4 270 898,52 EUR** |
| Marge energie par kWh | **0,371 EUR** |
| Nombre d'interventions | **6 729** |

Par annee :

| Annee | CA TTC | CA N-1 | Evolution |
|---|---|---|---|
| 2024 | 2 378 330,11 EUR | — | — |
| 2025 | 3 603 425,99 EUR | 2 378 330,11 EUR | **+51,5 %** |
| 2026 | — | 3 603 425,99 EUR | — |

Par constructeur :

| Constructeur | Points | Disponibilite | Indisponibilite | Taux d'utilisation |
|---|---|---|---|---|
| EkoCharge | 242 | 99,33 % | 0,67 % | 2,93 % |
| Voltaris | 364 | 99,29 % | 0,71 % | 2,96 % |
| Nordwatt | 245 | 99,29 % | 0,71 % | 3,11 % |
| **Amperio** | **194** | **96,58 %** | **3,42 %** | **3,03 %** |

**Les bornes Amperio tombent 4,9 fois plus souvent en panne que les autres, alors que
leur taux d'utilisation est exactement dans la moyenne.** Ce n'est pas un effet de
l'usage : c'est le materiel.

---

## 5. Modele lisible par un humain et par une IA

- **Noms metier** sur les 7 tables et toutes les colonnes visibles
- **Description** sur chaque table, chaque mesure et les colonnes visibles principales
- **Masque** : les cles `_key`, les colonnes de chiffres des faits (le metier passe par
  les mesures), les colonnes de tri (`mois`, `num_jour_semaine`), la mesure
  `Heures disponibles`, et `Abonne[offre]` — pour qu'un seul champ « Offre » reste visible
- **Categories de donnees** : Ville, Code postal, Latitude, Longitude
- **Tris** : `nom_mois` par `mois`, `nom_jour` par `num_jour_semaine`

**« Preparer les donnees pour l'IA » (Copilot) non realise** : exige une capacite payante
(F2+ ou P1+), impossible sur une capacite d'essai. Tout le travail de nommage et de
description reste utile : il sert autant aux collegues qu'a une IA.
