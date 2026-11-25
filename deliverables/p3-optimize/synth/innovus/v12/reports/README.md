# V12 rebuild sign-off evidence

All files were produced by Innovus 21.10 on `vm002`.  Absolute reports/logs
are under `build/v12-rebuild/` on the server.

| file | contents |
|---|---|
| `signoff.summary.gz` | `timeDesign -postRoute` summary: setup WNS +0.001 / TNS 0, hold WNS +0.208 / TNS 0, DRV table |
| `signoff.paths.rpt` | 20 worst setup paths (OCV, SI off, post-route extraction) |
| `signoff.hold.paths.rpt` | 20 worst hold paths |
| `signoff_drc.rpt.gz` | full `verifyGeometry -noOverlap -antenna` report |
| `signoff_drc.summary.txt` | DRC category counts: 35 via-vs-SRAM-pin-feed OBS, 128 same-net via spacings, 0 wiring/NSMETAL/overlap; antenna markers are PG-only |
| `opt_final.summary.txt` | final two-pass `optDesign` summary (setup/hold/DRV) |
| `floorplan2_pg_summary.txt` | floorplan PG DRC: 0 wiring/short/spacing/NSMETAL/overlap; `verifyPowerVia` passes |

The 35 `SHORT` markers are `Regular Via of Net … & Blockage of Cell <sram>`
at the SRAM bottom-edge data pins.  The via sits on the same-net met4 pin
feed that the macro abstract marks as `OBS`; it is not a net-to-net short.
See the DRC caveat in `../V12_REBUILD_REPORT.md`.
