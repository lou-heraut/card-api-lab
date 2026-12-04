"""Weights of the SAFRAN cells in each Explore2 catchment.

Usage: python scripts/sim2_weights.py [--grid PATH]

Writes data/sim2-bv/weights.parquet, one row per (catchment, cell) that
intersect:

- code        the catchment (Explore2 `CODE`, a Hydro3 station code)
- iy, ix      the cell, as indices into the NetCDF `y` and `x` axes
- weight      area(catchment ∩ cell) / area(catchment ∩ SAFRAN domain)

and data/sim2-bv/catchments.parquet, one row per catchment: its area in the
polygon, the part covered by the SAFRAN domain, the number of cells.

Choices, each one open to criticism (dev/decisions.md):

- The cells are the 9,892 points of the reference grid of safran-fairy
  (`resources/safran-grille_<date>.csv`), which its own decisions make the
  authority, not the shapefiles. A cell is the 8 km square centred on its
  point, in Lambert II extended (EPSG:27572), the grid's own system: the
  polygons are reprojected into it, so that the cells stay exact squares.
- A catchment mean is area-weighted over the part of the catchment inside
  the SAFRAN domain. The part outside (abroad, sea) is reported, not
  extrapolated.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyproj
import shapefile
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
SHP = ROOT / "data/raw/explore2-contours/entiteHydro_Explore2"
GRID = (ROOT / "../../get-data_project/safran-fairy/resources/"
        "safran-grille_2026-09-03.csv").resolve()
OUT = ROOT / "data" / "sim2-bv"
HALF = 4000.0                                   # half of an 8 km cell


def grid_cells(path: Path):
    g = pd.read_csv(path, sep=";", decimal=",")
    x = g["LAMBX (hm)"].to_numpy() * 100.0      # hectometres -> metres
    y = g["LAMBY (hm)"].to_numpy() * 100.0
    return x, y


def main(grid: Path) -> None:
    t0 = time.perf_counter()
    x, y = grid_cells(grid)
    # NetCDF axes as safran-fairy writes them: x from 60 000 to 1 196 000 m,
    # y from 1 617 000 to 2 681 000 m, every 8 km (README of safran-fairy).
    ix = np.rint((x - 60000.0) / 8000.0).astype(int)
    iy = np.rint((y - 1617000.0) / 8000.0).astype(int)
    assert (ix >= 0).all() and (ix < 143).all() and (iy >= 0).all() and (iy < 134).all()
    cells = shapely.box(x - HALF, y - HALF, x + HALF, y + HALF)
    domain = shapely.union_all(cells)
    tree = shapely.STRtree(cells)

    to_l2e = pyproj.Transformer.from_crs(2154, 27572, always_xy=True)
    # The .dbf is Latin-1 (accented names), with no .cpg to say so.
    reader = shapefile.Reader(str(SHP), encoding="latin1")
    fields = [f[0] for f in reader.fields[1:]]
    rows, catch = [], []
    for rec, shp in zip(reader.iterRecords(), reader.iterShapes()):
        code = rec[fields.index("CODE")]
        poly = shapely.make_valid(shape(shp.__geo_interface__))
        poly = shapely.transform(poly, lambda c: np.column_stack(
            to_l2e.transform(c[:, 0], c[:, 1])))
        idx = tree.query(poly, predicate="intersects")
        inter = shapely.area(shapely.intersection(cells[idx], poly))
        keep = inter > 0
        idx, inter = idx[keep], inter[keep]
        covered = inter.sum()
        catch.append({"code": code, "area_km2": poly.area / 1e6,
                      "covered_km2": covered / 1e6, "n_cells": len(idx)})
        if covered > 0:
            rows.append(pd.DataFrame({"code": code, "iy": iy[idx], "ix": ix[idx],
                                      "weight": inter / covered}))
    OUT.mkdir(parents=True, exist_ok=True)
    w = pd.concat(rows, ignore_index=True)
    w.to_parquet(OUT / "weights.parquet", index=False)
    c = pd.DataFrame(catch)
    c["coverage"] = c["covered_km2"] / c["area_km2"]
    c.to_parquet(OUT / "catchments.parquet", index=False)
    print(f"{len(c)} bassins, {len(w)} couples bassin-maille, "
          f"en {time.perf_counter() - t0:.0f} s")
    print(f"mailles par bassin : médiane {c.n_cells.median():.0f}, "
          f"max {c.n_cells.max()} ; bassins couverts à moins de 99 % : "
          f"{int((c.coverage < 0.99).sum())}, sans aucune maille : "
          f"{int((c.n_cells == 0).sum())}")
    print(f"emprise du domaine : {domain.area / 1e6:.0f} km²")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", type=Path, default=GRID)
    main(ap.parse_args().grid)
