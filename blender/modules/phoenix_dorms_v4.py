"""Huaqiao University Xiamen Campus — Phoenix Residential Quarter V4 (6 Core Buildings):
  - #40 way_410463935 凤凰苑 1号楼（李碧蔥學生宿舍大樓, 6F U-shape）
  - #42 way_410463938 凤凰苑 2号楼（6F U-shape）
  - #47 way_410463940 凤凰苑 3号楼（6F U-shape）
  - #52 way_410463942 凤凰苑 4号楼（6F U-shape）
  - #51 way_410470976 凤凰苑 5号楼（6F staggered E-shape）
  - #41 rel_6140047   凤凰学生餐厅（凤林·凤翔·凤华·凤竹餐厅 + 东翼商业/厦门校区门诊部综合体, 3F）

100% watertight metric solids built via hero_geometry_v4.Model/Part, aligned directly to
public/data/campus.json OSM coordinates (Blender origin = (450.0, +70.0, 0.0), yaw = 0.0)
and calibrated from Esri z19 (0.2715 m/px), AMap z18, and 12+ full 8K Baidu Street View
stations. Roof silhouettes revised from DJI 0024/0025 with 0011/0013 cross checks.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model

ORIGIN = (450.0, 70.0, 0.0)
YAW = 0.0

SURVEY_DORM_OSM = 'OSM way_410463935..410470976 + AMap z18/Esri z19 plan; DJI 0024/0025 roof profiles, court details inferred where occluded'
SURVEY_DORM_SIGN = 'Baidu 8K SV (2017-04-05) verified brushed-aluminum & ochre plaque + gable donor lettering'
SURVEY_GROUND_HALL = '2026-12-26 ground photo 06 | Dorm 1# Student Affairs Hall, 4-step dark granite terrace & corner 1 plaque'
SURVEY_CANTEEN_OSM = 'OSM rel_6140047 (39-vtx outer + 9-vtx courtyard hole) + Esri z19; DJI 0024 + 0011/0013 rooftop survey'
SURVEY_CANTEEN_SIGN = 'Baidu 8K SV verified north skybridge clinic sign & courtyard dining hall fascia signs'
SURVEY_SITE = 'Local Phoenix Canteen internal alley & dorm inter-building pedestrian walkways only (conflicting road slabs removed)'

# Exact OSM footprints in Blender XY (x, y = -z_threejs) embedded for self-contained Colab reproducibility
OSM_U_DORMS = [
    # (num, id, name, [NE_out, NW_out, SW_out, SE_out, SE_in, SW_in, NW_in, NE_in], donor_gable)
    (1, 'way_410463935', 'Dorm1', [
        (510.48, 6.93), (446.75, 8.66), (445.65, -31.77), (510.75, -33.54),
        (511.05, -22.44), (457.94, -21.00), (458.44, -2.96), (510.18, -4.37),
    ], True),
    (2, 'way_410463938', 'Dorm2', [
        (513.32, 63.41), (448.64, 70.05), (444.48, 30.11), (509.39, 23.43),
        (510.54, 34.50), (459.19, 39.77), (461.02, 57.35), (512.13, 52.10),
    ], False),
    (3, 'way_410463940', 'Dorm3', [
        (520.00, 120.01), (458.39, 131.41), (451.18, 93.01), (513.47, 81.48),
        (515.54, 92.51), (466.26, 101.63), (469.40, 118.34), (517.99, 109.36),
    ], False),
    (4, 'way_410463942', 'Dorm4', [
        (528.10, 176.69), (464.55, 187.69), (457.49, 147.45), (520.78, 136.51),
        (522.62, 147.02), (472.57, 155.67), (475.58, 172.84), (525.91, 164.14),
    ], False),
]

OSM_DORM5 = [
    (434.09, 206.05), (458.26, 193.14), (452.65, 182.78), (439.79, 189.65),
    (431.29, 173.98), (447.02, 165.58), (441.95, 156.23), (430.69, 162.24),
    (422.23, 146.63), (445.81, 134.03), (441.08, 125.31), (406.80, 143.62),
    (419.82, 167.62), (417.35, 168.94), (430.81, 193.78), (428.20, 195.17),
]

# Canteen East Curved Wing centerline points (outer east & inner west pairs from OSM rel_6140047)
CANTEEN_EAST_W = [
    (401.95, 122.28), (401.02, 116.85), (402.60, 86.00), (404.18, 55.20),
    (405.35, 47.60), (407.10, 40.30), (410.01, 33.13), (418.52, 11.54),
]
CANTEEN_EAST_E = [
    (413.17, 123.00), (415.12, 117.94), (416.95, 89.40), (418.77, 61.00),
    (419.74, 53.88), (421.32, 46.76), (423.50, 39.76), (432.85, 16.97),
]

# Fixed relief outlines for the two traditional forms in 李碧蔥學生宿舍大樓.
# Each group is an outer loop and optional counters. Units are 1/1024 em.
_DONOR_FORMS = (
    # 蔥
    (8.09972, (
        (
            (
                (128, 612), (419, 612), (433, 680), (570, 662), (549, 612), (895, 612), (895, 144),
                (550, 144), (623, 94), (538, 0), (421, 98), (465, 144), (128, 144),
            ),
            (
                (503, 518), (479, 488), (715, 488), (715, 416), (639, 346), (740, 312), (691, 238),
                (765, 238), (765, 518),
            ),
            (
                (605, 422), (418, 422), (322, 340), (258, 406), (258, 238), (318, 238), (282, 312),
                (433, 336), (380, 356), (432, 416), (544, 378),
            ),
            (
                (258, 408), (388, 518), (258, 518),
            ),
            (
                (376, 238), (674, 238), (546, 292),
            ),
        ),
        (
            (
                (24, 788), (252, 788), (252, 856), (380, 856), (380, 788), (634, 788), (634, 856),
                (762, 856), (762, 788), (1004, 788), (1004, 686), (762, 686), (762, 632), (634, 632),
                (634, 686), (380, 686), (380, 632), (252, 632), (252, 686), (24, 686),
            ),
        ),
        (
            (
                (795, 58), (762, -42), (740, -75), (707, -99), (662, -113), (405, -118), (339, -110),
                (292, -86), (264, -48), (255, 6), (255, 126), (387, 126), (390, 21), (400, 5),
                (438, -8), (567, -8), (626, 3), (655, 34), (671, 116),
            ),
        ),
        (
            (
                (97, 138), (216, 92), (126, -100), (15, -44),
            ),
        ),
        (
            (
                (910, 134), (1014, -26), (903, -92), (800, 74),
            ),
        ),
    )),
    # 學
    (6.74117, (
        (
            (
                (28, 258), (28, 456), (81, 456), (81, 806), (323, 846), (358, 746), (205, 724),
                (205, 684), (344, 684), (344, 614), (205, 614), (205, 570), (344, 570), (344, 502),
                (205, 502), (205, 456), (392, 456), (346, 520), (432, 564), (359, 618), (392, 650),
                (350, 702), (430, 746), (359, 798), (411, 856), (504, 794), (586, 860), (651, 802),
                (578, 744), (648, 698), (612, 660), (653, 624), (580, 564), (657, 514), (606, 456),
                (816, 456), (816, 504), (664, 504), (664, 570), (816, 570), (816, 616), (664, 616),
                (664, 682), (816, 682), (816, 730), (654, 730), (654, 822), (940, 822), (940, 456),
                (988, 456), (988, 258), (861, 258), (861, 364), (155, 364), (155, 258),
            ),
            (
                (580, 456), (505, 512), (407, 456),
            ),
            (
                (505, 614), (557, 652), (503, 692), (442, 656),
            ),
        ),
        (
            (
                (18, 154), (458, 154), (458, 166), (576, 228), (220, 228), (220, 322), (795, 322),
                (795, 236), (648, 154), (1006, 154), (1006, 48), (598, 48), (590, -66), (566, -102),
                (525, -122), (468, -130), (291, -130), (263, -20), (426, -21), (454, 0), (458, 48),
                (18, 48),
            ),
        ),
    )),
)


def _traditional_donor(g):
    """Keep seven original characters and replace only the two simplified glyphs."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt

    keep = {i: p for i, p in enumerate(g['points']) if not 6.6 < p[1] < 9.2}
    remap = {i: j for j, i in enumerate(keep)}
    pts = list(keep.values())
    faces = [[remap[i] for i in f] for f in g['faces'] if f[0] in keep]
    for bottom, groups in _DONOR_FORMS:
        for group in groups:
            # Constrained triangulation keeps collinear strokes and holes watertight.
            xy, paths = [], []
            for loop in group:
                path = list(range(len(xy), len(xy)+len(loop)))
                if sum(a*d-b*c for (a,b),(c,d) in zip(loop,loop[1:]+loop[:1])) < 0:
                    path.reverse()
                paths.append(path)
                xy.extend(Vector((x,y)) for x,y in loop)
            verts, _, triangles, ids, _, regions = delaunay_2d_cdt(xy, [], paths, 1, 1e-6)
            assert len(verts) == len(xy) and all(len(i)==1 for i in ids)
            n, base = len(xy), len(pts)
            pts.extend(((p.x-512)/1024, bottom+(p.y+126)/1024, z) for z in (0, 1) for p in xy)
            for tri, region in zip(triangles, regions):
                if len(region) == 1:
                    a,b,c = (base+ids[i][0] for i in tri)
                    faces.extend([(a,b,c), (c+n,b+n,a+n)])
            for path in paths:
                for i,j in zip(path,path[1:]+path[:1]):
                    faces.append((base+i, base+j, base+j+n, base+i+n))
    return dict(g, points=pts, faces=faces)


_SIGNS_CACHE = None


def _signs():
    global _SIGNS_CACHE
    if _SIGNS_CACHE is None:
        p = Path(__file__).with_name('phoenix_signs_v4.json')
        _SIGNS_CACHE = json.loads(p.read_text(encoding='utf8'))
        _SIGNS_CACHE['zh_libicong_v'] = _traditional_donor(_SIGNS_CACHE['zh_libicong_v'])
    return _SIGNS_CACHE


def _tag(ob, status):
    if ob is not None:
        ob['survey_status'] = status
    return ob


class LocalFrame:
    """Transforms building-local (lx, ly, lz) into scene-local coordinates relative to ORIGIN."""
    def __init__(self, origin_xy, yaw_rad):
        self.ox, self.oy = origin_xy
        self.yaw = yaw_rad
        self.c = math.cos(yaw_rad)
        self.s = math.sin(yaw_rad)

    def pt2(self, lx, ly):
        wx = self.ox + lx * self.c - ly * self.s
        wy = self.oy + lx * self.s + ly * self.c
        return (wx - ORIGIN[0], wy - ORIGIN[1])

    def pt3(self, lx, ly, lz):
        x, y = self.pt2(lx, ly)
        return (x, y, lz)

    def box(self, part, center, dims, mat, local_a=0.0):
        cx, cy, cz = self.pt3(*center)
        part.box((cx, cy, cz), dims, mat, a=self.yaw + local_a)

    def prism(self, part, xy_list, z0, z1, mat):
        part.prism([self.pt2(x, y) for x, y in xy_list], z0, z1, mat)

    def rod(self, part, p, q, width, mat, sides=4, depth=None):
        part.rod(self.pt3(*p), self.pt3(*q), width, mat, sides=sides, depth=depth)

    def glyph(self, part, key, center_l, height_m, depth_m, mat, facing='-x'):
        """Place a 3D manifold extruded text solid from phoenix_signs_v4.json in local frame.
        Glyph native space: u centered in X, v in [0..H] along Y, d in [0..1] along Z (extrude outward).
        facing: '-x' (normal -X, text reads left-to-right when viewed from -X),
                '+x' (normal +X), '-y' (normal -Y), '+y' (normal +Y)."""
        g = _signs()[key]
        scale = height_m / max(g['height'], 1e-6)
        cx, cy, cz = center_l
        verts = []
        for u, v, d in g['points']:
            su = u * scale
            sv = (v - 0.5 * g['height']) * scale
            sd = d * depth_m
            if facing == '-x':
                # Looking from -X toward +X: right is -Y, up is +Z, outward is -X
                lx, ly, lz = cx - sd, cy - su, cz + sv
            elif facing == '+x':
                lx, ly, lz = cx + sd, cy + su, cz + sv
            elif facing == '-y':
                # Looking from -Y toward +Y: right is +X, up is +Z, outward is -Y
                lx, ly, lz = cx + su, cy - sd, cz + sv
            else:  # '+y'
                lx, ly, lz = cx - su, cy + sd, cz + sv
            verts.append(self.pt3(lx, ly, lz))
        part.solid(verts, g['faces'], mat)


# ==============================================================================
#  PHOENIX DORMITORY ARCHITECTURAL BUILDER (1#–5#, 6 FLOORS, 20.5m)
# ==============================================================================
FL_Z = [0.00, 3.45, 6.65, 9.85, 13.05, 16.25, 19.45]   # 6 floors -> roof slab 19.45m, parapet 20.45m
PARAPET_TOP = 20.45


def _add_dorm_wing(body, trim, signs, fr, x0, x1, y0, y1, add_west_gable=True,
                   add_east_gable=True, donor_gable=False, flip_balcony=False, roof_type='south'):
    """Build one 6-story Phoenix dormitory linear wing spanning lx in [x0, x1], ly in [y0, y1].
    South side (ly=y0) has staggered projecting balconies & 1F vertical security grille;
    North side (ly=y1) has blue-grey banded window bays, teal sliding windows & AC niches."""
    L = x1 - x0
    W = y1 - y0
    xm = 0.5 * (x0 + x1)
    ym = 0.5 * (y0 + y1)

    # 1. Core structural mass (inset 1.25m from south balcony face so recessed balcony loggias have real depth!)
    balc_depth = 1.32
    y_balc_in = (y0 + balc_depth) if not flip_balcony else (y1 - balc_depth)
    y_core_0 = y_balc_in if not flip_balcony else y0 + 0.14
    y_core_1 = (y1 - 0.14) if not flip_balcony else y_balc_in
    # Ground floor plinth & recessed dark core
    fr.box(body, (xm, 0.5 * (y_core_0 + y_core_1), 0.5 * FL_Z[1]), (L - 0.16, y_core_1 - y_core_0, FL_Z[1]), 'dorm_base_grey')
    # Upper structural core (floors 2-6)
    fr.box(body, (xm, 0.5 * (y_core_0 + y_core_1), 0.5 * (FL_Z[1] + FL_Z[6])),
           (L - 0.16, y_core_1 - y_core_0, FL_Z[6] - FL_Z[1]), 'dorm_white')

    # End gable closure walls spanning full width W (y0..y1)
    gable_t = 0.52
    if add_west_gable:
        fr.box(body, (x0 + gable_t * 0.5, ym, 0.5 * FL_Z[1]), (gable_t, W, FL_Z[1]), 'dorm_base_grey')
        fr.box(body, (x0 + gable_t * 0.5, ym, 0.5 * (FL_Z[1] + PARAPET_TOP)),
               (gable_t, W, PARAPET_TOP - FL_Z[1]), 'dorm_white')
    if add_east_gable:
        fr.box(body, (x1 - gable_t * 0.5, ym, 0.5 * FL_Z[1]), (gable_t, W, FL_Z[1]), 'dorm_base_grey')
        fr.box(body, (x1 - gable_t * 0.5, ym, 0.5 * (FL_Z[1] + PARAPET_TOP)),
               (gable_t, W, PARAPET_TOP - FL_Z[1]), 'dorm_white')

    # 2. Horizontal Blue-Grey Ceramic Tile Floor Belt Stripes wrapping Gables & North Facade (verified 8K!)
    for fl in range(1, 7):
        zf = FL_Z[fl]
        band_h = 0.56 if fl < 6 else 0.48
        # Continuous floor slab extending to balcony front edge
        fr.box(body, (xm, ym, zf - 0.12), (L, W, 0.24), 'dorm_white')
        # Proud blue-grey floor belt stripe on West & East gables
        if add_west_gable:
            fr.box(trim, (x0 - 0.015, ym, zf - 0.06), (0.04, W + 0.03, band_h), 'dorm_band_grey')
            # Recessed horizontal corridor strip window with crisp sill, lintel & mullions (ref_01/ref_sign_dorm1_donor)
            if fl < 6:
                wz = zf + 1.55
                wy = ym + 0.85
                fr.box(trim, (x0 - 0.02, wy, wz), (0.14, 2.36, 0.72), 'mullion_green')
                fr.box(trim, (x0 - 0.05, wy, wz - 0.38), (0.20, 2.46, 0.08), 'dorm_white')
                fr.box(trim, (x0 - 0.05, wy, wz + 0.38), (0.18, 2.46, 0.07), 'dorm_white')
                fr.box(trim, (x0 - 0.01, wy, wz), (0.06, 2.16, 0.52), 'glazing')
                fr.box(trim, (x0 - 0.04, wy, wz), (0.10, 0.07, 0.56), 'mullion_green')
        if add_east_gable:
            fr.box(trim, (x1 + 0.015, ym, zf - 0.06), (0.04, W + 0.03, band_h), 'dorm_band_grey')
            if fl < 6:
                wz = zf + 1.55
                wy = ym + 0.85
                fr.box(trim, (x1 + 0.02, wy, wz), (0.14, 2.36, 0.72), 'mullion_green')
                fr.box(trim, (x1 + 0.05, wy, wz - 0.38), (0.20, 2.46, 0.08), 'dorm_white')
                fr.box(trim, (x1 + 0.01, wy, wz), (0.06, 2.16, 0.52), 'glazing')
                fr.box(trim, (x1 + 0.04, wy, wz), (0.10, 0.07, 0.56), 'mullion_green')

    # Vertical donor name relief on Dorm 1# South Wing West Gable (verified ref_sign_dorm1_donor_8k.png!)
    # 9 stacked characters spanning floors 4F-6F (total column height 6.80m -> ~0.58m per character, clean inside gable!)
    if donor_gable and add_west_gable:
        fr.glyph(signs, 'zh_libicong_v', (x0 - 0.02, ym - 1.35, 14.95), 6.80, 0.055, 'dorm_red', facing='-x')

    # 3. SOUTH FACADE (Balcony Side — ref_03_dorm3_south_balconies_8k.png!)
    bay_span = 4.65
    n_bays = max(3, int(round((L - 1.2) / bay_span)))
    bw = (L - 1.2) / n_bays
    xb0 = x0 + 0.60
    s_sign = -1.0 if not flip_balcony else 1.0
    y_front = y0 if not flip_balcony else y1

    # Ground floor (1F): cool-grey low wall + full-height vertical steel security bars + emergency glass exit!
    fr.box(body, (xm, y_front - s_sign * 0.14, 0.52), (L - 1.0, 0.28, 1.04), 'dorm_base_grey')
    # Vertical steel security grille bars along 1F (spaced 0.55m for clean WebGL readability without bloat)
    exit_bay = n_bays // 2
    for ib in range(n_bays):
        bx0 = xb0 + ib * bw
        bx1 = bx0 + bw
        bxm = 0.5 * (bx0 + bx1)
        if ib == exit_bay:
            # 1F Recessed emergency double glass door + 4 grey granite steps (ref_03)
            fr.box(trim, (bxm, y_front - s_sign * 0.55, 1.38), (2.40, 0.14, 2.60), 'mullion_green')
            fr.box(trim, (bxm, y_front - s_sign * 0.58, 1.38), (2.22, 0.06, 2.42), 'glazing')
            fr.box(trim, (bxm, y_front - s_sign * 0.54, 1.38), (0.08, 0.16, 2.50), 'mullion_green')
            for st in range(4):
                fr.box(body, (bxm, y_front + s_sign * (0.25 + st * 0.34), 0.42 - st * 0.11),
                       (2.90, 0.36, 0.14), 'canteen_stone')
        else:
            # Vertical stainless security bars
            n_bars = max(4, int(bw / 0.52))
            for k in range(n_bars):
                bar_x = bx0 + (k + 0.5) * (bw / n_bars)
                fr.box(trim, (bar_x, y_front - s_sign * 0.14, 2.15), (0.045, 0.045, 2.28), 'grille_silver')
        # Structural column pier between 1F bays
        fr.box(body, (bx0, y_front - s_sign * 0.18, 0.5 * FL_Z[1]), (0.28, 0.36, FL_Z[1]), 'dorm_base_grey')

    # Upper floors (2F–6F): Staggered cantilevered balcony boxes + alternating solid white/grey parapets & horizontal bar railings!
    for fl in range(1, 6):
        z0 = FL_Z[fl]
        z1 = FL_Z[fl + 1]
        for ib in range(n_bays):
            bx0 = xb0 + ib * bw
            bx1 = bx0 + bw
            bxm = 0.5 * (bx0 + bx1)
            # Balcony divider wall & ceiling cross-rib beam (ref_03 top edge!)
            fr.box(body, (bx0, y_front - s_sign * (balc_depth * 0.5), 0.5 * (z0 + z1)),
                   (0.18, balc_depth, z1 - z0 - 0.10), 'dorm_white')
            fr.box(body, (bxm, y_front - s_sign * (balc_depth * 0.5), z1 - 0.24),
                   (0.18, balc_depth, 0.24), 'dorm_white')
            # Recessed teal-green sliding balcony door & window on inner wall with transom & twin mullions
            fr.box(trim, (bxm, y_balc_in - s_sign * 0.05, z0 + 1.36), (bw - 0.72, 0.14, 2.42), 'mullion_green')
            fr.box(trim, (bxm, y_balc_in - s_sign * 0.07, z0 + 1.36), (bw - 0.88, 0.06, 2.24), 'glazing')
            fr.box(trim, (bxm, y_balc_in - s_sign * 0.04, z0 + 1.36), (0.08, 0.16, 2.34), 'mullion_green')
            fr.box(trim, (bxm, y_balc_in - s_sign * 0.04, z0 + 2.08), (bw - 0.78, 0.16, 0.07), 'mullion_green')
            # Signature Phoenix alternating balcony parapet (ref_03!):
            # Projecting staggered step every even/odd bay (+0.28m extra cantilever on alternating bays!)
            proj = 0.26 if ((ib + fl) % 2 == 0) else 0.0
            yf_b = y_front + s_sign * proj
            if proj > 0.01:
                fr.box(body, (bxm, y_front + s_sign * (proj * 0.5), z0 - 0.10), (bw - 0.12, proj + 0.12, 0.22), 'dorm_white')
            # Left 52% = solid tiled parapet (blue-grey lower band + white upper band); Right 48% = horizontal metal bar railing!
            sw = (bw - 0.34) * 0.52
            rw = (bw - 0.34) * 0.46
            xs_c = bx0 + 0.16 + sw * 0.5
            xr_c = bx1 - 0.16 - rw * 0.5
            # Solid parapet lower blue-grey stripe + upper white tile
            fr.box(trim, (xs_c, yf_b - s_sign * 0.10, z0 + 0.24), (sw, 0.20, 0.48), 'dorm_band_grey')
            fr.box(body, (xs_c, yf_b - s_sign * 0.10, z0 + 0.78), (sw, 0.20, 0.62), 'dorm_white')
            # Vertical projecting white-tile fin pier separating solid & railing zones (signature ref_03!)
            fr.box(body, (bx0 + 0.16 + sw + 0.04, yf_b - s_sign * 0.11, z0 + 0.58), (0.28, 0.24, 1.18), 'dorm_white')
            # Right half: lower curb + 4 horizontal bronze/stainless rails + end posts
            fr.box(trim, (xr_c, yf_b - s_sign * 0.10, z0 + 0.22), (rw, 0.20, 0.44), 'dorm_band_grey')
            for rj in range(4):
                rz = z0 + 0.56 + rj * 0.18
                fr.box(trim, (xr_c, yf_b - s_sign * 0.08, rz), (rw, 0.045, 0.045), 'bronze_rail')
            fr.box(trim, (bx1 - 0.18, yf_b - s_sign * 0.08, z0 + 0.78), (0.055, 0.055, 0.72), 'bronze_rail')

    # 4. NORTH FACADE (Corridor/Window Side — ref_04_dorm3_north_windows_8k.png!)
    y_north = y1 if not flip_balcony else y0
    n_sign = 1.0 if not flip_balcony else -1.0
    for ib in range(n_bays):
        bx0 = xb0 + ib * bw
        bx1 = bx0 + bw
        bxm = 0.5 * (bx0 + bx1)
        # Alternating vertical blue-grey tile pier strip (proud 0.05m, ref_04!)
        pier_mat = 'dorm_band_grey' if (ib % 2 == 0) else 'dorm_white'
        fr.box(trim, (bx0, y_north - n_sign * 0.08, 0.5 * (FL_Z[1] + FL_Z[6])),
               (0.54, 0.18, FL_Z[6] - FL_Z[1]), pier_mat)
        # AC condenser niche column on right 22% of bay, paired sliding windows on left 78%
        win_w = (bw - 0.62) * 0.72
        ac_w = (bw - 0.62) * 0.24
        xw_c = bx0 + 0.34 + win_w * 0.5
        xac_c = bx1 - 0.26 - ac_w * 0.5
        for fl in range(6):
            z0 = FL_Z[fl]
            # Blue-grey horizontal spandrel stripe under window
            fr.box(trim, (bxm, y_north - n_sign * 0.08, z0 + 0.26), (bw - 0.12, 0.14, 0.52),
                   'dorm_base_grey' if fl == 0 else 'dorm_band_grey')
            # Paired jade-green aluminum sliding window (recessed with outer frame + center mullion + transom)
            wz = z0 + 1.82
            wh = 1.62
            fr.box(trim, (xw_c, y_north - n_sign * 0.14, wz), (win_w, 0.14, wh), 'mullion_green')
            fr.box(trim, (xw_c, y_north - n_sign * 0.18, wz), (win_w - 0.16, 0.06, wh - 0.16), 'glazing')
            fr.box(trim, (xw_c, y_north - n_sign * 0.13, wz), (0.07, 0.15, wh - 0.08), 'mullion_green')
            fr.box(trim, (xw_c, y_north - n_sign * 0.13, wz + 0.38), (win_w - 0.08, 0.15, 0.06), 'mullion_green')
            # AC condenser outdoor unit + horizontal safety bars in niche (ref_04!)
            fr.box(trim, (xac_c, y_north - n_sign * 0.22, z0 + 0.92), (ac_w * 0.82, 0.34, 0.62), 'ac_white')
            for rj in range(3):
                fr.box(trim, (xac_c, y_north - n_sign * 0.04, z0 + 0.65 + rj * 0.22),
                       (ac_w, 0.04, 0.04), 'grille_silver')

    # 5. ROOF PARAPET, WATERPROOF DECK, STAIRWELL HEADHOUSES & ICONIC ARCHED WHITE PERGOLA TRELLIS + CRIMSON CORBELS!
    # Perimeter roof parapet walls & crisp coping caps (z = 19.45..20.52m)
    fr.box(body, (xm, ym, FL_Z[6] + 0.08), (L - 0.4, W - 0.4, 0.16), 'roof_deck')
    fr.box(body, (xm, y0 + 0.18, 0.5 * (FL_Z[6] + PARAPET_TOP)), (L, 0.34, PARAPET_TOP - FL_Z[6]), 'dorm_white')
    fr.box(body, (xm, y1 - 0.18, 0.5 * (FL_Z[6] + PARAPET_TOP)), (L, 0.34, PARAPET_TOP - FL_Z[6]), 'dorm_white')
    fr.box(trim, (xm, y0 + 0.18, PARAPET_TOP + 0.05), (L + 0.06, 0.42, 0.10), 'dorm_band_grey')
    fr.box(trim, (xm, y1 - 0.18, PARAPET_TOP + 0.05), (L + 0.06, 0.42, 0.10), 'dorm_band_grey')
    _dorm_roof(trim, fr, x0, x1, y0, y1, roof_type, add_west_gable, add_east_gable)


def _condensers(part, fr, x, y, z, count, dx, dy):
    """Grouped vertical fan units seated on two continuous channels."""
    for i in range(count):
        cx, cy = x + dx*i, y + dy*i
        for u in (-0.38, 0.38):
            fr.box(part, (cx+u, cy, z+0.11), (0.12, 1.12, 0.22), 'canteen_stone_dk')
        fr.box(part, (cx, cy, z+0.94), (1.1, 1.02, 1.50), 'ac_white')
        fr.box(part, (cx-0.56, cy, z+0.97), (0.035, 0.84, 1.22), 'core')
        fr.rod(part, (cx, cy, z+1.68), (cx, cy, z+1.74), 0.82, 'core', sides=12)
        fr.rod(part, (cx, cy, z+1.72), (cx, cy, z+1.78), 0.24, 'grille_silver', sides=8)


def _dorm_roof(part, fr, x0, x1, y0, y1, kind, west, east):
    """DJI 0024/0025. Tall paired white towers alternate with low, open dark eaves."""
    length, width = x1-x0, y1-y0
    mid = (y0+y1)/2
    z = FL_Z[-1]+0.16
    compact = kind.startswith('five')
    tall = kind in ('north', 'five_mid')
    stations = {
        'north': (0.115, 0.866), 'south': (0.153, 0.51, 0.866),
        'five_mid': (0.43,), 'five_n': (0.435,), 'five_s': (0.345,),
    }[kind]
    for idx, f in enumerate(stations):
        x = x0+length*f
        w = width-1.65
        depth = 3.7 if tall else 4.65
        h = 6.32 if tall else 2.65
        # The low stairs have a recessed south gallery under an oversailing slab.
        cut = 0 if tall else 2.0
        fr.box(part, (x, mid+cut/2, z+h/2), (depth, w-cut, h), 'dorm_white')
        if not tall:
            for dx in (-1.85, 1.85):
                fr.box(part, (x+dx, mid-w/2+0.15, z+h/2), (0.24, 0.26, h), 'dorm_white')
            fr.box(part, (x, mid, z+h-0.04), (depth+0.85, w+1.0, 0.20), 'dorm_red')
        cap_d = depth+(0.32 if tall else 1.02)
        cap_w = w+(0.30 if tall else 1.16)
        fr.box(part, (x, mid, z+h+0.14), (cap_d, cap_w, 0.18), 'canteen_stone_dk')
        for side in (-1, 1):
            fr.box(part, (x+side*(cap_d/2-0.065), mid, z+h+0.29),
                   (0.13, cap_w, 0.16), 'bronze_rail' if not tall else 'dorm_band_grey')
        xf = x-depth/2
        door_y = mid-w/2+cut+1.15
        fr.box(part, (xf-0.025, door_y, z+1.04), (0.08, 1.21, 2.08), 'dorm_base_grey')
        fr.box(part, (xf-0.06, door_y, z+1.29), (0.035, 0.95, 0.96), 'core')
        if tall:
            for j, ph in enumerate((3.7, 2.8, 4.75)):
                py = mid-0.8+1.72*j
                fr.box(part, (xf-0.08, py, z+ph/2), (0.12, 0.12, ph), 'grille_silver')
            if kind == 'five_mid':
                fr.box(part, (xf-0.05, door_y, z+4.39), (0.14, 1.3, 2.05), 'glazing')
            elif idx == 1:
                # Open equipment frame above the far headhouse, not a filled sign panel.
                for j in range(4):
                    yy = mid-2.1+1.4*j
                    for xx in (x-0.62, x+0.62):
                        fr.box(part, (xx, yy, z+h+1.59), (0.105, 0.105, 2.84), 'ac_white')
                    fr.box(part, (x, yy, z+h+2.98), (1.36, 0.12, 0.12), 'ac_white')
                for xx in (x-0.62, x+0.62):
                    for hi in (1.53, 2.98):
                        fr.box(part, (xx, mid, z+h+hi), (0.105, 4.32, 0.12), 'ac_white')
    # Square modular tank on sleepers, grouped top-discharge condensers, exposed pipe runs.
    tx = x0 + length*({'north':0.49, 'south':0.395, 'five_s':0.60,
                      'five_mid':0.765, 'five_n':0.74}[kind])
    ty = mid+0.72
    if kind != 'five_mid':
        for offset in (-1.4, -0.47, 0.47, 1.4):
            fr.box(part, (tx+offset, ty, z+0.26), (0.27, 3.58, 0.52), 'canteen_stone')
        fr.box(part, (tx, ty, z+1.79), (3.78, 3.1, 2.56), 'grille_silver')
        for sx in (-1.91, 1.91):
            for dy in (-0.78, 0.78):
                for dz in (1.16, 2.42):
                    fr.box(part, (tx+sx, ty+dy, z+dz), (0.06, 1.47, 1.18), 'ac_white')
        for off in (-0.94, 0.0, 0.94):
            fr.box(part, (tx+off, ty, z+3.09), (0.043, 3.10, 0.045), 'ac_white')
    ax = tx + (2.95 if kind=='north' else -3.0 if not compact else 0.0)
    ay = mid-2.23 if compact else mid+0.2
    _condensers(part, fr, ax, ay, z, 2 if compact else 3, 1.42 if compact or kind=='north' else -1.42, 0)
    for y in (y0+0.98, y1-0.95):
        fr.box(part, ((x0+x1)/2, y, z+0.07), (length-1.0, 0.10, 0.14), 'canteen_stone')
        for i in range(4 if compact else 8):
            px = x0+(i+0.5)*length/(4 if compact else 8)
            fr.box(part, (px, y, z+0.44), (0.16, 0.16, 0.88), 'ac_white')
    for i in range(1, 4 if compact else 8):
        fr.box(part, (x0+length*i/(4 if compact else 8), mid, z+0.014),
               (0.055, width-0.75, 0.035), 'canteen_stone')
    for gx, side, enabled in ((x0, -1, west), (x1, 1, east)):
        if not enabled:
            continue
        fr.box(part, (gx-side*0.24, mid, PARAPET_TOP+0.05), (0.53, width-0.50, 0.10), 'dorm_band_grey')
        if compact:
            continue
        # Curved eyebrow BELOW the coping line. Trellis spans the projecting portion only.
        def arc(u):
            bow = math.sin(math.pi*u)
            return gx+side*(1.42+0.26*bow), y0+0.68+(width-1.36)*u, 19.10+0.29*bow
        for k in range(13):
            a = arc(k/12)
            if k:
                fr.rod(part, arc((k-1)/12), a, 0.21, 'dorm_white', depth=0.27)
            fr.rod(part, (gx-side*0.06, a[1], a[2]), a, 0.16, 'dorm_white', depth=0.22)
        for t in (0.087, 0.913):
            _, y, top = arc(t)
            for j in range(5):
                dep = 1.46-0.28*j
                fr.box(part, (gx+side*(dep/2-0.04), y, top-0.31-0.47*j),
                       (dep, 0.27, 0.48), 'dorm_red')


def _add_dorm_entrance_pavilion(body, trim, signs, fr, x_west, x_east, y_south, y_north, dorm_num):
    """Build the 3-story stepped modernist West Entrance Pavilion connecting North & South wings,
    featuring the 7-step granite entrance stair, red terracotta porch, 6-leaf jade-green glazed doors,
    stepped 2F/3F slit parapet, and the photo-verified brushed-aluminum + ochre signplate (1#-5#)."""
    W = y_north - y_south
    D = x_east - x_west
    ym = 0.5 * (y_south + y_north)
    xm = 0.5 * (x_west + x_east)

    # 1. Ground Floor Entry Platform (Dorm 1# uses 2026-12-26 renovated 4-step dark granite terrace & Student Affairs Hall)
    porch_z = 0.64 if dorm_num == 1 else 0.88
    if dorm_num != 1:
        fr.box(body, (xm, ym, 0.5 * porch_z), (D, W, porch_z), 'terracotta_pave')
        # Wide 7-step grey granite staircase projecting West from x_west
        stair_w = min(9.2, W * 0.58)
        for st in range(7):
            sz = porch_z - st * (porch_z / 7.0)
            sx = x_west - 0.35 - st * 0.34
            fr.box(body, (sx, ym, 0.5 * sz), (0.36, stair_w, sz), 'canteen_stone')
        # Flanking low granite retaining cheeks / planter walls beside the stairs (ref_01/02/21)
        for side in (-1.0, 1.0):
            py = ym + side * (stair_w * 0.5 + 1.35)
            fr.box(body, (x_west - 1.35, py, 0.52), (2.70, 2.30, 1.04), 'canteen_stone')
            fr.box(trim, (x_west - 1.35, py, 1.06), (2.52, 2.12, 0.08), 'lawn_green')

        # 2. Recessed 1F Entrance Lobby Core + Deep Foyer + 6-leaf Jade-Green Aluminum Glazed Doors + Security Grille (ref_01/02/05!)
        door_x = x_west + 1.45
        door_w = min(7.6, W * 0.46)
        # Recessed inner foyer back wall (2.4m behind doors so glass lobby has authentic architectural depth!)
        fr.box(body, (0.5 * (door_x + 2.4 + x_east), ym, 2.20), (max(1.2, x_east - door_x - 2.4), W - 0.4, 2.75), 'dorm_base_grey')
        # Side walls flanking recessed entrance foyer
        fr.box(body, (door_x + 1.15, ym - 0.4 + door_w * 0.5 + 1.4, 2.20), (2.50, 2.60, 2.75), 'dorm_base_grey')
        fr.box(body, (door_x + 1.15, ym - 0.4 - door_w * 0.5 - 2.6, 2.20), (2.50, 2.40, 2.75), 'dorm_base_grey')
        # Interior round lobby columns visible behind glazed doors (ref_02!)
        for cy_off in (-1.6, 1.6):
            fr.rod(trim, (door_x + 1.25, ym - 0.4 + cy_off, 0.85), (door_x + 1.25, ym - 0.4 + cy_off, 3.55), 0.36, 'dorm_white', sides=10)
        # Glazed 6-leaf entrance curtain screen with transom, mid-rail & handles
        fr.box(trim, (door_x, ym - 0.4, 2.28), (0.16, door_w, 2.82), 'mullion_green')
        fr.box(trim, (door_x - 0.03, ym - 0.4, 2.28), (0.06, door_w - 0.24, 2.62), 'glazing')
        for m in range(7):
            my = (ym - 0.4 - door_w * 0.5) + m * (door_w / 6.0)
            fr.box(trim, (door_x - 0.05, my, 2.28), (0.20, 0.09, 2.82), 'mullion_green')
        fr.box(trim, (door_x - 0.05, ym - 0.4, 2.95), (0.20, door_w, 0.09), 'mullion_green')
        fr.box(trim, (door_x - 0.05, ym - 0.4, 1.88), (0.20, door_w, 0.08), 'mullion_green')
        # Side white vertical security grille right of lobby doors (ref_01/02/05)
        grille_y0 = ym - 0.4 - door_w * 0.5 - 1.9
        for gk in range(7):
            fr.box(trim, (door_x + 0.12, grille_y0 + gk * 0.28, 2.28), (0.05, 0.05, 2.75), 'grille_silver')
    else:
        # Rear core behind Dorm 1# Student Affairs Hall (leaves x in [x_west..x_west+3.3] open for bright interior lobby!)
        fr.box(body, (0.5 * (x_west + 3.40 + x_east), ym, 2.48), (max(1.2, x_east - x_west - 3.40), W - 0.4, 3.68), 'dorm_base_grey')

    # 3. Stepped 2F & 3F Overhanging Modernist Entrance Volume (ref_01/02/05/25!)
    h_2f_0 = 4.35 if dorm_num == 1 else 3.55
    h_2f_1 = 9.40
    h_3f_top = 11.45
    # Main recessed connector mass (floors 2-3)
    fr.box(body, (0.5 * (x_west + (0.08 if dorm_num == 1 else 0.45) + x_east), ym, 0.5 * (h_2f_0 + h_2f_1)),
           (x_east - x_west - (0.08 if dorm_num == 1 else 0.45), W - 0.2, h_2f_1 - h_2f_0), 'dorm_white')
    # Forward-stepping plaque bay (projects to x_west - 0.22 on Dorms 2#-5#; flush renovated white 2F on Dorm 1#)
    bay_w = min(6.2, W * 0.38)
    bay_y = ym + 1.15
    if dorm_num != 1:
        fr.box(body, (x_west + 0.90, bay_y, 0.5 * (h_2f_0 + h_2f_1)), (2.25, bay_w, h_2f_1 - h_2f_0), 'dorm_white')
        # Horizontal blue-grey tile stripes wrapping the stepped 2F/3F entrance pavilion (exact match to ref_01/02/05!)
        for zb in (4.15, 8.65):
            fr.box(trim, (x_west - 0.24, bay_y, zb), (0.06, bay_w + 0.04, 0.62), 'dorm_band_grey')
            fr.box(trim, (x_west + 0.42, ym, zb), (0.06, W - 0.16, 0.62), 'dorm_band_grey')
    else:
        # Clean upper blue-grey fascia band near 3F only; 2F above Student Affairs Hall is crisp renovated white
        fr.box(trim, (x_west + 0.06, ym, 8.85), (0.06, W - 0.16, 0.46), 'dorm_band_grey')

    # 3F Stepped Parapet with TRUE PIERCED VERTICAL & HORIZONTAL SLIT OPENINGS (ref_01/05/21!)
    # Lower horizontal slit band (z=9.40..9.80m) with discrete piers & top parapet blocks (z=9.80..11.45m) with real vertical slits!
    y_slits = [-5.4, -3.4, -0.6, 1.1, 2.8, 5.2]
    y_edges = [y_south + 0.2]
    for sy_off in y_slits:
        if abs(sy_off) < W * 0.44:
            y_edges.extend([ym + sy_off - 0.19, ym + sy_off + 0.19])
    y_edges.append(y_north - 0.2)
    # Continuous top parapet coping beam (z = 11.05..11.45) & bottom sill (z = 9.40..9.72)
    fr.box(body, (x_west + 0.12, ym, 11.25), (0.52, W - 0.4, 0.40), 'dorm_white')
    fr.box(body, (x_west + 0.12, ym, 9.52), (0.52, W - 0.4, 0.24), 'dorm_white')
    # Solid parapet piers between true pierced vertical slits + crimson-red accent spacers (exact ref_01/02!)
    for k in range(0, len(y_edges) - 1, 2):
        ya, yb = y_edges[k], y_edges[k + 1]
        if yb - ya > 0.25:
            fr.box(body, (x_west + 0.12, 0.5 * (ya + yb), 10.35), (0.50, yb - ya, 1.44), 'dorm_white')
    for sy_red in (-2.4, 0.4, 3.2):
        if abs(sy_red) < W * 0.42:
            fr.box(trim, (x_west - 0.02, ym + sy_red, 9.52), (0.36, 0.28, 0.26), 'dorm_red')
    # Dark interior backing set 0.45m behind the pierced slits for crisp deep shadow contrast
    fr.box(trim, (x_west + 0.68, ym, 10.35), (0.14, W - 1.0, 1.65), 'core')
    # Roof deck on top of 3F pavilion
    fr.box(body, (xm, ym, h_2f_1 + 0.08), (D - 0.6, W - 0.6, 0.16), 'roof_deck')

    # Recessed courtyard-side lobby entry and edge of the exposed connector roof.
    fr.box(trim, (x_east, ym, 2.07), (0.18, 4.24, 2.52), 'mullion_green')
    fr.box(trim, (x_east+0.11, ym, 2.08), (0.08, 4.02, 2.30), 'glazing')
    for i in (-1, 0, 1):
        fr.box(trim, (x_east+0.16, ym+i, 2.08), (0.075, 0.07, 2.36), 'mullion_green')
    for i in range(5):
        fr.box(trim, (x_east+0.16+i*0.32, ym, 0.46-i*0.075), (0.33, 4.8, 0.84-i*0.15), 'canteen_stone')
    fr.box(trim, (x_east-0.13, ym, 9.94), (0.26, W, 1.12), 'dorm_white')
    for level in (5.12, 7.78):
        for j in range(-3, 4):
            fr.box(trim, (x_east+0.025, ym+j*2.26, level), (0.12, 1.85, 1.44), 'mullion_green')
            fr.box(trim, (x_east+0.095, ym+j*2.26, level), (0.035, 1.61, 1.25), 'glazing')

    # 4. PHOTO-VERIFIED 1:1 BRUSHED-ALUMINUM & GOLDEN-OCHRE PLAQUE ("2..5 / 凤凰苑 / Phoenix Garden")
    # (Dorm 1# mounts its precision rounded-top corner "1" plaque adjacent to the Student Affairs Hall)
    if dorm_num != 1:
        px = x_west - 0.245
        py = bay_y - 0.15
        pz = 5.90
        pw, ph, pt = 1.34, 1.64, 0.050
        # Main brushed silver-aluminum backing plate
        fr.box(signs, (px - pt * 0.5, py, pz), (pt, pw, ph), 'sign_silver')
        # Warm golden-ochre horizontal stripe at lower-middle (18% height, z = pz - 0.44)
        fr.box(signs, (px - pt - 0.009, py, pz - 0.43), (0.020, pw + 0.010, 0.30), 'sign_ochre')
        # Subtle dark bevel rim line at bottom
        fr.box(signs, (px - pt - 0.008, py, pz - ph * 0.5 + 0.016), (0.018, pw, 0.032), 'sign_dark')
        # 3D Extruded Bold Numeral ("2", "3", "4", "5") — 0.80m tall, raised 0.044m!
        fr.glyph(signs, f'num_{dorm_num}', (px - pt, py, pz + 0.22), 0.80, 0.044, 'sign_dark', facing='-x')
        # 3D Extruded Chinese "凤凰苑" centered on the golden-ochre stripe!
        fr.glyph(signs, 'zh_fenghuangyuan', (px - pt - 0.018, py, pz - 0.43), 0.21, 0.030, 'sign_dark', facing='-x')
        # 3D Extruded English "Phoenix Garden" centered on the lower silver strip!
        fr.glyph(signs, 'en_phoenix_garden', (px - pt, py, pz - 0.68), 0.110, 0.022, 'sign_dark', facing='-x')


def _cast_hall_title(fr, part, g, cx, cy, cz, depth, mat):
    """Extrude traced 2D fascia glyphs from phoenix_dorms_ground_v4.json facing -X."""
    n = len(g['xz'])
    # Viewing from -X toward +X: viewer's right is -Y, viewer's up is +Z, outward extrusion is -X.
    points = [fr.pt3(cx - d, cy - u, cz + v) for d in (0.0, depth) for u, v in g['xz']]
    faces = list(g['faces']) + [tuple(i + n for i in f) for f in g['faces']]
    for loop in g['loops']:
        faces.extend((i, j, j + n, i + n) for i, j in zip(loop, loop[1:] + loop[:1]))
    part.solid(points, faces, mat)


def _add_dorm1_corner_plaque(signs, fr, x_face, py, pz):
    """Precision rounded-top brushed-aluminum + warm-ochre '1' plaque on Dorm 1# corner (photo 06)."""
    pw, ph, pt = 1.24, 1.44, 0.055
    r = 0.18
    # Build rounded-top-corner 2D silhouette in (y_off, z_off) and loft along -X
    ring_yz = [(-pw * 0.5, -ph * 0.5), (pw * 0.5, -ph * 0.5)]
    # Top-right rounded corner (+pw/2, +ph/2)
    for k in range(6):
        a = k * (0.5 * math.pi / 5.0)
        ring_yz.append((pw * 0.5 - r + r * math.cos(a), ph * 0.5 - r + r * math.sin(a)))
    # Top-left rounded corner (-pw/2, +ph/2)
    for k in range(6):
        a = 0.5 * math.pi + k * (0.5 * math.pi / 5.0)
        ring_yz.append((-pw * 0.5 + r + r * math.cos(a), ph * 0.5 - r + r * math.sin(a)))
    # Outer bright silver bezel plate (slightly wider) + main brushed silver aluminum face
    sec_back = [fr.pt3(x_face, py + y, pz + z) for y, z in ring_yz]
    sec_front = [fr.pt3(x_face - pt, py + y, pz + z) for y, z in ring_yz]
    signs.loft([sec_back, sec_front], 'sign_silver', caps=True)
    # Warm muted sand-ochre horizontal bar across lower third + thin crisp dark divider grooves
    ochre_z = pz - 0.34
    fr.box(signs, (x_face - pt - 0.008, py, ochre_z), (0.018, pw + 0.008, 0.25), 'sign_ochre')
    fr.box(signs, (x_face - pt - 0.010, py, ochre_z + 0.135), (0.014, pw + 0.006, 0.022), 'sign_dark')
    fr.box(signs, (x_face - pt - 0.010, py, ochre_z - 0.135), (0.014, pw + 0.006, 0.022), 'sign_dark')
    # Bold raised '1' with crisp white/silver raised border outline + dark charcoal inner face (photo 06!)
    fr.glyph(signs, 'num_1', (x_face - pt, py, pz + 0.24), 0.72, 0.032, 'sign_white', facing='-x')
    fr.glyph(signs, 'num_1', (x_face - pt - 0.026, py, pz + 0.24), 0.65, 0.024, 'sign_dark', facing='-x')
    # Restrained lower Chinese & English estate lettering
    fr.glyph(signs, 'zh_fenghuangyuan', (x_face - pt - 0.017, py, ochre_z), 0.18, 0.022, 'sign_dark', facing='-x')
    fr.glyph(signs, 'en_phoenix_garden', (x_face - pt, py, pz - 0.58), 0.098, 0.018, 'sign_dark', facing='-x')


def _add_dorm1_student_affairs_hall(model, fr, x_west, x_east, y_s0, y_s1, y_n0, y_n1):
    """Build Phoenix Dorm 1# ground-floor '学生事务办事大厅' (2026-12-26 photo 06):
    - Continuous 4-step dark-grey Fujian granite street terrace + sidewalk apron + 3 granite hedge planters
    - Adjacent jade-green glazed 1F dormitory doorway & precision rounded-top corner '1' metal plaque
    - Modern cantilevered brushed dark-grey aluminum trapezoidal glass portal box with raked side cheeks
    - Recessed floor-to-ceiling transparent glass curtain wall, frosted push band & warm-lit modern interior
    - Traced 3D crimson-red fascia lettering '学生事务办事大厅' + restrained left geometric emblem."""
    hall = model.part('PHX4_Dorm1_Hall')
    hall_sign = model.part('PHX4_Dorm1_Hall_Sign')

    # 1. Continuous 4-step dark-grey granite street terrace spanning full Dorm 1# West frontage (zero road overlap!)
    y_lo, y_hi = y_s0 + 0.30, y_n1 - 0.30
    y_mid = 0.5 * (y_lo + y_hi)
    y_span = y_hi - y_lo
    terrace_z = 0.64
    # Sidewalk apron west of bottom step (lx in [-3.18, -2.52], clear of road curb at x ~ 442.6)
    fr.box(hall, (x_west - 2.85, y_mid, -0.015), (0.68, y_span + 0.6, 0.05), 'paving')
    # 4 continuous dark granite steps ascending from sidewalk (z=0.00) to terrace deck (z=0.64)
    for st in range(4):
        z_top = (st + 1) * 0.16
        lx_c = x_west - 2.38 + st * 0.30
        if st < 3:
            fr.box(hall, (lx_c, y_mid, 0.5 * z_top), (0.31, y_span, z_top), 'hall_granite_dk')
            fr.box(hall, (lx_c - 0.145, y_mid, z_top - 0.012), (0.032, y_span + 0.02, 0.024), 'canteen_stone')
        else:
            # Top terrace promenade deck (lx from -1.63 to +0.25 across full frontage, plus pavilion platform to x_east)
            fr.box(hall, (x_west - 0.69, y_mid, 0.5 * terrace_z), (1.88, y_span, terrace_z), 'hall_granite_dk')
            fr.box(hall, (x_west - 1.62, y_mid, terrace_z - 0.012), (0.035, y_span + 0.02, 0.024), 'canteen_stone')
            fr.box(hall, (0.5 * (x_west + 0.25 + x_east), 0.5 * (y_s1 + y_n0), 0.5 * terrace_z),
                   (x_east - x_west - 0.25, y_n0 - y_s1, terrace_z), 'paving')

    # 3 dark-granite rectangular shrub planter boxes interrupting the 4-step terrace (exact photo 06 rhythm!)
    for idx_p, py in enumerate((29.8, 19.6, 9.2)):
        fr.box(hall, (x_west - 2.02, py, 0.44), (1.12, 2.55, 0.88), 'hall_granite_dk')
        fr.box(hall, (x_west - 2.02, py, 0.90), (1.18, 2.61, 0.06), 'canteen_stone')
        # Organic sculpted multi-lobe boxwood hedge bushes inside planter (watertight smooth lofts!)
        for j in range(5):
            by = py - 0.82 + j * 0.41
            bx = x_west - 2.02 + 0.14 * math.sin(j * 2.1 + idx_p)
            r = 0.34 + 0.06 * math.cos(j * 1.7 + idx_p)
            cz = 1.12 + 0.05 * math.sin(j * 2.5)
            secs = [
                [fr.pt3(bx + r * s * math.cos(k * math.tau / 8),
                        by + r * s * math.sin(k * math.tau / 8), cz + r * t)
                 for k in range(8)]
                for t, s in ((-0.75, 0.42), (-0.28, 0.94), (0.20, 1.0), (0.68, 0.72), (0.98, 0.24))
            ]
            hall.loft(secs, 'hall_hedge' if j % 2 == 0 else 'lawn_green', caps=True)

    # 2. Adjacent Jade-Green 1F Dormitory Entrance Doorway (ly in [24.8, 28.6]) + small service doorway (photo 06!)
    # Recessed dark vestibule walls behind green entrance door
    fr.box(hall, (x_west + 1.65, 26.8, 2.18), (2.8, 0.26, 3.08), 'dorm_base_grey')
    fr.box(hall, (x_west + 1.65, 24.7, 2.18), (2.8, 0.26, 3.08), 'dorm_base_grey')
    # True transparent glass screen framed by slim jade-green mullions (never buried!)
    fr.box(hall, (x_west + 0.14, 26.7, 2.16), (0.045, 3.46, 2.90), 'glazing')
    for my in (24.95, 26.12, 27.28, 28.45):
        fr.box(hall, (x_west + 0.10, my, 2.16), (0.16, 0.10, 3.04), 'mullion_green')
    for mz in (0.68, 2.98, 3.64):
        fr.box(hall, (x_west + 0.10, 26.7, mz), (0.16, 3.62, 0.10), 'mullion_green')
    # Narrow adjacent service doorway right between green door and aluminum portal (ly = 23.4..24.5)
    fr.box(hall, (x_west + 0.14, 23.95, 2.04), (0.12, 1.05, 2.80), 'hall_alu_dark')
    fr.box(hall, (x_west + 0.05, 23.95, 2.55), (0.04, 0.80, 1.05), 'glazing')
    fr.box(hall, (x_west + 0.06, 23.95, 1.28), (0.06, 0.86, 1.25), 'canteen_stone')

    # 3. Modern Cantilevered Brushed Dark-Grey Aluminum '学生事务办事大厅' Glass Portal Box (ly in [13.2, 23.0])
    hy0, hy1 = 13.20, 23.00
    hym = 0.5 * (hy0 + hy1)
    hw = hy1 - hy0
    z_base = terrace_z
    z_soffit = 3.48
    z_top = 4.38
    x_brow = x_west - 1.36     # Cantilevered top overhang front edge
    x_foot = x_west - 0.82     # Raked trapezoidal cheek base front edge
    x_back = x_west + 0.36
    cheek_t = 0.36

    # Top cantilevered dark-grey aluminum fascia brow box + crisp recessed front frame & silver flashing
    fr.box(hall, (0.5 * (x_brow + x_back), hym, 0.5 * (z_soffit + z_top)),
           (x_back - x_brow, hw, z_top - z_soffit), 'hall_alu_grey')
    # Slim outer aluminum trim bezel wrapping brow face
    fr.box(hall, (x_brow - 0.018, hym, z_top - 0.03), (0.045, hw + 0.04, 0.06), 'grille_silver')
    fr.box(hall, (x_brow - 0.018, hym, z_soffit + 0.03), (0.045, hw + 0.04, 0.06), 'grille_silver')
    fr.box(hall, (x_brow - 0.015, hy0 + 0.03, 0.5 * (z_soffit + z_top)), (0.04, 0.06, z_top - z_soffit), 'grille_silver')
    fr.box(hall, (x_brow - 0.015, hy1 - 0.03, 0.5 * (z_soffit + z_top)), (0.04, 0.06, z_top - z_soffit), 'grille_silver')

    # Signature raked/slanted trapezoidal aluminum side cheeks (left at hy1, right at hy0) via watertight loft!
    for y_a, y_b in ((hy0, hy0 + cheek_t), (hy1 - cheek_t, hy1)):
        sec0 = [
            fr.pt3(x_foot, y_a, z_base), fr.pt3(x_back, y_a, z_base),
            fr.pt3(x_back, y_b, z_base), fr.pt3(x_foot, y_b, z_base),
        ]
        sec1 = [
            fr.pt3(x_brow, y_a, z_soffit + 0.02), fr.pt3(x_back, y_a, z_soffit + 0.02),
            fr.pt3(x_back, y_b, z_soffit + 0.02), fr.pt3(x_brow, y_b, z_soffit + 0.02),
        ]
        hall.loft([sec0, sec1], 'hall_alu_grey', caps=True)
        # Crisp brushed-silver slanted front edge strip highlighting the trapezoidal angle
        y_edge = y_b if y_a == hy0 else y_a
        fr.rod(hall, (x_foot - 0.01, y_edge, z_base + 0.04), (x_brow - 0.01, y_edge, z_soffit), 0.045, 'grille_silver', sides=4, depth=0.045)

    # Recessed portal soffit ceiling + 6 warm-white LED ceiling downlights (visible in photo 06!)
    fr.box(hall, (0.5 * (x_brow + 0.10 + x_back), hym, z_soffit - 0.02),
           (x_back - x_brow - 0.16, hw - 2 * cheek_t, 0.04), 'hall_alu_dark')
    for k in range(6):
        ly_d = hy0 + cheek_t + 0.72 + k * ((hw - 2 * cheek_t - 1.44) / 5.0)
        fr.rod(hall, (x_west - 0.76, ly_d, z_soffit - 0.05), (x_west - 0.76, ly_d, z_soffit - 0.02), 0.18, 'hall_light_warm', sides=10)

    # 4. Recessed Floor-to-Ceiling Transparent Glass Curtain Wall (lx = x_west - 0.16, z = 0.64..3.48)
    x_gl = x_west - 0.16
    gw = hw - 2 * cheek_t
    gh = z_soffit - z_base
    gz = 0.5 * (z_base + z_soffit)
    # Continuous glass curtain wall sheet (exports semi-transparent Alpha=0.63 -> reveals bright interior!)
    fr.box(hall, (x_gl, hym, gz), (0.045, gw - 0.08, gh - 0.08), 'glazing')
    # Slim dark aluminum mullions dividing the opening into 6 crisp glass bays
    for k in range(7):
        my = (hy0 + cheek_t) + k * (gw / 6.0)
        fr.box(hall, (x_gl - 0.01, my, gz), (0.09, 0.065, gh), 'hall_alu_dark')
    fr.box(hall, (x_gl - 0.01, hym, z_soffit - 0.04), (0.09, gw, 0.08), 'hall_alu_dark')
    fr.box(hall, (x_gl - 0.01, hym, z_base + 0.04), (0.09, gw, 0.08), 'hall_alu_dark')
    # Horizontal frosted privacy glass band across central entrance doors + paired stainless handles (photo 06!)
    fr.box(hall, (x_gl - 0.032, hym, z_base + 1.12), (0.014, gw * 0.64, 0.18), 'hall_frosted')
    for dy in (-0.18, 0.18):
        fr.rod(hall, (x_gl - 0.07, hym + dy, z_base + 0.85), (x_gl - 0.07, hym + dy, z_base + 1.55), 0.032, 'grille_silver', sides=8)

    # 5. Bright Modern Illuminated Interior Service Hall behind transparent curtain wall (lx in [x_west..x_west+3.35])
    # Warm cream back wall, side walls, bright illuminated ceiling & olive-green reception service counter (photo 06!)
    fr.box(hall, (x_west + 3.22, hym, gz), (0.16, gw + 0.2, gh + 0.08), 'hall_interior')
    fr.box(hall, (x_west + 1.65, hy0 + cheek_t - 0.08, gz), (3.20, 0.16, gh + 0.08), 'hall_interior')
    fr.box(hall, (x_west + 1.65, hy1 - cheek_t + 0.08, gz), (3.20, 0.16, gh + 0.08), 'hall_interior')
    fr.box(hall, (x_west + 1.65, hym, z_soffit - 0.05), (3.20, gw, 0.08), 'hall_interior')
    # Illuminated warm-white ceiling LED panels inside hall
    for lx_l in (x_west + 0.85, x_west + 2.15):
        for ly_l in (hym - 2.6, hym, hym + 2.6):
            fr.box(hall, (lx_l, ly_l, z_soffit - 0.11), (0.55, 1.45, 0.04), 'hall_light_warm')
    # Reception service counter & bright olive-green front acoustic desks clearly visible through glazing!
    fr.box(hall, (x_west + 0.98, hym - 0.35, z_base + 0.48), (0.68, 6.20, 0.96), 'hall_desk_green')
    fr.box(hall, (x_west + 0.98, hym - 0.35, z_base + 0.99), (0.78, 6.32, 0.07), 'hall_interior')
    fr.box(hall, (x_west + 2.95, hym, z_base + 1.85), (0.08, 6.80, 1.10), 'hall_light_warm')
    # Low warm-white waiting counter on left inside glass
    fr.box(hall, (x_west + 0.72, hy1 - 1.65, z_base + 0.36), (0.55, 1.85, 0.72), 'hall_interior')

    # Low slatted wood-tone planter bench at left-front base of portal (ly = 20.1..22.5, photo 06!)
    fr.box(hall, (x_west - 0.62, 21.30, z_base + 0.24), (0.52, 2.35, 0.48), 'hall_wood')
    for sj in range(4):
        fr.box(hall, (x_west - 0.89, 21.30, z_base + 0.08 + sj * 0.11), (0.03, 2.38, 0.055), 'canteen_stone_dk')

    # 6. Renovated 2F White Facade Two Tall Barred Vertical Windows directly above Portal (photo 06!)
    for wy in (16.20, 19.95):
        wz = 6.32
        # Crisp window recess glazing + slim surround frame + projecting white sill + 7 proud white horizontal bars!
        fr.box(hall, (x_west - 0.02, wy, wz), (0.04, 1.24, 2.36), 'glazing')
        for sy in (-0.64, 0.64):
            fr.box(hall, (x_west - 0.04, wy + sy, wz), (0.14, 0.09, 2.48), 'mullion_green')
        for sz in (-1.20, 1.20):
            fr.box(hall, (x_west - 0.04, wy, wz + sz), (0.14, 1.38, 0.09), 'mullion_green')
        fr.box(hall, (x_west - 0.04, wy, wz), (0.12, 0.06, 2.36), 'mullion_green')
        fr.box(hall, (x_west - 0.09, wy, wz - 1.28), (0.28, 1.56, 0.10), 'dorm_white')
        for rj in range(7):
            fr.box(hall, (x_west - 0.10, wy, wz - 0.94 + rj * 0.31), (0.038, 1.28, 0.038), 'grille_silver')

    # 7. Traced 3D Crimson-Red Fascia Lettering '学生事务办事大厅' + Left Geometric Emblem (photo 06!)
    ground_data = json.loads(Path(__file__).with_name('phoenix_dorms_ground_v4.json').read_text(encoding='utf8'))
    _cast_hall_title(fr, hall_sign, ground_data['hall_title'], x_brow, hym - 0.58, 0.5 * (z_soffit + z_top), 0.058, 'hall_sign_red')
    # Restrained left geometric HQU emblem ring + compact two-line red seal bar (no invented unreadable micro-text!)
    em_z = 0.5 * (z_soffit + z_top)
    fr.rod(hall_sign, (x_brow, 22.12, em_z), (x_brow - 0.042, 22.12, em_z), 0.42, 'sign_white', sides=16)
    fr.rod(hall_sign, (x_brow - 0.038, 22.12, em_z), (x_brow - 0.054, 22.12, em_z), 0.28, 'hall_sign_red', sides=14)
    fr.box(hall_sign, (x_brow - 0.024, 21.38, em_z + 0.07), (0.048, 0.78, 0.14), 'hall_sign_red')
    fr.box(hall_sign, (x_brow - 0.020, 21.38, em_z - 0.10), (0.040, 0.78, 0.065), 'sign_white')

    # 8. Precision Rounded-Top Corner '1' Metal Building Plaque on North Wing West Corner (ly = 30.85, z = 5.35, photo 06!)
    _add_dorm1_corner_plaque(hall_sign, fr, x_west - 0.02, 30.85, 5.35)

    _tag(hall.finish(bevel=0.0), SURVEY_GROUND_HALL)
    _tag(hall_sign.finish(bevel=0.0), SURVEY_GROUND_HALL)


def _court_stair(trim, fr, xe, edge, side):
    """Estimated dog-leg stair at the courtyard end. Keep east faces within the gable."""
    x = xe-5.7
    def pt(u, v, h):
        return (x+u, edge+side*v, h)
    for u in (0.1, 5.45):
        fr.box(trim, pt(u, 2.53, 8.59), (0.20, 0.20, 17.18), 'dorm_white')
    for k, z in enumerate(FL_Z[:-1]):
        z = max(0.16, z)
        fr.box(trim, pt(0.73, 1.34, z-0.10), (1.46, 2.68, 0.20), 'dorm_white')
        fr.box(trim, pt(0.06, 1.34, z+0.48), (0.12, 2.68, 0.97), 'dorm_white')
        fr.box(trim, pt(0.73, 2.60, z+0.48), (1.46, 0.14, 0.97), 'dorm_white')
        # Door leaf, threshold and floor landing connections.
        fr.box(trim, pt(0.76, -0.02, z+1.06), (1.24, 0.29, 2.11), 'mullion_green')
        fr.box(trim, pt(0.76, 0.14, z+1.06), (1.09, 0.045, 1.96), 'glazing')
        if k == 5:
            continue
        rise = (FL_Z[k+1]-z)/2
        fr.box(trim, pt(4.79, 1.34, z+rise-0.10), (1.53, 2.68, 0.20), 'dorm_white')
        fr.box(trim, pt(5.48, 1.34, z+rise+0.25), (0.14, 2.68, 0.52), 'dorm_white')
        for h in (0.54, 0.78, 1.02):
            fr.box(trim, pt(5.48, 1.34, z+rise+h), (0.06, 2.68, 0.06), 'bronze_rail')
            fr.box(trim, pt(4.79, 2.59, z+rise+h), (1.53, 0.06, 0.06), 'bronze_rail')
        for u, v in ((4.06,2.59), (5.48,2.59), (5.48,1.32), (5.48,0.08)):
            fr.box(trim, pt(u, v, z+rise+0.50), (0.07,0.07,1.07), 'bronze_rail')
        for j, (a,b) in enumerate(((1.46, 4.025), (4.025, 1.46))):
            z0 = z+j*rise
            v = 0.71+j*1.25
            for i in range(9):
                fr.box(trim, pt(a+(b-a)*(i+0.5)/9, v, z0+rise*(i+1)/9-0.115),
                       (0.29, 1.22, 0.23), 'canteen_stone')
            fr.rod(trim, pt(a, v, z0-0.08), pt(b, v, z0+rise-0.08),
                   1.23, 'dorm_white', depth=0.18)
            for h in (0.54, 1.02):
                fr.rod(trim, pt(a, v+0.59, z0+h), pt(b, v+0.59, z0+rise+h), 0.06, 'bronze_rail')
            for i in range(4):
                fr.box(trim, pt(a+(b-a)*i/3, v+0.59, z0+rise*i/3+0.50),
                       (0.055, 0.055, 1.06), 'bronze_rail')


def _court_garden(trim, fr, start, end, low, high):
    """Paved axis, cross paths and raised planting. Tree crowns obscure the actual joints."""
    length = end-start
    center, mid = (start+end)/2, (low+high)/2
    fr.box(trim, (center, mid, 0.06), (length, high-low, 0.12), 'paving')
    for side in (-1, 1):
        fr.box(trim, (center, mid+side*1.72, 0.135), (length, 0.34, 0.04), 'terracotta_pave')
    for j in range(11):
        fr.box(trim, (start+(j+0.5)*length/11, mid, 0.135), (0.15, 3.10, 0.04), 'terracotta_pave')
    beds = [(2.0, length-2.0)] if length < 22 else [(3.0, 14.8), (17.1, 24.3), (28.0, length-8.0)]
    for a, b in beds:
        x = start+(a+b)/2
        for side in (-1, 1):
            y = mid+side*((high-low)/4-0.15)
            w = (high-low)/2-5.25
            for mat, inset, h, depth in [('canteen_stone', 0, 0.34, 0.46),
                                          ('dorm_white_alt', 0.08, 0.575, 0.10),
                                          ('lawn_green', 0.37, 0.625, 0.08)]:
                fr.box(trim, (x, y, h), (b-a-inset, w-inset, depth), mat)
            for u in (-1, 1):
                fr.box(trim, (x+u*(b-a)*0.33, y, 0.82), (1.74, w-0.67, 0.40), 'lawn_green')


def build_u_dorm(model, num, name, osm_pts, donor_gable=False):
    """Build one of Phoenix Dorms 1#–4# (U-shape opening East) aligned 1:1 to its 8 OSM vertices."""
    ne_o, nw_o, sw_o, se_o, se_i, sw_i, nw_i, ne_i = osm_pts
    # Compute exact local architectural frame: origin = sw_o, +X along SW->SE, +Y along SW->NW
    yaw = math.atan2(se_o[1] - sw_o[1], se_o[0] - sw_o[0])
    fr = LocalFrame(sw_o, yaw)
    c, s = math.cos(yaw), math.sin(yaw)

    def to_local(p):
        dx, dy = p[0] - sw_o[0], p[1] - sw_o[1]
        return (dx * c + dy * s, -dx * s + dy * c)

    loc = [to_local(p) for p in osm_pts]
    # Exact wing extents from OSM corners:
    x_west = min(loc[1][0], loc[2][0])
    x_conn_e = 0.5 * (loc[5][0] + loc[6][0])
    x_south_e = 0.5 * (loc[3][0] + loc[4][0])
    x_north_e = 0.5 * (loc[0][0] + loc[7][0])
    y_s0 = min(loc[2][1], loc[3][1])
    y_s1 = 0.5 * (loc[4][1] + loc[5][1])
    y_n0 = 0.5 * (loc[6][1] + loc[7][1])
    y_n1 = max(loc[0][1], loc[1][1])

    body = model.part(f'PHX4_{name}_Body')
    trim = model.part(f'PHX4_{name}_Trim')
    signs = model.part(f'PHX4_{name}_Signs')

    # South 6-story wing (with donor gable lettering on Dorm 1#)
    _add_dorm_wing(body, trim, signs, fr, x_west, x_south_e, y_s0, y_s1,
                   add_west_gable=True, add_east_gable=True, donor_gable=donor_gable)
    # North 6-story wing
    _add_dorm_wing(body, trim, signs, fr, x_west, x_north_e, y_n0, y_n1,
                   add_west_gable=True, add_east_gable=True, donor_gable=False, roof_type="north")
    # West 3-story stepped entrance pavilion connecting North & South wings + real "1..4 / 凤凰苑" plaque!
    _add_dorm_entrance_pavilion(body, trim, signs, fr, x_west, x_conn_e, y_s1, y_n0, num)
    if num == 1:
        _add_dorm1_student_affairs_hall(model, fr, x_west, x_conn_e, y_s0, y_s1, y_n0, y_n1)
    _court_garden(trim, fr, x_conn_e, min(x_south_e, x_north_e), y_s1, y_n0)
    _court_stair(trim, fr, x_south_e, y_s1, 1)
    _court_stair(trim, fr, x_north_e, y_n0, -1)

    _tag(body.finish(bevel=0.016), SURVEY_DORM_OSM)
    _tag(trim.finish(bevel=0.0), SURVEY_DORM_OSM)
    _tag(signs.finish(bevel=0.0), SURVEY_DORM_SIGN)


def build_dorm5(model):
    """Build Phoenix Dorm 5# (way_410470976, 6F staggered E-shape opening SE) aligned 1:1 to its 16 OSM vertices."""
    origin_xy = OSM_DORM5[11]  # (406.80, 143.62)
    yaw = math.radians(-28.11)
    fr = LocalFrame(origin_xy, yaw)

    body = model.part('PHX4_Dorm5_Body')
    trim = model.part('PHX4_Dorm5_Trim')
    signs = model.part('PHX4_Dorm5_Signs')

    # 3 exact staggered parallel 6-story wings matching OSM_DORM5 local coordinates:
    # South Wing: lx in [0.00, 38.90], ly in [0.00, 9.93]
    _add_dorm_wing(body, trim, signs, fr, 0.00, 38.90, 0.00, 9.93, roof_type="five_s")
    # Middle Wing: lx in [-2.62, 25.10], ly in [27.68, 38.32]
    _add_dorm_wing(body, trim, signs, fr, -2.62, 25.10, 27.68, 38.32, roof_type="five_mid")
    # North Wing: lx in [-5.38, 22.02], ly in [56.14, 67.93]
    _add_dorm_wing(body, trim, signs, fr, -5.38, 22.02, 56.14, 67.93, roof_type="five_n")

    # 0025: bowed cheeks on the exposed faces of all three short wings.
    for cx, y in ((12.4, 0.0), (10.35, 27.68), (7.5, 56.14)):
        for fl in range(1, 6):
            h = FL_Z[fl]
            for i in range(8):
                def curve(j):
                    return (cx-3.6+0.9*j, y-0.33-1.12*math.sin(math.pi*j/8))
                a, b = curve(i), curve(i+1)
                fr.prism(trim, [a, b, (b[0], y+0.04), (a[0], y+0.04)], h-0.20, h+0.02, 'dorm_white')
                fr.rod(trim, (*a, h+0.48), (*b, h+0.48), 0.18, 'dorm_white', depth=1.02)
                fr.rod(trim, (*a, h+1.05), (*b, h+1.05), 0.12, 'grille_silver')
    _court_garden(trim, fr, 12.25, 25.10, 9.93, 27.68)
    _court_garden(trim, fr, 7.36, 22.02, 38.32, 56.14)

    # South NW Main Entrance Pavilion (between South & Middle wings: lx in [0.00, 12.25], ly in [9.93, 27.68])
    # Carries the verified "5 / 凤凰苑 / Phoenix Garden" brushed-aluminum & ochre plaque (ref_05_dorm5_west_entrance_8k.png!)
    _add_dorm_entrance_pavilion(body, trim, signs, fr, 0.00, 12.25, 9.93, 27.68, 5)

    for x, y, w in ((12.08, 18.805, 17.72), (7.24, 47.23, 17.8)):
        if y > 30:
            fr.box(trim, (2.4, y, 10.45), (9.74, 17.52, 0.15), 'roof_deck')
            for xx in (-2.4, x):
                fr.box(trim, (xx, y, 10.89), (0.22, w, 0.88), 'dorm_white')
        _condensers(trim, fr, x-1.12, y-4.0, 10.52 if y>30 else 9.56, 2, 0, 1.45)
    # North Secondary 3-Story Connector (between Middle & North wings: lx in [-2.55, 7.36], ly in [38.32, 56.14])
    fr.box(body, (2.40, 47.23, 5.20), (9.90, 17.82, 10.40), 'dorm_white')
    fr.box(body, (2.40, 47.23, 1.72), (9.94, 17.86, 3.44), 'dorm_base_grey')
    for zb in (4.15, 8.65):
        fr.box(trim, (-2.58, 47.23, zb), (0.06, 17.84, 0.62), 'dorm_band_grey')
    # Small glazed windows along north connector NW facade
    for wy in (42.5, 47.2, 51.9):
        for wz in (5.6, 8.0):
            fr.box(trim, (-2.58, wy, wz), (0.12, 2.4, 1.45), 'mullion_green')
            fr.box(trim, (-2.61, wy, wz), (0.06, 2.2, 1.28), 'glazing')

    _tag(body.finish(bevel=0.016), SURVEY_DORM_OSM)
    _tag(trim.finish(bevel=0.0), SURVEY_DORM_OSM)
    _tag(signs.finish(bevel=0.0), SURVEY_DORM_SIGN)


# ==============================================================================
#  PHOENIX STUDENT CANTEEN & LIFE-SERVICE COMPLEX (rel_6140047, 8,112.5 m²)
# ==============================================================================
def _add_fluted_stone_wall(part, fr, x0, x1, y_face, z0, z1, normal_sign=1.0, thick=0.42):
    """Build a horizontal coursed/fluted grey Fujian stone wall (ref_08/10/11)."""
    L = abs(x1 - x0)
    xm = 0.5 * (x0 + x1)
    fr.box(part, (xm, y_face - normal_sign * (thick * 0.5), 0.5 * (z0 + z1)), (L, thick, z1 - z0), 'canteen_stone')
    # Horizontal shadow reveal courses every 0.72m
    z = z0 + 0.70
    while z < z1 - 0.25:
        fr.box(part, (xm, y_face + normal_sign * 0.02, z), (L + 0.02, 0.04, 0.05), 'canteen_stone_dk')
        z += 0.72


def _hall_plant(part, fr, north):
    """0024: two round towers north, three south. Screens enclose open duct yards."""
    z = 11.65
    width, lo, hi = (36.0, 1.2, 68.8) if north else (38.6, -56.2, -0.2)
    mid = (lo+hi)/2
    for x in (0.19, width-0.1):
        fr.box(part, (x, mid, 12.42), (0.54, hi-lo+0.22, 0.10), 'ac_white')
    for y in (lo, hi):
        inset = 11.0 if not north and y == lo else 0.0
        fr.box(part, ((width+inset)/2, y, 12.43), (width+0.38-inset, 0.55, 0.12), 'ac_white')
    # Subtle waterproof deck seams, narrow raised condensation pipe lines and flashing.
    for x in ((7.5, 20.0, 29.4) if north else (6.0, 19.8, 28.6)):
        fr.box(part, (x, mid, z+0.018), (0.12, hi-lo-0.52, 0.05), 'canteen_stone')
    for j in range(1, 8):
        fr.box(part, (width/2, lo+(hi-lo)*j/8, z+0.014),
               (width-0.80, 0.062, 0.038), 'canteen_stone')
    for x in (1.1, width-1.05):
        fr.box(part, (x, mid, z+0.08), (0.20, hi-lo-1.8, 0.20), 'canteen_stone')
    # North yard is near the north colonnade. South yard spans across the end.
    x, y, w, d = (14.25, 59.2, 11.25, 12.4) if north else (15.5, -50.45, 16.8, 6.25)
    screen = 'canteen_stone' if north else 'canteen_white'
    fr.box(part, (x, y, z+0.12), (w, d, 0.24), 'canteen_stone_dk')
    for side in (-1, 1):
        fr.box(part, (x+side*(w/2-0.1), y, z+1.51), (0.22, d, 3.03), screen)
        fr.box(part, (x, y+side*(d/2-0.1), z+1.51), (w, 0.22, 3.03), screen)
        fr.box(part, (x+side*(w/2-0.1), y, z+3.05), (0.32, d, 0.11), 'grille_silver')
        fr.box(part, (x, y+side*(d/2-0.1), z+3.06), (w, 0.31, 0.12), 'grille_silver')
    if north:
        for iz in (12.2, 12.9, 13.6, 14.3):
            fr.box(part, (x, y+d/2, iz), (w, 0.08, 0.06), 'canteen_stone_dk')
        fr.box(part, (3.6, 39.3, z+1.55), (6.1, 4.4, 3.1), 'canteen_white')
        fr.box(part, (3.6, 39.3, z+3.13), (6.25, 4.62, 0.17), 'canteen_stone_dk')
        _condensers(part, fr, 2.4, 27.0, z, 3, 0, -1.45)
        _condensers(part, fr, 3.2, 36.0, z, 2, 0, -1.3)
        _condensers(part, fr, 2.0, 3.0, z, 3, 0, 1.4)
    else:
        # Tall return at the southeast end with a recessed, divided dark cap.
        fr.box(part, (30.30, -53.30, z+3.50), (4.65, 13.1, 7.06), 'canteen_white')
        fr.box(part, (30.30, -53.30, z+7.06), (4.45, 12.9, 0.16), 'canteen_stone_dk')
        for yy in (-55.4, -51.2):
            fr.box(part, (30.30, yy, z+7.18), (4.55, 0.14, 0.12), 'canteen_stone')
        _condensers(part, fr, 3.0, -45, z, 5, 0, 1.48)
        _condensers(part, fr, 4.4, -31, z, 4, 0, -1.48)
    # Raised branching rectangular ducts with collars, risers and broad discharge cowls.
    fr.box(part, (x, y+0.95, z+1.90), (w-1.35, 1.27, 1.10), 'grille_silver')
    for i in range(3):
        u = x+(i-1)*w*0.28
        v = y-0.96
        fr.box(part, (u, v, z+0.96), (2.17, 2.36, 1.54), 'core')
        fr.box(part, (u, y-0.16, z+2.08), (1.52, 3.28, 1.35), 'canteen_stone')
        fr.box(part, (u, v, z+3.16), (1.35, 1.48, 1.50), 'grille_silver')
        fr.box(part, (u, v, z+3.97), (1.54, 1.64, 0.28), 'core')
        fr.box(part, (u, v, z+4.22), (1.94, 2.04, 0.23), 'canteen_stone_dk')
    # Visible profiles only. Equipment types and pipe routing remain estimates.
    cx, cy = (11.5, 45.5) if north else (11.7, -31.0)
    count = 2 if north else 3
    for i in range(count):
        yy = cy-3.85*i
        for off in (-0.85, 0.85):
            fr.box(part, (cx+off, yy, z+0.42), (0.28, 2.15, 0.84), 'canteen_stone_dk')
        levels = [(0.80, 1.12), (1.0, 1.35), (1.24, 1.35), (1.28, 1.16),
                  (2.56, 1.16), (2.95, 0.82), (3.06, 0.82)]
        rings = [[fr.pt3(cx+r*math.cos(k*math.pi/10), yy+r*math.sin(k*math.pi/10), z+h)
                  for k in range(20)] for h, r in levels]
        part.loft(rings, 'ac_white')
        fr.rod(part, (cx, yy, z+3.05), (cx, yy, z+3.12), 1.35, 'core', sides=20)
        fr.rod(part, (cx, yy, z+3.10), (cx, yy, z+3.18), 0.36, 'grille_silver', sides=10)
        fr.rod(part, (cx-0.8, yy, z+1.12), (cx-2.30, yy, z+1.12), 0.18, 'grille_silver', sides=8)
    fr.rod(part, (cx-2.30, cy-3.85*(count-1), z+1.12),
           (cx-2.30, cy, z+1.12), 0.22, 'grille_silver', sides=8)


def build_phoenix_canteen(model):
    """Build rel_6140047 (凤凰学生餐厅 · 凤林/凤翔/凤华/凤竹餐厅 + 东侧商业/门诊长楼) with:
      1. West-North Dining Hall (north 11-pier white colonnade, east 2F arcade, west stone podium & ribbon glass)
      2. Central Courtyard (hole[0]) + West Rubble Retaining Wall, Curved Grand Steps & Elevated White Skybridge
      3. Iconic Circular Open-Air Sky-Oculus Plaza (8.6m oculus ring, dark-bronze balustrade, terracotta paving, bollards)
      4. West-South Dining Hall + Iconic Sloping Green-Roof Triangular Wedge Ramp (ref_11)
      5. East Curved Commercial & Campus Clinic Wing + Monumental 2F Open Portal Gateway + 3F 14-Bay Clerestory + 2 Skybridges
    """
    north_p = model.part('PHX4_Canteen_North')
    south_p = model.part('PHX4_Canteen_South')
    east_p = model.part('PHX4_Canteen_East')
    court_p = model.part('PHX4_Canteen_Courtyard')
    col_p = model.part('PHX4_Canteen_Colonnades')
    signs_p = model.part('PHX4_Canteen_Signs')

    # ------------------------------------------------------------------
    # ZONE 1: WEST-NORTH DINING HALL (凤华 / 凤林餐厅)
    # Exact OSM footprint: x in [356.7, 394.8], y in [46.0, 113.0], angled +2.8 deg CCW
    # ------------------------------------------------------------------
    fr_n = LocalFrame((358.43, 43.88), math.radians(1.59))
    # Local frame: +X East (width 36.4m), +Y North (length 68.5m)
    # 1a. Ground podium & 2F-3F recessed dining core (inset 3.8m from East alley for 2-story colonnade & 2.6m from North!)
    # Recessed dining hall volume (z=0..11.2m)
    fr_n.box(north_p, (16.5, 34.5, 5.60), (31.0, 62.5, 11.20), 'canteen_white')
    # North & West 1F horizontal fluted grey granite podium cladding (ref_06/10)
    _add_fluted_stone_wall(north_p, fr_n, 1.0, 32.0, 65.8, 0.0, 9.6, normal_sign=+1.0, thick=0.45)
    # West flank (facing campus road, x=0.0): lower grey stone podium (z=0..5.2m) + recessed dark glazing + white fascia ribbons!
    fr_n.box(north_p, (0.55, 34.5, 2.75), (1.10, 66.8, 5.50), 'canteen_stone')
    # West facade white cantilevered 2F & Roof fascia bands (ref_06)
    fr_n.box(north_p, (0.80, 34.5, 6.20), (2.40, 67.6, 1.35), 'canteen_white')
    fr_n.box(north_p, (0.80, 34.5, 10.65), (2.40, 67.6, 2.15), 'canteen_white')
    # West continuous recessed ribbon windows (2F & 3F)
    fr_n.box(north_p, (1.10, 34.5, 8.20), (0.20, 65.4, 2.70), 'glazing')
    for wy in range(4, 66, 3):
        fr_n.box(north_p, (0.98, float(wy), 8.20), (0.14, 0.12, 2.70), 'mullion_green')
    # 1b. Roof slab, parapet (z=12.1m) & central coursed-stone mechanical/exhaust monitor (z=14.4m, ref_10 & Esri z19!)
    fr_n.box(north_p, (18.0, 35.0, 11.45), (36.2, 68.2, 0.40), 'roof_deck')
    fr_n.box(north_p, (18.0, 68.8, 11.80), (36.4, 0.60, 1.15), 'canteen_white')
    fr_n.box(north_p, (18.0, 1.2, 11.80), (36.4, 0.60, 1.15), 'canteen_white')
    fr_n.box(north_p, (35.9, 35.0, 11.80), (0.60, 68.2, 1.15), 'canteen_white')
    fr_n.box(north_p, (0.1, 35.0, 11.80), (0.60, 68.2, 1.15), 'canteen_white')
    _hall_plant(col_p, fr_n, True)

    # Narrow white risers and service runners at the west parapet, visible in 0024.
    for y in (45.6, 50.1, 56.0, 62.2, 66.8):
        fr_n.box(col_p, (1.85, y, 12.56), (0.18, 0.18, 1.93), 'ac_white')
    for x in (7.4, 8.0):
        fr_n.box(col_p, (x, 53.4, 11.93), (0.18, 22.4, 0.20), 'grille_silver')
    for y in (45.4, 50.0, 54.6, 59.2, 63.8):
        fr_n.box(col_p, (7.7, y, 11.75), (1.16, 0.30, 0.20), 'canteen_stone')
    # West return: solid north gable, stair spine and openings below the roof fascia.
    fr_n.box(north_p, (-0.28, 54.3, 8.4), (0.44, 28.0, 6.6), 'canteen_white')
    fr_n.box(north_p, (-0.27, 39.3, 7.9), (0.48, 4.46, 7.55), 'canteen_white')
    for i in range(7):
        fr_n.box(col_p, (-0.53, 41.8+1.32*i, 8.10), (0.08, 0.72, 2.82), 'glazing')
    for y in (5.4, 13.9, 22.4, 30.9):
        fr_n.box(col_p, (-0.06, y, 1.91), (0.20, 5.68, 3.75), 'glazing')
        fr_n.box(col_p, (-0.85, y, 3.84), (2.12, 6.5, 0.22), 'canteen_white')
        for v in (-2.41, 2.41):
            fr_n.box(col_p, (-1.5, y+v, 1.9), (0.22, 0.22, 3.8), 'canteen_stone')

    # 1c. Monumental North Colonnade (11 tall white square piers, ref_10_canteen_north_colonnade_8k.png!)
    fr_n.box(col_p, (18.0, 67.4, 10.85), (36.4, 3.20, 1.75), 'canteen_white')
    for i in range(11):
        px = 0.6 + i * (35.0 / 10.0)
        fr_n.box(col_p, (px, 68.55, 5.10), (0.58, 0.58, 10.20), 'canteen_white')
        fr_n.box(col_p, (px, 68.55, 0.65), (0.64, 0.64, 1.30), 'canteen_stone_dk')
    # Narrow vertical slit windows in the North grey stone wall (ref_10!)
    for i in range(9):
        wx = 3.2 + i * 3.6
        fr_n.box(north_p, (wx, 65.88, 6.20), (0.72, 0.16, 3.40), 'glazing')
        fr_n.box(north_p, (wx, 65.90, 6.20), (0.82, 0.10, 3.50), 'mullion_green')

    # 1d. East Alley 2-Story Monumental White Colonnade (17 piers, ref_09_canteen_alley_colonnade_8k.png!)
    # Trim 2F corridor slab cleanly behind North corner pier (y=66.2) so it never pokes through North colonnade!
    fr_n.box(col_p, (34.2, 34.5, 0.22), (4.4, 67.8, 0.44), 'terracotta_pave')
    fr_n.box(col_p, (34.2, 33.6, 5.15), (4.4, 65.2, 0.42), 'canteen_white')
    fr_n.box(col_p, (34.2, 34.5, 10.85), (4.4, 67.8, 1.65), 'canteen_white')
    for i in range(17):
        py = 2.0 + i * (65.0 / 16.0)
        fr_n.box(col_p, (35.85, py, 5.15), (0.58, 0.62, 10.20), 'canteen_white')
        fr_n.box(col_p, (35.85, py, 0.78), (0.64, 0.68, 1.56), 'canteen_stone_dk')
    # 2F dark-bronze alley balustrade & recessed continuous dining hall glazing
    fr_n.box(col_p, (35.35, 34.5, 6.25), (0.08, 65.0, 0.08), 'bronze_rail')
    for bi in range(65):
        fr_n.box(col_p, (35.35, 2.2 + bi * 1.0, 5.82), (0.04, 0.04, 0.90), 'bronze_rail')
    # Recessed dining hall 1F & 2F glass facades along East arcade
    fr_n.box(north_p, (32.05, 34.5, 2.65), (0.14, 63.0, 4.30), 'glazing')
    fr_n.box(north_p, (32.05, 34.5, 7.65), (0.14, 63.0, 4.20), 'glazing')
    for wy in range(4, 66, 4):
        fr_n.box(north_p, (32.10, float(wy), 5.15), (0.18, 0.14, 9.60), 'mullion_green')
    # Verified blue 2F dining hall fascia signs inside East arcade ("凤林餐厅", "凤华餐厅")
    for sy, skey in ((18.0, 'zh_fenglin'), (48.0, 'zh_fenghua')):
        fr_n.box(signs_p, (35.42, sy, 5.65), (0.06, 4.80, 0.95), 'sign_blue')
        fr_n.glyph(signs_p, skey, (35.46, sy, 5.65), 0.56, 0.025, 'sign_white', facing='+x')

    # ------------------------------------------------------------------
    # ZONE 2: CENTRAL COURTYARD (hole[0]) + WEST ELEVATED STEPS & SKYBRIDGE
    #         + ICONIC CIRCULAR SKY-OCULUS PLAZA (ref_06 & ref_07!)
    # ------------------------------------------------------------------
    # World frame helper (origin = ORIGIN)
    fr_w = LocalFrame(ORIGIN[:2], 0.0)
    # 2a. West Hillside Rustic Split-Stone Retaining Wall & Sweeping Curved Grand Entrance Stairs (ref_06!)
    ret_pts = [(356.5, 50.0), (357.8, 38.0), (359.8, 26.0), (362.5, 16.0)]
    for i in range(len(ret_pts) - 1):
        p0, p1 = ret_pts[i], ret_pts[i + 1]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        mx, my = 0.5 * (p0[0] + p1[0]) - ORIGIN[0], 0.5 * (p0[1] + p1[1]) - ORIGIN[1]
        court_p.box((mx + 0.9, my, 1.30), (L + 0.6, 2.2, 2.60), 'rubble_stone', a=ang)
        court_p.box((mx + 0.9, my, 2.68), (L + 0.7, 2.62, 0.18), 'canteen_stone', a=ang)
        # Stepped masonry relief courses on west face of retaining wall
        for iz in (0.65, 1.35, 2.05):
            court_p.box((mx - 0.24, my, iz), (L + 0.4, 0.10, 0.08), 'canteen_stone_dk', a=ang)
    # Flanking granite cheek wall beside the NW diagonal stair (ref_06 far left!)
    court_p.box((354.6 - ORIGIN[0], 50.4 - ORIGIN[1], 0.85), (0.45, 5.2, 1.70), 'rubble_stone')
    court_p.box((354.6 - ORIGIN[0], 50.4 - ORIGIN[1], 1.75), (0.58, 5.3, 0.14), 'canteen_stone')

    # Sweeping SMOOTH 18-segment curved grand granite entrance stairs (ref_06_canteen_west_main_8k.png!)
    # Divided cleanly by a central square planted granite pedestal + north-west diagonal flank stairs!
    n_arc_s = 18
    for st in range(10):
        z_top = 2.55 - st * 0.25
        z_bot = max(0.0, z_top - 0.28)
        r_off = st * 0.48
        # Build smooth curved arc step as continuous quadrilateral prism segments
        for k in range(n_arc_s):
            t0 = k / n_arc_s
            t1 = (k + 1) / n_arc_s
            y0 = 20.5 + 26.5 * t0
            y1 = 20.5 + 26.5 * t1
            x0_in = 359.2 - 2.4 * math.sin(math.pi * t0) - r_off
            x1_in = 359.2 - 2.4 * math.sin(math.pi * t1) - r_off
            x0_out = x0_in - 0.52
            x1_out = x1_in - 0.52
            court_p.prism([
                (x0_out - ORIGIN[0], y0 - ORIGIN[1]),
                (x0_in - ORIGIN[0], y0 - ORIGIN[1]),
                (x1_in - ORIGIN[0], y1 - ORIGIN[1]),
                (x1_out - ORIGIN[0], y1 - ORIGIN[1]),
            ], 0.0, z_top, 'canteen_stone')
    # Central square planted granite pedestal dividing the curved grand steps (exact ref_06 foreground!)
    court_p.box((353.2 - ORIGIN[0], 33.8 - ORIGIN[1], 0.85), (2.4, 2.4, 1.70), 'canteen_stone')
    court_p.box((353.2 - ORIGIN[0], 33.8 - ORIGIN[1], 1.74), (2.1, 2.1, 0.10), 'lawn_green')
    # Diagonal north-west flank stair rising alongside retaining wall (left side of ref_06!)
    for st in range(10):
        sz = 2.55 - st * 0.24
        court_p.box((356.2 - ORIGIN[0], 48.2 + st * 0.45 - ORIGIN[1], 0.5 * sz), (2.8, 0.48, sz), 'canteen_stone')
    # Elevated West Courtyard Plaza deck (z = 2.55m) & exact OSM west curved link (v32..v35)
    court_p.prism([
        (358.43 - ORIGIN[0], 43.88 - ORIGIN[1]),
        (360.86 - ORIGIN[0], 44.01 - ORIGIN[1]),
        (362.08 - ORIGIN[0], 35.09 - ORIGIN[1]),
        (364.14 - ORIGIN[0], 27.12 - ORIGIN[1]),
        (367.33 - ORIGIN[0], 18.08 - ORIGIN[1]),
        (396.50 - ORIGIN[0], 29.50 - ORIGIN[1]),
        (393.50 - ORIGIN[0], 46.80 - ORIGIN[1]),
        (358.43 - ORIGIN[0], 46.50 - ORIGIN[1]),
    ], 0.0, 2.50, 'paving')
    # West edge curved parapet wall matching OSM v32..v35
    w_arc = [(360.86, 44.01), (362.08, 35.09), (364.14, 27.12), (367.33, 18.08)]
    for wi in range(len(w_arc) - 1):
        pa, pb = w_arc[wi], w_arc[wi + 1]
        court_p.wall((pa[0] - ORIGIN[0], pa[1] - ORIGIN[1]),
                     (pb[0] - ORIGIN[0], pb[1] - ORIGIN[1]), 0.0, 3.20, 0.55, 'rubble_stone')
    # Courtyard low granite planter wall & steps down toward the Oculus Plaza (ref_07!)
    court_p.box((386.0 - ORIGIN[0], 34.0 - ORIGIN[1], 2.95), (16.0, 12.5, 0.90), 'canteen_stone', a=math.radians(8))
    court_p.box((386.0 - ORIGIN[0], 34.0 - ORIGIN[1], 3.44), (15.2, 11.7, 0.12), 'lawn_green', a=math.radians(8))

    # 0024 / 0011: the exposed red promenade turns back along both halls to the oculus.
    # Match the level of the ring deck, leaving the central court open to the sky.
    def promenade(vertices, edge):
        local = [(x-ORIGIN[0], y-ORIGIN[1]) for x, y in vertices]
        col_p.prism(local, 4.70, 5.71, 'canteen_white')
        col_p.prism(local, 5.70, 5.79, 'terracotta_pave')
        for a, b in zip(edge, edge[1:]):
            pa = (a[0]-ORIGIN[0], a[1]-ORIGIN[1])
            pb = (b[0]-ORIGIN[0], b[1]-ORIGIN[1])
            col_p.wall(pa, pb, 5.67, 6.14, 0.22, 'canteen_white')
            col_p.wall(pa, pb, 6.55, 6.63, 0.09, 'bronze_rail')
            n = math.ceil(math.dist(pa, pb)/1.4)
            for k in range(n):
                col_p.box((pa[0]+(pb[0]-pa[0])*k/n, pa[1]+(pb[1]-pa[1])*k/n, 6.34),
                          (0.055, 0.055, 0.53), 'bronze_rail')
    outer = [(360.86, 44.94), (362.08, 35.09), (364.14, 27.12), (367.33, 18.08)]
    inner = [(x+4.5, y) for x, y in outer]
    for a, b, c, e in zip(outer, outer[1:], inner, inner[1:]):
        promenade([a,b,e,c], [a,b])
    promenade([inner[0], (392,44.94), (392,41.34), (365.82,41.34)], [(365.82,41.34),(392,41.34)])
    promenade([inner[-1], (398.5,28.9), (397.1,32.0), (370.53,21.68)], [(370.53,21.68),(392.0,30.02)])
    for k in (0.12, 0.22, 0.32, 0.69, 0.79, 0.89):
        j = int(k*3)
        u = k*3-j
        a, b = outer[j:j+2]
        for inset in (0.63, 3.83):
            col_p.box((a[0]+(b[0]-a[0])*u+inset-ORIGIN[0], a[1]+(b[1]-a[1])*u-ORIGIN[1], 3.57),
                      (0.42, 0.42, 2.34), 'canteen_white')

    # 2c. ICONIC CIRCULAR OPEN-AIR SKY-OCULUS PLAZA (ref_07_canteen_oculus_plaza_8k.png!)
    oc_x, oc_y = 400.8 - ORIGIN[0], 36.4 - ORIGIN[1]
    court_p.box((oc_x, oc_y, 0.14), (21.0, 26.0, 0.28), 'terracotta_pave', a=math.radians(-16))
    # True 3D watertight circular ring slab (square outer deck seamlessly linking colonnades, 8.6m circular skylight!)
    n_oc = 64
    r_in = 4.30
    half_sq = 9.80
    z_oc0, z_oc1 = 4.70, 5.75
    for i in range(n_oc):
        a0 = 2.0 * math.pi * i / n_oc
        a1 = 2.0 * math.pi * (i + 1) / n_oc
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        ro0 = half_sq / max(abs(c0), abs(s0))
        ro1 = half_sq / max(abs(c1), abs(s1))
        ring_xy = [
            (oc_x + r_in * c0, oc_y + r_in * s0),
            (oc_x + ro0 * c0, oc_y + ro0 * s0),
            (oc_x + ro1 * c1, oc_y + ro1 * s1),
            (oc_x + r_in * c1, oc_y + r_in * s1),
        ]
        col_p.prism(ring_xy, z_oc0, z_oc1, 'canteen_white')
        col_p.prism(ring_xy, z_oc1-0.01, z_oc1+0.055, 'paving')
        for ri, ro, low, high, mat in ((4.30,4.62,0.05,0.18,'canteen_white'),
                                        (4.62,5.04,0.05,0.09,'terracotta_pave'),
                                        (4.36,4.53,0.18,0.25,'bronze_rail')):
            rim = [(oc_x+ri*c0, oc_y+ri*s0), (oc_x+ro*c0, oc_y+ro*s0),
                   (oc_x+ro*c1, oc_y+ro*s1), (oc_x+ri*c1, oc_y+ri*s1)]
            col_p.prism(rim, z_oc1+low, z_oc1+high, mat)
        for a in (a0, (a0+a1)/2):
            col_p.box((oc_x+4.44*math.cos(a), oc_y+4.44*math.sin(a), z_oc1+0.635),
                      (0.045, 0.045, 0.82), 'bronze_rail')
        # Deep circular inner ring drop-beam & coffered radial ceiling ribs under canopy (exact ref_07!)
        ring_drop = [
            (oc_x + r_in * c0, oc_y + r_in * s0),
            (oc_x + (r_in + 0.55) * c0, oc_y + (r_in + 0.55) * s0),
            (oc_x + (r_in + 0.55) * c1, oc_y + (r_in + 0.55) * s1),
            (oc_x + r_in * c1, oc_y + r_in * s1),
        ]
        col_p.prism(ring_drop, z_oc0 - 0.42, z_oc0 + 0.02, 'canteen_white')
        # Dark-bronze vertical bar balustrade ringing the upper edge of the circular oculus (ref_07!)
        rm = r_in + 0.14
        col_p.rod((oc_x + rm * c0, oc_y + rm * s0, z_oc1 + 1.05),
                  (oc_x + rm * c1, oc_y + rm * s1, z_oc1 + 1.05), 0.07, 'bronze_rail', sides=4, depth=0.07)
    # Orthogonal coffered ceiling beams cleanly clearing the circular drop ring (off = +-5.05, +-7.75) + perimeter fascia!
    for off in (-7.75, -5.05, 5.05, 7.75):
        col_p.box((oc_x + off, oc_y, z_oc0 - 0.22), (0.42, 19.6, 0.46), 'canteen_white')
        col_p.box((oc_x, oc_y + off, z_oc0 - 0.22), (19.6, 0.42, 0.46), 'canteen_white')
    # Clean perimeter border beam framing all 4 edges of the oculus canopy
    for off in (-9.65, 9.65):
        col_p.box((oc_x + off, oc_y, z_oc0 - 0.18), (0.48, 19.8, 1.38), 'canteen_white')
        col_p.box((oc_x, oc_y + off, z_oc0 - 0.18), (19.8, 0.48, 1.38), 'canteen_white')
    # 6 cylindrical white support columns around the circular oculus (ref_07)
    for ang_d in (25, 85, 145, 205, 265, 325):
        ar = math.radians(ang_d)
        cx, cy = oc_x + 6.6 * math.cos(ar), oc_y + 6.6 * math.sin(ar)
        col_p.rod((cx, cy, 0.20), (cx, cy, z_oc0 + 0.05), 0.54, 'canteen_white', sides=14)
        col_p.rod((cx, cy, 0.20), (cx, cy, 1.35), 0.58, 'canteen_stone_dk', sides=14)
    # Row of signature SMOOTH SPHERICAL white granite bollards on circular pedestals (exact ref_07!)
    def _add_sphere_bollard(part, bx, by, r=0.29):
        part.rod((bx, by, 0.18), (bx, by, 0.34), r * 1.85, 'canteen_stone', sides=14)
        zc = 0.34 + r * 0.90
        n_az = 14
        lat_angles = [-0.45 * math.pi, -0.30 * math.pi, -0.15 * math.pi, 0.0,
                      0.15 * math.pi, 0.30 * math.pi, 0.45 * math.pi]
        secs = []
        for la in lat_angles:
            rr = r * math.cos(la)
            zz = zc + r * math.sin(la)
            secs.append([(bx + rr * math.cos(2 * math.pi * k / n_az),
                          by + rr * math.sin(2 * math.pi * k / n_az), zz) for k in range(n_az)])
        part.loft(secs, 'canteen_white', caps=True)

    for bi in range(9):
        bx = 407.2 - ORIGIN[0] + bi * 0.52
        by = 41.5 - ORIGIN[1] - bi * 1.45
        _add_sphere_bollard(court_p, bx, by, r=0.29)

    # ------------------------------------------------------------------
    # ZONE 3: WEST-SOUTH DINING HALL (凤竹 / 凤翔餐厅) + ICONIC SLOPED WEDGE RAMP (ref_11!)
    # Local frame: origin = (364.23, 16.79), +X = +21.3 deg ENE, +Y = +111.3 deg NNW
    # Local coords: lx in [0.0..38.8], ly in [-97.8..0.0]
    # ------------------------------------------------------------------
    fr_s = LocalFrame((364.23, 16.79), math.radians(21.3))
    # 3a. Main South Dining Hall body (lx in [0.6..38.4], ly in [-56.2..-0.4], z=0..11.6m)
    fr_s.box(south_p, (19.5, -28.2, 5.55), (37.8, 55.8, 11.10), 'canteen_white')
    # Exact curved SW terrace/corner podium following OSM v24..v30 (lx in [0.5..12.6], ly in [-70.5..-54.0])
    sw_curve_world = [
        (401.43, -44.34), (399.24, -42.28), (395.31, -41.80), (391.97, -40.82),
        (388.92, -38.79), (386.13, -36.49), (384.42, -33.71),
        (396.00, -29.00), (406.00, -40.00),
    ]
    south_p.prism([(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in sw_curve_world], 0.0, 5.40, 'canteen_stone')
    south_p.prism([(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in sw_curve_world], 5.40, 6.20, 'canteen_white')
    # East step transition block matching OSM v19..v21 (clean sculptural pure-white shear wall flush with ramp east edge, ref_11!)
    fr_s.box(south_p, (32.65, -58.5, 5.75), (3.85, 4.60, 11.50), 'canteen_white')
    # Horizontal fluted cool-grey stone cladding on East flank cleanly CARVED around the two ribbon windows (ZERO z-fighting!)
    for iz in range(13):
        z_c = 0.55 + iz * 0.72
        if 3.40 <= z_c <= 4.75 or 7.60 <= z_c <= 9.25:
            # Left & right stone piers flanking recessed ribbon window bays (y in [-52..-48.5] & [-14..-10.5])
            fr_s.box(south_p, (38.52, -50.2, z_c), (0.28, 3.6, 0.64), 'canteen_stone')
            fr_s.box(south_p, (38.52, -12.2, z_c), (0.28, 3.6, 0.64), 'canteen_stone')
        else:
            fr_s.box(south_p, (38.52, -31.5, z_c), (0.28, 42.0, 0.64), 'canteen_stone')
    # White cantilevered top parapet fascia & vertical white sculptural framing fin at SE corner (ref_11!)
    # Recess the formerly buried deck between continuous white perimeter upstands.
    fr_s.box(south_p, (19.5, -28.2, 11.10), (38.6, 56.6, 0.65), 'canteen_white')
    fr_s.box(south_p, (19.5, -28.2, 11.52), (38.0, 56.0, 0.26), 'roof_deck')
    for sx in (0.42, 38.55):
        fr_s.box(south_p, (sx, -28.2, 11.88), (0.50, 56.6, 0.99), 'canteen_white')
    for sy in (-56.25, -0.15):
        inset = 11.0 if sy < -50 else 0.0
        fr_s.box(south_p, (19.5+inset/2, sy, 11.88), (38.6-inset, 0.50, 0.99), 'canteen_white')
    fr_s.box(south_p, (37.8, -54.0, 6.00), (2.20, 4.4, 12.00), 'canteen_white')
    # Recessed dark vertical slot shadow seam between sculptural white corner fin and step shear wall (exact ref_11!)
    fr_s.box(south_p, (35.55, -56.1, 5.80), (0.55, 0.60, 11.20), 'glazing')
    fr_s.box(south_p, (35.55, -56.1, 5.80), (0.68, 0.14, 11.35), 'mullion_green')
    # West flank (facing main campus road): grey stone 1F podium + white horizontal ribbons + recessed glazing
    fr_s.box(south_p, (0.5, -28.2, 2.65), (1.1, 55.2, 5.30), 'canteen_stone')
    fr_s.box(south_p, (0.4, -28.2, 6.10), (1.6, 56.0, 1.30), 'canteen_white')
    fr_s.box(south_p, (0.6, -28.2, 8.20), (0.20, 54.0, 2.75), 'glazing')
    for wy in range(-52, -2, 3):
        fr_s.box(south_p, (0.48, float(wy), 8.20), (0.14, 0.12, 2.75), 'mullion_green')
    # East flank cleanly recessed horizontal strip windows (zero overlap with stone courses!) + projecting planter curb
    fr_s.box(south_p, (38.35, -31.2, 8.42), (0.16, 34.4, 1.62), 'glazing')
    fr_s.box(south_p, (38.35, -31.2, 4.08), (0.16, 34.4, 1.32), 'glazing')
    for wy in range(-47, -14, 3):
        fr_s.box(south_p, (38.48, float(wy), 8.42), (0.16, 0.10, 1.64), 'mullion_green')
        fr_s.box(south_p, (38.48, float(wy), 4.08), (0.16, 0.10, 1.34), 'mullion_green')
    # Low stone planter curb running along the South Wedge & East walkway (visible 14_canteen_east_s foreground!)
    fr_s.box(south_p, (39.65, -33.0, 0.34), (1.85, 44.0, 0.68), 'canteen_stone')
    fr_s.box(south_p, (39.65, -33.0, 0.72), (1.55, 43.5, 0.08), 'lawn_green')
    # North courtyard-facing colonnade of South Dining Hall + blue dining hall signs ("凤竹餐厅", "凤翔餐厅")
    for cx in (10.0, 14.5, 19.0, 23.5, 28.0, 32.5, 37.0):
        fr_s.box(col_p, (cx, -0.5, 5.20), (0.58, 0.58, 10.40), 'canteen_white')
        fr_s.box(col_p, (cx, -0.5, 0.72), (0.64, 0.64, 1.44), 'canteen_stone_dk')
    fr_s.box(signs_p, (18.5, -0.25, 5.65), (4.80, 0.06, 0.95), 'sign_blue')
    fr_s.glyph(signs_p, 'zh_fengzhu', (18.5, -0.20, 5.65), 0.56, 0.025, 'sign_white', facing='+y')
    fr_s.box(signs_p, (30.5, -0.25, 5.65), (4.80, 0.06, 0.95), 'sign_blue')
    fr_s.glyph(signs_p, 'zh_fengxiang', (30.5, -0.20, 5.65), 0.56, 0.025, 'sign_white', facing='+y')
    # Rooftop HVAC/exhaust unit cluster at south end of South Hall (visible in Esri z19!)
    _hall_plant(col_p, fr_s, False)

    # Curved southwest roof return and glazed corner above the existing rounded podium.
    for i in range(12):
        def corner(j, r):
            a = math.pi*j/24
            return (11.0-r*math.cos(a), -55.9-r*math.sin(a))
        poly = [corner(i,10.8),corner(i+1,10.8),corner(i+1,1.0),corner(i,1.0)]
        fr_s.prism(col_p, poly, 10.78, 11.65, 'canteen_white')
        fr_s.prism(col_p, poly, 11.64, 11.67, 'roof_deck')
        rim = [corner(i,10.8),corner(i+1,10.8),corner(i+1,10.4),corner(i,10.4)]
        fr_s.prism(col_p, rim, 11.62, 12.44, 'canteen_white')
        fr_s.prism(col_p, [corner(i,9.8),corner(i+1,9.8),corner(i+1,1.02),corner(i,1.02)],
                   5.55, 10.86, 'glazing')
        if i % 2 == 0:
            fr_s.box(col_p, (*corner(i,9.84), 8.36), (0.25,0.25,5.1), 'canteen_white')
    fr_s.box(col_p, (10.5,-56.40,8.62), (1.05,1.04,6.08), 'canteen_white')
    fr_s.box(col_p, (11.13,-61.26,8.22), (0.88,10.82,5.24), 'canteen_white')
    fr_s.box(col_p, (11.13,-61.26,11.59), (0.87,10.83,1.7), 'canteen_white')
    # 3b. V8.0 1:1 GIS/VR REBUILD — PHOENIX CANTEEN SOUTH GRAND SLOPE STAIRCASE, TWIN GREEN EMBANKMENTS,
    #     ICONIC SLENDER WHITE VERTICAL TOWER & SPHERICAL-BOLLARD FORECOURT PLAZA (V35.png & T06_SE.png!)
    # Local frame fr_s: origin=(364.23, 16.79), yaw=+21.3 deg; ramp spans lx in [12.2..30.8], ly in [-96.4..-56.2]
    ly_bot, ly_top = -96.4, -56.2
    z_plaza = 0.16
    z_2f = 5.92

    def _slope_z(ly):
        t = max(0.0, min(1.0, (ly - ly_bot) / (ly_top - ly_bot)))
        return z_plaza + (z_2f - z_plaza) * t

    # (1) TWIN SLOPED GREEN LANDSCAPED EMBANKMENTS (Left: lx=12.2..18.6, Right: lx=24.4..30.8)
    # Each embankment has a 100% grounded concrete retaining base, bright sloped green turf carpet,
    # darker clipped shrub border along its outer flank, and crisp sloped white/stone cheek walls + handrails!
    for gx0, gx1, outer_x, inner_x in ((12.20, 18.60, 12.20, 18.60), (24.40, 30.80, 30.80, 24.40)):
        # Solid grounded concrete wedge base beneath sloped greenery (z=0.00 up to slope top - 0.18m)
        base_bot = [
            fr_s.pt3(gx0, ly_bot, 0.00), fr_s.pt3(gx1, ly_bot, 0.00),
            fr_s.pt3(gx1, ly_bot, z_plaza + 0.14), fr_s.pt3(gx0, ly_bot, z_plaza + 0.14),
        ]
        base_top = [
            fr_s.pt3(gx0, ly_top, 0.00), fr_s.pt3(gx1, ly_top, 0.00),
            fr_s.pt3(gx1, ly_top, z_2f - 0.12), fr_s.pt3(gx0, ly_top, z_2f - 0.12),
        ]
        south_p.loft([base_bot, base_top], 'canteen_stone', caps=True)
        # Bright manicured sloped green turf/shrub bed sitting atop concrete base (V35.png!)
        in_x0 = gx0 + 0.44
        in_x1 = gx1 - 0.44
        gr_bot = [
            fr_s.pt3(in_x0, ly_bot + 0.35, z_plaza + 0.08), fr_s.pt3(in_x1, ly_bot + 0.35, z_plaza + 0.08),
            fr_s.pt3(in_x1, ly_bot + 0.35, z_plaza + 0.42), fr_s.pt3(in_x0, ly_bot + 0.35, z_plaza + 0.42),
        ]
        gr_top = [
            fr_s.pt3(in_x0, ly_top - 0.35, z_2f - 0.22), fr_s.pt3(in_x1, ly_top - 0.35, z_2f - 0.22),
            fr_s.pt3(in_x1, ly_top - 0.35, z_2f + 0.16), fr_s.pt3(in_x0, ly_top - 0.35, z_2f + 0.16),
        ]
        south_p.loft([gr_bot, gr_top], 'lawn_green', caps=True)
        # Darker lush boxwood shrub edge strip along outer half of each slope (matches V35.png two-tone green!)
        hx0 = in_x0 if outer_x < inner_x else (in_x1 - 1.55)
        hx1 = (in_x0 + 1.55) if outer_x < inner_x else in_x1
        hb_bot = [
            fr_s.pt3(hx0, ly_bot + 0.45, z_plaza + 0.38), fr_s.pt3(hx1, ly_bot + 0.45, z_plaza + 0.38),
            fr_s.pt3(hx1, ly_bot + 0.45, z_plaza + 0.68), fr_s.pt3(hx0, ly_bot + 0.45, z_plaza + 0.68),
        ]
        hb_top = [
            fr_s.pt3(hx0, ly_top - 0.45, z_2f + 0.12), fr_s.pt3(hx1, ly_top - 0.45, z_2f + 0.12),
            fr_s.pt3(hx1, ly_top - 0.45, z_2f + 0.46), fr_s.pt3(hx0, ly_top - 0.45, z_2f + 0.46),
        ]
        south_p.loft([hb_bot, hb_top], 'hall_hedge', caps=True)
        # Sloped architectural concrete retaining cheek walls along BOTH outer & inner sides of each green slope
        for cx0, cx1, cmat in ((gx0, gx0 + 0.44, 'canteen_white'), (gx1 - 0.44, gx1, 'canteen_stone')):
            cw_bot = [
                fr_s.pt3(cx0, ly_bot, 0.00), fr_s.pt3(cx1, ly_bot, 0.00),
                fr_s.pt3(cx1, ly_bot, z_plaza + 0.48), fr_s.pt3(cx0, ly_bot, z_plaza + 0.48),
            ]
            cw_top = [
                fr_s.pt3(cx0, ly_top, 0.00), fr_s.pt3(cx1, ly_top, 0.00),
                fr_s.pt3(cx1, ly_top, z_2f + 0.34), fr_s.pt3(cx0, ly_top, z_2f + 0.34),
            ]
            south_p.loft([cw_bot, cw_top], cmat, caps=True)
        # Outer sloped dark-bronze parapet guardrail + vertical posts (V35.png!)
        rx_out = gx0 + 0.22 if outer_x < inner_x else gx1 - 0.22
        fr_s.rod(south_p, (rx_out, ly_bot + 0.2, z_plaza + 1.28), (rx_out, ly_top - 0.2, z_2f + 1.18), 0.075, 'bronze_rail', sides=6)
        fr_s.rod(south_p, (rx_out, ly_bot + 0.2, z_plaza + 0.88), (rx_out, ly_top - 0.2, z_2f + 0.78), 0.042, 'bronze_rail', sides=4)
        for pk in range(16):
            ly_p = ly_bot + 0.4 + (ly_top - ly_bot - 0.8) * pk / 15.0
            zp = _slope_z(ly_p)
            fr_s.box(south_p, (rx_out, ly_p, zp + 0.72), (0.055, 0.055, 0.92), 'bronze_rail')

    # (2) CENTRAL BROAD GRANITE GRAND STAIRCASE (lx=18.60..24.40, width=5.80m, 3 flights x 11 steps = 33 steps!)
    # Grounded monolithic granite steps climbing cleanly from forecourt plaza (z=0.16) to 2F entrance terrace (z=5.92)!
    st_x0, st_x1 = 18.60, 24.40
    st_xm = 0.5 * (st_x0 + st_x1)
    st_w = st_x1 - st_x0
    n_flights = 3
    steps_per_flight = 11
    total_steps = n_flights * steps_per_flight  # 33 steps
    riser_s = (z_2f - z_plaza) / total_steps    # 0.1745m
    tread_s = 0.84                              # generous monumental tread (9.24m per flight)
    land_len = 5.90                             # two wide mid-landings (3*9.24 + 2*5.90 = 39.52m across 40.2m!)
    ly_cur = ly_bot
    z_cur = z_plaza
    for fl_i in range(n_flights):
        for si in range(steps_per_flight):
            z_step_top = z_cur + (si + 1) * riser_s
            ly_step_mid = ly_cur + (si + 0.5) * tread_s
            # Grounded solid granite step block down to z=0.00 (ZERO floating geometry!)
            fr_s.box(south_p, (st_xm, ly_step_mid, 0.5 * z_step_top), (st_w, tread_s + 0.02, z_step_top), 'canteen_stone')
            # Crisp dark-granite anti-slip nosing band at front edge of tread
            fr_s.box(south_p, (st_xm, ly_cur + si * tread_s + 0.06, z_step_top + 0.005), (st_w - 0.08, 0.08, 0.012), 'canteen_stone_dk')
        ly_cur += steps_per_flight * tread_s
        z_cur += steps_per_flight * riser_s
        if fl_i < n_flights - 1:
            # Flat granite intermediate landing deck (grounded solid down to z=0.00!)
            fr_s.box(south_p, (st_xm, ly_cur + 0.5 * land_len, 0.5 * z_cur), (st_w, land_len + 0.04, z_cur), 'canteen_stone')
            ly_cur += land_len
    # Top 2F Granite Entrance Terrace Deck connecting stairs cleanly to 2F 学生餐厅 doorway (ly=-56.8..-55.6, z=5.92m)
    fr_s.box(south_p, (21.50, -56.40, 0.5 * z_2f), (19.0, 2.40, z_2f), 'canteen_stone')
    # Sleek Stainless Steel Stair Handrails (left cheek, center divider & right cheek!)
    for hr_x in (st_x0 + 0.16, st_xm, st_x1 - 0.16):
        fr_s.rod(col_p, (hr_x, ly_bot + 0.15, z_plaza + 1.02), (hr_x, ly_top - 0.40, z_2f + 1.02), 0.060, 'grille_silver', sides=8)
        fr_s.rod(col_p, (hr_x, ly_bot + 0.15, z_plaza + 0.56), (hr_x, ly_top - 0.40, z_2f + 0.56), 0.032, 'grille_silver', sides=6)
        for pk in range(14):
            ly_p = ly_bot + 0.35 + (ly_top - 0.55 - (ly_bot + 0.35)) * pk / 13.0
            zp = _slope_z(ly_p)
            fr_s.rod(col_p, (hr_x, ly_p, zp - 0.05), (hr_x, ly_p, zp + 1.02), 0.044, 'grille_silver', sides=6)

    # (3) 2F 「学生餐厅 / 2楼凤林餐厅」 RED-HEADER ENTRANCE PORTAL AT TOP OF SLOPE (V35.png top-center!)
    # Recessed glazed 2F entrance doors + mullions + iconic bright crimson-red entrance fascia signboard!
    fr_s.box(south_p, (21.50, -56.32, 7.15), (14.6, 0.18, 2.46), 'glazing')
    for gx_m in (14.2, 16.6, 19.0, 21.5, 24.0, 26.4, 28.8):
        fr_s.box(south_p, (gx_m, -56.36, 7.15), (0.14, 0.24, 2.52), 'mullion_green')
    # Signature crimson-red entrance header fascia (V35.png!) + subtle white architectural sign frame
    fr_s.box(signs_p, (21.50, -56.48, 9.05), (15.4, 0.24, 1.24), 'hall_sign_red')
    fr_s.box(signs_p, (21.50, -56.56, 9.68), (15.6, 0.16, 0.09), 'canteen_white')
    fr_s.box(signs_p, (21.50, -56.56, 8.42), (15.6, 0.16, 0.09), 'canteen_white')
    # Top 2F terrace bronze safety guardrails flanking the central stair exit
    for gx_r0, gx_r1 in ((12.6, 18.4), (24.6, 30.4)):
        fr_s.box(col_p, (0.5 * (gx_r0 + gx_r1), -57.30, z_2f + 1.02), (gx_r1 - gx_r0, 0.07, 0.07), 'bronze_rail')
        for k_r in range(5):
            xr = gx_r0 + (gx_r1 - gx_r0) * k_r / 4.0
            fr_s.box(col_p, (xr, -57.30, z_2f + 0.52), (0.05, 0.05, 1.02), 'bronze_rail')

    # (4) RIGHT-SIDE ICONIC TALL SLENDER PURE-WHITE MODERNIST VERTICAL STAIR/ELEVATOR TOWER (V35.png right!)
    # Soars to z=18.20m cleanly above the 11.6m canteen roof with 1F ground pedestrian underpass & vertical windows!
    tw_x0, tw_x1 = 30.80, 35.60
    tw_xm = 0.5 * (tw_x0 + tw_x1)
    tw_y0, tw_y1 = -65.00, -55.40
    tw_ym = 0.5 * (tw_y0 + tw_y1)
    # 1F grounded outer piers flanking open 1F ground pedestrian underpass (z=0.00..4.25m, V35.png dark tunnel!)
    fr_s.box(south_p, (tw_x0 + 0.55, tw_ym, 2.15), (1.10, tw_y1 - tw_y0, 4.30), 'canteen_white')
    fr_s.box(south_p, (tw_x1 - 0.55, tw_ym, 2.15), (1.10, tw_y1 - tw_y0, 4.30), 'canteen_white')
    fr_s.box(south_p, (tw_xm, tw_y1 - 0.65, 2.15), (tw_x1 - tw_x0, 1.30, 4.30), 'canteen_stone_dk')
    # Upper tall slender pure-white tower shaft (z=4.25..18.20m) + recessed dark roof cap & white parapet!
    fr_s.box(south_p, (tw_xm, tw_ym, 11.22), (tw_x1 - tw_x0, tw_y1 - tw_y0, 13.95), 'canteen_white')
    fr_s.box(south_p, (tw_xm, tw_ym, 18.22), (tw_x1 - tw_x0 + 0.24, tw_y1 - tw_y0 + 0.24, 0.26), 'canteen_white')
    fr_s.box(south_p, (tw_xm, tw_ym, 18.30), (tw_x1 - tw_x0 - 0.45, tw_y1 - tw_y0 - 0.45, 0.16), 'canteen_stone_dk')
    # 3 stacked vertical recessed daylight windows on the front south facade of the white tower (V35.png!)
    for wz_t in (6.80, 9.60, 12.40):
        fr_s.box(south_p, (tw_xm, tw_y0 - 0.04, wz_t), (2.20, 0.14, 2.05), 'glazing')
        fr_s.box(south_p, (tw_xm, tw_y0 - 0.06, wz_t), (0.10, 0.18, 2.08), 'mullion_green')
        for dz_m in (-1.04, 0.0, 1.04):
            fr_s.box(south_p, (tw_xm, tw_y0 - 0.06, wz_t + dz_m), (2.28, 0.18, 0.09), 'mullion_green')
    # Narrow vertical stair slot window on the east side wall of the white tower
    fr_s.box(south_p, (tw_x1 + 0.04, tw_ym - 1.2, 9.40), (0.14, 1.15, 7.20), 'glazing')
    fr_s.box(south_p, (tw_x1 + 0.06, tw_ym - 1.2, 9.40), (0.18, 1.24, 0.10), 'mullion_green')
    # Pure-white east connecting shear wall + ground-level crimson-pink 「凤竹餐厅」 signboard (V35.png right!)
    fr_s.box(south_p, (37.20, -58.80, 6.20), (3.20, 9.20, 12.40), 'canteen_white')
    fr_s.box(signs_p, (37.15, -63.48, 2.35), (2.25, 0.12, 1.85), 'hall_sign_red')
    fr_s.box(signs_p, (37.15, -63.54, 3.28), (2.32, 0.08, 0.09), 'sign_white')

    # (5) GROUND-LEVEL GRANITE ARRIVAL FORECOURT PLAZA + 7 WHITE SPHERICAL BOLLARDS + LEFT LOW STONE PLANTER (V35.png!)
    # Broad paved granite forecourt strictly grounded on y=0 with 2 crisp threshold steps down to road grade!
    fore_poly = list(reversed([
        (10.8, -96.0), (33.6, -96.0), (33.6, -98.4),
        (29.8, -101.4), (23.2, -103.6), (11.5, -103.6), (10.8, -101.4),
    ]))
    fr_s.prism(court_p, fore_poly, 0.00, z_plaza, 'paving')
    # Subtle outer threshold step rim dropping cleanly from z=0.16 to z=0.00 (zero floating gap!)
    fore_step_outer = list(reversed([
        (10.3, -95.8), (34.1, -95.8), (34.1, -98.8),
        (30.2, -102.0), (23.5, -104.2), (11.0, -104.2), (10.3, -101.8),
    ]))
    fr_s.prism(court_p, fore_step_outer, 0.00, 0.08, 'canteen_stone')
    # 7 Signature Smooth White Spherical Granite Bollards curving cleanly along the SE road edge of forecourt (V35.png!)
    bollard_arc_local = [
        (19.6, -103.0), (22.3, -102.8), (24.9, -102.2),
        (27.3, -101.3), (29.5, -100.1), (31.4, -98.7), (32.9, -97.1),
    ]
    for blx, bly in bollard_arc_local:
        bx_w, by_w = fr_s.pt2(blx, bly)
        _add_sphere_bollard(court_p, bx_w, by_w, r=0.28)
    # Left Low Granite Retaining Planter Wall & Trimmed Hedge Bed flanking the forecourt (V35.png far-left!)
    fr_s.box(court_p, (7.40, -100.20, 0.42), (6.40, 5.80, 0.84), 'canteen_stone')
    fr_s.box(court_p, (7.40, -100.20, 0.88), (6.60, 6.00, 0.09), 'canteen_white')
    fr_s.box(court_p, (7.40, -100.20, 1.18), (5.80, 5.20, 0.56), 'hall_hedge')
    # Compact low shrub bed tucked in front of right slope flank beside bollards (V35.png right foreground!)
    fr_s.box(court_p, (31.60, -90.50, 0.34), (2.40, 7.60, 0.68), 'canteen_stone')
    fr_s.box(court_p, (31.60, -90.50, 0.84), (2.05, 7.20, 0.48), 'hall_hedge')

    # ------------------------------------------------------------------
    # ZONE 4: EAST CURVED COMMERCIAL & CAMPUS CLINIC WING (x=401..433, y=11.5..123.0)
    # Follows exact OSM curved edge pairs CANTEEN_EAST_W / CANTEEN_EAST_E!
    # Includes Monumental 2F Open Portal Gateway opposite Dorm 2# (ref_08!) + 3F 14-Bay Clerestory + 2 Skybridges!
    # ------------------------------------------------------------------
    n_seg = len(CANTEEN_EAST_W) - 1
    for i in range(n_seg):
        w0, w1 = CANTEEN_EAST_W[i], CANTEEN_EAST_W[i + 1]
        e0, e1 = CANTEEN_EAST_E[i], CANTEEN_EAST_E[i + 1]
        # Segment midpoint & local frame along segment
        dx_w, dy_w = w1[0] - w0[0], w1[1] - w0[1]
        L_seg = math.hypot(dx_w, dy_w)
        # Segment 4 (i==4, y=47.6..40.3) and 5 (i==5, y=40.3..33.1) form the MONUMENTAL 2-STORY OPEN PORTAL GATEWAY (ref_08!)
        is_portal = (i in (4, 5))

        poly_full = [(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in (w0, e0, e1, w1)]
        # Inset west colonnade arcade by 2.8m along local East vector
        def lerp2(a, b, t):
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

        wc0, wc1 = lerp2(w0, e0, 0.22), lerp2(w1, e1, 0.22)
        ec0, ec1 = lerp2(w0, e0, 0.92), lerp2(w1, e1, 0.92)
        poly_core = [(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in (wc0, ec0, ec1, wc1)]
        poly_arc = [(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in (w0, wc0, wc1, w1)]

        # Roof fascia & waterproof terrace spanning ALL segments continuously (z = 11.4..12.6m)
        east_p.prism(poly_full, 11.35, 12.60, 'canteen_white')
        # Clipped terrace, continuous curving coping, edge conduit and roof vents.
        def rel(point):
            return (point[0]-ORIGIN[0], point[1]-ORIGIN[1])
        deck = [lerp2(w0,e0,0.015), lerp2(w0,e0,0.985), lerp2(w1,e1,0.985), lerp2(w1,e1,0.015)]
        east_p.prism([rel(p) for p in deck], 12.55, 12.68, 'roof_deck')
        for t in (0.014, 0.986):
            pa, pb = rel(lerp2(w0,e0,t)), rel(lerp2(w1,e1,t))
            col_p.wall(pa, pb, 12.54, 13.24, 0.34, 'canteen_white')
            col_p.wall(pa, pb, 13.23, 13.33, 0.42, 'ac_white')
        if i in (0, n_seg-1):
            pa,pb = (w0,e0) if i == 0 else (w1,e1)
            col_p.wall(rel(pa), rel(pb), 12.50, 13.28, 0.34, 'canteen_white')
        for t in (0.14,0.84):
            col_p.wall(rel(lerp2(w0,e0,t)), rel(lerp2(w1,e1,t)), 12.66, 12.81, 0.14, 'canteen_stone')
        col_p.wall(rel(w0), rel(e0), 12.67, 12.73, 0.14, 'canteen_stone')
        vents = {0:[0.45], 1:[0.07,0.20], 2:[0.35,0.89], 4:[0.32], 5:[0.21,0.92], 6:[0.32,0.87]}
        for t in vents.get(i, []):
            px,py = rel(lerp2(lerp2(w0,e0,0.89),lerp2(w1,e1,0.89),t))
            col_p.box((px,py,14.18), (0.72,0.85,3.12), 'canteen_white')
            col_p.box((px,py,15.80), (0.87,1.0,0.18), 'ac_white')
        if i == 1:
            for t in (0.09, 0.48):
                px,py = rel(lerp2(lerp2(w0,e0,0.5), lerp2(w1,e1,0.5), t))
                col_p.box((px,py,13.88), (3.8,5.2,2.44), 'canteen_white', a=0.051)
                col_p.box((px,py,15.16), (3.95,5.35,0.18), 'canteen_stone_dk', a=0.051)


        if is_portal:
            # MONUMENTAL 2-STORY OPEN PORTAL GATEWAY OPPOSITE DORM 2# (ref_08_canteen_east_portal_8k.png!)
            east_p.prism(poly_full, 0.0, 0.36, 'terracotta_pave')
            # 3 shallow granite threshold steps along East portal edge (exact ref_08 foreground!)
            ang_e = math.atan2(e1[1] - e0[1], e1[0] - e0[0])
            L_e = math.hypot(e1[0] - e0[0], e1[1] - e0[1])
            emx, emy = 0.5 * (e0[0] + e1[0]) - ORIGIN[0], 0.5 * (e0[1] + e1[1]) - ORIGIN[1]
            nx_e, ny_e = -math.sin(ang_e), math.cos(ang_e)
            for st in range(3):
                east_p.box((emx + nx_e * (0.28 + st * 0.34), emy + ny_e * (0.28 + st * 0.34), 0.18 - st * 0.055),
                           (L_e + 0.2, 0.36, 0.36 - st * 0.11), 'canteen_stone', a=ang_e)
            if i == 4:
                # Signature circular white planter curb beside NE portal pier (ref_08 bottom-right!)
                pp = lerp2(e0, e1, 0.14)
                ppx, ppy = pp[0] - ORIGIN[0] + nx_e * 0.75, pp[1] - ORIGIN[1] + ny_e * 0.75
                court_p.rod((ppx, ppy, 0.0), (ppx, ppy, 0.52), 1.55, 'canteen_stone', sides=14)
                court_p.rod((ppx, ppy, 0.50), (ppx, ppy, 0.58), 1.38, 'lawn_green', sides=14)
            # Full-width 2F Pedestrian crossing bridge inside the portal spanning right into the grey stone core (exact ref_08!)
            east_p.prism(poly_arc, 4.10, 4.55, 'canteen_white')
            br_mid = [lerp2(w0, e0, 0.20), lerp2(w0, e0, 0.78), lerp2(w1, e1, 0.78), lerp2(w1, e1, 0.20)]
            if i == 5:
                east_p.prism([(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in br_mid], 4.10, 4.55, 'canteen_white')
                ra0, ra1 = lerp2(w0, e0, 0.76), lerp2(w1, e1, 0.76)
                col_p.rod((ra0[0] - ORIGIN[0], ra0[1] - ORIGIN[1], 5.55),
                          (ra1[0] - ORIGIN[0], ra1[1] - ORIGIN[1], 5.55), 0.07, 'bronze_rail', sides=4, depth=0.07)
                for bk in range(10):
                    bp = lerp2(ra0, ra1, (bk + 0.5) / 10.0)
                    col_p.box((bp[0] - ORIGIN[0], bp[1] - ORIGIN[1], 5.05), (0.05, 0.05, 1.00), 'bronze_rail')
            elif i == 4:
                # South 35% of i==4 bridges cleanly between the open portal and the grey stone elevator core
                br_link = [
                    lerp2(lerp2(w0, e0, 0.20), lerp2(w1, e1, 0.20), 0.65),
                    lerp2(lerp2(w0, e0, 0.78), lerp2(w1, e1, 0.78), 0.65),
                    lerp2(w1, e1, 0.78), lerp2(w1, e1, 0.20),
                ]
                east_p.prism([(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in br_link], 4.10, 4.55, 'canteen_white')
            # Portal 2F coffered ceiling canopy beam (z = 7.80..9.15m) + visible ceiling coffer ribs (ref_08!)
            east_p.prism(poly_full, 7.85, 9.15, 'canteen_white')
            ang_e = math.atan2(e1[1] - e0[1], e1[0] - e0[0])
            for rk in (0.25, 0.50, 0.75):
                rp_w, rp_e = lerp2(w0, w1, rk), lerp2(e0, e1, rk)
                col_p.rod((rp_w[0] - ORIGIN[0], rp_w[1] - ORIGIN[1], 7.65),
                          (rp_e[0] - ORIGIN[0], rp_e[1] - ORIGIN[1], 7.65), 0.30, 'canteen_white', sides=4, depth=0.40)
            # 3F Recessed continuous clerestory window band (z = 9.15..11.35m) with 14 crisp square window bays (ref_08!)
            east_p.prism(poly_core, 9.15, 11.35, 'glazing')
            n_cl = 7
            for k in range(n_cl + 1):
                t = k / n_cl
                ep = lerp2(e0, e1, t)
                wp = lerp2(w0, w1, t)
                east_p.box((ep[0] - ORIGIN[0], ep[1] - ORIGIN[1], 10.25), (0.34, 0.55, 2.25), 'canteen_white', a=ang_e)
                east_p.box((wp[0] - ORIGIN[0], wp[1] - ORIGIN[1], 10.25), (0.34, 0.55, 2.25), 'canteen_white', a=ang_e)
            # Tall white cylindrical portal columns with signature black plinth collars (ref_08!)
            for t in (0.15, 0.85):
                cp = lerp2(e0, e1, t)
                cx, cy = cp[0] - ORIGIN[0], cp[1] - ORIGIN[1]
                col_p.rod((cx, cy, 0.25), (cx, cy, 7.90), 0.62, 'canteen_white', sides=12)
                col_p.rod((cx, cy, 0.25), (cx, cy, 1.55), 0.66, 'canteen_stone_dk', sides=12)
            # Coursed grey stone elevator/stair core block on North side of portal (i==4, exact ref_08 right side!)
            if i == 4:
                core_p = [
                    lerp2(w0, e0, 0.52), lerp2(w0, e0, 0.96),
                    lerp2(lerp2(w0, e0, 0.96), lerp2(w1, e1, 0.96), 0.65),
                    lerp2(lerp2(w0, e0, 0.52), lerp2(w1, e1, 0.52), 0.65),
                ]
                east_p.prism([(p[0] - ORIGIN[0], p[1] - ORIGIN[1]) for p in core_p], 0.25, 7.90, 'canteen_stone')
                # Horizontal coursing bands on east face of stone core (ref_08!)
                ce0, ce1 = core_p[1], core_p[2]
                c_ang = math.atan2(ce1[1] - ce0[1], ce1[0] - ce0[0])
                c_len = math.hypot(ce1[0] - ce0[0], ce1[1] - ce0[1])
                cmx, cmy = 0.5 * (ce0[0] + ce1[0]) - ORIGIN[0], 0.5 * (ce0[1] + ce1[1]) - ORIGIN[1]
                for iz in range(12):
                    east_p.box((cmx, cmy, 0.70 + iz * 0.60), (c_len + 0.04, 0.08, 0.05), 'canteen_stone_dk', a=c_ang)
        else:
            # Standard 3-story curved commercial/clinic wing segment!
            # 1. Core mass (z = 0..11.4m)
            east_p.prism(poly_core, 0.0, 11.35, 'canteen_white')
            # 2. West Alley 2-story monumental white square colonnade + red terracotta floor + 2F walkway (ref_09/10!)
            col_p.prism(poly_arc, 0.0, 0.30, 'terracotta_pave')
            col_p.prism(poly_arc, 4.40, 4.80, 'canteen_white')
            col_p.prism(poly_arc, 8.60, 9.05, 'canteen_white')
            n_col = max(2, int(round(L_seg / 4.2)))
            ang_w = math.atan2(w1[1] - w0[1], w1[0] - w0[0])
            for k in range(n_col + 1):
                t = k / n_col
                p = lerp2(w0, w1, t)
                cx, cy = p[0] - ORIGIN[0], p[1] - ORIGIN[1]
                col_p.box((cx, cy, 5.75), (0.58, 0.58, 11.40), 'canteen_white', a=ang_w)
                col_p.box((cx, cy, 0.78), (0.64, 0.64, 1.56), 'canteen_stone_dk', a=ang_w)
            # 3. East Facade (facing Dorms 1#–4#): 1F horizontal grey stone plinth + 2F ribbon glass + 3F deep vertical white concrete fins (ref_08 & 15_canteen_east_m!)
            ang_e = math.atan2(e1[1] - e0[1], e1[0] - e0[0])
            L_e = math.hypot(e1[0] - e0[0], e1[1] - e0[1])
            emx, emy = 0.5 * (e0[0] + e1[0]) - ORIGIN[0], 0.5 * (e0[1] + e1[1]) - ORIGIN[1]
            # 1F horizontal grey stone plinth with recessed horizontal coursing bands (ref_08!)
            east_p.box((emx, emy, 1.65), (L_e, 0.45, 3.30), 'canteen_stone', a=ang_e)
            for iz in (0.65, 1.30, 1.95, 2.60):
                east_p.box((emx, emy, iz), (L_e + 0.04, 0.50, 0.05), 'canteen_stone_dk', a=ang_e)
            # 2F-3F recessed continuous ribbon windows with horizontal sill, mullions & 3F deep vertical white fins (ref_08!)
            east_p.box((emx, emy, 7.35), (L_e - 0.3, 0.16, 7.60), 'glazing', a=ang_e)
            east_p.box((emx, emy, 5.15), (L_e + 0.05, 0.52, 0.72), 'canteen_white', a=ang_e)
            east_p.box((emx, emy, 7.65), (L_e + 0.02, 0.46, 0.14), 'mullion_green', a=ang_e)
            east_p.box((emx, emy, 9.55), (L_e + 0.02, 0.46, 0.12), 'mullion_green', a=ang_e)
            n_fins = max(2, int(round(L_e / 2.2)))
            for k in range(n_fins + 1):
                t = k / n_fins
                fp = lerp2(e0, e1, t)
                east_p.box((fp[0] - ORIGIN[0], fp[1] - ORIGIN[1], 8.25), (0.34, 1.15, 6.20), 'canteen_white', a=ang_e)
                if k < n_fins:
                    fm = lerp2(e0, e1, (k + 0.5) / n_fins)
                    east_p.box((fm[0] - ORIGIN[0], fm[1] - ORIGIN[1], 8.25), (0.09, 0.42, 5.80), 'mullion_green', a=ang_e)
                    if k % 2 == 0:
                        east_p.box((fm[0] - ORIGIN[0], fm[1] - ORIGIN[1], 5.85), (0.72, 0.58, 0.54), 'ac_white', a=ang_e)

    # Crisp pure-white sculptural end gables at South (y=11.5..17.0, 15_canteen_east_m!) & North (y=122.3..123.0, ref_10!)
    s_ang = math.atan2(CANTEEN_EAST_E[-1][1] - CANTEEN_EAST_W[-1][1], CANTEEN_EAST_E[-1][0] - CANTEEN_EAST_W[-1][0])
    s_len = math.hypot(CANTEEN_EAST_E[-1][0] - CANTEEN_EAST_W[-1][0], CANTEEN_EAST_E[-1][1] - CANTEEN_EAST_W[-1][1])
    east_p.box((0.5 * (CANTEEN_EAST_W[-1][0] + CANTEEN_EAST_E[-1][0]) - ORIGIN[0],
                0.5 * (CANTEEN_EAST_W[-1][1] + CANTEEN_EAST_E[-1][1]) - ORIGIN[1], 6.30),
               (s_len, 0.65, 12.60), 'canteen_white', a=s_ang)
    n_ang = math.atan2(CANTEEN_EAST_E[0][1] - CANTEEN_EAST_W[0][1], CANTEEN_EAST_E[0][0] - CANTEEN_EAST_W[0][0])
    n_len = math.hypot(CANTEEN_EAST_E[0][0] - CANTEEN_EAST_W[0][0], CANTEEN_EAST_E[0][1] - CANTEEN_EAST_W[0][1])
    east_p.box((0.5 * (CANTEEN_EAST_W[0][0] + CANTEEN_EAST_E[0][0]) - ORIGIN[0],
                0.5 * (CANTEEN_EAST_W[0][1] + CANTEEN_EAST_E[0][1]) - ORIGIN[1], 6.30),
               (n_len, 0.65, 12.60), 'canteen_white', a=n_ang)

    # 4b. TWO STEEL-AND-WOOD PEDESTRIAN SKYBRIDGES SPANNING THE ALLEY (ref_10_canteen_north_colonnade_8k.png!)
    # North Skybridge at y=111.5 carrying verified sign "厦门校区门诊部"! Middle Skybridge at y=55.0 (matching OSM e02!)
    for by, has_clinic_sign in ((111.5, True), (55.0, False)):
        bx0, bx1 = 392.0 - ORIGIN[0], (403.0 if has_clinic_sign else 405.25) - ORIGIN[0]
        span = bx1-bx0+0.5
        bxm = 0.5 * (bx0 + bx1)
        by_l = by - ORIGIN[1]
        # Steel deck & side trusses
        col_p.box((bxm, by_l, 4.85), (span, 3.1, 0.55), 'bronze_rail')
        # ref_10 shows open timber treads and dark edge girders, without a canopy.
        for i in range(36):
            col_p.box((bxm-span/2+span*(i+0.5)/36, by_l, 5.15), (span/36-0.014, 2.91, 0.075), 'rubble_stone')
        for sy_off in (-1.48, 1.48):
            col_p.box((bxm, by_l+sy_off, 5.31), (span, 0.09, 0.11), 'bronze_rail')
            col_p.box((bxm, by_l+sy_off, 5.68), (span, 0.06, 0.06), 'bronze_rail')
            col_p.box((bxm, by_l + sy_off, 5.95), (span, 0.08, 0.08), 'bronze_rail')
            for bi in range(12):
                col_p.box((bx0 + (bi+0.5)*(bx1-bx0)/12, by_l + sy_off, 5.52), (0.05, 0.05, 0.92), 'bronze_rail')
        if has_clinic_sign:
            # Verified white clinic fascia board with crimson-red lettering "厦门校区门诊部" + flanking red cross emblems (ref_10!)
            signs_p.box((bxm, by_l + 1.56, 5.55), (7.10, 0.09, 0.94), 'sign_white')
            fr_w.glyph(signs_p, 'zh_clinic', (bxm, by_l + 1.605, 5.55), 0.54, 0.042, 'dorm_red', facing='+y')
            for cx_off in (-2.95, 2.95):
                signs_p.box((bxm + cx_off, by_l + 1.615, 5.55), (0.38, 0.04, 0.12), 'dorm_red')
                signs_p.box((bxm + cx_off, by_l + 1.615, 5.55), (0.12, 0.04, 0.38), 'dorm_red')

    _tag(north_p.finish(bevel=0.016), SURVEY_CANTEEN_OSM)
    _tag(south_p.finish(bevel=0.016), SURVEY_CANTEEN_OSM)
    _tag(east_p.finish(bevel=0.016), SURVEY_CANTEEN_OSM)
    _tag(court_p.finish(bevel=0.016), SURVEY_CANTEEN_OSM)
    _tag(col_p.finish(bevel=0.012), SURVEY_CANTEEN_OSM)
    _tag(signs_p.finish(bevel=0.0), SURVEY_CANTEEN_SIGN)


# ==============================================================================
#  SURROUNDING CAMPUS ROADS & WALKWAYS CONTEXT (STRICTLY LOCAL TO PHOENIX ZONE)
# ==============================================================================
def build_site_context(model):
    site = model.part('PHX4_Site_Context')
    # Legacy 4 straight 'road' slabs (8.2m/9.5m/8.5m/7.5m) removed to eliminate dual-road clashes with campus.json roads!
    # Canteen pedestrian commercial alley paving between West-North Hall & East Wing (x ~ 393..404, y ~ 45..134)
    site.box((398.2 - ORIGIN[0], 90.0 - ORIGIN[1], -0.01), (9.2, 92.0, 0.08), 'paving', a=math.radians(-2.8))
    # Dorm inter-building pedestrian alleys (between 1#-2#, 2#-3#, 3#-4#, strictly clear of perimeter roads)
    for cy, ang in ((18.0, -3.5), (76.0, -8.0), (134.0, -10.0)):
        site.box((486.0 - ORIGIN[0], cy - ORIGIN[1], -0.02), (66.0, 5.2, 0.08), 'paving', a=math.radians(ang))
    _tag(site.finish(bevel=0.0), SURVEY_SITE)


def build(palette):
    model = Model('Phoenix_Dorms_V4', ORIGIN, YAW, palette)
    for num, bid, name, osm_pts, donor_gable in OSM_U_DORMS:
        build_u_dorm(model, num, name, osm_pts, donor_gable=donor_gable)
    build_dorm5(model)
    build_phoenix_canteen(model)
    build_site_context(model)
    return model.col
