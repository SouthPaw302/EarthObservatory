# PO Field Guide: three explicit trust boundaries

1. **Public browser guide:** uses the approved FAQ records in
   `web/guide-evidence.json`. Text search works without a model. MiniLM
   feature extraction reuses NeuralMesh's pinned CPU/q8 browser checkpoint
   (`Xenova/all-MiniLM-L6-v2`, 751bff3, Apache-2.0; runtime 3.5.2).
   It ranks records on device; it doesn't invent a response or infer current weather.
   Models load only when requested. Weights are checked at build and aren't in Git.
   No question, project token, private file, or analytics data is sent by the guide.
2. **Owner-run qualification:** the existing project-scoped NeuralMesh
   `/api/connect` route remains stateless. Its manual **guide** option on main
   tests one fixed question against a bounded subset of the same public records.
   Only an accepted exact evidence ID and sanitized receipt are retained.
   No public runner endpoint, arbitrary task dispatch, or memory permission change.
   The new live guide job requires a separately deployed/approved main revision;
   mocked tests are not live runner qualification.
3. **Private notes:** `python -m scripts.private_guide --local-drive-export "/path/to/PO-export.json" "query"`
   is owner-local search for a deliberately selected JSON file from the
   project's synchronized Drive folder. The shape is
   `{"schema":"earthobs.private-guide.v1","project":"earth-observatory","records":[{"project":"earth-observatory","title":"...","excerpt":"...","source_id":"DriveFileIdHere"}]}`.
   There is no automatic Drive credential or private memory access from PO:
   the export must be prepared and run on the owner's machine, never published,
   and never passed to public Actions or the visitor guide. The separate NeuralMesh
   private Drive writer is not PO's data entitlement.

Evidence classes stay visible. Do not promote model answers to observations,
hide stale dates, or render a future weather layer in place of missing data.

The separate Asheville weather control uses the fixed NOAA Aviation Weather Center KAVL public
observation endpoint through a Netlify function. It validates station
identity, observation time, and numeric ranges of decoded METAR fields and displays absent measurements as
"not reported". Reports older than four hours are unavailable, not silently
reused. This is an airport station reading, not conditions at a particular
terrain coordinate, a map overlay, a forecast, or radar.
