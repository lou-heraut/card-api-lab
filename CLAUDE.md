# CLAUDE.md (card-api-lab)

Laboratoire de card-api pour d'autres jeux de données que Hub'Eau. Mené en
tâche de fond : card-api passe d'abord. Où lire quoi : `README.md`.

## Ce qu'il ne faut pas casser

- **Ne rien modifier dans card-api, card, stase ni safran-fairy depuis
  ici.** Ce qui leur manque part en message dans leur `dev/messages/`
  (règle globale des messages entre projets). Seule exception, les essais
  dans card-api : sur sa branche locale `lab/sources`, dans l'arbre de
  travail `wt/card-api` (ignoré par git), jamais poussée ni fusionnée sans
  Lou. Ses tests se lancent avec le venv de card-api et
  `PYTHONPATH=src`.
- **Ne pas compenser ici ce qui revient à stase ou à card** (Lou,
  2026-12-04) : on mesure avec ce qui existe, et on écrit au projet.
- **La VM : jamais de connexion.** Préparer les commandes et les donner à
  Lou, qui les lance dans son terminal.
- **Toute mesure a son script** dans `scripts/` et sa date dans le plan qui
  la cite. Une mesure qu'on ne peut pas refaire ne compte pas.
- **Les données restent dans `data/`**, ignoré par git. Avant de créer un
  dépôt distant, vérifier ce qui est versionné : `tables/fyre_codes.csv`
  reprend des codes et des surfaces de FYRE Hydro, sous CC BY-SA 4.0.

## Environnement

`.python_env/` (`make venv`) : card et stase installés en éditable depuis
`../card` et `../../EXstat_project/stase`, pour que les mesures tournent
sur le code présent.
