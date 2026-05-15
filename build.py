#!/usr/bin/env python3
"""
Downloads USGS historical topo GeoTIFFs for the Elsinore 30' quad area
and builds tile pyramids for each era.

Usage:
  python3 build.py            # build all eras
  python3 build.py 1901       # build one era
  python3 build.py --list     # show what would be downloaded without building
"""

import argparse, json, os, shutil, subprocess, sys, urllib.request, urllib.parse
from collections import defaultdict
from pathlib import Path

# Target area: the original 30' Elsinore quad
QUAD_BBOX = (-117.5, 33.5, -117.0, 34.0)

# Each era: cutoff year and expected map extent string from TNM API.
# Tile selection uses "best available as of year_max" — most recent survey
# per cell up to the cutoff, falling back to older data where nothing newer
# exists. This gives full coverage even for eras with patchy resurvey history.
ERAS = {
    "1901": {
        "label": "1901",
        "year_max": 1905,
        "extent": "30 x 30 minute",
        "zoom": "8-14",
    },
    "1942": {
        "label": "1942",
        "year_max": 1946,
        "extent": "15 x 15 minute",
        "zoom": "8-15",
    },
    "1953": {
        "label": "c.1953",
        "year_max": 1960,
        "extent": "7.5 x 7.5 minute",
        "zoom": "8-15",
    },
    "1967": {
        "label": "c.1967",
        "year_max": 1971,
        "extent": "7.5 x 7.5 minute",
        "zoom": "8-15",
    },
    "1974": {
        "label": "c.1974",
        "year_max": 1979,
        "extent": "7.5 x 7.5 minute",
        "zoom": "8-15",
    },
    "1997": {
        "label": "c.1997",
        "year_max": 1999,
        "extent": "7.5 x 7.5 minute",
        "zoom": "8-15",
    },
}


# ── API ──────────────────────────────────────────────────────────────────────

def fetch_all_items(bbox):
    """Paginate USGS TNM API to get all historical topo maps for bbox."""
    bbox_str = f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
    all_items = []
    offset = 0
    per_page = 100

    while True:
        url = (
            "https://tnmaccess.nationalmap.gov/api/v1/products"
            f"?datasets=Historical%20Topographic%20Maps"
            f"&bbox={urllib.parse.quote(bbox_str)}"
            f"&max={per_page}&offset={offset}&outputFormat=JSON"
        )
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)

        batch = data.get("items", [])
        total = data.get("total", 0)
        all_items.extend(batch)
        offset += len(batch)

        if len(batch) < per_page or offset >= total:
            break

    return all_items


EXTENT_SIZE = {
    "30 x 30 minute":  0.5,
    "15 x 15 minute":  0.25,
    "7.5 x 7.5 minute": 0.125,
}

def _bbox_ok(item, expected_degrees):
    """True if item's bbox matches the expected extent size (±1%)."""
    b = item["boundingBox"]
    w = round(b["maxX"] - b["minX"], 6)
    h = round(b["maxY"] - b["minY"], 6)
    return abs(w - expected_degrees) < 0.002 and abs(h - expected_degrees) < 0.002


def select_tiles(items, era):
    """For an era, return one best-quality tile per geographic cell.

    Uses 'best available as of year_max': picks the most recently surveyed
    edition per cell with publicationDate <= year_max, then the largest scan
    among editions tied for that year (best scan quality).
    """
    cfg = ERAS[era]
    expected_size = EXTENT_SIZE.get(cfg["extent"])
    candidates = [
        it for it in items
        if int(it.get("publicationDate", "0")[:4]) <= cfg["year_max"]
        and it.get("extent", "") == cfg["extent"]
        and it.get("urls", {}).get("GeoTIFF")
        and (expected_size is None or _bbox_ok(it, expected_size))
    ]
    # Group by bbox cell
    by_cell = defaultdict(list)
    for it in candidates:
        b = it["boundingBox"]
        key = (b["minX"], b["minY"], b["maxX"], b["maxY"])
        by_cell[key].append(it)
    # Per cell: most recent survey year, then largest file within that year
    selected = []
    for editions in by_cell.values():
        latest_year = max(int(e["publicationDate"][:4]) for e in editions)
        latest_eds  = [e for e in editions if int(e["publicationDate"][:4]) == latest_year]
        selected.append(max(latest_eds, key=lambda x: x.get("sizeInBytes", 0)))
    return selected


# ── Pipeline ─────────────────────────────────────────────────────────────────

def run(cmd):
    print("    $", " ".join(str(c) for c in cmd))
    subprocess.run([str(c) for c in cmd], check=True)


def download(url, dest: Path):
    if dest.exists():
        print(f"    cached  {dest.name}")
        return
    print(f"    fetch   {dest.name}")
    urllib.request.urlretrieve(url, dest)


def build_era(era, items):
    cfg = ERAS[era]
    tiles = select_tiles(items, era)

    print(f"\n── {era} ({cfg['label']}) ──────────────────────────")
    if not tiles:
        print("  No tiles found for this era/extent, skipping.")
        return

    src_dir    = Path("sources") / era
    warped_dir = Path("warped")  / era
    tiles_dir  = Path("tiles")   / era
    src_dir.mkdir(parents=True, exist_ok=True)
    warped_dir.mkdir(parents=True, exist_ok=True)

    print(f"  {len(tiles)} cell(s) selected:")
    for t in sorted(tiles, key=lambda x: (x["boundingBox"]["minY"], x["boundingBox"]["minX"])):
        b = t["boundingBox"]
        mb = t.get("sizeInBytes", 0) / 1048576
        print(f"    [{b['minX']:.3f},{b['minY']:.3f},{b['maxX']:.3f},{b['maxY']:.3f}]"
              f"  {mb:.1f}MB  {t['title'][:60]}")

    # Step 1 — download
    print("\n  1. Downloading source GeoTIFFs...")
    for t in tiles:
        url  = t["urls"]["GeoTIFF"]
        dest = src_dir / urllib.parse.unquote(url.split("/")[-1])
        download(url, dest)

    # Step 2 — warp to EPSG:3857, clip to tile bbox (removes collar)
    print("\n  2. Warping to EPSG:3857...")
    warped_paths = []
    for t in tiles:
        url   = t["urls"]["GeoTIFF"]
        fname = urllib.parse.unquote(url.split("/")[-1])
        src   = src_dir / fname
        dest  = warped_dir / fname.replace(".tif", "_3857.tif")
        warped_paths.append(dest)
        if dest.exists():
            print(f"    cached  {dest.name}")
            continue
        b = t["boundingBox"]
        run([
            "gdalwarp",
            "-t_srs", "EPSG:3857",
            "-te_srs", "EPSG:4326",
            "-te", b["minX"], b["minY"], b["maxX"], b["maxY"],
            "-r", "bilinear",
            "-dstalpha",
            "-co", "COMPRESS=LZW",
            "-co", "TILED=YES",
            src, dest,
        ])

    # Step 3 — VRT mosaic
    vrt = Path("warped") / f"{era}.vrt"
    print(f"\n  3. Building VRT mosaic...")
    run(["gdalbuildvrt", "-resolution", "highest", vrt] + warped_paths)

    # Step 4 — tile pyramid
    if tiles_dir.exists():
        shutil.rmtree(tiles_dir)
    zoom = cfg["zoom"]
    print(f"\n  4. Generating tile pyramid (zoom {zoom})...")
    run([
        "gdal2tiles.py",
        "--profile", "mercator",
        "--zoom", zoom,
        "--resampling", "bilinear",
        "--webviewer", "none",
        vrt, tiles_dir,
    ])

    n = sum(1 for _ in tiles_dir.rglob("*.png"))
    print(f"\n  Done: {n} tiles → tiles/{era}/")

    # Write per-cell metadata for frontend staleness display
    cell_meta = []
    for t in tiles:
        name = t["title"].split(" for ")[-1].split(",")[0]
        cell_meta.append({
            "name": name,
            "year": int(t["publicationDate"][:4]),
        })
    cell_meta.sort(key=lambda x: x["name"])
    import json as _json
    (tiles_dir / "info.json").write_text(_json.dumps({
        "era": era, "label": cfg["label"], "year_max": cfg["year_max"],
        "cells": cell_meta,
    }, indent=2))


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("era", nargs="?", default="all",
                        choices=["all"] + list(ERAS))
    parser.add_argument("--list", action="store_true",
                        help="Show selected tiles without downloading/processing")
    args = parser.parse_args()

    print("Querying USGS TNM API...")
    items = fetch_all_items(QUAD_BBOX)
    print(f"  {len(items)} historical maps found\n")

    target_eras = list(ERAS) if args.era == "all" else [args.era]

    if args.list:
        for era in target_eras:
            tiles = select_tiles(items, era)
            cfg = ERAS[era]
            print(f"{era} ({cfg['label']}): {len(tiles)} cell(s)")
            for t in tiles:
                b = t["boundingBox"]
                mb = t.get("sizeInBytes", 0) / 1048576
                print(f"  [{b['minX']:.3f},{b['minY']:.3f},{b['maxX']:.3f},{b['maxY']:.3f}]"
                      f"  {mb:.1f}MB  {t['title']}")
        return

    for era in target_eras:
        build_era(era, items)

    print("\nAll done. Run: bash serve.sh")


if __name__ == "__main__":
    main()
