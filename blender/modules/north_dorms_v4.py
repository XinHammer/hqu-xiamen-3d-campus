"""Huaqiao University Xiamen Campus — North Student Apartments & Zijing Twin Canteens V4 (12 Core Buildings):
  1. rel_6140059      刺桐苑 1号楼 (6F courtyard complex + south staggered balconies + 毓秀侨苑 screen wall)
  2. rel_6140060      刺桐苑 2号楼 (6F courtyard complex + dark louver AC shafts + east 2/刺桐苑 pavilion)
  3. rel_6140061      刺桐苑 3号楼 (6F warm-cream courtyard complex + open AC niches + 3/刺桐苑 pavilion)
  4. rel_6140086      刺桐苑 4号楼 (6F courtyard complex + west sculpted wing & stair tower + 4/刺桐苑 plaque)
  5. rel_6140087      紫荆苑 2号楼 (6F courtyard complex + 2F-tall sky-pocket cutouts + west open stairwell)
  6. zijing_dorm_3    紫荆苑 3号楼 (6F stepped H-wing + 2F-tall sky-pocket cutouts + 1F jade-green windows)
  7. zijing_dorm_1    莲苑 A栋 / 紫荆苑 1号楼 (9F modernist slab + slotted balcony boxes + 3x3 gable vents + roof pergola)
  8. lianyuan_dorm_b  莲苑学生公寓 B栋 (9F modernist slab + 2F white entrance pavilion & 莲苑 plaque)
  9. lianyuan_dorm_c  莲苑学生公寓 C栋 (9F modernist slab + 2F connector pavilion + roof pergola)
 10. rel_6140125      梅苑学生公寓 (10F double-courtyard complex + 2F louvered podium & 梅苑 plaque)
 11. zijing_canteen_1 紫荆一餐厅 (2F sweeping golden-ochre ramp arch + white roof fascia 紫荆一餐厅 + roof solar array)
 12. zijing_canteen_2 紫荆二餐厅 (3F golden-ochre portal 紫荆二/三餐厅 + spider glass canopy + NE slit cantilever box)

100% watertight metric solids built via hero_geometry_v4.Model/Part + Blender native polygon-with-holes
tessellation, aligned directly to public/data/campus.json OSM coordinates
(Blender origin = (236.0, 320.0, 0.0), yaw = 0.0) and calibrated from Esri z19 (0.2715 m/px),
AMap z18, and 25+ rectified 8K Baidu Street View (2017-04-05) photos and DJI batch 2 (2026-12-26).
"""
import json
import math
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from hero_geometry_v4 import Model

ORIGIN = (236.0, 320.0, 0.0)
YAW = 0.0

SURVEY_CT_ZJ = 'DJI batch 2 (2026-12-26), OSM + Esri z19/AMap z18 plan; 6F facades & plaques verified from 8K Baidu SV (2017-04)'
SURVEY_LY_MY = 'DJI batch 2 (2026-12-26), OSM + Esri/AMap; 9F/10F heights, 3x3 gable vents, slotted balconies & plaques from 8K SV'
SURVEY_CANTEEN = 'DJI batch 2 (2026-12-26), OSM + Esri/AMap; ochre arch, slit cantilever & 紫荆一/二/三餐厅 signs from 8K SV'
SURVEY_SIGN = 'Baidu 8K SV (2017-04-05) verified brushed-aluminum/ochre estate plaques & maroon 3D canteen lettering'
SURVEY_SITE = 'Surrounding campus plazas, walkways & central pond strictly framing the 12 North Dorms buildings'

# Exact campus.json OSM polygons in Blender XY (x, y = -z_threejs), embedded for self-contained Colab build
OSM_DATA = {
    'rel_6140059': {
        'outer': [(284.88, 74.74), (315.74, 84.73), (312.34, 95.09), (314.7, 95.85), (310.05, 110.01),
                  (320.78, 113.48), (318.2, 121.33), (319.59, 121.77), (313.92, 139.06), (325.08, 142.67),
                  (320.15, 157.73), (238.88, 131.47), (242.7, 119.83), (250.91, 122.48), (255.99, 107.0),
                  (258.53, 107.82), (262.05, 97.1), (297.97, 108.73), (302.9, 93.69), (284.71, 87.8),
                  (283.64, 91.07), (273.64, 87.84), (275.1, 83.42), (281.36, 85.46)],
        'holes': [[(260.71, 125.14), (300.79, 138.32), (306.23, 122.03), (266.15, 108.85)]],
    },
    'rel_6140060': {
        'outer': [(330.48, 183.43), (274.5, 165.69), (275.47, 162.68), (243.27, 152.47), (236.45, 146.23),
                  (220.67, 163.22), (213.7, 156.83), (205.4, 165.77), (238.04, 195.66), (296.36, 215.21),
                  (298.29, 209.53), (299.75, 210.01), (304.26, 204.59), (305.25, 204.91), (310.65, 188.09),
                  (327.29, 193.37)],
        'holes': [[(295.6, 202.89), (301.14, 185.44), (269.78, 175.61), (270.69, 172.75), (243.85, 164.34),
                   (244.45, 162.47), (238.75, 160.68), (228.35, 171.16), (244.36, 186.82)]],
    },
    'rel_6140061': {
        'outer': [(209.59, 261.95), (187.31, 253.6), (188.4, 250.7), (142.63, 233.57), (146.95, 222.2),
                  (157.57, 226.18), (164.65, 207.54), (168.97, 209.16), (172.81, 199.06), (204.61, 210.97),
                  (203.17, 214.78), (206.2, 217.56), (209.59, 213.93), (244.81, 246.27), (237.75, 253.87),
                  (228.64, 245.5), (221.63, 253.03), (214.07, 250.19)],
        'holes': [[(168.2, 230.51), (195.61, 240.44), (194.6, 243.17), (211.18, 249.16), (220.56, 238.85),
                   (200.86, 221.18), (175.05, 211.84)]],
    },
    'rel_6140086': {
        'outer': [(192.97, 332.15), (196.77, 322.24), (192.09, 320.48), (204.93, 286.91), (173.47, 275.05),
                  (175.95, 268.56), (124.92, 249.32), (123.11, 254.05), (121.7, 253.52), (117.28, 258.51),
                  (131.91, 264.05), (126.36, 278.52), (130.46, 280.06), (125.7, 292.49), (132.86, 295.2),
                  (133.85, 292.65), (151.97, 299.5), (149.51, 305.92), (168.11, 312.93), (164.82, 321.52)],
        'holes': [[(140.17, 267.01), (170.85, 278.84), (168.6, 284.59), (190.85, 293.17), (182.01, 315.76),
                   (170.33, 311.25), (173.07, 304.26), (154.63, 297.14), (157.37, 290.15), (134.56, 281.35)]],
    },
    'rel_6140087': {
        'outer': [(313.43, 378.21), (307.56, 376.17), (308.44, 373.66), (234.26, 347.89), (240.59, 329.93),
                  (244.53, 331.3), (254.19, 303.89), (256.69, 304.75), (261.22, 291.86), (305.51, 307.23),
                  (304.71, 309.52), (309.41, 313.86), (311.53, 312.74), (342.55, 340.61), (320.69, 366.57),
                  (316.0, 370.91)],
        'holes': [[(253.3, 334.22), (260.83, 312.78), (299.23, 326.08), (301.64, 319.17), (326.5, 341.25),
                   (324.09, 343.92), (320.62, 340.84), (309.13, 353.6), (316.29, 359.94), (314.48, 365.09),
                   (300.81, 360.36), (303.84, 351.72)]],
    },
    'zijing_dorm_3': {
        'outer': [(312.0, 264.0), (373.0, 310.0), (396.0, 290.0), (380.0, 276.0), (388.0, 268.0),
                  (404.0, 282.0), (421.0, 267.0), (368.0, 216.0), (353.0, 230.0), (375.0, 252.0),
                  (356.0, 270.0), (328.0, 248.0)],
        'holes': [],
    },
    'zijing_dorm_1': {
        'outer': [(225.0, 395.0), (268.0, 435.0), (282.0, 422.0), (238.0, 382.0)],
        'holes': [],
    },
    'lianyuan_dorm_b': {
        'outer': [(206.0, 417.0), (248.0, 455.0), (261.0, 442.0), (218.0, 404.0)],
        'holes': [],
    },
    'lianyuan_dorm_c': {
        'outer': [(186.0, 438.0), (225.0, 476.0), (238.0, 464.0), (198.0, 426.0)],
        'holes': [],
    },
    'rel_6140125': {
        'outer': [(223.46, 525.34), (227.5, 538.3), (174.76, 554.48), (165.34, 564.25), (87.17, 489.89),
                  (99.54, 477.07), (102.88, 480.24), (107.88, 477.23), (156.14, 462.46), (159.57, 473.51),
                  (168.09, 470.91), (182.2, 486.11), (184.87, 496.92), (189.26, 495.85), (190.92, 502.55),
                  (199.63, 500.43), (216.77, 520.0), (218.86, 526.75)],
        'holes': [
            [(144.28, 520.3), (169.45, 544.4), (174.0, 541.99), (204.63, 532.49), (202.81, 524.97), (186.74, 508.25)],
            [(135.37, 512.72), (140.64, 509.3), (171.21, 500.56), (169.6, 495.0), (153.84, 476.78), (111.82, 489.58)],
        ],
    },
    'zijing_canteen_1': {
        'outer': [(51.0, 342.0), (93.0, 372.0), (112.0, 352.0), (72.0, 316.0)],
        'holes': [],
    },
    'zijing_canteen_2': {
        'outer': [(112.0, 364.0), (148.0, 395.0), (169.0, 372.0), (134.0, 338.0)],
        'holes': [],
    },
}

_SIGNS_CACHE = None


def _signs():
    global _SIGNS_CACHE
    if _SIGNS_CACHE is None:
        p = Path(__file__).with_name('north_dorms_signs_v4.json')
        _SIGNS_CACHE = json.loads(p.read_text(encoding='utf8'))
    return _SIGNS_CACHE


def _tag(ob, status):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def _signed_area(ring):
    return sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
               for i in range(len(ring))) * 0.5


def _ensure_ccw(ring):
    return list(ring) if _signed_area(ring) > 0 else list(reversed(ring))


def _ensure_cw(ring):
    return list(ring) if _signed_area(ring) < 0 else list(reversed(ring))


def _to_local(ring):
    return [(x - ORIGIN[0], y - ORIGIN[1]) for x, y in ring]


def _extrude_poly_holes(part, outer_w, holes_w, z0, z1, mat):
    """Extrude an arbitrary polygon with 0, 1, or 2 courtyard holes into a 100% watertight manifold solid."""
    outer = _ensure_ccw(_to_local(outer_w))
    holes = [_ensure_cw(_to_local(h)) for h in holes_w]
    rings = [outer] + holes

    # Flat 2D list of vertices across all rings
    pts2 = []
    offsets = []
    for r in rings:
        offsets.append(len(pts2))
        pts2.extend(r)
    n_tot = len(pts2)

    poly_vecs = [[Vector((x, y, 0.0)) for x, y in r] for r in rings]
    tris = tessellate_polygon(poly_vecs)

    verts = [(x, y, z0) for x, y in pts2] + [(x, y, z1) for x, y in pts2]
    faces = []
    # Bottom cap (reversed winding for outward -Z normal)
    for a, b, c in tris:
        faces.append((a, c, b))
    # Top cap (+Z normal)
    for a, b, c in tris:
        faces.append((n_tot + a, n_tot + b, n_tot + c))
    # Side walls for outer ring (CCW -> outward right) & holes (CW -> outward into courtyard)
    for r_idx, r in enumerate(rings):
        off = offsets[r_idx]
        m = len(r)
        for i in range(m):
            j = (i + 1) % m
            faces.append((off + i, off + j, n_tot + off + j, n_tot + off + i))
    part.solid(verts, faces, mat)


class EdgeFrame:
    """Local orthonormal frame mounted on a facade edge from p0 -> p1 (world XY):
      lx: along edge [0..L]
      ly: outward normal (>0 projects outside wall, <0 recesses into wall)
      lz: world Z altitude."""
    def __init__(self, p0_w, p1_w, out_n):
        self.x0, self.y0 = p0_w[0] - ORIGIN[0], p0_w[1] - ORIGIN[1]
        dx, dy = p1_w[0] - p0_w[0], p1_w[1] - p0_w[1]
        self.L = math.hypot(dx, dy)
        self.tx, self.ty = dx / max(self.L, 1e-6), dy / max(self.L, 1e-6)
        self.nx, self.ny = out_n
        # Angle of +lx axis in XY plane
        self.yaw = math.atan2(self.ty, self.tx)
        # Check handedness: cross(t, n) should be -Z for CCW outer wall (t right, n out/down -> swap sign for box)
        # Wait: in box(center, dims, mat, a): local +X is (cos a, sin a), local +Y is (-sin a, cos a).
        # Let's define local +X = (tx, ty), local +Y = (-ty, tx). Then dot(local_Y, out_n) is +1 or -1.
        self.ny_sign = 1.0 if (-self.ty * self.nx + self.tx * self.ny) >= 0 else -1.0

    def pt2(self, lx, ly_out):
        return (self.x0 + lx * self.tx + ly_out * self.nx,
                self.y0 + lx * self.ty + ly_out * self.ny)

    def pt3(self, lx, ly_out, lz):
        x, y = self.pt2(lx, ly_out)
        return (x, y, lz)

    def box(self, part, lx, ly_out, lz, sx, sy, sz, mat):
        cx, cy = self.pt2(lx, ly_out)
        part.box((cx, cy, lz), (sx, sy, sz), mat, a=self.yaw)

    def rod(self, part, p_l, q_l, width, mat, sides=4, depth=None):
        part.rod(self.pt3(*p_l), self.pt3(*q_l), width, mat, sides=sides, depth=depth)

    def glyph(self, part, key, lx, ly_out, lz, height_m, depth_m, mat, flip_x=False):
        """Extrude 3D manifold text on this wall facing outward along +out_n.
        When viewer stands outside looking toward -out_n:
          - If ny_sign == -1 (standard CCW outer edge: tangent goes left-to-right when viewed from outside!):
            viewer's right is +lx!
          - If ny_sign == +1 (tangent goes right-to-left when viewed from outside):
            viewer's right is -lx!"""
        g = _signs()[key]
        scale = height_m / max(g['height'], 1e-6)
        right_sign = (-1.0 if self.ny_sign > 0 else 1.0) * (-1.0 if flip_x else 1.0)
        verts = []
        for u, v, d in g['points']:
            su = u * scale * right_sign
            sv = (v - 0.5 * g['height']) * scale
            sd = d * depth_m
            verts.append(self.pt3(lx + su, ly_out + sd, lz + sv))
        part.solid(verts, g['faces'], mat)


def _iter_edges(outer_w, holes_w):
    """Yield (EdgeFrame, is_hole) for every edge with exact outward normal."""
    outer = _ensure_ccw(outer_w)
    for i in range(len(outer)):
        p0, p1 = outer[i], outer[(i + 1) % len(outer)]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L > 0.5:
            yield EdgeFrame(p0, p1, (dy / L, -dx / L)), False
    for h in holes_w:
        hcw = _ensure_cw(h)
        for i in range(len(hcw)):
            p0, p1 = hcw[i], hcw[(i + 1) % len(hcw)]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy)
            if L > 0.5:
                # For CW hole, (dy/L, -dx/L) points INTO the courtyard (outward from solid wall!)
                yield EdgeFrame(p0, p1, (dy / L, -dx / L)), True


class LocalFrame:
    """Arbitrary local coordinate frame at world (ox, oy) rotated by yaw_rad."""
    def __init__(self, origin_xy, yaw_rad):
        self.ox, self.oy = origin_xy
        self.yaw = yaw_rad
        self.c = math.cos(yaw_rad)
        self.s = math.sin(yaw_rad)

    def pt2(self, lx, ly):
        return (self.ox + lx * self.c - ly * self.s - ORIGIN[0],
                self.oy + lx * self.s + ly * self.c - ORIGIN[1])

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

    def glyph(self, part, key, center_l, height_m, depth_m, mat, facing='-y'):
        g = _signs()[key]
        scale = height_m / max(g['height'], 1e-6)
        cx, cy, cz = center_l
        verts = []
        for u, v, d in g['points']:
            su = u * scale
            sv = (v - 0.5 * g['height']) * scale
            sd = d * depth_m
            if facing == '-y':
                lx, ly, lz = cx + su, cy - sd, cz + sv
            elif facing == '+y':
                lx, ly, lz = cx - su, cy + sd, cz + sv
            elif facing == '+x':
                lx, ly, lz = cx + sd, cy + su, cz + sv
            else:  # '-x'
                lx, ly, lz = cx - sd, cy - su, cz + sv
            verts.append(self.pt3(lx, ly, lz))
        part.solid(verts, g['faces'], mat)


def _add_campus_plaque(signs, ef, lx, ly_out, lz, num_key, zh_key, en_key, w=1.32, h=1.64):
    """Mount the 8K-verified HQU brushed-aluminum + warm-ochre vertical estate plaque on any EdgeFrame."""
    # Backplate (brushed aluminum silver, crisp 0.11m architectural stand-off!)
    ef.box(signs, lx, ly_out + 0.055, lz, w, 0.11, h, 'sign_silver')
    # Dark slim bezel border frame
    ef.box(signs, lx, ly_out + 0.025, lz, w + 0.06, 0.05, h + 0.06, 'sign_dark')
    if num_key:
        # Layout: big numeral top, ochre stripe lower-middle, pinyin bottom (ref_sign_ct2/ct4_plaque_8k!)
        ef.box(signs, lx, ly_out + 0.115, lz - 0.31, w - 0.04, 0.024, 0.36, 'sign_ochre')
        ef.glyph(signs, num_key, lx, ly_out + 0.110, lz + 0.28, 0.70, 0.055, 'sign_dark')
        ef.glyph(signs, zh_key,  lx, ly_out + 0.128, lz - 0.31, 0.23, 0.042, 'sign_dark')
        ef.glyph(signs, en_key,  lx, ly_out + 0.112, lz - 0.62, 0.12, 0.032, 'sign_dark')
    else:
        # Layout for 莲苑 & 梅苑 (no building number: big Chinese name top, ochre bar middle, pinyin bottom!)
        ef.box(signs, lx, ly_out + 0.115, lz - 0.18, w - 0.04, 0.024, 0.30, 'sign_ochre')
        ef.glyph(signs, zh_key,  lx, ly_out + 0.112, lz + 0.28, 0.42, 0.052, 'sign_dark')
        ef.glyph(signs, en_key,  lx, ly_out + 0.128, lz - 0.18, 0.15, 0.034, 'sign_dark')


# ==============================================================================
#  GROUP A & B: 刺桐苑 1#-4# & 紫荆苑 2#-3# (6 FLOORS, 20.5m)
# ==============================================================================
FL6 = [0.0, 3.45, 6.65, 9.85, 13.05, 16.25, 19.45]
PAR6 = 20.50


def _dress_6f_edge(body, trim, ef, wall_mat, style, is_hole=False):
    """Dress one exterior or courtyard edge of a 6F 刺桐苑 / 紫荆苑 building with 8K-verified architecture.
    style:
      - 'ct_louver'   : CT1/CT2 window grid + grey tile spandrels + dark charcoal AC louver shafts (ref_03)
      - 'ct_balcony'  : CT1 south staggered projecting white cantilevered balcony boxes + 1F grille (ref_01)
      - 'ct_cream'    : CT3/CT4 warm-cream grid + grey tile spandrels + open AC condenser niches (ref_05)
      - 'zj_grid'     : ZJ2/ZJ3 warm-cream grid + 3F mid-height cornice + staggered 2F sky-pocket cutouts (ref_08/09/12)
    """
    L = ef.L
    if L < 5.0:
        return

    # Roof parapet coping rim along edge
    ef.box(body, L * 0.5, 0.08, PAR6 - 0.52, L, 0.34, 1.05, wall_mat)
    coping_mat = 'terracotta_trim' if style == 'ct_cream' and not is_hole else 'tile_grey'
    ef.box(trim, L * 0.5, 0.12, PAR6 + 0.05, L + 0.08, 0.42, 0.11, coping_mat)

    # Continuous horizontal floor beams & mid-height cornice (signature ZJ2/ZJ3 ref_08/09/12!)
    # Push outer structural grid proudly to +0.58m so windows, balconies & 2F sky-pockets sit in DEEP shadow relief!
    grid_d = 0.64 if style == 'zj_grid' else 0.44
    bay_w = 5.4 if not is_hole else 5.8
    n_bays = max(1, int(round((L - 1.6) / bay_w))) if L >= 8.5 else 0
    bw = (L - 1.6) / n_bays if n_bays else 0.0
    x_start = 0.8
    has_pockets = (style == 'zj_grid' and not is_hole and n_bays >= 6)
    p_bay_low = n_bays // 3          # 2F-3F sky pocket
    p_bay_hi = (2 * n_bays) // 3     # 4F-5F sky pocket

    for fl in range(1, 7):
        zf = FL6[fl]
        proj = (grid_d + 0.22) if (style == 'zj_grid' and fl in (1, 4, 6)) else (grid_d + 0.08)
        if has_pockets and fl in (2, 4):
            # Split horizontal floor beam around the true double-height sky-pocket cutout!
            gap_b = p_bay_low if fl == 2 else p_bay_hi
            gx0 = x_start + gap_b * bw
            gx1 = x_start + (gap_b + 2) * bw
            if gx0 > 0.2:
                ef.box(body, gx0 * 0.5, proj * 0.5, zf - 0.10, gx0, proj, 0.26, wall_mat)
            if L - gx1 > 0.2:
                ef.box(body, 0.5 * (gx1 + L), proj * 0.5, zf - 0.10, L - gx1, proj, 0.26, wall_mat)
        else:
            ef.box(body, L * 0.5, proj * 0.5, zf - 0.10, L, proj, 0.26, wall_mat)

    if L < 8.5:
        # Narrow end gable: vertical dark stair window slot & deep recessed reveal (ref_10 ZJ2_W / ref_01 gable)
        mx = L * 0.5
        if style == 'zj_grid' and not is_hole:
            # ZJ2 deep open recessed stairwell slot framing
            ef.box(body, mx - 2.1, 0.32, PAR6 * 0.5, 1.2, 0.64, PAR6, wall_mat)
            ef.box(body, mx + 2.1, 0.32, PAR6 * 0.5, 1.2, 0.64, PAR6, wall_mat)
            ef.box(trim, mx, 0.06, 9.8, 3.0, 0.14, 18.8, 'recess_dark')
            for fl in range(1, 6):
                ef.box(body, mx, 0.36, FL6[fl], 3.1, 0.56, 0.26, wall_mat)
                ef.box(trim, mx, 0.56, FL6[fl] + 0.55, 2.8, 0.05, 0.90, 'grille_silver')
        else:
            for fl in range(1, 6):
                ef.box(body, mx, 0.18, FL6[fl] + 0.42, 1.55, 0.36, 0.14, wall_mat)
                ef.box(trim, mx, 0.08, FL6[fl] + 1.55, 1.25, 0.14, 2.05, 'mullion_dark')
                ef.box(trim, mx, 0.10, FL6[fl] + 1.55, 1.05, 0.06, 1.85, 'glazing')
        return

    # Staggered balcony facade (CT1 south courtyard & inner courtyard balcony faces — ref_01!)
    if style == 'ct_balcony':
        n_bars = max(5, int((L - 1.6) / 0.85))
        for k in range(n_bars):
            bx = x_start + (k + 0.5) * ((L - 1.6) / n_bars)
            ef.box(trim, bx, 0.55, 1.72, 0.045, 0.045, 3.28, 'grille_silver')
        for fl in range(1, 6):
            z0 = FL6[fl]
            # Continuous balcony slab projecting +0.92m
            ef.box(trim, L * 0.5, 0.46, z0 - 0.10, L - 0.4, 0.96, 0.22, wall_mat)
            # Continuous horizontal stainless railing behind/between boxes (3 crisp rails)
            for rj in range(3):
                ef.box(trim, L * 0.5, 0.88, z0 + 0.34 + rj * 0.28, L - 0.8, 0.04, 0.04, 'grille_silver')
            for ib in range(n_bays):
                bxm = x_start + (ib + 0.5) * bw
                # Staggered projecting cantilevered white balcony box on alternating bays (ref_01!)
                if (ib + fl) % 2 == 0:
                    ef.box(trim, bxm, 0.82, z0 + 0.54, bw * 0.54, 0.48, 1.06, wall_mat)
                # Recessed warm-peach inner corridor/balcony door
                ef.box(trim, bxm, 0.07, z0 + 1.35, bw * 0.64, 0.12, 2.38, 'mullion_green')
                ef.box(trim, bxm, 0.09, z0 + 1.35, bw * 0.58, 0.06, 2.20, 'glazing')
                # Divider pier
                ef.box(trim, x_start + ib * bw, 0.30, z0 + 1.55, 0.26, 0.62, 3.05, wall_mat)
        return

    for ib in range(n_bays):
        bx0 = x_start + ib * bw
        bxm = bx0 + bw * 0.5
        # Proud deep vertical structural pier (skip center pier inside 2-bay sky-pocket floors!)
        is_pocket_mid_lo = has_pockets and ib == (p_bay_low + 1)
        is_pocket_mid_hi = has_pockets and ib == (p_bay_hi + 1)
        if not (is_pocket_mid_lo or is_pocket_mid_hi):
            ef.box(trim, bx0, grid_d * 0.5, PAR6 * 0.5, 0.44, grid_d, PAR6, wall_mat)
        else:
            # Split vertical pier above & below the uninterrupted 2-bay x 2-floor sky-pocket!
            z_skip0, z_skip1 = (FL6[1], FL6[3]) if is_pocket_mid_lo else (FL6[3], FL6[5])
            if z_skip0 > 0.2:
                ef.box(trim, bx0, grid_d * 0.5, z_skip0 * 0.5, 0.44, grid_d, z_skip0, wall_mat)
            if PAR6 - z_skip1 > 0.2:
                ef.box(trim, bx0, grid_d * 0.5, 0.5 * (z_skip1 + PAR6), 0.44, grid_d, PAR6 - z_skip1, wall_mat)

        # AC shaft on right 18% of bay, paired window/balcony zone on left 76%
        ac_w = min(0.98, bw * 0.18)
        win_w = bw - ac_w - 0.56
        xw = bx0 + 0.30 + win_w * 0.5
        xac = bx0 + bw - 0.18 - ac_w * 0.5

        for fl in range(6):
            z0 = FL6[fl]
            fh = FL6[fl + 1] - z0

            # Iconic 2-story DEEP uninterrupted sky-pocket cutout on ZJ2/ZJ3 (ref_09/12!)
            is_pocket_lo = has_pockets and ib in (p_bay_low, p_bay_low + 1) and fl in (1, 2)
            is_pocket_hi = has_pockets and ib in (p_bay_hi, p_bay_hi + 1) and fl in (3, 4)
            if is_pocket_lo or is_pocket_hi:
                ef.box(trim, bxm, 0.04, z0 + fh * 0.5, bw - 0.12, 0.08, fh, 'recess_dark')
                # Deep top soffit beam + 2 transverse coffer ribs framing the 2-story sky-pocket ceiling (ref_12!)
                if (is_pocket_lo and fl == 2) or (is_pocket_hi and fl == 4):
                    ef.box(body, bxm, grid_d * 0.62, z0 + fh - 0.18, bw + 0.12, grid_d * 1.24, 0.36, wall_mat)
                    ef.box(trim, bxm, grid_d * 0.32, z0 + fh - 0.36, 0.24, grid_d * 0.62, 0.24, wall_mat)
                # Full-height vertical white safety bars across lower floor of double-height sky-pocket
                if (is_pocket_lo and fl == 1) or (is_pocket_hi and fl == 3):
                    ef.box(trim, bxm, grid_d - 0.04, z0 + 2.95, bw - 0.18, 0.06, 0.06, 'ct_white')
                    ef.box(trim, bxm, grid_d - 0.04, z0 + 0.24, bw - 0.18, 0.06, 0.06, 'ct_white')
                    for vk in range(5):
                        vx = bx0 + 0.28 + vk * ((bw - 0.56) / 4.0)
                        ef.box(trim, vx, grid_d - 0.04, z0 + 1.58, 0.05, 0.05, 2.75, 'ct_white')
                continue

            # 1F jade-green aluminum service/dorm windows + horizontal security bars (outer faces only for lean tris)
            if fl == 0:
                ef.box(trim, xw, grid_d * 0.42, z0 + 0.42, win_w, 0.22, 0.78, 'tile_grey')
                ef.box(trim, xw, 0.14, z0 + 1.98, win_w, 0.18, 2.15, 'mullion_green')
                ef.box(trim, xw, 0.16, z0 + 1.98, win_w - 0.18, 0.06, 1.96, 'glazing')
                ef.box(trim, xw, 0.20, z0 + 1.98, 0.09, 0.16, 2.05, 'mullion_green')
                if not is_hole:
                    for rj in range(2):
                        ef.box(trim, xw, 0.30, z0 + 1.45 + rj * 0.65, win_w - 0.10, 0.04, 0.04, 'grille_silver')
            else:
                # Recessed grey ceramic brick-tile spandrel panel (ref_03/05/08/12!) + crisp concrete sill
                ef.box(trim, xw, grid_d * 0.55, z0 + 0.44, win_w, 0.26, 0.82, 'tile_grey')
                ef.box(trim, xw, grid_d * 0.68, z0 + 0.88, win_w + 0.08, 0.34, 0.09, wall_mat)
                # Deep recessed paired sliding windows / balcony opening
                wz = z0 + 1.92
                wh = 1.78
                frame_mat = 'mullion_dark' if style == 'ct_louver' else 'mullion_green'
                ef.box(trim, xw, 0.12, wz, win_w, 0.18, wh, frame_mat)
                ef.box(trim, xw, 0.14, wz, win_w - 0.16, 0.06, wh - 0.16, 'glazing')
                ef.box(trim, xw, 0.18, wz, 0.09, 0.16, wh - 0.08, frame_mat)
                # ZJ balcony railing standing proudly at grid_d (outer faces)
                if style == 'zj_grid' and not is_hole:
                    ef.box(trim, xw, grid_d - 0.06, z0 + 1.18, win_w - 0.12, 0.05, 0.05, 'ct_white')
                    ef.box(trim, xw, grid_d - 0.06, z0 + 1.48, win_w - 0.12, 0.05, 0.05, 'ct_white')
                    for pk in range(3):
                        px = xw - (win_w - 0.6) * 0.5 + pk * ((win_w - 0.6) / 2.0)
                        ef.box(trim, px, grid_d - 0.06, z0 + 1.18, 0.04, 0.04, 0.62, 'ct_white')
                elif fl == 1 and not is_hole:
                    ef.box(trim, xw, grid_d * 0.72, z0 + 1.25, win_w - 0.12, 0.04, 0.04, 'grille_silver')

            # Vertical AC condenser shaft (dark charcoal louver slats in CT1/CT2; open white AC box in CT3/CT4/ZJ)
            if ac_w > 0.45 and not is_hole:
                ef.box(trim, xac, 0.06, z0 + 1.45, ac_w, 0.12, fh - 0.32, 'recess_dark')
                ef.box(trim, xac, 0.22, z0 + 0.92, ac_w * 0.74, 0.34, 0.58, 'ac_white')
                if style == 'ct_louver':
                    for lj in range(3):
                        ef.box(trim, xac, grid_d * 0.85, z0 + 1.52 + lj * 0.42, ac_w * 0.96, 0.08, 0.08, 'louver_dark')
                else:
                    ef.box(trim, xac, grid_d * 0.55, z0 + 0.58, ac_w + 0.08, grid_d * 0.95, 0.12, wall_mat)

    # End pier
    ef.box(trim, L - 0.8, grid_d * 0.5, PAR6 * 0.5, 0.44, grid_d, PAR6, wall_mat)


def _add_ct_entrance_pavilion(body, trim, signs, ef, lx, wall_mat, num_key, zh_key, en_key, has_dark_tower=False):
    """Mount 8K-verified 刺桐苑 / 紫荆苑 modernist entrance pavilion (ref_04_ct2_east & ref_06_ct4_west):
    1F cantilevered white entrance canopy, recessed 6-leaf glass lobby doors, narrow vertical louvered stair windows,
    dark charcoal corner reveal stripe, granite steps & brushed-aluminum+ochre plaque."""
    pw = min(11.5, ef.L * 0.72)
    # 1F cantilevered white concrete entrance canopy (z = 3.45..4.10m, projects +1.56m!) + crisp top drip coping
    ef.box(body, lx, 0.78, 3.78, pw, 1.56, 0.62, wall_mat)
    ef.box(trim, lx, 0.78, 4.12, pw + 0.08, 1.62, 0.08, 'tile_grey')
    # 3 granite entrance steps
    for st in range(3):
        ef.box(body, lx, 0.45 + st * 0.36, 0.36 - st * 0.11, pw * 0.72, 0.38, 0.14, 'granite_grey')
    # Recessed 1F 6-leaf dark-framed glass lobby doors
    ef.box(trim, lx, 0.10, 1.85, pw * 0.68, 0.14, 3.05, 'mullion_dark')
    ef.box(trim, lx, 0.12, 1.85, pw * 0.64, 0.06, 2.85, 'glazing')
    for m in range(5):
        mx = lx - pw * 0.32 + m * (pw * 0.64 / 4.0)
        ef.box(trim, mx, 0.16, 1.85, 0.08, 0.14, 2.95, 'mullion_dark')
    # Proud 2F–5F white entrance wall backing behind plaque + deep recessed vertical louvered windows (ref_04/06!)
    ef.box(body, lx, 0.42, 11.4, pw * 0.86, 0.84, 14.8, wall_mat)
    for sx in (-pw * 0.24, pw * 0.24):
        for fl in range(1, 5):
            wz = FL6[fl] + 1.65
            # Deep outer window surround frame & projecting concrete sill (in trim for crisp low-poly budget!)
            ef.box(trim, lx + sx, 0.96, wz - 1.08, 1.38, 0.28, 0.12, wall_mat)
            ef.box(trim, lx + sx, 0.92, wz + 1.06, 1.38, 0.22, 0.10, wall_mat)
            ef.box(trim, lx + sx, 0.86, wz, 1.18, 0.16, 2.04, 'mullion_dark')
            ef.box(trim, lx + sx, 0.88, wz, 0.98, 0.06, 1.86, 'glazing')
            for lj in range(3):
                ef.box(trim, lx + sx, 0.94, wz - 0.55 + lj * 0.55, 1.04, 0.045, 0.045, 'grille_silver')
    # Iconic dark charcoal vertical reveal stripe / stair tower on left edge (ref_04/06!)
    tower_w = 2.8 if has_dark_tower else 1.05
    tower_h = 22.8 if has_dark_tower else 19.8
    ef.box(body, lx - pw * 0.44 - tower_w * 0.3, 0.60, tower_h * 0.5, tower_w, 1.15, tower_h, 'louver_dark')
    # Real 8K-verified brushed-aluminum + warm-ochre campus plaque centered above 1F canopy (z = 5.55m)!
    _add_campus_plaque(signs, ef, lx, 0.84, 5.55, num_key, zh_key, en_key)


# Batch 2, 2026-12-26. Coordinates below are in metres on the individual
# wing axes, not a rescaling of the OSM footprint. #109/#112 are nadir.
def _child(fr, x, y, degrees=0):
    u, v = fr.pt2(x, y)
    return LocalFrame((u + ORIGIN[0], v + ORIGIN[1]), fr.yaw + math.radians(degrees))


def _plant(fr, p, z, count, pitch=1.55, twin=False):
    '''Skid with individual top discharge fans, isolation rails and return header.'''
    run = pitch * count
    d = 1.80 if twin else 1.08
    for k in (-1, 1):
        fr.box(p, (0, k*d*.36, z+.15), (run, .14, .30), 'mullion_dark')
    for i in range(count):
        x = (i-(count-1)*.5)*pitch
        fr.box(p, (x, 0, z+.87), (pitch-.20, d, 1.16), 'ac_white')
        fr.box(p, (x, -d*.5, z+.87), (pitch-.4, .055, .85), 'louver_dark')
        for y in ((-.42, .42) if twin else (0,)):
            fr.rod(p, (x,y,z+1.44), (x,y,z+1.53), .79, 'mullion_dark', 10)
            fr.rod(p, (x,y,z+1.53), (x,y,z+1.57), .22, 'grille_silver', 6)
        fr.rod(p, (x,d*.45,z+.56), (x,d*.5+.45,z+.56), .12, 'ac_white', 6)
    fr.rod(p, (-run*.5,d*.5+.45,z+.56), (run*.5,d*.5+.45,z+.56), .17, 'ac_white', 6)


def _tank(fr, p, z, length=3.6):
    # Rectangular sectional tank with strapped front and service hatch.
    for j in range(7):
        fr.box(p, (0,(j-3)*.62,z+.22), (length+1.1,.19,.44), 'tile_grey')
    fr.box(p, (0,0,z+1.43), (length,2.7,2), 'grille_silver')
    for i in range(5):
        fr.box(p, ((i-2)*length*.247,0,z+1.44), (.058,2.77,2.06), 'louver_dark')
    fr.box(p, (0,0,z+1.46), (length+.03,2.74,.068), 'louver_dark')
    fr.box(p, (.4,.5,z+2.49), (.7,.7,.12), 'ac_white')
    fr.rod(p, (-.5,-1.3,z+.73), (-.5,-1.87,z+.73), .15,'ac_white',6)
    fr.rod(p, (-.5,-1.87,z+.73), (-.5,-1.87,z), .15,'ac_white',6)


def _trellis(fr,p,z,length,width,n,mat='tile_grey',height=2.66):
    for s in (-1,1):
        y=s*(width-.33)*.5
        fr.box(p,(0,y,z+height-.25),(length,.32,.50),mat)
        for j in (-1,0,1):
            fr.box(p,(j*(length-.4)*.5,y,z+height*.5),(.36,.36,height),mat)
    for j in range(n):
        fr.box(p,((length-.36)*(j/(n-1)-.5),0,z+height-.16),(.33,width,.33),mat)


def _landscape(fr, p, hole, beds, court=None, plain=False):
    '''Clip the paving grid at each actual re-entrant corner. No paving beyond the hole.'''
    _extrude_poly_holes(p,hole,[],-.08,.055,'granite_grey' if plain else 'roof_deck')
    pts=[((x-fr.ox)*fr.c+(y-fr.oy)*fr.s,(y-fr.oy)*fr.c-(x-fr.ox)*fr.s) for x,y in hole]
    for flip in (False,True):
        ring=[(y,x) if flip else (x,y) for x,y in pts]
        step=5.0 if plain else 4.12
        for k in range(math.floor(min(x for x,y in ring)/step),math.ceil(max(x for x,y in ring)/step)):
            x=k*step+.23
            cuts=sorted(b+(x-a)*(d-b)/(c-a) for (a,b),(c,d) in zip(ring,ring[1:]+ring[:1])
                        if min(a,c)<=x<max(a,c))
            for a,b in zip(cuts[::2],cuts[1::2]):
                if b-a<.4:
                    continue
                y=(a+b)*.5
                fr.box(p,(y,x,.068 if flip else .064) if flip else (x,y,.064),
                       (b-a-.12,.24,.022) if flip else (.24,b-a-.12,.022),
                       'tile_grey' if plain else 'terracotta_trim')
    if court:
        f=_child(fr,*court)
        f.box(p,(0,0,.094),(6.5,13.8,.046),'screen_maroon')
        for x in (-3.05,0,3.05):
            f.box(p,(x,0,.123),(.068,13.4,.014),'ly_white')
        for y in (-6.65,-4.9,0,4.9,6.65):
            f.box(p,(0,y,.127),(6.14,.065,.012),'ly_white')
    for k,(x,y,w,d,angle,n) in enumerate(beds):
        f=_child(fr,x,y,angle)
        for inset,top,mat in [(0,.39,'granite_grey'),(.22,.48,'lawn_green')]:
            a,b=w*.5-inset,d*.5-inset
            r=min(a,b)*.32
            f.prism(p,[(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)],
                    .08 if not inset else .38,top,mat)
        for j in range(n):
            palm=_child(f,(j-(n-1)*.5)*w/n,(-1)**j*d*.14,(j+2*k)*31)
            h=4.3+(k+j*2)%4*.78
            palm.rod(p,(0,0,.48),(0,0,h),.35,'sign_dark',7)
            for t in range(9):
                leaf=_child(palm,0,0,40*t)
                l=min(2.8,w*.35)*(.88+(t%3)*.08)
                tip=h+.45-(t%3)*.45
                p.loft([[leaf.pt3(u,v,z) for v,z in [(-r,m),(0,m-.15),(r,m),(0,m+.10)]]
                        for u,r,m in [(0,.11,h),(.48*l,.56,h+.84),(l,.08,tip)]],
                       'palm_green' if t%2 else 'lawn_green')


# axis, stair cores, equipment rows (tank at positive X), end screens (#020,
# #036–037, #105, #109–110, #123). No generic blue panels on these roofs.
_WINGS = {
 'rel_6140059': (18, [(-6,61),(34,62),(16,33),(25,6)], [(13,61,0,4),(9,6,0,3)],
                 [(-16,61,16,9),(48,60,16,8),(6,33,13,7),(18,6,5,6)]),
 'rel_6140060': (18, [(-80,35),(-26,35),(-85,3),(-25,5)], [(-55,35,0,5),(-51,5,180,5)],
                 [(-34,35,11,8),(-13,5,19,8),(-110,22,16,8,25)]),
 'rel_6140061': (20.5,[(-41,-9),(-8,-6),(-53,-40),(1,-32,23)],
                 [(-30,-9,0,3),(-33,-40,180,3)],
                 [(-59,-9,24,9),(-47,-40,7,8),(14,-27,19,7,23)]),
 'rel_6140086': (21, [(-64,-47),(-53,-21),(-12,-6),(-73,-19)],
                 [(-54,-47,0,5),(-32,-41,180,4),(-39,-14,180,4)],
                 [(-77,-47,19,8),(-22,-6,13,8),(-19,-41,9,7)]),
 'rel_6140087': (19,[(-64,-12),(-14,-8),(-59,-56),(-8,-49,23)],
                 [(-43,-12,0,5),(-48,-55,180,5)],
                 [(-73,-12,15,12),(-24,-9,11,8),(-69,-55,14,12)]),
 'zijing_dorm_3': (42,[(13,-12),(54,-15),(20,-63),(68,-59)],
                   [(32,-13,0,4),(46,-62,180,4),(48,-39,90,3)],
                   [(65,-17,17,13),(30,-62,15,12),(49,-28,14,9)]),
}


def _dorm_roof(trim,bid,wall):
    angle,cores,plants,racks=_WINGS[bid]
    data=OSM_DATA[bid]
    fr=LocalFrame(data['outer'][0],math.radians(angle))
    z=FL6[6]+.14
    # Light service pipes set back from long edges. A continuous raised
    # maintenance screen projects over the outer edge of CT3/4 and ZJ2.
    for ef,inner in _iter_edges(data['outer'],data['holes']):
        if ef.L < 19:
            continue
        ef.box(trim,ef.L*.5,-.86,z+.23,ef.L-1.5,.12,.13,'ac_white')
        ef.box(trim,ef.L*.5,-1.11,z+.21,ef.L-1.5,.09,.09,'terracotta_trim')
        n=math.ceil(ef.L/5.5)
        for i in range(n):
            ef.box(trim,(i+.5)*ef.L/n,-1,z+.095,.16,.66,.19,'tile_grey')
        if not inner and bid in ('rel_6140061','rel_6140086','rel_6140087'):
            ef.box(trim,ef.L*.5,.82,z+1.00,ef.L,.13,.16,'louver_dark')
            for i in range(n*2):
                ef.box(trim,(i+.5)*ef.L/(2*n),.44,z+1.00,.12,.86,.15,'tile_grey')
    for pos in cores:
        f=_child(fr,*pos)
        f.box(trim,(0,0,z+1.46),(3.65,7.5,2.92),wall)
        f.box(trim,(0,0,z+2.99),(3.98,7.85,.16),'mullion_dark')
        f.box(trim,(1.835,.5,z+1.15),(.08,1.16,2.30),'louver_dark')
    for x,y,rot,count in plants:
        f=_child(fr,x,y,rot)
        _plant(_child(f,-2.6,0),trim,z,count)
        _tank(_child(f,3.9,0),trim,z)
        f.box(trim,(0,2.15,z+.17),(14,.19,.25),'ac_white')
        for t in (-1,1):
            f.box(trim,(t*6.75,0,z+.17),(.19,4.3,.25),'ac_white')
    for x,y,l,w,*ang in racks:
        _trellis(_child(fr,x,y,*ang),trim,z,l,w,max(4,round(l/2)+1))
    if not data['holes']:
        return
    beds,court={
        'rel_6140059': ([(12,47,24,8,0,5)],None),
        'rel_6140060': ([(-71,19,28,9,0,5),(-42,20,14,9,0,3)],None),
        'rel_6140061': ([(-35,-25,11,10,0,3),(-14,-24,12,7,15,3)],(-25,-25,0)),
        'rel_6140086': ([(-58,-34,17,8,0,4),(-31,-28,12,7,0,3)],(-44,-34,0)),
        'rel_6140087': ([(-56,-33,21,11,0,5),(-29,-33,18,10,0,5)],None),
    }[bid]
    _landscape(fr,trim,data['holes'][0],beds,court)


def _cast_inscription(fr, part, g, front, back, finish):
    """Extrude the survey triangles and close both outer contours and counters."""
    n = len(g['xz'])
    points = [fr.pt3(x, y, z) for y in (front, back) for x, z in g['xz']]
    faces = list(g['faces']) + [tuple(i+n for i in f) for f in g['faces']]
    for loop in g['loops']:
        faces.extend((i, j, j+n, i+n) for i, j in zip(loop, loop[1:]+loop[:1]))
    part.solid(points, faces, finish)


def _citong_boulder(model, fr, data):
    # Cut a blind pocket in the dressed face using exactly the boundary of each brushstroke.
    face, text = data['face'], data['citong']
    rim = face['loops'][0]
    stone = model.part('ND4_CT1_Granite')
    verts = [fr.pt3(x, -.39, z) for x, z in face['xz']]
    sides = list(face['faces'])
    index = {tuple(p):i for i,p in enumerate(face['xz'])}
    bottom = len(verts)
    verts.extend(fr.pt3(x, -.364, z) for x,z in text['xz'])
    sides.extend(tuple(i+bottom for i in f) for f in text['faces'])
    for loop in text['loops']:
        for i,j in zip(loop,loop[1:]+loop[:1]):
            sides.append((index[tuple(text['xz'][i])], index[tuple(text['xz'][j])], bottom+j, bottom+i))
    shoulder_start = len(sides)
    last = rim
    for depth, width, height, drift in [(-.357,1.34,1.06,-.038),(-.25,1.66,1.114,-.085),
                                        (-.06,1.91,1.169,-.124),(.19,1.78,1.149,-.155),
                                        (.37,1.46,1.039,-.143),(.454,1.01,.83,-.116)]:
        ring = []
        for i in rim:
            x,z = face['xz'][i]
            ring.append(len(verts))
            verts.append(fr.pt3(x*width+drift+.022*math.sin(8*z+depth),
                                depth+.018*math.cos(i*4+depth),1.19+(z-1.19)*height))
        for k,i in enumerate(last):
            sides.append((last[k-1],i,ring[k],ring[k-1]))
        last = ring
    sides.append(last)
    stone.solid(verts, sides, 'weathered_granite')
    ob = stone.finish()
    for polygon in list(ob.data.polygons)[shoulder_start:]:
        polygon.use_smooth = True
    _tag(ob, '04 | raked granite shoulder and recessed hand-traced inscription, 26 mm pockets')
    paint = model.part('ND4_CT1_Citong_Inlay')
    _cast_inscription(fr,paint,text,-.383,-.364,'vermillion')
    _tag(paint.finish(), '04 | 刺桐苑, vermilion inlay 7 mm below face')


def _round(fr,part,x,y,levels,mat,count=14):
    start = len(part.f)
    part.loft([[fr.pt3(x+rx*math.cos(i*math.tau/count),y+ry*math.sin(i*math.tau/count),z)
                for i in range(count)] for z,rx,ry in levels],mat)
    return range(start+2,len(part.f))


def _south_garden(model):
    data = json.loads(Path(__file__).with_name('north_dorms_ground_v4.json').read_text(encoding='utf8'))
    # Local +X follows the road, +Y points into the CT1 forecourt. Road centreline is at Y=-7.819.
    street = LocalFrame((259.55,92.50),math.atan2(-92.56,81.97))
    _citong_boulder(model,_child(street,0,0,-12),data)
    p = model.part('ND4_CT1_Garden')
    smooth = []
    def shrub(x,y,z,r):
        p0 = z+r*.12
        street.rod(p,(x,y,z),(x,y,p0+r*.64),.047,'bark',sides=8)
        for i in range(8):
            a = i*2.4
            u,v = .49*r*math.sin(a),.40*r*math.cos(a)
            h = p0+r*(.84+.18*math.sin(i*4.7))
            rad = r*(.55+.1*math.cos(i*2.8))
            smooth.extend(_round(street,p,x+u,y+v,[(h+rad*t,rad*s,rad*s) for t,s in
                [(-.89,.29),(-.43,.91),(.12,1),(.75,.72),(1,.21)]],
                ('palm_green','tea_leaf','hedge')[i%3],7))
    # Terrace and shallow turf slope, curbstones, granite paving with red border.
    street.box(p,(4.5,.69,-.054),(20.0,8.22,.108),'paving')
    street.box(p,(4.5,-3.52,-.042),(20,.20,.10),'terracotta_pave')
    p.loft([[street.pt3(x,y,z) for x,y in profile] for z,profile in [
        (.001,[(-5.5,-1.83),(3.05,-1.83),(3.05,3.6),(-5.5,3.6)]),
        (.12,[(-5.45,-1.81),(3.02,-1.81),(3.02,3.59),(-5.45,3.59)]),
        (.225,[(-5.21,-.84),(2.76,-.84),(2.76,3.35),(-5.21,3.35)])]],'lawn_green')
    for i in range(10):
        street.box(p,(-5.07+i*.855,-1.91,.07),(.848,.16,.14),'granite_grey')
    for x,y,r in [(-4.1,1,.62),(-3.1,1.5,.63),(-2.14,1.4,.58),(-1.21,1.4,.54),
                  (-.26,1.48,.52),(.71,1.4,.65),(1.66,1.31,.61),(2.24,.55,.52),(1.88,-.65,.46)]:
        shrub(x,y,.22,r)
    # Four open hinged lids above actual dark mouths, wider blue and yellow end bays.
    x = -3.55
    for w,col in zip((.64,.365,.365,.64),('bin_blue','bin_teal','bin_red','bin_amber')):
        u = x+w/2
        street.box(p,(u,-2.245,.084),(w-.008,.615,.168),'bin_housing')
        street.box(p,(u,-2.235,.554),(w-.012,.59,.772),'bin_housing')
        street.box(p,(u,-2.55,.55),(w-.07,.04,.712),col)
        street.box(p,(u,-2.24,.955),(w-.02,.605,.03),'louver_dark')
        street.box(p,(u,-2.24,.973),(w-.105,.465,.006),'ink_black')
        street.box(p,(x+.076,-2.58,.81),(.057,.02,.057),'grille_silver')
        street.rod(p,(x+.076,-2.59,.81),(x+.076,-2.602,.81),.026,'ink_black',sides=10)
        street.rod(p,(u,-1.96,.988),(u,-2.386,1.395),w-.022,'bin_housing',depth=.044)
        street.rod(p,(x+.018,-2.35,.971),(x+.018,-2.25,1.239),.02,'grille_silver',sides=6)
        x += w
    # Right-hand granite screen turns away from the gate, parallel to the street as in ref_01.
    wall = _child(street,10.83,4.60)
    wall.box(p,(0,0,.294),(5.89,.49,.588),'ct_cream')
    wall.box(p,(0,0,1.494),(5.8,.36,1.812),'ink_black')
    for i in range(5):
        wall.box(p,((i-2)*1.16,-.202,1.494),(1.153,.044,1.812),'polished_black')
    calligraphy = model.part('ND4_CT1_Yuxiu_Relief')
    _cast_inscription(wall,calligraphy,data['yuxiu'],-.303,-.224,'lacquer_red')
    _tag(calligraphy.finish(), '05 | 毓秀侨苑, traced dark red metal. Lower hook behind foliage inferred.')
    wall.box(p,(0,-.59,.048),(6.02,.68,.096),'tile_grey')
    for i in range(8):
        u = (i-3.5)*.752
        smooth.extend(_round(wall,p,u,-.61,[(.096,.158,.158),(.134,.18,.18),
            (.418,.219,.219),(.427,.239,.239),(.456,.239,.239)],'pot_terra',18))
        wall.rod(p,(u,-.61,.456),(u,-.61,.462),.418,'bark',sides=16)
        shrub(10.83+u,3.99,.458,.362+.024*math.cos(i*4))
    gate = _child(street,7.5,4.60,0.0)
    for u in (0,-4.46):
        gate.box(p,(u,0,1.158),(.566,.566,2.316),'tile_grey')
        for j in range(23):
            gate.box(p,(u,0,.05+.1*j),(.582,.582,.092),'brick_ash')
        for z,w,h,m in [(2.32,.68,.082,'ct_cream'),(2.42,.618,.118,'louver_dark'),
                        (2.513,.677,.068,'ct_cream'),(2.582,.245,.07,'mullion_dark')]:
            gate.box(p,(u,0,z),(w,w,h),m)
        smooth.extend(_round(gate,p,u,0,[(2.755+.144*math.sin(i*math.pi/12),
                       .144*math.cos(i*math.pi/12),.144*math.cos(i*math.pi/12))
                       for i in range(-5,6)],'lamp_warm',20))
    # Sliding red leaf parked on right, maintain a clear pedestrian opening.
    for j in range(15):
        u = -.353-j*.141
        gate.box(p,(u,0,1.12),(.033,.044,2.064),'gate_red')
        gate.rod(p,(u,0,2.152),(u,0,2.202),.048,'bronze_dark',sides=6)
    for z in (.118,.325,1.872,2.062):
        gate.box(p,(-1.34,-.043,z),(2.065,.042,.055),'gate_red')
    for u in (-2.361,-.319):
        gate.box(p,(u,0,1.092),(.052,.068,2.11),'bronze_dark')
    ob = p.finish()
    for i in smooth:
        ob.data.polygons[i].use_smooth = True
    _tag(ob,'04/05 | CT1 south garden, hinged sorting station, brick gate and granite screen. Survey fit, not RTK.')


def build_citong_zijing_6f(model, prefix, bid, num_key, zh_key, en_key, wall_mat, style,
                           entrance_target_xy, balcony_south=False, dark_tower=False, ct1_screen=False):
    body = model.part(f'{prefix}Body')
    trim = model.part(f'{prefix}Trim')
    signs = model.part(f'{prefix}Signs')

    outer_w = OSM_DATA[bid]['outer']
    holes_w = OSM_DATA[bid]['holes']

    # 1. Exact OSM watertight structural core (0.000m footprint error!)
    _extrude_poly_holes(body, outer_w, holes_w, 0.0, FL6[6], wall_mat)
    # Recessed waterproof roof deck slightly above top slab
    _extrude_poly_holes(trim, outer_w, holes_w, FL6[6], FL6[6] + 0.14, 'roof_buff' if bid in ('rel_6140059','rel_6140060','zijing_dorm_3') else 'roof_peach')

    # 2. Pick entrance edge closest to verified 8K SV entrance coordinate
    best_ef = None
    best_d = 1e9
    all_edges = list(_iter_edges(outer_w, holes_w))
    for ef, is_hole in all_edges:
        if is_hole or ef.L < 8.0:
            continue
        mx, my = ef.pt2(ef.L * 0.5, 0.0)
        d = math.hypot(mx + ORIGIN[0] - entrance_target_xy[0], my + ORIGIN[1] - entrance_target_xy[1])
        if d < best_d:
            best_d = d
            best_ef = ef

    # 3. Dress every exterior and courtyard edge
    for ef, is_hole in all_edges:
        edge_style = style
        # CT1 south courtyard-facing edge & courtyard inner faces have staggered cantilevered balconies (ref_01!)
        if balcony_south and (is_hole or (ef.ny < -0.70 and ef.L >= 25.0)):
            edge_style = 'ct_balcony'
        elif is_hole and style == 'ct_louver' and ef.ny < -0.5:
            edge_style = 'ct_balcony'
        _dress_6f_edge(body, trim, ef, wall_mat, edge_style, is_hole=is_hole)

    # 4. Mount 8K-verified entrance pavilion + real brushed-aluminum & ochre plaque
    if best_ef is not None:
        _add_ct_entrance_pavilion(body, trim, signs, best_ef, best_ef.L * 0.5, wall_mat,
                                  num_key, zh_key, en_key, has_dark_tower=dark_tower)

    if ct1_screen:
        _south_garden(model)

    # 6. Roof and courtyard survey, batch 2
    _dorm_roof(trim,bid,wall_mat)

    _tag(body.finish(bevel=0.018), SURVEY_CT_ZJ)
    _tag(trim.finish(bevel=0), SURVEY_CT_ZJ)
    _tag(signs.finish(bevel=0), SURVEY_SIGN)


# ==============================================================================
#  GROUP C: 莲苑 A/B/C 栋 (9 FLOORS = 29.2m + OPEN WHITE CONCRETE ROOF PERGOLA)
# ==============================================================================
FL9 = [0.0, 3.45, 6.67, 9.89, 13.11, 16.33, 19.55, 22.77, 25.99, 29.21]



def _add_slotted_balcony_box(body, trim, ef, lx, y_base, z0, bw_box, proj=0.88, wall_mat='ly_white'):
    """Build the iconic 莲苑 & 梅苑 projecting white concrete balcony box with a true rectangular
    cutout slot and 3 crisp horizontal stainless bars (verified ref_13/22/24/25!)."""
    bh = 1.08
    # Bottom sill bar, top parapet cap, left & right cheeks framing the true open slot!
    ef.box(trim, lx, y_base + proj * 0.5, z0 + 0.14, bw_box, proj, 0.28, wall_mat)
    ef.box(trim, lx, y_base + proj - 0.11, z0 + bh - 0.15, bw_box, 0.22, 0.30, wall_mat)
    ef.box(trim, lx - bw_box * 0.5 + 0.16, y_base + proj * 0.5, z0 + bh * 0.5, 0.32, proj, bh, wall_mat)
    ef.box(trim, lx + bw_box * 0.5 - 0.16, y_base + proj * 0.5, z0 + bh * 0.5, 0.32, proj, bh, wall_mat)
    # 2 crisp horizontal stainless steel bars inside the true cutout slot!
    slot_w = bw_box - 0.64
    for rj in range(2):
        ef.box(trim, lx, y_base + proj - 0.10, z0 + 0.44 + rj * 0.24, slot_w, 0.04, 0.04, 'grille_silver')


def _add_3x3_gable_vents(body, trim, ef, lx, z0, fh):
    """Build the iconic 莲苑 & 梅苑 3x3 pierced square ventilation grid on narrow gables (ref_13/24/25!)."""
    gw, gh = 1.92, 1.92
    gz = z0 + fh * 0.54
    ef.box(trim, lx, 0.04, gz, gw, 0.08, gh, 'recess_dark')
    for idx in range(4):
        off = -gw * 0.5 + idx * (gw / 3.0)
        ef.box(trim, lx + off, 0.18, gz, 0.20, 0.28, gh + 0.20, 'ly_white')
        ef.box(trim, lx, 0.18, gz + off, gw + 0.20, 0.28, 0.20, 'ly_white')


def build_lianyuan_slab(model, prefix, bid, add_sw_pavilion=False, add_ne_pavilion=False):
    """Build one 9-story 莲苑 modernist slab (A / B / C栋) aligned 100% to OSM rectangle."""
    body = model.part(f'{prefix}Body')
    trim = model.part(f'{prefix}Trim')
    signs = model.part(f'{prefix}Signs')

    outer_w = _ensure_ccw(OSM_DATA[bid]['outer'])
    # Compute exact local rectangle frame from OSM 4 corners
    # Identify the two long edges (~56-60m) and two short gables (~18m)
    # Find SE-facing long edge (outward normal has nx > 0, ny < 0)
    edges = list(_iter_edges(outer_w, []))
    se_ef = max((ef for ef, _ in edges if ef.L > 35.0), key=lambda e: e.nx - e.ny)
    nw_ef = min((ef for ef, _ in edges if ef.L > 35.0), key=lambda e: e.nx - e.ny)
    gables = [ef for ef, _ in edges if ef.L <= 35.0]
    sw_ef = min(gables, key=lambda e: e.pt2(e.L * 0.5, 0.0)[0])
    ne_ef = max(gables, key=lambda e: e.pt2(e.L * 0.5, 0.0)[0])

    # 1. Exact OSM watertight 9-story structural core
    _extrude_poly_holes(body, outer_w, [], 0.0, FL9[9], 'ly_white')
    _extrude_poly_holes(trim, outer_w, [], FL9[9], FL9[9] + 0.16, 'roof_buff')

    # 2. SE LONG FACADE: 9F Staggered Projecting White Slotted Balcony Boxes + 1F/2F Stainless Security Grilles (ref_13/22/24!)
    L = se_ef.L
    n_bays = max(8, int(round((L - 1.6) / 4.8)))
    bw = (L - 1.6) / n_bays
    # 1F & 2F full-height vertical stainless steel security bars (ref_22/24!)
    n_bars = max(14, int((L - 1.6) / 0.90))
    for k in range(n_bars):
        bx = 0.8 + (k + 0.5) * ((L - 1.6) / n_bars)
        se_ef.box(trim, bx, 0.72, 3.35, 0.04, 0.04, 6.45, 'grille_silver')

    for fl in range(9):
        z0 = FL9[fl]
        # Continuous crisp white floor slab projecting +0.85m
        se_ef.box(trim, L * 0.5, 0.42, z0 + 0.08, L, 0.86, 0.22, 'ly_white')
        for ib in range(n_bays):
            bx0 = 0.8 + ib * bw
            bxm = bx0 + bw * 0.5
            # Recessed dark jade-green sliding balcony door behind
            se_ef.box(trim, bxm, 0.08, z0 + 1.48, bw - 0.65, 0.12, 2.45, 'mullion_green')
            se_ef.box(trim, bxm, 0.10, z0 + 1.48, bw - 0.82, 0.06, 2.28, 'glazing')
            # Staggered projecting white slotted balcony box (on right half of even bays / left half of odd bays!)
            box_w = bw * 0.58
            rail_w = bw * 0.40
            if (ib + fl) % 2 == 0:
                xbox, xrail = bx0 + box_w * 0.5 + 0.06, bx0 + bw - rail_w * 0.5 - 0.06
            else:
                xrail, xbox = bx0 + rail_w * 0.5 + 0.06, bx0 + bw - box_w * 0.5 - 0.06
            _add_slotted_balcony_box(body, trim, se_ef, xbox, 0.46, z0, box_w, proj=0.84, wall_mat='ly_white')
            # Vertical-picket stainless railing beside the slotted box
            se_ef.box(trim, xrail, 0.84, z0 + 1.02, rail_w, 0.045, 0.045, 'grille_silver')
            se_ef.box(trim, xrail, 0.84, z0 + 0.24, rail_w, 0.045, 0.045, 'grille_silver')
            for pk in range(3):
                px = xrail - rail_w * 0.34 + pk * (rail_w * 0.68 / 2.0)
                se_ef.box(trim, px, 0.84, z0 + 0.63, 0.035, 0.035, 0.78, 'grille_silver')
    # Top 9F roof slab cantilever
    se_ef.box(body, L * 0.5, 0.42, FL9[9] - 0.10, L, 0.86, 0.24, 'ly_white')

    # 3. NW LONG FACADE: Crisp modern white horizontal slabs, paired dark windows, grey spandrels & AC niches
    Lnw = nw_ef.L
    nb_nw = max(8, int(round((Lnw - 1.6) / 5.2)))
    bw_nw = (Lnw - 1.6) / nb_nw
    for fl in range(9):
        z0 = FL9[fl]
        nw_ef.box(body, Lnw * 0.5, 0.10, z0 + 0.10, Lnw, 0.22, 0.22, 'ly_white')
        for ib in range(nb_nw):
            bx0 = 0.8 + ib * bw_nw
            xw = bx0 + bw_nw * 0.42
            xac = bx0 + bw_nw * 0.84
            nw_ef.box(trim, xw, 0.08, z0 + 0.45, bw_nw * 0.64, 0.12, 0.72, 'tile_grey')
            nw_ef.box(trim, xw, 0.10, z0 + 1.82, bw_nw * 0.64, 0.14, 1.72, 'mullion_green')
            nw_ef.box(trim, xw, 0.12, z0 + 1.82, bw_nw * 0.58, 0.06, 1.56, 'glazing')
            nw_ef.box(trim, xac, 0.14, z0 + 0.92, 0.78, 0.28, 0.54, 'ac_white')

    # 4. SW & NE NARROW GABLES: Iconic 3x3 Pierced Square Ventilation Grids stacked on all 9 floors (ref_13/24!)
    for gef in (sw_ef, ne_ef):
        for fl in range(9):
            z0 = FL9[fl]
            gef.box(trim, gef.L * 0.5, 0.04, z0 + 0.06, gef.L, 0.08, 0.10, 'tile_grey')
            _add_3x3_gable_vents(body, trim, gef, gef.L * 0.45, z0, FL9[fl + 1] - z0)

    # 5. White perimeter beams and open gable trellis (ref_24 and #035).
    # Two long perimeter beam frames + rhythmic cross-ribs spanning the slab width!
    cx_w = sum(p[0] for p in outer_w) / 4.0
    cy_w = sum(p[1] for p in outer_w) / 4.0
    slab_yaw = math.atan2(se_ef.ty, se_ef.tx)
    fr_r = LocalFrame((cx_w, cy_w), slab_yaw)
    sl_L = se_ef.L
    sl_W = sw_ef.L
    # #032/#035/#046. The canopy is concentrated at the NE end.
    z = FL9[9]+.16
    for ef,_ in edges:
        ef.box(trim,ef.L*.5,-.15,z+.42,ef.L,.30,.84,'ly_white')
        ef.box(trim,ef.L*.5,-.15,z+.88,ef.L,.33,.09,'tile_grey')
    for s in (-1,1):
        sy=s*(sl_W*.5-1.35)
        fr_r.box(trim,(0,sy,z+2.57),(sl_L-2,.42,.45),'ly_white')
        for t in (-.47,-.24,0,.23,.47):
            fr_r.box(trim,(sl_L*t,sy,z+1.29),(.42,.42,2.58),'ly_white')
    _trellis(_child(fr_r,sl_L*.5-6.25,0),trim,z,10,sl_W-2.5,
             6 if bid=='zijing_dorm_1' else 8,'ly_white',2.8)
    # Dark stair cap + raised service terrace at the southwest end.
    fr_r.box(trim,(sl_L*.5-13,0,z+1.21),(3.8,sl_W-2.8,2.42),'ly_white')
    fr_r.box(trim,(sl_L*.5-13,0,z+2.52),(4.0,sl_W-2.6,.22),'recess_dark')
    bank=_child(fr_r,-sl_L*.5+8.7,0)
    bank.box(trim,(0,0,z+1.22),(13.6,sl_W-2.9,2.44),'ly_white')
    bank.box(trim,(0,0,z+2.5),(14,sl_W-2.5,.16),'roof_deck')
    _tank(_child(bank,-.75,-2.6),trim,z+2.58,5.7)
    _tank(_child(bank,-.75,2.2),trim,z+2.58,5.7)
    _plant(_child(bank,4.25,0,90),trim,z+2.58,5)
    for r in range(3):
        y=(r-1)*4.12
        for i in range(10):
            x=-10.5+i*2.27
            xy=[(x-1.09,y-1.74),(x+1.09,y-1.74),(x+1.09,y+1.74),(x-1.09,y+1.74)]
            fr_r.prism(trim,xy,[z+.23]*2+[z+1.08]*2,[z+.36]*2+[z+1.21]*2,'solar_blue')
            fr_r.box(trim,(x,y+1.59,z+.55),(.10,.12,1.1),'grille_silver')
        for dy,h in [(-1.69,.19),(1.64,1.08)]:
            fr_r.box(trim,(-.28,y+dy,z+h),(22.9,.18,.18),'ac_white')

    # 6. VERIFIED 2-STORY CRISP WHITE ENTRANCE PAVILION + 「莲苑」 PLAQUE (ref_14 & ref_24!)
    def _build_ly_pavilion(gef, sign_face_out=True):
        # 2F white rectangular pavilion projecting +8.2m beyond SW or NE gable (height 7.65m)
        # Built with TRUE 1.1m-deep recessed 1F lobby & deep 2F ribbon window surround so shade reveals crisp depth!
        pw, pd, ph = 11.8, 8.2, 7.65
        lx_c = gef.L * 0.52
        # Main recessed core (depth pd - 1.0m) + flanking front piers + upper 2F fascia beam
        gef.box(body, lx_c, (pd - 1.0) * 0.5, ph * 0.5, pw, pd - 1.0, ph, 'ly_white')
        gef.box(body, lx_c - pw * 0.5 + 0.95, pd - 0.5, ph * 0.5, 1.9, 1.0, ph, 'ly_white')
        gef.box(body, lx_c + pw * 0.5 - 0.95, pd - 0.5, ph * 0.5, 1.9, 1.0, ph, 'ly_white')
        gef.box(body, lx_c, pd - 0.5, 6.72, pw, 1.0, 1.86, 'ly_white')
        # Crisp roof parapet coping trim around 2F entrance pavilion
        gef.box(trim, lx_c, pd * 0.5, ph + 0.06, pw + 0.16, pd + 0.16, 0.12, 'tile_grey')
        # Crisp cantilevered 1F entrance canopy (+1.65m beyond front face!)
        gef.box(body, lx_c, pd + 0.72, 3.65, pw + 0.2, 1.65, 0.62, 'ly_white')
        # 3 granite entrance steps + stainless wheelchair ramp
        for st in range(3):
            gef.box(body, lx_c - 1.0, pd + 0.35 + st * 0.38, 0.36 - st * 0.11, 7.4, 0.40, 0.14, 'granite_grey')
        gef.box(trim, lx_c + 3.4, pd + 1.15, 0.92, 3.6, 0.05, 0.05, 'grille_silver')
        # 1F recessed 6-leaf jade-green glazed entrance doors (at pd - 0.92!)
        gef.box(trim, lx_c - 0.4, pd - 0.88, 1.85, 7.8, 0.16, 2.95, 'mullion_green')
        gef.box(trim, lx_c - 0.4, pd - 0.85, 1.85, 7.4, 0.06, 2.75, 'glazing')
        for mk in range(7):
            gef.box(trim, lx_c - 4.1 + mk * (7.4 / 6.0), pd - 0.80, 1.85, 0.09, 0.18, 2.90, 'mullion_green')
        # 2F deep recessed purple-tinted jade-green ribbon window + crisp projecting concrete sill (exact ref_14/24!)
        gef.box(body, lx_c, pd + 0.10, 4.12, pw - 0.8, 0.36, 0.16, 'ly_white')
        gef.box(trim, lx_c, pd - 0.68, 5.05, pw - 2.2, 0.18, 1.72, 'mullion_green')
        gef.box(trim, lx_c, pd - 0.65, 5.05, pw - 2.5, 0.06, 1.56, 'glazing_purple')
        for mk in range(6):
            gef.box(trim, lx_c - (pw - 2.5) * 0.5 + mk * ((pw - 2.5) / 5.0), pd - 0.60, 5.05, 0.08, 0.18, 1.70, 'mullion_green')
        # Brushed-aluminum + ochre 「莲苑」 plaque centered on upper 2F fascia (z = 6.72m)!
        if sign_face_out:
            _add_campus_plaque(signs, gef, lx_c - 0.8, pd, 6.72, None, 'zh_lianyuan', 'en_lianyuan', w=1.28, h=1.48)

    if add_sw_pavilion:
        _build_ly_pavilion(sw_ef, sign_face_out=True)
    if add_ne_pavilion:
        _build_ly_pavilion(ne_ef, sign_face_out=True)

    _tag(body.finish(bevel=0.018), SURVEY_LY_MY)
    _tag(trim.finish(bevel=0), SURVEY_LY_MY)
    _tag(signs.finish(bevel=0), SURVEY_SIGN)


# ==============================================================================
#  GROUP D: 梅苑学生公寓 (10 FLOORS = 32.4m + 2F CURVED/CHAMFERED LOUVERED PODIUM)
# ==============================================================================
FL10 = [0.0, 3.60, 6.80, 10.00, 13.20, 16.40, 19.60, 22.80, 26.00, 29.20, 32.40]



def build_meiyuan_10f(model):
    """Build 梅苑学生公寓 (rel_6140125): 10-story double-courtyard figure-8 complex with
    2F sweeping louvered entrance podium, 「梅苑」 plaque, staggered slotted balcony boxes & 3x3 gable vents."""
    body = model.part('ND4_MY_Body')
    trim = model.part('ND4_MY_Trim')
    signs = model.part('ND4_MY_Signs')

    outer_w = OSM_DATA['rel_6140125']['outer']
    holes_w = OSM_DATA['rel_6140125']['holes']

    # #035, #091–092, #122 and #139: the transverse links are ONLY
    # two floors high. Keep both OSM holes intact on the podium.
    podium=7.60
    _extrude_poly_holes(body,outer_w,holes_w,0,podium,'ly_white')
    _extrude_poly_holes(trim,outer_w,holes_w,podium,podium+.12,'roof_buff')
    o=outer_w
    a,b=holes_w
    wings=[
        [o[5],o[6],o[7],o[8],o[9],b[4],b[5]],
        [b[0],b[1],b[2],o[12],o[13],o[14],a[5],a[0]],
        [a[1],a[2],a[3],o[0],o[1],o[2]],
    ]
    z=FL10[10]+.16
    for wing in wings:
        _extrude_poly_holes(body,wing,[],podium,FL10[10],'ly_white')
        _extrude_poly_holes(trim,wing,[],FL10[10],z,'roof_buff')
    all_edges=list(_iter_edges(outer_w,holes_w))
    # Find east entrance edge closest to MY_E station (228, 506) -> edge around mid=(208, 510)
    east_podium_ef = None
    best_de = 1e9
    for ef, is_hole in all_edges:
        if is_hole or ef.L < 14.0:
            continue
        mx, my = ef.pt2(ef.L * 0.5, 0.0)
        d = math.hypot(mx + ORIGIN[0] - 210.0, my + ORIGIN[1] - 508.0)
        if d < best_de:
            best_de = d
            east_podium_ef = ef

    for ef, is_hole in all_edges:
        L = ef.L
        if L < 5.0:
            continue
        # 1F–2F Sweeping White Podium Band along major outer facades (ref_16/17/23!)
        if not is_hole and L >= 18.0:
            pod_d = 1.65
            # 1F deep recessed dark-framed storefront & lobby glazing under cantilevered 2F soffit!
            ef.box(body, L * 0.5, pod_d * 0.5, 3.65, L, pod_d, 0.42, 'ly_white')
            ef.box(body, L * 0.5, pod_d * 0.5, 7.15, L, pod_d, 0.92, 'ly_white')
            # 2F continuous horizontal dark-charcoal aluminum louver sunshade band (signature ref_16/23!)
            ef.box(trim, L * 0.5, pod_d * 0.65, 5.25, L - 1.2, 0.28, 2.35, 'recess_dark')
            for lj in range(6):
                ef.box(trim, L * 0.5, pod_d - 0.04, 4.18 + lj * 0.42, L - 1.0, 0.08, 0.07, 'louver_dark')
            # Vertical louver mullions every ~3.8m
            n_lm = max(3, int(L / 4.2))
            for mk in range(n_lm + 1):
                mx = 0.6 + mk * ((L - 1.2) / n_lm)
                ef.box(trim, mx, pod_d - 0.06, 5.25, 0.08, 0.14, 2.45, 'louver_dark')
                # 1F storefront pier & dark glazing
                if mk < n_lm:
                    gx = mx + 0.5 * ((L - 1.2) / n_lm)
                    ef.box(trim, gx, 0.25, 1.85, (L - 1.2) / n_lm - 0.55, 0.14, 2.95, 'mullion_dark')
                    ef.box(trim, gx, 0.27, 1.85, (L - 1.2) / n_lm - 0.72, 0.06, 2.78, 'glazing')
                    # Exposed 1F white concrete soffit beams (ref_17!)
                    ef.box(body, mx, pod_d * 0.48, 3.32, 0.34, pod_d, 0.32, 'ly_white')
        else:
            # Courtyard 1F dark horizontal security louver band
            ef.box(trim, L * 0.5, 0.10, 1.80, L - 0.8, 0.16, 2.85, 'louver_dark')

    # Only the longitudinal residential bars rise above the podium.
    for ef,_ in (e for wing in wings for e in _iter_edges(wing,[])):
        L=ef.L
        ef.box(trim,L*.5,-.12,z+.40,L,.26,.80,'ly_white')
        ef.box(trim,L*.5,-.12,z+.86,L,.28,.12,'tile_grey')
        if L<15:
            if L>6:
                for fl in range(2,10):
                    _add_3x3_gable_vents(body,trim,ef,L*.46,FL10[fl],FL10[fl+1]-FL10[fl])
            continue
        # 3F–10F residential balconies on the three independently capped bars.
        n_bays=max(3,round((L-1.8)/4.65))
        bw=(L-1.8)/n_bays
        for fl in range(2,10):
            z0 = FL10[fl]
            ef.box(body, L * 0.5, 0.38, z0 + 0.08, L, 0.78, 0.22, 'ly_white')
            for ib in range(n_bays):
                bx0 = 0.9 + ib * bw
                bxm = bx0 + bw * 0.5
                ef.box(trim, bxm, 0.08, z0 + 1.48, bw - 0.68, 0.12, 2.42, 'mullion_dark')
                ef.box(trim, bxm, 0.10, z0 + 1.48, bw - 0.86, 0.06, 2.24, 'glazing')
                box_w = bw * 0.56
                rail_w = bw * 0.42
                if (ib + fl) % 2 == 0:
                    xbox, xrail = bx0 + box_w * 0.5 + 0.06, bx0 + bw - rail_w * 0.5 - 0.06
                else:
                    xrail, xbox = bx0 + rail_w * 0.5 + 0.06, bx0 + bw - box_w * 0.5 - 0.06
                _add_slotted_balcony_box(body, trim, ef, xbox, 0.42, z0, box_w, proj=0.80, wall_mat='ly_white')
                # Dark horizontal railings beside slotted box (ref_23/25!)
                for rj in range(3):
                    ef.box(trim, xrail, 0.80, z0 + 0.34 + rj * 0.30, rail_w, 0.04, 0.04, 'louver_dark')

    # 3. East Entrance 2F Chamfered Pavilion Projection + Real 「梅苑」 Plaque (ref_16_meiyuan_east_overview_8k.png!)
    if east_podium_ef is not None:
        lx = east_podium_ef.L * 0.5
        # Chamfered projecting 2F lobby pavilion (+5.0m proud!) with crisp horizontal louver band & deep 1F lobby!
        east_podium_ef.box(body, lx, 3.2, 3.80, 14.8, 3.8, 0.52, 'ly_white')
        east_podium_ef.box(body, lx, 3.2, 7.25, 14.8, 3.8, 1.55, 'ly_white')
        # Flanking side return walls for 2F louver recess
        east_podium_ef.box(body, lx - 7.1, 3.2, 5.25, 0.65, 3.8, 2.50, 'ly_white')
        east_podium_ef.box(body, lx + 7.1, 3.2, 5.25, 0.65, 3.8, 2.50, 'ly_white')
        east_podium_ef.box(trim, lx, 4.70, 5.25, 13.6, 0.24, 2.38, 'recess_dark')
        for lj in range(7):
            east_podium_ef.box(trim, lx, 5.14, 4.18 + lj * 0.35, 13.8, 0.14, 0.08, 'louver_dark')
        for mk in range(5):
            east_podium_ef.box(trim, lx - 6.6 + mk * 3.3, 5.06, 5.25, 0.10, 0.22, 2.42, 'louver_dark')
        # 1F deep recessed 6-leaf glazed entrance doors + soffit beams + granite steps + stainless ramp
        east_podium_ef.box(body, lx - 6.8, 2.8, 1.80, 1.2, 3.2, 3.60, 'ly_white')
        east_podium_ef.box(body, lx + 6.8, 2.8, 1.80, 1.2, 3.2, 3.60, 'ly_white')
        east_podium_ef.box(trim, lx - 1.2, 2.2, 1.85, 8.2, 0.16, 3.05, 'mullion_dark')
        east_podium_ef.box(trim, lx - 1.2, 2.24, 1.85, 7.8, 0.06, 2.88, 'glazing')
        for mk in range(7):
            east_podium_ef.box(trim, lx - 5.1 + mk * 1.30, 2.30, 1.85, 0.09, 0.18, 3.00, 'mullion_dark')
        for st in range(4):
            east_podium_ef.box(body, lx - 1.2, 4.7 + st * 0.40, 0.42 - st * 0.10, 8.6, 0.42, 0.14, 'granite_grey')
        east_podium_ef.box(trim, lx + 4.4, 5.2, 0.95, 4.6, 0.06, 0.06, 'grille_silver')
        # Real brushed-aluminum + golden-ochre 「梅苑」 plaque mounted proudly on 2F fascia (exact ref_16!)
        _add_campus_plaque(signs, east_podium_ef, lx - 3.6, 5.10, 7.22, None, 'zh_meiyuan', 'en_meiyuan', w=1.36, h=1.54)

    for ef,inner in all_edges:
        ef.box(trim,ef.L*.5,-.11,podium+.42,ef.L,.26,.74,'ly_white')
        ef.box(trim,ef.L*.5,-.11,podium+.84,ef.L,.29,.10,'tile_grey')
        if inner and ef.L>13:
            for fl in (0,1):
                for i in range(int(ef.L/4)):
                    ef.box(trim,2+4*i,.25,2.05+3.4*fl,3.6,.15,2.42,'glazing')
                    ef.box(trim,2+4*i,.35,2.05+3.4*fl,.11,.09,2.45,'mullion_dark')

    # Three dark-topped lift overruns near the eastern end, individual
    # heat-pump sets, a small stair hood, and perimeter utility runs.
    for wing in wings:
        edge=max((ef for ef,_ in _iter_edges(wing,[])),key=lambda e:e.L)
        if edge.tx<0:
            u,v=edge.pt2(edge.L,-5.65)
            ang=edge.yaw+math.pi
        else:
            u,v=edge.pt2(0,-5.65)
            ang=edge.yaw
        f=LocalFrame((ORIGIN[0]+u,ORIGIN[1]+v),ang)
        for dx in (1.45,3.15):
            f.box(trim,(edge.L*.49,dx,z+.14),(edge.L-2,.13,.16),'ac_white')
        _plant(_child(f,edge.L*.54,-.6),trim,z,4)
        _tank(_child(f,edge.L*.37,0),trim,z)
        for t,w,d,h in [(.15,4.5,6.2,2.65),(.80,7.7,9.6,3.95)]:
            u=edge.L*t
            f.box(trim,(u,0,z+h*.5),(w,d,h),'ly_white')
            f.box(trim,(u,0,z+h+.10),(w+.25,d+.25,.20),'mullion_dark')
            f.box(trim,(u,-d*.5,z+1.22),(1.15,.15,2.44),'louver_dark')
            for j in range(3):
                f.box(trim,(u+w*.5,.45*j,z+h-.97),(.08,.20,1.2),'mullion_dark')
        _trellis(_child(f,edge.L*.95,0),trim,z,4.0,8.5,4,'ly_white',2.23)
    # The southwest service spine and the two hard-paved courts in #035.
    my=LocalFrame(o[0],math.radians(43))
    _plant(_child(my,-71,58),trim,podium+.12,6)
    for x in (-103,-83,-55,-29):
        my.box(trim,(x,58,podium+1.38),(4,3,2.63),'ly_white')
        my.box(trim,(x,58,podium+2.77),(4.18,3.2,.17),'mullion_dark')
    for hole,x in [(a,-31),(b,-76)]:
        _landscape(my,trim,hole,[(x+5,21,9,3,0,2),(x-7,44,9,3,0,2)],plain=True)
        f=_child(my,x-4,33,-60)
        for j in range(8):
            f.box(trim,((j-3.5)*1.37,0,3.26),(1.33,3.45,.17),'roof_buff')
        for i in (-5,0,5):
            for j in (-1.5,1.5):
                f.box(trim,(i,j,1.6),(.13,.13,3.2),'mullion_dark')

    _tag(body.finish(bevel=0.018), SURVEY_LY_MY)
    _tag(trim.finish(bevel=0), SURVEY_LY_MY)
    _tag(signs.finish(bevel=0), SURVEY_SIGN)


# ==============================================================================
#  GROUP E: 紫荆一餐厅 (ZC1) & 紫荆二餐厅 (ZC2, 含1F紫荆三餐厅)
# ==============================================================================
def _gallery_steps(f,p,length,side):
    # X increases uphill. Intermediate landing breaks the 28 risers.
    run=(length-2.0)/2
    for flight in range(2):
        x0=-length+flight*(run+2.0)
        base=.04+flight*2.59
        for j in range(14):
            top=base+(j+1)*2.59/14
            f.box(p,(x0+(j+.5)*run/14,0,top*.5),(run/14,5.24,top),'terracotta_pave')
        for j in range(7):
            a,b=j/7,(j+1)/7
            def section(t):
                x=x0+run*t
                y=side*(2.54+.24*math.sin(math.pi*(x+length)/length))
                z=base+2.59*t
                return [f.pt3(x,y+dy,z+dz) for dy,dz in
                        [(-.15,-.21),(.15,-.21),(.15,1.05),(-.15,1.05)]]
            sa,sb=section(a),section(b)
            p.loft([sa,sb],'canteen_ochre')
            p.rod(sa[-1],sb[-1],.09,'grille_silver',6)
    f.box(p,(-length/2,0,1.315),(2,5.24,2.63),'terracotta_pave')
    f.box(p,(-length/2,side*2.77,3.02),(2.03,.30,1.32),'canteen_ochre')
    f.box(p,(-length/2,side*2.77,3.72),(2.03,.34,.09),'grille_silver')


def _build_zijing_canteen_1(model):
    """Build 紫荆一餐厅 (zijing_canteen_1):
    - Sweeping curved/ramped golden-ochre terracotta-panel front arch portal (ref_19, ref_sign_zc1_8k!)
    - Crisp white cantilevered upper curved roof fascia with horizontal slot & bold maroon 「紫荆一餐厅」 (ref_sign_zc1_title_8k!)
    - 1F dark-grey tile recessed storefront/cafe colonnade + red-brick terrace paving
    - NW 2F modern white dining volume + six open rails on the raised deck (batch 2 #118)."""
    body = model.part('ND4_ZC1_Body')
    trim = model.part('ND4_ZC1_Trim')
    signs = model.part('ND4_ZC1_Signs')

    outer_w = _ensure_ccw(OSM_DATA['zijing_canteen_1']['outer'])
    edges = list(_iter_edges(outer_w, []))
    # SE front edge faces station ZC1_SE (95.6, 321.9) -> longest edge with ny < 0
    se_ef = max(edges, key=lambda pair: pair[0].nx - pair[0].ny)[0]
    cx = sum(p[0] for p in outer_w) / 4.0
    cy = sum(p[1] for p in outer_w) / 4.0
    yaw = math.atan2(se_ef.ty, se_ef.tx)
    fr = LocalFrame((cx, cy), yaw)

    # Rear stepped waterproof deck (#115–118), twin round vessels and
    # narrow return pipe following the step. The terrace keeps the OSM ring.
    _extrude_poly_holes(body,outer_w,[],0,.42,'terracotta_pave')
    rear=[(-26,-4.7),(25.4,-4.7),(25.4,19),(19,19),(19,24),(12,24),
          (12,28),(-22,28),(-22,21),(-26,21)]
    fr.prism(body,rear,0,9.96,'canteen_white')
    fr.prism(trim,rear,9.96,10.14,'bitumen')
    for (x,y),(u,v) in zip(rear,rear[1:]+rear[:1]):
        fr.rod(trim,(x,y,10.41),(u,v,10.41),.28,'canteen_white',depth=.9)
        fr.rod(trim,(x,y,10.91),(u,v,10.91),.35,'tile_grey',depth=.12)
    for x in (4,6.25):
        fr.rod(trim,(x,26,10.13),(x,26,11.85),1.91,'ac_white',16)
        for h in (10.44,11.52):
            fr.rod(trim,(x,26,h),(x,26,h+.09),1.97,'grille_silver',16)
        fr.rod(trim,(x,26,11.85),(x,26,12.05),.66,'grille_silver',10)
    for z in (2.54,7.16):
        for x in range(-19,12,5):
            fr.box(trim,(x,28.04,z),(4.5,.13,2.92),'mullion_dark')
            fr.box(trim,(x,28.12,z),(4.23,.06,2.68),'glazing')
        for y in (-2,3,8,13,18):
            fr.box(trim,(-26.03,y,z),(.16,4.48,2.84),'mullion_dark')
            fr.box(trim,(-26.13,y,z),(.08,4.25,2.62),'glazing')
    # Deep white overhang and a continuous slot at the sign end.
    fr.box(body,(-.30,-9.45,11.3),(51.4,10.3,2.3),'canteen_white')
    fr.box(body,(-.30,-9.45,9.20),(51.4,10.3,.67),'canteen_white')
    fr.box(trim,(-.30,-8.40,9.84),(51.2,8.1,.66),'recess_dark')
    fr.box(trim,(-.30,-9.45,12.51),(51.3,10.18,.13),'bitumen')
    for x in (-24,-16,-8,0,8,16,24):
        fr.box(body,(x,-12.6,4.63),(.65,.65,8.65),'canteen_white')
    fr.glyph(signs, 'zh_zc1', (-12.5, -14.62, 11.32), 1.36, 0.12, 'sign_maroon', facing='-y')
    # #118 shows open dark bays between the six rails, not solid blue plates.
    for j in range(6):
        y=-12.6+j*1.47
        fr.box(trim,(-2.8,y,12.84),(40.6,.28,.52),'tile_grey')
        fr.box(trim,(-2.8,y,13.12),(40.6,.18,.08),'grille_silver')
    for i in range(6):
        fr.box(trim,(-23+i*8.08,-8.93,12.90),(.29,7.95,.66),'tile_grey')
    for x,y in [(-3,-7),(10,-11)]:
        fr.box(trim,(x,y,13.19),(1.15,.90,1.32),'mullion_dark')
        fr.box(trim,(x,y,13.88),(1.32,.97,.12),'terracotta_trim')
    for a,b in [((-16,27,10.4),(-16,-4,10.4)),((-16,-4,10.4),(-16,-4,13.4)),
                ((-16,-4,13.4),(-1,-4,13.4)),((-1,-4,13.4),(-1,-14,13.4)),
                ((-1,-14,13.4),(21,-14,13.4))]:
        fr.rod(trim,a,b,.16,'sign_ochre',6)
    # Two levels of connected mechanical plant at the inside corner.
    for x,y,w,d,h,mat in [(21.5,-6.2,7.85,16,13.52,'terracotta_trim'),
                          (28.6,-5.6,6.44,13.1,12.86,'canteen_white')]:
        fr.box(trim,(x,y,(h+9.85)*.5),(w,d,h-9.85),mat)
        fr.box(trim,(x,y,h+.07),(w+.16,d+.16,.16),'tile_grey')
        for j in range(5):
            fr.box(trim,(x+(j-2)*1.14,y-d*.5,h-1.18),(.85,.10,1.70),'louver_dark')
    _plant(_child(fr,21.45,-3.68,90),trim,13.67,5,1.50,True)
    for x in (26.93,30.05):
        _plant(_child(fr,x,-5.15,90),trim,13.01,6,1.65,True)
    for x in (18.4,24.46,31.33):
        fr.rod(trim,(x,-.32,12.84),(x,-.32,15.9),.41,'grille_silver',8)
        fr.rod(trim,(x,-.32,15.87),(x,-.32,16.14),.74,'louver_dark',8)
    for k in range(3):
        x=19.1+3.32*k
        fr.box(trim,(x,-5.92,13.95),(.14,13.08,.15),'grille_silver')
        for y in (-11.5,-6.2,-1.2):
            fr.box(trim,(x,y,13.46),(.13,.14,.98),'grille_silver')
    for x in (-20,-8,5,14):
        fr.box(trim,(x,7,10.157),(.056,21.6,.036),'tile_grey')
    for y in (2,12,18):
        fr.box(trim,(-.1,y,10.16),(50.5,.054,.041),'louver_dark')
    # Light cage, exhaust risers and collection lines link the roof levels.
    for x in (20.3,23.5,29.2):
        for y in (-11,-8,-5,-2):
            fr.box(trim,(x,y,13.24),(.11,.12,.98),'grille_silver')
        fr.rod(trim,(x,-11.6,13.72),(x,.52,13.72),.12,'ac_white',6)
    for x in (17.92,24.98):
        for h in range(8):
            fr.box(trim,(x,-14.31,10.55+.36*h),(.58,.12,.075),'grille_silver')
        for dx in (-.3,.3):
            fr.box(trim,(x+dx,-14.3,11.8),(.07,.15,3.6),'grille_silver')
    # Shopfronts below the accessible gallery. Two perpendicular runs are
    # set out from the same corner in the ZC1 coordinate frame.
    for x in range(-23,23,5):
        fr.box(trim,(x,-4.73,2.53),(4.87,.14,3.85),'tile_grey')
        fr.box(trim,(x,-4.83,2.50),(4.39,.08,3.63),'glazing')
        for dx in (-1.9,0,1.9):
            fr.box(trim,(x+dx,-4.9,2.52),(.09,.12,3.68),'mullion_dark')
        fr.box(trim,(x,-4.80,6.99),(4.7,.18,3.33),'glazing')
    # Recessed dining concourse and the three shop bays below the gallery.
    fr.box(trim,(-.3,-9.62,4.91),(51.35,9.90,.47),'canteen_white')
    fr.box(trim,(-.3,-9.62,5.172),(51.35,9.90,.078),'terracotta_pave')
    fr.box(trim,(3.86,-14.62,2.51),(31.2,.45,4.33),'tile_grey')
    for k in range(6):
        x=-9+k*5.14
        fr.box(trim,(x,-14.89,2.22),(4.86,.16,3.48),'mullion_dark')
        fr.box(trim,(x,-15.00,2.18),(4.57,.08,3.12),'glazing')
        for dx in (-1.18,0,1.18):
            fr.box(trim,(x+dx,-15.09,2.18),(.09,.12,3.18),'grille_silver')
        fr.box(trim,(x,-15.14,4.10),(4.96,.31,.62),'terracotta_trim')
    fr.box(trim,(4.3,-17.24,.18),(32.9,5.12,.36),'terracotta_pave')
    for i in range(2):
        fr.box(trim,(4.3,-20.00-i*.36,.125-i*.067),(32.9,.36,.25-i*.134),'terracotta_pave')
    # Upper landing guard and soffit at the start of the arch.
    fr.box(trim,(-19.2,-14.48,5.67),(13.6,.14,.91),'canteen_white')
    fr.box(trim,(-19.2,-14.48,6.17),(13.65,.18,.09),'grille_silver')
    fr.box(trim,(-25.88,-9.55,5.68),(.18,9.92,.95),'canteen_white')
    # Header, brick walking surface and bowed ochre balustrade around the bend.
    f,length=_child(fr,20.5,-17.16),32.9
    f.box(trim,(-length*.5,0,4.87),(length,5.25,.50),'canteen_ochre')
    f.box(trim,(-length*.5,0,5.17),(length,5.26,.10),'terracotta_pave')
    for x in (-length+.68,-length*.66,-length*.34,-.30):
        f.box(body,(x,-2.2,2.44),(.73,.77,4.82),'canteen_ochre')
    for k in range(6):
        x1,x2=-length*k/6,-length*(k+1)/6
        a,b=-2.56-.17*math.sin(k*math.pi/6),-2.56-.17*math.sin((k+1)*math.pi/6)
        f.rod(trim,(x1,a,5.36),(x2,b,5.36),.23,'canteen_ochre',depth=1.49)
        f.rod(trim,(x1,a,6.16),(x2,b,6.16),.25,'grille_silver',depth=.105)
    fr.box(trim,(22.99,-17.12,4.86),(5.0,5.26,.52),'canteen_ochre')
    fr.box(trim,(22.99,-17.12,5.165),(5.0,5.26,.11),'terracotta_pave')
    # Paired flights, half landing and curved cheek on each side (#114).
    _gallery_steps(_child(fr,-12.4,-17.16),trim,15.2,-1)
    _gallery_steps(_child(fr,22.90,-31.08,90),trim,11.8,1)

    _tag(body.finish(bevel=0.018), SURVEY_CANTEEN)
    _tag(trim.finish(bevel=0), SURVEY_CANTEEN)
    _tag(signs.finish(bevel=0), SURVEY_SIGN)


def _build_zijing_canteen_2(model):
    """Build 紫荆二餐厅 (zijing_canteen_2, housing 2F 紫荆二餐厅 + 1F 紫荆三餐厅):
    - SE facade (ref_20): warm golden-ochre terracotta-panel portal, 1F square-pier colonnade + 「紫荆三餐厅」,
      2F vertical slit windows + central balcony + 「紫荆二餐厅」 + cantilevered glass-and-steel spider canopy
    - NE facade (ref_21): dramatic cantilevered trapezoidal golden-ochre box with 6 deep vertical slit cutouts,
      red-brick steps & plaza, left grey-tile wing vertical 「紫荆三餐厅」, right white-tile wing + red-brick 2F stair + vertical 「紫荆二餐厅」."""
    body = model.part('ND4_ZC2_Body')
    trim = model.part('ND4_ZC2_Trim')
    signs = model.part('ND4_ZC2_Signs')

    outer_w = _ensure_ccw(OSM_DATA['zijing_canteen_2']['outer'])

    # Exact OSM ground terrace
    _extrude_poly_holes(body, outer_w, [], 0.0, 0.45, 'terracotta_pave')
    # #115–117 and #120: the lower field and high longitudinal roof
    # meet at a step. A real open light well cuts through the upper deck.
    joint=LocalFrame((82.0,345.5),math.atan2(36,40))
    fr=_child(joint,50.5,-21)

    fr.box(body,(-2.2,-.71,5.48),(45.8,33.72,10.96),'canteen_white')
    fr.box(trim,(-2.2,-.71,11.053),(45.78,33.74,.19),'bitumen_light')
    fr.box(trim,(-2.2,-17.4,11.42),(46,.33,.9),'canteen_white')
    fr.box(trim,(20.58,-9.05,11.43),(.33,16.4,.91),'canteen_white')
    for z in (2.65,7.78):
        for i in range(8):
            x=-21.4+i*5.48
            fr.box(trim,(x,-17.62,z),(5.22,.14,4.19),'mullion_dark')
            fr.box(trim,(x,-17.72,z),(4.99,.08,3.96),'glazing')
            for dx in (-1.62,0,1.62):
                fr.box(trim,(x+dx,-17.79,z),(.10,.09,4.04),'grille_silver')
            fr.box(trim,(x,16.20,z),(5.03,.15,3.45),'glazing')
    for i in range(9):
        fr.box(trim,(-24.1+5.48*i,-17.88,5.71),(.47,.60,10.55),'canteen_white')
    for i in range(4):
        fr.box(trim,(-13.2+i*5.4,9.32,11.97),(.49,12.9,1.68),'tile_grey')
    for x in (5.8,17.8):
        for y in (3.3,15.9):
            fr.box(trim,(x,y,11.97),(.43,.43,1.68),'canteen_white')
    for y in (-14.4,-9.2,-2.1):
        fr.box(trim,(-2.2,y,11.16),(45.12,.051,.03),'tile_grey')
    for x in (-18.9,-8.8,1.53,11.83):
        fr.box(trim,(x,-7.8,11.16),(.051,18.78,.036),'louver_dark')
    for y in (3.35,15.56):
        fr.box(trim,(11.72,y,11.97),(12.12,.24,1.68),'canteen_white')
    # Slotted terrace reveals brick paving under seven white crossbeams.
    fr.box(trim,(11.7,9.66,11.21),(10.8,10.66,.14),'terracotta_pave')
    def world(ring):
        return [(x+ORIGIN[0],y+ORIGIN[1]) for x,y in (fr.pt2(*p) for p in ring)]
    upper=world([(-17.8,2.04),(21.2,2.04),(21.2,16.62),(-17.8,16.62)])
    opening=world([(6.35,4.32),(17.15,4.32),(17.15,15.0),(6.35,15.0)])
    _extrude_poly_holes(trim,upper,[opening],12.68,13.29,'canteen_white')
    _extrude_poly_holes(trim,upper,[opening],13.29,13.43,'bitumen')
    for j in range(7):
        fr.box(trim,(6.38+j*1.79,9.65,13.24),(.28,10.85,.40),'canteen_white')
    for y in (2.12,16.54):
        fr.box(trim,(1.7,y,13.51),(39,.16,.21),'canteen_white')
        fr.box(trim,(19.11,y,14.62),(.53,.80,2.45),'ac_white')
    for x,y in [(-12,6.6),(-6,13.2),(-2.4,9.1)]:
        fr.box(trim,(x,y,13.77),(1.25,1.17,.69),'mullion_dark')
        fr.box(trim,(x,y,14.15),(1.41,1.29,.11),'grille_silver')
    for x,y,u,v in [(-24,-4,17,-4),(-14,-4,-14,2),(-14,2,-18,2),(17,-4,17,-1)]:
        fr.rod(trim,(x,y,11.37),(u,v,11.37),.15,'sign_maroon',6)
    for x in range(-22,18,4):
        fr.box(trim,(x,-4,11.23),(.14,.7,.19),'tile_grey')
    # Return wall faces the ZC1 stair across the inside corner. Positive
    # X here runs toward the outdoor stair, along the ochre return.
    main=fr
    fr=_child(joint,39.32,-24.6,-90)
    for x in (-8.9,2.1):
        fr.box(trim,(x,-14.15,2.51),(10.4,.42,4.26),'tile_grey')
        fr.box(trim,(x,-14.41,2.40),(9.7,.15,3.74),'glazing')
    fr.box(trim,(.78,-16.32,4.84),(11.4,5.2,.57),'canteen_ochre')
    fr.box(trim,(.78,-16.32,5.17),(11.4,5.2,.10),'terracotta_pave')
    for x in (.15,6.2):
        fr.box(trim,(x,-18.72,2.34),(.59,.51,4.6),'canteen_ochre')
    fr.box(trim,(.78,-18.81,5.26),(11.4,.28,1.58),'canteen_ochre')
    fr.box(trim,(.78,-18.81,6.12),(11.4,.32,.14),'grille_silver')
    fr.box(trim,(.78,-16.32,.18),(11.4,5.2,.36),'terracotta_pave')
    fr.box(trim,(2.75,-19.63,.30),(4.21,1.35,.60),'granite_grey')
    fr.box(trim,(2.75,-19.63,.76),(3.99,1.15,.56),'palm_green')
    for x in (-2.4,0,2.4):
        fr.box(trim,(x,-14.51,2.29),(2.28,.12,3.63),'glazing')
        fr.box(trim,(x,-14.61,2.29),(.10,.09,3.66),'grille_silver')
    fr.box(trim,(12.05,-13.89,2.64),(11.42,.51,5.28),'canteen_ochre')
    # Solid bands above and below deep slit bays and the main glazed doors.
    fr.box(trim,(4.4,-13.89,6.00),(26.6,.51,1.60),'canteen_ochre')
    fr.box(trim,(4.4,-13.89,11.28),(26.6,.51,2.46),'canteen_ochre')
    fr.box(trim,(4.4,-13.985,8.47),(26.6,.068,3.60),'recess_dark')
    cuts=[-8.9,-7.64,-6.44,-5.24,-4.04,2.6,3.8,5,6.2,7.4,8.6,10.6,11.8,13,14.2,15.4,17.7]
    for i,(x,y) in enumerate(zip(cuts,cuts[1:])):
        if i==4:
            continue
        w=y-x-(.49 if i not in (0,15) else 0)
        fr.box(trim,(x+w/2,-13.89,8.43),(w,.51,3.27),'canteen_ochre')
    fr.box(trim,(-.7,-14.18,7.38),(5.7,.12,4.20),'glazing')
    for x in (-3.5,-2.1,-.7,.7,2.1):
        fr.box(trim,(x,-14.27,7.38),(.08,.08,4.20),'mullion_dark')
    for j in range(5):
        fr.box(trim,(4.4,-14.16,10.24+j*.51),(26.6,.035,.025),'joint')
    # Sloping outer termination, tall cut-out at the stair foot.
    for x,w in [(18.15,.9),(20.2,1.0)]:
        fr.box(trim,(x,-13.89,5.42),(w,.53,10.84),'canteen_ochre')
    fr.prism(trim,[(17.68,-14.16),(20.70,-14.16),(20.70,-13.61),(17.68,-13.61)],
             9.58,[12.52,10.84,10.84,12.52],'canteen_ochre')
    for y in (-15.25,-16.4,-17.55):
        fr.box(trim,(-.7,y,9.89),(8.8,.09,.14),'grille_silver')
    for x in (-5.0,-3.56,-2.12,-.68,.76,2.2,3.64):
        fr.box(trim,(x,-15.86,9.9),(.10,3.5,.14),'grille_silver')
    fr.box(trim,(-.7,-15.86,9.99),(8.8,3.52,.09),'glazing')
    for x in (-4.78,-.7,3.38):
        fr.rod(trim,(x,-17.41,10.03),(x,-14.12,12.26),.064,'grille_silver',6)
    fr.glyph(signs,'zh_zc3',(-.7,-18.97,5.28),.76,.11,'sign_maroon',facing='-y')
    fr.glyph(signs,'zh_zc2',(-.7,-14.19,10.93),.88,.11,'sign_maroon',facing='-y')
    fr=main

    # The entrance wings meet the roof and rest on full-depth plinths.
    for y,w in [(-10.5,7.6),(10.6,10.6)]:
        fr.box(trim,(22.54,y,.21),(3.72,w,.42),'tile_grey')
        fr.box(trim,(20.97,y,5.6),(.63,w,10.9),'canteen_white')
    # 3. NE ENTRANCE: DRAMATIC CANTILEVERED TRAPEZOIDAL GOLDEN-OCHRE BOX WITH 6 DEEP VERTICAL SLITS (ref_21_zc2_cantilever_8k!)
    x_ne = 24.0
    # Left grey-tile wall wing (front face at x = x_ne + 0.40) + Right crisp white-tile wing (front face at x = x_ne + 0.40)
    fr.box(body, (x_ne - 1.2, -10.5, 5.95), (3.2, 7.6, 11.1), 'tile_grey')
    fr.box(body, (x_ne - 1.2, 10.6, 6.25), (3.2, 10.6, 11.7), 'canteen_white')
    # True 3.0m-deep recessed 1F porch with backing wall at x_ne - 3.0 & crisp 6-leaf glass doors at x_ne - 2.2!
    fr.box(body, (x_ne - 3.1, -0.5, 2.35), (0.45, 12.8, 3.95), 'recess_dark')
    fr.box(body, (x_ne - 2.2, -6.7, 2.35), (2.4, 0.45, 3.85), 'tile_grey')
    fr.box(trim, (x_ne - 2.1, -0.5, 2.35), (0.20, 12.0, 3.85), 'mullion_dark')
    fr.box(trim, (x_ne - 2.15, -0.5, 2.35), (0.06, 11.6, 3.65), 'glazing')
    for mk in range(7):
        fr.box(trim, (x_ne - 2.02, -6.2 + mk * 1.90, 2.35), (0.22, 0.11, 3.85), 'mullion_dark')
    fr.box(trim, (x_ne - 2.02, -0.5, 3.25), (0.22, 12.0, 0.11), 'mullion_dark')
    # Red-brick entrance steps + stainless ramp
    for st in range(3):
        fr.box(body, (x_ne + 0.61 + st * 0.42, -0.5, 0.81 - st * 0.145), (0.42, 13.05, 0.15), 'terracotta_pave')

    fr.box(trim,(23.15,-.5,.47),(2.51,12.12,.82),'terracotta_pave')
    # Cantilevered Trapezoidal Golden-Ochre Box (tilts outward slightly as it rises z=4.3..11.6m!)
    cant_z0, cant_z1 = 4.35, 11.45
    sec_bot = [
        fr.pt3(x_ne - 2.2, -7.2, cant_z0),
        fr.pt3(x_ne + 1.8, -7.2, cant_z0),
        fr.pt3(x_ne + 1.8,  6.2, cant_z0),
        fr.pt3(x_ne - 2.2,  6.2, cant_z0),
    ]
    sec_mid0 = [
        fr.pt3(x_ne - 2.2, -7.2, cant_z0 + 1.15),
        fr.pt3(x_ne + 2.02, -7.2, cant_z0 + 1.15),
        fr.pt3(x_ne + 2.02,  6.2, cant_z0 + 1.15),
        fr.pt3(x_ne - 2.2,  6.2, cant_z0 + 1.15),
    ]
    body.loft([sec_bot, sec_mid0], 'canteen_ochre')
    sec_top0 = [
        fr.pt3(x_ne - 2.2, -7.2, cant_z1 - 0.95),
        fr.pt3(x_ne + 2.95, -7.2, cant_z1 - 0.95),
        fr.pt3(x_ne + 2.95,  6.2, cant_z1 - 0.95),
        fr.pt3(x_ne - 2.2,  6.2, cant_z1 - 0.95),
    ]
    sec_top1 = [
        fr.pt3(x_ne - 2.2, -7.2, cant_z1),
        fr.pt3(x_ne + 3.15, -7.2, cant_z1),
        fr.pt3(x_ne + 3.15,  6.2, cant_z1),
        fr.pt3(x_ne - 2.2,  6.2, cant_z1),
    ]
    body.loft([sec_top0, sec_top1], 'canteen_ochre')
    # Dark recessed backing wall inside the 6 vertical slits
    fr.box(trim, (x_ne - 0.8, -0.5, 0.5 * (cant_z0 + cant_z1)), (0.35, 13.0, cant_z1 - cant_z0 - 0.4), 'recess_dark')
    # 7 solid tilted golden-ochre piers forming 6 TRUE DEEP VERTICAL SLIT CUTOUTS (ref_21!)
    slit_ys = [-7.2, -5.2, -3.2, -1.2, 0.8, 2.8, 4.8]
    for si, y_a in enumerate(slit_ys):
        y_b = y_a + (1.45 if si < 6 else 1.40)
        s0 = [
            fr.pt3(x_ne - 0.6, y_a, cant_z0 + 1.10),
            fr.pt3(x_ne + 2.02, y_a, cant_z0 + 1.10),
            fr.pt3(x_ne + 2.02, y_b, cant_z0 + 1.10),
            fr.pt3(x_ne - 0.6, y_b, cant_z0 + 1.10),
        ]
        s1 = [
            fr.pt3(x_ne - 0.6, y_a, cant_z1 - 0.90),
            fr.pt3(x_ne + 2.95, y_a, cant_z1 - 0.90),
            fr.pt3(x_ne + 2.95, y_b, cant_z1 - 0.90),
            fr.pt3(x_ne - 0.6, y_b, cant_z1 - 0.90),
        ]
        body.loft([s0, s1], 'canteen_ochre')
        # Crisp horizontal terracotta-panel joint grooves across each tilted golden-ochre pier (exact ref_21!)
        ym_p = 0.5 * (y_a + y_b)
        for jk in range(1, 7):
            t_j = jk / 7.0
            jz = (cant_z0 + 1.10) + t_j * ((cant_z1 - 0.90) - (cant_z0 + 1.10))
            jx = (x_ne + 2.02) + t_j * (2.95 - 2.02) + 0.02
            fr.box(trim, (jx, ym_p, jz), (0.06, (y_b - y_a) + 0.02, 0.04), 'joint')

    for j in range(6):
        fr.box(trim,(24.48,-5.51+j*2.0,11.50),(4.68,.12,.11),'sign_ochre')
    # Outdoor red-brick grand staircase ascending seamlessly to solid 2F landing flush with right white wall (exact ref_21!)
    for st in range(20):
        fr.box(trim, (x_ne + 1.55, 6.35 + st * 0.31, .089*(st+1)), (2.3, .31, .178*(st+1)), 'terracotta_pave')
    # Continuous solid 2F upper stair landing connecting seamlessly from step 20 (y=12.4) to y=15.6
    fr.box(body, (x_ne + 1.55, 14.0, 1.78), (2.3, 3.2, 3.56), 'terracotta_pave')
    # Stainless handrail with vertical posts along outer edge of red-brick stair & landing
    fr.rod(trim, (x_ne + 2.65, 6.4, 1.15), (x_ne + 2.65, 12.6, 4.35), 0.055, 'grille_silver', sides=6)
    fr.box(trim, (x_ne + 2.65, 14.0, 4.35), (0.055, 2.9, 0.055), 'grille_silver')
    for pk in range(6):
        t = pk / 5.0
        fr.box(trim, (x_ne + 2.65, 6.5 + t * 6.0, 0.72 + t * 3.15), (0.05, 0.05, 0.92), 'grille_silver')
    fr.box(trim, (x_ne + 2.65, 15.3, 3.95), (0.05, 0.05, 0.85), 'grille_silver')

    # Vertical dark-maroon 3D signs PROUD of x_ne + 0.40 wall faces (exact ref_21_zc2_cantilever_8k!)
    fr.glyph(signs, 'zh_zc3_v', (x_ne + 0.48, -8.8, 4.45), 3.35, 0.12, 'sign_maroon', facing='+x')
    fr.glyph(signs, 'zh_zc2_v', (x_ne + 0.48, 10.6, 7.20), 3.35, 0.12, 'sign_maroon', facing='+x')

    _tag(body.finish(bevel=0.018), SURVEY_CANTEEN)
    _tag(trim.finish(bevel=0), SURVEY_CANTEEN)
    _tag(signs.finish(bevel=0), SURVEY_SIGN)


# ==============================================================================
#  SITE CONTEXT: CLEAN WALKWAYS, PLAZA & CENTRAL LANDSCAPE POND (ZERO OVERLAP!)
# ==============================================================================
def build_site_context(model):
    site = model.part('ND4_Site_Context')

    # Central landscaped pond between CT4 (x~205) and ZJ2 (x~238), y~278..344 (clearly visible on Esri z19!)
    pond_pts = [
        (213.0, 278.0), (233.0, 282.0), (236.0, 312.0), (229.0, 342.0),
        (216.0, 344.0), (211.0, 316.0),
    ]
    site.prism([(x - ORIGIN[0], y - ORIGIN[1]) for x, y in pond_pts], -0.09, 0.03, 'water')

    # Clean non-overlapping SE canteen plaza & central north-south spine promenade (z = -0.09..-0.02m)
    canteen_plaza = [
        (54.0, 312.0), (146.0, 326.0), (186.0, 368.0), (154.0, 404.0), (46.0, 342.0),
    ]
    site.prism([(x - ORIGIN[0], y - ORIGIN[1]) for x, y in canteen_plaza], -0.09, -0.02, 'paving')

    spine_pts = [
        (178.0, 384.0), (190.0, 386.0), (168.0, 446.0), (156.0, 440.0),
    ]
    site.prism([(x - ORIGIN[0], y - ORIGIN[1]) for x, y in spine_pts], -0.09, -0.02, 'paving')

    # Clipped lawn within the L-shaped frontage (#114–116).
    plaza=LocalFrame((82,345.5),math.atan2(36,40))
    plaza.prism(site,[(-32,-49),(27,-49),(27,-15),(-32,-15)],-.118,-.034,'paving')
    plaza.prism(site,[(-27,-46),(12,-46),(14,-44),(14,-28),(11,-25),
                      (-25,-25),(-28,-28),(-28,-45)],-.035,.055,'lawn_green')
    lawn_ly = [(198.0, 368.0), (218.0, 384.0), (200.0, 404.0), (194.0, 390.0)]
    site.prism([(x - ORIGIN[0], y - ORIGIN[1]) for x, y in lawn_ly], -0.09, 0.02, 'lawn_green')

    _tag(site.finish(bevel=0), SURVEY_SITE)


# ==============================================================================
#  MASTER ENTRY POINT (ALL 12 NORTH DORMS & ZIJING CANTEENS)
# ==============================================================================
def build(palette):
    model = Model('North_Dorms_V4', ORIGIN, YAW, palette)

    # 1–4. 刺桐苑 1#–4# (6F Courtyard Complexes)
    build_citong_zijing_6f(
        model, 'ND4_CT1_', 'rel_6140059', 'num_1', 'zh_citongyuan', 'en_citongyuan',
        wall_mat='ct_white', style='ct_louver', entrance_target_xy=(315.0, 92.0),
        balcony_south=True, dark_tower=False, ct1_screen=True,
    )
    build_citong_zijing_6f(
        model, 'ND4_CT2_', 'rel_6140060', 'num_2', 'zh_citongyuan', 'en_citongyuan',
        wall_mat='ct_white', style='ct_louver', entrance_target_xy=(312.0, 195.0),
        balcony_south=False, dark_tower=False,
    )
    build_citong_zijing_6f(
        model, 'ND4_CT3_', 'rel_6140061', 'num_3', 'zh_citongyuan', 'en_citongyuan',
        wall_mat='ct_cream', style='ct_cream', entrance_target_xy=(235.0, 245.0),
        balcony_south=False, dark_tower=False,
    )
    build_citong_zijing_6f(
        model, 'ND4_CT4_', 'rel_6140086', 'num_4', 'zh_citongyuan', 'en_citongyuan',
        wall_mat='ct_cream', style='ct_cream', entrance_target_xy=(128.0, 276.0),
        balcony_south=False, dark_tower=True,
    )

    # 5–6. 紫荆苑 2# & 3# (6F Complexes with 2F-tall Sky-Pocket Cutouts)
    build_citong_zijing_6f(
        model, 'ND4_ZJ2_', 'rel_6140087', 'num_2', 'zh_zijingyuan', 'en_zijingyuan',
        wall_mat='ct_cream', style='zj_grid', entrance_target_xy=(249.0, 318.0),
        balcony_south=False, dark_tower=False,
    )
    build_citong_zijing_6f(
        model, 'ND4_ZJ3_', 'zijing_dorm_3', 'num_3', 'zh_zijingyuan', 'en_zijingyuan',
        wall_mat='ct_white', style='zj_grid', entrance_target_xy=(342.0, 287.0),
        balcony_south=False, dark_tower=False,
    )

    # 7–9. 莲苑 A / B / C 栋 (9F Modernist Slabs + 2F White Entrance Pavilions + Roof Pergolas)
    build_lianyuan_slab(model, 'ND4_LYA_', 'zijing_dorm_1',   add_sw_pavilion=False, add_ne_pavilion=True)
    build_lianyuan_slab(model, 'ND4_LYB_', 'lianyuan_dorm_b', add_sw_pavilion=True,  add_ne_pavilion=False)
    build_lianyuan_slab(model, 'ND4_LYC_', 'lianyuan_dorm_c', add_sw_pavilion=True,  add_ne_pavilion=False)

    # 10. 梅苑学生公寓 (10F Double-Courtyard Complex + 2F Louvered Podium)
    build_meiyuan_10f(model)

    # 11–12. 紫荆一餐厅 & 紫荆二餐厅 (含1F紫荆三餐厅)
    _build_zijing_canteen_1(model)
    _build_zijing_canteen_2(model)

    # Site context framing all 12 buildings
    build_site_context(model)

    return model.col
