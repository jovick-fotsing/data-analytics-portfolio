# Mesures DAX du tableau de bord

> Toutes les mesures sont rangées dans la table `_Mesures`. Les définitions suivent le dictionnaire des KPI (`docs/fonctionnel/03-dictionnaire-kpi.md`).
> Règles : on compte des **prélèvements distincts** (un prélèvement partagé par plusieurs réseaux apparaît sur plusieurs lignes de `fait_prelevement`) ; un taux se calcule toujours **somme puis division**, jamais par moyenne de taux.

## 1. Mesures de base (K1 à K5)

```dax
Prélèvements contrôlés (K1) =
DISTINCTCOUNT ( fait_prelevement[reference_prel] )
```

```dax
Prélèvements mesurés sanitaire =
CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[mesure_sanitaire] = TRUE () )
```

```dax
Prélèvements non conformes sanitaire =
CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[nc_sanitaire] = TRUE () )
```

```dax
Taux NC sanitaire (K4) =
DIVIDE ( [Prélèvements non conformes sanitaire], [Prélèvements mesurés sanitaire] )
```

```dax
Taux NC bactério (K2) =
DIVIDE (
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[nc_bacterio_limite] = TRUE () ),
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[mesure_bacterio] = TRUE () )
)
```

```dax
Taux NC chimique (K3) =
DIVIDE (
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[nc_chimique_limite] = TRUE () ),
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[mesure_chimique] = TRUE () )
)
```

```dax
Taux NC fonctionnement (K5) =
DIVIDE (
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[nc_fonctionnement] = TRUE () ),
    CALCULATE ( [Prélèvements contrôlés (K1)], fait_prelevement[mesure_fonctionnement] = TRUE () )
)
```

## 2. Comparaisons (France, portefeuille, K11)

Le taux France ignore le filtre Région mais garde le filtre Année (règle de la maquette, test R10).

```dax
Taux NC sanitaire France =
CALCULATE ( [Taux NC sanitaire (K4)], REMOVEFILTERS ( dim_region ), REMOVEFILTERS ( dim_reseau ) )
```

```dax
Taux NC sanitaire portefeuille =
CALCULATE (
    [Taux NC sanitaire (K4)],
    REMOVEFILTERS ( dim_region ), REMOVEFILTERS ( dim_reseau ),
    dim_reseau[dans_portefeuille] = TRUE ()
)
```

```dax
Taux NC sanitaire reste de la France =
CALCULATE (
    [Taux NC sanitaire (K4)],
    REMOVEFILTERS ( dim_region ), REMOVEFILTERS ( dim_reseau ),
    dim_reseau[dans_portefeuille] <> TRUE ()
)
```

```dax
Écart portefeuille / reste (K11) =
DIVIDE (
    [Taux NC sanitaire portefeuille] - [Taux NC sanitaire reste de la France],
    [Taux NC sanitaire reste de la France]
)
```

## 3. Contrôle « par deux chemins »

Valeurs attendues, calculées en SQL dans BigQuery (`src/08_creer_vues.py`) :

| Année | K1 | K4 France | K2 | K3 | K5 | Portefeuille | Reste | K11 |
|---|---|---|---|---|---|---|---|---|
| 2023 | 292 739 | 5,77 % | 1,95 % | 4,02 % | 20,71 % | 4,53 % | 6,51 % | −30,4 % |
| 2024 | 291 616 | 6,00 % | 1,89 % | 4,32 % | 20,66 % | 4,38 % | 6,97 % | −37,1 % |
| 2025 | 295 119 | 4,80 % | 1,74 % | 3,26 % | 20,70 % | 3,40 % | 5,63 % | −39,6 % |

## 4. Mesures de la page 1 « Vue d'ensemble » (K7, K8, K13, familles)

K7 compte chaque commune **une seule fois**, même si plusieurs de ses réseaux ont eu un dépassement (règle du dictionnaire).

```dax
Habitants exposés (K7) =
VAR ReseauxEnDepassement =
    CALCULATETABLE ( VALUES ( fait_prelevement[cd_reseau] ), fait_prelevement[nc_sanitaire] = TRUE () )
VAR CommunesConcernees =
    CALCULATETABLE (
        VALUES ( pont_reseau_commune[code_insee] ),
        TREATAS ( ReseauxEnDepassement, pont_reseau_commune[cd_reseau] )
    )
RETURN
    CALCULATE ( SUM ( dim_commune[population] ), TREATAS ( CommunesConcernees, dim_commune[code_insee] ) )
```

```dax
Population du périmètre =
VAR CommunesDesservies = VALUES ( pont_reseau_commune[code_insee] )
RETURN
    CALCULATE ( SUM ( dim_commune[population] ), TREATAS ( CommunesDesservies, dim_commune[code_insee] ) )
```

```dax
Part de la population exposée (K8) =
DIVIDE ( [Habitants exposés (K7)], [Population du périmètre] )
```

K13 porte toujours sur les 36 mois (2023-2025) : la vue n'est pas reliée aux dates, le filtre Année ne la change pas.

```dax
Réseaux en alerte sanitaire (K13) =
CALCULATE ( COUNTROWS ( v_indicateurs_reseau ), v_indicateurs_reseau[alerte_sanitaire] = TRUE () )
```

```dax
Prélèvements avec dépassement de limite =
DISTINCTCOUNT ( fait_depassement[reference_prel] )
```

Textes dynamiques pour les cartes :

```dax
Texte France =
"France : " & FORMAT ( [Taux NC sanitaire France], "0.00 %" )
```

```dax
Phrase clé =
"Sur 2023-2025, " & FORMAT ( [Réseaux en alerte sanitaire (K13)], "#,##0" )
    & " réseaux ont dépassé une limite sanitaire pendant au moins 3 mois : voir la page Alertes."
```

```dax
Texte K8 =
"soit " & FORMAT ( [Part de la population exposée (K8)], "0.0 %" ) & " des habitants du périmètre"
```
