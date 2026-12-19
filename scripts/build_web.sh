#!/usr/bin/env bash
# Reproducible Godot 4 web export for the Netlify publish directory.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="4.4.1"
GODOT="/tmp/earthobs-godot-$VERSION"
TEMPLATES="$HOME/.local/share/godot/export_templates/$VERSION.stable"
if [ ! -x "$GODOT" ]; then
  curl --fail --location --retry 3 "https://github.com/godotengine/godot-builds/releases/download/$VERSION-stable/Godot_v$VERSION-stable_linux.x86_64.zip" --output /tmp/earthobs-godot.zip
  mkdir -p /tmp/earthobs-engine
  unzip -qo /tmp/earthobs-godot.zip -d /tmp/earthobs-engine
  cp "/tmp/earthobs-engine/Godot_v$VERSION-stable_linux.x86_64" "$GODOT"
  chmod +x "$GODOT"
fi
if [ ! -f "$TEMPLATES/web_release.zip" ]; then
  curl --fail --location --retry 3 "https://github.com/godotengine/godot-builds/releases/download/$VERSION-stable/Godot_v$VERSION-stable_export_templates.tpz" --output /tmp/earthobs-templates.tpz
  mkdir -p /tmp/earthobs-templates "$TEMPLATES"
  unzip -qo /tmp/earthobs-templates.tpz -d /tmp/earthobs-templates
  cp /tmp/earthobs-templates/templates/* "$TEMPLATES/"
fi
# Only source-backed data can enter the browser scene. A failed provider download
# leaves the corresponding Godot layer unavailable; it never generates stand-ins.
if [ "${EARTHOBS_FETCH_SCIENCE:-0}" = "1" ]; then
  python3 -m pip install --user netCDF4==1.7.2 numpy==2.2.6
  python3 scripts/globe_data.py || { echo "WARNING: verified SST unavailable; layer omitted"; rm -f godot/sst.json; }
  python3 scripts/globe_terrain.py || { echo "WARNING: terrain source unavailable; layer omitted"; rm -f godot/terrain.json; }
fi
mkdir -p web/simulation
"$GODOT" --headless --path godot --editor --import --quit
"$GODOT" --headless --path godot --export-release "Web" "$(pwd)/web/simulation/index.html"
test -s web/simulation/index.html
test -s web/simulation/index.wasm
test -s web/simulation/index.pck
echo "Godot 4 web export built into web/simulation"
