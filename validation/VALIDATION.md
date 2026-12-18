# Geometry validation report

Generated 2026-11-04 from the JSON reports written by `shrimp_rod_generator.py` (Blender 5.2.1 LTS). The checks run on the *evaluated* perforated tube (after Boolean, bevel, weld and smoothing modifiers). Diameters and wall thickness are measured in 18 axial bins along the tube (barrel profile).

## validation_variant_4flowers.json - variant A (4 flowers / row)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1994 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 14.9985 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 89.999 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 4 per row x 6 rows = 24 flowers, pitch 18.864 mm, stagger 9.432 mm |
| Genuine cut-through (topological genus) | PASS | 144 through-holes found = 144 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 4.559 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 30431 verts / 50632 edges / 19913 faces. Total rod length (provisional) 410.8 mm.

## validation_variant_3flowers.json - variant B (3 flowers / row)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1999 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 15.0000 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 90.000 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 3 per row x 6 rows = 18 flowers, pitch 26.409 mm, stagger 13.205 mm |
| Genuine cut-through (topological genus) | PASS | 108 through-holes found = 108 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 5.64 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 25304 verts / 42766 edges / 17246 faces. Total rod length (provisional) 410.8 mm.

## validation_variant_4-3alternating.json - variant C (4 / 3 flowers alternating rows)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1997 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 14.9967 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 90.000 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 4 / 3 flowers on alternating rows x 6 rows = 21 flowers, pitch 22.008 mm, stagger 11.004 mm |
| Genuine cut-through (topological genus) | PASS | 126 through-holes found = 126 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 4.737 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 27677 verts / 46254 edges / 18325 faces. Total rod length (provisional) 410.8 mm.

## validation_master.json - variant C (4 / 3 flowers alternating rows)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1997 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 14.9967 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 90.000 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 4 / 3 flowers on alternating rows x 6 rows = 21 flowers, pitch 22.008 mm, stagger 11.004 mm |
| Genuine cut-through (topological genus) | PASS | 126 through-holes found = 126 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 4.737 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 27677 verts / 46254 edges / 18325 faces. Total rod length (provisional) 410.8 mm.

## validation_master.json - variant A (4 flowers / row)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1994 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 14.9985 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 89.999 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 4 per row x 6 rows = 24 flowers, pitch 18.864 mm, stagger 9.432 mm |
| Genuine cut-through (topological genus) | PASS | 144 through-holes found = 144 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 4.559 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 30431 verts / 50632 edges / 19913 faces. Total rod length (provisional) 410.8 mm.

## validation_master.json - variant B (3 flowers / row)

| Check | Result | Detail |
|---|---|---|
| Outer diameter 18 mm at mid-length | PASS | 18.0000 mm |
| Barrel end diameter (photo-derived 16.2 mm) | PASS | 16.1999 mm at the zone ends, arc radius 1125.45 mm |
| Wall thickness 1.5 mm everywhere | PASS | min 1.5000 / max 1.5016 mm (inner diameter 15.0000 mid, 13.3945 ends; -0.004 is the 144-gon chord) |
| Decorative zone 90 mm | PASS | 90.000 mm, x = [305.0, 395.0] |
| Floral region 76 mm (centred) | PASS | 76.000 mm, x = [312.0, 388.0] |
| Flowers per row | PASS | 3 per row x 6 rows = 18 flowers, pitch 26.409 mm, stagger 13.205 mm |
| Genuine cut-through (topological genus) | PASS | 108 through-holes found = 108 petal cut-outs expected |
| Single connected shell (no fragments) | PASS | 1 component(s) |
| Non-manifold edges | PASS | 0 |
| Boundary (open) edges | PASS | 0 |
| Degenerate faces | PASS | 0 |
| Self-intersecting face pairs | PASS | 0 |
| Min metal bridge within a flower | PASS | 0.521 mm (hub radius 0.60 mm) |
| Min metal bridge between flowers | PASS | 5.64 mm |
| Layout warnings | PASS | none |

Evaluated tube mesh: 25304 verts / 42766 edges / 17246 faces. Total rod length (provisional) 410.8 mm.

## Not machine-checked

- Visual fidelity of the petal silhouette to the reference image (judged by eye against 8x crops; see README for the image-derived uncertainties).
- Smoothness of part-to-part junctions: parts share identical ring radii and segment counts at every joint (cone/tube, tube/shoulder, shoulder/ring, ring/cap); internal end faces of neighbouring solids coincide but no visible surfaces overlap.
- The barrel end diameter comes from a phone photo of the physical tube in a caliper (end/mid width ratio ~0.90); treat it as provisional.
- Manufacturing tolerances: none were invented; all dimensions are modelling inputs.
