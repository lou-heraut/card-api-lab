# Plusieurs jeux de données derrière une seule API

> **Statut : en cours, ouvert le 2026-12-04.** La forme que pourrait
> prendre card-api pour servir d'autres jeux de données que Hub'Eau, et
> l'ordre dans lequel l'essayer sans abîmer la 1.0.0. Les mesures sur
> lesquelles il s'appuie sont dans `2026-12-04_fyre.md` et
> `2026-12-04_safran-bv.md`, le relevé du code dans
> `dev/audits/2026-12-04_card-api-coupling.md`. Rien n'est tranché ici
> sans Lou : les recommandations sont des propositions à discuter.
> Repris le 2026-12-06 : la forme des données, le rôle des modules et le
> pont sont dans `2026-12-06_data-model.md`, qui prime sur les sections
> 4 et 5, et la direction est dans `dev/decisions.md`.

## 1. Le but

Formulé par Lou le 2026-12-04 : à partir d'une API unique, aller chercher
des indicateurs sur plusieurs jeux de données. Dans l'ordre :

1. Hub'Eau, les débits observés, ce que card-api sert déjà.
2. FYRE Hydro, une réanalyse figée de 662 bassins, 25 membres, 1871-2012.
3. SIM2 (SAFRAN) agrégé sur les bassins des stations, d'après les
   contours d'Explore2.
4. Plus tard, les projections d'Explore2, et les assecs selon la méthode
   de Tristan Jaouen (`ROADMAP.md`, "À long terme").

La contrainte : le cœur de card-api a atteint une forme précieuse, il doit
changer peu, et chaque changement doit pouvoir sortir seul.

## 2. Ce que les mesures disent déjà

- **Lire n'est pas le problème.** Une station FYRE et ses 25 membres se
  lisent en 13 à 19 ms, quel que soit le format.
- **Calculer, si.** Une station FYRE (3 550 années de série) coûte de
  0,8 s (QA) à 10,7 s (dtLF), autant qu'environ 65 stations Hub'Eau.
- **La VM est petite.** 2 cœurs Xeon Gold 6230R, 5,8 Go de mémoire dont
  4,4 disponibles, 86 Go libres sur `/var`, 3,6 Go sur `/opt`. La charge
  moyenne vaut 1,0, et le conteneur de card-api est à 0,14 %. Une charge
  Linux compte aussi les processus bloqués en attente (état D) : elle ne
  prouve pas qu'un cœur calcule en permanence. Relevé par Lou le
  2026-12-04. Relevé à nouveau le 2026-12-06 (`top -bn1`,
  `ps -eo stat,comm`) : charge de 0,02, 94 % d'inactivité, aucun
  processus en attente du disque. La charge de 1,0 était passagère. En
  revanche, 770 Mo de swap sont occupés : la mémoire a manqué à un
  moment, sans qu'on sache quand ni pour quoi.
- **SIM2 agrégé est bon marché.** Les poids se calculent une fois (97 s),
  et toute l'agrégation, 4 variables sur 3 911 bassins, prend 40 s et
  2,17 Go (`2026-12-04_safran-bv.md`).

## 3. Trois sortes de données source

Ce qui distingue vraiment les sources n'est pas leur format, c'est leur
rapport au temps.

| sorte          | exemple       | change quand                     | ce qu'il faut                   |
|----------------|---------------|----------------------------------|---------------------------------|
| vivante        | Hub'Eau       | n'importe quand, chez un tiers   | `max_age`, pool, relecture      |
| figée          | FYRE Hydro    | jamais (une version = un dépôt)  | ni fraîcheur ni pool            |
| à fin révisée  | SIM2 agrégé   | quand son producteur republie    | une empreinte par republication |

card-api ne connaît que la première. Les deux autres sont plus simples :
leur fraîcheur ne dépend pas d'un tiers, mais d'un dépôt versionné ou
d'un producteur qu'on tient.

## 4. Trois formes possibles

**A. Des adaptateurs dans card-api.** Un module par source à côté de
`hubeau.py`, un paramètre pour choisir. Simple à déployer, un seul cache,
une seule file. Mais chaque source y apporte ses particularités (unités,
codes, membres, conversion, licence), et le travail lourd (convertir 3,7
Go, agréger 25 000 jours de grille) entre dans le service ou à côté de
lui sans propriétaire. C'est l'entrepôt porté par une façade, ce que
l'audit du 2026-10-11 (section 4) déconseille.

**B. Un cœur commun et un service par jeu de données.** card-api devient
une bibliothèque (`card-api-core`) et chaque jeu a son service, son
conteneur, son adresse. Isolation complète, ressources séparées. Mais il
faut alors une passerelle pour l'API unique, N déploiements sur une VM de
2 cœurs, et extraire une bibliothèque d'un service 1.0.0 est le plus gros
des trois chantiers.

**C. Des producteurs à part, un magasin commun, une notion de source dans
card-api.** Chaque jeu de données a un **producteur** : un programme
séparé, lancé une fois (FYRE) ou sur un calendrier (SIM2 agrégé), qui
écrit la donnée dans un **magasin** local, sous une forme commune
(section 5). card-api apprend une seule chose nouvelle : lire une source
de ce magasin, comme il lit Hub'Eau. Ajouter un jeu revient à écrire un
producteur, sans toucher au service.

| critère                          | A           | B           | C               |
|----------------------------------|-------------|-------------|-----------------|
| ce qui change dans card-api      | à chaque jeu| tout, une fois | une fois, peu |
| le travail lourd vit             | dans le service | dans chaque service | dans les producteurs |
| déploiements                     | 1           | 1 + N + passerelle | 1 + producteurs |
| ressources de la VM              | partagées   | séparées    | partagées, producteurs hors heures |
| une API unique                   | oui         | par passerelle | oui          |

**Recommandation : C.** C'est la forme que l'audit d'octobre recommandait
(un composant à part, que card-api lirait comme il lit Hub'Eau), et celle
que Lou formulait le 2026-12-02 (un service de gestion de données et de
flux temporisés au service de card-api). La frontière existe déjà dans le
code : le cache et le pool par familles. Elle rejoint aussi l'intuition de Lou
d'un card-api-core, mais sans le découpage en bibliothèque. Le cœur
commun reste card-api, et ce qui diffère d'un jeu à l'autre part dans les
producteurs.

B reste ouverte pour un jeu qui demanderait ses propres ressources de
calcul, les projections d'Explore2 peut-être. Elle se jugera sur une
mesure, le jour venu.

## 5. Le magasin : un contrat entre producteur et service

Rouvert le 2026-12-06 : `2026-12-06_data-model.md`.

Proposition, à éprouver par les deux prototypes du lab :

```
<magasin>/<source>/<version>/
  manifest.json         ce que la source est (ci-dessous)
  stations.parquet      le référentiel : une ligne par série d'entrée
  series/<code>.parquet une ligne par jour : date, puis les variables
                        sous les noms de card (Q, R, T...), un membre
                        par colonne pour une source d'ensemble
  fingerprints.parquet  l'empreinte de chaque fichier de series/
```

Le manifeste porte ce que card-api publie aujourd'hui en dur pour Hub'Eau
(`SOURCE`, `rights()`), et ce qu'il devra savoir de chaque source :

- l'identité : nom court (`fyre-hydro`), titre, DOI, version, licence,
  citation, producteur et commit du producteur
- les variables fournies, avec leur unité (celles de
  `card/src/card/inputs.yaml`), ce qui dit quelles fiches sont
  acceptables
- la période couverte, et une période par défaut si elle a un sens
- les membres, s'il y en a, et ce qu'ils représentent
- la sorte (vivante, figée, à fin révisée) et la date de production
- l'identifiant des séries : `code_station` (Hydro3) quand il est sûr, et
  le code d'origine de la source à côté (`code_site` pour FYRE).

**Unités.** Proposition : le magasin livre les unités de card, et le
producteur convertit quand il le faut. card-api n'a ainsi rien à savoir
des conventions d'une source. FYRE n'a rien à convertir (son `q` est en
m³/s malgré son attribut, `2026-12-04_fyre.md`, section 5), SIM2 non plus.
Le cas se posera avec une source en lame d'eau ou en hauteur. Le
prototype (`scripts/build_store.py`) suit cette proposition, retenue par
Lou le 2026-12-06 (`dev/decisions.md`).

**Empreinte.** Calculée par le producteur, une fois par fichier, et pour
une source figée une fois pour toutes. card-api la lit au lieu de la
calculer, comme il lit déjà le pied de ses chroniques
(`hubeau.stored_fingerprint`).

## 6. Ce qui changerait dans card-api

Chaque point peut sortir seul, en version mineure, sans rien retirer au
contrat de la 1.0.0 : le défaut reste Hub'Eau.

1. **Une notion de source**, au-dessus des familles du cache : nom,
   droits, variables, sorte, référentiel. `SOURCE` et `rights()`
   deviennent des propriétés de la source.
2. **Un paramètre de requête `source`** (retenu par Lou le 2026-12-06,
   `dev/decisions.md`), `hubeau` par défaut, et une route
   `/v1/sources` qui décrit chaque source depuis son manifeste. Ce n'est
   pas une représentation (la règle "une représentation, une URL" ne
   s'applique pas) : c'est le choix de la donnée, comme `stations`.
3. **La source dans le chemin des copies et dans la clé des séries**,
   sans quoi Hub'Eau et FYRE se confondraient sur une même station.
4. **Les fiches acceptées selon les variables de la source** au lieu de
   `_check_cards_q`.
5. **Un identifiant de membre** dans les données, la clé des séries et le
   résultat, une fois que stase réunit plusieurs colonnes d'identifiant
   à l'extraction (message du 2026-12-04 à stase).
6. **Le coût compté en années de série** pour la bascule en file, au lieu
   des stations × fiches.
7. **Plus tard, plusieurs sources dans une même demande** : les fiches
   `Q, R` (QR_ratio, epsilon_R) joignent un débit et une pluie, les fiches
   `Q_obs, Q_sim` (KGE, NSE...) un débit observé et un débit simulé. Le
   code Hydro3 commun aux contours d'Explore2 et à Hub'Eau le permet.

Ce qui ne change pas : la chaîne écrite une fois, les deux portes, la
file, les quotas, les représentations, `versions()`.

## 6 bis. Ce que l'essai a montré (2026-12-04)

Branche locale `lab/sources` de card-api, commit `729d044`, dans l'arbre de
travail `wt/card-api` du lab. **Poussée le 2026-12-06** sur le dépôt de
card-api pour être à l'abri, **pas fusionnée** : elle attend la décision
de Lou.

**Ce qu'elle fait.** Les points 1, 2 et 4 de la section 6 : un module
`sources.py` (une source dit son nom, sa sorte, ses variables, ses droits,
et sait lire une station), un paramètre `source` (`hubeau` par défaut) sur
`/v1/extract`, `/v1/trend` et le dépôt de job, une route `/v1/sources`, et
des fiches acceptées selon les variables de la source. Les sources du
magasin sont trouvées par `CARD_API_STORE`, sans que le service connaisse
leur nom.

**Ce qu'elle a coûté.**

| fichier                   | lignes                                   |
|---------------------------|------------------------------------------|
| `pipeline.py`, `main.py`  | ~140 lignes changées, commentaires compris |
| `sources.py`, nouveau     | 202, dont la moitié de docstrings        |
| `tests/test_sources.py`   | 155, 10 tests                            |
| `cache.py`, `pool.py`, `jobs.py`, `hubeau.py` | aucune              |

Les 212 tests existants passent sans changement (2 min), les 10 nouveaux
aussi, et ils échouent sur `main` (le paramètre y est refusé). Le linter
passe. Branchée sur le magasin du lab, la branche sert SIM2 agrégé :
`/v1/extract?source=sim2-bv` sur 2 stations et 3 fiches en 2,6 s, une
tendance de TA à Altkirch, un CSV dont l'en-tête dit la source et sa
licence. FYRE est refusé en disant pourquoi.

**L'hypothèse de Lou tient** : le cœur change peu, et rien de ce qui fait
Hub'Eau (son cache, sa fraîcheur, son pool, son référentiel) ne bouge.

**Une simplification**, qui corrige l'état des lieux (points 2 et 3) :
les sources du magasin n'ont pas besoin du cache de chroniques, puisque
leur donnée est déjà sur le disque. Et la clé du second étage n'a pas à
changer : elle contient l'empreinte de la donnée, dont le préfixe sépare
déjà les sources (`v2:` pour Hub'Eau, `sha256:` pour le magasin). Deux
sources aux données identiques partageraient une série, ce qui est juste,
puisque le résultat serait le même.

**Ce qu'elle ne fait pas encore :**

- les sources d'ensemble (après stase) et le résumé des membres
- plusieurs sources dans une même demande (fiches `Q, R`, `Q_obs, Q_sim`)
- `stations_meta` et `/v1/chronicles` sur une source du magasin
- le coût compté en années de série pour la bascule en file
- la documentation (README, descriptions), le CHANGELOG, et la version
  mineure qu'un paramètre et une route nouvelles demandent
- l'en-tête CSV dit "données lues le" pour la date de production d'une
  source du magasin, à reformuler

## 7. Calculer à la demande ou à l'avance

Pour une source figée, tout ce qui se calcule peut l'être une fois, hors
de la VM, sur une machine plus grosse, puis servi comme un magasin de
séries. Un précalcul complet de FYRE pour les 97 fiches à entrée `Q` est
de l'ordre de moins d'une heure à 9 heures sur 22 cœurs (estimation,
`2026-12-04_fyre.md`, section 3, à mesurer). Deux limites :

- 21 fiches `series` sur 99 dépendent de la fenêtre entière (docstring de
  `pipeline.cle_serie`). Un précalcul sur 1871-2012 ne sert pas une
  demande sur 1950-2000 pour ces fiches-là, qui restent à calculer à la
  demande.
- Aujourd'hui, la clé du second étage porte l'instant de construction de
  l'image. Un produit précalculé demande une autre identité (commits de
  card et de stase, SWHID de la fiche, version de la source).

**Proposition :** commencer par le calcul à la demande avec la file, qui
ne demande rien de neuf, et mesurer sur la VM. Précalculer seulement si
la mesure le réclame.

## 8. Les ressources de la VM

Avec 2 cœurs, une demande FYRE de dix stations sur
QMNA prendrait de l'ordre de 1 min 30 à 3 min (estimation : 9,4 s par station sur le poste, à mesurer sur la VM). Elle partirait en file,
ce que le service sait faire, mais elle occuperait un des deux cœurs.

- **Si FYRE est servi à la demande**, 4 cœurs et 8 Go seraient le
  minimum raisonnable, à confirmer par une mesure sur la VM.
- **Si FYRE est précalculé**, la VM actuelle suffit pour le servir.
- **L'agrégation SIM2** est un traitement planifié, hors heures, dont le
  coût est mesuré dans `2026-12-04_safran-bv.md`.
- **La charge de 1,0 du 2026-12-04 était passagère** (section 2) : les
  deux cœurs sont libres hors des calculs. Le swap occupé dit en revanche
  que la mémoire a manqué un jour. À garder en tête pour l'agrégation
  SIM2 (2,17 Go au plus) et pour FYRE à la demande.

Paralléliser ne sert qu'avec des cœurs. Sur 2 cœurs, le sémaphore de
calcul actuel est la bonne réponse.

## 9. Les étapes

1. [x] Lire card-api et relever son couplage à Hub'Eau (l'état des lieux).
2. [x] Prototyper la lecture de FYRE, mesurer, construire ses codes.
3. [x] Prototyper SIM2 agrégé, mesurer.
4. [x] Écrire le format du magasin pour les deux (`scripts/build_store.py`)
       et un lecteur commun qui rend ce que `pipeline.chroniques` attend
       (`scripts/store.py`), éprouvés de bout en bout par
       `scripts/demo_store.py` : QA par membre sur FYRE, et QR_ratio, qui
       joint le débit de FYRE et la pluie de SIM2 agrégé.
5. [x] Essayer, sur une branche de card-api, la notion de source et le
       paramètre `source`, avec le lecteur du lab (section 6 bis).
6. [ ] Faire relire les choix scientifiques (`dev/decisions.md`) par des
       chercheurs de référence.
7. [ ] Décider avec Lou ce qui entre dans card-api, et dans quel ordre.
