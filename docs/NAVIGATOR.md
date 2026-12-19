# Virtual Navigator: the first journey

[PossiblyEngine](https://github.com/SouthPaw302/PossiblyEngine/tree/e2a3d766ddd12b5a642504c4fa6406f8c7109dfa)
owns the original evidence-constrained navigator and private scientific archive.
PlanetaryOverwatch is the public research viewer. It does not mirror the database
or expose private files, model jobs, or project credentials.

- **Earth:** Fly the Godot orbital camera to a place or pass latitude/longitude.
  The existing sample-based global terrain remains coarse. New lighting,
  water highlights and flight moves are illustrative. The month control selects
  only the NOAA ERSST source months actually present. Planet lighting is not a
  time-of-day or historical Earth model. Motion respects reduced-motion preferences.
- **Gaia:** 106 DR3 entries selected for the web research sample, not a complete
  census or all-sky survey. The archive was already collected and restored from
  the unmodified Step 15 multipart backup. The extractor verifies the existing
  SQLite checksum and layer digest, reads only the DR3 star layer, selects at most
  two relatively bright records per angular bin, and emits six public DR3 columns.
  The plotted positions are inverse-parallax estimates from the catalogue at
  ref epoch J2016.0, fixed in ICRS. Marker size and color are display choices
  (not measured color). The showcased star offers three samples of the same
  [PossiblyEngine parallax sensitivity method](https://github.com/SouthPaw302/PossiblyEngine/blob/e2a3d766ddd12b5a642504c4fa6406f8c7109dfa/possibly/stellar_reconstruction.py):
  distance(pc) = 1000/(parallax(mas) + offset × reported error).
  Offsets are -1, 0, +1; these are sensitivity cases, not probabilities or confidence
  bounds. Camera movement is illustrative and does not propagate the stars in time.
- **Roman:** Godot points to the sky direction of NASA's published
  [Fornax A observation](https://science.nasa.gov/asset/roman/fornax-a/):
  RA 03:22:41.7, Dec −37:12:30. The image loads from NASA only when selected.
  It is a false-color WFI composite, not simulated geometry. This is program
  1060, distinct from the older program 1006 catalogue already in PossiblyEngine.
  No Gaia match or radial distance is inferred from the Roman image.

## Credits and scope

Gaia data: European Space Agency (ESA), Gaia Data Processing and Analysis
Consortium (DPAC); DPAC funding includes the national institutions in the Gaia
Multilateral Agreement. [Gaia DR3 credit and papers](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/).
This sample is for noncommercial research use under [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/).
Image and processing credits are listed on the NASA Fornax A observation page.

For authorized local replay from the restored private database:
```sh
python -m scripts.build_navigator_sample --checkpoint /path/to/verified.sqlite --out /tmp/gaia-check.json
cmp /tmp/gaia-check.json godot/navigator/gaia.json
```
The renderer refuses a different sample digest or invalid coordinate/schema rows.
The original archive and raw observations are not part of any deployment.

## Asheville orbit-to-terrain pilot
The local camera switches scale from Earth orbit to a 0.01° × 0.01° tile near
Asheville, North Carolina. It does not fly a continuous physical trajectory
between the two scales. The tile uses snapshot elevations of the [NASA SRTM
GL1 v003](https://doi.org/10.5067/MEaSUREs/SRTM/SRTMGL1.003) product via
[OpenTopography](https://doi.org/10.5069/G9445JDF); NASA's [reuse clarification](https://forum.earthdata.nasa.gov/viewtopic.php?t=6107)
covers LP DAAC products. The local colors, lighting and 3× vertical relief
are illustrative. This is not a historical reconstruction. The geometry
and display metadata are generated from the existing PossiblyEngine SRTM
artifact; only the derived GLBs and citation metadata are bundled. Rebuild
using `python -m scripts.build_terrain_tile <verified SRTM archive>`.
Binary resources use `.glb.bin` to preserve the exact raw GLB bytes in the
Godot web pack; remove the final `.bin` for import into other tools.

The terrain-flight workflow produces a still, short GodRender workprint, and
separate ACE-Step score and Qwen narration candidates. The public site does
not dispatch or autoplay generation. Use the checked-in FLUX prompts only for
labeled optional illustrations; runner status does not imply media approval.
