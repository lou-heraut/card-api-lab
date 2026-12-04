"""Rewrite FYRE Hydro once, one Parquet file per station.

Usage: python scripts/convert_fyre.py [--block N]

The published NetCDF is chunked one year of one member of one station per
block (365 x 1 x 1, 1.4 KB, about 2.4 million blocks, uncompressed): good
for an archive, slow for "give me this station". The data is frozen
(version 1, 1871-2012), so it is rewritten once in the layout the service
reads, and never again.

Output, in data/fyre-hydro/v1/:

- stations/<code>.parquet: one row per day, columns `date` and `m01`..`m25`,
  the values exactly as published (float32), checkable against the source
  value by value. The file labels `q` in mm/day, but the values behave as
  m3/s against Hub'Eau's observations (scripts/check_fyre_units.py,
  dev/plans/2026-12-04_fyre.md, section 5).
- stations.parquet: one row per station, the station variables of the file
  (code, x, y, z, area), names kept.

Reads the source by blocks of stations so that memory stays bounded.
"""

import argparse
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "fyre-hydro" / "FYRE_Hydro_V1.nc"
OUT = ROOT / "data" / "fyre-hydro" / "v1"
ORIGIN = np.datetime64("1870-12-31")      # date:units = days since 1870-12-31

# Measured on one station (dev/plans/2026-12-04_fyre.md, section 2): the
# default dictionary encoding inflates high-entropy floats (7.3 MB a station,
# more than the raw 5.2 MB); without it and with byte-stream-split, 4.1 MB.
# Dates are consecutive days, which delta encoding reduces to almost nothing.
WRITE_OPTIONS = dict(
    compression="zstd", use_dictionary=False,
    column_encoding={"date": "DELTA_BINARY_PACKED",
                     **{f"m{m:02d}": "BYTE_STREAM_SPLIT" for m in range(1, 26)}})


def station_codes(f) -> list[str]:
    return [b"".join(row).decode().strip("\x00 ") for row in f["code"][:]]


def main(block: int) -> None:
    (OUT / "stations").mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with h5py.File(SRC, "r") as f:
        codes = station_codes(f)
        dates = pa.array(ORIGIN + f["date"][:].astype("timedelta64[D]"),
                         type=pa.date32())
        members = f["member"][:]
        cols = [f"m{m:02d}" for m in members]
        pd.DataFrame({
            "code": codes,
            **{k: f[k][:] for k in ("x", "y", "z", "area")},
        }).to_parquet(OUT / "stations.parquet", index=False)

        q = f["q"]
        lecture = ecriture = 0.0
        for s0 in range(0, len(codes), block):
            s1 = min(s0 + block, len(codes))
            t = time.perf_counter()
            slab = q[:, :, s0:s1]                  # (date, member, station)
            lecture += time.perf_counter() - t
            t = time.perf_counter()
            for j, code in enumerate(codes[s0:s1]):
                table = pa.table({"date": dates,
                                  **{c: slab[:, i, j] for i, c in enumerate(cols)}})
                pq.write_table(table, OUT / "stations" / f"{code}.parquet",
                               **WRITE_OPTIONS)
            ecriture += time.perf_counter() - t
            print(f"  stations {s0:3d}-{s1 - 1:3d}  lecture {lecture:6.1f} s  "
                  f"écriture {ecriture:5.1f} s", flush=True)
    taille = sum(p.stat().st_size for p in (OUT / "stations").glob("*.parquet"))
    print(f"{len(codes)} stations en {time.perf_counter() - t0:.0f} s, "
          f"{taille / 1e9:.2f} Go sur le disque")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", type=int, default=50,
                    help="stations lues ensemble (mémoire : ~260 Mo par 50)")
    main(ap.parse_args().block)
