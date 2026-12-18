# Step 03 — mathematical and validation standards

Status: implementation submitted; test and pilot workflow pending. This is a reference numerical kernel, not a full climate reconstruction or attribution study. Step 02 remains partial.

## References
- WMO standard climate normals: https://community.wmo.int/site/knowledge-hub/programmes-and-initiatives/climate-services/wmo-climatological-normals
- WMO historical monitoring baseline 1961–1990: https://wmo.int/media/news/wmo-publishes-global-update-of-climate-datasets
- CF cell bounds and area metadata: https://cfconventions.org/Data/cf-conventions/cf-conventions-1.7/build/ch07.html
- WeatherBench 2 forecast benchmark: https://doi.org/10.1029/2023MS004019
- HadCRUT5 methodology: https://doi.org/10.1029/2019JD032361
- Attribution methodology and limitations: https://www.ipcc.ch/report/ar6/wg1/chapter/chapter-10/

## Normative project decisions
1. Preserve native units, time calendars, longitude convention, grid bounds, vertical coordinates, source versions and QC. Convert only via explicit validated adapters. Never interpret missing as zero. Distinguish air temperature, sea surface temperature and atmospheric layer temperature.
2. On spherical latitude-longitude cell bounds, area weight is longitude width in radians multiplied by sin(north) minus sin(south); radius cancels for averages. Prefer published cell area on native curvilinear grids. Report valid area fraction alongside mean; default project threshold 80%, configurable and not a WMO rule. No full-global label for inadequate coverage. For cross-source comparisons use identical masks, common periods and explicitly documented remapping; conservative remapping for extensive quantities.
3. Use 1991–2020 for recent climatological normals, 1961–1990 for fixed historical anomaly comparisons, and 1850–1900 when comparing to preindustrial proxy conventions where coverage supports it. Baseline changes shift anomaly levels, not slopes on identical samples. Monthly baseline needs month-specific values; annual pilot requires every baseline year and complete annual inputs. Do not use incomplete current year. Native uncertainty ensembles and joint temporal covariance must be retained; subtracting an estimated baseline induces covariance.
4. Trend reference: OLS slope in degrees C/decade, plus Newey-West HAC standard errors with Bartlett weights and explicit lag. For annual pilot report lag 1, 3 and 5 and approximate normal 95% intervals. These intervals address residual serial dependence conditional on the series, not total observational or structural uncertainty; sensitivity to start/end dates and dataset ensembles required. No causal conclusion from slopes. Do not fit across missing years without a documented time-aware estimator.
5. Forecast scores: area-weighted bias (forecast minus observation), MAE, RMSE, ACC with declared independent climatology and ensemble CRPS using empirical ensemble distribution. Common valid times, lead times, variables and grids. Compare persistence and climatology; no ranking across mismatched cases. Precipitation needs specialized thresholds and probabilistic scores; ACC/RMSE alone insufficient.
6. Climate simulations: compare distributions and trends conditional on forcing scenarios and internal variability; never score as initialized weather. Attribution needs physical forcings, DAMIP experiments, covariance, alternative specifications and held-out validation. Not implemented in this step.
7. Preserve data source, SHA256, exact code revision, metrics settings, date range, exclusions, and negative results. Synthetic fixture tests must be labeled. Real-data pilot is not a replication of station-level global reconstruction. HadCRUT variants share observations and are not independent datasets.

## Pilot specification (fixed before execution)
Download both HadCRUT 5.2.0.0 annual summary CSVs (max 1 MiB each), compute SHA256, require complete common years 1901–2025 and 1979–2025; baseline 1961–1990 and 1991–2020. Exclude 2026. Compare mean level difference, slopes, and HAC uncertainty sensitivity. Report all cases; do not choose periods based on results. Report source-provided interval columns as validated but do not treat their annual intervals as independent trend uncertainty. Retain JSON receipts, not source files.

## Gates
Unit tests: spherical area, masks/coverage, explicit missing and invalid inputs, baseline invariance, linear trend, HAC, paired forecasts, zero-spread CRPS, and malformed time axes. Hosted pilot: both files decode and pass coverage and uncertainty-column checks; actual numerical results and hashes retained. No claims of step completion until workflow evidence is inspected. No real gridded forecasting or attribution qualification yet.

## Verified closeout
Run 50175209377, job 154733422103: 15/15 unit tests passed and both HadCRUT files retrieved with SHA256 matching Step 02. Excluded 2026. Conditional OLS/HAC lag 3 trends (°C/decade):

| Period | Infilled | Non-infilled |
|---|---:|---:|
| 1901–2025 | 0.1032148 [0.0890340, 0.1173956] | 0.1004349 [0.0872565, 0.1136134] |
| 1979–2025 | 0.2072271 [0.1768795, 0.2375746] | 0.1944660 [0.1668937, 0.2220384] |

Baseline changes left slopes unchanged to numerical precision. Both products share inputs; not an independent attribution result. Bounds reflect conditional regression residual uncertainty, not total observational uncertainty. Evidence: https://github.com/SouthPaw302/EarthObservatory/actions/runs/50175209377 . Step 03 passes its bounded gate; future gridded scores, independent reconstruction and attribution require their own qualification.
