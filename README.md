# card-api-lab

Un laboratoire pour savoir si [card-api](../card-api/), le service web des
fiches CARD sur les débits Hub'Eau, peut servir les mêmes indicateurs sur
d'autres jeux de données, et à quel prix. Les premiers sont FYRE Hydro, une
réanalyse de débits en ensemble sur 662 bassins (1871-2012), et SIM2
(SAFRAN) moyenné sur les bassins des stations d'après les contours
d'Explore2.

**Statut : exploratoire.** Rien ici n'est servi en production, et card-api
n'est pas modifié d'ici. Le lab prototype, mesure et propose. Ce qui en
sortira pour card-api se décidera avec son auteur, version par version.

## Où lire quoi

```
ROADMAP.md                              ce qui reste, et les questions ouvertes
dev/plans/2026-12-04_architecture.md    la forme proposée, et pourquoi
dev/plans/2026-12-06_data-model.md      la forme des données, de la source au calcul
dev/plans/2026-12-04_fyre.md            FYRE Hydro : la donnée, les mesures
dev/plans/2026-12-04_safran-bv.md       SIM2 agrégé : la méthode, les mesures
dev/audits/2026-12-04_card-api-coupling.md   ce que card-api suppose de Hub'Eau
dev/decisions.md                        les choix du lab, avec leur raison
dev/references.md                       les sources lues
dev/fyre-questions.md                   brouillon de courrier aux auteurs de FYRE
tables/fyre_codes.csv                   les codes FYRE résolus en Hydro3
```

## Refaire les mesures

Tout passe par le `Makefile` : `make` liste les cibles.

```bash
make venv          # .python_env, avec card et stase depuis les dossiers voisins
make fetch         # FYRE Hydro et les données Explore2 (environ 3,8 Go)
make fetch-sim2    # quatre variables SIM2 depuis safran-fairy (environ 1 Go)
make fyre          # FYRE réécrit par station, ses codes, son unité, les mesures
make sim2          # poids des mailles, moyennes sur les 3 911 bassins, contrôle
make store         # le magasin commun des deux sources (store/)
make demo          # une station lue dans les deux sources, QA et QR_ratio
make measure-long  # ce que coûterait un format long, sur FYRE et SIM2
```

Les données vont dans `data/` et `store/`, que git ignore. Les scripts n'utilisent que
des sources publiques : Recherche Data Gouv, le stockage public de
safran-fairy, l'API de Hub'Eau.

## Les données et leurs licences

| jeu                          | identifiant          | licence         |
|------------------------------|----------------------|-----------------|
| FYRE Hydro                   | doi:10.57745/AKAFYC  | CC BY-SA 4.0    |
| Contours Explore2            | doi:10.57745/ZZH1YY  | Etalab 2.0      |
| Points de simulation Explore2| doi:10.57745/UTKWR5  | Etalab 2.0      |
| SIM2, par safran-fairy       | Météo-France         | Etalab 2.0      |

La licence affichée par le dépôt de FYRE Hydro, CC BY-SA 4.0, n'est pas
celle voulue pour ces données publiques (`dev/decisions.md`).

## Licence

GPL-3.0-or-later (`LICENSE`), comme card-api, dont le lab prépare les
évolutions.
