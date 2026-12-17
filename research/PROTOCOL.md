# Scientific protocol (draft)

- Distinguish observation, retrieval, reanalysis, forecast, simulation, and proxy reconstruction. No AI-generated observations.
- Preserve raw files with source URL, provider, retrieval UTC, version, checksum, units, coordinate frame, coverage, license and uncertainty. Track parent datasets in a lineage graph.
- Record observation, forecast initialization, forecast valid and ingestion timestamps separately. Never substitute a forecast for a measurement.
- Predeclare regions, baselines, periods, masks, missing-value policy, weighting and metrics before evaluating. Use grid-cell area weights, common coverage tests, and separate land/ocean analyses. Use autocorrelation-aware intervals; retain all sensitivity and null results.
- Compare adjusted/unadjusted stations on matched station-month sets; test station relocations, instruments, rural/urban classification and coverage. Global combined surface temperature requires ocean data as well.
- Compare forecasts at identical lead times and valid times; use persistence and climatology baselines, RMSE, bias, ACC, ensemble CRPS and calibration. Compare to withheld observations where possible.
- Compare climate projections under archived scenarios, including differences between projected and realized forcing; separate uninitialized climate projections from initialized forecasts.
- Attribution: distinguish trend detection from cause; include greenhouse gases, aerosols, solar, volcanoes and internal variability; use CMIP6/DAMIP experiments, independent observations, uncertainty and sensitivity analyses. Do not infer cause from correlation alone.
- Display uncertainty, observation density, interpolation, provenance and data freshness. Publish reproducible commands and exact versions, including failures. No conclusion is a release requirement.
- First pilot: fetch small authorized samples from GHCN-M, ECMWF Open Data, ERA5, CMST and INM; check metadata and rights before redistribution. Begin with global monthly 1-degree products and bounded regions, not all hourly archives.
