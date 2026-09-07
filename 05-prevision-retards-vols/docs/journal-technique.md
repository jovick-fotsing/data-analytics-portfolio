# Journal technique

Les pièges rencontrés pendant ce projet, et comment ils ont été diagnostiqués.

Ce document n'est pas un tutoriel : chacun des points ci-dessous a coûté du temps, et
aucun n'était visible dans la documentation officielle des outils. Ils sont classés par
étape du projet — modélisation, analyse, visualisation, machine learning.

---

## 1. Le fuseau horaire, et le piège dans le piège

**Symptôme.** L'analyse par heure de départ donnait un pic de trafic à 10 h du matin
pour des aéroports new-yorkais. Plausible en apparence, faux en réalité.

**Cause.** BigQuery stocke tout `TIMESTAMP` en UTC. `EXTRACT(HOUR FROM date_heure)`
renvoie donc l'heure UTC — décalée de 4 à 5 heures par rapport à New York. Le « pic du
matin » réel, à 6 h locales, apparaissait à 10 h.

**Correction.**

```sql
EXTRACT(HOUR FROM date_heure AT TIME ZONE 'America/New_York') AS heure_ny
```

**Le piège dans le piège.** En affichant côte à côte l'heure brute et l'heure locale,
chaque heure locale apparaissait **deux fois**, associée à deux heures UTC différentes :

| heure UTC | heure NY | vols |
|---|---|---|
| 10 | 6 | 17 101 |
| 11 | 6 | 8 346 |

Ce n'est pas un bug. New York est à UTC−5 en hiver (EST) et UTC−4 en été (EDT). Une même
heure locale correspond donc à deux heures UTC selon la saison. Nommer le fuseau
(`'America/New_York'`) gère le changement d'heure automatiquement ; un décalage codé en
dur (`date_heure - 5 heures`) ne l'aurait pas fait.

**À retenir.** Stocker en UTC est la bonne pratique — c'est non ambigu et ça survit aux
fuseaux. Mais **analyser** en UTC produit des non-sens métier. La règle : stocker en UTC,
convertir au fuseau du métier au moment de l'analyse, et toujours nommer le fuseau plutôt
que son décalage.

**Comment le détecter.** Contrôler le profil de volume. Un aéroport est vide la nuit et
chargé en journée : si la distribution horaire ne ressemble pas à un programme de vol
crédible, le fuseau est en cause.

---

## 2. « Nothing to do » : un message, trois causes

dbt renvoie `[WARNING]: Nothing to do` quand un sélecteur ne correspond à rien. Sur ce
seul projet, ce message a eu **trois causes distinctes** :

| Cause | Diagnostic |
|---|---|
| `dbt_project.yml` pointait sur un dossier supprimé (`example`) | Relire la configuration des chemins |
| Le sélecteur ne correspondait à aucun nœud connu | `dbt ls --resource-type model` |
| Le fichier `.sql` existait mais était **vide** | `Get-Content chemin\du\fichier.sql` |

Le troisième cas est le plus déroutant : dbt compte tout fichier `.sql` présent dans
`models/` comme un modèle, **même vide**. Le modèle apparaît donc dans `dbt ls`, porte le
bon nom, et ne produit rien à l'exécution.

**À retenir.** Un même message d'erreur ne désigne jamais une cause unique. La méthode qui
fonctionne consiste à **découper le problème en deux et tester chaque moitié** : le
sélecteur d'un côté (`dbt ls --select <nom>`), le contenu du fichier de l'autre.

**Utile aussi :** `--no-partial-parse`. dbt met son manifeste en cache et ne re-analyse que
ce qui a changé, en se fiant aux dates de modification. Quand cette détection échoue, dbt
raisonne sur un état périmé — et l'éditeur affiche une chose, dbt en affirme une autre.

---

## 3. La duplication silencieuse par jointure

**Le risque.** `fait_vols_enrichi` joint les noms d'aéroports depuis `stg_airports`. Si un
code IATA apparaissait deux fois dans la table de référence, chaque vol serait dupliqué —
les totaux gonfleraient, et rien ne le signalerait.

**La protection : un test singulier.**

```sql
-- tests/assert_enrichi_sans_duplication.sql
with comptes as (
    select
        (select count(*) from {{ ref('fait_vols') }})         as n_source,
        (select count(*) from {{ ref('fait_vols_enrichi') }}) as n_enrichi
)
select *
from comptes
where n_source != n_enrichi
```

**La convention dbt à comprendre :** un test réussit s'il **ne renvoie aucune ligne**. On
n'écrit donc pas la condition qu'on veut voir vraie, mais **la requête qui trouve les
violations**.

**Deux familles de tests.** Les tests *génériques* (`not_null`, `unique`, `relationships`)
se déclarent dans un `schema.yml`. Les tests *singuliers* sont des requêtes SQL libres
posées dans `tests/`, pour les règles que dbt ne fournit pas.

**À retenir.** La duplication par jointure est l'erreur la plus fréquente et la plus
coûteuse en modélisation : les chiffres deviennent faux sans qu'aucune erreur ne soit
levée. Un test de comptage automatise le contrôle à chaque exécution.

---

## 4. La syntaxe dépréciée des tests génériques

**Symptôme.**

```
[WARNING][MissingArgumentsPropertyInGenericTestDeprecation]
Arguments to generic tests should be nested under the `arguments` property.
```

**Cause.** Depuis dbt 1.10, les paramètres d'un test générique doivent être imbriqués sous
`arguments:`.

```yaml
# Ancienne syntaxe (fonctionne encore, mais dépréciée)
- accepted_values:
    values: ['Hiver', 'Printemps', 'Ete', 'Automne']

# Syntaxe actuelle
- accepted_values:
    arguments:
      values: ['Hiver', 'Printemps', 'Ete', 'Automne']
```

**Piège associé — `quote`.** Par défaut, `accepted_values` entoure les valeurs de
guillemets dans le SQL généré. Sur une colonne `INT64`, cela produit
`where est_retard_depart not in ('0', '1')` — BigQuery refuse de comparer un entier à une
chaîne, et **le test échoue alors que la donnée est juste**.

```yaml
- accepted_values:
    arguments:
      values: [0, 1]
      quote: false
```

**À retenir.** Une dépréciation est un avertissement de compatibilité future, pas un
dysfonctionnement. Le corriger immédiatement évite qu'une montée de version devienne un
chantier.

---

## 5. Le paradoxe de l'exactitude

**Symptôme.** Le premier modèle de prédiction renvoyait :

| Métrique | Valeur |
|---|---|
| accuracy | **0,81** |
| precision | 0,0 |
| recall | **0,0** |
| roc_auc | 0,691 |

81 % d'exactitude — et **aucun retard détecté**.

**Cause.** Au seuil de décision de 0,5, presque aucun vol n'atteint 50 % de risque prédit.
Le modèle classe donc tout en « pas de retard », et a raison 81 % du temps simplement
parce que 81 % des vols ne sont pas en retard. Un programme d'une ligne répondant toujours
« non » obtiendrait le même score.

**À retenir.** Sur des classes déséquilibrées, l'exactitude ne mesure rien. Les métriques
utiles sont :

- **AUC** — capacité à ordonner les cas du moins au plus risqué (repère : 0,5 = hasard)
- **Log loss** — justesse des probabilités (repère : celui d'un modèle prédisant le taux
  moyen ; ici 0,485)

`precision`, `recall` et `f1_score` calculés au seuil par défaut de 0,5 sont à ignorer tant
qu'on n'a pas choisi un seuil correspondant à une décision métier réelle.

---

## 6. La moyenne de ratios n'est pas le ratio des totaux

**Symptôme.** Un graphique à barres affichait une catégorie « Autres » à 0,73, valeur qui
ne correspondait à aucune donnée réelle.

**Cause.** Looker Studio limite les graphiques à 10 catégories par défaut et regroupe le
reste. La valeur affichée était la **moyenne arithmétique des cinq ratios** des compagnies
fusionnées : (0,87 + 0,77 + 0,74 + 0,67 + 0,62) / 5 = 0,734.

Ce nombre n'a aucun sens : les cinq compagnies n'ont ni le même volume ni le même nombre
de retards attendus. Les pondérer à égalité revient à dire que le taux moyen de cinq
régions est le taux de l'ensemble — vrai seulement si elles ont exactement la même taille.

**Ce qui rend le piège retors :** l'agrégation configurée était pourtant la bonne
(Moyenne). Le réglage était correct, le résultat faux.

**La correction — construire les taux comme un rapport de deux sommes :**

```
SUM(CASE WHEN est_retard_depart = 1 AND est_retard_arrivee = 0 THEN 1 ELSE 0 END)
/ SUM(est_retard_depart)
```

Numérateur et dénominateur agrégés séparément, puis divisés. Jamais une moyenne de taux
déjà calculés.

**À retenir.** Un taux écrit sous cette forme reste juste quel que soit le regroupement ou
le filtre appliqué par l'utilisateur. C'est aussi ce qui explique le choix de coder les
indicateurs de retard en **variables indicatrices 0/1** dans le modèle : leur somme donne
un nombre de vols, leur moyenne un taux.

**Corollaire :** sur tout graphique à catégories, vérifier que la limite de barres couvre
bien toutes les catégories. Un « Autres » qui apparaît est un signal d'alerte, pas une
simplification.

---

## 7. Un garde-fou protège du bruit, mais il cache aussi

**Le contexte.** Un `HAVING nb_vols >= 1000` avait été posé pour écarter les compagnies
trop petites, dont le taux serait instable.

**Le problème.** Ce filtre a masqué **Frontier Airlines — 37,3 %, le pire taux du jeu de
données**. Or 681 vols dont 254 en retard, ce n'est pas du bruit : l'échantillon est
solide. Le seuil de 1 000 était arbitraire et trop haut.

**La correction.** Un seuil doit pouvoir s'expliquer à un métier. « Au moins un vol par
jour en moyenne », soit **365**, se justifie ; « 1 000 » ne se justifie pas.

**À retenir.** Un garde-fou statistique est nécessaire, mais il faut savoir **ce qu'il
écarte**. Vérifier systématiquement la part de volume exclue : ici, le filtre à 365 ne
retirait que 0,7 % des vols, et le `HAVING n_cellule >= 30` de la standardisation seulement
0,2 %.

---

## 8. Trois indices convergents ne sont pas une preuve

**L'hypothèse.** Trois résultats indépendants pointaient dans la même direction : les
compagnies les plus en retard étaient des régionales, les destinations les plus touchées
des villes moyennes, ces lignes du court-courrier. Une seule cause semblait s'imposer — le
**type de route**.

**Le test.**

| Variable | Amplitude du taux de retard au départ |
|---|---|
| Heure de départ | 31,1 pts |
| Compagnie | 18,2 pts |
| Saison | 15,7 pts |
| Météo | 15,4 pts |
| Aéroport | 5,7 pts |
| **Distance** | **3,2 pts** |

L'hypothèse est rejetée. La distance pèse dix fois moins que l'heure, et son effet n'est
même pas monotone : le moyen-courrier est plus dégradé que le court-courrier. Trois
compagnies régionales affichent par ailleurs trois verdicts opposés (0,95 · 1,06 · 1,43).

**À retenir.** Trois indices qui convergent peuvent tous découler d'une **variable
confondante** — ici, les compagnies régionales volent simplement plus tard dans la journée.
Formuler l'hypothèse, la tester, et accepter qu'elle tombe fait partie de l'analyse.

**Le contrôle qui tranche : la standardisation indirecte.** Pour chaque cellule
(heure × saison × visibilité), on calcule le taux de référence toutes compagnies
confondues. Pour chaque compagnie, on somme ces taux vol par vol — la somme donne le
**nombre de retards attendus** à conditions identiques. Le ratio observé / attendu isole
la responsabilité propre.

```sql
sum(r.taux_reference)                      as retards_attendus,
countif(b.est_retard_depart = 1)
  / sum(r.taux_reference)                  as ratio_obs_att
```

Additionner des probabilités vol par vol donne bien un nombre d'événements attendus : c'est
de l'espérance mathématique écrite en SQL.

---

## 9. Une variable disponible à l'analyse ne l'est pas forcément à la prédiction

**Le problème.** La météo améliore nettement un modèle de prédiction de retard. Mais elle
**n'est pas connue au moment où l'on construit un programme de vol**, des semaines à
l'avance.

Un modèle de planification qui s'en servirait prédirait avec une information qu'il n'aurait
pas eue en situation réelle : une **fuite de données**. Le modèle afficherait d'excellents
scores en test et s'effondrerait en production.

**La correction : deux modèles pour deux horizons.**

| Modèle | Horizon | Variables | AUC |
|---|---|---|---|
| Planification | semaines / mois | heure, jour, saison, compagnie, aéroport, distance | 0,691 |
| Exploitation | quelques heures | + visibilité, vent, précipitations | 0,709 |

**À retenir.** La question à se poser pour chaque variable n'est pas « améliore-t-elle le
modèle ? » mais **« sera-t-elle disponible au moment où je devrai prédire ? »**.

**Conséquence sur le découpage.** L'apprentissage porte sur janvier-septembre, le test sur
octobre-décembre — pour reproduire la situation réelle où l'on prédit l'avenir à partir du
passé. Ce protocole a imposé de remplacer le **mois** par la **saison** : le modèle n'ayant
jamais vu octobre, novembre ni décembre, ces trois valeurs auraient été inconnues à la
prédiction.

---

## 10. BigQuery ML fonctionne en mode Sandbox

**La question.** La documentation Google liste les limites du mode Sandbox — 10 Gio de
stockage, 1 Tio de requêtes par mois, expiration des tables à 60 jours, absence de
streaming, de Data Transfer Service et **d'instructions DML** (`INSERT`, `UPDATE`,
`DELETE`, `MERGE`).

BigQuery ML n'y est **ni listé comme disponible, ni comme exclu**.

**La réponse, obtenue par le test :** `CREATE MODEL` fonctionne en mode Sandbox. C'est du
DDL, comme `CREATE TABLE AS` — ce qui explique aussi pourquoi dbt fonctionne sans problème
malgré l'absence de DML.

**À retenir.** Quand la documentation ne tranche pas, un test minimal coûte moins cher
qu'une hypothèse. Ici : 10 000 lignes, deux variables, quelques secondes.

```sql
CREATE OR REPLACE MODEL `projet.dataset.test_bqml`
OPTIONS(model_type = 'LOGISTIC_REG', input_label_cols = ['label']) AS
SELECT est_retard_depart AS label, heure_ny, nom_compagnie
FROM `projet.dataset.fait_vols_enrichi`
LIMIT 10000;
```

---

## 11. Une dépendance que dbt ne sait pas gérer

**Le problème.** `mart_risque_vols` appelle `ML.PREDICT` sur un modèle BigQuery ML
référencé par son nom complet — pas par `{{ ref() }}`. dbt ignore donc cette dépendance :
il ne sait ni que le modèle doit exister, ni dans quel ordre construire.

**Le traitement.** La dépendance ne peut pas être automatisée, mais elle peut être
documentée :

- un commentaire en tête du fichier `.sql`
- l'ordre d'exécution explicite dans le README
- le SQL des modèles ML rangé dans `analyses/`, que dbt compile mais n'exécute jamais

**À retenir.** Une dépendance que l'outil ne gère pas doit au minimum être écrite quelque
part. Sinon la personne qui reprend le projet — soi-même six mois plus tard — obtient une
erreur `Not found: Model` incompréhensible.

---

## 12. Trois décisions de modélisation qui ont porté leurs fruits

Ces trois choix, faits en amont, ont simplifié tout ce qui a suivi.

**Les indicatrices 0/1 plutôt que des booléens.**

```sql
cast(v.retard_depart_min > 15 as int64) as est_retard_depart
```

`SUM` donne le nombre de vols en retard, `AVG` donne directement le taux. Aucun champ
calculé nécessaire côté BI, et le taux reste juste quel que soit le filtre.

**Les règles métier figées le plus en amont possible.** Conversion de fuseau, seuil de
retard, libellés, segmentations : tout est calculé une fois dans `fait_vols_enrichi`. Si
chaque utilisateur devait refaire la conversion horaire dans l'outil BI, l'un l'oublierait
et publierait un graphique faux.

**Les catégories préfixées par un chiffre.**

```sql
'1. Court (<400 mi)', '2. Moyen (400-800 mi)', ...
'00 - 10 %', '10 - 20 %', ...
```

Sans préfixe, le tri alphabétique casse l'ordre logique — dans le résultat SQL comme dans
l'outil de visualisation. Le zéro de remplissage (`lpad`) rend le tri alphabétique
identique au tri numérique. Astuce valable pour les numéros de semaine, les codes produits,
les versions.

---

## 13. Les formats d'affichage ne sont pas une propriété stable

**Symptôme.** À trois reprises, des indicateurs correctement configurés se sont mis à
afficher `0` ou à perdre leur séparateur de milliers — après un changement de thème, une
actualisation des champs, ou sans cause identifiable.

Un taux de 23,7 % affiché `0` (parce que 0,237 arrondi à l'entier vaut 0) est **pire qu'un
indicateur absent** : il est lu et cru.

**Deux réflexes.**

1. **Relire tous les chiffres après chaque opération globale.** Trente secondes qui évitent
   de présenter un tableau de bord faux.
2. **Deux caches distincts.** « Actualiser les données » renouvelle les valeurs ;
   « Actualiser les champs » renouvelle la structure. Une nouvelle colonne exige le second,
   pas le premier — les confondre fait croire qu'un changement amont « ne remonte pas ».

**Solution de dernier recours.** Si un format continue de sauter, déplacer le calcul dans
la donnée :

```
AVG(est_retard_depart) * 100
```

en format Nombre, avec l'unité dans le libellé. Moins élégant, mais incassable.

**À retenir.** Ce qui compte doit être calculé, pas mis en forme.

---

*Projet 05 du portfolio [data-analytics-portfolio](https://github.com/jovick-fotsing/data-analytics-portfolio)*
