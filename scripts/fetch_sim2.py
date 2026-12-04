"""Download SIM2 variables as safran-fairy publishes them.

Usage: python scripts/fetch_sim2.py T PRELIQ ...

The file name carries its coverage and changes with every nightly
republication, so the address is asked from the STAC catalog, as the
safran-fairy README recommends. Files land in data/raw/sim2/. On the VM,
the same files sit in /var/lib/safran-fairy/04_data-output and nothing has
to be downloaded: this script is for the workstation only.
"""

import json
import sys
import urllib.request
from pathlib import Path

STAC = ("https://s3-data.meso.umontpellier.fr/riverly-data-lake/"
        "stac-data/safran-fairy/items/{var}_SIM2.json")
UA = {"User-Agent": "card-api-lab"}
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "sim2"


def get(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                  timeout=120)


def fetch(var: str) -> None:
    with get(STAC.format(var=var)) as r:
        item = json.load(r)
    asset = next(iter(item["assets"].values()))
    href, size = asset["href"], asset.get("file:size")
    path = OUT / href.rsplit("/", 1)[-1]
    if path.exists() and path.stat().st_size == size:
        print(f"  présent  {path.name}")
        return
    for old in OUT.glob(f"{var}_QUOT_SIM2_*.nc"):
        old.unlink()                     # an older coverage of the same variable
    tmp = path.with_suffix(".part")
    with get(href) as r, tmp.open("wb") as out:
        while block := r.read(1 << 22):
            out.write(block)
    if size is not None and tmp.stat().st_size != size:
        tmp.unlink()
        sys.exit(f"  taille inattendue pour {path.name}")
    tmp.rename(path)
    print(f"  téléchargé  {path.name} ({size / 1e6:.0f} Mo)")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for v in sys.argv[1:] or ["T", "PRELIQ", "PRENEI", "ETP"]:
        fetch(v)
