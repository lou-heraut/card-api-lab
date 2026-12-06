PY := .python_env/bin/python

.PHONY: help venv fetch fetch-sim2 fyre fyre-convert fyre-codes fyre-units fyre-measure fyre-spread sim2 sim2-weights sim2-aggregate sim2-measure store demo measure-long

help:            ## liste des cibles
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

venv:            ## crée .python_env, avec card et stase des dossiers voisins
	python3 -m venv .python_env
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -r requirements.txt -e ../../EXstat_project/stase -e ../card

fetch:           ## télécharge FYRE Hydro et les données Explore2, sommes vérifiées
	python3 scripts/fetch.py

fetch-sim2:      ## télécharge T, PRELIQ, PRENEI et ETP de SIM2 (safran-fairy)
	python3 scripts/fetch_sim2.py T PRELIQ PRENEI ETP

fyre: fyre-convert fyre-codes fyre-units fyre-measure   ## FYRE : réécriture, codes, unité, mesures

fyre-convert:    ## réécrit FYRE, un Parquet par station
	$(PY) -I scripts/convert_fyre.py

fyre-codes:      ## résout les codes FYRE en Hydro3 (tables/fyre_codes.csv)
	$(PY) -I scripts/fyre_codes.py

fyre-units:      ## compare le q de FYRE aux débits observés (Hub'Eau)
	$(PY) -I scripts/check_fyre_units.py

fyre-measure:    ## mesure rangement, exactitude, lecture et calcul sur FYRE
	$(PY) -I scripts/measure_fyre_layout.py
	$(PY) -I scripts/measure_fyre.py

fyre-spread:     ## dispersion des membres et premier résumé d'ensemble
	$(PY) -I scripts/fyre_spread.py

sim2: sim2-weights sim2-aggregate sim2-measure   ## SIM2 agrégé : poids, moyennes, contrôle

sim2-weights:    ## poids des mailles SAFRAN dans chaque bassin Explore2
	$(PY) -I scripts/sim2_weights.py

sim2-aggregate:  ## moyennes journalières sur les 3 911 bassins
	$(PY) -I scripts/sim2_aggregate.py

sim2-measure:    ## contrôle indépendant et temps de card sur SIM2 agrégé
	$(PY) -I scripts/measure_sim2.py

store:           ## écrit le magasin des deux sources (store/)
	$(PY) -I scripts/build_store.py

demo:            ## lit le magasin de bout en bout : QA par membre, QR_ratio
	$(PY) -I scripts/demo_store.py

measure-long:    ## coût d'un format long sur FYRE et SIM2 (disque, lecture)
	$(PY) -I scripts/measure_long_format.py
