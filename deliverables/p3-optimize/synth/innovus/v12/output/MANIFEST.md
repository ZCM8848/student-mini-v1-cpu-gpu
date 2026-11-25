# V12 rebuild output manifest

Generated 2026-11-25 on `vm002`.

Server directory (authoritative):
`/home/stu3/Desktop/student-mini-v1-cpu-gpu/build/v12-rebuild/output/`

| file | uncompressed bytes | SHA-256 (uncompressed) | in git |
|---|---:|---|---|
| `6_final.def` | 96,359,485 | `ee5666b7fcb017ff7e3b909d9ae795f6d04660fa0649a2cebbc61b62910dc0fa` | as `6_final.def.gz` (10,249,549 B) |
| `6_final.v` | 11,682,974 | `55543766b42a14989eb114d1b3bfe7a62861bb442300847403a082fcd015acaf` | as `6_final.v.gz` (900,795 B) |
| `6_final.sdc` | 5,980 | `f0e124d16be40d7dd2330321c548b9ff32f6b252f5beaf1037ed5e5cbdcce3ea` | plain |
| `6_final.spef` | 82,923,581 | `6fc5334df24de5d2bbfb29acc02e12834cca7b67887c2711c53e7c8b4e99bc01` | as `6_final.spef.gz` (21,539,271 B) |
| `6_final.gds` | 142,975,206 | `19bfa5ce26436c01fe011799516cb8a312d779437fd4a93dade445e8c262daec` | server only (`*.gds` is git-ignored) |

The `.gz` files are gzip -9 of the uncompressed outputs; `SHA256SUMS` hashes
the uncompressed files.  `6_final.gds` is the `streamOut -merge` of 27 GDS
files (stdcells + SRAM + 25 ROM banks).

Sign-off evidence is in `../reports/`; the full report is
`../V12_REBUILD_REPORT.md`.
