#!/usr/bin/env bash
# Serves the app at http://localhost:8080
# Tiles are loaded via relative path and require a real HTTP server (not file://)
PORT=${1:-8080}
echo "Open: http://localhost:$PORT"
python3 -m http.server "$PORT"
