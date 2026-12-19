# EarthObservatory / PlanetaryOverwatch master development roadmap

## Governing architecture
The objective is an evidence-bound **general scientific simulation and rendering laboratory**, not a fixed Earth globe or an animated weather dashboard. The deterministic mathematical state, constraints, observations, simulation/scenario/forecast class and provenance are authoritative. Renderers are interchangeable consumers, not sources of scientific facts. "Render anything" means any supported **qualified** scientific state and geometry, extended by adapters; it is not a claim that every discipline, physical solver or source dataset is already supported.

- **PossiblyEngine** owns candidate mathematical spaces, evidence constraints, identity and provenance; prefer its real published APIs over duplicating the solver. It is not automatically qualified for meteorological prediction.
- **EarthObservatory** owns scientific source normalization, physics/domain calculations, model verification, archive receipts and simulation admissibility.
- **Godot 4** owns interactive WebAssembly/3D scene navigation, mapped scalar fields and user controls.
- **GodRender** owns high-fidelity offline rendering/export and independent production media QC; do not turn generated artistic output into scientific measurements.
- **NeuralMesh** can schedule bounded authorized research/compute and project-scoped retrieval, not certify numerical correctness.
- **Netlify / PlanetaryOverwatch** is the public interaction gateway. Persistent workers and storage are separately provisioned.

## Original scientific phases (01–20): preserve historical evidence
01 International literature and dataset inventory — initial screening complete.
02 Source accessibility, licensing and provenance — partial; user-deferred items remain open.
03 Mathematical standards and numerical validation — bounded gate passed.
04 Existing-technology interface patterns — bounded gate passed; live reuse outstanding.
05 Durable archive and distributed processing — bounded gate passed; production storage not provisioned.
06 Live observation/forecast ingestion — bounded gate passed; continuous service absent.
07 Historical stations, satellites and reanalysis — bounded gate passed.
08 Ocean, solar, cryosphere and paleoclimate — bounded gate passed.
09 Native Godot interactive Earth — merged; final human visual acceptance outstanding.
10 Netlify-ready Godot Web export, terrain and SST playback — merged; actual public simulation not independently verified.
11 International model comparison — GFS/IFS scoped metadata; more providers and paired scores outstanding.
12 Scientific calculations workspace — user-provided paired score tool merged; full scientific notebook outstanding.
13 Independent global temperature reconstruction — qualified HadCRUT variant pilot only, not independent.
14 Bias/urbanization adjustment study — limited shared-input sensitivity pilot, not a comprehensive audit.
15 Natural and anthropogenic attribution — pending source-backed physical experiments.
16 Historical model/forecast evaluation — scoring kernel built, paired historical samples pending.
17 University/laboratory replication — nine studies indexed; independent replications pending.
18 NeuralMesh and project-scoped Second Brain — contract-only, live link unqualified.
19 Security/performance/scientific release — bounded CI, comprehensive production checks pending.
20 Netlify public deployment and continuous ingestion — not verified.

## Simulation fabric — next ten-item engineering batch (21–30)
21. Inventory and pin actual PossiblyEngine, GodRender and NeuralMesh revision/interface capabilities; verify importability, rights and runtime prerequisites.
22. Publish a versioned schema for admissible simulation requests and source evidence, with strict bounds and reject-by-default unsupported claims.
23. Build project-scoped immutable simulation state/receipts with source SHA-256, solver revision, units, domain, period, parameters and output digests.
24. Implement a narrow **actual real-source** exploratory numerical operation using qualified NOAA ERSST SST frames, explicitly a diffusion/sensitivity experiment, **not** a validated climate prediction or substitute for PossiblyEngine.
25. Verify determinism, mass/mean conservation over masks where applicable, stability bounds, failure conditions, distinct scenario versus historical observation labels and replay integrity.
26. Implement adapters that hand scientific state and coordinates to native Godot, and optionally invoke the actual pinned PossiblyEngine navigator in a separate provenance-labeled synthetic demonstration.
27. Add a GodRender-compatible hashed renderer handoff manifest and offline rendering receipt interface; full GodRender media execution is a separate qualification gate.
28. Specify distributed worker request/receipt schemas compatible with bounded authorized execution; no automatic GitHub job dispatch, cross-repo secrets or production simulation claims.
29. Add a local project-scoped simulation library and deterministic replayer for qualified scenarios, separate from the scientific source archive and without exposing private archives to the public website.
30. Qualify the whole batch with unit tests, pinned upstream bridge smoke tests where possible, Godot browser packaging, and a consolidated PR. Do not call production ready before a real user browser acceptance and deployment audit.

## Acceptance rules
Input data, theoretical physics, numerical scenario, model forecast, observation and illustration have separate labels. Do not manufacture inputs when a provider is unavailable. Record units, coordinate reference, time, digest, derivation, source rights and uncertainty or an explicit unknown. No engine runs just because the UI renders; no model skill from mismatched samples. Test fixtures are synthetic and always labeled. Do not claim universal physical predictive validity.

## Interactive simulation laboratory — batch 31–40
31. Define bounded experiment presets and distinguish observation, scenario, prediction and generated illustration.
32. Compute reproducible parameter sweeps on source-verified NOAA ERSST frames.
33. Publish per-variant deterministic diagnostics and source provenance.
34. Store private immutable scenarios in project-scoped SQLite with content-addressed objects.
35. Verify saved object hashes and receipts on retrieval; reject corruption and tampering.
36. Display multiple verified scenario variants through the native Godot 4 WebAssembly viewer.
37. Produce renderer handoff and output proof without claiming a completed GodRender film.
38. Define strict bounded job requests and validate scoped worker receipts; distributed execution separately gated.
39. Publish browser-visible experiment summaries only; no private database or raw source redistribution.
40. Qualify numerical tests, NOAA ingestion, Godot export and cross-repo adapters before consolidated merge.

These bounded mathematical diffusion experiments are **not** physically validated ocean or climate forecasts.

## Unified simulation studio — batch 41–50
41. Select an existing source-bound experiment directly from its result card.
42. Confirm that Godot loaded its exact bundled result identifier; distinguish unavailable presets.
43. Compare each run with zero diffusion on the identical NOAA ocean mask.
44. Export a portable JSON result summary; keep private state outside the public bundle.
45. Run and reconcile independent bounded CPU tasks against serial digests.
46. Render one EarthObservatory scenario via the pinned GodRender engine and exact Godot scene, with input and output receipts.
47. Publish an exact build revision for deployment verification; omit unavailable NOAA layers.
48. Exercise the interactive website, including exact scenario selection, and test the render and numerical contracts.
49. Keep hosted NeuralMesh execution, additional physical solvers and production persistence behind separate authorization and qualification.
50. Deliver one consolidated PR and verification evidence; separately verify the exact Netlify preview before production promotion.

## Run your own experiment — batch 51–60
51. Select only a bundled, source-verified NOAA ERSST month.
52. Bound diffusion strength and iterations in both the form and the Godot engine.
53. Run the scenario in the existing Godot viewer without a hosted job.
54. Toggle between the chosen NOAA reconstruction and computed result; show paired changes.
55. Export a local recipe with the source fingerprint, solver and comparison diagnostics.
56. Replay that recipe against the pinned NOAA source using the existing Python solver; compare diagnostics rather than claiming cross-runtime byte identity.
57. Use the verified replay as the input for an offline GodRender shot and receipt.
58. Qualify an authorized live project-scoped worker separately; no owner credential or paid service is required for the browser run.
59. Check browser interaction, replay, export, and existing playback together.
60. Verify the exact Netlify build and confirm before promotion to production.
