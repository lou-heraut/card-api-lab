> **Statut : repères en vigueur.** Les choix du lab, chacun avec sa date et
> sa raison. On les suit tant qu'ils servent, et leur raison dit quand l'un
> d'eux ne tient plus. Ceux marqués **choix d'essai** attendent la relecture
> de chercheurs de référence : ils sont faits pour être critiqués.
> Le raisonnement de l'architecture, et ce qui en reste ouvert, est
> dans `dev/plans/2026-12-04_architecture.md` et
> `dev/plans/2026-12-06_data-model.md`.

# Repères de card-api-lab

## Le lab est à côté de card-api, et n'y touche pas (2026-12-04)

Demandé par Lou : card-api est en 1.0.0, sa forme est précieuse, et
l'exploration ne doit ni le casser ni l'alourdir. Le lab vit donc dans
son propre dossier, avec son propre dépôt git. card-api ne reçoit qu'un
renvoi d'une ligne dans sa feuille de route.

Ce que le lab relève comme manquant à un autre projet (card-api, card,
stase, safran-fairy) part en message dans le `dev/messages/` de ce projet,
avec les faits, leur source et des pistes, sans rien corriger d'ici.

## Ne pas compenser ici ce qui revient à stase ou à card (2026-12-04)

Demandé par Lou. Exemple : l'extraction de stase ne réunit pas plusieurs
colonnes d'identifiant, ce que faisait EXstat en R. Le lab ne fabrique pas
d'identifiant composé pour contourner. Il le signale à stase (message du
2026-12-04) et mesure en attendant avec ce qui existe : une station à la
fois, le membre comme seul identifiant. Un contournement ici
deviendrait une seconde implémentation, et les deux divergeraient.

## FYRE est réécrit une fois, un fichier Parquet par station (2026-12-04)

La donnée est figée (version 1, 1871-2012). La raison n'est **pas la
vitesse** : le NetCDF publié range déjà les blocs d'une station côte à
côte, et une station s'y lit en 19 ms contre 13 ms en Parquet
(`dev/plans/2026-12-04_fyre.md`, section 2). Les raisons sont :

- l'uniformité avec le cache de card-api (Parquet, une copie par
  station) et avec SIM2 agrégé, pour un seul lecteur
- aucune dépendance nouvelle pour le service (pyarrow y est déjà, h5py
  non), et des fichiers indépendants, lus sans le verrou global de HDF5
- la place : 2,73 Go au lieu de 3,7.

Le fichier garde les valeurs exactes de la source (float32), vérifiées
égales au NetCDF, NaN compris. Ce repère tombe si le calcul à
la demande se révèle inutile (tout précalculé) : le service ne lirait
alors plus que des séries.

## Le `q` de FYRE se lit en m³/s, contre l'attribut du fichier (2026-12-04)

Le fichier déclare des mm/jour. Comparé au débit observé par Hub'Eau sur
28 stations de 64 à 3 580 km², `q` lu tel quel vaut 0,992 fois
l'observation en médiane (de 0,945 à 1,036 sur 90 % des stations), alors
que lu en mm/jour et converti, l'écart grandit avec la surface jusqu'à un
facteur 28 (`dev/plans/2026-12-04_fyre.md`, section 5,
`scripts/check_fyre_units.py`). Le lab lit donc des m³/s, et le dit dans le
manifeste de la source.

Une première version convertissait d'après l'attribut. C'est un calcul
croisé (QR_ratio, débit de FYRE sur pluie de SIM2) qui a donné un
coefficient d'écoulement de 2,4 et l'a fait voir. Leçon tenue pour la
suite : **une unité déclarée se vérifie contre une observation** avant de
servir. Ce repère tombe si les auteurs disent autre chose, ou si une
version 2 corrige l'attribut.

## Un ensemble se calcule membre par membre, puis se résume (2026-12-04, choix d'essai)

Pour FYRE (25 membres) comme, plus tard, pour les chaînes d'Explore2 :
chaque fiche se calcule sur chaque membre, et l'ensemble se résume
**après** le calcul, jamais avant. Les raisons :

- **Les indicateurs ne sont pas linéaires.** Le VCN10, le QMNA ou le QJXA
  d'une moyenne d'ensemble ne sont pas la moyenne des VCN10. La moyenne
  d'ensemble est plus lisse que chacun des membres : elle sous-estime les
  extrêmes et la variabilité d'une année à l'autre, ce que mesurent
  justement les fiches d'étiage et de crue.
- **Les membres portent l'incertitude.** Dans les reconstructions dont
  part FYRE, ils représentent l'incertitude du forçage climatique (les 25
  membres de FYRE Climate), celle des mesures de débit et, pour HydREM,
  l'erreur du modèle (Devers et al., HESS, 2024). Les fondre avant le
  calcul ferait disparaître ce que l'ensemble a coûté à produire.
- **C'est la pratique d'Explore2.** Les indicateurs y sont publiés par
  chaîne de simulation (la collection Explore2 sur Recherche Data Gouv).
  MEANDRE résume après coup : pour un narratif, la médiane, date par date,
  des séries de changement de ses modèles hydrologiques
  (`MEANDRE/app.py`, ligne 263).

Le résumé proposé, à discuter : la médiane des membres, l'intervalle de
5 à 95 % entre membres, et pour une tendance, la part des membres dont la
tendance est significative dans chaque sens.

**Une limite propre à une réanalyse**, relevée à la relecture : après
l'assimilation, les membres sont tous tirés vers les mêmes observations.
Leur dispersion se resserre là et quand des observations existent, et
reste large ailleurs. La part des membres d'accord sur une tendance n'est
donc pas une probabilité, et une dispersion étroite n'est pas une
certitude sur le débit, seulement le signe que l'observation l'a fixé.

Ce repère tombe si les chercheurs consultés préfèrent un autre résumé,
une sélection de membres, ou une autre source pour les tendances (la
reconstruction HydREM, sans assimilation, `ROADMAP.md`).

## SIM2 agrégé : moyenne pondérée par la surface, sur la partie couverte (2026-12-04, choix d'essai)

Le poids d'une maille dans un bassin est la surface de leur intersection,
rapportée à la surface du bassin couverte par le domaine SAFRAN. La partie
hors du domaine (étranger, mer) est mesurée et publiée (`coverage`), pas
extrapolée : trois bassins seulement sont couverts à moins de 99 %.

Les mailles sont celles de la grille de référence de safran-fairy, et non
d'un shapefile, parce que son `dev/decisions.md` en fait l'autorité. Les
contours sont reprojetés en Lambert II étendu, le système de la grille,
pour que les mailles restent des carrés exacts.

Ce repère tombe si les modèles d'Explore2 agrégeaient autrement et qu'on
veut retrouver leurs forçages.

## SIM2 agrégé se refait en entier à chaque republication (2026-12-04)

Mesuré sur le poste : 40 s pour tout, 3 s pour les quatre dernières
années, celles que Météo-France révise. Le gain de la mise à jour partielle
ne paie pas sa complexité (deux chemins, un raccord à vérifier). Ce repère
tombe si le tout dépasse quelques minutes sur la VM.

## Les codes FYRE : la table d'Explore2 d'abord, aucun choix à la place d'un hydrologue (2026-12-04)

`scripts/fyre_codes.py` résout un code Hydro2 de FYRE par la table
d'Explore2 (doi:10.57745/UTKWR5), une correspondance établie à la main,
puis par le référentiel des sites de Hub'Eau. Un site à plusieurs stations
n'est pas tranché : choisir serait un arbitrage hydrologique, la règle
même de card-api pour les sites ambigus (`hubeau.SiteAmbigu`).

La surface sert de contrôle, pas encore de règle : 23 correspondances sur
594 s'écartent de plus de 10 %, et certaines désignent sans doute un autre
bassin. Avant qu'une fiche compare FYRE à Hub'Eau, ces cas doivent être
relus.

## FYRE Hydro : la licence affichée n'est pas la bonne (2026-12-06)

Lou gère le dépôt de FYRE Hydro sur Recherche Data Gouv, avec ses
auteurs principaux, Alexandre Devers et Jean-Philippe Vidal. La licence
affichée, CC BY-SA 4.0, n'est pas celle voulue pour ces données
publiques, et ses auteurs n'y feront pas obstacle (Lou, 2026-12-06). Le
code des relations entre le public et l'administration ne liste
d'ailleurs, pour les informations publiques, que la Licence Ouverte
(Etalab 2.0) et l'ODbL, toute autre licence devant être homologuée
(articles D323-2-1 et D323-2-2, d'après la page des licences de
data.gouv.fr, lue le 2026-12-06).

Le lab ne traite donc pas le partage à l'identique comme une contrainte.
Tant que le dépôt affiche CC BY-SA, c'est pourtant ce que lit qui
réutilise les données, et la correction se fait sur le dépôt lui-même.

## La forme des données : des observations en format long, et card fait le pont (2026-12-06)

Direction validée par Lou au terme d'une discussion qui a rouvert la
proposition du 2026-12-04. Le détail, ce qui reste ouvert et l'ordre des
chantiers sont dans `dev/plans/2026-12-06_data-model.md`.

- **Les modules `get-data-*` sont autoportants.** Chacun rend une source
  FAIR, sans calcul d'indicateur, et la publie en fichiers Parquet, qui
  se transmettent et se citent : la donnée reste communicable à des
  humains sans card ni card-api. Un module peut aussi publier une
  variante dérivée d'un jeu (repère suivant).
- **Ils publient des observations en format long**, une ligne par
  observation : l'entité, le concept, la procédure, la date, la valeur.
  C'est le modèle de la norme ISO 19156:2023, où un calcul est aussi une
  procédure : une fiche de card en est une.
- **Pas de notation interne de card dans une donnée publiée.** La
  grandeur est nommée par un concept du thésaurus de card, qui se lit
  seul et s'aligne là où il peut (CF, Theia/OZCAR), les alignements en
  métadonnées secondaires. `Q`, `R`, `T` restent les notations de card.
- **Le module convertit les unités** dans celle du concept, une fois, là
  où l'on connaît la source, et dit ce qu'il a converti.
- **card fait le pont** : il relie chaque concept à l'entrée d'une fiche,
  contrôle l'unité, et remet en colonnes pour stase tant que stase ne lit
  pas le format long. card-api admet une source (manifeste, licence,
  fraîcheur, profil). stase calcule.
- **Le thésaurus de card s'arrête à ce que ses fiches prennent et
  produisent.**

Les raisons : une donnée FAIR ne doit pas porter les notations d'un
procédé de calcul, et des noms de variables en colonnes pèsent dans la
gestion massive de données (Lou). Le format long ne change pas la place
sur disque et coûte quelques dizaines de millisecondes à la lecture
(`scripts/measure_long_format.py`, 2026-12-06).

Ce repère tombe si le thésaurus de card ne peut pas recevoir
d'identifiants stables, si le format long se révèle trop lent sur la VM,
ou si une conversion d'unité demande un choix scientifique qu'il
faudrait laisser à l'utilisateurice (la surface qui fait passer d'une
lame d'eau à un débit). Et la limite du thésaurus de card tombe si
plusieurs services, pas seulement card, ont besoin d'un vocabulaire
commun des grandeurs : il aurait alors sa propre place.

## Une variante d'un jeu est un module, comme la table des codes (2026-12-06)

Tranché par Lou : SIM2 moyenné sur les bassins d'Explore2 sera un module
de la famille `get-data`, une forme dérivée de SIM2. On reproduit un jeu
à partir d'une entrée qu'on a rattrapée, et on peut en produire autant
de variantes que les besoins le demandent (d'autres contours, d'autres
variables). safran-fairy reste tel quel, sans rien recalculer. La table
de correspondance des codes Hydro2 vers Hydro3 deviendra sans doute un
jeu de la famille, elle aussi, et pourra évoluer.

La frontière avec card : un module rend un jeu de données, même dérivé
(une moyenne spatiale, un changement de forme). card calcule des
indicateurs par ses fiches. Ce repère tombe si une variante demande un
calcul qui relève d'une fiche.

## Le thésaurus de card a ses propres adresses (2026-12-06)

Tranché par Lou : le thésaurus de card ne dépend pas de Theia/OZCAR. Il
a sa propre base d'adresses, et s'aligne sur Theia/OZCAR, CF ou d'autres
sans en dépendre. C'était la question ouverte de
`card/dev/plans/2026-08-14_thesaurus.md`, et le seul blocage des modules
au profil long (`dev/plans/2026-12-06_data-model.md`, section 7). La
décision revient à card, qui la reçoit par son message du 2026-12-06.

## L'API choisit la donnée par un paramètre `source` (2026-12-06)

Retenu par Lou : un paramètre `source` sur les routes existantes,
`hubeau` par défaut, et une route `/v1/sources` qui décrit chaque source.
Une fois la notion de source entrée dans card-api, ajouter une source ne
change ni les routes ni la documentation. Des routes par source feraient
grandir l'API à chaque source, et l'audit de card-api du 2026-10-11
(section 4) désigne la surface comme ce qui casse. Le paramètre sait
aussi dire une demande qui joint deux sources. Essayé sur la branche
`lab/sources` (`dev/plans/2026-12-04_architecture.md`, section 6 bis).

Ce repère tombe pour une donnée qui n'est pas une série, comme les
campagnes d'ONDE : il lui faudrait peut-être ses routes, mais par sorte
de donnée, pas par source.
