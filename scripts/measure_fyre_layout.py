"""How FYRE Hydro's NetCDF lays a station out, and what Parquet makes of it.

Usage: python scripts/measure_fyre_layout.py

1. For three stations (first, middle, last), the blocks of `q` that hold
   them: count, bytes, the span of the file they cover, and the median gap
   between consecutive blocks (h5py `chunk_iter`, which walks the index
   once).
2. For the first station, the size of one Parquet file under three
   settings: pyarrow's defaults, without dictionary, and without dictionary
   with BYTE_STREAM_SPLIT on the members and DELTA_BINARY_PACKED on the
   dates (the settings scripts/convert_fyre.py keeps).
"""

import io
from pathlib import Path

import h5py
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "fyre-hydro" / "FYRE_Hydro_V1.nc"


def main() -> None:
    with h5py.File(SRC, "r") as f:
        q = f["q"]
        n = q.shape[2]
        wanted = {0: [], n // 2: [], n - 1: []}
        sizes = {k: [] for k in wanted}

        def visit(info):
            s = info.chunk_offset[2]
            if s in wanted:
                wanted[s].append(info.byte_offset)
                sizes[s].append(info.size)
        q.id.chunk_iter(visit)
        print(f"blocs : {q.chunks}, compression {q.compression}, "
              f"{q.id.get_num_chunks()} au total")
        for s, offs in wanted.items():
            o = np.sort(np.array(offs))
            print(f"  station {s:3d} : {len(o)} blocs, {sum(sizes[s]) / 1e6:.2f} Mo, "
                  f"étalés sur {(o[-1] - o[0] + sizes[s][0]) / 1e6:.2f} Mo, "
                  f"écart médian {int(np.median(np.diff(o)))} octets")

        slab = q[:, :, 0]
        dates = pa.array(np.datetime64("1870-12-31")
                         + f["date"][:].astype("timedelta64[D]"), type=pa.date32())
    cols = [f"m{m:02d}" for m in range(1, 26)]
    table = pa.table({"date": dates, **{c: slab[:, i] for i, c in enumerate(cols)}})
    raw = slab.nbytes / 1e6
    for label, kw in (
            ("défaut (dictionnaire)", {"compression": "zstd"}),
            ("sans dictionnaire", {"compression": "zstd", "use_dictionary": False}),
            ("sans dictionnaire, BYTE_STREAM_SPLIT + DELTA", dict(
                compression="zstd", use_dictionary=False,
                column_encoding={"date": "DELTA_BINARY_PACKED",
                                 **{c: "BYTE_STREAM_SPLIT" for c in cols}}))):
        buf = io.BytesIO()
        pq.write_table(table, buf, **kw)
        print(f"  Parquet {label:45s} {buf.tell() / 1e6:.2f} Mo (bruts : {raw:.2f} Mo)")


if __name__ == "__main__":
    main()
