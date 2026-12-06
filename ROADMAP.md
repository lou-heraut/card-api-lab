> **Statut : ce qui reste à faire dans le lab, et dans quel ordre.** Les
> chantiers lourds ont leur plan daté dans `dev/plans/`, vers lequel ce
> fichier renvoie. Ce qui est fait en sort. Le lab n'a pas de versions :
> son produit, ce sont les choix qu'il prépare pour card-api.

# Feuille de route de card-api-lab (mise à jour 2026-12-06)

Mené en tâche de fond de card-api, qui passe d'abord (Lou, 2026-12-04) :
le service doit encore se stabiliser, et le lab ne lui prend ni temps ni
ressources tant qu'il n'a rien de mûr à proposer.

## 1. Planifier : la forme d'ensemble

Plan : `dev/plans/2026-12-04_architecture.md`. Fait le 2026-12-04 :
l'état des lieux du couplage de card-api à Hub'Eau, les deux prototypes
mesurés, une forme proposée (des producteurs à part, un magasin commun,
une notion de source dans card-api), ce magasin éprouvé de bout en bout
sur une fiche qui joint deux sources, et un essai dans card-api sur une
branche locale, `lab/sources` : environ 140 lignes changées dans le cœur,
tous les tests existants verts, SIM2 agrégé servi (plan, section 6 bis).
Le 2026-12-06, la forme des données a été reprise avec Lou, et une
direction prise : des modules autoportants qui publient des observations
en format long, et card qui fait le pont (`dev/decisions.md`). Le plan
`dev/plans/2026-12-06_data-model.md` porte ce qui reste ouvert et
l'ordre des chantiers, qui commence dans card.

## 2. FYRE Hydro

Plan : `dev/plans/2026-12-04_fyre.md`. Données lues, réécrites, codes
résolus, unité établie contre les observations, calcul mesuré, premier
résumé d'ensemble prototypé sur une station. Reste une mesure sur une
machine de la taille de la VM, et la généralisation du résumé une fois sa
forme relue (section 7). Les correspondances douteuses passent dans la
table générale (section 4).

## 3. SIM2 agrégé sur les bassins

Plan : `dev/plans/2026-12-04_safran-bv.md`. Poids, agrégation, contrôle et
manifeste faits, card tourne sur les séries. Reste une mesure sur la VM et
le lieu de ce module (section 6).

## 4. Une table de correspondance des codes, justifiée

Décidé avec Lou le 2026-12-06 : une table unique des codes Hydro2 vers
Hydro3, détachée de FYRE, réutilisable par tout card-api. Chaque
rapprochement porte sa confiance et, en mots, ce qui le justifie ou ce
qui fait douter. Elle part de la table d'Explore2 (doi:10.57745/UTKWR5),
une base de travail plutôt qu'une référence, et la recoupe avec le
référentiel de Hub'Eau (site, station, surface, coordonnées, nom). FYRE
s'y joint ensuite, avec ses 23 écarts de surface et ses 25 codes inconnus
(`tables/fyre_codes.csv`). Lou la relira avec d'autres experts.

À mener dans une session à part, qui ouvre son plan daté
(`dev/plans/AAAA-MM-JJ_hydro-codes.md`). Pour plus tard,
`get-data-hubeau-onde` rattache déjà ses stations aux sites
hydrométriques, une correspondance du même genre.

## 5. Ce qui attend un autre projet

- **stase** : réunir plusieurs colonnes d'identifiant à l'extraction
  (`stase/dev/messages/2026-12-04_card-api-lab.md`). Les séries d'ensemble
  en dépendent pour être calculées plusieurs stations à la fois.
- **card** : des identifiants stables pour son thésaurus, des unités
  UCUM, et la liaison des données aux entrées par concept, sur un format
  long (`card/dev/messages/2026-12-06_card-api-lab.md`). Les identifiants
  bloquent les modules au profil long.
- **stase** : accepter un format long dont les rôles sont déclarés
  (`stase/dev/messages/2026-12-06_card-api-lab.md`). Pas bloquant, card
  peut remettre en colonnes.
- **safran-fairy** : un dossier au nom littéral
  `{00_data-download,...}` sur la VM, laissé par `make install-prod`
  (`safran-fairy/dev/messages/2026-12-06_card-api-lab.md`).

## 6. Les questions à Lou

Ce que le lab n'a pas pu trancher avec confiance. La liste vit ici
jusqu'aux réponses, qui partent dans `dev/decisions.md`.

1. **SIM2 par bassin : un module ou un calcul dérivé ?** Lou décrit les
   `get-data-*` comme des sources rendues FAIR sans calcul, et les
   données dérivées comme le travail de programmes comme card. Moyenner
   SIM2 sur des bassins est un calcul, une procédure au sens de l'ISO
   19156, mais son résultat sert d'entrée à card. Où vit-il, sous quel
   nom ? Sur la VM, safran-fairy a son code dans `/opt/safran-fairy` et
   ses données dans `/var/lib/safran-fairy` (relevé par Lou le
   2026-12-06), et `/opt` n'a que 3,6 Go libres.
2. **La place de la table de correspondance** (section 4), une fois
   construite dans le lab : un jeu publié, une table de card-api, ou
   autre chose ?
3. **La base d'URI du thésaurus de card**, dans celui de Theia/OZCAR ou
   à côté. Elle se tranche dans card (message du 2026-12-06), mais c'est
   le seul blocage des modules au profil long.
4. **La version de card-api.** Lou s'est demandé s'il devait rester sous
   1.0.0, si une API plus large doit un jour l'englober. Le lab pense que
   non : le contrat 1.0.0 est l'API documentée, pas le format interne
   (`dev/plans/2026-12-06_data-model.md`, section 5). À trancher dans
   card-api.
5. **Le nom du projet et de ses composants** : une réflexion à part,
   plus tard (Lou, 2026-12-06).
6. **La branche `lab/sources`** : la pousser sur le dépôt de card-api
   sans la fusionner, pour la mettre à l'abri, ou la garder en local. Et
   le dépôt du lab, privé depuis le 2026-12-06 : le rendre public ?

## 7. Les questions aux chercheurs de référence

Lou propose de les relire ensemble d'abord, puis de poser ce qui reste
douteux à Jean-Philippe Vidal (2026-12-06). Le brouillon
`dev/fyre-questions.md` sert de base.

1. Le calcul membre par membre puis le résumé (médiane, 5-95 %, part des
   membres d'accord sur une tendance) : est-ce le bon usage des 25
   membres de FYRE Hydro, sachant que l'assimilation les tire tous vers
   les mêmes observations ?
2. **Une tendance sur FYRE Hydro a-t-elle un sens sur 1871-2012 ?** La
   réanalyse assimile les débits observés là où ils existent, et la
   dispersion des membres est plus que divisée par deux autour de la
   première observation d'une station (24 stations,
   `dev/plans/2026-12-04_fyre.md`, section 6). La série change donc de
   nature à cette date, et une tendance pourrait refléter l'arrivée des
   mesures plutôt que le climat. HydREM, la reconstruction sans
   assimilation, conviendrait-elle mieux aux tendances ?
3. Les mailles SAFRAN pondérées par la surface sur les contours
   d'Explore2 : est-ce ainsi que GRSD et SMASH recevaient leurs forçages ?
4. Les fenêtres de cumul de SIM2 (pluie de 06 à 06 UTC, température de 00
   à 00 UTC) : faut-il les réaligner pour les fiches qui croisent `R` et
   `T` ?

## 8. À long terme

- **D'abord Hub'Eau, SAFRAN et FYRE** (Lou, 2026-12-06) : une structure
  propre pour ces trois-là serait déjà un grand pas. HydroPortail
  (`get-data-hydroportail-debit-instantane`) est un défi à part :
  l'infra-journalier, que les fiches de card, toutes journalières, ne
  lisent pas (`card/src/card/inputs.yaml`).
- **Les projections d'Explore2**, par chaîne de simulation : la même
  question d'ensemble que FYRE, à plus grande échelle (des centaines de
  chaînes, plusieurs scénarios).
- **ONDE dans card-api, même simplement** (Lou, 2026-12-06). ONDE note
  une modalité d'écoulement par station et par campagne
  (`get-data-hubeau-onde`, README), là où les entrées de card sont des
  séries journalières (`card/src/card/inputs.yaml`). Il faudrait d'abord
  des fiches dans card, et un contrat pour des observations ponctuelles.
- **Les assecs selon la méthode de Tristan Jaouen** (Lou, 2026-12-04), un
  chantier à part, pas pour maintenant (Lou, 2026-12-06). Ce n'est pas
  une fiche par station mais un modèle régional : chaque jour, la
  proportion de sites ONDE sans écoulement visible ou en assec, par une
  régression logistique sur la moyenne régionale des fréquences de
  non-dépassement des débits, calée par région sur ONDE 2012-2019
  (`dev/references.md`, rapport TRACC). Il demanderait ONDE comme source,
  un découpage régional, et un calage. Une piste pour les chercheurs :
  FYRE Hydro permettrait de reconstituer ces proportions jusqu'en 1871.
