# La forme des données, de la source au calcul

> **Statut : en cours, ouvert le 2026-12-06.** La question que Lou a
> rouverte le 2026-12-06 : quelle forme donner aux données entre les
> sources et les calculs, pour brancher n'importe quelle source, garder
> des modules autoportants et FAIR, et calculer avec le moins de
> reformatage possible. Ce fichier réunit ce que Lou pressent, ce que
> disent les normes, une mesure, et une lecture à discuter. Il reprend
> la section 5 de `2026-12-04_architecture.md` (le magasin), qu'il
> remplace. La direction est validée par Lou le 2026-12-06 et écrite
> dans `dev/decisions.md` ; ce fichier garde le raisonnement, ce qui
> reste ouvert (section 6) et l'ordre des chantiers (section 7).

## Les mots de ce plan

- **module** : un dépôt `get-data-*` qui rend une source FAIR et la
  publie en fichiers, ou une variante dérivée d'un jeu (SIM2 moyenné sur
  des bassins), sans calcul d'indicateur. Le lab disait "producteur" avant le
  2026-12-06, un mot que Lou trouvait trompeur.
- **profil long** : ce qu'un module publie pour que card-api le lise,
  une ligne par observation (entité, concept, procédure, date, valeur).
- **concept** : une grandeur du thésaurus de card, avec son identifiant,
  ses libellés, son unité et ses alignements.
- **pont** : la liaison d'un concept à l'entrée d'une fiche. card la
  fait.
- **source** : ce que card-api admet et sert, choisi par son paramètre
  `source` : Hub'Eau, ou un jeu publié par un module.
- **magasin** : le dossier où card-api trouve les jeux des modules
  (`CARD_API_STORE`).

## 1. Ce qui a rouvert la question

Le 2026-12-06, la proposition du lab faisait publier aux modules
`get-data-*` des séries sous les noms internes de card (`Q`, `R`, `T`),
une colonne par variable. Lou n'y est pas à l'aise, pour trois raisons :

- une donnée FAIR ne doit pas porter les notations d'un procédé de calcul
- des noms de variables en colonnes pèsent dans la gestion massive de
  données, Lou l'a vécu en reprenant card et stase
- card et stase devraient plutôt ne prendre en entrée qu'une donnée qui
  suit le standard le plus exigeant et le plus robuste : un vrai format
  long, une colonne `variable` dont les valeurs viennent d'un thésaurus.

## 2. Ce que Lou pressent (2026-12-06)

Une chaîne en quatre temps, dite avec ses doutes :

1. **Les `get-data-*`.** Des sources toutes différentes, parfois mal
   formatées, qu'on rattrape en les rendant FAIR indépendamment de tout
   calcul. Cette étape est autoportante et uniforme. Elle redistribue la
   donnée de la meilleure qualité possible, selon les standards du
   domaine et une standardisation interne, comme safran-fairy. Elle
   garde le meilleur de la donnée d'origine.
2. **Un pont par module**, un convertisseur et validateur propre à
   chaque `get-data`, entre le monde extérieur et le standard de
   variables de card. Il valide le contrat du module, et fait entrer le
   module dans le service. (Lou n'en est pas sûr.)
3. **Des programmes de données dérivées**, card et d'autres, qui
   prennent autant que possible le même format en entrée et rendent le
   même format en sortie, le plus standardisé possible.
4. **Une diffusion** par une API, selon le paramétrage du calcul, ou par
   un catalogue STAC, comme les données des modules. (Pas sûr non plus.)

Ce que Lou en tire, sans certitude : stase devrait peut-être revoir sa
gestion des données. card-api devrait peut-être rester expérimental,
sous 1.0.0, si une API plus large doit un jour englober card et d'autres
services. Et la valeur de card est la définition des variables comme
procédés, plus que comme simple thésaurus.

## 3. Ce que disent les normes (lu le 2026-12-06)

Les sources sont dans `dev/references.md`, avec ce qui a été lu en
entier et ce qui ne l'a été que par une recherche.

### 3.1 Le modèle d'observation (ISO 19156:2023, OGC 20-082r4)

Le texte est le même à l'ISO et à l'OGC. Sa définition, section 8.2 :

> "An Observation shall be defined as an act carried out by an Observer
> to determine the value of an ObservableProperty of an object
> (featureOfInterest) by using an ObservingProcedure; the value is
> provided as the result."

Une observation a exactement une grandeur observée (`observedProperty`),
une procédure (`observingProcedure`), un résultat, un temps du
phénomène (`phenomenonTime`) et un temps du résultat (`resultTime`), et
au moins une entité observée (`featureOfInterest`). L'unité est
obligatoire si le résultat est une mesure. Trois passages comptent pour
nous :

- **Une simulation est une observation.** "the terms 'observation',
  'interpretation', 'forecast' and 'simulation' do correspond to this
  definition". Pour une simulation, `phenomenonTime` est la date que le
  résultat décrit, `resultTime` celle du calcul (exemple 5).
- **Un calcul est une procédure.** La procédure est "a workflow,
  protocol, plan, algorithm, or computational method specifying how to
  make an observation". Elle peut décrire "the algorithms behind
  simulators or models used to generate a result from other inputs".
- **Une observation peut renvoyer à d'autres** (`relatedObservation`),
  ce qui relie un résultat dérivé aux données dont il vient.

C'est un modèle conceptuel, pas un format de fichier. Le W3C et l'OGC
en tiennent la version en ontologie (SOSA : `hasFeatureOfInterest`,
`observedProperty`, `usedProcedure`, `phenomenonTime`, `resultTime`,
`hasResult`).

### 3.2 Les noms des grandeurs

- **Les noms standard CF** (table version 95, 2026-09-16), le vocabulaire
  des fichiers NetCDF du climat. Nos grandeurs y sont :

  | grandeur     | nom standard CF                             | unité canonique |
  |--------------|---------------------------------------------|-----------------|
  | débit        | `water_volume_transport_in_river_channel`   | m3 s-1          |
  | pluie        | `lwe_thickness_of_precipitation_amount`     | m               |
  | pluie, neige | `rainfall_amount`, `snowfall_amount`        | kg m-2          |
  | température  | `air_temperature`                           | K               |
  | ETP          | `water_potential_evapotranspiration_amount` | kg m-2          |

  Une variable peut être dans une unité "physically equivalent (not
  necessarily identical)" à l'unité canonique (conventions CF 1.12,
  section 3.3) : des °C pour `air_temperature`, des mm pour une lame de
  pluie. Les mm d'ETP demandent de vérifier qu'un nom en lame d'eau
  existe. La façon dont une valeur a été agrégée (une moyenne
  journalière, un cumul) se dit à part, par `cell_methods` (section 7.3).
  C'est une description légère d'un procédé, bien plus pauvre qu'une
  fiche de card.
- **Le Sandre**, le référentiel français des données sur l'eau. Hub'Eau
  en reprend les codes : `QmnJ` pour le débit moyen journalier. Hub'Eau
  sert d'ailleurs déjà un format long (`code_station`, `date_obs_elab`,
  `resultat_obs_elab`, `grandeur_hydro_elab`), que card-api remet en
  colonne `Q` en convertissant des L/s en m³/s
  (`card-api/src/card_api/hubeau.py`, lignes 196 à 241). Les adresses
  stables des codes du Sandre restent à vérifier.
- **I-ADOPT** (recommandation de la RDA, 2022) décompose une variable en
  la propriété, l'objet, le milieu et le contexte, chacun pris dans un
  vocabulaire existant. Il laisse de côté les unités et les méthodes.
- **ODM2** (Horsburgh et al., 2016) est un modèle relationnel pour les
  observations ponctuelles en sciences de la Terre, tiré du modèle
  d'observation, avec ses vocabulaires contrôlés. Il sert dans la
  communauté hydrologique américaine (CUAHSI).

### 3.3 Les encodages et les API

- **CF, géométries d'échantillonnage discrètes** : des séries par station
  dans un NetCDF (`featureType = "timeSeries"`, un identifiant de série
  marqué `cf_role = "timeseries_id"`). La forme "contiguous ragged
  array" range les séries bout à bout, ce qui s'approche d'un format
  long.
- **SensorThings API** (OGC, version 1.1, une version 2.0 soumise aux
  commentaires de décembre 2025 à janvier 2026, alignée sur la révision
  du modèle d'observation) : une API d'observations. Une `Datastream`
  y est une série : une entité, une grandeur, un capteur ou une
  procédure.
- **OGC API EDR** (version 1.2, document 19-086r9) : une API pour lire
  des données environnementales en un point, une zone ou une station,
  qui répond en CoverageJSON.
- **STAC** décrit et catalogue des fichiers. safran-fairy et le
  riverly-data-lake s'en servent déjà.
- **Data Package** (Frictionless) décrit des tables. Deux `get-data` s'en
  servent, sans que ce soit un choix établi (Lou, 2026-12-06).

Aucune de ces normes n'impose un format de fichier pour des séries
tabulaires en format long. Un Parquet long, une ligne par observation,
est une façon libre d'écrire le modèle.

## 4. Ce que coûte un format long (mesure du 2026-12-06)

`scripts/measure_long_format.py`, sur le poste de travail, page cache
chaude, médianes de cinq lectures. Format long : `entity`, `property`,
`procedure`, `date`, `value`, les colonnes de texte encodées par
dictionnaire. Échantillon tiré avec une graine fixe : 10 stations FYRE
(25 membres, 1871-2012), 50 bassins SIM2 (5 variables, 1958-2026).

| mesure                                     | FYRE (10)      | SIM2 (50)      |
|--------------------------------------------|----------------|----------------|
| lignes en format long                      | 12 966 250     | 6 240 250      |
| disque, large puis long                    | 41,4 / 41,5 Mo | 15,9 / 16,0 Mo |
| lire une entité, large puis long           | 11 / 45 ms     | 5 / 9 ms       |
| du long vers l'entrée actuelle de card     | 2 ms           | 28 ms          |
| lire une entité dans un seul fichier long  | 74 à 113 ms    | 22 à 42 ms     |

La dernière ligne varie d'un passage à l'autre (deux passages, la
seconde valeur avec les colonnes de texte lues en catégories).

**Ce que cela dit.**

- **Le disque ne change pas.** Le texte répété se compresse presque à
  rien.
- **Pour FYRE, le format ne compte pas** : 45 ms de lecture, contre 0,7
  à 11 s de calcul par station (`2026-12-04_fyre.md`, section 3).
- **Pour SIM2, remettre les variables en colonnes coûte autant qu'une
  fiche simple** : 28 ms, quand card calcule RA en 4,5 s sur 200 bassins,
  environ 22 ms par bassin (`2026-12-04_safran-bv.md`, section 3). Ce
  coût disparaît si card et stase calculent directement sur le format
  long, ce que Lou envisage.
- **Un seul fichier long peut servir tout un jeu** : une entité s'y lit
  en quelques dizaines de millisecondes, filtrée à la lecture. Le
  fichier par station n'est plus une nécessité.

## 5. Une lecture d'ensemble, à discuter

**L'intuition de Lou est celle du modèle d'observation.** Une valeur de
FYRE, une moyenne SIM2 sur un bassin et un QMNA calculé par card sont
toutes des observations au sens de l'ISO 19156 : une entité, une
grandeur, une procédure, un temps, un résultat. Entrées et sorties de
card ont donc la même forme, ce que Lou demande au point 3.

**La valeur de card trouve sa place exacte.** Dans ce modèle, une fiche
de card est une procédure, "a computational method specifying how to
make an observation", citable par son SWHID. card n'est pas un
thésaurus de variables : c'est un catalogue de procédures. Les noms
courts de card (`Q`, `R`) restent les siens, dans ses fiches. Ce que les
modules publient est nommé dans un vocabulaire public (CF, le Sandre),
et une table de correspondance relie les deux.

Les quatre temps de Lou, lus dans ce modèle :

| temps (Lou)            | dans le modèle d'observation                         | exemple                                  |
|------------------------|------------------------------------------------------|------------------------------------------|
| 1. `get-data-*`        | des observations, nommées dans un vocabulaire public | FYRE, débit, membre 7, 1950-01-01        |
| 2. le pont             | grandeur publique vers entrée de card, et contrôle   | débit CF en moyenne journalière vers `Q` |
| 3. card et les autres  | des observations dérivées, la fiche en procédure     | QMNA 1976 à A1050310, par la fiche QMNA  |
| 4. la diffusion        | les mêmes observations, servies ou cataloguées       | card-api, un catalogue STAC              |

Les trois sortes de fraîcheur (`2026-12-04_architecture.md`, section 3)
ne changent pas : elles disent quand une source change, pas sa forme.

**Ce que cela impliquerait**, si la direction est prise. Rien n'est à
corriger d'ici, chaque projet recevrait un message.

- **stase** calculerait sur un format long. Aujourd'hui, il devine le
  rôle de chaque colonne par élimination, la date, l'identifiant, les
  valeurs (`_detect_columns`, `stase/src/stase/extraction.py`, ligne
  277).
- **card** déclarerait ses entrées aussi par une grandeur publique et un
  `cell_methods`, à côté de ses noms courts, et décrirait ses sorties
  comme des observations.
- **Les modules** écriraient chacun le même profil long, sans dépendre
  de card.
- **card-api.** Son contrat 1.0.0 est l'API documentée (routes, JSON,
  CSV), pas son format interne : changer le format interne ne le rompt
  pas. Une API plus large pourrait un jour l'englober sous une autre
  adresse ou une `/v2`. Rien n'oblige donc à redescendre sous 1.0.0, et
  Lou en est d'accord (2026-12-06).

## 6. Les réponses de Lou, et ce qu'elles donnent (2026-12-06)

1. **Le vocabulaire : notre thésaurus interne complet, aligné là où on
   peut, les alignements en métadonnées secondaires** (Lou). C'est déjà
   la doctrine de card : "card se lit seul", "Un alignement est additif,
   jamais porteur" (`card/dev/plans/2026-08-14_self-sufficiency.md`). Et
   card aligne déjà ses entrées, propriété et objet au sens d'I-ADOPT,
   sur Theia/OZCAR et sur CF (`card/src/card/alignments.yaml`, section
   `inputs` : `Q`, `R`, `T`, `ETP`...). Ce qui manque pour que d'autres
   projets le citent : des identifiants stables (la base d'URI n'est pas
   publiée, `card/dev/plans/2026-08-14_thesaurus.md`) et des unités
   lisibles par une machine (UCUM, différé dans `card/ROADMAP.md`).
   Deux écarts relevés au passage, pour card : `R` est aligné sur
   `precipitation_amount` (kg m-2) alors que card l'exprime en mm, ce qui
   correspond à `lwe_thickness_of_precipitation_amount` (m), et `ETP` sur
   `water_potential_evaporation_amount` alors que la table CF 95 a
   `water_potential_evapotranspiration_amount`, dont la définition est
   celle de l'ETP.
2. **La description d'un jeu : on peut cumuler, et cela dépend des
   données** (Lou). Proposition : une seule source de métadonnées par
   jeu, d'où les autres descriptions (STAC, attributs CF, Data Package)
   sont produites. La règle "une information à un seul endroit" s'y
   applique.
3. **Des fichiers Parquet en sortie de chaque module.** Ce n'est pas un
   refus de principe d'une base de données (Lou), c'est la crainte d'un
   tank comme TimescaleDB, et une raison à part entière : un fichier se
   transmet, s'ouvre et se cite, ce qui rend la sortie d'un module
   communicable à des humains. Un Parquet long se lit déjà avec pyarrow,
   que card-api emploie, et se filtre à la lecture (mesure 4). DuckDB
   n'est pas un serveur mais une bibliothèque qui tourne dans le
   programme qui l'appelle, comme SQLite. Il lit les mêmes fichiers, et
   peut venir plus tard sans migration, si des requêtes à travers les
   entités le demandent. Un fichier par entité ou par jeu : à mesurer
   sur la VM.
4. **Le pont : le thésaurus est le pont, et c'est card qui le fait.**
   Proposition du lab, corrigée le même jour par une question de Lou
   (card devient-il une boîte trop grande, ou est-il le pont ?). Si
   chaque module écrit dans sa colonne `variable` l'identifiant d'un
   concept, et si chaque fiche déclare ses entrées par concept, relier
   une donnée à une entrée n'a plus de code propre à un module. Cette
   liaison revient à card, pas à card-api : card traduit déjà une fiche
   en appels à stase, et connaît ses entrées (`inputs.yaml`,
   `alignments.yaml`). Aujourd'hui il les apparie par nom de colonne, ou
   d'office quand une seule colonne numérique répond à une seule entrée
   (`_check_input_vars`, `card/src/card/extraction.py`, ligne 422). C'est
   ce qui fait refuser à card-api les fiches dont l'entrée n'est pas `Q`
   (`card-api/CLAUDE.md`, "Règles propres au service"). Par concept,
   l'appariement devient exact. card remet en colonnes pour stase tant
   que stase ne lit pas le format long (28 ms par bassin SIM2, mesure 3).

   Le partage qui en sort :
   - card-api admet une source : manifeste, licence, fraîcheur, profil
     long
   - card lie les données aux entrées d'une fiche, contrôle concept et
     unité, et appelle stase
   - stase calcule, sans rien savoir de l'hydrologie.

   Ce qui distingue `Q_obs` de `Q_sim` n'est pas la grandeur mais la
   procédure (observée ou simulée), une colonne du format long. Une
   demande qui joint deux sources dit quelle source remplit quelle
   entrée. Un module qui ne sait pas s'exprimer dans le thésaurus se
   corrige dans le module.

   **La limite de card.** Son thésaurus couvre ce que ses fiches
   prennent et produisent, rien de plus. Une grandeur qu'un module
   publie et qu'aucune fiche n'emploie (les modalités d'écoulement
   d'ONDE, les niveaux de restriction de VigiEau) se nomme dans un
   vocabulaire extérieur ou dans celui du module. Ce repère tombe si
   plusieurs services, et pas seulement card, ont besoin d'un
   vocabulaire commun des grandeurs : il aurait alors sa propre place.
5. **L'API** : celle des données dérivées, card-api, la "méta-API" de
   card. Les données des modules se diffusent autrement, en fichiers
   avec un catalogue STAC sur le data lake, comme safran-fairy le fait.

## 7. Ce qui bloque, et dans quel ordre

**Un seul vrai blocage** : des identifiants stables pour le thésaurus de
card. Un module ne peut pas citer un concept dont l'adresse changera. La
décision est prise (Lou, 2026-12-06) : une base d'adresses propre à
card, alignée sur Theia/OZCAR sans en dépendre. Reste à la mettre en
œuvre dans card. Tout le reste peut avancer en parallèle, chacun dans
son projet.

| ordre | chantier                                               | où               | bloque                       |
|-------|--------------------------------------------------------|------------------|------------------------------|
| 1     | identifiants stables, unités UCUM, entrées par concept | card             | les modules                  |
| 2     | profil long et description commune des modules         | les `get-data-*` | le prototype                 |
| 3     | un module FYRE ou SIM2 au profil long                  | le lab           | la décision                  |
| 4     | stase lit le format long                               | stase            | rien, card remet en colonnes |
| -     | la table de correspondance des codes                   | le lab           | rien, indépendante           |

## 8. Les étapes

1. [x] Lire le modèle d'observation, CF, SensorThings, EDR, I-ADOPT,
       ODM2 (`dev/references.md`).
2. [x] Mesurer le format long sur FYRE et SIM2.
3. [x] Discuter cette lecture avec Lou (2026-12-06, section 6).
4. [x] Le pont par le thésaurus, porté par card : validé par Lou le
       2026-12-06.
5. [x] Les messages à card (identifiants stables, UCUM, les deux écarts
       CF, les entrées liées par concept sur un format long) et à stase
       (le format long en entrée).
6. [ ] Prototyper un module au profil long, lu par le lab tel que card
       le lirait, sans refaire card ici.
