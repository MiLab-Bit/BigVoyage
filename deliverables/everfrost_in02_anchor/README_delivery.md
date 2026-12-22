# Everfrost City & the Frost-Iron King — IN-02 3D Delivery (anchor)

This folder is the **highest-scoring** submission of the IN-02 evaluation round
(`46223-永冻城关卡与霜铁之王3D资产制作-118087`, delivery id `anchor`), trimmed to a
GitHub-friendly subset and merged into the `BigVoyage` repository.

## Evaluation result

| Delivery | Artifact score | Execution | Verdict |
| --- | --- | --- | --- |
| **anchor (this folder)** | **9 / 10** | **8.4 / 10** | best of round |
| gale | 8 / 10 | — | runner-up |
| condor | 7 / 10 | — | below bar |

Scoring followed R01–R10 plus gates G1–G4 (Godot 4.7 real-engine load, geometry
verification, asset budget, requirement trace). Losses on anchor were concentrated
in R04 (the frost-iron king reads as a seated silhouette rather than a posed hero
in the wide shot) — everything else, including texture budget discipline and the
`requirement_trace.json` mapping back to IN-02 clauses, held.

## What is inside

```
godot/                     Godot 4.7 project, opens and runs as-is
  project.godot
  scenes/  scripts/
  assets/fonts/            HUD font (OFL/NOTO)
  assets/models/           7 GLB (city, king, king_wall_fusion, kit_gatehouse,
                           kit_sanctuary, prop_shipwreck, kit_crystal_cluster)
  assets/textures/         43 PBR maps (basecolor / normal / metal-rough / emission)
source/
  blender/                 yongdong_v6.blend + v6_merged.blend + build/export/verify scripts
  textures/                procedural texture generators
artifacts/
  final/screenshots/       13 engine captures + contact_sheet.jpg + engine_validation.json
  asset_budget.json        poly / texture budget accounting
  geometry_verification.json
  requirement_trace.json   IN-02 requirement → asset evidence
  uv/, integration_bigvoyage/, iteration/*/engine_validation.json, build logs
docs/                      site plan, texture board, ITERATION.md
README.md                  original delivery readme (Chinese)
```

## What was deliberately excluded

The original archive is 1.69 GB. Removed to stay inside GitHub limits
(100 MB per file, ~1 GB per repo) and to keep the repo browsable:

- `tools/` — bundled Blender 156 MB and Godot 138 MB binaries.
- `input_project/BigVoyage/` and the duplicated `BigVoyage/` tree — copies of the
  existing client, already in this repository.
- `godot/.godot/` — editor cache, 123.6 MB, regenerated on first open.
- Per-model expanded texture copies under `godot/assets/models/*.png`
  (110 MB) — the GLBs carry their own embedded textures.
- `artifacts/iteration/v1|v2/*.glb` (63 MB) and intermediate atlases — the v6
  final assets supersede them; per-iteration `engine_validation.json` and build
  logs are kept as the paper trail.

Nothing was re-exported or edited: every binary here is byte-identical to the
submitted archive.

## Opening the project

```bash
godot --path godot --editor     # Godot 4.7 stable
```

The scene loads `res://assets/models/yongdong_city.glb` plus the king, kit and
prop GLBs; HUD uses `res://assets/fonts/YongdongHUD.otf`.

## Known upstream gaps

The task package's `reference/BigVoyage` shipped 0 images, so IN-02's floor plan,
art bible and the Frost-Iron King character art were unavailable to the
submitter. Those references do exist in this repository
(`素材预览/01_角色立绘/霜铁之王/`,
`client/assets/art/characters/char_IRON_UR_01_{illu,bust,head}.png`,
`client/assets/art/env/env_map_frozen_sea.png`) and should be handed to the next
round as inputs.

## Source maintenance after the anchor submission

The rebuild scripts now read and generate the texture assets in `godot/assets/textures/` and export into `godot/assets/models/`. The king atlas bake temporarily uses private material copies so shared environment materials keep their existing shader graphs. Run the focused Blender check from this delivery directory:

```bash
blender -b --factory-startup --python-exit-code 1 -P source/blender/test_king_bake.py
```

The regression uses a shared material and a real Cycles atlas bake; it does not overwrite the historical IN-02 binary assets, screenshots, or evaluation results. Rebuilding and revalidating the complete city is a separate step before promoting regenerated assets.
