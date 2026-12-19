#!/usr/bin/env bash
# Reproducible Godot 4 web export for the Netlify publish directory.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="4.4.1"
GODOT="/tmp/earthobs-godot-$VERSION"
TEMPLATES="${XDG_DATA_HOME:-$HOME/.local/share}/godot/export_templates/$VERSION.stable"
if [ ! -x "$GODOT" ]; then
  curl --fail --location --retry 3 "https://github.com/godotengine/godot-builds/releases/download/$VERSION-stable/Godot_v$VERSION-stable_linux.x86_64.zip" --output /tmp/earthobs-godot.zip
  mkdir -p /tmp/earthobs-engine
  unzip -qo /tmp/earthobs-godot.zip -d /tmp/earthobs-engine
  cp "/tmp/earthobs-engine/Godot_v$VERSION-stable_linux.x86_64" "$GODOT"
  chmod +x "$GODOT"
fi
if [ ! -s "$TEMPLATES/web_nothreads_release.zip" ] || [ ! -s "$TEMPLATES/web_nothreads_debug.zip" ]; then
  curl --fail --location --retry 3 "https://github.com/godotengine/godot-builds/releases/download/$VERSION-stable/Godot_v$VERSION-stable_export_templates.tpz" --output /tmp/earthobs-templates.tpz
  mkdir -p "$TEMPLATES"
  for template in web_nothreads_release.zip web_nothreads_debug.zip; do
    unzip -p /tmp/earthobs-templates.tpz "templates/$template" > "$TEMPLATES/$template.tmp"
    mv "$TEMPLATES/$template.tmp" "$TEMPLATES/$template"
  done
fi
# Only source-backed data can enter the browser scene. A failed provider download
# leaves the corresponding Godot layer unavailable; it never generates stand-ins.
if [ "${EARTHOBS_FETCH_SCIENCE:-1}" = "1" ]; then
  rm -f godot/sst_series.json godot/terrain.json godot/scenario.json godot/scenario_receipt.json godot/variants.json web/experiments.json web/monthly-comparison.json
  python3 -m pip install --user netCDF4==1.7.2 numpy==2.2.6
  PYTHONPATH=. python3 scripts/globe_series.py || { echo "WARNING: verified SST sequence unavailable; omitted"; rm -f godot/sst_series.json; }
  PYTHONPATH=. python3 scripts/globe_terrain.py || { echo "WARNING: terrain source unavailable; layer omitted"; rm -f godot/terrain.json; }
  if PYTHONPATH=. python3 -m scripts.run_scenario --month 2025-01 --coefficient 0.12 --steps 8 --out /tmp/earthobs-scenario; then
    cp /tmp/earthobs-scenario/scenario.json godot/scenario.json
    cp /tmp/earthobs-scenario/receipt.json godot/scenario_receipt.json
    if PYTHONPATH=. python3 -m scripts.run_experiments --month 2025-01 --output /tmp/earthobs-experiment; then
      cp /tmp/earthobs-experiment/variants.json godot/variants.json
      cp /tmp/earthobs-experiment/experiments.json web/experiments.json
    else
      rm -f godot/variants.json web/experiments.json
      echo "WARNING: experiment presets unavailable"
    fi
  else
    rm -f godot/scenario.json godot/scenario_receipt.json
    echo "WARNING: verified scenario unavailable; layer omitted"
  fi
  if ! PYTHONPATH=. python3 -m scripts.compare_months --output web/monthly-comparison.json; then
    rm -f web/monthly-comparison.json
    echo "WARNING: verified NOAA month comparison unavailable; omitted"
  fi
fi
mkdir -p web/simulation
PYTHONPATH=. python3 scripts/build_research.py
python3 - <<'PY'
import json, pathlib, hashlib, os, re, subprocess
root=pathlib.Path("godot")
rev=os.environ.get("COMMIT_REF","")
if not re.fullmatch("[0-9a-f]{40}",rev):
    rev=subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True).stdout.strip()
rev=rev if re.fullmatch("[0-9a-f]{40}",rev) else None
pathlib.Path("web/build-info.json").write_text(json.dumps({"revision":rev,"schema":"earthobs.web-build.v1"},sort_keys=True)+"\n")
layers={}
for name in ("terrain","sst_series","scenario"):
    path=root/(name+".json")
    if path.is_file():
        data=json.loads(path.read_text())
        origin=data.get("dataset") or data.get("source")
        if isinstance(origin,dict):
            origin=origin.get("name","NOAA ERSST v5")
        label="sst" if name=="sst_series" else name
        layers[label]={"available":True,"source":origin,
                       "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                       "periods":[f["month"] for f in data.get("frames",[])] if name=="sst_series" else [],
                       "kind":"reconstruction" if name=="sst_series" else ("numerical_scenario_not_prediction" if name=="scenario" else "terrain")}
    else:
        layers["sst" if name=="sst_series" else name]={"available":False,"reason":"Verified source unavailable or not fetched"}
pathlib.Path("web/layers.json").write_text(json.dumps({"scientific_layers":layers,"simulation_engine":"Godot 4.4.1","live_feed":False},sort_keys=True)+"\n")
PY
"$GODOT" --headless --path godot --editor --import --quit
"$GODOT" --headless --path godot --export-release "Web" "$(pwd)/web/simulation/index.html"
test -s web/simulation/index.html
test -s web/simulation/index.wasm
test -s web/simulation/index.pck
echo "Godot 4 web export built into web/simulation"
