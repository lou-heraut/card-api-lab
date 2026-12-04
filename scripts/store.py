"""Read a source of the store, in the form card-api's chain consumes.

The question this answers: what would card-api need to read FYRE Hydro or
SIM2 averaged over catchments, beside Hub'Eau? `pipeline.chroniques`
expects, per station, a whole chronicle as a DataFrame (`code_station`,
`date`, the variables) and a fingerprint. This module gives exactly that
from the store written by scripts/build_store.py, plus what the source
says of itself (`manifest`), which card-api hard-codes today for Hub'Eau
(`SOURCE`, `rights()`).

Nothing here knows a source by name: the manifest says it all. That is the
property to keep if this becomes part of card-api.

For an ensemble source, the frame has a `member` column next to
`code_station`. stase extraction does not yet unite two identifier
columns (message of 2026-12-04 to stase): until it does, such a frame can
be computed one station at a time only.
"""

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

STORE = Path(__file__).resolve().parent.parent / "store"


class UnknownSeries(KeyError):
    """The source has no series for this code."""


@lru_cache(maxsize=None)
def manifest(source: str, version: str = "v1") -> dict:
    return json.loads((STORE / source / version / "manifest.json").read_text())


@lru_cache(maxsize=None)
def stations(source: str, version: str = "v1") -> pd.DataFrame:
    return pd.read_parquet(STORE / source / version / "stations.parquet")


@lru_cache(maxsize=None)
def _fingerprints(source: str, version: str = "v1") -> dict:
    df = pd.read_parquet(STORE / source / version / "fingerprints.parquet")
    return dict(zip(df["code"], df["fingerprint"]))


def resolve(source: str, code_station: str, version: str = "v1") -> str:
    """The series file of a Hydro3 station, refused when unresolved.

    Only `code_station` is accepted, the identifier card-api speaks. A
    station that the source covers only through an ambiguous or suspicious
    correspondence is refused rather than guessed.
    """
    st = stations(source, version)
    hit = st.loc[st["code_station"] == code_station, "code"]
    if len(hit) != 1:
        raise UnknownSeries(f"{source} n'a pas de série résolue pour "
                            f"{code_station}")
    return str(hit.iloc[0])


def fingerprint(source: str, code: str, version: str = "v1") -> str:
    return _fingerprints(source, version)[code]


def read(source: str, code_station: str, version: str = "v1") -> pd.DataFrame:
    """The whole chronicle of one station, card-ready, long over members."""
    m = manifest(source, version)
    code = resolve(source, code_station, version)
    wide = pq.read_table(STORE / source / version / "series" / f"{code}.parquet").to_pandas()
    wide["date"] = pd.to_datetime(wide["date"])
    variables = list(m["variables"])
    if not m.get("members"):
        out = wide[["date"] + variables].astype({v: "float64" for v in variables})
        out.insert(0, "code_station", code_station)
        return out
    frames = []
    for member in m["members"]["names"]:
        part = wide[["date"] + [f"{v}.{member}" for v in variables]]
        part = part.rename(columns={f"{v}.{member}": v for v in variables})
        part = part.astype({v: "float64" for v in variables})
        part.insert(0, "member", member)
        part.insert(0, "code_station", code_station)
        frames.append(part)
    return pd.concat(frames, ignore_index=True)
