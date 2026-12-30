# 01 · Audit des données — décision GO / NO-GO

> **Objectif de la phase 1 :** vérifier, avant d'engager le projet, que les données existent, sont utilisables
> légalement, se chargent réellement, sont de qualité suffisante et se relient entre elles.

*Réalisé le 18 décembre 2026.* **Décision : ✅ GO**, périmètre **France entière, années 2023 à 2025**.

---

## 1. Sources

| Rôle | Source | Producteur | Licence | Historique | Mise à jour | Accès |
|---|---|---|---|---|---|---|
| Principale | [Résultats du contrôle sanitaire de l'eau distribuée commune par commune](https://www.data.gouv.fr/fr/datasets/5cf8d9ed8b4c4110294c841d) | Ministère chargé de la Santé (base SISE-Eaux, contrôles des ARS) | Licence Ouverte 2.0 (Etalab) | Prélèvements validés depuis le 01/01/2016 | Mensuelle (m+1) pour l'année en cours | Un ZIP par année (national ou par département) |
| Alternative | [API Hub'Eau — Qualité de l'eau potable](https://hubeau.eaufrance.fr/page/api-qualite-eau-potable) | OFB / BRGM (mêmes données) | — | — | Mensuelle | API, 20 000 enregistrements max par requête |
| Complémentaire | [Populations de référence 2023, fichier d'ensemble](https://www.insee.fr/fr/statistiques/8680726) | INSEE | — | Populations 2023, géographie au 1er janvier 2025 | Annuelle | ZIP de fichiers CSV |

**Règles officielles utilisées pour lire la conformité** ([sante.fr](https://www.sante.fr/node/6852501), arrêté du 11 janvier 2007 modifié) :
- **limites de qualité** : paramètres à risque sanitaire (microbiologie, une trentaine de substances : nitrates, métaux, pesticides…) ;
- **références de qualité** : une vingtaine d'indicateurs du bon fonctionnement des installations, sans effet direct sur la santé aux teneurs habituelles.

---

## 2. Structure des fichiers

| Fichier | Contenu | Grain (une ligne =) | Clé |
|---|---|---|---|
| `DIS_PLV_<année>_<dept>.txt` | Prélèvements et conclusions de conformité | un prélèvement × un réseau (corrigé le 30/12/2026, voir le journal technique) | `referenceprel` (+ `cdreseau`, `inseecommuneprinc`) |
| `DIS_RESULT_<année>_<dept>.txt` | Résultats d'analyse | un paramètre analysé dans un prélèvement | `referenceprel` + `cdparametresiseeaux` |
| `DIS_COM_UDI_<année>.txt` (national) | Lien réseau de distribution ↔ commune | une commune (ou un quartier) × un réseau | `inseecommune` + `quartier` + `cdreseau` |
| INSEE `donnees_communes.csv` | Population municipale | une commune | `COM` (code à 5 caractères) |

**Format technique :** CSV séparé par des virgules, champs entre guillemets, encodage UTF-8.
Les codes commencent par des zéros (`001`, `031000006`) : ils sont lus comme du texte pour ne pas les perdre.

---

## 3. Volume (année 2025, version par département)

- 203 fichiers, **1,97 Go décompressés** (277 Mo compressés).
- Haute-Garonne (031) : 5 243 lignes de prélèvements, **3 586 prélèvements distincts**, **123 346 résultats d'analyse** (34,4 par prélèvement).
- Fichier national réseau ↔ commune : 49 798 lignes, 34 809 communes, 23 136 réseaux.

---

## 4. Contrôles réalisés

Scripts : [`src/01_audit_echantillon.py`](../src/01_audit_echantillon.py) et [`src/02_test_jointures.py`](../src/02_test_jointures.py).
Échantillon : département 031 (Haute-Garonne), année 2025.

| Contrôle | Résultat | Statut |
|---|---|---|
| Lignes entièrement en double (PLV, RESULT) | 0 et 0 | ✅ |
| Doublons sur la clé du fichier réseau ↔ commune | 0 | ✅ |
| Prélèvements sans aucun résultat | 0 sur 3 586 | ✅ |
| Résultats sans prélèvement | 0 | ✅ |
| Réseaux des prélèvements absents du fichier réseau ↔ commune | 0 sur 175 | ✅ |
| Communes du fichier eau introuvables à l'INSEE | 32 sur 34 809 (0,09 %) | ⚠️ corrigeable |
| Population couverte par la jointure INSEE | 94,7 % avant correction | ⚠️ corrigeable |
| Période couverte | du 02/01/2025 au 31/12/2025 | ✅ |

### Valeurs manquantes : structurelles, pas des erreurs

| Colonne | Manquants | Explication | Traitement |
|---|---|---|---|
| `cdreseauamont`, `nomreseauamont`, `pourcentdebit` | 56,7 % | Renseignés seulement si le prélèvement est fait en amont du réseau | Conservés |
| `limitequal` | 57,6 % | Tous les paramètres n'ont pas de limite de qualité | Conservé |
| `refqual` | 72,9 % | Tous les paramètres n'ont pas de référence de qualité | Conservé |
| `cdparametre` | 2,9 % | Code alternatif incomplet | Utiliser `cdparametresiseeaux` (0,1 %) |
| `libwebparametre` | 100 % | Colonne vide | Supprimée |

### Premiers résultats de conformité (031, 2025, sur 3 586 prélèvements)

| Type de contrôle | Non conformes | Taux |
|---|---|---|
| Limites bactériologiques | 18 | 0,50 % |
| Limites chimiques | 8 | 0,22 % |
| Références bactériologiques | 111 | 3,10 % |
| Références chimiques | 637 | 17,76 % |
| Code « S » (bactériologie) | 36 | 1,00 % — « sans objet » : paramètre non mesuré (documentation officielle, lue en phase 4) |

**Lecture :** au maximum 0,73 % des prélèvements dépassent une limite sanitaire, soit au moins 99,3 % de conformité sanitaire.
Les 17,8 % concernent des **références** : des indicateurs de fonctionnement des installations, à analyser en phase 5
(quels paramètres, quels réseaux), sans les confondre avec un risque sanitaire.

---

## 5. Points d'attention pour la suite

| # | Point | Impact | Traitement prévu |
|---|---|---|---|
| 1 | Un prélèvement apparaît sur plusieurs lignes (une par réseau alimenté ; « par commune » dans la première version, corrigé en phase 4) | Double comptage si on compte les lignes | Compter les `referenceprel` distincts |
| 2 | 19 % des communes sont alimentées par plusieurs réseaux | Double comptage de population | Règle de calcul « au niveau commune » à définir en phase 2 |
| 3 | Paris, Lyon et Marseille découpées en arrondissements à l'INSEE | ~5 % de population non rattachée | Agrégation des arrondissements en phase 4 |
| 4 | Communes nouvelles (fusions) avec des codes différents | 29 communes non rattachées | Mesuré en phase 4 : 105 communes sur 34 895 (0,3 %) restent absentes, sous le seuil de 1 % ; listées en quarantaine |
| 5 | Signification du code « S » | Interprétation | Résolu en phase 4 : « sans objet », exclu des taux |
| 6 | Nombres et heures stockés en texte (`"55 %"`, `"12h01"`) | Calculs impossibles en l'état | Conversion en phase 4 |

---

## 6. Contrainte d'infrastructure : le BigQuery Sandbox

D'après la [documentation officielle](https://docs.cloud.google.com/bigquery/docs/sandbox), le stockage du Sandbox est
**limité à 10 GiB à vie** (le quota n'est pas rendu quand on supprime des données) et les tables **expirent après 60 jours**.
Une année brute pèse environ 2 Go : charger les données brutes dans BigQuery n'est donc pas viable.

**Architecture retenue :**
1. **Python en local** : téléchargement, nettoyage, filtrage des paramètres réglementés, stockage en Parquet ;
2. **BigQuery** : uniquement les tables finales du modèle en étoile, avec un budget de stockage suivi à chaque chargement ;
3. **Power BI** : restitution.

---

## 7. Décision

**✅ GO.** Toutes les conditions sont remplies : source officielle sous licence ouverte, historique suffisant,
chargement réel réussi, intégrité des clés vérifiée, source complémentaire rattachable à 99,9 %.

**Périmètre retenu :** France entière, années **2023, 2024 et 2025**.
Ce périmètre permet les comparaisons entre territoires et une première tendance, tout en tenant dans le temps du MVP.
Il pourra être élargi, puisque le pipeline sera relançable.
