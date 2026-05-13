#!/usr/bin/env bash
set -euo pipefail

SRC="topo-ca-elsinore-1898.jpg"
GCP_TIF="elsinore-1898-gcp.tif"
WARPED_TIF="elsinore-1898-warped.tif"
TILES_DIR="tiles"

echo "==> Step 1: Assign GCPs to source image"
# GCPs: pixel col, pixel row, lon (deg E), lat (deg N)
# Neatline corners: top=241, bottom=3376, left=165, right=2784
# Quad bounds: 33°30'–34°00'N, 117°00'–117°30'W
gdal_translate \
  -of GTiff \
  -a_srs EPSG:4326 \
  -gcp 165  241  -117.5    34.0   \
  -gcp 827  241  -117.375  34.0   \
  -gcp 1486 241  -117.25   34.0   \
  -gcp 2111 241  -117.125  34.0   \
  -gcp 2784 241  -117.0    34.0   \
  -gcp 165  1048 -117.5    33.875 \
  -gcp 2784 1054 -117.0    33.875 \
  -gcp 165  1779 -117.5    33.75  \
  -gcp 2784 1837 -117.0    33.75  \
  -gcp 165  2564 -117.5    33.625 \
  -gcp 2784 2616 -117.0    33.625 \
  -gcp 165  3376 -117.5    33.5   \
  -gcp 849  3376 -117.375  33.5   \
  -gcp 1463 3376 -117.25   33.5   \
  -gcp 2099 3376 -117.125  33.5   \
  -gcp 2784 3376 -117.0    33.5   \
  "$SRC" "$GCP_TIF"

echo "==> Step 2: Warp to Web Mercator (EPSG:3857)"
gdalwarp \
  -r bilinear \
  -t_srs EPSG:3857 \
  -tps \
  -co COMPRESS=LZW \
  -co TILED=YES \
  -dstnodata 0 \
  "$GCP_TIF" "$WARPED_TIF"

echo "==> Step 3: Generate tile pyramid (zoom 8–15)"
rm -rf "$TILES_DIR"
gdal2tiles.py \
  --profile mercator \
  --zoom 8-15 \
  --resampling bilinear \
  --webviewer none \
  "$WARPED_TIF" "$TILES_DIR"

echo "==> Done. Tiles in ./$TILES_DIR"
