# figures-new — SKY130HD 芯片内部图版

Light-theme, vector-first plate set for **《两颗芯片，一种答案》** (64-page A4 technical report; SKY130HD 100 MHz CPU + GPU SoC). Everything in this folder is new. No existing report file, metric, or asset was modified; `demo/` was neither read nor used, and no existing project image was copied.

## 1. Files

| Role | Vector | Preview | Canvas |
|---|---|---|---|
| Required · INTERCONNECT STACK (full plate) | `metal-stack.svg` | `metal-stack.png` | SVG 1800×1125 viewBox; PNG 3600×2250 px |
| Required · INTERCONNECT STACK (title-free, page-ready) | `metal-stack-clean.svg` | `metal-stack-clean.png` | SVG 1800×972 viewBox; PNG 3600×1944 px |
| Required · ANTENNA EFFECT (full plate) | `antenna-effect.svg` | `antenna-effect.png` | SVG 1800×1125 viewBox; PNG 3600×2250 px |
| Required · ANTENNA EFFECT (title-free, page-ready) | `antenna-effect-clean.svg` | `antenna-effect-clean.png` | SVG 1800×956 viewBox; PNG 3600×1912 px |
| Required · STD-CELL ROUTING (full plate) | `std-cell-routing.svg` | `std-cell-routing.png` | SVG 1800×1125 viewBox; PNG 3600×2250 px |
| Required · STD-CELL ROUTING (title-free, page-ready) | `std-cell-routing-clean.svg` | `std-cell-routing-clean.png` | SVG 1800×936 viewBox; PNG 3600×1872 px |
| Optional · light-theme hero / gallery | `hero-two-dies.svg` | `hero-two-dies.png` | SVG 1800×1125 viewBox; PNG 3600×2250 px |
| Cover · light portrait cover art | `cover-art.svg` | `cover-art.png` | SVG 2100×2970 viewBox; PNG 2480×3508 px |

**Families.** The **full plates** are self-contained editorial pages (top kicker, large Chinese title, deck, plate footer) for standalone gallery/feature pages. The three **`-clean` plates** are the same drawings with the top title/brand block and the plate-number label removed; the main graphic, in-figure callouts, in-panel A/B headers, reading notes, mechanism disclaimer and source footer remain. They are the recommended versions for insertion under the report's own figure numbers and captions.

**Cover art.** `cover-art` is a full-bleed A4 portrait composition with no text. It reuses the two-die isometric art, the true relative-area rule and a restrained circuit-trace pattern, leaving the left/top area free for the report's HTML title, subtitle, course and date. It is the background used by page 1; the report overlays its typography rather than embedding a raster title.

- All seven PNGs are on the cream `#FCF9F2` background (no transparency, no dark pages), rasterized from the SVGs at 2×. Full plates and the hero are 3600×2250 px (16:10); clean plates are 3600×1944, 3600×1912 and 3600×1872 px respectively (height no longer includes the removed title band).
- Intended placement is 100–140 mm wide. Primary labels are 23–56 px on the 1800 px canvas (≈5–12 pt at 140 mm); titles and callouts remain readable at 100 mm. The smallest footer/context lines (18–20 px) are supplementary. At 140 mm the 3600 px PNG is ≈653 ppi; at 100 mm ≈914 ppi.
- Palette: paper `#FCF9F2`, ink `#20242A`, rust `#B74B33`, teal `#0F6662`, gold `#BD8B45`, blue `#405D75`, plus derived tints/shades and a few muted neutral accents (umber `#7A5F46`, sage `#7C8B80`, warm substrate neutrals).
- Typography: HarmonyOS Sans SC (Regular/Bold) for Chinese and mixed body text, Segoe UI for English kickers/display, Consolas for layer/geometry labels. SVG text is live; fallbacks are Noto Sans SC / Microsoft YaHei. PNG previews are final.
- No stock photography, no generative raster art, no neon/dark styling, no rubric codes. Panel letters **A** and **B** are used only because the antenna plate is explicitly a two-panel comparison.

## 2. Layer and source notes

### 2.1 `metal-stack` — isometric cutaway + via-stack inset

- Sequence shown bottom-to-top: p-substrate / n-well → diffusion (drawn raised for legibility) → poly gate → li1 (local interconnect) → met1 → met2 → met3 → met4 → met5 → passivation (partly peeled back). Contacts: `licon` (li1 to poly/diffusion) and `mcon` (met1 to li1). Vias: `via` (met1–met2), `via2`, `via3`, `via4`. The GDS layer table calls the li1 contact `licon1`; the SkyWater stack diagram and antenna rules shorten it to `licon`, which is the label used in the figure.
- Vertical dimensions are qualitative and labelled **schematic, not to scale**: met5 is thickest; met4/met3 are thicker than met1/met2; li1 and poly are thinner than the metals; the substrate is much thicker than any film. For reference only (not used to compute drawing heights), nominal SkyWater thicknesses from the OpenROAD SKY130 ITF are: met5 1.26 µm; met4/met3 0.845 µm; met2/met1 0.36 µm; li1 0.10 µm; field poly 0.18 µm.
- The right inset is the required via stack: a long **met5** line → via4 → met4 → via3 → met3 → via2 → met2 → via → met1 → mcon → li1 → licon → poly runner → gate oxide → channel with n+ source/drain in p-substrate. The long upper line on the terraced met5 top is the one referenced by the inset ("起点连接通孔栈").
- Terminology and stack order verified against SkyWater SKY130 PDK documentation [1][2][3] and the nominal SKY130 interconnect stack in OpenROAD's ITF file [5]. `sky130_fd_sc_hd` uses the same `li1` / `met1`–`met5` layer names.

### 2.2 `antenna-effect` — two-panel mechanism schematic

- **Panel A (no discharge path):** plasma etching deposits charge on an exposed long metal runner that connects only to a MOS gate. With no diffusion/substrate path, charge accumulates and raises the voltage across the thin gate oxide, giving tunnelling / trapping / breakdown risk. The dashed "no substrate discharge path" mark and the oxide stress marks are schematic.
- **Panel B (protection):** an antenna tie-down diode is inserted next to the gate node. It is drawn as an n+ diffusion in p-substrate with a p+ substrate tap tied to GND; the small circuit inset shows cathode K at the gate/metal node and anode A at GND, i.e. reverse-biased in normal operation. During plasma charging it provides the discharge path to the substrate, bypassing the gate oxide. The optional upper-metal jumper moves the long run to met2/met3, so when the lower metal is etched only a short met1 stub is connected to the gate; the per-layer antenna ratio is reduced. The diode remains the protection for layers etched after the upper metal is in place.
- Both panels are **mechanism schematics** and say so in-panel and in the footer: they do **not** claim that this project's layout inserted an antenna diode or jumper, and they do not depict a particular process cross-section. The Panel B scene intentionally combines the diode and the optional jumper in one explanatory view.
- Physics/terminology checked against SkyWater SKY130 antenna rules and antenna-diode definition [3], the `sky130_fd_sc_hd__diode` ("Antenna tie-down diode") cell page [4], the OpenROAD/ETH routing-finishing exercise [8], and the overview in Wikipedia's "Antenna effect" [7]. The two primary papers named in the figure footer (Watanabe & Yoshida 1984; Shin, King & Hu 1992) are cited via [7] and were not independently retrieved.

### 2.3 `std-cell-routing` — exploded 3D-ish standard-cell / metal close-up

- Generic/schematic, **not** a plot of VexRiscv or Vortex geometry. The visualization has two standard-cell rows (10 cells each), diffusion islands, poly fingers, li1 local segments and contacts, local M1 pads, three shared met1 rails (VPWR / VGND), met2 vertical routes, met3 horizontal routes, via / via2 stacks with exaggerated spacing (dashed gap + break marks), and pale dummy-fill tiles on met2 and met3.
- Preferred directions were verified from the `sky130_fd_sc_hd` technology LEF [6]: li1 vertical, met1 horizontal, met2 vertical, met3 horizontal, met4 vertical, met5 horizontal. The figure follows this for poly/met1/met2/met3. `VPWR` / `VGND` are the standard-cell power pins of `sky130_fd_sc_hd`.
- Dummy fill is a generic back-end density practice for CMP planarity; the tile counts/positions are decorative and are not a fill deck or a DRC claim.
- Project echo (footer): the report's design context is VexRiscv CPU + Vortex GPU in the same SKY130HD flow. The GPU final-signoff report records signal routing totals of met1 21.335 m, met2 19.297 m, met3 6.525 m, met4 2.699 m, met5 0 m, and 4,225,563 vias [9]; the figure rounds these to 21.3 / 19.3 / 6.5 / 2.7 / 0 m. The drawing itself is generic and was not extracted from the design database.

### 2.4 `hero-two-dies` — optional light-theme gallery plate

- Adds accurate visual value as a cover/section-opener/gallery image: the two dies are drawn to relative area using the report's die areas, CPU 23.92 mm² and GPU 54.76 mm² [10], i.e. GPU : CPU = 2.289 : 1 (shown rounded as 2.29 : 1). Side lengths are the square roots of those areas (CPU ≈ 4.89 mm, GPU 7.40 mm; GPU 7.40 mm is also stated directly in the report).
- The interior textures (pad ring, seal ring, macro blocks, routing mesh) are decorative and explicitly disclaimed in the footer; they are not a floorplan or a claim about real macro placement.

### 2.5 Clean (title-free) variants and placement advice

- `*-clean.svg/png` were produced by the same generators with `{ clean: true }`: the top kicker/title/deck (and the right-side `TECHNICAL PLATE · xx / xx` label) are omitted, and the remaining artwork is shifted up to a tighter canvas. No labels or source notes were cropped away, so no pixel-range cropping is required for report pages.
- **For report pages (recommended):** place the three clean plates at 100–140 mm width under your own figure number/caption. Metal stack (aspect 1.852) at 140 mm is 75.6 mm tall; antenna effect (aspect 1.883) is 74.4 mm; std-cell routing (aspect 1.923) is 72.8 mm. At 120 mm they are 64.8 / 63.7 / 62.4 mm tall.
- **Full plates:** use `metal-stack`, `antenna-effect` and `std-cell-routing` as full-width gallery/divider plates where the embedded title is welcome; do not crop their top edges — the clean files already are the title-free versions.
- **Hero (`hero-two-dies`):** keep it as a self-contained landscape gallery plate / divider / back-cover band. It is **not recommended as the direct A4 portrait cover art as-is**: the 16:10 canvas does not match 210×297 mm, and the report title is already part of its composition (so a full-page crop would lose the title/stats or leave large blank bands, and would duplicate the report's own cover typography). If a new portrait cover is wanted, re-lay it out for A4 rather than cropping this plate. There is intentionally no `hero-two-dies-clean`: stripping its typography would leave an unbalanced composition built around the title and area-ratio block.

## 3. Credits and verification

- AI4Scholar billed tools: **none**. `sci_draw` calls: **0**. Credit cost for AI4S tools in this task: **0**.
- Web pages were consulted with free web search/fetch on 2026-12-16 for terminology verification only. No third-party images, fonts-as-art, or existing project images are embedded; the four plates are original vector drawings generated by the scripts in `src/`.
- No existing report files, metrics, or assets were modified. All created files are under `report/assets/figures-new/`.

## 4. Sources

1. SkyWater SKY130 PDK documentation — *Layers Reference*. [https://skywater-pdk.readthedocs.io/en/main/rules/layers.html](https://skywater-pdk.readthedocs.io/en/main/rules/layers.html)
2. SkyWater SKY130 PDK documentation — *Criteria & Assumptions*, "Process Stack Diagram" (and raw RST). [https://skywater-pdk.readthedocs.io/en/main/rules/assumptions.html](https://skywater-pdk.readthedocs.io/en/main/rules/assumptions.html)
3. SkyWater SKY130 PDK documentation — *Antenna Rules* (EGAR definition, AntennaDiode, per-layer checks). [https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html](https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html) ; raw text: [https://skywater-pdk.readthedocs.io/en/main/_sources/rules/antenna.rst.txt](https://skywater-pdk.readthedocs.io/en/main/_sources/rules/antenna.rst.txt)
4. SkyWater SKY130 PDK — `sky130_fd_sc_hd__diode` cell README ("Antenna tie-down diode"). [https://skywater-pdk.readthedocs.io/en/main/contents/libraries/sky130_fd_sc_hd/cells/diode/README.html](https://skywater-pdk.readthedocs.io/en/main/contents/libraries/sky130_fd_sc_hd/cells/diode/README.html)
5. OpenROAD test data — `sky130.itf`, "SkyWater SKY130 nominal interconnect stack, from the SkyWater PDK" (conductor thicknesses and via names). Commit `97499b5`. [https://github.com/The-OpenROAD-Project/OpenROAD/blob/97499b522ab86ab9c9e01236bc4757b5fcad9182/openroad/fsv/test/sky130.itf](https://github.com/The-OpenROAD-Project/OpenROAD/blob/97499b522ab86ab9c9e01236bc4757b5fcad9182/openroad/fsv/test/sky130.itf)
6. SkyWater `sky130_fd_sc_hd` technology LEF (routing directions, via rules). [https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/tech/sky130_fd_sc_hd.tlef](https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd/blob/main/tech/sky130_fd_sc_hd.tlef)
7. Wikipedia — *Antenna effect* (oldid 1320411477, accessed 2026-12-16). [https://en.wikipedia.org/wiki/Antenna_effect](https://en.wikipedia.org/wiki/Antenna_effect) ; primary references listed there: T. Watanabe & Y. Yoshida, *Solid State Technology* 26(4), 1984; H. Shin, C. C. King & C. Hu, *IRPS* 1992, doi:10.1109/RELPHY.1992.187618.
8. ETH Zurich VLSI exercise — *Routing / Finishing* (OpenROAD `repair_antennas`; antenna diodes as a discharge path to the substrate). [https://vlsi.ethz.ch/w/index.php?title=Exercise_-_Routing_/_Finishing&oldid=1615](https://vlsi.ethz.ch/w/index.php?title=Exercise_-_Routing_/_Finishing&oldid=1615)
9. Project file — [SIGNOFF_REPORT.md](../../../deliverables/gpu-signoff/SIGNOFF_REPORT.md) (GPU final-signoff routing totals, `布线总线长` row).
10. Project files — [exp18_gpu_sw_opt.json](../../data/exp18_gpu_sw_opt.json) (`dual_platform_scorecard`, `die_area_mm2` 23.92 / 54.76) and [exp19_format_and_migration.json](../../data/exp19_format_and_migration.json) (die areas and GPU 7.4 × 7.4 mm).

## 5. Regenerating

```bash
cd report/assets/figures-new/src
npm install                 # installs @resvg/resvg-js (package.json)
node render.mjs             # all seven outputs (4 full/gallery + 3 clean)
node render.mjs metal-stack-clean antenna-effect-clean std-cell-routing-clean
node render.mjs metal-stack antenna-effect   # selected plates only
```

- `render.mjs` writes `<name>.svg` and `<name>.png` into the parent folder from the generators and `lib.mjs` (clean plates at their tighter heights, listed in §1). The SVG files are the vector source of truth; rerender rather than hand-editing them if you plan to regenerate.
- `render.mjs` passes explicit Windows font files (HarmonyOS Sans SC, Segoe UI, Consolas) to resvg-js; adjust the `fontFiles` list if those fonts live elsewhere. Any SVG-capable rasterizer can also be used. The project-local test renders, crops, browser profile, and `node_modules` were removed after final rasterization.
