# Versioned simulation source and render contract
**Scope:** Step 21–30 exploratory integration; not universal physical prediction or a deployed worker.

`earthobs.scenario.v1` has exactly `schema`, `operation`, `source_sha256`, `period`, and `parameters`. This release admits only `masked_diffusion_experiment`, verified source bytes, the native NOAA ERSST reconstruction grid/month, a finite coefficient in [0,0.24] and 1–128 deterministic steps.

The solver preserves the measured reconstruction and creates a **separate** scenario. Its 4-neighbor operator uses a periodic longitude seam, masks coastlines with zero flux, fixes the polar bounds, and tests unweighted numeric conservation. This is a controlled numerical transformation; it lacks dynamical ocean transport, wind and radiative forcings and is **not** a climate forecast. Its numerical grid sum is not an area-weighted global climate metric. Scenario files cannot be substituted for observations.

The canonical output and provenance receipt include request/source/result digests, code identifier, classification and numerical diagnostics. All file operations are project-scoped. No arbitrary file execution, network-provider URL supplied by a request, unlimited worker counts, private credentials or unreviewed shell.

**Upstream adapters:** PossiblyEngine `e2a3d766ddd12b5a642504c4fa6406f8c7109dfa`, `possibly.navigator` provides a real CLI for the synthetic terrain solver; its output must remain `synthetic`. GodRender `794f891e87d560ffd22c67d5b6b879a8c5592407`, `render/native_scene_inputs.py` requires role-to-asset SHA256 and binds `bound_inputs.json`. The project creates the validated render handoff but does **not** claim GodRender has processed the scene unless a real GodRender receipt is returned and verified. NeuralMesh does not authenticate the physics.

Future source adapters may support other sciences after separate schema, rights, data, unit, solver and visual acceptance gates.
