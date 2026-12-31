# Questions métier, questions analytiques et hypothèses

> **Règle de travail :** chaque hypothèse est écrite **avant** de regarder les données, avec une **règle de confirmation chiffrée**.
> Les résultats (confirmée / infirmée / non concluante) seront ajoutés en phase 5, sans modifier les seuils fixés ici.
>
> *Validé le 19/12/2026.*

---

## 1. Questions métier (sponsor)

| # | Question métier | Utilisateur |
|---|---|---|
| QM1 | Quels réseaux du portefeuille faut-il traiter en priorité dans le plan d'investissement 2027 ? | Comité de direction |
| QM2 | Le portefeuille fait-il mieux ou moins bien que le reste de la France ? | Comité de direction |
| QM3 | Où et quand les problèmes de qualité apparaissent-ils, et la situation s'améliore-t-elle ? | Directeurs régionaux |
| QM4 | Quels paramètres sont en cause ? | Équipe qualité |
| QM5 | Quelle est la situation des PFAS depuis le début du contrôle obligatoire (2026) ? | Comité de direction, directeurs régionaux |

## 2. Règles de lecture communes

- **Toujours des taux, jamais des nombres bruts** pour comparer : un grand réseau a plus de prélèvements, donc mécaniquement plus de non-conformités.
- **Limites de qualité** (enjeu sanitaire) et **références de qualité** (fonctionnement des installations) sont **toujours lues séparément**.
- On compte les **prélèvements distincts** (`referenceprel`), pas les lignes du fichier.
- Une commune alimentée par plusieurs réseaux n'est comptée **qu'une fois** dans les indicateurs de population.

## 3. Hypothèses testables

### H1 — Taille des réseaux *(répond à QM1, QM3)*
- **Hypothèse :** les **petits réseaux** (moins de 500 habitants) ont un taux de non-conformité **bactériologique** plus élevé que les grands (plus de 10 000 habitants).
- **Pourquoi :** ils disposent de moins de moyens de traitement et de surveillance.
- **Méthode :** comparer le taux de prélèvements non conformes aux limites bactériologiques entre 3 tailles de réseau (moins de 500, 500 à 10 000, plus de 10 000 habitants desservis).
- **Confirmée si** le taux des petits réseaux est **au moins 2 fois** celui des grands.
- **Infirmée si** le taux des grands réseaux est égal ou supérieur.

### H2 — Paramètres en cause *(répond à QM4)*
- **Hypothèse :** parmi les dépassements des **limites sanitaires**, **les bactéries et les pesticides** sont les deux premières causes.
- **Pourquoi :** ce sont les contaminations les plus courantes de l'eau distribuée.
- **Méthode :** classer les paramètres selon le nombre de dépassements des limites, puis selon leur taux de dépassement par analyse (pour corriger l'effet « paramètre plus souvent mesuré »).
- **Confirmée si** ces deux familles représentent **au moins 50 %** des dépassements des limites sanitaires.

### H3 — Le portefeuille face au reste de la France *(répond à QM2)*
- **Hypothèse :** le taux de non-conformité aux limites sanitaires du portefeuille (Occitanie, Nouvelle-Aquitaine, Auvergne-Rhône-Alpes) est **proche** de celui du reste de la France.
- **Pourquoi :** ces régions mélangent grandes agglomérations et zones rurales, comme le reste du pays.
- **Méthode :** comparer les deux taux sur 2023-2025.
- **Confirmée si** l'écart relatif est **inférieur à 20 %**.

### H4 — Effet de la saison *(répond à QM3)*
- **Hypothèse :** les non-conformités **bactériologiques** sont plus fréquentes **en été (juin à septembre)** qu'en hiver (décembre à mars).
- **Pourquoi :** la chaleur favorise le développement des bactéries, y compris dans les réseaux.
- **Méthode :** comparer le taux mensuel moyen des deux saisons, sur 2023-2025.
- **Confirmée si** le taux d'été est **au moins 1,5 fois** celui d'hiver.

### H5 — Les « voyants orange » annoncent-ils les « voyants rouges » ? *(répond à QM1)*
- **Hypothèse :** les réseaux qui dépassent souvent les **références** de fonctionnement dépassent aussi plus souvent les **limites** sanitaires.
- **Pourquoi :** une installation mal réglée finit par laisser passer des problèmes plus graves.
- **Méthode :** séparer les réseaux en deux groupes (taux de dépassement des références au-dessus / en dessous de la médiane), puis comparer leur taux de dépassement des limites.
- **Confirmée si** ce taux est **au moins 2 fois** plus élevé dans le premier groupe.
- **Intérêt métier :** si elle est confirmée, les références deviennent un **signal d'alerte précoce** pour prioriser les réseaux.

## 4. Suivi des résultats (à compléter en phase 5)

| Hypothèse | Résultat | Chiffre clé | Conséquence pour la priorisation |
|---|---|---|---|
| H1 | Confirmée | 5,21 % de non-conformité bactériologique sous 500 hab. contre 0,17 % au-dessus de 10 000 hab. (rapport ≈ 30) | La taille du réseau est le premier critère de ciblage |
| H2 | Confirmée | Bactéries ou pesticides dans 80,5 % des prélèvements non conformes | Deux familles à suivre en priorité |
| H3 | Rejetée | À taille égale, le portefeuille fait 47 % de mieux que le reste de la France (3,43 % contre 6,42 %) | Présenter des chiffres standardisés ; effort sur les petits réseaux du portefeuille |
| H4 | Confirmée | Été 2,69 % contre hiver 0,92 % (rapport 2,93), pic en septembre-octobre | Renforcer les contrôles des petits réseaux de juin à octobre |
| H5 | Rejetée telle que formulée, nuancée (H5c, H5d) | Toutes familles : rapport 1,27, quasi nul à taille égale. Bactériologie : un voyant orange seul en 2023 → 2,2 fois plus de dépassements de limites en 2024-2025 | Alerte bactériologique à 3 niveaux (rouge, orange seul, rien) à proposer au backlog ; pas d'alerte sur le taux global de références |
