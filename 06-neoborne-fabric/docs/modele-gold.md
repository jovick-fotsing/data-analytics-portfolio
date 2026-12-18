# Modele dimensionnel — couche gold NeoBorne

> Plan de la couche gold, etabli au chapitre 5.1 (15/12/2026).
> Assez precis pour etre code au 5.2 sans poser de question.
> **Chiffres : les miens** (382 312 sessions), pas ceux du cours (402 996) — la
> livraison de janvier 2026 du chapitre 2.6 n'a pas ete chargee.

## Le principe

**silver = fidele aux sources. gold = fidele aux questions du metier.**
On ne recopie pas silver en gold, on le reorganise.

Deux faits qui partagent deux dimensions : c'est une **constellation**, deux etoiles
collees par la date et le point de charge.

```mermaid
erDiagram
    dim_date ||--o{ fait_sessions : "date_key"
    dim_date ||--o{ fait_maintenance : "date_key"
    dim_point_de_charge ||--o{ fait_sessions : "point_key"
    dim_point_de_charge ||--o{ fait_maintenance : "point_key"
    dim_abonne ||--o{ fait_sessions : "abonne_key"
    dim_offre ||--o{ fait_sessions : "offre_key"
    dim_panne ||--o{ fait_maintenance : "panne_key"

    fait_sessions {
        int date_key FK
        int point_key FK
        int abonne_key FK
        int offre_key FK
        double energie_kwh "mesure"
        double montant_ttc_eur "mesure"
        double duree_min "mesure"
        string session_id "degenere"
        string mode_paiement "degenere"
        string statut "degenere"
        string code_fin "degenere"
        string periode_tarifaire "degenere HP/HC"
    }
    fait_maintenance {
        int date_key FK
        int point_key FK
        int panne_key FK
        double cout_eur "mesure"
        double duree_h "mesure"
        int nb_pieces "mesure"
        string intervention_id "degenere"
        string type_intervention "degenere"
        string prestataire "degenere"
        boolean est_cloturee "degenere"
    }
    dim_date {
        int date_key PK "20250615"
        date jour
        int annee
        int mois
        string nom_mois
        int trimestre
        boolean est_ferie
        boolean est_ouvre
    }
    dim_point_de_charge {
        int point_key PK
        string point_id "cle metier"
        string type_connecteur
        string type_courant
        double puissance_kw
        string classe_puissance
        string constructeur
        string modele
        date date_mise_en_service
        string station_id
        string nom_station
        string type_site
        string ville
        string code_postal
        string departement
    }
    dim_abonne {
        int abonne_key PK
        string id_abonne "cle metier"
        string id_client "dedoublonne 4.4"
        string nom_complet
        string type_client
        string ville
        string vehicule_marque
        string offre_periode "SCD2"
        date date_debut "SCD2"
        date date_fin "SCD2"
        boolean est_courante "SCD2"
    }
    dim_offre {
        int offre_key PK
        string code_offre "cle metier"
        string libelle
        double abonnement_mensuel_ttc_eur
        double remise_kwh_pct
        double frais_session_ttc_eur
    }
    dim_panne {
        int panne_key PK
        string code_panne "cle metier"
        string libelle_panne
        string famille "definie avec le metier"
    }
```

## La matrice en bus

| | dim_date | dim_point_de_charge | dim_abonne | dim_offre | dim_panne |
|---|---|---|---|---|---|
| **fait_sessions** | X | X | X | X | |
| **fait_maintenance** | X | X | | | X |

Les deux colonnes a deux croix sont les **dimensions partagees**. C'est grace a elles
qu'un seul filtre « station de Caen, mars 2025 » s'applique en meme temps aux sessions
et aux pannes — et qu'on pourra calculer un taux de disponibilite.

---

## Les 7 fiches

### 1. fait_sessions

| | |
|---|---|
| **Type** | Fait |
| **Grain** | Une ligne = **une session de charge validee par les controles qualite** |
| **Source** | `silver_sessions` (4.3) + `silver_abonnes_offres` (4.4) pour la version de l'abonne |
| **Cles** | `date_key`, `point_key`, `abonne_key`, `offre_key` |
| **Mesures** | `energie_kwh`, `montant_ttc_eur`, `duree_min` |
| **Degeneres** | `session_id`, `mode_paiement`, `statut`, `code_fin`, `periode_tarifaire` |
| **Lignes att.** | **382 312** |
| **Regles** | `abonne_key = -1` si paiement carte bancaire ; `-2` si badge non reconnu (519 sessions). `offre_key` lue dans la version de l'abonne **valable a la date de la session**, `SANS_ABONNEMENT` pour les CB. **Aucune cle vide.** |
| **Questions** | CA par type de site et par mois ; kWh par offre ; duree moyenne par constructeur |

### 2. fait_maintenance

| | |
|---|---|
| **Type** | Fait |
| **Grain** | Une ligne = **une intervention de maintenance**, preventive ou corrective |
| **Source** | `silver_maintenance` (4.5) + `silver_maintenance_pieces` pour `nb_pieces` |
| **Cles** | `date_key` (ouverture), `point_key`, `panne_key` |
| **Mesures** | `cout_eur`, `duree_h`, `nb_pieces` |
| **Degeneres** | `intervention_id`, `type_intervention`, `prestataire`, `est_cloturee` |
| **Lignes att.** | **6 729** |
| **Regles** | `duree_h` vide pour les **60 interventions non cloturees** — elles restent dans le fait. `panne_key` pointe vers la ligne `PREV` pour les 3 697 preventives. `nb_pieces` est un **comptage agrege**, jamais une jointure. |
| **Questions** | Cout de maintenance par constructeur ; pannes de paiement les jours feries |

> **Le piege du grain : les pieces detachees.** `silver_maintenance_pieces` compte
> 2 105 lignes, une par piece utilisee. Les joindre a `fait_maintenance` ferait
> apparaitre une intervention a 3 pieces **trois fois**, et compterait son cout
> trois fois. Elles ont leur propre grain : si on en a besoin un jour, ce sera un
> **troisieme fait**, pas des colonnes en plus. Ici on n'en garde que le comptage.

### 3. dim_date

| | |
|---|---|
| **Type** | Dimension (partagee) |
| **Grain** | Une ligne = un jour |
| **Source** | `ref_calendrier` (2.5) |
| **Cle subst.** | `date_key` entier lisible : **20250615** pour le 15 juin 2025 |
| **Cle metier** | `jour` (date) |
| **Colonnes** | `annee`, `mois`, `nom_mois`, `trimestre`, `semaine`, `jour_semaine`, `est_ferie`, `est_ouvre` |
| **Lignes att.** | **1 096** (2024-01-01 → 2026-12-31) |
| **Regles** | **Couvre tous les jours, sans trou**, meme ceux sans aucune session — sinon les courbes Power BI sautent des jours sans prevenir |

### 4. dim_point_de_charge

| | |
|---|---|
| **Type** | Dimension (partagee) |
| **Grain** | Une ligne = un point de charge |
| **Source** | `silver_points` (4.2) **aplati** avec `bronze_stations` (2.4) |
| **Cle subst.** | `point_key` (entier, `-1` = Inconnu) |
| **Cle metier** | `point_id` |
| **Colonnes** | `type_connecteur`, `type_courant`, `puissance_kw`, `classe_puissance`, `constructeur`, `modele`, `date_mise_en_service`, `station_id`, `nom_station`, `type_site`, `ville`, `code_postal`, `departement` |
| **Lignes att.** | **1 045 + 1** ligne Inconnu |
| **Regles** | **Aplatie, pas en flocon** : les infos de la station sont recopiees sur chaque point. « Lille » repete sur chaque borne de Lille ne coute rien sur 1 045 lignes, et fait gagner une jointure a chaque rapport. |
| **Questions** | CA par ville / type de site ; cout de maintenance par constructeur |

### 5. dim_abonne

| | |
|---|---|
| **Type** | Dimension (SCD type 2) |
| **Grain** | Une ligne = **un abonne sur une periode d'offre** |
| **Source** | `silver_abonnes` + `silver_abonnes_offres` (4.4) |
| **Cle subst.** | `abonne_key` (entier, `-1` = carte bancaire, `-2` = badge inconnu) |
| **Cle metier** | `id_abonne` (**non unique** — c'est tout l'interet de la cle de substitution) |
| **Colonnes** | `id_client` (dedoublonne), `nom_complet`, `type_client`, `ville`, `vehicule_marque`, `offre_periode`, `date_debut`, `date_fin`, `est_courante` |
| **Lignes att.** | **13 828 + 2** lignes speciales |
| **Regles** | Pour compter les clients, utiliser `id_client` (**12 000**), pas `id_abonne` (12 085 comptes) |
| **Questions** | CA par offre **juste dans le temps** ; combien de clients differents ont charge en janvier |

### 6. dim_offre

| | |
|---|---|
| **Type** | Dimension |
| **Grain** | Une ligne = une offre commerciale |
| **Source** | `bronze_offres` (2.2) |
| **Cle subst.** | `offre_key` (entier, `-1` = Inconnu) |
| **Cle metier** | `code_offre` |
| **Colonnes** | `libelle`, `abonnement_mensuel_ttc_eur`, `remise_kwh_pct`, `frais_session_ttc_eur` |
| **Lignes att.** | **4 + 1** : ESSENTIEL, PLUS, PRO_FLOTTE, SANS_ABONNEMENT |
| **Regles** | `SANS_ABONNEMENT` = paiement par carte bancaire |

### 7. dim_panne

| | |
|---|---|
| **Type** | Dimension |
| **Grain** | Une ligne = un code de panne |
| **Source** | Les codes de `silver_maintenance` + **la colonne `famille`, definie par moi avec le metier** |
| **Cle subst.** | `panne_key` (entier, `-1` = Inconnu) |
| **Cle metier** | `code_panne` |
| **Colonnes** | `libelle_panne`, `famille` |
| **Lignes att.** | **7 codes + PREV + 1** Inconnu |
| **Regles** | La ligne `PREV` « Entretien preventif » evite 3 697 interventions a cle vide |

> `famille` (communication, electrique, paiement, materiel…) **n'existe dans aucune
> source**. C'est exactement le genre de valeur ajoutee qu'on attend d'une couche gold :
> une classification metier qui n'etait nulle part, et qui rend le rapport lisible.

#### Contenu reel de dim_panne (mesure du 15/12/2026)

| panne_key | code_panne | libelle_panne | famille | Interventions |
|---|---|---|---|---|
| 1 | `E101` | Defaut de communication avec le superviseur | **Communication** | 746 |
| 2 | `E204` | Surchauffe du cable de charge | **Electrique** | 434 |
| 3 | `E310` | Defaut du terminal de paiement | **Paiement** | 517 |
| 4 | `E412` | Ecran tactile hors service | **Materiel** | 338 |
| 5 | `E550` | Defaut d'isolement electrique | **Electrique** | 284 |
| 6 | `E601` | Degradation / vandalisme | **Vandalisme** | 227 |
| 7 | `E720` | Connecteur endommage | **Materiel** | 486 |
| 8 | `PREV` | Entretien preventif | **Preventif** | 3 697 |
| -1 | `INCONNU` | Inconnu | Inconnu | 0 |

Total : **6 729**, soit exactement le grain de `fait_maintenance`.

Regroupement par famille, qui est ce que la direction lira :

| Famille | Interventions | Part des correctives |
|---|---|---|
| Materiel | 824 | 27,2 % |
| Communication | 746 | 24,6 % |
| Electrique | 718 | 23,7 % |
| Paiement | 517 | 17,1 % |
| Vandalisme | 227 | 7,5 % |
| **Total correctif** | **3 032** | 100 % |
| Preventif | 3 697 | — |

**La ligne `PREV` est la raison d'etre du membre « inconnu ».** En bronze, les 3 697
interventions preventives ont `panne_code = NULL` : elles n'ont pas de panne, puisque
rien n'est casse. Sans ligne `PREV`, elles arriveraient dans Power BI sous un
« (Vide) » que personne ne sait lire — et plus de la moitie du fait serait illisible.

---

## Trois decisions a justifier en entretien

### Pourquoi deux cles par dimension ?

| | Cle metier | Cle de substitution |
|---|---|---|
| Exemple | `point_id = 'ST-0118-P04'` | `point_key = 412` |
| Sens | Vient de la source | Aucun : un entier |

Trois raisons :

1. **L'historique.** `AB-000027` a deux lignes dans `dim_abonne` (Essentiel puis Plus).
   La cle metier n'est plus unique, la cle de substitution oui.
2. **Les cas speciaux.** On peut creer des lignes qui n'existent dans aucune source.
3. **L'independance.** Si le logiciel de supervision renomme ses identifiants demain,
   le modele ne bouge pas.

### Jamais de cle vide dans un fait

Les sessions par carte bancaire n'ont pas d'abonne. Les 519 sessions « badge inconnu »
non plus. Laisser `abonne_key` vide, c'est un « (Vide) » dans Power BI que personne ne
sait lire. A la place :

```
abonne_key = -1   id_abonne = 'SANS_ABONNEMENT'   libelle = 'Paiement carte bancaire'
abonne_key = -2   id_abonne = 'BADGE_INCONNU'     libelle = 'Badge non reconnu'
```

Meme principe dans chaque dimension : une ligne `-1 / Inconnu`, au cas ou.

### On ne stocke jamais un ratio dans un fait

| Type | Exemple | Peut-on sommer ? |
|---|---|---|
| Additive | `energie_kwh`, `montant_ttc_eur` | Oui, dans tous les sens |
| Semi-additive | Nombre de points en panne a une date | Pas sur le temps : 37 lundi + 37 mardi ≠ 74 |
| Non additive | Prix moyen au kWh | Jamais : 0,52 + 0,48 ne veut rien dire |

On stocke le **numerateur et le denominateur** (montant et kWh), et la mesure DAX divise
au moment de l'affichage. Sinon le prix moyen par mois est faux des qu'on l'agrege.

---

## Les 5 questions qui valident le modele

| Question du metier | Tables | OK ? |
|---|---|---|
| CA par type de site et par mois | `fait_sessions` + `dim_point_de_charge` + `dim_date` | Oui |
| kWh vendus aux clients Pro Flotte en 2025 | `fait_sessions` + `dim_offre` + `dim_date` | Oui |
| Cout de maintenance par constructeur | `fait_maintenance` + `dim_point_de_charge` | Oui |
| Pannes de paiement les jours feries | `fait_maintenance` + `dim_panne` + `dim_date` | Oui |
| Combien de clients differents en janvier | `fait_sessions` + `dim_abonne` (`id_client`) | Oui |

**Aucune ne passe par une table silver.** Si une question l'exigeait, il manquerait une
colonne dans une dimension.

---

## Conventions de nommage

- `fait_` pour les faits, `dim_` pour les dimensions
- `_key` pour les cles de substitution, `_id` pour les cles metier
- Noms **en francais, minuscules, avec des `_`** : ce sont eux que le metier et Copilot liront
- **L'unite dans le nom des mesures** : `energie_kwh`, `montant_ttc_eur`, `duree_min`

---

## Verification du grain sur les vraies donnees

> Un grain se **verifie**, il ne se suppose pas.

| Requete | Attendu |
|---|---|
| `COUNT(*)` vs `COUNT(DISTINCT session_id)` sur `silver_sessions` | 382 312 / 382 312 |
| `COUNT(*)` vs `COUNT(DISTINCT intervention_id)` sur `silver_maintenance` | 6 729 / 6 729 |
| Sessions sans point de charge | **0** — les bornes inconnues sont en quarantaine |
| Codes de panne distincts | **7 codes + une ligne NULL** (3 697 preventives) |

### Attention : deux dialectes SQL dans Fabric

`LEFT ANTI JOIN` est du **Spark SQL** : il fonctionne dans une cellule `%%sql` d'un
notebook, **pas** dans le point de terminaison SQL du Lakehouse, qui parle **T-SQL**
et repond `'ANTI' is not a recognized join option`.

La version portable, qui marche dans les deux :

```sql
SELECT COUNT(*) AS sessions_sans_point
FROM LH_Silver.dbo.silver_sessions s
WHERE NOT EXISTS (SELECT 1 FROM LH_Silver.dbo.silver_points p
                  WHERE p.point_id = s.point_id);
```

Le point de terminaison SQL n'est pas « du SQL Fabric » : c'est un moteur T-SQL pose
sur les memes fichiers Delta. Memes donnees, dialecte different. A savoir avant le
module 5, ou le Warehouse est **entierement** en T-SQL.
