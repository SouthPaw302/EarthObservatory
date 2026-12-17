# Step 02 — source access, rights and lineage (2026-12-17)

Status: PARTIAL. Public catalogue pages and methodology verified; direct local downloads failed (DNS/network restriction), HadCRUT CSV web fetch unavailable. NOAA country-code metadata view accessible, not a meteorological sample. No raw dataset hashes or format qualification yet. Do not infer that provider endpoints are down. Hosted qualification is required.

## Source decisions
- NOAA GHCN-M v4 archive lists QCU unadjusted (45,995,613 bytes) and QCF adjusted (44,232,117 bytes) as of Dec 16 2026. The archive is mutable; record download UTC, final URL, headers and SHA256. Compare matching station-months and retain QC flags. GHCN is land only.
- NOAA GFS via NOMADS GRIB subset; forecast initialization and lead time are not observation times. Use HTTPS/GRIB filtering, not retired OpenDAP access.
- ECMWF Open Data: 0.25 and 0.1 degree GRIB2 forecasts, rolling archive, CC BY 4.0 plus terms. Only request needed fields using indexes and ranges. ERA5 is separately licensed CC BY 4.0; 1940 onward reanalysis, not a live observation.
- INM-CM5-0 and INM-CM5-H: WDCC metadata documents license transition to CC BY 4.0 on 2022-09-27. Russian model simulations are not operational weather feeds. Verify each exact file/version and license metadata. Historical forcing is shared across CMIP6 models; model agreement is not independent observational confirmation.
- Russian RIHMI-WDC: registration may be required. Roshydromet's open-data portal publishes broad reuse terms, but do not assume those terms extend to every RIHMI archive. Historical 223-station former-USSR collection is a possible alternative; trace duplicates against GHCN.
- China CMST 2.0: Sun et al. (2022) links versioned Figshare data and C-LSAT land series. Published data availability does not settle exact dataset license; review repository metadata before redistribution. CRA1.5 published as hourly 0.1-degree reanalysis, actual access and rights pending. Include China-origin observations and forecasts separately; neither is yet qualified.
- HadCRUT 5.2.0.0: UK Met Office/UEA, released 2026-09-18, OGL v3. Includes analysis and non-infilled products with 200 ensemble members; baseline 1961–1990. CRUTEM5 + HadSST4. Compare common coverage and preserve ensemble uncertainty.
- Berkeley Earth generally CC BY-NC 4.0; do not use in commercial redistribution without appropriate permission.
- Argo: public access; verify specific product terms and QC, use delayed-mode when appropriate.

## Data volume decisions
For float32 global regular lat/lon fields, 0.25 degree = 1440×721×4 = 4,152,960 bytes per field/time; hourly for 365 days ≈36.38 GB per variable per year uncompressed. 0.1 degree ≈25.93 MB per field/time or 227.18 GB per variable/year; actual compressed sizes differ. A 1-degree monthly global field ≈0.261 MB, about 3.13 MB per variable/year. Pressure levels multiply volumes. Start with monthly coarse global fields and bounded regional/high-resolution requests. No bulk archives in Git or GitHub artifacts; retain small checksum/validation receipts only. Raw data later belongs in scoped persistent storage.

## Acceptance
A sample must be fully received under a cap, decoded, have scientific units/coverage and source/version provenance recorded, and be permissible for intended use. Catalog/metadata receipts alone do not pass. The first hosted probe tests full bounded GHCN archives and two HadCRUT annual CSVs; China/Russia metadata discovery is separate, not observation qualification. ECMWF, ERA5, INM binary and CMST binary acquisition remain pending. Do not mark Step 02 complete until representative required families qualify or explicit scoped deferrals are agreed.

## Sources
See access.tsv; primary provider links and original research. No scientific trend or attribution experiment has been executed.
