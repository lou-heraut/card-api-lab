"""Download the source datasets from Recherche Data Gouv, checksum verified.

Usage: python scripts/fetch.py [dataset ...]   (no argument: all of them)

Files land in data/raw/<dataset>/ under their published name. A file
already present with the right MD5 is not downloaded again. The MD5 is the
one Dataverse publishes for each file, copied here so that a silent change
of the deposit shows up as a mismatch instead of a different result.

Standard library only, so it runs before any environment exists.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

API = "https://entrepot.recherche.data.gouv.fr/api/access/datafile/"
UA = {"User-Agent": "card-api-lab"}
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

# dataset -> (DOI, [(file id, file name, md5)])
DATASETS = {
    "fyre-hydro": ("10.57745/AKAFYC", [
        (158441, "FYRE_Hydro_V1.nc", "a6d4c0c61fe814259a43f746dc620882"),
        (158437, "stations_shapefile_LambertII.dbf", "a2d2096300afb11e9ed4278d8aae964f"),
        (158439, "stations_shapefile_LambertII.prj", "0aa9c336cc8563e6cd4f66bb6421083b"),
        (158440, "stations_shapefile_LambertII.shp", "6f15d72e7101a2c9b1588d288147a74e"),
        (158438, "stations_shapefile_LambertII.shx", "66cd39181c52d5347fdc1869232db270"),
    ]),
    "explore2-contours": ("10.57745/ZZH1YY", [
        (347273, "entiteHydro_Explore2.dbf", "588c378ee7361722f3da25ffc51ba576"),
        (347274, "entiteHydro_Explore2.prj", "8e453250ee60668e6afe83a02e4c5acc"),
        (347275, "entiteHydro_Explore2.shp", "b7ccfdd51c7af453e50218e2d392bccd"),
        (347277, "entiteHydro_Explore2.shx", "a439fd1357e1b936a3b1c014b1cf6725"),
    ]),
    "explore2-points": ("10.57745/UTKWR5", [
        (642043, "stations_Explore2.csv", None),   # tabular: served as original CSV
        (642044, "points_simulation_Explore2.zip", "948e404642dc97ea3366acf66035dcab"),
    ]),
}


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(name: str) -> None:
    doi, files = DATASETS[name]
    target = RAW / name
    target.mkdir(parents=True, exist_ok=True)
    print(f"{name} (doi:{doi})")
    for fid, fname, expected in files:
        path = target / fname
        if path.exists() and (expected is None or md5(path) == expected):
            print(f"  présent  {fname}")
            continue
        url = f"{API}{fid}?format=original"
        tmp = path.with_suffix(path.suffix + ".part")
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                    timeout=120) as r, tmp.open("wb") as out:
            while block := r.read(1 << 22):
                out.write(block)
        if expected is not None and md5(tmp) != expected:
            tmp.unlink()
            sys.exit(f"  MD5 différent pour {fname} : le dépôt a changé, "
                     "vérifier avant de mettre à jour la somme ici")
        tmp.rename(path)
        print(f"  téléchargé  {fname} ({path.stat().st_size / 1e6:.1f} Mo)")


if __name__ == "__main__":
    for name in sys.argv[1:] or DATASETS:
        fetch(name)
