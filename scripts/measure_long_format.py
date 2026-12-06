"""Measure what a long format would cost the lab's series, against the
wide files the lab writes today.

Usage: python scripts/measure_long_format.py

Long format: one row per observation, after the OGC model of an
observation (ISO 19156): the entity observed, the observed property, the
procedure (here a member of FYRE's ensemble, empty for SIM2), the date,
the value. Wide format, what the lab writes today: one row per date, one
column per member (FYRE, `data/fyre-hydro/v1/stations/`) or per variable
(SIM2 over basins, `data/sim2-bv/series/`).

On a fixed sample of FYRE stations and SIM2 basins:

1. the size on disk, wide (the lab's files) and long (same compression,
   zstd; dictionary encoding on the text columns only);
2. the time to read one entity, wide and long (text columns kept as
   categories, as Parquet stores them);
3. the time to turn the long table into what card takes today: members
   as rows for FYRE (already the case), variables as columns for SIM2;
4. the time to read one entity out of a single long file holding the
   whole sample, sorted by entity and filtered on read, which would make
   a file per entity unnecessary.

Writes in a temporary folder, removed at the end. Times are medians of
five reads, page cache warm.
"""

import random
import statistics
import tempfile
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
FYRE = ROOT / "data/fyre-hydro/v1/stations"
SIM2 = ROOT / "data/sim2-bv/series"
N_FYRE, N_SIM2, SEED = 10, 50, 0

# Placeholders for the observed property: the question of which vocabulary
# names them is open (dev/plans/2026-12-06_data-model.md).
TEXT = ["entity", "property", "procedure"]
LONG_OPTIONS = dict(compression="zstd", use_dictionary=TEXT,
                    column_encoding={"date": "DELTA_BINARY_PACKED",
                                     "value": "BYTE_STREAM_SPLIT"})


def median_time(fn, repeat=5):
    times, out = [], None
    for _ in range(repeat):
        t = time.perf_counter()
        out = fn()
        times.append(time.perf_counter() - t)
    return statistics.median(times), out


def to_long(wide: pa.Table, entity: str, members: bool) -> pa.Table:
    """Wide -> long. FYRE: one column per member, the property is the
    discharge. SIM2: one column per variable, no procedure."""
    date = wide.column("date")
    parts = []
    for name in wide.column_names[1:]:
        n = wide.num_rows
        parts.append(pa.table({
            "entity": pa.array([entity] * n),
            "property": pa.array(["discharge" if members else name] * n),
            "procedure": pa.array([name if members else ""] * n),
            "date": date,
            "value": wide.column(name).cast(pa.float32()),
        }))
    return pa.concat_tables(parts)


def sample(folder: Path, n: int) -> list[Path]:
    files = sorted(p for p in folder.glob("*.parquet")
                   if pq.read_metadata(p).num_rows > 0)
    return random.Random(SEED).sample(files, n)


def measure(label: str, files: list[Path], members: bool, tmp: Path) -> None:
    wide_size = sum(p.stat().st_size for p in files)
    longs, long_size, t_wide, t_long, t_card = [], 0, [], [], []
    for p in files:
        long = to_long(pq.read_table(p), p.stem, members)
        out = tmp / f"{label}-{p.stem}.parquet"
        pq.write_table(long, out, **LONG_OPTIONS)
        long_size += out.stat().st_size
        longs.append(long)
        t_wide.append(median_time(lambda: pq.read_table(p).to_pandas())[0])
        t, df = median_time(lambda: pq.read_table(
            out, read_dictionary=TEXT).to_pandas())
        t_long.append(t)
        if members:
            to_card = lambda: df[["procedure", "date", "value"]].rename(
                columns={"procedure": "member", "value": "Q"})
        else:
            to_card = lambda: df.pivot(index="date", columns="property",
                                       values="value").reset_index()
        t_card.append(median_time(to_card)[0])

    rows = sum(t.num_rows for t in longs)
    print(f"\n{label} : {len(files)} entités, {rows:,} lignes en format long")
    print(f"1. disque : large {wide_size/1e6:.1f} Mo, long {long_size/1e6:.1f} Mo "
          f"(x{long_size/wide_size:.2f})")
    print(f"2. lire une entité : large {statistics.median(t_wide)*1e3:.0f} ms, "
          f"long {statistics.median(t_long)*1e3:.0f} ms")
    print(f"3. long vers l'entrée de card : {statistics.median(t_card)*1e3:.0f} ms")

    whole = pa.concat_tables(longs)
    whole = whole.take(pc.sort_indices(whole, [("entity", "ascending"),
                                               ("property", "ascending"),
                                               ("procedure", "ascending"),
                                               ("date", "ascending")]))
    one = tmp / f"{label}-all.parquet"
    pq.write_table(whole, one, row_group_size=256 * 1024, **LONG_OPTIONS)
    code = files[len(files) // 2].stem
    t, got = median_time(lambda: pq.read_table(
        one, filters=[("entity", "=", code)],
        read_dictionary=TEXT).to_pandas())
    print(f"4. un seul fichier long ({one.stat().st_size/1e6:.1f} Mo), "
          f"lire {code} : {t*1e3:.0f} ms, {len(got):,} lignes")


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        measure("FYRE Hydro", sample(FYRE, N_FYRE), members=True, tmp=tmp)
        measure("SIM2 par bassin", sample(SIM2, N_SIM2), members=False, tmp=tmp)


if __name__ == "__main__":
    main()
