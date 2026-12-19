# PlanetaryOverwatch website integration

The static Netlify page embeds Godot 4 in `/simulation/index.html`. The parent dashboard listens for a same-origin `earthobservatory-godot` readiness message rather than treating an iframe load as proof that the engine is running. Camera orbit/zoom, dataset selection, reference grid and atmosphere controls are passed to the Godot scene.

The simulation is a native Godot 4 renderer compiled to WebAssembly, **not** a CSS globe substitute. If WebGL or the export fails, the page exposes a clear error instead of claiming a working scientific simulation.

To build: `bash scripts/build_web.sh`. The script downloads the pinned upstream Godot 4.4.1 binary and official export templates and writes the browser export under `web/simulation/`. The GitHub Actions workflow validates the JavaScript, runs the export and provides a previewable site artifact.

**Science:** In a reproducible qualification environment, set `EARTHOBS_FETCH_SCIENCE=1` to attempt loading NOAA-derived, source-verified SST and terrain bundles. Scientific data failures leave those layers unavailable and do not create replacement observations. The live public feed, full historical playback and global model comparison are not yet deployed. The time control therefore remains disabled.

**Netlify:** `netlify.toml` must invoke `bash scripts/build_web.sh` and publish `web`. Deploy the `main` branch only after browser qualification. Do not commit downloaded render outputs or bulk archives. The site is designed for the PlanetaryOverwatch Netlify project, but no production deployment is claimed.

**Acceptance gate:** Verify the CI export artifact, browser startup in real WebGL-capable browsers, actual layer rendering with verified source bundles, and responsive UI before the production merge. Browser run artifacts and a green workflow alone do not prove that Netlify is serving the update.
