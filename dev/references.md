> **Statut : sources lues, avec les passages utiles.** Ce que le lab a lu,
> quand, et ce qu'il en a retenu. Les dépôts de Recherche Data Gouv ont été
> lus par leur API publique (`/api/datasets/:persistentId`).

# Sources du lab

## Jeux de données

**FYRE Hydro**, doi:10.57745/AKAFYC. Devers, A. et al., INRAE RiverLy.
Version 1, déposé le 2023-02-01, publié le 2026-02-04 selon les
métadonnées. Licence CC BY-SA 4.0 (dans `termsOfUse`, le champ `license`
est vide). Lu le 2026-12-04.
> "provides daily ensemble streamflow over 661 near-natural catchments of
> France over the 1871-2012 period. The reanalysis is built by
> assimilating daily discharge observations into the hydrological
> reconstructions through an offline Ensemble Square Root Filter -- a
> modified Ensemble Kalman Filter."

Le fichier compte 662 codes, dont un sans aucune valeur (`H4033010`), et
déclare `q` en mm/jour alors que ses valeurs sont des m³/s
(`dev/plans/2026-12-04_fyre.md`, sections 1 et 5). Il cite la thèse d'A.
Devers (Université Grenoble Alpes, 2019).

**Contours des entités hydrologiques de simulation**, doi:10.57745/ZZH1YY.
Strohmenger, L. et al., producteur Explore2. Licence Etalab 2.0. Lu le
2026-12-04.
> "Support SIG (.shp) des contours des entités hydrologiques de simulation
> pour les modèles d'hydrologie de surface SMASH et GRSD. Une version
> unifiée des deux différents shapefiles est aussi disponible."

**Points de simulation des modèles d'hydrologie de surface du projet
Explore2**, doi:10.57745/UTKWR5. Sauquet, É. et Héraut, L. Version 3 du
2025-08-25, licence Etalab 2.0. 3 991 points. Colonnes utiles : `code`
(Hydro3, 10 caractères, "nécessaire pour lier les métadonnées aux
données"), `code_hydro2` (Hydro2, 8 caractères), `is_reference`,
`surface_km2` et une surface par modèle (`surface_GRSD_km2`...).

**La collection Explore2** sur Recherche Data Gouv
(<https://entrepot.recherche.data.gouv.fr/dataverse/explore2>) : 230 jeux
le 2026-12-04, dont, par modèle hydrologique et par RCP, les indicateurs
des séries annuelles, des changements par horizon et par niveau de
réchauffement de la TRACC. À noter pour plus tard :
- GWDG9M, les indicateurs des 9 modèles forcés par la réanalyse SAFRAN
- YZNENQ, les couples chaîne / point jugés aberrants
- JVNHQL, la liste des indicateurs, et R6HG5X, celle des chaînes
- SO2WOV, la détection visuelle de séries non naturelles

**SIM2**, tel que publié par safran-fairy
(`../../get-data_project/safran-fairy/README.md`, lu le 2026-12-04) : un
NetCDF par variable, 9 892 mailles de 8 km en Lambert II étendu, du
1958-08-01 à avant-hier, sur le stockage du riverly-data-lake, adresse à
demander au catalogue STAC. Passages retenus :
> "Les valeurs ne sont ni corrigées ni recalculées. Elles sont
> transposées."
> "Météo-France révise les quatre dernières années deux fois par mois.
> Ce ne sont pas des retouches marginales"
> "`ETP` est désormais calculée selon Penman-Monteith FAO-56, et
> Météo-France a recalculé toute la chronique depuis 1958."

Son `dev/decisions.md` fait de la grille `resources/safran-grille_<date>.csv`
l'autorité sur les mailles, et son `INSTALL.md` place les sorties sur le
serveur dans `/var/lib/safran-fairy/04_data-output`.

## Articles et rapports

**Devers, A., Vidal, J.-P., Lauvernet, C., Vannier, O., Caillouet, L.
(2024).** 140-year daily ensemble streamflow reconstructions over 661
catchments in France. *Hydrology and Earth System Sciences*, 28,
3457-3474. doi:10.5194/hess-28-3457-2024. Lu par son résumé et ses pages
de métadonnées le 2026-12-04, pas le texte intégral. Retenu :
- GR6J forcé par les 25 membres de FYRE Climate
- deux reconstructions, HydRE et HydREM (avec l'erreur du modèle),
  déposées sous doi:10.57745/938OJU
- deux sources d'incertitude, le forçage climatique (les 25 membres) et
  l'erreur de mesure des débits
- que FYRE Hydro assimile les observations dans HydREM ne vient pas de
  l'article mais d'une recherche en ligne (résumé d'une présentation de
  2019) : à confirmer.

**À lire en entier** avant de critiquer le choix des membres.

**Sauquet, É., Jaouen, T., Benoit, L., Héraut, L. (2026).** Évolution des
assecs selon les niveaux de réchauffement de la TRACC. Rapport Explore2,
doi:10.57745/1BCRLR. Lu le 2026-12-04, sections 3.1 et 3.4. La méthode :
> "estimer pour une région donnée et pour un jour j donné, la proportion
> PropAssec, qui est définie comme la proportion de sites ONDE du secteur
> d'intérêt présentant soit un "écoulement non visible", soit un
> "assec"."
> "L'indicateur IH du jour j est ensuite obtenu comme la moyenne régionale
> de l'ensemble des fréquences empiriques de non dépassement des débits
> calculées sur une fenêtre de sept jours [j-6 ; j]."

puis une régression logistique logit(PropAssec) = α × IH + β, calée par
région sur les 3 248 sites ONDE de 2012 à 2019.

**Jaouen, T., Benoit, L., Héraut, L., Sauquet, É. (2025).** Will rivers
become more intermittent in France? Learning from an extended set of
hydrological projections. *Hydrology and Earth System Sciences*, 29(15),
3629-3671. doi:10.5194/hess-29-3629-2025. Cité par le rapport TRACC pour
le calage et la validation. Pas encore lu.

## Code d'autres projets

- `EXstat/R/process_extraction.R`, lignes 273 à 277 : plusieurs colonnes
  texte réunies en un identifiant par `tidyr::unite`.
- `stase/src/stase/extraction.py`, lignes 296 à 298 (une seule colonne
  d'identifiant gardée) et `stase/src/stase/trend.py`, lignes 378 à 385
  (plusieurs réunies par `_ID_SEP`).
- `MEANDRE/app.py`, ligne 263 : la médiane, date par date, des séries de
  changement des modèles hydrologiques d'un narratif.
- card-api au commit `a6e0341` : `dev/audits/2026-12-04_card-api-coupling.md`.
