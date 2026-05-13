# HistoryMap — USGS Elsinore Quad 1898

Interactive historical map overlay: the 1898 USGS Elsinore Quadrangle georeferenced over a modern satellite/street basemap, with opacity control and layer switching.

## What's here

```
topo-ca-elsinore-1898.jpg   Source scan (3015×3651px JPEG)
georeference.sh             GDAL pipeline: assigns GCPs, warps, generates tiles
index.html                  MapLibre GL JS viewer
serve.sh                    Starts a local HTTP server
tiles/                      Generated tile pyramid (zoom 8–15, gitignored)
elsinore-1898-gcp.tif       Intermediate — source with GCPs assigned (gitignored)
elsinore-1898-warped.tif    Intermediate — warped to EPSG:3857 (gitignored)
```

## Usage

Tiles must be served over HTTP (not `file://`). On first run, or after deleting the tiles directory:

```bash
bash georeference.sh    # ~2 min — generates tiles/
bash serve.sh           # serves at http://localhost:8080
```

## Georeferencing

The pipeline uses GDAL with 4 ground control points at the neatline corners:

| Pixel (col, row) | Geographic |
|---|---|
| (165, 241)   | 34°00′N 117°30′W — NW corner |
| (2784, 241)  | 34°00′N 117°00′W — NE corner |
| (165, 3376)  | 33°30′N 117°30′W — SW corner |
| (2784, 3376) | 33°30′N 117°00′W — SE corner |

Transform: thin plate spline (`-tps`) → EPSG:3857 via `gdalwarp`, tiled with `gdal2tiles.py`.

**Alignment notes**

- Corner GCPs give good global alignment. Some local drift is expected from paper/scan distortion in the 1898 original.
- Intermediate 7.5′ tick marks are faintly visible in the collar but too subtle for reliable automated detection. Manual GCP picking in QGIS (or using a pre-georeferenced version from the USGS National Map) would improve local accuracy if needed.

## Stack

- **Georeferencing**: GDAL 3.8 (`gdal_translate`, `gdalwarp`, `gdal2tiles.py`)
- **Frontend**: [MapLibre GL JS](https://maplibre.org/) — WebGL raster overlay with smooth opacity compositing
- **Base layers**: ESRI World Imagery (satellite), OpenStreetMap (street)
- **Server**: `python3 -m http.server` — static files only, ~22 MB RAM, negligible CPU

## Dependencies

```bash
sudo apt install gdal-bin python3-gdal
```

## Source

USGS Elsinore Quadrangle (1898), 1:125,000 scale, 30′ quad.  
Scan via University of Texas PCL Map Collection.  
Quad bounds: 33°30′–34°00′N, 117°00′–117°30′W.
