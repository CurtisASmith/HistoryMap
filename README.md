# HistoryMap — Elsinore Area Historical Map Viewer

> **Disclaimer:** This is a personal hobby project, shared as-is for anyone who finds it useful. It is not production-quality code — there is no error handling, no tests, and no guarantees of correctness or stability. Use at your own risk.

Interactive historical map overlay covering the USGS Elsinore 30′ quad area
(33°30′–34°00′N, 117°00′–117°30′W). Toggle between three historical eras over
modern satellite, street, or USGS topo basemaps.

## Historical layers

| Era | Source | Scale | Cells |
|-----|--------|-------|-------|
| ~1901 | USGS 1:125,000 — Elsinore, San Jacinto, San Gorgonio quads | 30′ | 3 |
| 1942 | USGS 1:62,500 — Lake Elsinore, Riverside, Perris, Hemet, Murrieta, Banning, San Bernardino | 15′ | 7 |
| c.1953 | USGS 1:24,000 — 24 named 7.5′ quads, ~1953–54 | 7.5′ | 24 |

All GeoTIFFs sourced from the [USGS National Map / TopoView](https://ngmdb.usgs.gov/topoview/)
— pre-georeferenced, no manual GCP alignment required.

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

## Serving

### Local dev

```bash
bash serve.sh   # http://localhost:8080
```

### LAN via nginx

Config is at `~/openwebui/historymap-nginx.conf`. To activate:

```bash
sudo ln -s ~/openwebui/historymap-nginx.conf /etc/nginx/sites-available/historymap
sudo ln -s /etc/nginx/sites-available/historymap /etc/nginx/sites-enabled/historymap
sudo nginx -t && sudo systemctl reload nginx
```

Then open: **https://192.168.5.5:8449**

Tiles are served directly by nginx with 30-day cache headers — no Python process needed.

## Stack

- **Data**: USGS Historical Topographic Maps via TNM API
- **Georeferencing**: pre-applied by USGS; `gdalwarp` reprojects to EPSG:3857 and clips collar
- **Mosaicking**: `gdalbuildvrt` per era, `gdal2tiles.py` for tile pyramids
- **Frontend**: [MapLibre GL JS](https://maplibre.org/) with era switcher, base layer switcher, opacity slider
- **Base layers**: ESRI World Imagery (satellite), OpenStreetMap (street), USGS National Map (topo)
- **Server**: nginx (LAN) or `python3 -m http.server` (local dev)

## Files

```
build.py                  Pipeline: query API → download → warp → mosaic → tile
serve.sh                  Local dev server (port 8080)
index.html                MapLibre GL viewer
georeference.sh           Original manual GCP pipeline (superseded by build.py)
sources/{era}/            Downloaded USGS GeoTIFFs (gitignored)
warped/{era}/             EPSG:3857 warped intermediates (gitignored)
tiles/{era}/              Tile pyramids (gitignored)
```
