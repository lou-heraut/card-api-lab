> **Statut : brouillon de courrier, rien n'est envoyé.** Questions aux
> auteurs de FYRE Hydro (Alexandre Devers, Jean-Philippe Vidal), à
> relire, couper ou compléter par Lou. Les faits viennent de
> `dev/plans/2026-12-04_fyre.md`, qui cite chaque script.
> Depuis le 2026-12-06, il sert de base à une relecture avec Lou, avant
> un échange avec Jean-Philippe Vidal (`ROADMAP.md`, section 7). La
> licence (point 5) se règle sur le dépôt, que Lou gère
> (`dev/decisions.md`).

Objet : FYRE Hydro, quelques questions avant de le servir par card-api

Bonjour,

Nous regardons si card-api, le service qui calcule les indicateurs des
fiches CARD sur les débits Hub'Eau, pourrait les calculer aussi sur FYRE
Hydro (doi:10.57745/AKAFYC). En le préparant, quelques points sont
apparus, sur lesquels votre avis nous éviterait de nous tromper.

**1. L'unité de `q`.** Le fichier déclare `q:units = "mm/day"`. Comparé
aux débits observés par Hub'Eau sur 28 stations de 64 à 3 580 km²
(1968-2012), `q` lu tel quel vaut 0,992 fois l'observé en médiane, avec
une corrélation journalière de 0,987. Converti depuis des mm/jour avec la
surface du fichier, l'écart grandit avec la surface jusqu'à un facteur
28. Nous en concluons que les valeurs sont des m³/s. Est-ce bien le cas ?

**2. Ce qui manque.** Le fichier compte 662 codes pour les 661 bassins
annoncés : `H4033010` n'a aucune valeur. Et les 30 et 31 décembre 2012
manquent pour toutes les stations. Est-ce voulu ?

**3. Les tendances.** Autour du premier débit publié par Hub'Eau pour
une station, la dispersion relative des 25 membres est plus que divisée
par deux en une décennie (médiane 0,43 sur 5 ans de part et d'autre,
24 stations). Nous le lisons comme l'effet de l'assimilation. Une
tendance calculée sur 1871-2012 mêlerait alors une série reconstruite et
une série tirée vers les observations. Pour un diagnostic de tendance,
conseilleriez-vous HydREM plutôt que FYRE Hydro, ou une période qui
commence après les premières observations ?

**4. Les membres.** Nous prévoyons de calculer chaque indicateur sur
chaque membre, puis de résumer par la médiane, l'intervalle de 5 à 95 %
entre membres, et la part des membres dont la tendance est significative
dans chaque sens. Est-ce un usage que vous recommanderiez, sachant que
les membres partagent les mêmes observations assimilées ?

**5. La licence.** FYRE Hydro est sous CC BY-SA 4.0. Les indicateurs
calculés dessus seraient donc publiés sous la même licence, avec la
citation du jeu. Est-ce ce que vous attendez ?

Merci d'avance,
