"""Huaqiao University Xiamen Campus — Sports Complex & Libicong Music & Dance College V4 (4 Landmarks):
  - #66 way_410478467         田径场看台（曲面悬挑混凝土鼓体 + 蓝顶钢网架弧形挑棚 + 两侧露天阶梯看台）
  - #69 gym_yuwang_hall       羽网多功能球馆（白色竖向格栅百叶立面 + 东北深炭灰柱廊 + 东侧斜坡弧形附楼）
  - #26 libicong_music_wing   李碧葱音乐舞蹈学院 / 李碧葱音乐舞蹈大楼（7层钢琴流线白带玻璃塔楼 + S波浪玻璃雨棚 + 3D金属楼名）
  - #16 libicong_concert_hall 李碧葱音乐厅（截顶圆锥形福建花岗岩横缝石鼓 + 西入口石门洞 + 下沉弧形挡墙）

100% watertight metric solids built via hero_geometry_v4.Model/Part, aligned directly to
public/data/campus.json coordinates (Blender origin = (350.0, 0.0, 0.0), yaw = 0.0) and
calibrated from Esri z19 (0.2715 m/px), AMap z18, and 14 full 8K (z=5) Baidu Street View stations.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, offset_loop

ORIGIN = (350.0, 0.0, 0.0)
YAW = 0.0
TAU = 2.0 * math.pi

SURVEY_STAND_OSM = 'OSM way_410478467 + Esri z19/AMap z18 + Batch2 8K drone #029/#031/#032/#034 (104-147m -90deg ortho)'
SURVEY_GYM_OSM = 'campus.json gym_yuwang_hall + published 113x39x13.2m specs + Batch2 8K drone #029/#032 + 8K Baidu SV'
SURVEY_MUSIC_OSM = 'campus.json libicong_music_wing + published 7F/11535sqm + Batch2 8K drone #005/#006 (north back & NW wing) + 8K Baidu SV'
SURVEY_MUSIC_SIGN = '8K Baidu SV (ref_12 & ref_sign_libicong_8k.png) verified raised metallic 3D lettering'
SURVEY_CONCERT_OSM = 'campus.json libicong_concert_hall (R=13.5m circle) + Esri z19 + Batch2 drone #006; stone drum from 8K Baidu SV'
SURVEY_SITE = 'Tight building aprons strictly clear of campus roads/river + complete 1:1 400m athletics stadium (#031/#034)'

_SIGNS_CACHE = None


def _signs():
    global _SIGNS_CACHE
    if _SIGNS_CACHE is None:
        p = Path(__file__).with_name('sports_music_signs_v4.json')
        _SIGNS_CACHE = json.loads(p.read_text(encoding='utf8'))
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
        lx, ly, lz = center
        x, y = self.pt2(lx, ly)
        part.box((x, y, lz), dims, mat, a=self.yaw + local_a)

    def prism(self, part, pts2, z0, z1, mat):
        part.prism([self.pt2(x, y) for x, y in pts2], z0, z1, mat)

    def loft(self, part, sections, mat, caps=True):
        part.loft([[self.pt3(x, y, z) for x, y, z in sec] for sec in sections], mat, caps=caps)

    def rod(self, part, p, q, width, mat, sides=4, depth=None):
        part.rod(self.pt3(*p), self.pt3(*q), width, mat, sides=sides, depth=depth)

    def glyph(self, part, key, center, height, depth, mat, facing='-y'):
        """Place a normalized watertight 3D glyph solid in local coordinates."""
        g = _signs()[key]
        cx, cy, cz = center
        pts = []
        for u, v, d in g['points']:
            if facing == '-y':
                pts.append(self.pt3(cx + u * height, cy - d * depth, cz + (v - 0.5) * height))
            elif facing == '+y':
                pts.append(self.pt3(cx - u * height, cy + d * depth, cz + (v - 0.5) * height))
            elif facing == '-x':
                pts.append(self.pt3(cx - d * depth, cy - u * height, cz + (v - 0.5) * height))
            else:
                pts.append(self.pt3(cx + d * depth, cy + u * height, cz + (v - 0.5) * height))
        part.solid(pts, g['faces'], mat)


def _ensure_ccw(pts):
    area = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    return list(pts) if area > 0 else list(reversed(pts))


def _offset_ccw(pts, outward_dist):
    """Offset a CCW polygon: positive outward_dist expands OUTWARD, negative shrinks INWARD."""
    return offset_loop(pts, -outward_dist)


def _poly_ring(part, outer_pts, inner_pts, z0, z1, mat):
    """Build a watertight hollow polygonal ring between outer and inner CCW loops."""
    n = len(outer_pts)
    assert len(inner_pts) == n
    verts = []
    for x, y in outer_pts:
        verts.append((x, y, z0))
    for x, y in outer_pts:
        verts.append((x, y, z1))
    for x, y in inner_pts:
        verts.append((x, y, z1))
    for x, y in inner_pts:
        verts.append((x, y, z0))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        faces.append((n + i, n + j, 2 * n + j, 2 * n + i))
        faces.append((2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i))
        faces.append((3 * n + i, 3 * n + j, j, i))
    part.solid(verts, faces, mat)


def _cyl_ring(part, cx, cy, r_out_b, r_in_b, r_out_t, r_in_t, z0, z1, segs, mat):
    """Build a watertight tapered cylindrical hollow ring."""
    verts = []
    for k in range(segs):
        a = k * TAU / segs
        ca, sa = math.cos(a), math.sin(a)
        verts.append((cx + r_out_b * ca, cy + r_out_b * sa, z0))
    for k in range(segs):
        a = k * TAU / segs
        ca, sa = math.cos(a), math.sin(a)
        verts.append((cx + r_out_t * ca, cy + r_out_t * sa, z1))
    for k in range(segs):
        a = k * TAU / segs
        ca, sa = math.cos(a), math.sin(a)
        verts.append((cx + r_in_t * ca, cy + r_in_t * sa, z1))
    for k in range(segs):
        a = k * TAU / segs
        ca, sa = math.cos(a), math.sin(a)
        verts.append((cx + r_in_b * ca, cy + r_in_b * sa, z0))
    n = segs
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        faces.append((n + i, n + j, 2 * n + j, 2 * n + i))
        faces.append((2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i))
        faces.append((3 * n + i, 3 * n + j, j, i))
    part.solid(verts, faces, mat)


def _round_poly(pts, samples_per_corner=5, radius=3.8):
    """Smooth a closed polygon with quadratic Bezier rounded corners."""
    pts = _ensure_ccw(pts)
    n = len(pts)
    out = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        d1 = math.hypot(*v1)
        d2 = math.hypot(*v2)
        r = min(radius, d1 * 0.42, d2 * 0.42)
        a = (p_curr[0] + v1[0] * (r / d1), p_curr[1] + v1[1] * (r / d1))
        b = (p_curr[0] + v2[0] * (r / d2), p_curr[1] + v2[1] * (r / d2))
        for k in range(samples_per_corner):
            t = k / float(samples_per_corner)
            mt = 1.0 - t
            x = mt * mt * a[0] + 2 * mt * t * p_curr[0] + t * t * b[0]
            y = mt * mt * a[1] + 2 * mt * t * p_curr[1] + t * t * b[1]
            out.append((x, y))
    return out


# =============================================================================
# 1. TRACK GRANDSTAND — way_410478467 (田径场看台)
# =============================================================================
def build_stadium_stand(model):
    """Build way_410478467 aligned 1:1 to OSM 12-vertex footprint."""
    fr = LocalFrame((373.845, 433.34), math.radians(84.48 - 90.0))

    body = model.part('SM4_Stand_Body')
    truss = model.part('SM4_Stand_Truss')
    glass = model.part('SM4_Stand_Glass')

    L_HALF = 57.45

    # 1. East Track-Facing Front Podium Wall (z=0..2.80m) + Projecting Concourse Ledge + Guardrail (ref_08)
    fr.box(body, (-1.15, 0.0, 1.38), (2.30, 2.0 * L_HALF - 0.6, 2.76), 'stand_concrete')
    fr.box(body, (-0.30, 0.0, 2.86), (1.15, 2.0 * L_HALF, 0.24), 'stand_tier')
    for py in (-44.0, -28.0, -12.0, 0.0, 12.0, 28.0, 44.0):
        fr.box(glass, (0.04, py, 1.25), (0.16, 3.20, 2.40), 'reveal')
        fr.box(truss, (0.10, py, 1.25), (0.10, 3.30, 0.09), 'stand_truss_dark')
        fr.box(truss, (0.10, py, 2.45), (0.10, 3.30, 0.09), 'stand_truss_dark')
    fr.box(truss, (0.12, 0.0, 3.88), (0.06, 2.0 * L_HALF - 0.8, 0.06), 'stand_truss_dark')
    fr.box(truss, (0.12, 0.0, 3.45), (0.04, 2.0 * L_HALF - 0.8, 0.04), 'stand_truss_dark')
    for k in range(55):
        ry = -L_HALF + 0.6 + k * (2.0 * L_HALF - 1.2) / 54.0
        fr.box(truss, (0.12, ry, 3.44), (0.05, 0.05, 0.92), 'stand_truss_dark')

    # 2. Structural Concrete Under-Deck Core & 16-Tier Open-Air Stepped Concrete Bleachers (ref_08)
    bleacher_y0, bleacher_y1 = -L_HALF + 0.95, L_HALF - 0.95
    n_tiers = 16
    x_e, x_w = -1.10, -15.60
    z_e, z_w = 2.85, 8.95
    dx_t = (x_w - x_e) / n_tiers
    dz_t = (z_w - z_e) / n_tiers

    under_sec_s = [
        (x_e, bleacher_y0, 0.0), (x_w - 1.6, bleacher_y0, 0.0),
        (x_w - 1.6, bleacher_y0, z_w - 0.35), (x_e, bleacher_y0, z_e - 0.35),
    ]
    under_sec_n = [(x, bleacher_y1, z) for x, _, z in under_sec_s]
    fr.loft(body, [under_sec_s, under_sec_n], 'stand_concrete')

    for ti in range(n_tiers):
        tx0 = x_e + ti * dx_t
        tx1 = tx0 + dx_t
        tz = z_e + ti * dz_t
        fr.box(body, (0.5 * (tx0 + tx1), 0.0, tz + 0.16), (abs(dx_t) + 0.06, bleacher_y1 - bleacher_y0, 0.42), 'stand_tier')
        fr.box(truss, (tx0 + 0.03, 0.0, tz + 0.38), (0.12, bleacher_y1 - bleacher_y0, 0.05), 'stand_concrete')
        # Color-coded bleacher spectator seat bands verified from Batch 2 8K drone #029/#031:
        # Pale dusty-rose inner wings flanking canopy + soft mint-sage outer wing sections!
        for sy0, sy1, smat in [
            (-54.5, -39.5, 'stand_seat_mint'),
            (-38.5, -15.5, 'stand_seat_pink'),
            (17.5, 42.5, 'stand_seat_pink'),
            (43.5, 54.5, 'stand_seat_mint'),
        ]:
            # Skip upper-middle zone occupied by the two U-shaped curved vomitory portals (#029/#031!)
            if 5 <= ti <= 11 and ((sy0 <= -33.5 <= sy1) or (sy0 <= 37.5 <= sy1)):
                vy_c = -33.5 if sy0 < 0 else 37.5
                if vy_c - 3.6 > sy0 + 0.5:
                    fr.box(truss, (0.5 * (tx0 + tx1) - 0.10, 0.5 * (sy0 + (vy_c - 3.6)), tz + 0.41),
                           (abs(dx_t) * 0.52, (vy_c - 3.6) - sy0, 0.08), smat)
                if sy1 > vy_c + 3.6 + 0.5:
                    fr.box(truss, (0.5 * (tx0 + tx1) - 0.10, 0.5 * ((vy_c + 3.6) + sy1), tz + 0.41),
                           (abs(dx_t) * 0.52, sy1 - (vy_c + 3.6), 0.08), smat)
            else:
                fr.box(truss, (0.5 * (tx0 + tx1) - 0.10, 0.5 * (sy0 + sy1), tz + 0.41),
                       (abs(dx_t) * 0.52, sy1 - sy0, 0.08), smat)
        # Concrete row bench lip & riser expansion dividers every 4m across full grandstand (#029/#031)
        for by in range(-52, 54, 4):
            fr.box(truss, (0.5 * (tx0 + tx1), by, tz + 0.40), (abs(dx_t) * 0.72, 0.07, 0.11), 'stand_concrete')

    # Iconic Twin Curved U-Shaped Vomitory / Tunnel Exit Portals cleanly flanking Canopy Tips (#029/#031!)
    for vy in (-33.5, 37.5):
        # Recessed dark tunnel mouth + thick curved cream-concrete U-parapet framing the vomitory
        fr.box(glass, (-9.2, vy, 5.95), (3.4, 3.8, 2.50), 'reveal')
        fr.box(body, (-9.0, vy - 2.25, 6.25), (5.8, 0.62, 2.35), 'stand_concrete')
        fr.box(body, (-9.0, vy + 2.25, 6.25), (5.8, 0.62, 2.35), 'stand_concrete')
        # Curved east bullnose front cheek of the U-portal
        u_segs = 10
        for k in range(u_segs):
            a0 = -math.pi * 0.5 + k * math.pi / u_segs
            a1 = -math.pi * 0.5 + (k + 1) * math.pi / u_segs
            r_in, r_out = 1.94, 2.56
            xc_u = -6.10
            p0 = (xc_u + r_in * math.cos(a0), vy + r_in * math.sin(a0))
            p1 = (xc_u + r_out * math.cos(a0), vy + r_out * math.sin(a0))
            p2 = (xc_u + r_out * math.cos(a1), vy + r_out * math.sin(a1))
            p3 = (xc_u + r_in * math.cos(a1), vy + r_in * math.sin(a1))
            fr.prism(body, _ensure_ccw([p0, p1, p2, p3]), 4.75, 7.15, 'stand_concrete')

    # 5 Radial concrete stair aisles with intermediate steps & double side steel handrails (ref_08)
    for ay in (-40.0, -20.0, 0.0, 20.0, 40.0):
        for si in range(n_tiers * 2):
            f0 = si / float(n_tiers * 2)
            sx = x_e + f0 * (x_w - x_e)
            sz = z_e + f0 * (z_w - z_e)
            fr.box(truss, (sx - 0.22, ay, sz + 0.20), (0.48, 1.55, 0.22), 'plaza_granite')
        fr.rod(truss, (x_e, ay, z_e + 1.05), (x_w, ay, z_w + 1.05), 0.055, 'stand_truss_dark')
        for p_frac in (0.0, 0.25, 0.50, 0.75, 1.0):
            px = x_e + p_frac * (x_w - x_e)
            pz = z_e + p_frac * (z_w - z_e)
            fr.box(truss, (px, ay, pz + 0.55), (0.05, 0.05, 0.98), 'stand_truss_dark')

    fr.box(body, (-16.45, 0.0, 8.85), (1.85, 2.0 * L_HALF - 0.6, 0.36), 'stand_tier')

    # 3. South & North Sloped Sculptural Concrete Gable End-Walls (ref_07)
    for end_sign in (-1.0, 1.0):
        ye0 = end_sign * (L_HALF - 0.95)
        ye1 = end_sign * L_HALF
        g_pts = [
            (0.05, 0.0), (0.05, 3.65), (-4.5, 5.40), (-11.0, 7.80),
            (-16.2, 9.55), (-17.55, 9.55), (-17.55, 0.0),
        ]
        s0 = [(x, min(ye0, ye1), z) for x, z in g_pts]
        s1 = [(x, max(ye0, ye1), z) for x, z in g_pts]
        fr.loft(body, [s0, s1], 'stand_concrete')
        fr.box(glass, (-4.2, end_sign * (L_HALF + 0.02), 1.45), (2.25, 0.14, 2.85), 'reveal')
        for st in range(5):
            fr.box(body, (0.65 - st * 0.38, end_sign * (L_HALF + 1.25), 0.25 + st * 0.24),
                   (0.42, 2.35, 0.30 + st * 0.24), 'stand_tier')

    # 4. West Curtain-Wall Wings + Smooth Bullnose Concrete Fascia (ref_06/07)
    wing_spans = [(-L_HALF + 0.95, -14.2), (19.6, L_HALF - 0.95)]
    for wy0, wy1 in wing_spans:
        wlen = wy1 - wy0
        wym = 0.5 * (wy0 + wy1)
        fr.box(glass, (-16.10, wym, 2.65), (1.60, wlen - 0.4, 5.20), 'core')
        fr.box(glass, (-17.08, wym, 2.55), (0.14, wlen - 0.2, 5.05), 'glazing')
        for hz in (0.15, 2.45, 4.35, 4.75, 5.15):
            fr.box(truss, (-17.18, wym, hz), (0.16, wlen, 0.09), 'stand_truss_dark')
        for lz in (4.50, 4.65, 4.88, 5.02):
            fr.box(truss, (-17.16, wym, lz), (0.12, wlen - 0.3, 0.05), 'reveal')
        n_bays = max(4, int(round(wlen / 6.2)))
        bay_w = wlen / n_bays
        for ib in range(n_bays + 1):
            by = wy0 + ib * bay_w
            fr.box(truss, (-17.34, by, 2.68), (0.40, 0.40, 5.36), 'stand_beam_silver')
            fr.box(truss, (-17.50, by, 2.68), (0.09, 0.54, 5.36), 'stand_truss_dark')
            if ib < n_bays:
                for sub in (1, 2, 3):
                    my = by + sub * (bay_w / 4.0)
                    fr.box(truss, (-17.18, my, 2.55), (0.12, 0.07, 5.05), 'stand_truss_dark')

        bull_r = 1.22
        bull_zc = 6.35
        bull_xc = -17.15
        n_arc = 18
        prof = [(-15.9, bull_zc + bull_r)]
        for k in range(n_arc + 1):
            ang = math.pi * 0.5 + k * (math.pi / n_arc)
            prof.append((bull_xc + bull_r * math.cos(ang), bull_zc + bull_r * math.sin(ang)))
        prof.append((-15.9, bull_zc - bull_r))
        sec0 = [(x, wy0, z) for x, z in prof]
        sec1 = [(x, wy1, z) for x, z in prof]
        fr.loft(body, [sec0, sec1], 'stand_concrete')

        fr.box(truss, (-17.40, wym, 8.38), (0.05, wlen - 0.6, 0.05), 'stand_beam_silver')
        fr.box(truss, (-17.40, wym, 7.98), (0.04, wlen - 0.6, 0.04), 'stand_beam_silver')
        n_posts = max(8, int(round(wlen / 2.0)))
        for ip in range(n_posts + 1):
            py = wy0 + 0.3 + ip * (wlen - 0.6) / n_posts
            fr.box(truss, (-17.40, py, 7.95), (0.045, 0.045, 0.90), 'stand_beam_silver')

    # 5. West Central Smooth Sculptural Flaring Concrete Rotunda / VIP Drum (ly=-15.8..+21.2, ref_05/06/08!)
    rot_yc = 2.8
    rot_ry = 18.6

    def rot_x_outer(t, z_val):
        arch = max(0.0, math.cos(t * math.pi * 0.5))
        arch_s = arch ** 0.72
        u = z_val / 10.22
        bulge = 2.75 - 1.05 * math.sin(min(1.0, u / 0.42) * math.pi) + 4.55 * (math.sin(max(0.0, (u - 0.12) / 0.88) * math.pi * 0.74) ** 1.35)
        return -17.15 - bulge * arch_s

    # (a) Left & right concave flaring concrete piers framing the deep curved 5-bay glass lobby (ref_05!)
    for t0, t1 in [(-1.0, -0.37), (0.37, 1.0)]:
        n_sub = 24
        z_low = [0.0, 0.48, 0.98, 1.52, 2.10, 2.70, 3.30, 3.88, 4.38]
        secs = []
        for zv in z_low:
            sec = []
            for k in range(n_sub + 1):
                t = t0 + (t1 - t0) * k / n_sub
                ly = rot_yc + t * rot_ry
                sec.append((rot_x_outer(t, zv), ly, zv))
            for k in range(n_sub, -1, -1):
                t = t0 + (t1 - t0) * k / n_sub
                ly = rot_yc + t * rot_ry
                sec.append((-15.0, ly, zv))
            secs.append(sec)
        fr.loft(body, secs, 'stand_concrete')

    # (b) Silky-Smooth 72-segment Upper Cantilevered Concrete Belly (z=4.34..8.36m, 14 vertical steps, ref_05/06!)
    rot_n = 72
    z_belly = [4.34 + (8.36 - 4.34) * i / 13.0 for i in range(14)]
    belly_secs = []
    for zv in z_belly:
        sec = []
        for k in range(rot_n + 1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * rot_ry
            sec.append((rot_x_outer(t, zv), ly, zv))
        for k in range(rot_n, -1, -1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * (rot_ry * 0.86)
            lx_e = -13.2 + 2.2 * math.cos(t * math.pi * 0.5)
            sec.append((lx_e, ly, zv))
        belly_secs.append(sec)
    fr.loft(body, belly_secs, 'stand_concrete')

    # (c) Recessed Dark Clerestory Press-Box Core + Curved Glazed Band + Vertical Mullions (z=8.34..9.22m)
    z_cl = [8.34, 9.22]
    cl_core_secs = []
    for zv in z_cl:
        sec = []
        for k in range(rot_n + 1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * rot_ry
            sec.append((rot_x_outer(t, zv) + 0.44, ly, zv))
        for k in range(rot_n, -1, -1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * (rot_ry * 0.86)
            lx_e = -13.4 + 2.0 * math.cos(t * math.pi * 0.5)
            sec.append((lx_e, ly, zv))
        cl_core_secs.append(sec)
    fr.loft(glass, cl_core_secs, 'spandrel')
    for k in range(0, rot_n + 1, 2):
        t = -0.94 + 1.88 * k / rot_n
        ly = rot_yc + t * rot_ry
        lx = rot_x_outer(t, 8.78) + 0.24
        fr.box(truss, (lx, ly, 8.78), (0.18, 0.11, 0.90), 'stand_truss_dark')
    for k in range(15):
        t = -0.85 + 1.70 * k / 14.0
        ly = rot_yc + t * (rot_ry * 0.86)
        lx_e = -13.25 + 2.0 * math.cos(t * math.pi * 0.5)
        fr.box(truss, (lx_e + 0.08, ly, 8.78), (0.14, 0.10, 0.92), 'stand_truss_dark')

    # (d) Top Smooth Curved Concrete Eyebrow Cap above Clerestory (z=9.20..10.22m, ref_06/08!)
    z_cap = [9.20, 9.44, 9.70, 9.96, 10.22]
    cap_secs = []
    for zv in z_cap:
        sec = []
        for k in range(rot_n + 1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * rot_ry
            sec.append((rot_x_outer(t, zv), ly, zv))
        for k in range(rot_n, -1, -1):
            t = -1.0 + 2.0 * k / rot_n
            ly = rot_yc + t * (rot_ry * 0.86)
            lx_e = -13.2 + 2.2 * math.cos(t * math.pi * 0.5)
            sec.append((lx_e, ly, zv))
        cap_secs.append(sec)
    fr.loft(body, cap_secs, 'stand_concrete')

    # Recessed Curved 5-Bay Glass Lobby Entrance tucked cleanly inside concave portal opening (ref_05!)
    lob_n = 15
    lob_t0, lob_t1 = -0.38, 0.38
    lob_pts = []
    for k in range(lob_n + 1):
        t = lob_t0 + (lob_t1 - lob_t0) * k / lob_n
        ly = rot_yc + t * rot_ry
        lx = rot_x_outer(t, 2.2) + 0.95
        lob_pts.append((lx, ly))
    fr.box(glass, (-16.6, rot_yc, 2.15), (1.40, 14.5, 4.30), 'core')
    for k in range(lob_n):
        p0, p1 = lob_pts[k], lob_pts[k + 1]
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        segl = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        fr.box(glass, (mx, my, 2.15), (segl + 0.04, 0.14, 4.30), 'glazing', local_a=ang)
        for hz in (0.10, 2.52, 4.28):
            fr.box(truss, (mx - 0.10, my, hz), (segl + 0.06, 0.20, 0.13), 'silver', local_a=ang)
        if k % 3 == 0:
            fr.box(truss, (p0[0] - 0.12, p0[1], 2.15), (0.20, 0.13, 4.30), 'silver')
    fr.box(truss, (lob_pts[-1][0] - 0.12, lob_pts[-1][1], 2.15), (0.20, 0.13, 4.30), 'silver')
    for k in (4, 7, 10):
        px, py = lob_pts[k]
        fr.box(truss, (px - 0.24, py - 0.16, 1.32), (0.045, 0.045, 1.25), 'silver')
        fr.box(truss, (px - 0.24, py + 0.16, 1.32), (0.045, 0.045, 1.25), 'silver')
    fr.box(truss, (-21.0, rot_yc - 6.6, 0.92), (2.20, 0.05, 0.05), 'silver')
    for rx in (-20.1, -21.0, -21.9):
        fr.box(truss, (rx, rot_yc - 6.6, 0.46), (0.05, 0.05, 0.92), 'silver')

    # 6. Central Cantilevered Almond/Leaf Steel Space-Frame Canopy Roof (#029/#031/#032 verified!)
    can_y0, can_y1 = -28.6, 33.8
    can_yc = 0.5 * (can_y0 + can_y1)
    can_ry = 0.5 * (can_y1 - can_y0)
    n_span = 32
    n_chord = 10

    def canopy_z(lx, ly):
        ty = (ly - can_yc) / can_ry
        arch_y = max(0.0, math.cos(ty * math.pi * 0.5))
        tx = (lx - (-25.0)) / 27.0
        return 10.6 + 3.2 * (arch_y ** 0.75) + 1.35 * tx * (0.4 + 0.6 * arch_y) - 0.95 * ((tx - 0.55) ** 2)

    shell_secs = []
    top_pts_grid = []
    bot_pts_grid = []
    for iy in range(n_span + 1):
        ty = -1.0 + 2.0 * iy / n_span
        ly = can_yc + ty * can_ry
        # Tapered pointed leaf/almond plan envelope matching #029/#031/#032 overhead drone!
        env = max(0.09, math.cos(ty * math.pi * 0.49) ** 0.82)
        x_west = -18.2 - 8.2 * env
        x_east = -15.0 + 17.2 * (env ** 1.08)
        top_row, bot_row, tgrid, bgrid = [], [], [], []
        for ix in range(n_chord + 1):
            u = ix / float(n_chord)
            lx = x_west + u * (x_east - x_west)
            zt = canopy_z(lx, ly)
            thick = 0.24 + 0.52 * math.sin(u * math.pi)
            top_row.append((lx, ly, zt + 0.14))
            bot_row.append((lx, ly, zt - 0.10))
            tgrid.append((lx, ly, zt - 0.08))
            bgrid.append((lx, ly, zt - thick))
        shell_secs.append(top_row + list(reversed(bot_row)))
        top_pts_grid.append(tgrid)
        bot_pts_grid.append(bgrid)
    # Main canopy skin in weathered dark terracotta-brown ribbed metal (#029/#031/#032)
    fr.loft(body, shell_secs, 'stand_canopy_rust')

    # Crisp White/Silver Curved Perimeter Fascia Rim & Standing-Seam Transverse Roof Ribs (#029/#032!)
    for iy in range(n_span):
        fr.rod(truss, shell_secs[iy][0], shell_secs[iy + 1][0], 0.24, 'stand_concrete')
        fr.rod(truss, shell_secs[iy][n_chord], shell_secs[iy + 1][n_chord], 0.24, 'stand_concrete')
    for iy in range(1, n_span):
        trow = shell_secs[iy][:n_chord + 1]
        for ix in range(n_chord):
            p0 = (trow[ix][0], trow[ix][1], trow[ix][2] + 0.05)
            p1 = (trow[ix + 1][0], trow[ix + 1][1], trow[ix + 1][2] + 0.05)
            fr.rod(truss, p0, p1, 0.055, 'stand_beam_silver')

    # Vivid Stepped Sky-Blue Central Skylight Panel Blocks on Canopy Crown (#029/#031/#032 iconic motif!)
    blue_strips = [
        (11, 15, 3, 9),
        (15, 19, 1, 7),
        (19, 23, 2, 8),
        (13, 21, 5, 10),
    ]
    for iy0, iy1, ix0, ix1 in blue_strips:
        b_secs = []
        for iy in range(iy0, iy1 + 1):
            trow = shell_secs[iy][:n_chord + 1]
            sub_top = [(trow[ix][0], trow[ix][1], trow[ix][2] + 0.11) for ix in range(ix0, ix1 + 1)]
            sub_bot = [(trow[ix][0], trow[ix][1], trow[ix][2] + 0.01) for ix in range(ix1, ix0 - 1, -1)]
            b_secs.append(sub_top + sub_bot)
        fr.loft(body, b_secs, 'stand_canopy_blue')

    # True 3D Double-Layer Dark-Steel Space-Frame Truss Lattice (lower chords + diagonals + web struts, ref_06/08!)
    for iy in range(0, n_span + 1, 2):
        brow = bot_pts_grid[iy]
        trow = top_pts_grid[iy]
        for ix in range(len(brow) - 1):
            fr.rod(truss, brow[ix], brow[ix + 1], 0.13, 'stand_truss_dark')
            # Diagonal web struts tying lower chord up to top roof deck!
            fr.rod(truss, brow[ix], trow[ix + 1], 0.065, 'stand_truss_dark')
        if iy + 2 <= n_span:
            brow_n = bot_pts_grid[iy + 2]
            for ix in range(len(brow)):
                fr.rod(truss, brow[ix], brow_n[ix], 0.11, 'stand_truss_dark')
                if ix < len(brow) - 1:
                    fr.rod(truss, brow[ix], brow_n[ix + 1], 0.075, 'stand_truss_dark')
                    fr.rod(truss, brow[ix + 1], brow_n[ix], 0.075, 'stand_truss_dark')

    # Concrete Pedestals & Angled V-Strut Steel Columns holding Canopy (ref_sign_stand_drum_8k & ref_06)
    for sy in (-20.0, -11.5, -3.0, 6.0, 14.5, 24.0):
        base_x = -16.8 if abs(sy - rot_yc) > 15.0 else -18.2
        base_z = 8.9 if abs(sy - rot_yc) > 15.0 else 9.9
        fr.box(body, (base_x, sy, base_z + 0.55), (0.85, 0.85, 1.30), 'stand_concrete')
        top_z = canopy_z(base_x, sy) - 0.30
        fr.rod(truss, (base_x, sy, base_z + 1.10), (base_x - 2.2, sy, canopy_z(base_x - 2.2, sy) - 0.25), 0.22, 'stand_truss_dark', sides=6)
        fr.rod(truss, (base_x, sy, base_z + 1.10), (base_x + 2.8, sy, canopy_z(base_x + 2.8, sy) - 0.30), 0.22, 'stand_truss_dark', sides=6)
        fr.rod(truss, (base_x, sy, base_z + 1.10), (base_x, sy, top_z), 0.24, 'stand_truss_dark', sides=6)

    # 7. Elevated Perimeter Grey Steel Box-Girder Wing Frames over South & North Wings (ref_06/07/08!)
    for end_sign, wy0, wy1 in [(-1.0, -L_HALF + 0.45, -24.5), (1.0, 29.5, L_HALF - 0.45)]:
        fr.rod(truss, (-17.25, wy0, 10.65), (-17.25, wy1, 11.25), 0.55, 'stand_beam_silver', depth=0.62)
        n_p = 5
        for ip in range(n_p + 1):
            t = ip / float(n_p)
            py = wy0 + t * (wy1 - wy0)
            pz_top = 10.65 + t * 0.60
            fr.box(truss, (-17.25, py, 0.5 * (7.5 + pz_top)), (0.46, 0.52, pz_top - 7.4), 'stand_beam_silver')
        ey = end_sign * (L_HALF - 0.45)
        fr.rod(truss, (-17.25, ey, 10.65), (-0.4, ey, 4.75), 0.55, 'stand_beam_silver', depth=0.58)
        for px, pz_b, pz_t in [(-16.2, 9.2, 10.3), (-8.5, 6.7, 7.6), (-0.5, 3.5, 4.75)]:
            fr.box(truss, (px, ey, 0.5 * (pz_b + pz_t)), (0.48, 0.48, pz_t - pz_b + 0.15), 'stand_beam_silver')

    _tag(body.finish(bevel=0.018), SURVEY_STAND_OSM)
    _tag(truss.finish(bevel=0), SURVEY_STAND_OSM)
    _tag(glass.finish(bevel=0), SURVEY_STAND_OSM)


# =============================================================================
# 2. BADMINTON / TENNIS MULTI-PURPOSE HALL — gym_yuwang_hall (羽网多功能球馆)
# =============================================================================
def build_yuwang_gym(model):
    """Build gym_yuwang_hall aligned 1:1 to campus.json 5-vertex footprint."""
    fr = LocalFrame((296.5, 473.25), math.radians(-45.406))

    body = model.part('SM4_Gym_Body')
    louvers = model.part('SM4_Gym_Louvers')
    roof = model.part('SM4_Gym_Roof')

    L = 100.40
    W = 38.40
    y_sw = -W * 0.5
    y_ne = W * 0.5

    # 1. Perimeter 3-Step Granite Plinth along SW & SE (ref_01)
    for st in range(3):
        off = 1.15 - st * 0.36
        fr.box(body, (0.0, 0.0, 0.10 + st * 0.14), (L + 2 * off, W + 2 * off, 0.20 + st * 0.14), 'plaza_granite')

    # 2. Main Structural White-Tile Hall Core (recessed 1.05m inside SW outer facade for true shadow depth)
    fr.box(body, (-0.8, 0.10, 6.80), (96.0, 36.2, 12.80), 'gym_white_tile')
    fr.box(body, (-0.2, y_ne - 0.3, 0.56), (L + 0.08, 0.70, 0.42), 'gym_dark_tile')
    fr.box(body, (-49.6, 0.0, 0.56), (1.10, W + 0.08, 0.42), 'gym_dark_tile')

    # 3. SOUTHWEST FACADE (ly = -19.20 — ref_01_gym_sw_facade_8k.png!)
    fr.box(body, (-3.4, y_sw + 0.55, 12.68), (L - 6.4, 1.10, 1.06), 'gym_white_tile')
    fr.box(roof, (-0.2, 0.0, 13.34), (L + 0.16, W + 0.16, 0.28), 'gym_dark_tile')

    n_sw_bays = 16
    sw_x0, sw_x1 = -48.0, 41.6
    bw = (sw_x1 - sw_x0) / n_sw_bays
    pier_w = 1.32
    door_bays = {1, 3, 5, 7, 9, 11, 13}

    for ib in range(n_sw_bays + 1):
        px = sw_x0 + ib * bw
        fr.box(body, (px, y_sw + 0.55, 6.30), (pier_w, 1.10, 11.80), 'gym_white_tile')
        # Subtle ceramic-tile horizontal expansion reveals on each SW white pier (ref_01!)
        for jz in (3.68, 6.50, 9.35, 12.15):
            fr.box(louvers, (px, y_sw - 0.01, jz), (pier_w + 0.02, 0.04, 0.045), 'joint')
        if ib < n_sw_bays:
            bx0 = px + 0.5 * pier_w
            bx1 = px + bw - 0.5 * pier_w
            bxm = 0.5 * (bx0 + bx1)
            open_w = bx1 - bx0

            if ib in door_bays:
                dw = 2.40
                side_w = 0.5 * (open_w - dw)
                fr.box(body, (bx0 + 0.5 * side_w, y_sw + 0.55, 2.04), (side_w + 0.04, 1.10, 3.28), 'gym_white_tile')
                fr.box(body, (bx1 - 0.5 * side_w, y_sw + 0.55, 2.04), (side_w + 0.04, 1.10, 3.28), 'gym_white_tile')
                fr.box(body, (bxm, y_sw + 0.55, 3.42), (dw + 0.08, 1.10, 0.52), 'gym_white_tile')
                fr.box(louvers, (bxm, y_sw + 1.02, 1.78), (dw, 0.16, 2.76), 'gym_dark_tile')
                fr.box(louvers, (bxm, y_sw + 0.94, 1.78), (0.06, 0.08, 2.76), 'gym_door_grey')
                fr.box(louvers, (bxm - 0.25, y_sw + 0.92, 1.40), (0.04, 0.08, 0.55), 'silver')
                fr.box(louvers, (bxm + 0.25, y_sw + 0.92, 1.40), (0.04, 0.08, 0.55), 'silver')
                fr.box(louvers, (bx0 + side_w + 0.05, y_sw + 0.55, 1.78), (0.10, 1.08, 2.76), 'gym_dark_tile')
                fr.box(louvers, (bx1 - side_w - 0.05, y_sw + 0.55, 1.78), (0.10, 1.08, 2.76), 'gym_dark_tile')
            else:
                fr.box(body, (bxm, y_sw + 0.55, 2.04), (open_w + 0.04, 1.10, 3.28), 'gym_white_tile')

            # Upper Bay (z=3.68..12.15): 7 crisp vertical white louver fins + narrow dark glass slit window (ref_01!)
            n_fins = 7
            fin_zone = open_w * 0.68
            for fi in range(n_fins):
                fx = bx0 + 0.24 + fi * (fin_zone - 0.30) / (n_fins - 1)
                fr.box(louvers, (fx, y_sw + 0.55, 7.92), (0.11, 0.86, 8.46), 'gym_white_tile')
            # Crisp aluminum sill flashing under louvers & window (ref_01!)
            fr.box(louvers, (bxm, y_sw + 0.52, 3.69), (open_w + 0.04, 1.08, 0.06), 'silver')
            wx = bx1 - 0.52
            fr.box(louvers, (wx, y_sw + 1.00, 7.92), (0.76, 0.12, 8.44), 'spandrel')
            for tz in (3.74, 5.82, 7.92, 10.02, 12.08):
                fr.box(louvers, (wx, y_sw + 0.92, tz), (0.86, 0.18, 0.10), 'gym_dark_tile')
            for sx in (wx - 0.40, wx + 0.40):
                fr.box(louvers, (sx, y_sw + 0.92, 7.92), (0.09, 0.18, 8.46), 'gym_dark_tile')

    # 4. SOUTHEAST SCULPTURAL CANTILEVERED PORTAL CORNER & 7-BAY VERTICAL GLASS ENTRY (#032 & ref_02!)
    # Crisp white front wall + open shadowed vertical slot + lower stepped SE front hall with 7 dark vertical slots!
    fr.box(body, (45.2, y_sw + 0.65, 6.80), (7.20, 1.30, 12.80), 'gym_white_tile')
    fr.box(body, (48.2, y_sw + 3.6, 12.15), (1.30, 6.00, 2.10), 'gym_white_tile')
    fr.box(body, (45.2, y_sw + 0.65, 0.56), (7.28, 1.36, 0.42), 'gym_dark_tile')
    # Lower stepped SE front entrance volume (lx = +42..+51.6, ly = -16.5..+7.5, h = 11.4m) with 7 crisp dark glass slots (#032!)
    fr.box(body, (47.8, -4.5, 5.70), (7.60, 24.0, 10.80), 'gym_white_tile')
    fr.box(body, (47.8, -4.5, 0.56), (7.68, 24.08, 0.42), 'gym_dark_tile')
    # Stepped lower silver-grey standing-seam metal roof over SE front entry hall (#032 foreground!)
    se_r_w = [(41.8, -16.2, 11.15), (41.8, -4.5, 11.85), (41.8, 7.2, 11.15), (41.8, 7.2, 10.90), (41.8, -16.2, 10.90)]
    se_r_e = [(51.4, y, z) for _, y, z in se_r_w]
    fr.loft(roof, [se_r_w, se_r_e], 'gym_roof_metal')
    # 7 Tall Dark Recessed Glass Vertical Bays across SE Front Facade (lx = 51.6, ly = -14.2..+5.0, #032!)
    for si in range(7):
        sy_b = -13.6 + si * 2.95
        fr.box(louvers, (51.62, sy_b, 5.20), (0.24, 1.48, 8.60), 'spandrel')
        fr.box(louvers, (51.70, sy_b - 0.76, 5.20), (0.14, 0.10, 8.64), 'gym_dark_tile')
        fr.box(louvers, (51.70, sy_b + 0.76, 5.20), (0.14, 0.10, 8.64), 'gym_dark_tile')
        for hz in (1.00, 3.80, 6.60, 9.45):
            fr.box(louvers, (51.70, sy_b, hz), (0.14, 1.56, 0.10), 'gym_dark_tile')

    # 5. SWEEPING CURVED EAST ANNEX WING (along SE/E corner, #032 right side & ref_04!)
    ann_pts = [
        (46.0, 5.8), (52.0, 6.2), (55.0, 9.8), (55.4, 14.5), (53.6, 18.4), (49.4, 20.6), (44.0, 20.4), (44.0, 5.8),
    ]
    ann_s0 = [(x, y, 0.40) for x, y in ann_pts]
    ann_s1 = [(x, y, 8.35 - 0.11 * max(0.0, y - 5.8)) for x, y in ann_pts]
    fr.loft(body, [ann_s0, ann_s1], 'gym_white_tile')
    # Recessed dark flat roof membrane inside curved white annex parapet (#032!)
    ann_in = _offset_ccw(_ensure_ccw(ann_pts), -0.65)
    ann_m0 = [(x, y, 7.60 - 0.11 * max(0.0, y - 5.8)) for x, y in ann_in]
    ann_m1 = [(x, y, 8.05 - 0.11 * max(0.0, y - 5.8)) for x, y in ann_in]
    fr.loft(roof, [ann_m0, ann_m1], 'gym_dark_tile')
    ann_c0 = [(x, y, 8.35 - 0.11 * max(0.0, y - 5.8)) for x, y in ann_pts]
    ann_c1 = [(x, y, 8.62 - 0.11 * max(0.0, y - 5.8)) for x, y in ann_pts]
    fr.loft(roof, [ann_c0, ann_c1], 'gym_dark_tile')
    fr.box(louvers, (54.85, 13.5, 2.10), (1.30, 3.40, 3.40), 'reveal')
    fr.box(louvers, (54.55, 14.1, 2.10), (0.46, 0.46, 3.40), 'gym_dark_tile')
    for wy, wz, ws in [(9.5, 5.2, 1.55), (15.5, 4.8, 1.45), (11.2, 2.45, 0.85)]:
        fr.box(louvers, (55.15, wy, wz), (0.20, ws, ws), 'gym_dark_tile')
        fr.box(louvers, (55.21, wy, wz), (0.12, ws - 0.18, ws - 0.18), 'spandrel')

    # 6. NORTHEAST FACADE (ly = +19.20 — ref_03_gym_ne_facade_8k.png!)
    n_ne_bays = 16
    ne_x0, ne_x1 = -48.4, 48.0
    nbw = (ne_x1 - ne_x0) / n_ne_bays
    fr.box(body, (-0.2, y_ne - 0.72, 6.80), (96.4, 0.55, 12.60), 'gym_dark_tile')
    for ib in range(n_ne_bays + 1):
        px = ne_x0 + ib * nbw
        fr.box(body, (px, y_ne - 0.35, 6.80), (1.58, 1.15, 12.80), 'gym_white_tile')
        for jz in (3.68, 6.50, 9.35, 12.15):
            fr.box(louvers, (px, y_ne + 0.23, jz), (1.60, 0.04, 0.045), 'joint')
        if ib < n_ne_bays:
            bxm = px + 0.5 * nbw
            fr.box(louvers, (bxm, y_ne - 0.42, 8.40), (1.82, 0.16, 5.45), 'spandrel')
            for hz in (5.72, 7.05, 8.40, 9.75, 11.08):
                fr.box(louvers, (bxm, y_ne - 0.34, hz), (1.92, 0.24, 0.12), 'gym_dark_tile')
            for sx in (bxm - 0.90, bxm + 0.90):
                fr.box(louvers, (sx, y_ne - 0.34, 8.40), (0.12, 0.24, 5.50), 'gym_dark_tile')
            if ib % 2 == 1:
                fr.box(louvers, (bxm, y_ne - 0.40, 1.55), (2.25, 0.20, 2.80), 'gym_door_grey')
                fr.box(louvers, (bxm, y_ne - 0.30, 1.55), (0.07, 0.14, 2.80), 'gym_dark_tile')
                fr.box(louvers, (bxm, y_ne + 0.38, 3.68), (2.95, 1.72, 0.30), 'gym_dark_tile')
                # Twin steel canopy suspension tie rods & soffit bulkhead light (ref_03!)
                for sx in (bxm - 1.15, bxm + 1.15):
                    fr.rod(louvers, (sx, y_ne - 0.35, 4.75), (sx, y_ne + 1.05, 3.80), 0.045, 'stand_truss_dark')
                fr.box(louvers, (bxm, y_ne + 0.35, 3.50), (0.36, 0.36, 0.08), 'light')

    # 7. NORTHWEST END FACADE (lx = -50.2 — S16_gym_NW!)
    fr.box(body, (-49.65, 0.0, 6.80), (1.20, W - 0.2, 12.80), 'gym_white_tile')
    fr.box(body, (-50.05, 12.2, 2.55), (1.60, 13.8, 4.30), 'gym_dark_tile')
    for wy in (-12.0, -9.2, -6.4, -3.6, -0.8, 2.0, 4.8, 7.6, 10.4):
        fr.box(louvers, (-50.30, wy, 9.20), (0.18, 0.78, 3.85), 'gym_dark_tile')
        fr.box(louvers, (-50.25, wy, 9.20), (0.12, 0.58, 3.65), 'spandrel')

    # 8. LOW-PITCHED STANDING-SEAM METAL ROOF + 3 TRANSVERSE SKYLIGHT BANDS (#032 drone verified!)
    # Main pitched hall roof terminates at lx=+42.0 where it steps cleanly down to the SE entrance hall roof!
    r_sec_w = [(-49.6, -18.7, 13.15), (-49.6, 0.0, 14.38), (-49.6, 18.7, 13.15), (-49.6, 18.7, 12.85), (-49.6, -18.7, 12.85)]
    r_sec_e = [(42.2, y, z) for _, y, z in r_sec_w]
    fr.loft(roof, [r_sec_w, r_sec_e], 'gym_roof_metal')
    # Central longitudinal ridge flashing cap
    fr.box(louvers, (-3.7, 0.0, 14.44), (91.8, 0.42, 0.14), 'gym_dark_tile')
    # 3 Crisp TRANSVERSE Gridded Skylight Bands across NW half of roof (#032 top of gym!)
    for sx in (-43.2, -31.8, -20.4):
        sk_w = [(sx - 1.35, -18.1, 13.34), (sx - 1.35, 0.0, 14.56), (sx - 1.35, 18.1, 13.34),
                (sx - 1.35, 18.1, 13.14), (sx - 1.35, 0.0, 14.36), (sx - 1.35, -18.1, 13.14)]
        sk_e = [(sx + 1.35, y, z) for _, y, z in sk_w]
        fr.loft(roof, [sk_w, sk_e], 'gym_skylight')
        for edge_dx in (-1.38, 1.38):
            fr.rod(louvers, (sx + edge_dx, -18.2, 13.36), (sx + edge_dx, 0.0, 14.58), 0.12, 'gym_dark_tile')
            fr.rod(louvers, (sx + edge_dx, 0.0, 14.58), (sx + edge_dx, 18.2, 13.36), 0.12, 'gym_dark_tile')
        for my in range(-16, 18, 2):
            zm = 14.58 - abs(my) * (1.22 / 18.2)
            fr.box(louvers, (sx, float(my), zm), (2.78, 0.08, 0.12), 'gym_dark_tile')
    # 2 Subtle Mid-Span Translucent Panel Strips (#032 mid-roof) + standing-seam ribs every 6m
    for sx in (-4.5, 12.5):
        sk_w = [(sx - 2.2, -18.0, 13.28), (sx - 2.2, 0.0, 14.50), (sx - 2.2, 18.0, 13.28),
                (sx - 2.2, 18.0, 13.16), (sx - 2.2, 0.0, 14.38), (sx - 2.2, -18.0, 13.16)]
        sk_e = [(sx + 2.2, y, z) for _, y, z in sk_w]
        fr.loft(roof, [sk_w, sk_e], 'gym_skylight')
    for rx in range(-44, 42, 6):
        fr.rod(louvers, (rx, -18.5, 13.24), (rx, 0.0, 14.46), 0.14, 'gym_roof_metal', depth=0.14)
        fr.rod(louvers, (rx, 0.0, 14.46), (rx, 18.5, 13.24), 0.14, 'gym_roof_metal', depth=0.14)

    _tag(body.finish(bevel=0.018), SURVEY_GYM_OSM)
    _tag(louvers.finish(bevel=0), SURVEY_GYM_OSM)
    _tag(roof.finish(bevel=0.012), SURVEY_GYM_OSM)


# =============================================================================
# 3. LIBICONG MUSIC & DANCE COLLEGE — libicong_music_wing (李碧葱音乐舞蹈大楼)
# =============================================================================
def build_libicong_music_college(model):
    """Build libicong_music_wing (7F sculptural Grand-Piano complex, ~26.8m tall) aligned to campus.json."""
    fr = LocalFrame((350.0, 0.0), 0.0)

    body = model.part('SM4_Music_Body')
    ribbons = model.part('SM4_Music_Ribbons')
    glass = model.part('SM4_Music_Glass')
    sign = model.part('SM4_Music_Sign')

    piano_ctrl = [
        (-21.2, -145.5),  # [9] SW rounded west lobe tip
        (-20.2, -139.2),  # [0] W tip
        (-13.8, -133.5),  # [1] NW west lobe shoulder
        (11.5,  -144.8),  # [2] Central north waist
        (31.2,  -123.2),  # [3] N peak of east wing
        (58.8,  -135.8),  # [4] NE east lobe shoulder
        (62.2,  -146.8),  # [5] E rounded nose
        (56.0,  -152.2),  # [6] SE east lobe tip
        (42.2,  -146.2),  # [7] Concave S-notch between main body and east wing (ref_12/13!)
        (32.5,  -150.5),  # Mid south curve
        (13.2,  -160.8),  # [8] South main entrance bulge
        (-4.5,  -153.2),  # SW studio-box edge
    ]
    piano_loop = _ensure_ccw(_round_poly(piano_ctrl, samples_per_corner=5, radius=4.2))
    piano_in_glass = _offset_ccw(piano_loop, -0.38)
    piano_in_core  = _offset_ccw(piano_loop, -0.92)
    piano_out_rib  = _offset_ccw(piano_loop, +0.28)
    piano_out_lip  = _offset_ccw(piano_loop, +0.16)

    # 1. 4F–7F SWEEPING GRAND-PIANO RIBBON TOWER (z = 11.4 .. 25.35m, 4 floors x 3.45m — ref_11/12/13!)
    body.prism(piano_in_core, 11.40, 24.75, 'core')
    body.prism(piano_in_glass, 24.45, 24.85, 'terracotta_roof')
    _poly_ring(body, piano_loop, piano_in_core, 24.65, 25.35, 'piano_ribbon')
    for k in range(3):
        _poly_ring(ribbons, piano_out_rib, piano_loop, 24.70 + k * 0.22, 24.79 + k * 0.22, 'piano_ribbon')

    # 4 Alternating Floors of Recessed Blue Curtain Wall + Fine 5-Blade Horizontal White Louver Ribbon Grilles!
    fl_zs = [11.40, 14.80, 18.20, 21.60]
    for fz in fl_zs:
        _poly_ring(body, piano_loop, piano_in_core, fz, fz + 1.26, 'piano_ribbon')
        # 5 crisp fine horizontal aluminum louver grille bars per floor (matching ref_12 high-res close-up!)
        for k in range(5):
            lz0 = fz + 0.09 + k * 0.23
            _poly_ring(ribbons, piano_out_rib, piano_loop, lz0, lz0 + 0.085, 'piano_ribbon')
        _poly_ring(ribbons, piano_out_lip, piano_in_glass, fz + 1.24, fz + 1.32, 'silver')
        _poly_ring(ribbons, piano_out_lip, piano_in_glass, fz + 3.34, fz + 3.42, 'silver')
        _poly_ring(glass, piano_in_glass, piano_in_core, fz + 1.30, fz + 3.36, 'piano_glass')

    # Vertical mullions, operable awning window frames & louver clip fins around 4F-7F curved perimeter!
    n_p = len(piano_loop)
    acc = 0.0
    mullion_step = 1.85
    m_idx = 0
    for i in range(n_p):
        p0 = piano_loop[i]
        p1 = piano_loop[(i + 1) % n_p]
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg < 1e-4:
            continue
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        nx, ny = (p1[1] - p0[1]) / seg, -(p1[0] - p0[0]) / seg
        d = acc
        while d < seg:
            t = d / seg
            mx = p0[0] + (p1[0] - p0[0]) * t
            my = p0[1] + (p1[1] - p0[1]) * t
            ribbons.box((mx - nx * 0.32, my - ny * 0.32, 18.25), (0.08, 0.16, 13.45), 'silver', a=ang)
            for fl_i, fz in enumerate(fl_zs):
                ribbons.box((mx + nx * 0.16, my + ny * 0.16, fz + 0.62), (0.06, 0.24, 1.18), 'piano_ribbon', a=ang)
                # Horizontal operable transom bar + true 3D bottom-hung open awning window sash accents (ref_11/12/13!)
                if (m_idx + fl_i) % 2 == 0:
                    ribbons.box((mx - nx * 0.28, my - ny * 0.28, fz + 2.04), (1.72, 0.14, 0.07), 'silver', a=ang)
                    # Outward-tilted awning window sash bottom rail & twin side stays (ref_12!)
                    ribbons.box((mx - nx * 0.14, my - ny * 0.14, fz + 1.44), (1.58, 0.16, 0.07), 'stand_truss_dark', a=ang)
                    tx_d, ty_d = math.cos(ang) * 0.76, math.sin(ang) * 0.76
                    for sgn in (-1.0, 1.0):
                        p_top = (mx + sgn * tx_d - nx * 0.30, my + sgn * ty_d - ny * 0.30, fz + 2.04)
                        p_bot = (mx + sgn * tx_d - nx * 0.12, my + sgn * ty_d - ny * 0.12, fz + 1.44)
                        ribbons.rod(p_top, p_bot, 0.055, 'stand_truss_dark')
            d += mullion_step
            m_idx += 1
        acc = d - seg

    # Curved White Horizontal Sky-Ribbon Bridge spanning across East S-Notch at roof level (ref_12 top right!)
    fr.rod(ribbons, (35.5, -148.8, 25.00), (52.0, -150.5, 25.00), 0.72, 'piano_ribbon', depth=0.72)

    # 2 Rounded Cylindrical Roof Stair/Elevator Penthouses + Central North Staircase Tower + Triangular Skylight (#006!)
    for cx, cy, cr, ch in [(-14.5, -138.5, 3.6, 26.85), (54.5, -143.0, 3.8, 26.95)]:
        _cyl_ring(body, cx, cy, cr, cr - 0.35, cr, cr - 0.35, 24.70, ch, 28, 'piano_ribbon')
        cap_pts = [(cx + cr * math.cos(k * TAU / 28), cy + cr * math.sin(k * TAU / 28)) for k in range(28)]
        body.prism(cap_pts, ch - 0.20, ch, 'piano_ribbon')
        _cyl_ring(ribbons, cx, cy, cr + 0.06, cr - 0.02, cr + 0.06, cr - 0.02, ch - 0.72, ch - 0.42, 28, 'stand_truss_dark')

    # Prominent Central North-Facing Rectangular Elevator/Stair Tower rising above 7F roof (#006 top-center!)
    st_ang = math.radians(-24.0)
    body.box((22.5, -141.2, 27.15), (9.8, 5.4, 4.90), 'fujian_granite', a=st_ang)
    body.box((22.5, -141.2, 29.68), (10.1, 5.7, 0.24), 'fujian_granite_dk', a=st_ang)
    # Recessed dark vertical stair windows on north & south faces of central roof tower (#006!)
    for d_off in (-2.72, 2.72):
        wx_t = 22.5 - d_off * math.sin(st_ang)
        wy_t = -141.2 + d_off * math.cos(st_ang)
        glass.box((wx_t, wy_t, 27.35), (1.35, 0.16, 2.65), 'reveal', a=st_ang)
        ribbons.box((wx_t, wy_t, 27.35), (1.42, 0.20, 0.08), 'stand_truss_dark', a=st_ang)
    for k in range(3):
        ribbons.box((22.5, -141.2, 25.05 + k * 0.28), (10.0, 5.55, 0.08), 'silver', a=st_ang)

    # Iconic Triangular Glass Skylight on 7F East-Lobe Terracotta Roof beside Central Tower (#006 left roof!)
    tri_pts = _ensure_ccw([(31.0, -135.2), (43.5, -138.8), (35.8, -145.6)])
    tri_in = _offset_ccw(tri_pts, -0.45)
    body.prism(tri_pts, 24.75, 25.45, 'fujian_granite_dk')
    glass.prism(tri_in, 25.40, 25.88, 'skylight_glass')
    # Silver skylight ridge & framing ribs
    for ti in range(3):
        p0, p1 = tri_in[ti], tri_in[(ti + 1) % 3]
        ribbons.rod((p0[0], p0[1], 25.92), (p1[0], p1[1], 25.92), 0.12, 'silver')
    tri_c = (sum(p[0] for p in tri_in) / 3.0, sum(p[1] for p in tri_in) / 3.0)
    for p0 in tri_in:
        ribbons.rod((p0[0], p0[1], 25.90), (tri_c[0], tri_c[1], 26.28), 0.10, 'silver')

    # 2. NW CURVED RED-ROOF PIANO-TAIL WING (79m Batch 2 drone #006 verified — previously P0 blind spot!)
    fan_ctrl = [
        (-22.5, -141.0), (-20.0, -126.5), (-8.5, -118.5), (6.5, -118.0),
        (14.0, -128.0), (11.5, -144.8), (-13.8, -133.5),
    ]
    fan_loop = _ensure_ccw(_round_poly(fan_ctrl, samples_per_corner=5, radius=3.6))
    fan_in = _offset_ccw(fan_loop, -0.62)
    fan_out = _offset_ccw(fan_loop, +0.08)
    body.prism(_offset_ccw(fan_loop, +0.16), 0.0, 1.45, 'rustic_granite')
    body.prism(fan_loop, 1.40, 9.85, 'fujian_granite')
    body.prism(fan_in, 9.85, 10.18, 'terracotta_roof')
    _poly_ring(body, fan_loop, fan_in, 9.85, 10.78, 'fujian_granite')
    _poly_ring(ribbons, _offset_ccw(fan_loop, +0.06), fan_in, 10.74, 10.90, 'fujian_granite_dk')
    # Horizontal stone course bands wrapping the curved NW piano-tail outer drum (#006!)
    for gz in (2.55, 4.35, 6.25, 8.20, 9.55):
        _poly_ring(ribbons, fan_out, fan_loop, gz, gz + 0.16, 'fujian_granite_dk')
    # Continuous curved upper-level recessed dark horizontal window ribbon along outer NW arc (#006!)
    for i in range(len(fan_loop)):
        p0, p1 = fan_loop[i], fan_loop[(i + 1) % len(fan_loop)]
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        # Outer north/northwest facing arc (y > -131)
        if my < -130.5:
            continue
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg < 0.35:
            continue
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        nx, ny = (p1[1] - p0[1]) / seg, -(p1[0] - p0[0]) / seg
        # Recessed dark ribbon window strip (z = 4.65..6.05) + upper/lower dark sills + vertical mullions
        glass.box((mx + nx * 0.04, my + ny * 0.04, 5.35), (seg + 0.04, 0.14, 1.36), 'piano_glass', a=ang)
        ribbons.box((mx + nx * 0.09, my + ny * 0.09, 6.06), (seg + 0.06, 0.12, 0.09), 'stand_truss_dark', a=ang)
        ribbons.box((mx + nx * 0.09, my + ny * 0.09, 4.64), (seg + 0.06, 0.12, 0.09), 'stand_truss_dark', a=ang)
        if i % 2 == 0:
            ribbons.box((mx + nx * 0.10, my + ny * 0.10, 5.35), (0.09, 0.14, 1.42), 'stand_truss_dark', a=ang)
        # Lower level recessed doorway/window accents along NW base (#006)
        if i % 3 == 0 and mx > -15.0:
            glass.box((mx + nx * 0.04, my + ny * 0.04, 2.05), (min(seg * 0.72, 2.2), 0.16, 1.95), 'reveal', a=ang)
    # Row of 6 white rooftop HVAC condenser / mechanical louver units along NW wing inner edge (#006 center!)
    for k in range(6):
        hx = -6.5 + k * 2.15
        hy = -132.5 - k * 0.62
        ribbons.box((hx, hy, 10.62), (1.35, 0.92, 0.88), 'piano_ribbon', a=math.radians(-16.0))
        ribbons.box((hx, hy, 11.08), (1.28, 0.86, 0.06), 'stand_truss_dark', a=math.radians(-16.0))

    # 1F–3F FUJIAN GRANITE SCULPTURAL PODIUM (z = 0..9.95m — ref_11/12/13/14!)
    pod_ctrl = [
        (5.5, -156.5), (14.5, -159.5), (34.5, -152.2), (56.5, -154.0),
        (62.8, -147.0), (59.0, -135.2), (31.0, -123.0), (11.5, -144.8), (2.0, -148.0),
    ]
    pod_loop = _ensure_ccw(_round_poly(pod_ctrl, samples_per_corner=4, radius=3.2))
    body.prism(_offset_ccw(pod_loop, +0.16), 0.0, 1.50, 'rustic_granite')
    body.prism(pod_loop, 1.45, 9.95, 'fujian_granite')
    for gz in (2.80, 4.35, 6.20, 7.95, 9.55):
        _poly_ring(ribbons, _offset_ccw(pod_loop, +0.06), pod_loop, gz, gz + 0.22, 'fujian_granite_dk')
    # Staggered split-face rusticated granite plinth blocks wrapping podium lower course (ref_12/14!)
    pod_out = _offset_ccw(pod_loop, +0.20)
    for i in range(len(pod_out)):
        p0, p1 = pod_out[i], pod_out[(i + 1) % len(pod_out)]
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg < 0.8:
            continue
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        n_b = max(1, int(seg / 1.45))
        for k in range(n_b):
            t = (k + 0.5) / n_b
            bx = p0[0] + (p1[0] - p0[0]) * t
            by = p0[1] + (p1[1] - p0[1]) * t
            for bi, bz in enumerate((0.35, 0.80, 1.25)):
                ribbons.box((bx, by, bz), (seg / n_b - 0.08, 0.12, 0.36), 'rustic_granite', a=ang)

    # 3F Recessed Translucent Sea-Green Frosted U-Channel Glass Gallery (z=9.85..11.45m, ref_11/12!)
    gal_loop = _offset_ccw(piano_loop, -1.05)
    gal_core = _offset_ccw(piano_loop, -1.45)
    body.prism(gal_core, 9.85, 11.45, 'core')
    _poly_ring(glass, gal_loop, gal_core, 9.90, 11.42, 'frosted_glass')
    for i in range(len(gal_loop)):
        p0, p1 = gal_loop[i], gal_loop[(i + 1) % len(gal_loop)]
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if seg < 0.4:
            continue
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        steps = max(1, int(seg / 0.85))
        for k in range(steps):
            t = (k + 0.5) / steps
            ribbons.box((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, 10.66),
                        (0.05, 0.08, 1.48), 'silver', a=ang)

    # 4. GRAND SOUTH ENTRANCE, S-WAVE ARCHED SKYLIGHT CANOPY & 3D 「李碧葱音乐舞蹈大楼」 (ref_12/13!)
    efr = LocalFrame((374.5, -158.6), math.radians(21.5))

    # Flat projecting granite entrance fascia & lintel (ly=-2.4..+0.8, z=4.15..5.25, ref_12)
    efr.box(body, (0.0, -0.8, 4.68), (25.2, 3.2, 1.12), 'fujian_granite')
    # Upper granite fascia wall behind skylight & lettering (front face at ly = -0.25)
    efr.box(body, (-0.2, 1.35, 7.65), (27.2, 3.20, 4.95), 'fujian_granite')
    efr.box(ribbons, (-0.2, -0.30, 9.75), (27.4, 0.18, 0.22), 'fujian_granite_dk')
    # Subtle granite horizontal course joints across upper fascia wall (ref_12)
    for gz in (6.15, 7.15, 8.15, 9.35):
        efr.box(ribbons, (-0.2, -0.26, gz), (27.2, 0.04, 0.04), 'joint')

    # 7 Broad Light-Granite Entrance Steps descending southward (ref_12)
    for st in range(7):
        efr.box(body, (-0.5, -2.2 - st * 0.48, 0.08 + (6 - st) * 0.14),
                (23.8 + st * 0.6, 0.56, 0.16 + (6 - st) * 0.14), 'plaza_granite')
    efr.box(body, (10.5, -5.8, 0.72), (1.35, 1.85, 1.44), 'fujian_granite_dk')
    efr.box(body, (10.5, -5.8, 1.52), (1.42, 1.92, 0.16), 'terracotta_roof')

    # TRUE DEEPLY RECESSED GROUND ENTRANCE ALCOVE + 6 VERTICAL EAST WINDOWS + WEST STRIP WINDOW (ref_12/13!)
    # Recessed dark back wall at ly=+0.75; front granite piers at ly=-0.65..+0.55 create 1.10m deep crisp shadows!
    efr.box(glass, (-0.2, 0.85, 2.55), (26.0, 0.50, 3.30), 'reveal')
    # Left (west) lower granite plinth + top lintel framing horizontal strip window (lx=-13.8..-6.2, z=1.95..3.55)
    efr.box(body, (-10.0, -0.10, 1.45), (7.6, 1.10, 1.00), 'fujian_granite')
    efr.box(body, (-10.0, -0.10, 3.88), (7.6, 1.10, 0.60), 'fujian_granite')
    efr.box(body, (-6.2, -0.10, 2.55), (0.65, 1.10, 3.30), 'fujian_granite')
    efr.box(glass, (-10.0, 0.28, 2.75), (7.20, 0.14, 1.65), 'glazing')
    for wx in (-13.4, -11.6, -9.8, -8.0):
        efr.box(ribbons, (wx, 0.20, 2.75), (0.12, 0.16, 1.68), 'stand_truss_dark')

    # Central Recessed Main Glass Entrance Doors (lx=-5.8..+1.8, deeply recessed at ly=+0.35!)
    efr.box(glass, (-2.0, 0.35, 2.55), (7.60, 0.14, 3.22), 'glazing')
    for dx in (-5.7, -3.9, -2.0, -0.1, 1.7):
        efr.box(ribbons, (dx, 0.25, 2.55), (0.14, 0.20, 3.24), 'stand_truss_dark')
    efr.box(ribbons, (-2.0, 0.25, 4.08), (7.60, 0.20, 0.14), 'stand_truss_dark')
    for hx in (-2.25, -1.75):
        efr.box(ribbons, (hx, 0.15, 2.05), (0.04, 0.08, 1.10), 'silver')

    # East 6 Narrow Vertical Recessed Windows separated by TRUE 0.62m granite piers (lx=+2.0..+12.2, ref_12/13!)
    efr.box(body, (2.35, -0.10, 2.55), (1.10, 1.10, 3.30), 'fujian_granite')
    efr.box(body, (7.4, -0.10, 1.15), (10.4, 1.10, 0.45), 'fujian_granite')
    efr.box(body, (7.4, -0.10, 3.98), (10.4, 1.10, 0.38), 'fujian_granite')
    for wi in range(6):
        wx = 3.55 + wi * 1.48
        # Stone pier to the right of each narrow vertical window
        efr.box(body, (wx + 0.74, -0.10, 2.55), (0.64, 1.10, 3.30), 'fujian_granite')
        # Deeply recessed glass + dark frame
        efr.box(glass, (wx, 0.32, 2.58), (0.86, 0.14, 2.48), 'glazing')
        efr.box(ribbons, (wx, 0.24, 2.58), (0.88, 0.14, 0.08), 'stand_truss_dark')
        efr.box(ribbons, (wx, 0.24, 3.76), (0.88, 0.14, 0.08), 'stand_truss_dark')

    # ICONIC S-WAVE DOUBLE-ARCH RIBBED GLASS SKYLIGHT CANOPY (z=5.20..7.85m, ref_12 & ref_13!)
    n_wave = 32
    wave_secs = []
    for iw in range(n_wave + 1):
        u = -1.0 + 2.0 * iw / n_wave
        lx = u * 12.6
        h1 = 2.65 * max(0.0, math.cos(((lx + 2.0) / 10.5) * math.pi * 0.5)) ** 1.35 if abs(lx + 2.0) < 10.5 else 0.0
        h2 = 1.45 * max(0.0, math.cos(((lx - 7.8) / 5.2) * math.pi * 0.5)) ** 1.25 if abs(lx - 7.8) < 5.2 else 0.0
        zh = max(0.18, h1, h2)
        sec = [
            (lx, -2.35, 5.24),
            (lx, -1.65, 5.24 + zh * 0.52),
            (lx, -0.95, 5.24 + zh * 0.88),
            (lx, -0.22, 5.24 + zh),
            (lx, -0.22, 5.06 + zh),
            (lx, -0.95, 5.06 + zh * 0.88),
            (lx, -1.65, 5.06 + zh * 0.52),
            (lx, -2.35, 5.06),
        ]
        wave_secs.append(sec)
    efr.loft(glass, wave_secs, 'skylight_glass')
    # Every arch rib + horizontal purlin cassette grid on S-wave skylight (ref_12!)
    for iw in range(0, n_wave + 1):
        sec = wave_secs[iw]
        w_rib = 0.095 if iw % 2 == 0 else 0.055
        efr.rod(ribbons, sec[0], sec[1], w_rib, 'silver')
        efr.rod(ribbons, sec[1], sec[2], w_rib, 'silver')
        efr.rod(ribbons, sec[2], sec[3], w_rib, 'silver')
    for iw in range(n_wave):
        efr.rod(ribbons, wave_secs[iw][0], wave_secs[iw + 1][0], 0.11, 'silver')
        efr.rod(ribbons, wave_secs[iw][1], wave_secs[iw + 1][1], 0.075, 'silver')
        efr.rod(ribbons, wave_secs[iw][2], wave_secs[iw + 1][2], 0.075, 'silver')
        efr.rod(ribbons, wave_secs[iw][3], wave_secs[iw + 1][3], 0.14, 'silver')

    # 3x3 & 2x2 Recessed Square Accent Window Grids with crisp dark perimeter shadow frames (ref_12!)
    for gx_base, gz_rows in [(-10.4, (7.6, 8.2, 8.8)), (6.6, (7.4, 8.0))]:
        for ix in range(3 if gx_base < 0 else 2):
            for gz in gz_rows:
                cx_w = gx_base + ix * 0.62
                efr.box(glass, (cx_w, -0.25, gz), (0.36, 0.04, 0.36), 'reveal')
                efr.box(ribbons, (cx_w, -0.28, gz - 0.19), (0.42, 0.08, 0.045), 'stand_truss_dark')
                efr.box(ribbons, (cx_w, -0.28, gz + 0.19), (0.42, 0.08, 0.045), 'stand_truss_dark')
                efr.box(ribbons, (cx_w - 0.19, -0.28, gz), (0.045, 0.08, 0.36), 'stand_truss_dark')
                efr.box(ribbons, (cx_w + 0.19, -0.28, gz), (0.045, 0.08, 0.36), 'stand_truss_dark')

    # 100% 8K-VERIFIED 3D METALLIC RAISED LETTERING: 「李碧葱音乐舞蹈大楼」 (ref_sign_libicong_8k.png!)
    efr.glyph(sign, 'zh_libicong_music_building', (-1.8, -0.25, 8.88), 0.82, 0.16, 'sign_chrome', facing='-y')

    # 5. WEST 3 CANTILEVERED GRANITE STUDIO BOXES + BANDED CYLINDRICAL PILOTIS + WEST STAIR DRUM (ref_09/11!)
    wfr = LocalFrame((346.0, -153.5), math.radians(-23.8))
    for bx in (-10.5, -1.2, 8.1):
        wfr.box(body, (bx, -1.6, 7.65), (8.2, 5.6, 0.90), 'fujian_granite')
        wfr.box(body, (bx, -1.6, 10.75), (8.2, 5.6, 0.90), 'fujian_granite')
        wfr.box(body, (bx - 3.65, -1.6, 9.20), (0.90, 5.6, 2.30), 'fujian_granite')
        wfr.box(body, (bx + 3.65, -1.6, 9.20), (0.90, 5.6, 2.30), 'fujian_granite')
        # Structural concrete transfer beam ribs under cantilevered box soffit (ref_09!)
        for rx in (bx - 2.2, bx + 2.2):
            wfr.box(body, (rx, -0.5, 6.98), (0.45, 7.2, 0.46), 'stand_concrete')
        wfr.box(body, (bx, 0.65, 9.20), (6.6, 1.10, 2.40), 'core')
        wfr.box(glass, (bx, -3.55, 9.20), (6.45, 0.14, 2.25), 'piano_glass')
        for mx in (-3.15, -1.60, 0.0, 1.60, 3.15):
            wfr.box(ribbons, (bx + mx, -3.62, 9.20), (0.10, 0.14, 2.28), 'stand_truss_dark')
        px, py = wfr.pt2(bx, -1.8)
        _cyl_ring(body, px, py, 1.05, 0.05, 1.05, 0.05, 0.0, 7.25, 24, 'fujian_granite')
        # Lower rusticated base drum & horizontal dark granite rings on pilotis (ref_09!)
        _cyl_ring(body, px, py, 1.12, 1.02, 1.12, 1.02, 1.8, 3.1, 24, 'rustic_granite')
        for cz in (3.6, 4.9, 6.2):
            _cyl_ring(ribbons, px, py, 1.10, 1.02, 1.10, 1.02, cz, cz + 0.36, 24, 'fujian_granite_dk')
        px2, py2 = wfr.pt2(bx, 2.8)
        _cyl_ring(body, px2, py2, 0.95, 0.05, 0.95, 0.05, 0.0, 11.4, 16, 'fujian_granite')

    # Giant West Cylindrical Stair/Elevator Drum with Rusticated Base & Vertical Blue-Glass Slit (ref_09 left!)
    dcx, dcy = wfr.pt2(-16.2, 2.5)
    _cyl_ring(body, dcx, dcy, 2.35, 0.10, 2.35, 0.10, 0.0, 11.45, 28, 'fujian_granite')
    _cyl_ring(body, dcx, dcy, 2.44, 2.32, 2.44, 2.32, 1.2, 3.2, 28, 'rustic_granite')
    for cz in (3.8, 5.6, 7.4, 9.2):
        _cyl_ring(ribbons, dcx, dcy, 2.41, 2.32, 2.41, 2.32, cz, cz + 0.42, 28, 'fujian_granite_dk')
    wfr.box(glass, (-18.48, 2.5, 5.8), (0.35, 0.95, 10.6), 'piano_glass')
    for tz in range(2, 11):
        wfr.box(ribbons, (-18.62, 2.5, float(tz)), (0.12, 1.02, 0.07), 'stand_truss_dark')

    # 6. EAST RAMPING GRANITE RETAINING WALL & FLUSH-EMBEDDED PUNCHED WINDOWS (ref_13/14!)
    rw_s0 = [(40.5, -155.8, 0.0), (62.8, -149.2, 0.0), (61.2, -147.6, 0.0), (39.8, -153.8, 0.0)]
    rw_s1 = [(40.5, -155.8, 2.2), (62.8, -149.2, 6.4), (61.2, -147.6, 6.4), (39.8, -153.8, 2.2)]
    body.loft([rw_s0, rw_s1], 'fujian_granite')
    # Place 2F/3F dark-framed punched windows FLUSH against the SE podium wall (zero floating!)
    # SE podium face runs from (34.5, -152.2) to (56.5, -154.0) -> world (384.5, -152.2) to (406.5, -154.0)
    east_fr = LocalFrame((395.5, -153.1), math.radians(-4.6))
    for ex in (-8.5, -5.8, -2.5, 0.2, 3.5, 6.2, 9.2):
        east_fr.box(glass, (ex, -0.05, 7.35), (1.35, 0.22, 1.85), 'glazing')
        east_fr.box(ribbons, (ex, -0.14, 7.35), (1.42, 0.14, 0.08), 'stand_truss_dark')
        east_fr.box(ribbons, (ex, -0.14, 8.22), (1.42, 0.14, 0.08), 'stand_truss_dark')
        east_fr.box(ribbons, (ex, -0.14, 6.46), (1.42, 0.14, 0.08), 'stand_truss_dark')
        east_fr.box(ribbons, (ex - 0.68, -0.14, 7.35), (0.08, 0.14, 1.85), 'stand_truss_dark')
        east_fr.box(ribbons, (ex + 0.68, -0.14, 7.35), (0.08, 0.14, 1.85), 'stand_truss_dark')

    # 7. NORTH BACK FACADE 1F-2F RECESSED WINDOWS & NE UNDERPASS PORTICO (Batch 2 drone #006 lower-left!)
    # North-northeast podium wall runs from (31.0, -123.0) to (59.0, -135.2) -> world (381.0, -123.0) to (409.0, -135.2)
    north_fr = LocalFrame((395.0, -129.1), math.radians(-23.5))
    # Sheltered recessed 1F-2F north entrance underpass bay near NW courtyard junction (#006 lower-center)
    north_fr.box(glass, (-11.5, 0.10, 3.25), (6.4, 0.45, 5.20), 'reveal')
    north_fr.box(ribbons, (-11.5, 0.35, 3.25), (6.5, 0.18, 0.12), 'stand_truss_dark')
    north_fr.box(ribbons, (-11.5, 0.35, 5.80), (6.5, 0.18, 0.14), 'stand_truss_dark')
    # Regular 1F & 2F recessed dark-framed windows along the north granite back wall (#006 lower-left)
    for nx_w in (-5.2, -1.6, 2.0, 5.6, 9.2, 12.2):
        for wz in (3.15, 6.85):
            north_fr.box(glass, (nx_w, 0.08, wz), (2.20, 0.24, 1.95), 'piano_glass')
            north_fr.box(ribbons, (nx_w, 0.20, wz + 0.98), (2.28, 0.14, 0.09), 'stand_truss_dark')
            north_fr.box(ribbons, (nx_w, 0.20, wz - 0.98), (2.28, 0.14, 0.09), 'stand_truss_dark')
            north_fr.box(ribbons, (nx_w, 0.20, wz), (0.09, 0.14, 1.95), 'stand_truss_dark')
            north_fr.box(ribbons, (nx_w - 1.10, 0.20, wz), (0.09, 0.14, 1.95), 'stand_truss_dark')
            north_fr.box(ribbons, (nx_w + 1.10, 0.20, wz), (0.09, 0.14, 1.95), 'stand_truss_dark')

    _tag(body.finish(bevel=0.018), SURVEY_MUSIC_OSM)
    _tag(ribbons.finish(bevel=0), SURVEY_MUSIC_OSM)
    _tag(glass.finish(bevel=0), SURVEY_MUSIC_OSM)
    _tag(sign.finish(bevel=0), SURVEY_MUSIC_SIGN)


# =============================================================================
# 4. LIBICONG CONCERT HALL — libicong_concert_hall (李碧葱音乐厅)
# =============================================================================
def build_libicong_concert_hall(model):
    """Build libicong_concert_hall aligned 1:1 to campus.json R=13.50m circle at (346.0, -170.0)."""
    cx, cy = 346.0 - ORIGIN[0], -170.0 - ORIGIN[1]
    body = model.part('SM4_Concert_Body')
    trim = model.part('SM4_Concert_Trim')

    segs = 48
    # 1. Stepped Circular Granite Terrace Plinth (R=15.35m, z=0..1.72m + projecting rounded coping lip, ref_10/11!)
    plinth_pts = [(cx + 15.35 * math.cos(k * TAU / segs), cy + 15.35 * math.sin(k * TAU / segs)) for k in range(segs)]
    body.prism(plinth_pts, 0.0, 1.62, 'fujian_granite_dk')
    _cyl_ring(body, cx, cy, 15.58, 14.70, 15.58, 14.70, 1.56, 1.86, segs, 'fujian_granite')

    # 2. Iconic Tapered Truncated-Cone Granite Acoustic Drum (R_bot=13.50m -> R_top=10.75m, z=1.60..12.60m!)
    r_bot, r_top = 13.50, 10.75
    z_bot, z_top = 1.60, 12.60

    def r_at(z):
        t = (z - z_bot) / (z_top - z_bot)
        return r_bot + (r_top - r_bot) * t

    _cyl_ring(body, cx, cy, r_bot - 0.14, r_bot - 0.90, r_top - 0.14, r_top - 0.90, z_bot, z_top - 0.12, segs, 'joint')
    deck_pts = [(cx + (r_top - 0.35) * math.cos(k * TAU / segs), cy + (r_top - 0.35) * math.sin(k * TAU / segs)) for k in range(segs)]
    body.prism(deck_pts, 11.75, 12.15, 'plaza_granite')

    # Lower Rusticated Split-Face Granite Plinth Band (3 staggered stone block courses, z=1.60..3.12m, ref_10!)
    _cyl_ring(body, cx, cy, r_at(1.60) + 0.05, r_at(1.60) - 0.18, r_at(3.15) + 0.05, r_at(3.15) - 0.18,
              1.60, 3.12, segs, 'rustic_granite')
    for bi, bz in enumerate((1.84, 2.34, 2.84)):
        r_b = r_at(bz) + 0.07
        n_blk = 40
        for k in range(n_blk):
            ang = (k + (0.5 if bi % 2 else 0.0)) * TAU / n_blk
            bx = cx + r_b * math.cos(ang)
            by = cy + r_b * math.sin(ang)
            trim.box((bx, by, bz), (0.10, 1.95, 0.42), 'rustic_granite', a=ang)

    # 14 Horizontal Grooved Fujian Granite Ashlar Courses up the tapered drum (z = 3.18..12.60m, ref_10/11!)
    n_courses = 14
    ch = (z_top - 3.18) / n_courses
    for ci in range(n_courses):
        cz0 = 3.18 + ci * ch + 0.028
        cz1 = 3.18 + (ci + 1) * ch - 0.028
        mat_c = 'fujian_granite_dk' if ci in (9, 10) else 'fujian_granite'
        extra = 0.04 if ci == n_courses - 1 else 0.0
        _cyl_ring(body, cx, cy, r_at(cz0) + extra, r_at(cz0) - 0.16, r_at(cz1) + extra, r_at(cz1) - 0.16,
                  cz0, cz1, segs, mat_c)

    # Subtle vertical ashlar score grooves (every 10 deg = 36 slender joints)
    for k in range(36):
        ang = k * TAU / 36.0
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (cx + (r_at(3.2) - 0.01) * ca, cy + (r_at(3.2) - 0.01) * sa, 3.20)
        p1 = (cx + (r_at(12.5) - 0.01) * ca, cy + (r_at(12.5) - 0.01) * sa, 12.50)
        trim.rod(p0, p1, 0.024, 'joint', depth=0.024)

    # 3. Recessed SW-W Vertical Granite Portal Entrance + Grounded 6-Step Flight (ref_10_concert_hall_sw_drum_8k.png!)
    pfr = LocalFrame((346.0, -170.0), math.radians(205.0))
    pfr.box(body, (12.65, 0.0, 3.55), (1.90, 4.40, 4.20), 'fujian_granite_dk')
    pfr.box(trim, (13.45, 0.0, 2.90), (0.40, 2.55, 2.95), 'gym_door_grey')
    pfr.box(trim, (13.66, 0.0, 2.90), (0.06, 0.06, 2.95), 'stand_truss_dark')
    # Solid grounded step flight + flanking granite cheek-walls rising cleanly from z=0.0 up to z=1.64 (ref_10!)
    for st in range(6):
        h_s = (6 - st) * 0.27
        pfr.box(body, (15.35 + st * 0.42, 0.0, 0.5 * h_s),
                (0.46, 4.60, h_s), 'plaza_granite')
    for sy in (-2.48, 2.48):
        s0 = [(15.15, sy - 0.18, 0.0), (15.15, sy + 0.18, 0.0), (15.15, sy + 0.18, 1.85), (15.15, sy - 0.18, 1.85)]
        s1 = [(17.85, sy - 0.18, 0.0), (17.85, sy + 0.18, 0.0), (17.85, sy + 0.18, 0.45), (17.85, sy - 0.18, 0.45)]
        pfr.loft(body, [s0, s1], 'fujian_granite_dk')

    # 4. Curved Concave Granite Sunken-Courtyard Retaining Wall on NW side of Drum (112..168 deg, ref_10 left!)
    n_arc = 16
    arc_s0, arc_s1 = [], []
    for k in range(n_arc + 1):
        ang = math.radians(112.0 + k * (58.0 / n_arc))
        r_a = 15.2 + 4.4 * math.sin((k / float(n_arc)) * math.pi)
        ax, ay = cx + r_a * math.cos(ang), cy + r_a * math.sin(ang)
        h_a = 1.85 + 2.25 * math.sin((k / float(n_arc)) * math.pi)
        arc_s0.append((ax, ay, 0.0))
        arc_s1.append((ax, ay, h_a))
    arc_out0 = [(cx + (math.hypot(x - cx, y - cy) + 0.65) * (x - cx) / math.hypot(x - cx, y - cy),
                 cy + (math.hypot(x - cx, y - cy) + 0.65) * (y - cy) / math.hypot(x - cx, y - cy), 0.0)
                for x, y, _ in arc_s0]
    arc_out1 = [(arc_out0[i][0], arc_out0[i][1], arc_s1[i][2]) for i in range(len(arc_s0))]
    for i in range(n_arc):
        sec_a = [arc_s0[i], arc_out0[i], arc_out1[i], arc_s1[i]]
        sec_b = [arc_s0[i + 1], arc_out0[i + 1], arc_out1[i + 1], arc_s1[i + 1]]
        body.loft([sec_a, sec_b], 'fujian_granite')
        # Projecting granite coping cap on top of curved retaining wall (ref_10!)
        c_a = [(arc_s1[i][0], arc_s1[i][1], arc_s1[i][2]), (arc_out1[i][0], arc_out1[i][1], arc_out1[i][2]),
               (arc_out1[i][0], arc_out1[i][1], arc_out1[i][2] + 0.22), (arc_s1[i][0], arc_s1[i][1], arc_s1[i][2] + 0.22)]
        c_b = [(arc_s1[i+1][0], arc_s1[i+1][1], arc_s1[i+1][2]), (arc_out1[i+1][0], arc_out1[i+1][1], arc_out1[i+1][2]),
               (arc_out1[i+1][0], arc_out1[i+1][1], arc_out1[i+1][2] + 0.22), (arc_s1[i+1][0], arc_s1[i+1][1], arc_s1[i+1][2] + 0.22)]
        body.loft([c_a, c_b], 'fujian_granite_dk')

    # 5. Central Raised Square Skylight / Acoustic Roof Penthouse (Esri z19 & AMap z18 & ref_11!)
    body.box((cx, cy, 12.88), (5.2, 5.2, 1.48), 'fujian_granite_dk', a=math.radians(-24.0))
    trim.box((cx, cy, 13.66), (5.4, 5.4, 0.14), 'stand_truss_dark', a=math.radians(-24.0))

    # 6. Clean NE Connector Lobby Neck joining Concert Hall seamlessly to Music Wing podium
    cfr = LocalFrame((354.5, -160.5), math.radians(48.0))
    cfr.box(body, (0.0, 0.0, 5.20), (11.5, 9.5, 10.40), 'fujian_granite')
    cfr.box(trim, (0.0, -4.78, 5.40), (7.5, 0.18, 4.20), 'piano_glass')

    _tag(body.finish(bevel=0.016), SURVEY_CONCERT_OSM)
    _tag(trim.finish(bevel=0), SURVEY_CONCERT_OSM)


# =============================================================================
# 5. COMPLETE 1:1 NORTHEAST ATHLETICS STADIUM & FOOTBALL FIELD (#031/#034)
# =============================================================================
def build_athletics_stadium(model):
    """Build complete 1:1 400m 8/10-lane EPDM track, dual-tone 18-stripe FIFA football pitch,
    north & south D-zone high-jump fans + long-jump runways/sandpits + throwing sectors,
    3D goals, perimeter stadium fence, and north curved open bleacher (#031/#034).
    Built in dedicated SM4_Track_* parts (never stripped by legacy SM4_Site_Context guards)
    at z=0.14..0.206m cleanly above campusBuilder.ts flat OSM track/pitch, >=1.7m clear of all roads!
    """
    fr = LocalFrame((431.29, 432.45), math.radians(-5.671))

    field = model.part('SM4_Track_Field')
    lines = model.part('SM4_Track_Lines')
    fence = model.part('SM4_Track_Fence')
    bleacher = model.part('SM4_Track_Bleacher')

    CX = 0.50       # Oval center X in track-local frame (matches rel_13025215)
    L_HALF = 42.20  # Half straightaway length (84.4m straight)
    R_IN = 36.50    # Lane 1 inner radius
    LANE_W = 1.22   # Standard IAAF lane width
    N_LANES = 8
    R_OUT = R_IN + N_LANES * LANE_W  # 46.26m
    R_SURROUND = 49.20               # Green outer surround apron (>= 1.9m clear of way_967883510!)
    SEGS_ARC = 36

    # Monotonic elevation stack (strictly above campusBuilder.ts track 0.056m & pitch 0.068m -> zero Z-fighting)
    Z_BASE = 0.110
    Z_SURR = 0.162   # Outer green artificial-turf surround apron
    Z_DZONE = 0.174  # Inner D-zone green turf & pitch surround
    Z_PITCH = 0.180  # Dual-tone 18-stripe FIFA football turf
    Z_TRACK = 0.184  # Red EPDM running track & D-zone high-jump/long-jump aprons
    Z_LINE0 = 0.182
    Z_LINE1 = 0.198  # Crisp white lane lines & FIFA pitch markings (+14mm above track/pitch + polygonOffset!)

    def quad(part, p0, p1, p2, p3, z0, z1, mat):
        fr.prism(part, _ensure_ccw([p0, p1, p2, p3]), z0, z1, mat)

    def oval_pts(r, cx=CX, lh=L_HALF, segs=SEGS_ARC):
        pts = []
        # North semicircle (0 .. pi)
        for k in range(segs + 1):
            a = k * math.pi / segs
            pts.append((cx + r * math.cos(a), lh + r * math.sin(a)))
        # South semicircle (pi .. 2*pi)
        for k in range(segs + 1):
            a = math.pi + k * math.pi / segs
            pts.append((cx + r * math.cos(a), -lh + r * math.sin(a)))
        return _ensure_ccw(pts)

    def oval_ring(part, r0, r1, z0, z1, mat, cx=CX, lh=L_HALF, segs=SEGS_ARC):
        """Watertight annular stadium oval ring decomposed into convex quad prisms."""
        # North semicircle
        for k in range(segs):
            a0 = k * math.pi / segs
            a1 = (k + 1) * math.pi / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            quad(part,
                 (cx + r0 * c0, lh + r0 * s0), (cx + r1 * c0, lh + r1 * s0),
                 (cx + r1 * c1, lh + r1 * s1), (cx + r0 * c1, lh + r0 * s1),
                 z0, z1, mat)
        # South semicircle
        for k in range(segs):
            a0 = math.pi + k * math.pi / segs
            a1 = math.pi + (k + 1) * math.pi / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            quad(part,
                 (cx + r0 * c0, -lh + r0 * s0), (cx + r1 * c0, -lh + r1 * s0),
                 (cx + r1 * c1, -lh + r1 * s1), (cx + r0 * c1, -lh + r0 * s1),
                 z0, z1, mat)
        # East & West straights
        quad(part, (cx + r0, -lh), (cx + r1, -lh), (cx + r1, lh), (cx + r0, lh), z0, z1, mat)
        quad(part, (cx - r1, -lh), (cx - r0, -lh), (cx - r0, lh), (cx - r1, lh), z0, z1, mat)

    def arc_strip(part, acx, acy, r0, r1, a0, a1, segs, z0, z1, mat):
        for k in range(segs):
            t0 = a0 + (a1 - a0) * k / segs
            t1 = a0 + (a1 - a0) * (k + 1) / segs
            c0, s0 = math.cos(t0), math.sin(t0)
            c1, s1 = math.cos(t1), math.sin(t1)
            quad(part,
                 (acx + r0 * c0, acy + r0 * s0), (acx + r1 * c0, acy + r1 * s0),
                 (acx + r1 * c1, acy + r1 * s1), (acx + r0 * c1, acy + r0 * s1),
                 z0, z1, mat)

    # 1. Outer Green Artificial-Turf Stadium Surround Apron + West Apron meeting Grandstand Podium
    fr.prism(field, oval_pts(R_SURROUND), Z_BASE, Z_SURR, 'turf_green')
    # West green apron strip cleanly bridging between track west chute and grandstand front wall (tx=-56.8..-46.0)
    fr.box(field, (-51.4, -4.0, 0.5 * (Z_BASE + Z_SURR)), (11.2, 122.0, Z_SURR - Z_BASE), 'turf_green')

    # 2. Inner Full-Oval Green Artificial Turf Infield (fills BOTH North & South D-zones cleanly — ZERO holes!)
    fr.prism(field, oval_pts(R_IN - 0.12), Z_SURR - 0.01, Z_DZONE, 'turf_green')

    # 3. Red EPDM 8-Lane 400m Running Track Oval + West 10-Lane Sprint Straight & Chutes (#034!)
    oval_ring(field, R_IN, R_OUT, Z_SURR - 0.01, Z_TRACK, 'track_red')
    # West main straight extra 2 outer lanes (lanes 9 & 10) + N/S 110m sprint extension chutes (#034 top!)
    x_w_in = CX - R_IN
    x_w_10 = CX - R_IN - 10 * LANE_W  # -48.20m (8.9m clear of grandstand!)
    fr.box(field, (0.5 * (x_w_10 + x_w_in), 0.0, 0.5 * (Z_SURR - 0.01 + Z_TRACK)),
           (x_w_in - x_w_10, 142.0, Z_TRACK - (Z_SURR - 0.01)), 'track_red')

    # 4. Crisp White Track Lane Lines (all 8 full oval lanes + 10-lane west straight + inner curb + start/finish!)
    lw = 0.095  # Clear readable line width at aerial & street distances
    # Inner aluminum/white raised track curb around Lane 1 inside edge
    oval_ring(lines, R_IN - 0.14, R_IN + 0.04, Z_DZONE - 0.005, Z_TRACK + 0.032, 'line_white')
    # 8 concentric lane divider lines around full oval (lanes 1..8)
    for li in range(1, N_LANES + 1):
        r_l = R_IN + li * LANE_W
        oval_ring(lines, r_l - lw * 0.5, r_l + lw * 0.5, Z_LINE0, Z_LINE1, 'line_white')
    # West straight 10-lane sprint chute lines (all 11 lines extending across ty = -70.5 .. +70.5m, #034!)
    for li in range(0, 11):
        xl = CX - R_IN - li * LANE_W
        fr.box(lines, (xl, 0.0, 0.5 * (Z_LINE0 + Z_LINE1)), (lw, 141.0, Z_LINE1 - Z_LINE0), 'line_white')
    # White finish line (south end of west straight, ty=-42.2m), 100m start (ty=+57.8m), and 110m start (ty=+67.8m)
    x_mid_w = 0.5 * (x_w_10 + x_w_in)
    w_10 = x_w_in - x_w_10
    for y_mark in (-68.0, -42.2, 0.0, 42.2, 57.8, 68.0):
        fr.box(lines, (x_mid_w, y_mark, 0.5 * (Z_LINE0 + Z_LINE1)), (w_10, 0.16, Z_LINE1 - Z_LINE0), 'line_white')
    # East straight start/exchange ticks
    fr.box(lines, (CX + 0.5 * (R_IN + R_OUT), 0.0, 0.5 * (Z_LINE0 + Z_LINE1)), (R_OUT - R_IN, 0.14, Z_LINE1 - Z_LINE0), 'line_white')
    for y_e in (-42.2, 42.2):
        fr.box(lines, (CX + 0.5 * (R_IN + R_OUT), y_e, 0.5 * (Z_LINE0 + Z_LINE1)), (R_OUT - R_IN, 0.14, Z_LINE1 - Z_LINE0), 'line_white')

    # 5. Dual-Tone 18-Stripe Artificial Turf FIFA Football Pitch (68m x 105m, centered at (CX, 0.0), #034!)
    P_W = 68.0
    P_L = 105.0
    N_STRIPES = 18
    stripe_len = P_L / N_STRIPES
    for si in range(N_STRIPES):
        sy0 = -P_L * 0.5 + si * stripe_len
        sy_c = sy0 + 0.5 * stripe_len
        smat = 'turf_pitch_light' if si % 2 == 0 else 'turf_pitch_dark'
        fr.box(field, (CX, sy_c, 0.5 * (Z_DZONE - 0.005 + Z_PITCH)),
               (P_W + 0.02, stripe_len + 0.02, Z_PITCH - (Z_DZONE - 0.005)), smat)

    # Full FIFA White Football Pitch Markings (z = Z_LINE0 .. Z_LINE1)
    flw = 0.14
    lz_c = 0.5 * (Z_LINE0 + Z_LINE1)
    lz_h = Z_LINE1 - Z_LINE0
    # Outer touchlines & goal lines
    for sx in (-1.0, 1.0):
        fr.box(lines, (CX + sx * P_W * 0.5, 0.0, lz_c), (flw, P_L + flw, lz_h), 'line_white')
    for sy in (-1.0, 1.0):
        fr.box(lines, (CX, sy * P_L * 0.5, lz_c), (P_W + flw, flw, lz_h), 'line_white')
    # Halfway line + center circle (R=9.15m) + center spot
    fr.box(lines, (CX, 0.0, lz_c), (P_W, flw, lz_h), 'line_white')
    arc_strip(lines, CX, 0.0, 9.15 - flw * 0.5, 9.15 + flw * 0.5, 0.0, TAU, 36, Z_LINE0, Z_LINE1, 'line_white')
    c_spot = [(CX + 0.42 * math.cos(k * TAU / 12), 0.42 * math.sin(k * TAU / 12)) for k in range(12)]
    fr.prism(lines, c_spot, Z_LINE0, Z_LINE1, 'line_white')
    # Both Penalty Boxes (40.32m x 16.5m), Goal Boxes (18.32m x 5.5m), Penalty Spots (11m), D-Arcs, Corner Arcs
    for sy in (-1.0, 1.0):
        yg = sy * P_L * 0.5
        # 18-yard penalty area
        fr.box(lines, (CX, yg - sy * 16.5, lz_c), (40.32 + flw, flw, lz_h), 'line_white')
        for sx in (-1.0, 1.0):
            fr.box(lines, (CX + sx * 20.16, yg - sy * 8.25, lz_c), (flw, 16.5, lz_h), 'line_white')
        # 6-yard goal area
        fr.box(lines, (CX, yg - sy * 5.5, lz_c), (18.32 + flw, flw, lz_h), 'line_white')
        for sx in (-1.0, 1.0):
            fr.box(lines, (CX + sx * 9.16, yg - sy * 2.75, lz_c), (flw, 5.5, lz_h), 'line_white')
        # Penalty spot
        yp = yg - sy * 11.0
        p_spot = [(CX + 0.36 * math.cos(k * TAU / 10), yp + 0.36 * math.sin(k * TAU / 10)) for k in range(10)]
        fr.prism(lines, p_spot, Z_LINE0, Z_LINE1, 'line_white')
        # Penalty arc (D-arc outside 16.5m box)
        a_span = math.acos(5.5 / 9.15)
        a_mid = -math.pi * 0.5 if sy > 0 else math.pi * 0.5
        arc_strip(lines, CX, yp, 9.15 - flw * 0.5, 9.15 + flw * 0.5, a_mid - a_span, a_mid + a_span, 14, Z_LINE0, Z_LINE1, 'line_white')
        # Corner quarter arcs
        for sx in (-1.0, 1.0):
            a0_c = math.pi if (sx > 0 and sy > 0) else (1.5 * math.pi if (sx < 0 and sy > 0) else (0.5 * math.pi if (sx > 0 and sy < 0) else 0.0))
            arc_strip(lines, CX + sx * P_W * 0.5, yg, 1.0 - flw * 0.5, 1.0 + flw * 0.5, a0_c, a0_c + math.pi * 0.5, 6, Z_LINE0, Z_LINE1, 'line_white')

        # 3D Watertight White Football Goal (7.32m x 2.44m x 2.1m depth) right on each goal line (#034!)
        gw_h = 3.66
        gh = 2.44
        gd = 2.10
        yb = yg + sy * gd
        for sx in (-1.0, 1.0):
            gx = CX + sx * gw_h
            # Front goal post + back stanchions + ground base bar + top depth bar
            fr.rod(lines, (gx, yg, Z_PITCH), (gx, yg, Z_PITCH + gh), 0.13, 'line_white', sides=6)
            fr.rod(lines, (gx, yg, Z_PITCH + gh), (gx, yb, Z_PITCH + gh * 0.86), 0.075, 'line_white', sides=4)
            fr.rod(lines, (gx, yb, Z_PITCH + gh * 0.86), (gx, yb, Z_PITCH + 0.05), 0.075, 'line_white', sides=4)
            fr.rod(lines, (gx, yg, Z_PITCH + 0.05), (gx, yb, Z_PITCH + 0.05), 0.075, 'line_white', sides=4)
        # Crossbar + rear top & ground bars + subtle net rib bars
        fr.rod(lines, (CX - gw_h, yg, Z_PITCH + gh), (CX + gw_h, yg, Z_PITCH + gh), 0.13, 'line_white', sides=6)
        fr.rod(lines, (CX - gw_h, yb, Z_PITCH + gh * 0.86), (CX + gw_h, yb, Z_PITCH + gh * 0.86), 0.075, 'line_white', sides=4)
        fr.rod(lines, (CX - gw_h, yb, Z_PITCH + 0.05), (CX + gw_h, yb, Z_PITCH + 0.05), 0.075, 'line_white', sides=4)
        for ni in range(-3, 4):
            nx_g = CX + ni * 1.0
            fr.rod(lines, (nx_g, yg, Z_PITCH + gh), (nx_g, yb, Z_PITCH + gh * 0.86), 0.032, 'line_white', sides=4)
            fr.rod(lines, (nx_g, yb, Z_PITCH + gh * 0.86), (nx_g, yb, Z_PITCH + 0.05), 0.032, 'line_white', sides=4)

    # 6. BOTH NORTH & SOUTH D-ZONE FIELD-EVENT FACILITIES (#034 & #031 iconic layout!)
    for sy in (-1.0, 1.0):
        # (a) Long-Jump / Triple-Jump Red Runway parallel to goal line + beige sandpits at both ends
        y_lj = sy * 56.2
        fr.box(field, (CX, y_lj, 0.5 * (Z_DZONE - 0.005 + Z_TRACK)), (46.0, 1.75, Z_TRACK - (Z_DZONE - 0.005)), 'track_red')
        for sx_pit in (-1.0, 1.0):
            xp = CX + sx_pit * 20.5
            fr.box(field, (xp, y_lj, 0.5 * (Z_TRACK - 0.01 + Z_TRACK + 0.008)), (7.2, 2.75, 0.022), 'sand_pit')
            # Crisp white sandpit concrete border curb
            for dy_c in (-1.42, 1.42):
                fr.box(lines, (xp, y_lj + dy_c, Z_TRACK + 0.014), (7.45, 0.14, 0.032), 'line_white')
            for dx_c in (-3.68, 3.68):
                fr.box(lines, (xp + dx_c, y_lj, Z_TRACK + 0.014), (0.14, 2.95, 0.032), 'line_white')

        # (b) Red EPDM High-Jump Fan Apron + Sky-Blue Protective Landing Mat (#034!)
        hj_x = CX - 4.0 * sy  # Mirrors #034 diagonal symmetry between North and South D-zones!
        hj_y = sy * 59.5
        a_start = (math.radians(32.0) if sy > 0 else math.radians(212.0))
        a_end = (math.radians(148.0) if sy > 0 else math.radians(328.0))
        arc_strip(field, hj_x, hj_y, 0.6, 15.8, a_start, a_end, 16, Z_DZONE - 0.005, Z_TRACK, 'track_red')
        arc_strip(lines, hj_x, hj_y, 15.68, 15.84, a_start, a_end, 16, Z_LINE0, Z_LINE1, 'line_white')
        # Stem & sky-blue high-jump mat box right at fan base (#034!)
        fr.box(field, (hj_x, sy * 58.2, 0.5 * (Z_DZONE + Z_TRACK)), (5.6, 3.2, Z_TRACK - Z_DZONE + 0.005), 'track_red')
        fr.box(field, (hj_x, sy * 59.4, Z_TRACK + 0.34), (5.2, 3.0, 0.68), 'mat_blue')

        # (c) Throwing Sector Wedge (darker olive turf) + White Concrete Shot-Put Circle (#034!)
        sp_x = CX + 5.5 * sy
        sp_y = sy * 58.8
        # Circular concrete throwing ring
        sp_pts = [(sp_x + 1.15 * math.cos(k * TAU / 16), sp_y + 1.15 * math.sin(k * TAU / 16)) for k in range(16)]
        fr.prism(lines, sp_pts, Z_DZONE, Z_TRACK + 0.012, 'stand_tier')
        arc_strip(lines, sp_x, sp_y, 1.07, 1.21, 0.0, TAU, 16, Z_LINE0, Z_LINE1 + 0.008, 'line_white')
        # Triangular throwing sector wedge inside D-zone
        w_a1 = math.radians(18.0 if sy > 0 else 198.0)
        w_a2 = math.radians(56.0 if sy > 0 else 236.0)
        wedge_pts = [
            (sp_x + 1.2 * math.cos(w_a1), sp_y + 1.2 * math.sin(w_a1)),
            (sp_x + 15.5 * math.cos(w_a1), sp_y + 15.5 * math.sin(w_a1)),
            (sp_x + 15.5 * math.cos(w_a2), sp_y + 15.5 * math.sin(w_a2)),
            (sp_x + 1.2 * math.cos(w_a2), sp_y + 1.2 * math.sin(w_a2)),
        ]
        fr.prism(field, _ensure_ccw(wedge_pts), Z_DZONE - 0.004, Z_DZONE + 0.006, 'turf_sector')

    # 7. Perimeter Concrete Curb & Dark-Green Tubular Steel Stadium Fence (S, E, N perimeter; open west toward grandstand!)
    R_FENCE = 48.95
    f_h = 2.35
    # Low perimeter concrete curb along S, E, N arc + east straight
    arc_strip(fence, CX, L_HALF, R_FENCE - 0.16, R_FENCE + 0.16, 0.0, math.radians(146.0), 22, Z_BASE, Z_SURR + 0.22, 'stand_concrete')
    arc_strip(fence, CX, -L_HALF, R_FENCE - 0.16, R_FENCE + 0.16, math.radians(214.0), TAU, 22, Z_BASE, Z_SURR + 0.22, 'stand_concrete')
    fr.box(fence, (CX + R_FENCE, 0.0, 0.5 * (Z_BASE + Z_SURR + 0.22)), (0.32, 2.0 * L_HALF + 0.2, Z_SURR + 0.22 - Z_BASE), 'stand_concrete')

    # Fence polyline along south curve -> east straight -> north curve
    fence_pts = []
    for k in range(18):
        a = math.radians(216.0 + k * (144.0 / 17.0))
        fence_pts.append((CX + R_FENCE * math.cos(a), -L_HALF + R_FENCE * math.sin(a)))
    for k in range(1, 20):
        fence_pts.append((CX + R_FENCE, -L_HALF + k * (2.0 * L_HALF / 20.0)))
    for k in range(18):
        a = math.radians(0.0 + k * (144.0 / 17.0))
        fence_pts.append((CX + R_FENCE * math.cos(a), L_HALF + R_FENCE * math.sin(a)))

    z_f0 = Z_SURR + 0.18
    for i, (fx, fy) in enumerate(fence_pts):
        fr.rod(fence, (fx, fy, z_f0), (fx, fy, z_f0 + f_h), 0.085, 'fence_green', sides=6)
        if i + 1 < len(fence_pts):
            nx, ny = fence_pts[i + 1]
            for rz in (z_f0 + 0.15, z_f0 + f_h * 0.52, z_f0 + f_h - 0.05):
                fr.rod(fence, (fx, fy, rz), (nx, ny, rz), 0.055, 'fence_green', sides=4)
            # Mid vertical mesh mullion per bay
            mx, my = 0.5 * (fx + nx), 0.5 * (fy + ny)
            fr.rod(fence, (mx, my, z_f0 + 0.15), (mx, my, z_f0 + f_h - 0.05), 0.032, 'fence_green', sides=4)

    # 8. North-End Curved Open Stepped Concrete Bleacher (#031 top background! Verified >= 1.8m clear of way_967883510!)
    # Spans deg 74..134 along the north curve (R = 49.4..55.2m, 8 concrete tiers with pale dusty-rose seating!)
    nb_a0, nb_a1 = math.radians(74.0), math.radians(134.0)
    nb_segs = 18
    nb_tiers = 8
    r_nb0, r_nb1 = 49.5, 55.3
    z_nb0, z_nb1 = 0.35, 3.65
    # Solid stepped curved back wall & under-deck plinth
    arc_strip(bleacher, CX, L_HALF, r_nb1 - 0.45, r_nb1 + 0.15, nb_a0, nb_a1, nb_segs, 0.0, z_nb1 + 0.85, 'stand_concrete')
    for ti in range(nb_tiers):
        f0 = ti / float(nb_tiers)
        f1 = (ti + 1) / float(nb_tiers)
        rt0 = r_nb0 + f0 * (r_nb1 - r_nb0)
        rt1 = r_nb0 + f1 * (r_nb1 - r_nb0)
        zt = z_nb0 + f1 * (z_nb1 - z_nb0)
        arc_strip(bleacher, CX, L_HALF, rt0, rt1, nb_a0, nb_a1, nb_segs, 0.0, zt, 'stand_tier')
        arc_strip(bleacher, CX, L_HALF, rt0 + 0.10, rt1 - 0.08, nb_a0 + 0.02, nb_a1 - 0.02, nb_segs, zt - 0.02, zt + 0.07, 'stand_seat_pink')
    # Side concrete cheek walls at both ends of curved north bleacher
    for a_end in (nb_a0, nb_a1):
        arc_strip(bleacher, CX, L_HALF, r_nb0, r_nb1 + 0.15, a_end - 0.012, a_end + 0.012, 1, 0.0, z_nb1 + 0.55, 'stand_concrete')

    _tag(field.finish(bevel=0), SURVEY_SITE)
    _tag(lines.finish(bevel=0), SURVEY_SITE)
    _tag(fence.finish(bevel=0), SURVEY_SITE)
    _tag(bleacher.finish(bevel=0.012), SURVEY_SITE)


# =============================================================================
# 6. LOCAL SITE CONTEXT DATUM (Tight Building Aprons ONLY — ZERO Road/River Clash!)
# =============================================================================
def build_site_context(model):
    """Minimal, crisp architectural ground framing strictly within 1.5-4m of buildings (zero road/river overlap!)."""
    site = model.part('SM4_Site_Context')

    # --- Zone 1: Northeast Sports Complex Forecourt Plaza (trimmed strictly clear of way_967883511 & way_166403398!) ---
    plaza_pts = [
        (312 - 350, 408), (356 - 350, 376), (362 - 350, 492),
        (346 - 350, 492), (344 - 350, 452), (318 - 350, 428),
    ]
    site.prism(_ensure_ccw(plaza_pts), -0.10, 0.06, 'plaza_granite')

    sfr = LocalFrame((373.845, 433.34), math.radians(84.48 - 90.0))
    for st in range(5):
        sfr.box(site, (-26.8 - st * 0.45, 2.8, 0.05 + (4 - st) * 0.10),
                (0.50, 22.0 + st * 1.4, 0.12 + (4 - st) * 0.10), 'plaza_granite')
    sfr.box(site, (-23.5, -24.0, 0.38), (3.8, 18.0, 0.76), 'curb_dark')
    sfr.box(site, (-23.5, -45.0, 0.45), (3.6, 16.0, 0.90), 'curb_dark')
    # Solid grounded tapered south entrance ramp retaining wall + tubular steel railing (ref_02 right!)
    rx0, ry0, rz0 = -24.5, -24.0, 1.25
    rx1, ry1, rz1 = -38.0, -32.0, 0.35
    rd = math.hypot(rx1 - rx0, ry1 - ry0)
    rnx, rny = -(ry1 - ry0) / rd * 0.22, (rx1 - rx0) / rd * 0.22
    rs0 = [(rx0 - rnx, ry0 - rny, 0.0), (rx0 + rnx, ry0 + rny, 0.0), (rx0 + rnx, ry0 + rny, rz0), (rx0 - rnx, ry0 - rny, rz0)]
    rs1 = [(rx1 - rnx, ry1 - rny, 0.0), (rx1 + rnx, ry1 + rny, 0.0), (rx1 + rnx, ry1 + rny, rz1), (rx1 - rnx, ry1 - rny, rz1)]
    sfr.loft(site, [rs0, rs1], 'curb_dark')
    sfr.rod(site, (rx0, ry0, rz0 + 0.85), (rx1, ry1, rz1 + 0.85), 0.055, 'stand_truss_dark')
    sfr.rod(site, (rx0, ry0, rz0 + 0.44), (rx1, ry1, rz1 + 0.44), 0.04, 'stand_truss_dark')
    for k in range(7):
        f = k / 6.0
        sfr.box(site, (rx0 + (rx1 - rx0) * f, ry0 + (ry1 - ry0) * f, (rz0 + (rz1 - rz0) * f) + 0.42),
                (0.055, 0.055, 0.88), 'stand_truss_dark')

    # --- Zone 2: Southeast Libicong Music & Dance College Tight Building Aprons ONLY (ZERO road/river clash!) ---
    # Replaced legacy oversized white slab that crossed way_166403407/way_412583012 and plunged into inner river!
    # 2a. Tight 1.8m granite scatter apron strictly hugging Music Wing podium & NW curved piano-tail wing
    pod_apron = _ensure_ccw(_round_poly([
        (4.0, -157.8), (14.5, -161.2), (34.5, -154.0), (57.2, -155.2),
        (64.2, -147.2), (60.6, -134.2), (31.0, -121.2), (11.5, -143.0), (0.8, -148.0),
    ], samples_per_corner=4, radius=3.0))
    site.prism(pod_apron, -0.10, 0.045, 'plaza_granite')

    fan_apron = _ensure_ccw(_round_poly([
        (-24.0, -141.2), (-21.4, -125.4), (-8.5, -116.8), (7.2, -116.4),
        (15.6, -127.6), (12.5, -144.8), (-13.8, -133.5),
    ], samples_per_corner=4, radius=3.4))
    site.prism(fan_apron, -0.10, 0.045, 'plaza_granite')

    # 2b. Compact south entrance stair threshold landing strictly inside way_412583012 NW sidewalk edge
    efr = LocalFrame((374.5, -158.6), math.radians(21.5))
    efr.box(site, (-0.5, -2.1, -0.025), (27.0, 5.6, 0.14), 'plaza_granite')

    # 2c. Sloped Green Grassy Hillside Embankment + Stepped Granite Retaining Curb Wall (strictly west of Music Wing, >5m clear of road!)
    wfr = LocalFrame((346.0, -153.5), math.radians(-23.8))
    h_bot = [(-18.5, -12.5, 0.0), (-18.5, 5.5, 0.0), (-5.0, 5.5, 0.0), (-5.0, -12.5, 0.0)]
    h_top = [(-18.5, -12.5, 0.15), (-18.5, 5.5, 2.45), (-5.0, 5.5, 2.65), (-5.0, -12.5, 0.25)]
    wfr.loft(site, [h_bot, h_top], 'turf_green')
    # Grounded stepped granite retaining embankment walls with clean coping caps (ref_09!)
    for (x0, y0, h0), (x1, y1, h1) in [((-17.2, -11.5, 0.45), (-11.8, -1.5, 2.75)),
                                       ((-10.2, -10.8, 0.55), (-4.0, -1.5, 2.80))]:
        dx, dy = x1 - x0, y1 - y0
        d = math.hypot(dx, dy)
        nx, ny = -dy / d * 0.32, dx / d * 0.32
        s0 = [(x0 - nx, y0 - ny, 0.0), (x0 + nx, y0 + ny, 0.0), (x0 + nx, y0 + ny, h0), (x0 - nx, y0 - ny, h0)]
        s1 = [(x1 - nx, y1 - ny, 0.0), (x1 + nx, y1 + ny, 0.0), (x1 + nx, y1 + ny, h1), (x1 - nx, y1 - ny, h1)]
        wfr.loft(site, [s0, s1], 'fujian_granite')
        # Coping lip
        c0 = [(x0 - nx*1.25, y0 - ny*1.25, h0), (x0 + nx*1.25, y0 + ny*1.25, h0),
              (x0 + nx*1.25, y0 + ny*1.25, h0 + 0.18), (x0 - nx*1.25, y0 - ny*1.25, h0 + 0.18)]
        c1 = [(x1 - nx*1.25, y1 - ny*1.25, h1), (x1 + nx*1.25, y1 + ny*1.25, h1),
              (x1 + nx*1.25, y1 + ny*1.25, h1 + 0.18), (x1 - nx*1.25, y1 - ny*1.25, h1 + 0.18)]
        wfr.loft(site, [c0, c1], 'fujian_granite_dk')

    _tag(site.finish(bevel=0), SURVEY_SITE)


# =============================================================================
# MASTER ENTRY POINT
# =============================================================================
def build(mats):
    model = Model('HQU_SportsMusic_V4', ORIGIN, YAW, mats)
    build_stadium_stand(model)
    build_yuwang_gym(model)
    build_libicong_music_college(model)
    build_libicong_concert_hall(model)
    build_athletics_stadium(model)
    build_site_context(model)
    return model.col
