# HistoryMap — Elsinore Area Historical Map Viewer

Interactive historical map overlay covering the USGS Elsinore 30′ quad area
(33°30′–34°00′N, 117°00′–117°30′W). Toggle between five historical eras over
modern satellite, street, or USGS topo basemaps.

## Historical layers

| Era | Source | Scale | Cells |
|-----|--------|-------|-------|
| 1901 | USGS 1:125,000 — Elsinore, San Jacinto, San Gorgonio quads | 30′ | 3 |
| 1942 | USGS 1:62,500 — Lake Elsinore, Riverside, Perris, Hemet, Murrieta, Banning, San Bernardino | 15′ | 7 |
| c.1953 | USGS 1:24,000 — 24 named 7.5′ quads, ~1953–54 | 7.5′ | 24 |
| c.1974 | USGS 1:24,000 — 18 named 7.5′ quads, ~1967–75 | 7.5′ | 18 |
| c.1997 | USGS 1:24,000 — 11 named 7.5′ quads, ~1996–97 | 7.5′ | 11 |

All GeoTIFFs sourced from the [USGS National Map / TopoView](https://ngmdb.usgs.gov/topoview/)
— pre-georeferenced, no manual GCP alignment required.

The 1997 layer predates Diamond Valley Lake's completion (1999) and shows the valley
and dam construction area in transition. The c.1953 and c.1974 layers show the valley
as open desert/agricultural land.

## Setup

Dependencies:

```bash
sudo apt install gdal-bin python3-gdal
```

Build all era tile pyramids (~935 MB downloaded, ~1.5 GB tiles generated):

```bash
python3 build.py          # all eras
python3 build.py 1901     # single era
python3 build.py --list   # preview selections without downloading
```

Serve:

```bash
bash serve.sh   # http://localhost:8080
```

Tiles are served from `tiles/{era}/{z}/{x}/{y}.png` (TMS scheme).
Sources, warped intermediates, and tiles are all gitignored and regenerable.

## Stack

- **Data**: USGS Historical Topographic Maps via TNM API
- **Georeferencing**: pre-applied by USGS; `gdalwarp` reprojects to EPSG:3857 and clips collar
- **Mosaicking**: `gdalbuildvrt` per era, `gdal2tiles.py` for tile pyramids
- **Frontend**: [MapLibre GL JS](https://maplibre.org/) with era switcher, base layer switcher, opacity slider
- **Base layers**: ESRI World Imagery (satellite), OpenStreetMap (street), USGS National Map (topo)
- **Server**: `python3 -m http.server` — static files only

## Files

```
build.py                  Pipeline: query API → download → warp → mosaic → tile
serve.sh                  Starts local HTTP server
index.html                MapLibre GL viewer
topo-ca-elsinore-1898.jpg Original source scan (UT Austin, retained for reference)
georeference.sh           Original manual GCP pipeline (superseded by build.py)
sources/{era}/            Downloaded USGS GeoTIFFs (gitignored)
warped/{era}/             EPSG:3857 warped intermediates (gitignored)
tiles/{era}/              Tile pyramids (gitignored)
```
