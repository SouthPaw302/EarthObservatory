# NOAA January and February 2025 comparison

PlanetaryOverwatch's **Compare NOAA experiments** section uses the same solver as
the individual experiment cards. Change diffusion strength to compare 0.06 and
0.12 (eight iterations each). It works without Godot or a model runner.

For each valid ocean grid cell, calculate `response = scenario − own month’s
zero-diffusion result`. Calculate the paired contrast as February response
minus January response. All three summaries use the same matched cells on the
2° NOAA ERSST v5 grid. Mean, RMS and maximum absolute response are **unweighted**.
They do not measure observed February-minus-January SST, climate trend, model
skill, or forecast error.

NOAA NCEI ERSST v5 ([DOI](https://doi.org/10.7289/V5T72FNM)) source bytes must
match the existing EarthObservatory evidence registry. The report binds each
month to its input, baseline, solver and result fingerprints. It will not
publish if a source, coordinate grid, baseline or mask fails qualification.
It contains aggregate results, not the source arrays or private archives.

Download the full JSON to reproduce exactly (from the repository root with the
pinned netCDF4 and NumPy dependencies installed, as in the website build):

```sh
python -m scripts.compare_months --verify /path/to/earthobservatory-noaa-monthly-comparison.json
```

The CSV is a convenience export of the currently selected setting. The paired
difference uses both rows' evidence; its digest columns are intentionally empty
because it is not a separate solver result. The existing January globe presets,
local experiment recipes and GodRender/NeuralMesh integrations are unchanged.
