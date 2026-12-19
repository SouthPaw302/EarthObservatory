# Shared capabilities (61–70)

EarthObservatory owns the numerical solver, units, input and output digests, and
interpretation limits. Renderers and models consume an existing result; they
cannot change what counts as observation, reconstruction, or scenario.

| Capability | Reuse and qualification | Website behavior |
|---|---|---|
| Python and plain browser | Existing NOAA solver and verified experiment library. The visual summary uses the published comparison against the zero-diffusion reference. | View diagnostics even when the Godot export is unavailable. |
| Godot 4 | Existing WASM viewer and bundled preset ID. | Open the exact same preset on the globe. |
| GodRender | [Pinned revision and specialist registry](https://github.com/SouthPaw302/GodRender/tree/794f891e87d560ffd22c67d5b6b879a8c5592407/studio), [EarthObservatory source-bound motion proof](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50433694878/artifacts/17286843851). | The existing motion render path is retained. No new model or renderer job is triggered by the website. |
| FLUX / ONNX visual reference | Use an approved GodRender PNG output, e.g. FLUX artwork or a colorized derivative from an existing ONNX specialist. This import does **not** certify the input's model, license, or provenance. | Optional labeled image within Godot, selected from the visitor's device. PNG only, 1 MiB and 1024 × 1024 max, in memory, no upload. |
| NeuralMesh | [Existing production scope and result proof](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50444285150/job/155647687596), exact [NeuralMesh worker](https://github.com/SouthPaw302/NeuralMesh/actions/runs/50444331077), owner memory disabled. | Public page links to the evidence; operator calls still use the existing project-scoped SDK and authorized workflow. No arbitrary public dispatch or new credentials. |

The chart is derived from the same admitted NOAA experiment card as the globe.
A missing/malformed comparison hides its chart control. Local PNGs do not
alter coordinates, scientific values, input/output hashes, recipes, or reports.
The PNG is a corner reference inside Godot, not a georeferenced texture.
