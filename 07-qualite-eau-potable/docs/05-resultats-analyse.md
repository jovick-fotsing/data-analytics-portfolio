# Résultats de l'analyse

> Projet fictif AquaNova (scénario pédagogique), données publiques réelles : contrôle sanitaire de l'eau distribuée, France, 2023-2025.
> Chaque hypothèse a été écrite **avant** de regarder les données (`docs/fonctionnel/02-questions-analytiques.md`), avec son seuil de confirmation.
> Format : hypothèse → méthode → résultat chiffré → piège évité → conclusion et recommandation.

---

## Synthèse

Cinq hypothèses, écrites avant de regarder les données. Trois sont confirmées, deux sont rejetées, et l'une des deux rejetées a débouché sur un nouvel indicateur d'alerte.

| # | Hypothèse | Verdict | Chiffre clé | Ce que j'en fais |
|---|---|---|---|---|
| H1 | Les petits réseaux sont plus souvent non conformes en bactériologie | ✅ Confirmée | 5,21 % sous 500 hab. contre 0,17 % au-dessus de 10 000 hab. (≈ 30 fois) | La taille du réseau devient le premier critère de ciblage |
| H2 | Bactéries et pesticides font l'essentiel des dépassements | ✅ Confirmée | 80,5 % des prélèvements non conformes ; premier paramètre : un métabolite du chloridazone | Deux familles à suivre en priorité, avec deux leviers différents (entretien du réseau, protection de la ressource) |
| H3 | Le portefeuille AquaNova est proche du reste de la France | ❌ Rejetée | À taille de réseau égale, 47 % de mieux (3,43 % contre 6,42 %) | Présenter des taux standardisés ; concentrer l'effort sur les petits réseaux du portefeuille |
| H4 | L'été est plus à risque que l'hiver en bactériologie | ✅ Confirmée | 2,69 % contre 0,92 % (2,93 fois), pic en septembre-octobre | Renforcer contrôles et entretien des petits réseaux de juin à octobre |
| H5 | Les dépassements de références annoncent les dépassements de limites | ❌ Rejetée telle que formulée | Tous paramètres : 1,27. Bactériologie, réseaux sans dépassement de limite : 2,2 fois plus de risque l'année suivante après un dépassement de référence | Alerte bactériologique à 3 niveaux à proposer au backlog |

**Trois recommandations pour le comité de direction (scénario AquaNova)**

1. **Cibler les petits réseaux** : ils représentent 54 % des réseaux mais seulement 3,2 % de la population, et concentrent les non-conformités bactériologiques.
2. **Concentrer l'effort de juin à octobre** : jusqu'à environ 4 000 prélèvements non conformes en moins sur 3 ans en France si les petits réseaux restaient au niveau de l'hiver (plafond théorique).
3. **Mettre en place une alerte à 3 niveaux** (dépassement de limite bactériologique, dépassement de référence seul, rien), recalculée chaque année : le niveau 2 repère environ 3 900 réseaux que les dépassements de limites ne signalaient pas encore.

**Le piège qui est revenu partout : le mélange.** Dans H3, H4 et H5, un chiffre global pouvait venir de la composition des groupes (plus de petits réseaux d'un côté) plutôt que de l'effet étudié. Je l'ai contrôlé à chaque fois en refaisant le calcul par classe de taille.

---

## H1 — Les petits réseaux sont plus souvent non conformes en bactériologie

**Hypothèse (phase 2)** : les réseaux de moins de 500 habitants ont un taux de non-conformité bactériologique au moins **2 fois** supérieur à celui des réseaux de plus de 10 000 habitants.

**Méthode**

- Classes de taille selon la population desservie (`dim_reseau`) : moins de 500, de 500 à 10 000, plus de 10 000 habitants.
- Taux = prélèvements non conformes en bactériologie ÷ prélèvements où la bactériologie a été mesurée (code S « sans objet » exclu), 2023-2025.
- Un prélèvement partagé par plusieurs réseaux d'une même classe compte une fois.
- Marge d'erreur à 95 % : 1,96 × √(taux × (1 − taux) ÷ nombre de prélèvements).
- Requêtes : [`analyses/h1_taille_reseau.sql`](../analyses/h1_taille_reseau.sql), [`analyses/h1b_population_classes.sql`](../analyses/h1b_population_classes.sql).

**Résultat**

| Taille du réseau | Réseaux | Prélèvements (bactériologie) | Non conformes | Taux | Marge d'erreur | Part de la population |
|---|---|---|---|---|---|---|
| Moins de 500 hab. | 12 914 | 233 678 | 12 166 | **5,21 %** | ± 0,09 pt | **3,2 %** |
| De 500 à 10 000 hab. | 9 605 | 401 270 | 2 590 | 0,65 % | ± 0,02 pt | 33,8 % |
| Plus de 10 000 hab. | 1 216 | 256 779 | 427 | **0,17 %** | ± 0,02 pt | 63,1 % |

- Rapport petits ÷ grands : 5,21 ÷ 0,17 ≈ **30**. Seuil fixé : 2. **H1 est confirmée.**
- Le taux baisse à chaque palier de taille : l'effet est régulier.
- Les fourchettes à 95 % (5,12 à 5,30 % contre 0,15 à 0,19 %) sont très éloignées : la différence n'est pas due au hasard.
- Les petits réseaux sont **54 % des réseaux** mais ne desservent que **3,2 % de la population** (2,2 millions d'habitants). 5 158 d'entre eux (39,9 %) ont connu au moins une non-conformité bactériologique en 3 ans ; ils desservent environ 735 000 habitants.

![Résultat de la requête H1](images/phase5-h1-requete.png)

**Pièges évités**

1. **Corrélation n'est pas causalité.** La taille est un **marqueur**, pas une cause démontrée. Explications possibles, que ces données ne permettent pas de prouver : ressource en eau plus exposée (sources, captages peu profonds), désinfection absente ou peu surveillée, moyens techniques limités des petites collectivités. Fusionner des réseaux n'améliore pas l'eau par lui-même ; seule une amélioration du traitement et de la surveillance le fait.
2. **La moyenne qui cache.** Fusionner un petit réseau à problème avec un grand réseau sain ferait baisser le taux moyen sans changer l'eau bue par les habitants du petit réseau.
3. **Nombre de réseaux ≠ nombre d'habitants.** Les petits réseaux sont majoritaires en nombre mais très minoritaires en population : le risque y est élevé pour peu de personnes à la fois.
4. **« Au moins une non-conformité » dépend du nombre de contrôles.** Un grand réseau, contrôlé des centaines de fois, a mécaniquement plus de chances d'en avoir au moins une. La colonne « population concernée » ne se compare donc pas d'une classe à l'autre ; seul le **taux** le permet.

**Conclusion et recommandation**

- **Constat** : le risque bactériologique est concentré sur les petits réseaux ruraux (taux 30 fois supérieur à celui des grands réseaux).
- **Recommandation** : intégrer à la liste d'alerte sanitaire les petits réseaux ayant des non-conformités bactériologiques répétées, et y prioriser un **diagnostic de la désinfection et de la surveillance** plutôt que des travaux lourds.
- **Impact estimé (ordre de grandeur, France)** : si le taux des petits réseaux revenait au niveau des réseaux moyens (0,65 %), on passerait d'environ 12 200 à environ 1 500 prélèvements non conformes sur 3 ans, soit **−88 %** de non-conformités bactériologiques dans cette classe.

**Limite connue** : la population par classe totalise 69,3 millions d'habitants, contre 68,0 millions dans le contrôle R06. La population d'un réseau est prise sur sa dernière année connue : un réseau qui a disparu en cours de période et ses successeurs comptent tous deux les mêmes communes (écart d'environ 1,9 %, sans effet sur les taux).

---

## H2 — Les bactéries et les pesticides font l'essentiel des dépassements

**Hypothèse (phase 2)** : la microbiologie (bactéries) et les pesticides représentent **au moins 50 %** des dépassements de limites de qualité.

**Méthode**

- Dépassements recalculés à partir des valeurs mesurées et des limites (`fait_depassement`), 2023-2025, France entière ; un prélèvement rattaché à plusieurs réseaux compte une fois.
- Deux unités de compte, car un prélèvement peut dépasser sur plusieurs paramètres à la fois : les **analyses** en dépassement et les **prélèvements** concernés.
- Familles de paramètres : règles relues à la main (`dim_parametre`, version 2).
- Requêtes : [`analyses/h2_familles_depassements.sql`](../analyses/h2_familles_depassements.sql), [`analyses/h2b_top_parametres.sql`](../analyses/h2b_top_parametres.sql).

**Résultat**

| Famille | Analyses en dépassement | Part des analyses | Prélèvements concernés | Part des prélèvements |
|---|---|---|---|---|
| Pesticides | 46 711 | 59,7 % | 24 204 | 49,8 % |
| Microbiologie | 19 742 | 25,2 % | 14 973 | 30,8 % |
| Nitrates et nitrites | 5 468 | 7,0 % | 4 771 | 9,8 % |
| Autres familles (6) | 6 383 | 8,1 % | — | — |
| **Bactéries OU pesticides** | — | **84,9 %** | **39 093** | **80,5 %** |

- **H2 est confirmée** : 80,5 % des prélèvements ayant au moins un dépassement sont touchés par des bactéries ou des pesticides (seuil fixé : 50 %).
- La part d'une famille dépend de l'unité de compte : les pesticides pèsent 59,7 % des analyses mais 49,8 % des prélèvements, parce qu'un même prélèvement dépasse souvent sur plusieurs molécules à la fois (une substance et ses produits de dégradation, plus le paramètre « Total des pesticides analysés », lui-même compté comme une analyse).
- Les paramètres les plus fréquents en dépassement (prélèvements concernés, 2023-2025) :

| Rang | Paramètre | Famille | Prélèvements | Réseaux |
|---|---|---|---|---|
| 1 | Chloridazone desphényl | Pesticides (métabolite) | 13 997 | 1 655 |
| 2 | Escherichia coli | Microbiologie | 10 263 | 5 378 |
| 3 | Entérocoques | Microbiologie | 9 467 | 5 263 |
| 4 | Chlorothalonil R471811 | Pesticides (métabolite) | 8 754 | 3 091 |
| 5 | Total des pesticides analysés | Pesticides (somme) | 8 035 | 1 885 |
| 6 | Chloridazone méthyl desphényl | Pesticides (métabolite) | 7 944 | 942 |
| 7 | Nitrates | Nitrates et nitrites | 4 613 | 709 |

![Dépassements par famille](images/phase5-h2-familles.png)

**Pièges évités**

1. **L'unité de compte.** Compter les analyses gonfle les pesticides, dont les dépassements arrivent par paquets. Pour décider, l'unité retenue est le **prélèvement** : un événement = une eau non conforme ce jour-là.
2. **Le paramètre « Total ».** « Total des pesticides analysés » est une somme : il dépasse souvent en même temps que les molécules qui le composent. Le compter comme une analyse de plus double une partie des dépassements.
3. **« On ne trouve que ce qu'on cherche ».** Les métabolites de la chloridazone et du chlorothalonil ont été ajoutés récemment au contrôle sanitaire (en 2022 et 2023 selon les régions). Une partie de la hausse des dépassements de pesticides peut venir de cet élargissement de la surveillance, pas d'une dégradation de l'eau. À vérifier avant toute comparaison entre années.
4. **Une pollution du passé.** Les trois métabolites en tête viennent de deux substances qui ne sont plus autorisées (chloridazone depuis décembre 2018, chlorothalonil depuis mai 2020) : arrêter leur usage ne fera pas disparaître rapidement ces résidus des nappes.

**Conclusion et recommandation**

- **Constat** : 8 prélèvements à problème sur 10 relèvent de deux causes, aux remèdes différents : les bactéries (désinfection, voir H1) et les pesticides, dominés par des résidus de produits interdits.
- **Recommandation** : traiter séparément les deux listes. Bactéries : diagnostic de la désinfection des réseaux concernés. Pesticides : cibler les réseaux touchés par les métabolites de la chloridazone et du chlorothalonil et y étudier les solutions curatives (traitement, mélange avec une autre ressource, changement de captage), puisque la source ne peut plus être réduite.
- **Impact** : les 3 métabolites de 2 substances interdites figurent dans les 6 paramètres les plus fréquents ; la part exacte des prélèvements « pesticides » qu'ils expliquent reste à chiffrer.

**Sources** : ARS Normandie, [questions-réponses sur les métabolites de la chloridazone et du chlorothalonil](https://www.normandie.ars.sante.fr/system/files/2025-02/QR-m%C3%A9tabo-chloridazone-1124.pdf) ; Anses, [polluants émergents dans l'eau potable](https://www.sante.fr/node/6880523).

---

## H3 — Le portefeuille est proche du reste de la France

**Hypothèse (phase 2)** : le portefeuille d'AquaNova (réseaux desservant l'Occitanie, la Nouvelle-Aquitaine ou l'Auvergne-Rhône-Alpes) a un taux de non-conformité sanitaire proche de celui du reste de la France : **écart relatif inférieur à 20 %**.

**Méthode**

- Taux de non-conformité sanitaire (limites bactériologiques ou chimiques, dérogations comprises) par périmètre, 2023-2025.
- Comparaison brute, puis **standardisation directe** sur la taille des réseaux : chaque périmètre est recalculé avec la structure de tailles de la France entière, puisque H1 a montré que la taille du réseau change fortement le taux.
- Requête : [`analyses/h3_portefeuille_standardise.sql`](../analyses/h3_portefeuille_standardise.sql).

**Résultat**

| Taille du réseau | Portefeuille : taux | Portefeuille : part des prélèvements | Reste de la France : taux | Reste : part des prélèvements |
|---|---|---|---|---|
| Moins de 500 hab. | 6,89 % | 36,4 % | 11,43 % | 20,3 % |
| De 500 à 10 000 hab. | 2,82 % | 41,7 % | 6,41 % | 48,6 % |
| Plus de 10 000 hab. | 1,17 % | 21,9 % | 1,68 % | 31,0 % |
| **Taux brut** | **3,94 %** | | **5,96 %** | |
| **Taux standardisé** | **3,43 %** | | **6,42 %** | |

- Écart relatif brut : **−34 %** ; écart relatif à structure de taille égale : **−47 %**.
- Le portefeuille a un taux plus bas **dans chaque classe de taille**.
- Il compte pourtant proportionnellement **plus de petits réseaux** (36,4 % des prélèvements contre 20,3 %), la classe la plus à risque : sa structure tire son taux brut vers le haut et **masque une partie de son avantage**.
- **H3 est rejetée** : le portefeuille n'est pas « proche » du reste de la France, il fait nettement mieux.

![Comparaison standardisée](images/phase5-h3-standardise.png)

**Pièges évités**

1. **Comparer des mélanges différents.** Un taux brut mélange « effet du territoire » et « effet de la taille des réseaux ». La standardisation sépare les deux.
2. **Croire qu'un ajustement réduit toujours l'écart.** Ici, il l'augmente : l'avantage du portefeuille était en partie caché par sa structure.
3. **Une hypothèse rejetée n'est pas un échec.** Elle corrige une idée fausse avant qu'elle ne guide une décision.

**Conclusion et recommandation**

- **Constat** : à taille de réseau égale, le portefeuille a un taux de non-conformité sanitaire inférieur de 47 % à celui du reste de la France.
- **Recommandation** : présenter au comité les chiffres **standardisés** plutôt que bruts, pour ne pas sous-estimer la performance du portefeuille ; concentrer l'effort sur ses petits réseaux, qui restent sa principale fragilité (6,89 % de non-conformité, 36 % de ses prélèvements).
- **Limite** : le périmètre est fictif (scénario AquaNova). Le meilleur score des trois régions peut tenir à des facteurs non mesurés ici (nature des ressources en eau, pratiques agricoles, moyens des exploitants) ; il décrit une situation, il ne l'explique pas.

## H4 — L'été est plus à risque que l'hiver en bactériologie

**Hypothèse (phase 2)** : le taux de non-conformité bactériologique de l'été (juin à septembre) est **au moins 1,5 fois** celui de l'hiver (décembre à mars).

**Ma prédiction avant de lancer les requêtes** : un rapport entre 1 et 1,5, donc H4 rejetée. Elle était fausse.

**Méthode**

- Unité de comptage : le prélèvement avec au moins une analyse bactériologique (pas l'analyse), comme pour H1.
- Taux mois par mois sur 2023-2025, avec une colonne de contrôle : la part des prélèvements faits sur des petits réseaux (moins de 500 habitants).
- Rapport été / hiver année par année (l'effet doit être stable), puis séparément pour les petits réseaux et pour les autres. Si l'effet tient dans chaque groupe, il ne vient pas d'un changement dans le mélange des réseaux contrôlés.
- Requêtes : [`analyses/h4_par_mois.sql`](../analyses/h4_par_mois.sql) et [`analyses/h4_ete_hiver.sql`](../analyses/h4_ete_hiver.sql).

**Résultat**

| Périmètre | Période | Prélèvements été | Prélèvements hiver | Taux été | Taux hiver | Rapport été / hiver |
|---|---|---|---|---|---|---|
| Tous les réseaux | 2023 | 90 952 | 86 660 | 2,78 % | 0,97 % | 2,88 |
| Tous les réseaux | 2024 | 90 684 | 86 270 | 2,65 % | 0,91 % | 2,90 |
| Tous les réseaux | 2025 | 91 284 | 86 550 | 2,63 % | 0,87 % | 3,02 |
| **Tous les réseaux** | **2023-2025** | **272 920** | **259 480** | **2,69 %** | **0,92 %** | **2,93** |
| Petits réseaux (< 500 hab.) | 2023-2025 | 80 586 | 72 885 | 7,43 % | 2,51 % | 2,96 |
| Autres réseaux | 2023-2025 | 192 334 | 186 595 | 0,70 % | 0,30 % | 2,38 |

- **H4 est confirmée** : l'été est presque **3 fois** plus à risque que l'hiver, et le rapport est stable chaque année (2,88 ; 2,90 ; 3,02).
- Le mélange ne l'explique pas : la part des petits réseaux contrôlés ne bouge presque pas d'un mois à l'autre (26,6 % à 30,5 %), et l'effet existe dans chaque groupe (2,96 chez les petits, 2,38 chez les autres).
- Le volume ne l'explique pas non plus : l'été et l'hiver ont un nombre de prélèvements proche (272 920 contre 259 480), et un taux corrige déjà cette différence.
- **Le vrai pic n'est pas au cœur de l'été** : le taux monte dès mai (1,28 %), dépasse 2 % en juin et culmine en **septembre (3,18 %) et octobre (3,10 %)**. Il redescend en novembre (2,36 %) et retombe sous 1 % de janvier à avril.

![Taux bactériologique par mois](images/phase5-h4-par-mois.png)

![Rapport été / hiver](images/phase5-h4-ete-hiver.png)

**Pièges évités**

1. **Le changement de mélange.** Si on contrôlait beaucoup plus de petits réseaux l'été, le taux monterait sans que l'eau se dégrade. Je l'ai vérifié avec la part des petits réseaux et avec le calcul par groupe : ce n'est pas le cas ici.
2. **Le volume de contrôles.** Plus de prélèvements donne plus de non-conformités en nombre, pas un taux plus élevé. C'est pour ça que je compare des taux.
3. **Une saison n'est pas une cause.** Les données montrent un lien avec la période de l'année. La chaleur, les orages qui lessivent les sols ou l'afflux touristique sont des explications possibles, mais je ne les ai pas mesurées.
4. **Le découpage des saisons.** Mon « été » s'arrête en septembre, alors qu'octobre est presque au même niveau. La période à risque va en réalité de juin à novembre.

**Conclusion et recommandation**

- **Constat** : de juin à septembre, un prélèvement bactériologique a presque 3 fois plus de risque d'être non conforme qu'en hiver. Le pic tombe en septembre-octobre.
- **Chiffre** : 2,69 % contre 0,92 % sur 3 ans ; 7,43 % contre 2,51 % pour les petits réseaux.
- **Recommandation** : renforcer la surveillance et l'entretien (nettoyage des réservoirs, contrôle de la désinfection) des petits réseaux **de juin à octobre**, avec une attention particulière à la rentrée, au lieu d'un effort réparti sur toute l'année.
- **Impact estimé** : en France, les petits réseaux ont eu environ 5 990 prélèvements non conformes l'été sur 3 ans. S'ils restaient au niveau de l'hiver, on en compterait environ 2 020, soit **près de 4 000 de moins sur 3 ans (environ 1 300 par an)**. C'est un plafond théorique : il suppose qu'on supprime tout l'effet saisonnier.
- **Limite** : sans données météo, je ne peux pas dire quelle part de l'effet vient de la chaleur ou des pluies. Croiser avec les températures et la pluviométrie de Météo-France serait la suite logique.

## H5 — Les voyants orange annoncent-ils les voyants rouges ?

**Hypothèse (phase 2)** : les réseaux qui dépassent souvent les **références** de qualité (indicateurs de fonctionnement, le « voyant orange ») dépassent aussi plus souvent les **limites** sanitaires (le « voyant rouge »). Confirmée si le groupe au-dessus de la médiane a un taux de dépassement des limites **au moins 2 fois** plus élevé.

**Ma prédiction avant de lancer les requêtes** : un rapport entre 2 et 4, donc H5 confirmée. Elle était fausse.

**Méthode**

- Réseaux avec au moins 12 prélèvements sur 2023-2025 (21 597 réseaux). Pour chacun, taux de dépassement des références.
- Coupure à la médiane (11,76 %) : groupe A au-dessus, groupe B en dessous ou égal. Taux de dépassement des limites de chaque groupe, puis rapport A ÷ B.
- Même calcul dans chaque classe de taille, puisque les petits réseaux dépassent plus souvent tout (H1).
- Deuxième test pour le mot « annoncent » : groupes formés avec les références de **2023** seulement, dépassements des limites mesurés en **2024-2025**. Un lien sur la même période montre que les deux arrivent ensemble, pas que l'un prévient l'autre.
- Requêtes : [`analyses/h5_references_limites.sql`](../analyses/h5_references_limites.sql) et [`analyses/h5b_annonce.sql`](../analyses/h5b_annonce.sql).

**Résultat**

| Classe de taille | Même période (2023-2025) : taux A | Taux B | Rapport A ÷ B | Annonce (2023 → 2024-2025) : taux A | Taux B | Rapport A ÷ B |
|---|---|---|---|---|---|---|
| **Toutes tailles** | **6,24 %** | **4,92 %** | **1,27** | **5,75 %** | **4,98 %** | **1,15** |
| Moins de 500 hab. | 9,50 % | 8,35 % | 1,14 | 8,86 % | 8,74 % | 1,01 |
| De 500 à 10 000 hab. | 3,85 % | 5,72 % | 0,67 | 3,68 % | 5,66 % | 0,65 |
| Plus de 10 000 hab. | 1,96 % | 1,45 % | 1,35 | 1,80 % | 1,43 % | 1,26 |

- **H5 est rejetée** : le rapport global est de 1,27, loin du seuil de 2.
- Même ce 1,27 est gonflé par le mélange : le groupe A compte 67 % de petits réseaux (7 260 sur 10 774), contre 34 % pour le groupe B (3 715 sur 10 823). À taille égale, l'écart fond (1,14 chez les petits) ou s'inverse (0,67 chez les moyens).
- Le test dans le temps donne la même réponse : les références de 2023 ne permettent pas de repérer les réseaux qui dépasseront les limites en 2024-2025 (rapport de 1,01 chez les petits réseaux, 0,65 chez les moyens).

![H5 sur la même période](images/phase5-h5-meme-periode.png)

![H5 dans le temps](images/phase5-h5-annonce.png)

**Pièges évités**

1. **Le mélange, encore.** Sans le découpage par taille, j'aurais lu un lien (1,27) qui vient surtout de la présence de petits réseaux dans le groupe A.
2. **Lien n'est pas annonce.** Deux voyants qui s'allument dans les mêmes réseaux ne prouvent pas que l'un prévient l'autre. Seul le test « avant → après » permet de parler de signal précoce, et il est négatif.
3. **Un indicateur global qui mélange deux problèmes.** Les limites dépassées sont souvent des pesticides (près de la moitié des prélèvements non conformes, voir H2). Ils viennent de la ressource en eau, pas d'un mauvais réglage de l'installation, et n'allument donc aucun voyant orange. C'est ma piste principale pour expliquer l'inversion chez les réseaux moyens. Je ne l'ai pas encore vérifiée.

**Vérification complémentaire : H5c, la bactériologie seule**

Pour tester la piste des pesticides, j'ai refait le calcul en ne gardant que des voyants de la même famille : références bactériologiques (bactéries « témoins » comme les coliformes) contre limites bactériologiques (E. coli, entérocoques). Requête : [`analyses/h5c_bacterio.sql`](../analyses/h5c_bacterio.sql).

Ma prédiction : un rapport entre 1 et 2 sur la même période, et un lien plus fort dans le temps. Les deux étaient fausses.

| Test | Classe de taille | Réseaux A | Réseaux B | Taux limite A | Taux limite B | Rapport A ÷ B |
|---|---|---|---|---|---|---|
| Même période (2023-2025) | **Toutes tailles** | 10 775 | 10 822 | 4,36 % | 0,12 % | **35,27** |
| Même période | Moins de 500 hab. | 7 046 | 3 929 | 7,60 % | 0,23 % | 33,22 |
| Même période | De 500 à 10 000 hab. | 3 520 | 5 892 | 1,62 % | 0,11 % | 14,17 |
| Même période | Plus de 10 000 hab. | 209 | 1 001 | 0,68 % | 0,09 % | 7,77 |
| Annonce (2023 → 2024-2025) | **Toutes tailles** | 6 780 | 14 009 | 3,09 % | 0,75 % | **4,12** |
| Annonce | Moins de 500 hab. | 4 268 | 6 154 | 8,24 % | 2,14 % | 3,84 |
| Annonce | De 500 à 10 000 hab. | 2 107 | 7 080 | 1,16 % | 0,39 % | 3,02 |
| Annonce | Plus de 10 000 hab. | 405 | 775 | 0,23 % | 0,10 % | 2,23 |

- Sur la même période, le rapport de 35 est en grande partie mécanique : un prélèvement contaminé contient souvent à la fois des coliformes et des E. coli, donc les deux voyants s'allument ensemble. Ce chiffre ne mesure pas une annonce.
- Dans le temps, la médiane des références bactériologiques de 2023 vaut 0 %. Le groupe A regroupe donc les réseaux qui ont eu **au moins un** dépassement de référence bactériologique en 2023 (6 780 réseaux, environ un sur trois).
- Ces réseaux ont **4 fois plus** de dépassements de limites bactériologiques en 2024-2025 que les autres. Le rapport reste supérieur à 2 **dans chaque classe de taille** (3,84 ; 3,02 ; 2,23) : ce n'est pas un effet de mélange.

![H5c en bactériologie seule](images/phase5-h5c-bacterio.png)

**Dernière vérification : H5d, l'orange seul**

Il restait un doute : une partie des réseaux « orange » de 2023 avait peut-être déjà eu un voyant rouge la même année. Dans ce cas, l'orange ne ferait que signaler un réseau déjà fragile. J'ai donc séparé les réseaux en trois groupes selon 2023 (bactériologie seule) : **déjà rouge** (au moins une limite dépassée), **orange seul** (au moins une référence dépassée, aucune limite) et **rien**. Requête : [`analyses/h5d_orange_seul.sql`](../analyses/h5d_orange_seul.sql).

Ma prédiction : déjà rouge > orange seul > rien (juste), et un rapport « orange seul ÷ rien » entre 1 et 2 (faux, il est de 2,2).

| Classe de taille | Réseaux déjà rouges | Orange seul | Rien | Taux 2024-2025 déjà rouge | Orange seul | Rien | Orange seul ÷ rien | Déjà rouge ÷ rien |
|---|---|---|---|---|---|---|---|---|
| **Toutes tailles** | 3 116 | 3 912 | 13 761 | 5,27 % | 1,58 % | 0,72 % | **2,20** | 7,36 |
| Moins de 500 hab. | 2 293 | 2 109 | 6 020 | 10,99 % | 4,92 % | 2,04 % | 2,41 | 5,38 |
| De 500 à 10 000 hab. | 677 | 1 528 | 6 982 | 1,96 % | 0,80 % | 0,38 % | 2,14 | 5,22 |
| Plus de 10 000 hab. | 146 | 275 | 759 | 0,33 % | 0,18 % | 0,10 % | 1,81 | 3,40 |

- Le rapport de 4,12 trouvé dans H5c était gonflé par les réseaux déjà rouges, qui représentaient près de la moitié du groupe « orange » (3 116 sur 7 028).
- Une fois ces réseaux retirés, l'orange seul **double encore le risque** (2,2), y compris chez des réseaux qui n'avaient eu aucun dépassement de limite en 2023. Il apporte donc une information que les voyants rouges ne donnent pas.
- Le rouge reste le signal le plus fort (7,4 fois le risque des réseaux sans rien).
- Chez les grands réseaux, le rapport est de 1,81. Je ne le lis pas comme une exception : il repose sur 275 réseaux et sur des taux très bas (0,18 % contre 0,10 %), où quelques prélèvements suffisent à faire bouger le rapport.

![H5d orange seul](images/phase5-h5d-orange-seul.png)

**Conclusion et recommandation**

- **Constat** : tous voyants mélangés, les références n'annoncent pas les limites (H5 rejetée telle qu'elle était formulée). En bactériologie, un réseau qui a eu au moins un dépassement de référence dans l'année, sans aucun dépassement de limite, a deux fois plus de risque de dépasser une limite les deux années suivantes.
- **Chiffre** : 1,58 % contre 0,72 % en 2024-2025 (rapport 2,2) ; de 2,1 à 2,4 chez les petits et moyens réseaux.
- **Recommandation** : proposer au sponsor une alerte bactériologique à trois niveaux, recalculée chaque année :
  1. **priorité 1** : au moins un dépassement de limite bactériologique dans l'année (risque futur 7 fois plus élevé) ;
  2. **priorité 2** : au moins un dépassement de référence bactériologique, sans limite dépassée (risque futur 2 fois plus élevé) ;
  3. **suivi normal** : aucun dépassement.
  Le taux global de références (toutes familles) ne doit pas servir d'alerte.
- **Impact** : le niveau 2 repère environ 3 900 réseaux en France (19 % des réseaux suivis) que les voyants rouges ne signalaient pas encore. Il permet d'y programmer un contrôle et un entretien avant l'apparition d'une contamination.
- **Limite** : le signal est établi sur une seule bascule (2023 vers 2024-2025). Il faudra le revérifier quand les données 2026 seront publiées. Il montre une association dans le temps, pas une cause : l'orange signale un réseau qui se fragilise, il ne provoque pas la contamination.

---

## Annexe — Le score de priorité est-il solide ? (analyse de sensibilité)

**Question** : le score K12 classe les réseaux du portefeuille avec des poids choisis par le sponsor (gravité 40, population 30, répétition 20, fonctionnement 10). Si on change ces poids, le top 10 change-t-il beaucoup ?

**Mes prédictions** : 6 à 8 réseaux gardés dans le top 10 avec des poids égaux (juste : 6) ; le retrait du critère « fonctionnement » serait le scénario le plus perturbant (juste).

**Méthode** : les 4 rangs centiles du score restent les mêmes, seuls les poids changent. 9 449 réseaux classés, 6 scénarios. Requêtes : [`analyses/sensibilite_score.sql`](../analyses/sensibilite_score.sql) et [`analyses/sensibilite_score_detail.sql`](../analyses/sensibilite_score_detail.sql).

| Scénario | Réseaux du top 10 gardés | Pire rang d'un réseau du top 10 | Réseaux du top 50 gardés |
|---|---|---|---|
| Référence 40/30/20/10 | 10 | 10 | 50 |
| Plus de gravité 50/25/15/10 | 9 | 13 | 41 |
| Plus de population 35/40/15/10 | 8 | 16 | 42 |
| Plus de répétition 35/25/30/10 | 10 | 10 | 47 |
| **Sans fonctionnement 45/33/22/0** | **2** | **46** | **32** |
| Poids égaux 25/25/25/25 | 6 | 34 | 26 |

![Sensibilité du score](images/phase7-sensibilite-score.png)

![Rang du top 10 dans chaque scénario](images/phase7-sensibilite-detail.png)

**Ce que j'en retiens**

- Le score est **solide** quand on déplace 5 à 10 points entre les trois critères principaux : 8 à 10 réseaux restent dans le top 10, et aucun ne descend sous le 16e rang.
- Il est en revanche **très sensible au critère « fonctionnement »**. Ce critère ne pèse que 10 points, mais en tête de classement beaucoup de réseaux ont des notes proches sur les trois autres : c'est lui qui les départage. Sans lui, seuls 2 réseaux du top 10 restent, et le 10e tombe au 46e rang.
- Or H5 a montré que le taux global de références (ce critère) n'annonce pas les dépassements sanitaires. Le top 10 actuel est donc en partie décidé par un critère que mon analyse a disqualifié.
- Un seul réseau (011004114, Quartier Saint-Jean, Occitanie) reste dans le top 10 dans les 6 scénarios.

**Piège évité** : chercher les poids qui donnent un classement stable ou qui arrangent. Les poids sont une décision métier ; le rôle de l'analyse est de montrer au sponsor de quoi dépend le classement, pas de choisir à sa place.

**Recommandation** : revoir le critère « fonctionnement » avec le sponsor avant de construire la page « Où agir », en lui présentant le top 10 actuel et le top 10 sans ce critère, avec la preuve de H5.

**Décision du sponsor (31/12/2026)** : le critère « fonctionnement » est retiré du score, nouveaux poids 45 / 33 / 22 (décision D11 du [registre des décisions](fonctionnel/07-registre-decisions.md)). Condition posée : vérifier que les réseaux qui sortent du top 10 restent visibles sur la page « Alertes ».

**Vérification de la condition du sponsor** ([`analyses/verif_sortants_top10.sql`](../analyses/verif_sortants_top10.sql)) :

- Les **8 réseaux qui sortent** du top 10 sont tous en alerte sanitaire K13 (de 7 à 31 mois avec dépassement sur 36) : ils restent tous visibles sur la page « Alertes ». Condition remplie.
- Les **8 réseaux qui entrent** sont eux aussi tous en alerte K13 (13 à 20 mois avec dépassement).
- Effet de bord intéressant : l'ancien top 10 comptait 5 réseaux de l'Aveyron, le nouveau n'en compte plus aucun ; la Nouvelle-Aquitaine passe de 2 à 5 réseaux. La concentration aveyronnaise venait donc en grande partie du critère « fonctionnement ».
- Seuls 2 réseaux restent dans le top 10 avec les deux pondérations : Quartier Saint-Jean (1er) et Saint-Quentin-la-Poterie (5e, puis 3e).

![Nouveau top 10 (45/33/22)](images/phase7-vues-score-45-33-22.png)

![Réseaux qui sortent et qui entrent](images/phase7-verif-sortants.png)

