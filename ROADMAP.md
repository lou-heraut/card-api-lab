> **Statut : ce qui reste à faire dans le lab, et dans quel ordre.** Les
> chantiers lourds ont leur plan daté dans `dev/plans/`, vers lequel ce
> fichier renvoie. Ce qui est fait en sort. Le lab n'a pas de versions :
> son produit, ce sont les choix qu'il prépare pour card-api.

# Feuille de route de card-api-lab (2026-12-04)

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
Reste la décision de Lou, puis ce que l'essai ne fait pas encore.

## 2. FYRE Hydro

Plan : `dev/plans/2026-12-04_fyre.md`. Données lues, réécrites, codes
résolus, unité établie contre les observations, calcul mesuré. Reste la
relecture des correspondances douteuses, une mesure sur une machine de la
taille de la VM, et le prototype du résumé d'ensemble.

## 3. SIM2 agrégé sur les bassins

Plan : `dev/plans/2026-12-04_safran-bv.md`. Poids, agrégation, contrôle et
manifeste faits, card tourne sur les séries. Reste une mesure sur la VM et
le lieu de ce producteur.

## 4. Ce qui attend un autre projet

- **stase** : réunir plusieurs colonnes d'identifiant à l'extraction
  (`stase/dev/messages/2026-12-04_card-api-lab.md`). Les séries d'ensemble
  en dépendent pour être calculées plusieurs stations à la fois.

## 5. Les questions à Lou

Ce que le lab n'a pas pu trancher avec confiance. La liste vit ici
jusqu'aux réponses, qui partent dans `dev/decisions.md`.

1. **L'unité de FYRE.** Le fichier déclare `q` en mm/jour, les valeurs
   sont des m³/s à 1 % près des observations Hub'Eau
   (`dev/plans/2026-12-04_fyre.md`, section 5). Un brouillon de courrier
   aux auteurs (A. Devers, J.-P. Vidal) réunit cette question et quatre
   autres : `dev/fyre-questions.md`. À relire et envoyer, ou non.
2. **Les correspondances FYRE douteuses** : 23 surfaces qui s'écartent de
   plus de 10 % et 25 codes inconnus (`tables/fyre_codes.csv`). La table
   d'Explore2 (UTKWR5, co-signée par Lou) donne par exemple
   `O3471010` pour `O347000101`, 134 contre 2 677 km² : erreur de la
   table, renumérotation, ou autre chose ?
3. **La charge de 1,0 sur la VM.** `top -bn1 | head -15` et
   `ps -eo stat,comm | grep '^D'` diraient si un processus calcule ou si
   des processus attendent le disque.
4. **Où vivrait le producteur de SIM2 agrégé** : un dépôt de la famille
   `get-data-*`, safran-fairy lui-même, ou un dépôt de producteurs ?
5. **Les unités dans le magasin** : celles de card (le producteur
   convertit, ce que fait le prototype) ou celles de la source (card-api
   convertit) ?
6. **L'API** : un paramètre `source` sur les routes existantes, ou des
   routes par source ?

## 6. Les questions aux chercheurs de référence

À poser, par exemple à Jean-Philippe Vidal, avec `dev/decisions.md` sous
les yeux.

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

## 7. À long terme

- **Les projections d'Explore2**, par chaîne de simulation : la même
  question d'ensemble que FYRE, à plus grande échelle (des centaines de
  chaînes, plusieurs scénarios).
- **Les assecs selon la méthode de Tristan Jaouen** (Lou, 2026-12-04). Ce
  n'est pas une fiche par station mais un modèle régional : chaque jour,
  la proportion de sites ONDE sans écoulement visible ou en assec, par une
  régression logistique sur la moyenne régionale des fréquences de
  non-dépassement des débits, calée par région sur ONDE 2012-2019
  (`dev/references.md`, rapport TRACC). Il demanderait ONDE comme source
  (le projet voisin `get-data-hubeau-onde` la télécharge déjà), un
  découpage régional, et un calage. Une piste pour les chercheurs : FYRE
  Hydro permettrait de reconstituer ces proportions jusqu'en 1871.
