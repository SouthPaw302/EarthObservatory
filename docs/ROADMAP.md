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
10 Netlify Godot Web export, terrain and SST playback — verified on the public deployment for bounded use.
11 International model comparison — GFS/IFS scoped metadata; more providers and paired scores outstanding.
12 Scientific calculations workspace — user-provided paired score tool merged; full scientific notebook outstanding.
13 Independent global temperature reconstruction — qualified HadCRUT variant pilot only, not independent.
14 Bias/urbanization adjustment study — limited shared-input sensitivity pilot, not a comprehensive audit.
15 Natural and anthropogenic attribution — pending source-backed physical experiments.
16 Historical model/forecast evaluation — scoring kernel built, paired historical samples pending.
17 University/laboratory replication — nine studies indexed; independent replications pending.
18 NeuralMesh project connection — [stateless live inference passed](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50444285150/job/155647687596); Second Brain access is disabled.
19 Security/performance/scientific release — bounded CI, comprehensive production checks pending.
20 Netlify public deployment verified for bundled data; no continuous ingestion or live feed.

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

## Shared simulation and rendering capabilities — batch 61–70
61. Pin evidence for the existing EarthObservatory, GodRender and NeuralMesh capabilities; distinguish code, a prior qualification, and an active connection.
62. Reuse the verified experiment library and its source/output digests as the record shared by different views. Do not introduce a second scientific source of truth.
63. Show paired numerical diagnostics in the plain browser without requiring Godot, a model or a network job.
64. Give the chart and Godot globe the exact same preset result identifier; never substitute a different result when a surface is unavailable.
65. Let Godot display a bounded local PNG as an optional visual reference, separately from its terrain, SST and numerical layers.
66. Reuse reviewed GodRender FLUX imagery and ONNX-derived visuals as explicitly illustrative PNG references. Do not treat an imported file as verified FLUX/ONNX output or as scientific evidence. No new model execution is required.
67. Retain the existing source-bound GodRender motion path and evidence. Keep unreviewed visual assets out of public site builds.
68. Reuse the existing authenticated NeuralMesh connection for separately authorized, stateless operations. Do not put secrets in Netlify frontend code or dispatch jobs from public controls. Generated explanations remain optional and out of this batch.
69. Test the browser chart without the engine, the matched preset in Godot, and rejection and clearing of local visual references without changing science state.
70. Deliver one consolidated PR with exact test evidence. Verify any Netlify preview before a separately approved production promotion.

## NOAA comparison without Godot — batch 71–80
71. Admit February 2025 from the existing pinned NOAA ERSST source registry.
72. Run the same two diffusion settings and zero-diffusion experiment on both months.
73. Require the same ordered grid, unchanged within-month baselines and matching ocean masks; reject mismatches without remapping or filling.
74. Compare the two diffusion responses cell by cell; report signed mean, RMS and maximum absolute change, with equal cell weights.
75. Carry both sources, both baselines, the solver version and both output fingerprints in one versioned report.
76. Publish the verified summary in the Netlify build; omit it on failed qualification without hiding the existing viewer.
77. Add a browser-only comparison view with a shared parameter selector and explicit non-forecast labeling.
78. Export the full reproducible comparison as JSON and the selected setting as CSV.
79. Test rejection cases, pinned-source replay, exact January identity, responsive browser behavior without Godot, and regression with Godot.
80. Deliver one consolidated PR and qualify its exact Netlify preview; production requires separate approval.

## Virtual Navigator — batch 81–90
81. Restore the existing PossiblyEngine Step 15 checkpoint by hash; do not start another ingestion campaign.
82. Extract an attributed, bounded Gaia DR3 research sample; keep private archive and evidence objects off the public build.
83. Make the 3D Navigator the entry point, with named Earth, Gaia and Roman destinations.
84. Add animated Earth flights to named destinations or valid coordinates and clear date controls for available NOAA months.
85. Improve Godot shading and camera motion without exaggerating what the sampled geometry can resolve.
86. Render the Gaia sample as navigable 3D points in one consistent ICRS-to-Godot transform.
87. Reuse PossiblyEngine's inverse-parallax sensitivity method and let the public try nearer, central and farther interpretations of one measured star.
88. Point to the published Roman target in its measured sky direction and show the attributed source image as an observation, not a 3D reconstruction or a Gaia cross-match.
89. Keep detailed methods, experiment controls, data provenance and exports in a dedicated Science Lab.
90. Qualify native and browser destinations plus the existing Godot/NOAA/GodRender flows in one PR; verify the matching Netlify preview before any separate production approval.

First proof is a bounded journey, not arbitrary historical Earth/weather coverage, a full-sky catalogue mirror, a Roman 3D model, or a planet-scale high-resolution terrain streaming system.

## Orbit-to-terrain pilot and model audio — batch 91–100

91. Restore the pinned Asheville SRTM sample from the existing PossiblyEngine archive by SHA-256.
92. Build bounded glTF terrain at two levels of detail with attributable elevation and clearly illustrative materials.
93. Stage a globe approach followed by a local Godot descent, with reduced-motion and camera controls.
94. Keep coordinates/date controls bound to known coverage; the tile is static elevation, not period weather.
95. Make Gaia records individually selectable, retaining same-source parallax sensitivity.
96. Keep the Roman observation at its measured angular position; do not invent radial depth.
97. Produce a moving GodRender proof and still bound to both terrain meshes and the source manifest.
98. Generate separate musical and narration stems on pinned GodRender CPU profiles; mix a review workprint.
99. Qualify terrain mesh integrity, desktop/mobile interaction, and regressions. Use only public-source inputs in the qualification workflow; never include private archive files. Do not publish workprints in the deployed site without review.
100. Deliver one PR and verify the exact preview; review media and approval before production.

## Scene-first testing preview — batch 101–110
101. Select a bounded official weather observation series with discoverable source and timestamp.
102. Render that series in a separate weather globe view, distinct from the navigable 3D globe and the forecast/simulation classifications.
103. Add user-started playback, timeline, pause on leaving the view, and explicit missing-data handling.
104. Match official aerial imagery to the bounded Asheville location.
105. Add a bounded, attributed OpenStreetMap roads and places layer.
106. Expose imagery and map features in the Asheville scene's map tools without inventing 3D reconstruction.
107. Give the scientific scene first claim on screen space; make current mode, destination and evidence discoverable.
108. Expose the playable GodRender workprint, point-of-use sources, and the Field Guide's local-model status.
109. Keep existing Godot, science and guide tests; add mobile/keyboard and end-to-end preview acceptance.
110. Submit one verified preview for owner testing; no merge or production deployment without separate approval.

[Owner test script and design evidence](PO_TEST_PLAN.md). Automated validation is not a human usability study.
