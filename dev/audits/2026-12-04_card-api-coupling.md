# Ce que card-api suppose de Hub'Eau

> **Statut : état des lieux du 2026-12-04, figé.** Lu sur card-api au
> commit `a6e0341` (1.0.0 taguée, non déployée), sans rien y changer. Il
> dit où le service suppose qu'il n'y a qu'une source, des débits
> journaliers Hub'Eau, et ce qui n'en dépend pas. Ce qui en sort part dans
> `ROADMAP.md` et `dev/plans/2026-12-04_architecture.md`. Les numéros de
> ligne valent pour ce commit.

## Ce qui ne dépend pas de la source

La plus grande partie du service. C'est ce qui permet d'espérer que son
cœur change peu.

- Les appels à card et à stase (`pipeline._extrait`, `card.trend`), le
  second étage de cache et son découpage par station, les deux portes
  (réponse immédiate et file) et leur contrat commun.
- La file, les quotas, les clés, le journal d'usage, `make stats`.
- Les représentations (JSON, CSV à lignes `#`, figures), `serialize.py`,
  la règle "une représentation, une URL".
- L'identité du calcul (`versions()`), les SWHID des fiches.

## Où la source est supposée

| endroit                                  | ce qui est supposé                                                  |
|------------------------------------------|---------------------------------------------------------------------|
| `pipeline.py:69` `SOURCE`                | une phrase fixe, Hub'Eau, QmnJ en m³/s                              |
| `pipeline.py:295` `rights()`             | des droits fixes, Licence Ouverte                                   |
| `pipeline.py:96` `START_DEFAUT`          | 1968, borne du protocole MAKAHO pour le réseau Hub'Eau              |
| `pipeline.py:514` dans `chroniques()`    | l'unique appel de lecture, `hubeau.fetch_chronicle`                 |
| `pipeline.py:580`, `:763`, `:832`        | l'empreinte vient de `hubeau` (pied du fichier, combinaison)        |
| `pipeline.py:333` `stations_meta()`      | le référentiel est celui de Hub'Eau (`REFERENTIAL_FIELDS`)          |
| `pipeline.py:204` `cle_serie()`          | une série = (station, empreinte, fiche...), sans source ni membre   |
| `pipeline.py:678`, `:688`                | la colonne d'identifiant s'appelle `code_station`, une seule        |
| `main.py:1002` `_check_cards_q`          | seules les fiches à entrée `Q` sont acceptées                       |
| `main.py:958`                            | `/v1/stations` relaie la recherche de Hub'Eau                       |
| `main.py:1073` `_tient_en_direct`        | le coût se compte en stations à télécharger et stations × fiches    |
| `main.py:1511`, `:1567`, `:1833`         | la seule panne de source connue est `HubEauIndisponible`            |
| `cache.py:207`, `:216`, `:238`           | une copie par code de station et par famille, sans nom de source    |
| `cache.py:129` `MAX_AGE_DAYS`            | toute donnée vieillit et se relit (`max_age`)                       |
| `cache.py:526` `_COLONNES`               | une chronique a trois colonnes, `code_station, date, Q`             |
| `pool.py:135` `_renouvellements`         | le pool relit chaque famille chez Hub'Eau                           |
| `jobs.py:76-79` `SYNC_*`                 | des seuils réglés sur des séries de ~55 ans, une par station        |
| `hubeau.py:55` `_STATION_RE`             | un code de 4 à 12 caractères alphanumériques                        |

## Ce que chaque point deviendrait avec plusieurs sources

1. **Lire.** `chroniques()` est le seul endroit qui lit. Une source qui
   rend une chronique entière et son empreinte suffirait à le généraliser.
   C'est le point le plus favorable : la règle "la chaîne n'est écrite
   qu'une fois" a déjà concentré la lecture.
2. **Ranger.** Le cache range par code seul. Deux sources qui servent la
   même station (Hub'Eau et FYRE sur `A1050310`, par exemple) écriraient au
   même endroit. La source doit entrer dans le chemin des copies et dans
   la clé des séries (`cle_serie`, dont la règle dit "dans le doute, on
   ajoute").
3. **Vieillir.** `max_age` et le pool supposent une donnée qui bouge
   n'importe quand. Il en existe trois sortes :
   - vivante (Hub'Eau), qui se relit
   - figée (FYRE), qui ne se relit jamais
   - à fin révisée (SAFRAN agrégé, dont Météo-France révise les quatre
     dernières années deux fois par mois), qui change quand son
     producteur la republie.
4. **Dire.** `SOURCE`, `rights()` et le référentiel deviennent des
   propriétés de la source. FYRE est sous CC BY-SA 4.0, une licence qui
   impose de redistribuer sous la même licence : `rights()` ne peut plus
   être une constante.
5. **Accepter.** `_check_cards_q` devient "les entrées de la fiche sont
   fournies par la source", ou par plusieurs sources jointes (les fiches
   `Q, R` ou `Q_obs, Q_sim`).
6. **Identifier.** Une série d'ensemble a deux identifiants (station,
   membre). Le second étage de cache, l'extraction groupée et la clé
   supposent un seul identifiant. stase ne réunit pas encore plusieurs
   colonnes à l'extraction : message du 2026-12-04 dans le dépôt de stase.
7. **Compter.** Les seuils de bascule en file comptent des stations. Une
   station FYRE pèse 25 séries de 142 ans, soit environ 65 stations
   Hub'Eau de 55 ans (`dev/plans/2026-12-04_fyre.md`). Le coût devrait se
   compter en années de série.
8. **Précalculer.** La clé du second étage porte l'instant de
   construction de l'image (`BUILD_ID`, `pipeline.py:180`). Des séries
   précalculées ailleurs, pour une source figée, n'y seraient jamais
   trouvées. C'est voulu pour Hub'Eau. Il faudrait une autre identité
   pour un produit calculé hors du service.

## Lecture

Le couplage est concentré et nommé. La frontière tracée le 2026-12-02 (le
cache et le pool par familles, `card-api/dev/decisions.md`) tient : d'un
côté la donnée source, de l'autre le calcul. Ce qui manque est une notion
de **source** au-dessus des familles, qui porterait son nom, ses droits,
ses variables, sa sorte de fraîcheur et son référentiel.
