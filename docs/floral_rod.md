# Premium shrimp rod – parametric Blender reconstruction (蝦竿參數化模型)

**中文摘要**：本資料夾包含可重新產生的 Blender 5.2 蝦竿模型（`shrimp_rod_generator.py`）、
四個 .blend 檔（master、4／3 交錯、4 朵／排、3 朵／排）、產品渲染圖與幾何驗證報告。
**定案排列 = Variant C（4／3 交錯列）**：產生器預設即為此排列，master 檔中只有 C 可見，A／B 已建好但隱藏
（Outliner 裡把 `SR_Rod_4flowers_A` / `SR_Rod_3flowers_B` 集合的眼睛與相機圖示打開即可顯示）。
花紋為真實貫穿孔（Boolean 切穿 1.5 mm 壁厚），花形固定不變，只有每排花數與間距改變；
把 `FLOWERS_PER_ROW` 由 4 改成 3 再執行腳本即可自動重建整個花紋。

Reference inputs are copied to `reference/`:
`image1_reference_render.png` (full rod, the visual authority), `image2_client_conversation.png`
(client: "7.6 cm with 6–7 flowers in a longitudinal row is too dense → reduce by about half") and
`image3_physical_tube_caliper.jpg` (the physical decorative tube in a caliper: it is **barrel shaped**, not a straight
cylinder – silhouette width at the ends ≈ 0.90 × the width at mid-length; the tube measures ≈ 76 mm end to end).

**弧度（桶狀外廓）**：依照實體照片，裝飾管中段 OD 18 mm、兩端約 16.2 mm，外廓為圓弧（弧半徑約 1125 mm），
壁厚全程維持 1.5 mm；參數 `HANDLE_BARREL_END_DIAMETER` 控制兩端直徑（設成 18 即回到直圓柱）。

---

## 1. MCP connection status

| Item | Status |
|---|---|
| uv / uvx | 0.13.7, installed with the official installer to `C:\Users\YueLiao\.local\bin` |
| MCP server registered in Claude Code | `claude mcp add --scope user blender -- C:\Users\YueLiao\.local\bin\uvx.exe mcp-for-blender` → `claude mcp get blender` reports **Connected** |
| Package name | `blender-mcp` on PyPI is now a compatibility wrapper around `mcp-for-blender`; the config uses the current name |
| Blender add-on | `uvx mcp-for-blender install-addon` → `%APPDATA%\Blender Foundation\Blender\5.2\scripts\addons\blender_mcp.py`, enabled and saved in user preferences; it auto-starts its socket server on `localhost:9876` when Blender opens |
| Verified tool calls | `get_scene_info`, `execute_blender_code` (test cube created, confirmed, removed), scene inspection and every render below were executed through the MCP server → add-on → Blender 5.2.1 |
| Caveat | The Claude Code session that did the setup could not refresh its own tool list after `claude mcp add`; the calls were made through a protocol-level stdio client talking to the same `mcp-for-blender` server. **Restart Claude Code** and the `mcp__blender__*` tools appear in-session. |

To use it later: start Blender (add-on auto-starts the server; otherwise N panel → *MCP for Blender* → *Connect to Claude*), then run `claude mcp list` to see `blender … ✔ Connected`.

## 2. Environment

- Blender **5.2.1 LTS** (`C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`), Cycles on the RTX 5070 Ti (OptiX).
- Scene units: metric, **1 Blender unit = 1 mm** (`scale_length = 0.001`, display in millimetres).
- Rod axis = +X, tip at x = 0, butt at x ≈ 410.8 mm. Camera side = −Y, up = +Z.

## 3. Files

| File | Content |
|---|---|
| `shrimp_rod_generator.py` | The parametric generator (all geometry, materials, studio, validation, rendering) |
| `shrimp_rod_master.blend` | **Primary file.** Variant C (4 / 3 alternating) visible at z = 0; variants A (z = +28 mm) and B (z = −28 mm) are built, validated and then hidden (collection eye + camera icons off) |
| `shrimp_rod_variant_4-3alternating.blend` | Variant C only – rows alternate 4 and 3 flowers (`ROW_LAYOUT = "alternate"`, the default), 21 flowers |
| `shrimp_rod_variant_4flowers.blend` | Variant A only – 4 flowers per longitudinal row |
| `shrimp_rod_variant_3flowers.blend` | Variant B only – 3 flowers per longitudinal row |
| `renders/full_side_view.png` | 1920×900 side view of the whole rod (variant C) |
| `renders/three_quarter_view.png` | handle hero view (variant C) |
| `renders/floral_closeup.png` | close-up of the decorative handle (variant C) |
| `renders/floral_ortho_view.png` | orthographic side view of the floral zone (variant C, 100 mm frame width) |
| `renders/four_three_alternating_variant.png`, `renders/floral_closeup_4-3alternating.png` | Variant C in the orthographic / close-up cameras (same as above, kept under the variant name) |
| `renders/four_flower_variant.png` / `three_flower_variant.png` | identical orthographic camera, lighting, materials and scale for both variants |
| `renders/floral_comparison.png` | A (4 / row), C (4 / 3 alternating) and B (3 / row) in one frame (rendered before A/B were hidden; the master's comparison camera now shows C alone unless A/B are unhidden) |
| `validation/VALIDATION.md`, `validation/*.json` | geometry checks (see §7) |

Every object lives in collections named `SR_*` (`SR_Rod_4flowers_A_Handle`, `…_Shaft`, `…_Transition`, `…_Cutters`, `SR_Studio`).
The perforated part is `…_DecorativeTube`; its modifier stack stays live and editable:
**Floral_Cutout** (Boolean, Exact, difference with the hidden `…_FloralCutters` object) → **Cutout_Bevel** → **Cutout_Weld** → **Smooth_by_Angle** (geometry nodes).

## 4. How to regenerate

1. **Inside Blender**: Text Editor → open `shrimp_rod_generator.py` → *Run Script*. The script deletes everything named `SR_*` and rebuilds it from `PARAMS`.
2. **Through Blender MCP** (`execute_blender_code`):
   ```python
   RUN_CONFIG = {"mode": "variant", "flowers": 4, "clear_scene": True,
                 "save": r"...\shrimp_rod_variant_4flowers.blend",
                 "render": {"full": r"...\full_side_view.png"}}
   p = r"C:\Users\YueLiao\Downloads\mountain\SP\蝦竿\shrimp_rod_generator.py"
   exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
   ```
   `mode: "master"` builds the stacked set; each `variants` entry is `[flowers, tag, z_offset, layout, hidden]`
   (default: `[[4,"C",0,"alternate",false],[4,"A",28,"equal",true],[3,"B",-28,"equal",true]]`).
   Render keys: `full`, `quarter`, `closeup`, `ortho`, `comparison`.
   Keep one or two renders per call (the MCP socket times out after 180 s).
3. **Headless**:
   ```
   blender -b --python shrimp_rod_generator.py -- --variant 3 --save out.blend --render ortho=out.png
   ```

## 5. How to change the flower count

Edit `PARAMS["FLOWERS_PER_ROW"]` (4 → 3, or any integer) and run again. Nothing else changes:
the petal shape, size and material are identical in every variant; only the count and the axial pitch change.

Layout rule (`FLOWER_SPACING = 0` → auto): the N flowers of a row are spread so that the **union of all rows fills exactly
`ACTIVE_FLORAL_LENGTH`**; alternate rows are shifted by `ROW_STAGGER × pitch` (reference lattice = half a pitch).

```
pitch = (ACTIVE_FLORAL_LENGTH − flower_axial_extent) / (FLOWERS_PER_ROW − 1 + ROW_STAGGER)
```

| Flowers / row | Pitch | Flowers on the handle (6 rows) | Note |
|---|---|---|---|
| 6 (reference) | 12.0 mm | 36 | matches the 11.9 mm pitch measured in image 1 |
| **4 (Variant A, default)** | 18.9 mm | 24 | ≈ half the original density |
| 3 (Variant B) | 26.4 mm | 18 | sparser alternative |

Set `FLOWER_SPACING` to a value in mm to force a pitch instead (the pattern is then centred in the active region).

**Alternating 4 / 3 rows** (`ROW_LAYOUT = "alternate"`, Variant C): odd rows keep `FLOWERS_PER_ROW` flowers, even rows carry one
fewer, placed midway between them (a true triangular lattice, every row mirror-symmetric about the zone centre):

```
pitch = (ACTIVE_FLORAL_LENGTH − flower_axial_extent) / (FLOWERS_PER_ROW − 1)      # 22.0 mm for 4 / 3
```

| Layout | Rows | Flowers on the handle | Pitch |
|---|---|---|---|
| `equal`, N = 4 (A) | 4-4-4-4-4-4, alternate rows shifted half a pitch | 24 | 18.9 mm |
| `alternate`, N = 4 (C) | 4-3-4-3-4-3 | 21 | 22.0 mm |
| `equal`, N = 3 (B) | 3-3-3-3-3-3, shifted | 18 | 26.4 mm |

Run it through MCP with `RUN_CONFIG = {"mode": "variant", "flowers": 4, "layout": "alternate"}`; in master mode each entry of
`variants` is `[flowers, tag, z_offset, layout]`.

## 6. How to change dimensions

All parameters are at the top of the script (mm, degrees). The most important ones:

| Parameter | Default | Meaning |
|---|---|---|
| `OUTER_DIAMETER` / `WALL_THICKNESS` | 18.0 / 1.5 | perforated handle tube at mid-length (inner diameter there = 15.0) |
| `HANDLE_BARREL_END_DIAMETER` | 16.2 | outer diameter at both ends of the decorative zone; the outer profile is a circular arc through the three diameters (photo-derived). Set equal to `OUTER_DIAMETER` for a straight cylinder |
| `BARREL_CONSTANT_WALL` | True | inner surface follows the arc so the wall is 1.5 mm everywhere; False = straight 15 mm bore, wall thins toward the ends |
| `DECORATIVE_ZONE_LENGTH` | 90.0 | decorative (barrel) section |
| `ACTIVE_FLORAL_LENGTH` | 76.0 | length carrying the lattice, kept separate; `FLORAL_ZONE_OFFSET` shifts it (0 = centred) |
| `FLOWERS_PER_ROW`, `FLOWER_SPACING` | 4, 0 (auto) | see §5 |
| `CIRCUMFERENTIAL_ROW_COUNT`, `ROW_STAGGER` | 6, 0.5 | rows around the handle and their alternating shift |
| `ROW_LAYOUT` | "alternate" | "alternate" = rows alternate N and N−1 flowers (4 / 3 interleaved, the chosen design); "equal" = every row N flowers |
| `PATTERN_ROTATION`, `PATTERN_PHASE` | 0, 0 | rotate every flower about its normal / rotate the whole lattice about the rod axis |
| `FLOWER_SIZE`, `PETAL_LENGTH`, `PETAL_WIDTH`, `PETAL_COUNT` | 9.6, 4.2, 1.5, 6 | one marquise (lens) petal; hub radius = FLOWER_SIZE/2 − PETAL_LENGTH = 0.6 |
| `FLOWER_AXIAL_STRETCH` | 1.2 | image-derived elongation along the axis; 1.0 = perfectly symmetric rosette |
| `CUTOUT_EDGE_BEVEL`, `CUTOUT_WELD_DISTANCE` | 0.08, 0.003 | cut-edge bevel (0 disables) and the weld that removes zero-area bevel faces at petal tips |
| `HANDLE_TAPER`, `HANDLE_TAPER_LENGTH` | 0.44, 58 | cone start diameter as a fraction of OD, cone length |
| `GOLD_RING_WIDTH`, `RING1_DIAMETER`, `RING2_DIAMETER` | 1.2, 4.6, 5.4 | transition rings |
| `REAR_*`, `END_CAP_*` | see script | rear shoulder, knurled gold ring, rounded cap |
| `SHAFT_*`, `GREY_SECTION_*`, `CONNECTOR_*` | see script | tapered shaft with spiral stripe, gunmetal section, emerald connector |
| `SEGMENTS_*`, `TUBE_AXIAL_STEP`, `TUBE_SMOOTH_ANGLE` | 144/64/48, 2.5, 12 | mesh resolution; keep `TUBE_SMOOTH_ANGLE` above 360/`SEGMENTS_HANDLE` and below 30 |

## 7. Validation (see `validation/VALIDATION.md`)

Checked on the evaluated tube mesh of every saved file: OD 18.000 mm at mid-length and 16.199 mm at the zone ends
(barrel arc radius 1125 mm), wall 1.500–1.502 mm on every lathe ring (inner 15.00 mm mid / 13.39 mm ends),
zone 90.000 mm, floral region 76.000 mm centred at x = 312–388 in the 305–395 zone, 4 / 3 flowers per row,
**144 / 108 through-holes confirmed by topology (genus)**, one connected shell, 0 non-manifold edges, 0 boundary edges,
0 degenerate faces, 0 self-intersecting face pairs, smallest metal bridge 0.52 mm (between petals at the hub),
≥ 4.5 mm between neighbouring flowers.

## 8. Which dimensions are confirmed, image-derived, or unconfirmed

| Status | Dimensions |
|---|---|
| Supplied (provisional inputs, not CNC specs) | OD 18, wall 1.5 (ID 15), decorative zone 90, active floral length 76, 4 (alt. 3) flowers per row |
| Photo-derived (image 3, phone photo of the real tube in a caliper) | barrel profile: end diameter ≈ 0.90 × mid diameter → 16.2 mm with OD 18; circular arc assumed; the physical tube is ≈ 76 mm long (the briefed 90 mm zone / 76 mm floral split is kept as instructed) |
| Image-derived estimates (scale 4.17 px/mm from the 18 mm handle in image 1; ±0.3 mm, ±5° on flower details) | flower tip-to-tip ≈ 9.6 mm, petal ≈ 4.2 × 1.5 mm, hub ≈ 0.6 mm, axial stretch ≈ 1.2, 6 rows at 60°, original pitch ≈ 12 mm; cone 58 mm (Ø 7.9 → 18); rear shoulder 8.6, gold ring Ø 15.1 × 2.9, cap 4.3 (Ø 14.4); gunmetal section 30 × Ø 5.0, rings 1.2 wide, connector 21.6 × Ø 5.2; shaft 193 mm, Ø 1.5 → 3.8; floral region in the image sits ≈ 3.5 mm nearer the butt than centred (`FLORAL_ZONE_OFFSET = 0` keeps the briefed centring) |
| **Unconfirmed** | total rod length (410.8 mm is the image proportion only), every shaft/transition diameter, spiral stripe pitch, knurl pitch and depth, cut-edge treatment, liner material, all tolerances |

Image-1 uncertainties that were *not* resolved by inventing geometry: whether the diagonal petals are genuinely longer than the
circumferential ones (modelled with `FLOWER_AXIAL_STRETCH`, set 1.0 for a symmetric rosette), the exact hub size (petal inner tips
nearly touch), and the hole-wall finish (modelled as the same anodised emerald as the surface; the gold seen through the cut-outs is a
separate gold liner with a slight self-emission).

## 9. Notes

- Materials are Principled BSDF: emerald anodised metal (metallic 1, roughness 0.22, light coat), champagne gold (roughness 0.30),
  gunmetal (roughness 0.16), glossy black graphite with a procedural green helical stripe (object-space shader, no texture holes).
- The world background is the reference navy (#171C23); lighting is four area lights (top strip key, front fill, back-top rim, bottom kick),
  camera-invisible, identical for every variant.
- Nothing is applied destructively: lathe meshes are plain, the perforation stays a live Boolean on the cutter object, so petal
  parameters can be edited by re-running the script without touching the rest of the scene.
