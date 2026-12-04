"""Use the store end to end, on one station both sources cover.

Usage: python scripts/demo_store.py [CODE_STATION]

1. reads FYRE Hydro (25 members) and SIM2 averaged over the catchment
   through scripts/store.py, which knows neither source by name;
2. computes QA on each FYRE member;
3. joins FYRE's Q and SIM2's R on the date, and computes QR_ratio, a card
   that needs both: one request, two sources.

One station at a time, the member as the only identifier column: stase
extraction does not yet unite two identifier columns (message of
2026-12-04 to stase), and the lab does not work around it.
"""

import sys
import time
import warnings
from pathlib import Path

import pandas as pd

import card

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store  # noqa: E402

warnings.filterwarnings("ignore")


def pick() -> str:
    """A station resolved through the Explore2 table, same area within 2 %,
    and present in SIM2-BV."""
    f = store.stations("fyre-hydro")
    ratio = pd.to_numeric(f["area_ratio"], errors="coerce")
    ok = f[(f["resolution"] == "explore2") & ratio.between(0.98, 1.02)]
    s = set(store.stations("sim2-bv")["code_station"])
    return sorted(c for c in ok["code_station"] if c in s)[0]


def main(code: str) -> None:
    t = time.perf_counter()
    q = store.read("fyre-hydro", code)
    r = store.read("sim2-bv", code)
    print(f"{code} : FYRE {len(q)} lignes, SIM2-BV {len(r)} lignes, "
          f"lus en {time.perf_counter() - t:.2f} s")
    for s in ("fyre-hydro", "sim2-bv"):
        m = store.manifest(s)
        print(f"  {s}: {m['kind']}, licence {m['license']}, "
              f"empreinte {store.fingerprint(s, store.resolve(s, code))[:19]}...")

    qa = card.extract(q.drop(columns="code_station"), cards=["QA"],
                      default_period=["1871-01-01", "2012-12-31"], verbose=False)["data"]
    qa = qa if not isinstance(qa, dict) else qa["QA"]
    by_member = qa.groupby("member")["QA"].mean()
    print(f"  QA moyen 1871-2012 par membre : médiane {by_member.median():.3f} m3/s, "
          f"de {by_member.min():.3f} à {by_member.max():.3f}")

    both = q.merge(r[["date", "R"]], on="date", how="inner")
    both = both.drop(columns="code_station")
    t = time.perf_counter()
    res = card.extract(both, cards=["QR_ratio"],
                       default_period=["1959-01-01", "2012-12-31"], verbose=False)["data"]
    res = res if not isinstance(res, dict) else next(iter(res.values()))
    print(f"  QR_ratio (Q de FYRE, R de SIM2 agrégé), 1959-2012, 25 membres : "
          f"{time.perf_counter() - t:.2f} s, {len(res)} lignes")
    col = [c for c in res.columns if c not in ("member", "date")][0]
    print(f"  {col} : médiane des membres {res.groupby('member')[col].median().median():.3f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else pick())
