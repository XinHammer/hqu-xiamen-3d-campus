"""HQU Xiamen Campus C-G Teaching Buildings Complex V4 (all 30 teaching_ag OSM buildings in
public/data/campus.json: way_991683459..way_991683490 excluding way_991683488 Corridor &
way_991683475 Wang Yuanxing).
Watertight metre-based closed solids via hero_geometry_v4.py. Zero rendering in this module.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, offset_loop

ROOT = Path(__file__).resolve().parents[2]

# Shared datum with corridor_v4.py (for seamless floor elevation & bridge coordination)
CORRIDOR_ORIGIN = (-347.09, -37.83, 0.0)
CORRIDOR_YAW = -0.5603840564748011
Z_FLOORS = (3.95, 7.65, 11.35)

# Verified building codes and zone tags for all 30 teaching_ag ways in campus.json
BUILDING_META = {
    # Type A: 8 NE Atrium / Skylight Main College Buildings (~1090 m2, h=18.0 m + penthouse 21.2 m)
    'way_991683462': ('A', 'G1', 'G'),
    'way_991683461': ('A', 'F1', 'F'),
    'way_991683460': ('A', 'E4', 'E'),
    'way_991683459': ('A', 'E1', 'E'),
    'way_991683483': ('A', 'D1', 'D'),
    'way_991683486': ('A', 'C3', 'C'),
    'way_991683490': ('A', 'C1', 'C'),
    # Type B: 8 SW Diagonal Sawtooth Teaching Wings (~523 m2, h=15.5 m)
    'way_991683464': ('B', 'G',  'G'),
    'way_991683465': ('B', 'G4', 'G'),
    'way_991683466': ('B', 'F4', 'F'),
    'way_991683467': ('B', 'F3', 'F'),
    'way_991683468': ('B', 'E3', 'E'),
    'way_991683469': ('B', 'D',  'D'),
    'way_991683470': ('B', 'D3', 'D'),
    'way_991683471': ('B', 'C',  'C'),
    # Type C: 4 SW Spine Courtyard-Head Classroom Bars (~608 m2, h=15.5 m)
    'way_991683472': ('C', 'G3', 'G'),
    'way_991683489': ('C', 'E',  'E'),
    'way_991683473': ('C', 'D5', 'D'),
    'way_991683474': ('C', 'C5', 'C'),
    # Type D: 4 NE Spine Linking Classroom Bars (~625 m2, h=15.5 m)
    'way_991683484': ('D', 'G2', 'G'),
    'way_991683485': ('D', 'E5', 'E'),
    'way_991683463': ('D', 'D4', 'D'),
    'way_991683487': ('D', 'C4', 'C'),
    # Type E: 7 Spine-Flanking Slim Gallery / Classroom Wings (~310 m2, h=15.5 m)
    'way_991683476': ('E', 'F',  'F'),
    'way_991683477': ('E', 'F2', 'F'),
    'way_991683478': ('E', 'E2', 'E'),
    'way_991683479': ('E', 'E',  'E'),
    'way_991683480': ('E', 'D2', 'D'),
    'way_991683481': ('E', 'D',  'D'),
    'way_991683482': ('E', 'C2', 'C'),
}

# The eighth Type A (D-west) and four iconic stepped terracotta-roof lecture halls
# (F, E, D, C) are pixel-calibrated from Esri World Imagery z19 (tx0=434103, ty0=225151,
# 0.2715 m/px) + 6-GCP ground homography to 8K DJI nadir #18 (251.2 m, -90.0 deg, RMS=0.515 m)
# and 161 m close nadir #19 (0.0240 m/px), while keeping all 30 campus.json OSM polygons
# untouched (< 1 mm) and ensuring zero collision with existing buildings & corridor red towers.
ADDED_TYPE_A_CODE = 'D西'
D_WEST_UV = ((299.0, 90.8), (299.0, 130.8), (273.2, 130.8), (273.2, 90.8))

# Pixel-calibrated hall specs in shared corridor (u, v) frame:
# (zone_letter, u_left, u_right, v_sw_foyer, v_ne_shoulder, bow_sagitta, apse_proj, link_side, u_link_outer)
# Each hall fits cleanly inside the clear gap between its flanking Type A pair (>=0.35 m clearance)
# with exact verified side-connector chirality (NW for F & E; SE for D & C).
HALL_SPECS = (
    ('F',  88.6, 101.5, 118.4, 135.0, 2.0, 3.8, 'NW',  86.9),
    ('E', 194.2, 208.8, 118.7, 135.5, 2.1, 4.0, 'NW', 192.3),
    ('D', 299.4, 314.0, 120.2, 137.0, 2.1, 4.0, 'SE', 315.6),
    ('C', 406.0, 414.6, 119.5, 135.8, 1.9, 3.3, 'SE', 415.0),
)


def _uv_to_bxy(u, v):
    """Transform corridor local (u, v) metres to Blender (bx, by) = (wx, -wz)."""
    c, s = math.cos(CORRIDOR_YAW), math.sin(CORRIDOR_YAW)
    return (
        CORRIDOR_ORIGIN[0] + u * c - v * s,
        CORRIDOR_ORIGIN[1] + u * s + v * c,
    )


def added_type_a_footprint(blds=None):
    """Return the pixel-calibrated D-west Type A footprint (40.0 x 25.8 m, Esri z19 + #18/#19).
    Clears D4 (v_max=88.45) and corridor_v4 red tower (u=285, v=87, r=3.5 -> v_max=90.50).
    """
    bxy = [_uv_to_bxy(u, v) for u, v in D_WEST_UV]
    outer = [[round(x, 6), round(-y, 6)] for x, y in bxy]
    outer.append(outer[0])
    cx = round(sum(p[0] for p in outer[:-1]) / 4.0, 6)
    cz = round(sum(p[1] for p in outer[:-1]) / 4.0, 6)
    return {
        'id': 'survey_20261226_D_WEST',
        'outer': outer,
        'center': [cx, cz],
        'area': round(40.0 * 25.8, 2),
    }

_GLYPHS = None


def _glyphs():
    global _GLYPHS
    if _GLYPHS is None:
        _GLYPHS = json.loads(Path(__file__).with_name('teaching_cg_signs_v4.json').read_text(encoding='utf8'))['glyphs']
    return _GLYPHS


def load_cg_buildings():
    """Load all 30 teaching_ag buildings from campus.json in deterministic way-ID order."""
    doc = json.loads((ROOT / 'public/data/campus.json').read_text(encoding='utf8'))
    blds = [b for b in doc['buildings'] if b['id'] in BUILDING_META]
    blds.sort(key=lambda b: int(b['id'].split('_')[1]))
    assert len(blds) == 30, f'Expected 30 C-G teaching_ag buildings, got {len(blds)}'
    return blds


def _ccw_blender_pts(outer):
    """Convert Three.js (wx, wz) ring to strictly CCW Blender (bx, by) = (wx, -wz) list."""
    pts = [(float(p[0]), -float(p[1])) for p in outer[:-1]]
    n = len(pts)
    area2 = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if area2 < 0:
        pts.reverse()
    return pts


def _simplify_to_quad(pts):
    """Strip any collinear midpoint vertex (angle < 5 deg) to obtain exact 4 CCW corner points."""
    cur = list(pts)
    while len(cur) > 4:
        best_i = None
        best_dot = -2.0
        n = len(cur)
        for i in range(n):
            p0, p1, p2 = cur[i - 1], cur[i], cur[(i + 1) % n]
            v1 = (p1[0] - p0[0], p1[1] - p0[1])
            v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            dot = (v1[0] * v2[0] + v1[1] * v2[1]) / max(l1 * l2, 1e-9)
            if dot > best_dot:
                best_dot = dot
                best_i = i
        cur.pop(best_i)
    assert len(cur) == 4
    return cur


def _edge_angle_deg(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _rotate_quad_for_type(quad, btype):
    """Rotate 4 CCW corners so edge 0->1 is always the canonical primary reference edge for each archetype:
    - Type A: edge 0->1 = SE long side (~+53 deg), 1->2 = NE road gable (~+150 deg), 2->3 = NW long, 3->0 = SW spine
    - Type B: edge 0->1 = SE balcony side (~+11.4 deg), 1->2 = NE end, 2->3 = NW window side (~-168.8 deg), 3->0 = SW lake end
    - Type C: edge 0->1 = SW courtyard side (~-31.5 deg), 1->2 = SE end, 2->3 = NE spine side, 3->0 = NW end
    - Type D: edge 0->1 = SW spine side (~-30.9 deg), 1->2 = SE end, 2->3 = NE courtyard side, 3->0 = NW end
    - Type E: edge 0->1 = SW long side (~-31.6 deg), 1->2 = SE end, 2->3 = NE long side, 3->0 = NW end
    """
    target_ang = {'A': 53.0, 'B': 11.4, 'C': -31.5, 'D': -30.9, 'E': -31.6}[btype]

    def ang_diff(a, b):
        d = (a - b + 180.0) % 360.0 - 180.0
        return abs(d)

    best = min(range(4), key=lambda i: ang_diff(_edge_angle_deg(quad[i], quad[(i + 1) % 4]), target_ang))
    return quad[best:] + quad[:best]


def _quad_pt(q, s, t):
    """Bilinear map on CCW quad [p0, p1, p2, p3]:
    s in [0, 1] along edge 0->1 (and 3->2); t in [0, 1] from edge 0->1 toward edge 3->2.
    """
    p0, p1, p2, p3 = q
    x0 = p0[0] + (p1[0] - p0[0]) * s
    y0 = p0[1] + (p1[1] - p0[1]) * s
    x1 = p3[0] + (p2[0] - p3[0]) * s
    y1 = p3[1] + (p2[1] - p3[1]) * s
    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def _quad_prism(part, q, s0, s1, t0, t1, z0, z1, mat):
    """Watertight prism conforming strictly to sub-region [s0,s1] x [t0,t1] of CCW quad q."""
    xy = [_quad_pt(q, s0, t0), _quad_pt(q, s1, t0), _quad_pt(q, s1, t1), _quad_pt(q, s0, t1)]
    part.prism(xy, z0, z1, mat)


def _edge_frame(a, b):
    """Return unit tangent (tx, ty), outward normal (nx, ny) for CCW edge a->b, and length L."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    # For CCW polygon, outward normal is to the RIGHT of edge a->b: (ty, -tx)
    nx, ny = ty, -tx
    return (tx, ty), (nx, ny), L


def _edge_box(part, a, b, u0, u1, n0, n1, z0, z1, mat):
    """Watertight box aligned to CCW edge a->b:
    u0, u1 in metres along edge from a toward b;
    n0, n1 in metres along outward normal (negative = inside building, positive = projecting out).
    """
    (tx, ty), (nx, ny), _ = _edge_frame(a, b)
    def pt(u, n):
        return (a[0] + tx * u + nx * n, a[1] + ty * u + ny * n)
    xy = [pt(u0, n0), pt(u1, n0), pt(u1, n1), pt(u0, n1)]
    part.prism(xy, z0, z1, mat)


def _parapet_loop(part, poly, thickness, z0, z1, mat, outer_shift=0.0):
    """Watertight mitered perimeter parapet ring using exact offset_loop (zero corner gaps!)."""
    # offset_loop shifts to the LEFT (inward for CCW polygon)
    outer = offset_loop(poly, -outer_shift) if abs(outer_shift) > 1e-6 else list(poly)
    inner = offset_loop(poly, thickness - outer_shift)
    n = len(outer)
    pts = (
        [(x, y, z0) for x, y in outer] +
        [(x, y, z1) for x, y in outer] +
        [(x, y, z0) for x, y in inner] +
        [(x, y, z1) for x, y in inner]
    )
    faces = []
    for i in range(n):
        j = (i + 1) % n
        ob0, ob1 = i, j
        ot0, ot1 = n + i, n + j
        ib0, ib1 = 2 * n + i, 2 * n + j
        it0, it1 = 3 * n + i, 3 * n + j
        faces.append((ob0, ob1, ot1, ot0))  # outer face
        faces.append((ot0, ot1, it1, it0))  # top coping face
        faces.append((ib0, ib1, ob1, ob0))  # bottom face
        faces.append((it0, it1, ib1, ib0))  # inner parapet face
    part.solid(pts, faces, mat)


def _add_sign_text(part, a, b, u_center, n_face, z_center, text, char_h, depth, mat,
                   vertical=False, backing_mat=None, backing_pad=0.22):
    """Extrude watertight 3D architectural building code lettering aligned strictly to CCW edge a->b."""
    glyphs = _glyphs()
    chars = [ch for ch in text if ch in glyphs]
    if not chars:
        return
    pitch_h = char_h * 0.86
    pitch_v = char_h * 1.24
    if backing_mat:
        if vertical:
            bw = char_h * 0.85 + 2 * backing_pad
            bh = len(chars) * pitch_v + 2 * backing_pad
        else:
            bw = len(chars) * pitch_h + 2 * backing_pad
            bh = char_h + 2 * backing_pad
        _edge_box(part, a, b, u_center - bw * 0.5, u_center + bw * 0.5,
                  n_face, n_face + depth * 0.45, z_center - bh * 0.5, z_center + bh * 0.5, backing_mat)
        n_face += depth * 0.45

    for idx, ch in enumerate(chars):
        if vertical:
            cu = u_center
            cz = z_center + ((len(chars) - 1) * 0.5 - idx) * pitch_v
        else:
            cu = u_center + (idx - (len(chars) - 1) * 0.5) * pitch_h
            cz = z_center
        for x0, x1, y0, y1 in glyphs[ch]:
            _edge_box(
                part, a, b,
                cu + x0 * char_h, cu + x1 * char_h,
                n_face, n_face + depth,
                cz + y0 * char_h, cz + y1 * char_h,
                mat,
            )


def _add_recessed_window_bay(p_win, p_det, a, b, u0, u1, z_sill, z_head, n_wall,
                             mullions=3, has_louver=False, louver_h=0.62, has_eyebrow=True,
                             eyebrow_proj=0.44):
    """True 3-layer architectural window bay (core shadow backing -> glazing -> teal aluminum mullions
    + optional recessed under-sill louver AC grille + projecting sunshade eyebrow fin)."""
    # Deep shadow backing & glass plane recessed 0.28 m behind facade wall
    n_core = n_wall - 0.36
    n_glass = n_wall - 0.24
    n_frame = n_wall - 0.16
    w_bay = u1 - u0
    z_glass_bot = z_sill + (louver_h if has_louver else 0.0)

    # Dark interior backing + glass sheet
    _edge_box(p_win, a, b, u0 + 0.04, u1 - 0.04, n_core - 0.06, n_core, z_sill, z_head, 'core')
    _edge_box(p_win, a, b, u0 + 0.05, u1 - 0.05, n_glass - 0.03, n_glass, z_glass_bot + 0.04, z_head - 0.04, 'glazing')

    # Crisp dark-teal anodized aluminum outer frame & vertical mullions + upper transom
    _edge_box(p_win, a, b, u0, u1, n_frame - 0.08, n_frame, z_glass_bot, z_glass_bot + 0.07, 'teal_frame')
    _edge_box(p_win, a, b, u0, u1, n_frame - 0.08, n_frame, z_head - 0.07, z_head, 'teal_frame')
    z_trans = z_head - 0.42
    if z_trans > z_glass_bot + 0.45:
        _edge_box(p_win, a, b, u0 + 0.04, u1 - 0.04, n_frame - 0.07, n_frame, z_trans - 0.035, z_trans + 0.035, 'teal_frame')
    for k in range(mullions + 2):
        um = u0 + k * (w_bay / (mullions + 1))
        hw = 0.042 if k in (0, mullions + 1) else 0.032
        _edge_box(p_win, a, b, um - hw, um + hw, n_frame - 0.08, n_frame, z_glass_bot, z_head, 'teal_frame')

    # Under-sill horizontal louver AC grille box + projecting window sill drip shelf (ref_04_d1_facade_closeup.png!)
    if has_louver:
        _edge_box(p_det, a, b, u0 + 0.04, u1 - 0.04, n_wall - 0.28, n_wall - 0.06, z_sill, z_sill + 0.05, 'louver_dark')
        # Crisp projecting sill shelf separating glass above from recessed louver slats below (casts crisp shadow!)
        _edge_box(p_det, a, b, u0 + 0.02, u1 - 0.02, n_wall - 0.28, n_wall + 0.16, z_glass_bot - 0.07, z_glass_bot + 0.02, 'tile_grey')
        for si in range(3):
            sz = z_sill + 0.13 + si * ((louver_h - 0.28) / 2.0)
            _edge_box(p_det, a, b, u0 + 0.06, u1 - 0.06, n_wall - 0.22, n_wall + 0.02, sz - 0.032, sz + 0.032, 'louver_dark')

    # Projecting crisp horizontal sunshade eyebrow fin above window head (ref_04!)
    if has_eyebrow:
        _edge_box(p_det, a, b, u0 - 0.06, u1 + 0.06, n_wall - 0.04, n_wall + eyebrow_proj,
                  z_head - 0.02, z_head + 0.09, 'tile_grey')


def _build_type_a(b, q, p_struct, p_win, p_roof, p_sign):
    """Type A: NE Atrium / Skylight Main College Building (~1090 m2, 40.2 x 27.2 m, h=18.0 m + penthouse 21.2 m).
    Verified on ref_01, ref_04, ref_05, ref_06 & official_drone_crop_nw_gf/mid_ed.
    q = [p_S, p_E, p_N, p_W]:
      0->1 = SE long courtyard facade (~40.8 m)
      1->2 = NE road gable end (~28.4 m)
      2->3 = NW long courtyard facade (~39.7 m)
      3->0 = SW spine end (~25.9 m)
    """
    code = BUILDING_META[b['id']][1] if b['id'] in BUILDING_META else ADDED_TYPE_A_CODE
    z_base = 0.16
    z_f2, z_f3, z_f4, z_roof = 4.80, 8.70, 12.60, 16.50
    z_para = 18.00

    # 1. Core structural massing:
    # Solid NE end shear-wall block (s in [0.77, 1.00]) split into left & right flank towers framing central NE U-slot!
    _quad_prism(p_struct, q, 0.77, 1.00, 0.00, 0.34, z_base, z_roof, 'tile_cream')
    _quad_prism(p_struct, q, 0.77, 1.00, 0.66, 1.00, z_base, z_roof, 'tile_cream')
    # Central recessed NE atrium bridge core behind the 3.2 m open U-slot (s in [0.77, 0.89])
    _quad_prism(p_struct, q, 0.77, 0.89, 0.33, 0.67, z_base, z_roof, 'tile_grey')
    # Solid SW end service/stair block (s in [0.00, 0.21])
    _quad_prism(p_struct, q, 0.00, 0.21, 0.00, 1.00, z_base, z_roof, 'tile_cream')

    # Middle classroom volume (s in [0.21, 0.77]):
    # 1F recessed inner lobby/classroom core behind 2.3 m deep open colonnades on BOTH SE & NW sides (ref_04!)
    _quad_prism(p_struct, q, 0.21, 0.77, 0.095, 0.905, z_base, z_f2, 'tile_grey')
    # 2F-4F recessed inner classroom core (t in [0.025, 0.975]) so projecting window picture-frames have true depth!
    _quad_prism(p_struct, q, 0.21, 0.77, 0.025, 0.975, z_f2, z_roof, 'tile_cream')
    # Full-footprint roof deck slab (z = 16.20 .. 16.62 m)
    _quad_prism(p_struct, q, 0.00, 1.00, 0.00, 1.00, 16.20, 16.62, 'concrete_slab')

    # 2. 3-Course Staggered Rusticated Split-Granite Plinth Base on solid end shear walls (z = 0.16 .. 1.38 m, ref_04!)
    for edge_i, (a, c, u_ranges) in enumerate([
        (q[0], q[1], [(0.0, 0.21), (0.77, 1.00)]),        # SE long face solid ends
        (q[2], q[3], [(0.0, 0.23), (0.79, 1.00)]),        # NW long face solid ends
        (q[1], q[2], [(0.0, 0.34), (0.66, 1.00)]),        # NE gable flank towers
        (q[3], q[0], [(0.0, 1.00)]),                      # SW spine end
    ]):
        _, _, L = _edge_frame(a, c)
        for f0, f1 in u_ranges:
            ua_r, ub_r = f0 * L, f1 * L
            # Dark recessed continuous mortar backing strip behind split-granite blocks
            _edge_box(p_struct, a, c, ua_r, ub_r, -0.05, 0.055, z_base, z_base + 1.23, 'joint')
            span_r = ub_r - ua_r
            n_blk = max(3, int(round(span_r / 1.45)))
            blk_w = span_r / n_blk
            for ci in range(3):
                za = z_base + ci * 0.41
                zb = za + 0.355
                shift = 0.5 * blk_w if (ci % 2 == 1) else 0.0
                for bi in range(-1, n_blk + 1):
                    x0 = max(ua_r, ua_r + bi * blk_w + shift + 0.025)
                    x1 = min(ub_r, ua_r + (bi + 1) * blk_w + shift - 0.025)
                    if x1 - x0 > 0.18:
                        _edge_box(p_struct, a, c, x0, x1, 0.04, 0.135, za, zb, 'granite_rough')

    # 3. SE & NW Long Courtyard Facades (ref_04_d1_facade_closeup.png!)
    for side_idx, (a, c, s_col0, s_col1, s_end_ne, s_end_sw) in enumerate([
        (q[0], q[1], 0.21, 0.77, (0.78, 0.98), (0.02, 0.20)),
        (q[2], q[3], 0.23, 0.79, (0.02, 0.22), (0.80, 0.98)),
    ]):
        _, _, L = _edge_frame(a, c)
        u_c0, u_c1 = s_col0 * L, s_col1 * L
        span = u_c1 - u_c0

        # 1F Open Colonnade: 5 thick square stone piers with rough granite base collars + recessed 1F windows
        n_bays = 4
        bay_w = span / n_bays
        for k in range(n_bays + 1):
            uk = u_c0 + k * bay_w
            # Rough granite plinth collar (z = 0.16 .. 1.32 m) + smooth light-stone pier shaft up to 2F soffit
            _edge_box(p_struct, a, c, uk - 0.42, uk + 0.42, -0.82, 0.04, z_base, 1.32, 'granite_rough')
            _edge_box(p_struct, a, c, uk - 0.36, uk + 0.36, -0.76, -0.02, 1.32, z_f2, 'tile_grey')
        # 1F recessed classroom windows along colonnade back wall (n = -2.30 m)
        for k in range(n_bays):
            ua = u_c0 + k * bay_w + 0.65
            ub = u_c0 + (k + 1) * bay_w - 0.65
            _add_recessed_window_bay(p_win, p_win, a, c, ua, ub, 0.95, 3.85, -2.35,
                                     mullions=4, has_louver=False, has_eyebrow=False)

        # 2F-4F Bold Projecting Picture-Frame Classroom Block (ref_04!)
        # Continuous horizontal concrete slab bands & top cornice frame projecting +0.24 m proud of core
        for zf in (z_f2, z_f3, z_f4, z_roof):
            h_band = 0.68 if zf == z_f2 else 0.56
            _edge_box(p_struct, a, c, u_c0 - 0.22, u_c1 + 0.22, -0.68, 0.24, zf - 0.24, zf + h_band - 0.24, 'tile_cream')
        # Vertical picture-frame dividing piers between the 4 classroom bays (z = z_f2 .. z_roof)
        for k in range(n_bays + 1):
            uk = u_c0 + k * bay_w
            hw = 0.44 if k in (0, n_bays) else 0.36
            _edge_box(p_struct, a, c, uk - hw, uk + hw, -0.68, 0.24, z_f2, z_roof, 'tile_cream')
        # Recessed multi-pane classroom windows + under-sill louver AC grilles + projecting sunshade eyebrows!
        for fl_z in (z_f2, z_f3, z_f4):
            for k in range(n_bays):
                ua = u_c0 + k * bay_w + 0.42
                ub = u_c0 + (k + 1) * bay_w - 0.42
                _add_recessed_window_bay(
                    p_win, p_win, a, c, ua, ub,
                    z_sill=fl_z + 0.44, z_head=fl_z + 3.22, n_wall=-0.10,
                    mullions=4, has_louver=True, louver_h=0.68, has_eyebrow=True, eyebrow_proj=0.46,
                )

        # Vertical rainwater downpipe right at junction between projecting classroom block & solid shear wall (ref_04!)
        u_dp = u_c1 + 0.34 if side_idx == 0 else u_c0 - 0.34
        _edge_box(p_win, a, c, u_dp - 0.065, u_dp + 0.065, 0.02, 0.15, z_base + 0.20, z_roof + 0.20, 'skylight_frame')

        # Solid End Shear Walls: paired horizontal framed dark-teal louvered vent windows (ref_04!) + clean stone joints
        for f0, f1 in (s_end_ne, s_end_sw):
            ue0, ue1 = f0 * L, f1 * L
            um = 0.5 * (ue0 + ue1)
            for fl_z in (z_base + 1.80, z_f2 + 1.25, z_f3 + 1.25, z_f4 + 1.25):
                for du in (-1.48, 1.48):
                    # Crisp protruding frame surround + top lintel hood + 4 deep louver blades + stone sill (pops in clay!)
                    ua, ub = um + du - 0.96, um + du + 0.96
                    _edge_box(p_win, a, c, ua, ub, -0.02, 0.06, fl_z, fl_z + 0.96, 'core')
                    _edge_box(p_struct, a, c, ua - 0.08, ub + 0.08, -0.02, 0.18, fl_z + 0.94, fl_z + 1.04, 'granite_step')
                    _edge_box(p_win, a, c, ua - 0.04, ub + 0.04, 0.02, 0.14, fl_z + 0.89, fl_z + 0.96, 'teal_frame')
                    _edge_box(p_win, a, c, ua - 0.04, ua + 0.05, 0.02, 0.14, fl_z, fl_z + 0.96, 'teal_frame')
                    _edge_box(p_win, a, c, ub - 0.05, ub + 0.04, 0.02, 0.14, fl_z, fl_z + 0.96, 'teal_frame')
                    for li in range(4):
                        lz = fl_z + 0.14 + li * 0.21
                        _edge_box(p_win, a, c, ua + 0.05, ub - 0.05, 0.03, 0.13, lz - 0.032, lz + 0.032, 'louver_dark')
                    _edge_box(p_struct, a, c, ua - 0.08, ub + 0.08, -0.02, 0.18, fl_z - 0.10, fl_z, 'granite_step')
            # Horizontal ashlar stone course reveal joints placed strictly BETWEEN window tiers (zero overlap with vents!)
            for rz in (3.85, 4.80, 8.70, 12.60, 16.50):
                _edge_box(p_struct, a, c, ue0 - 0.25, ue1 + 0.25, -0.01, 0.038, rz - 0.026, rz + 0.026, 'joint')

    # 4. NE Road-Facing Gable End (Edge 1->2, ref_01_c1_ne_gable_sign.png & ref_06_f1_canopy_sign_zoom.png!)
    a_ne, b_ne = q[1], q[2]
    _, _, L_ne = _edge_frame(a_ne, b_ne)
    # 3 levels of open concrete bridge walkways spanning across the central recessed atrium U-slot (t = 0.34..0.66)
    u_slot0, u_slot1 = 0.34 * L_ne, 0.66 * L_ne
    for zf in (z_f2, z_f3, z_f4):
        _edge_box(p_struct, a_ne, b_ne, u_slot0 - 0.15, u_slot1 + 0.15, -3.40, -0.35, zf - 0.24, zf + 0.26, 'concrete_slab')
        # Horizontal bridge safety handrail + vertical stanchions & recessed inner atrium glazing with mullions
        _edge_box(p_win, a_ne, b_ne, u_slot0, u_slot1, -0.52, -0.42, zf + 1.05, zf + 1.14, 'steel')
        _edge_box(p_win, a_ne, b_ne, u_slot0, u_slot1, -0.50, -0.44, zf + 0.65, zf + 0.71, 'steel')
        for si in range(1, 6):
            us_r = u_slot0 + si * ((u_slot1 - u_slot0) / 6.0)
            _edge_box(p_win, a_ne, b_ne, us_r - 0.03, us_r + 0.03, -0.50, -0.44, zf + 0.26, zf + 1.10, 'steel')
        _add_recessed_window_bay(p_win, p_win, a_ne, b_ne, u_slot0 + 0.35, u_slot1 - 0.35,
                                 zf + 0.30, zf + 3.15, -3.15, mullions=4, has_louver=False, has_eyebrow=False)
    # 1F Glazed Recessed Entrance Vestibule behind full-width granite landing & framing portal columns (ref_01!)
    _edge_box(p_struct, a_ne, b_ne, u_slot0 - 0.10, u_slot1 + 0.10, -3.30, 0.55, -0.05, 0.78, 'granite_step')
    for u_col in (u_slot0 + 0.20, u_slot1 - 0.20):
        _edge_box(p_struct, a_ne, b_ne, u_col - 0.24, u_col + 0.24, -1.60, -1.12, 0.78, 3.85, 'tile_grey')
    _add_recessed_window_bay(p_win, p_win, a_ne, b_ne, u_slot0 + 0.12, u_slot1 - 0.12,
                             0.78, 3.82, -2.90, mullions=5, has_louver=False, has_eyebrow=False)
    # 1F flank side louver window next to left side of entrance canopy (ref_01!)
    _edge_box(p_win, a_ne, b_ne, 0.22 * L_ne, 0.30 * L_ne, 0.0, 0.12, 1.85, 3.55, 'teal_frame')
    _edge_box(p_win, a_ne, b_ne, 0.23 * L_ne, 0.29 * L_ne, 0.04, 0.14, 1.95, 3.45, 'core')
    # Low flanking granite hedge planter curbs beside entrance stairs (ref_01!)
    _edge_box(p_struct, a_ne, b_ne, 0.04 * L_ne, u_slot0 - 1.15, 0.15, 1.45, -0.05, 0.52, 'granite_step')
    _edge_box(p_struct, a_ne, b_ne, u_slot1 + 1.15, 0.96 * L_ne, 0.15, 1.45, -0.05, 0.52, 'granite_step')
    # Horizontal & vertical ashlar stone panel reveal grid across NE gable flank towers (ref_01!)
    for f_u0, f_u1 in ((0.01, 0.33), (0.67, 0.99)):
        for rz in (3.10, 4.80, 6.75, 8.70, 10.65, 12.60, 14.55, 16.50):
            _edge_box(p_struct, a_ne, b_ne, f_u0 * L_ne, f_u1 * L_ne, -0.01, 0.035, rz - 0.022, rz + 0.022, 'joint')
        for k_v in (1, 2, 3):
            uv_j = (f_u0 + (f_u1 - f_u0) * (k_v / 4.0)) * L_ne
            _edge_box(p_struct, a_ne, b_ne, uv_j - 0.022, uv_j + 0.022, -0.01, 0.032, 1.40, 16.50, 'joint')
    # Top bridging lintel frame spanning the NE gable U-slot at roof level (ref_01!)
    _edge_box(p_struct, a_ne, b_ne, u_slot0 - 0.20, u_slot1 + 0.20, -2.60, -0.10, z_roof - 0.30, z_roof + 0.55, 'tile_cream')

    # 1F Projecting White Cantilever Entrance Canopy (ref_01, ref_06 & drone #30!) + Red Fascia + Skylight Curb + 5 Granite Steps
    u_can0, u_can1 = 0.24 * L_ne, 0.76 * L_ne
    _edge_box(p_struct, a_ne, b_ne, u_can0, u_can1, -1.60, 2.55, 3.85, 4.65, 'tile_cream')
    # Perimeter coping lip & recessed square skylight/planter curb on top of canopy (drone #30!)
    _edge_box(p_struct, a_ne, b_ne, u_can0, u_can1, 2.38, 2.58, 4.65, 4.78, 'granite_step')
    _edge_box(p_struct, a_ne, b_ne, u_can0, u_can0 + 0.20, -0.20, 2.58, 4.65, 4.78, 'granite_step')
    _edge_box(p_struct, a_ne, b_ne, u_can1 - 0.20, u_can1, -0.20, 2.58, 4.65, 4.78, 'granite_step')
    u_sky_c = u_can0 + 0.28 * (u_can1 - u_can0)
    _edge_box(p_struct, a_ne, b_ne, u_sky_c - 0.85, u_sky_c + 0.85, 0.55, 1.95, 4.65, 4.86, 'tile_grey')
    _edge_box(p_win, a_ne, b_ne, u_sky_c - 0.65, u_sky_c + 0.65, 0.75, 1.75, 4.74, 4.90, 'glazing')
    # Red college banner/fascia strip along canopy front edge (ref_06 & drone #30!)
    _edge_box(p_sign, a_ne, b_ne, u_can0 + 1.4, u_can1 - 1.4, 2.53, 2.63, 3.96, 4.54, 'sign_red')
    # 5 wide granite entrance steps ascending from ground to lobby datum + side cheek planters
    for si in range(5):
        n_step_out = 2.65 - si * 0.42
        z_step_top = 0.08 + (si + 1) * 0.14
        _edge_box(p_struct, a_ne, b_ne, u_slot0 - 0.4, u_slot1 + 0.4, n_step_out - 0.46, n_step_out, -0.05, z_step_top, 'granite_step')
    for u_ck in (u_slot0 - 0.75, u_slot1 + 0.75):
        _edge_box(p_struct, a_ne, b_ne, u_ck - 0.35, u_ck + 0.35, 0.0, 2.75, -0.05, 0.85, 'granite_step')

    # Right-hand flank shear wall 3x3 framed top square vent cluster + Crisp Vertical 3D Building Code (ref_01 & ref_02!)
    u_flank_r = 0.83 * L_ne
    for r in range(3):
        for c_i in range(3):
            uv = u_flank_r + (c_i - 1) * 0.58
            zv = 15.25 + (r - 1) * 0.58
            _edge_box(p_win, a_ne, b_ne, uv - 0.22, uv + 0.22, 0.0, 0.12, zv - 0.22, zv + 0.22, 'teal_frame')
            _edge_box(p_win, a_ne, b_ne, uv - 0.15, uv + 0.15, 0.08, 0.14, zv - 0.15, zv + 0.15, 'louver_dark')
    # Direct raised 3D architectural letters on tiled wall (no muddy flat backing rectangle, ref_02!)
    _add_sign_text(p_sign, a_ne, b_ne, u_flank_r, 0.02, 11.40, code, char_h=1.40, depth=0.18,
                   mat='sign_dark', vertical=True)
    # Horizontal building code cleanly on the upper SE roof parapet fascia (z=17.25 m, zero window clash!)
    _, _, L_se = _edge_frame(q[0], q[1])
    _add_sign_text(p_sign, q[0], q[1], 0.88 * L_se, 0.02, 17.25, code, char_h=1.05, depth=0.14,
                   mat='sign_dark', vertical=False)

    # SW Spine End (Edge 3->0): clean vertical recessed stair glazing strip & 2F/3F bridge connection lintels
    a_sw, b_sw = q[3], q[0]
    _, _, L_sw = _edge_frame(a_sw, b_sw)
    for zf in (z_f2, z_f3, z_f4):
        _add_recessed_window_bay(p_win, p_win, a_sw, b_sw, 0.34 * L_sw, 0.66 * L_sw,
                                 zf + 0.70, zf + 3.05, 0.0, mullions=4, has_louver=False, has_eyebrow=True, eyebrow_proj=0.36)

    # 5. Rooftop Parapet, Slim Metal Coping Guardrail (#30/#42/#45), Central Glazed Skylight Monitor & NE Stair Penthouse
    _parapet_loop(p_roof, q, thickness=0.45, z0=16.50, z1=z_para, mat='tile_cream')
    _parapet_loop(p_roof, q, thickness=0.52, z0=z_para, z1=z_para + 0.14, mat='granite_step', outer_shift=0.04)
    # Continuous slim rooftop metal lightning/safety top rail along SE, NW and SW parapet crests (#30/#42/#45!)
    for (ea, eb, u_fracs) in (
        (q[0], q[1], (0.02, 0.76)),
        (q[2], q[3], (0.02, 0.98)),
        (q[3], q[0], (0.02, 0.98)),
    ):
        _, _, L_e = _edge_frame(ea, eb)
        u0_r, u1_r = u_fracs[0] * L_e, u_fracs[1] * L_e
        _edge_box(p_win, ea, eb, u0_r, u1_r, -0.25, -0.19, z_para + 0.44, z_para + 0.49, 'steel')
        n_posts = max(4, int(round((u1_r - u0_r) / 4.2)))
        for pi in range(n_posts + 1):
            up = u0_r + pi * (u1_r - u0_r) / n_posts
            _edge_box(p_win, ea, eb, up - 0.025, up + 0.025, -0.245, -0.195, z_para + 0.14, z_para + 0.46, 'steel')

    # Central longitudinal raised skylight monitor (s in [0.10, 0.85], t in [0.32, 0.68], z = 16.62 .. 19.65 m)
    _quad_prism(p_roof, q, 0.10, 0.85, 0.32, 0.68, 16.60, 18.25, 'tile_grey')
    # Recessed clerestory glass strip along both sides of monitor base
    _quad_prism(p_win, q, 0.12, 0.83, 0.305, 0.695, 17.35, 18.08, 'clerestory')
    # Pitched/ridged glazed skylight roof above monitor (lofted ridge!)
    for k in range(8):
        sa = 0.11 + k * (0.73 / 8.0)
        sb = 0.11 + (k + 1) * (0.73 / 8.0)
        # Watertight ridge tent prism for each skylight bay
        p_l0, p_l1 = _quad_pt(q, sa, 0.32), _quad_pt(q, sb, 0.32)
        p_r0, p_r1 = _quad_pt(q, sa, 0.68), _quad_pt(q, sb, 0.68)
        p_m0, p_m1 = _quad_pt(q, sa, 0.50), _quad_pt(q, sb, 0.50)
        sec0 = [(p_l0[0], p_l0[1], 18.25), (p_r0[0], p_r0[1], 18.25), (p_m0[0], p_m0[1], 19.55)]
        sec1 = [(p_l1[0], p_l1[1], 18.25), (p_r1[0], p_r1[1], 18.25), (p_m1[0], p_m1[1], 19.55)]
        p_win.loft([sec0, sec1], 'glazing')
        # Crisp white skylight metal structural rib between bays
        s_rib = sa
        rl, rm, rr = _quad_pt(q, s_rib, 0.31), _quad_pt(q, s_rib, 0.50), _quad_pt(q, s_rib, 0.69)
        p_roof.rod((*rl, 18.25), (*rm, 19.62), 0.14, 'skylight_frame', sides=4, depth=0.18)
        p_roof.rod((*rm, 19.62), (*rr, 18.25), 0.14, 'skylight_frame', sides=4, depth=0.18)
    # Ridge cap beam
    p_roof.rod((*_quad_pt(q, 0.10, 0.50), 19.62), (*_quad_pt(q, 0.85, 0.50), 19.62), 0.18, 'skylight_frame', sides=4, depth=0.22)

    # NE Corner Sculptural Cantilevered Stair/Elevator Penthouse Tower (z = 16.60 .. 21.30 m, official_drone_crop & pano_14!)
    _quad_prism(p_roof, q, 0.77, 0.99, 0.01, 0.34, 16.60, 21.05, 'tile_cream')
    # Penthouse framed horizontal louver ribbon on NE road face (3 crisp slats + frame)
    ua_p, ub_p = 0.07 * L_ne, 0.29 * L_ne
    _edge_box(p_win, a_ne, b_ne, ua_p, ub_p, 0.0, 0.06, 19.25, 20.15, 'core')
    _edge_box(p_win, a_ne, b_ne, ua_p - 0.06, ub_p + 0.06, 0.02, 0.14, 20.08, 20.18, 'teal_frame')
    _edge_box(p_win, a_ne, b_ne, ua_p - 0.06, ub_p + 0.06, 0.02, 0.14, 19.20, 19.30, 'teal_frame')
    for li in range(3):
        lz = 19.44 + li * 0.22
        _edge_box(p_win, a_ne, b_ne, ua_p + 0.04, ub_p - 0.04, 0.04, 0.13, lz - 0.03, lz + 0.03, 'louver_dark')
    # Cantilevered roof hood & open sculptural concrete portal frame extending over NE slot (pano_14!)
    _quad_prism(p_roof, q, 0.75, 1.00, 0.00, 0.44, 20.85, 21.32, 'tile_grey')
    _quad_prism(p_roof, q, 0.94, 1.00, 0.35, 0.44, 18.00, 21.15, 'tile_grey')
    # Solid skylight gable end bulkheads so ridge roof terminates cleanly
    for s_end in (0.10, 0.84):
        p_l, p_r, p_m = _quad_pt(q, s_end, 0.31), _quad_pt(q, s_end, 0.69), _quad_pt(q, s_end, 0.50)
        p_l2, p_r2, p_m2 = _quad_pt(q, s_end + 0.012, 0.31), _quad_pt(q, s_end + 0.012, 0.69), _quad_pt(q, s_end + 0.012, 0.50)
        p_roof.loft([
            [(p_l[0], p_l[1], 18.20), (p_r[0], p_r[1], 18.20), (p_m[0], p_m[1], 19.62)],
            [(p_l2[0], p_l2[1], 18.20), (p_r2[0], p_r2[1], 18.20), (p_m2[0], p_m2[1], 19.62)],
        ], 'tile_grey')


def _build_type_b(b, q, p_struct, p_win, p_balc, p_sign):
    """Type B: SW Diagonal Sawtooth Teaching Wing (~523 m2, 56 x 12.8 m, h=15.5 m).
    Verified on ref_08_g_sawtooth_nw_facade.png & official_drone_crop_nw_gf/mid_ed/se_cb!
    q = [p_SW_S, p_NE_S, p_NE_N, p_SW_N]:
      0->1 = SE long open-air balcony corridor facade (~55.0 m, +11.4 deg)
      1->2 = NE spine end (~12.1 m)
      2->3 = NW long planter-trough classroom window facade (~57.1 m, -168.8 deg)
      3->0 = SW lakeside corridor end (~13.6 m)
    """
    _, code, _ = BUILDING_META[b['id']]
    z_base = 0.16
    z_fls = (z_base, Z_FLOORS[0], Z_FLOORS[1], Z_FLOORS[2], 15.05)  # 0.16, 3.95, 7.65, 11.35, 15.05
    z_para = 16.05

    # 1. Core massing recessed along BOTH SE open balcony (t=0.16) and NW windows (t=0.94) for zero window clipping!
    _quad_prism(p_struct, q, 0.03, 0.97, 0.16, 0.94, z_base, 15.05, 'tile_cream')
    # Solid SW lakeside end shear block (s in [0.00, 0.055]) & NE end stair block (s in [0.945, 1.00])
    _quad_prism(p_struct, q, 0.00, 0.055, 0.00, 1.00, z_base, 15.05, 'tile_grey')
    _quad_prism(p_struct, q, 0.945, 1.00, 0.00, 1.00, z_base, 15.05, 'tile_grey')
    # Full roof deck slab
    _quad_prism(p_struct, q, 0.00, 1.00, 0.00, 1.00, 14.72, 15.10, 'concrete_slab')

    # 2. NW Long Classroom Facade (Edge 2->3, ref_08_g_sawtooth_nw_facade.png!)
    # Iconic 8-bay concrete structural frame + projecting concrete planter-trough balcony spandrels + teal windows!
    a_nw, b_nw = q[2], q[3]
    _, _, L_nw = _edge_frame(a_nw, b_nw)
    u_nw0, u_nw1 = 0.055 * L_nw, 0.945 * L_nw
    n_bays = 8
    bay_w = (u_nw1 - u_nw0) / n_bays
    # Ground-floor planter curb along NW base
    _edge_box(p_struct, a_nw, b_nw, u_nw0, u_nw1, -0.35, 0.48, z_base, 0.72, 'granite_step')
    # Full-height vertical concrete frame piers (9 piers dividing 8 bays)
    for k in range(n_bays + 1):
        uk = u_nw0 + k * bay_w
        _edge_box(p_struct, a_nw, b_nw, uk - 0.24, uk + 0.24, -0.65, 0.28, z_base, 15.05, 'tile_grey')
    # Floor slab edges & stepped projecting concrete planter-trough spandrels on 2F, 3F, 4F (ref_08!)
    for fi, zf in enumerate(z_fls[:4]):
        z_top = z_fls[fi + 1]
        if fi > 0:
            # Continuous projecting floor slab soffit + stepped white concrete flower-box trough per bay!
            _edge_box(p_struct, a_nw, b_nw, u_nw0 - 0.15, u_nw1 + 0.15, -0.65, 0.56, zf - 0.24, zf + 0.10, 'tile_grey')
            for k in range(n_bays):
                ua = u_nw0 + k * bay_w + 0.28
                ub = u_nw0 + (k + 1) * bay_w - 0.28
                # Stepped projecting planter trough parapet (ref_08!)
                _edge_box(p_balc, a_nw, b_nw, ua, ub, 0.08, 0.58, zf + 0.08, zf + 0.86, 'tile_cream')
                _edge_box(p_balc, a_nw, b_nw, ua + 0.12, ub - 0.12, 0.12, 0.48, zf + 0.72, zf + 0.82, 'joint')
        # Recessed multi-pane dark-teal aluminum classroom windows in every bay!
        for k in range(n_bays):
            ua = u_nw0 + k * bay_w + 0.26
            ub = u_nw0 + (k + 1) * bay_w - 0.26
            z_s = zf + (0.62 if fi == 0 else 0.86)
            _add_recessed_window_bay(p_win, p_win, a_nw, b_nw, ua, ub, z_s, z_top - 0.34,
                                     n_wall=-0.16, mullions=4, has_louver=False, has_eyebrow=False)

    # 3. SE Long Open-Air Exterior Balcony Corridor Facade (Edge 0->1, official_drone_crop_mid_ed/se_cb!)
    a_se, b_se = q[0], q[1]
    _, _, L_se = _edge_frame(a_se, b_se)
    u_se0, u_se1 = 0.055 * L_se, 0.945 * L_se
    bay_se = (u_se1 - u_se0) / n_bays
    # Outer vertical structural colonnade piers along open balcony edge
    for k in range(n_bays + 1):
        uk = u_se0 + k * bay_se
        _edge_box(p_struct, a_se, b_se, uk - 0.24, uk + 0.24, -0.52, 0.04, z_base, 15.05, 'tile_grey')
    # 4-tier open balcony walkway slabs, terracotta-red waist parapets, stainless rails & inner corridor windows!
    for fi, zf in enumerate(z_fls[:4]):
        z_top = z_fls[fi + 1]
        if fi > 0:
            # Open corridor walkway slab + red-brick paved floor strip + concrete outer fascia
            _edge_box(p_balc, a_se, b_se, u_se0 - 0.10, u_se1 + 0.10, -2.10, 0.06, zf - 0.24, zf + 0.12, 'concrete_slab')
            _edge_box(p_balc, a_se, b_se, u_se0, u_se1, -1.95, -0.25, zf + 0.10, zf + 0.18, 'brick_paving')
            # Iconic warm terracotta/red-brick outer waist parapet + 2-bar stainless top rail & stanchions (official_drone_crop!)
            _edge_box(p_balc, a_se, b_se, u_se0, u_se1, -0.22, 0.02, zf + 0.12, zf + 0.88, 'brick_wall')
            _edge_box(p_balc, a_se, b_se, u_se0, u_se1, -0.14, -0.02, zf + 1.08, zf + 1.15, 'steel')
            _edge_box(p_balc, a_se, b_se, u_se0, u_se1, -0.12, -0.04, zf + 0.96, zf + 1.00, 'steel')
            for k in range(n_bays):
                for sub in (0.33, 0.67):
                    u_st = u_se0 + (k + sub) * bay_se
                    _edge_box(p_win, a_se, b_se, u_st - 0.025, u_st + 0.025, -0.11, -0.05, zf + 0.86, zf + 1.12, 'steel')
        else:
            # 1F red-brick walkway floor
            _edge_box(p_balc, a_se, b_se, u_se0, u_se1, -2.10, 0.02, z_base, z_base + 0.10, 'brick_paving')
        # Inner corridor classroom windows + projecting door/window lintels along recessed wall (n = -1.95 m)
        for k in range(n_bays):
            ua = u_se0 + k * bay_se + 0.65
            ub = u_se0 + (k + 1) * bay_se - 0.65
            _add_recessed_window_bay(p_win, p_win, a_se, b_se, ua, ub, zf + 1.05, z_top - 0.45,
                                     n_wall=-1.82, mullions=3, has_louver=False, has_eyebrow=True, eyebrow_proj=0.22)

    # 4. SW Lakeside End Shear Wall (Edge 3->0): bold 3D recessed-pocket 3x3 stone louver waffle grids + granite plinth!
    a_sw, b_sw = q[3], q[0]
    _, _, L_sw = _edge_frame(a_sw, b_sw)
    um_sw = 0.5 * L_sw
    # 3-course rusticated granite plinth on SW lakeside end wall matching corridor stone towers (official_drone_crop!)
    for ci in range(3):
        za = z_base + ci * 0.41
        _edge_box(p_struct, a_sw, b_sw, 0.0, L_sw, -0.04, 0.12, za, za + 0.35, 'granite_rough')
    # Subtle horizontal floor reveal joints outside the central 3x3 waffle strip
    for rz in (4.65, 8.20, 11.75, 14.85):
        _edge_box(p_struct, a_sw, b_sw, 0.15, um_sw - 1.30, -0.01, 0.035, rz - 0.022, rz + 0.022, 'joint')
        _edge_box(p_struct, a_sw, b_sw, um_sw + 1.30, L_sw - 0.15, -0.01, 0.035, rz - 0.022, rz + 0.022, 'joint')
    for z_grp in (2.95, 6.45, 9.95, 13.45):
        # Deep dark backing + bold 0.18 m projecting 4x4 concrete waffle lattice creating 9 true shadowed punch pockets!
        _edge_box(p_win, a_sw, b_sw, um_sw - 1.12, um_sw + 1.12, -0.02, 0.05, z_grp - 1.04, z_grp + 1.04, 'core')
        for r in range(4):
            rz = z_grp - 0.99 + r * 0.66
            _edge_box(p_struct, a_sw, b_sw, um_sw - 1.14, um_sw + 1.14, 0.02, 0.20, rz - 0.10, rz + 0.10, 'tile_grey')
        for ci in range(4):
            uc_b = um_sw - 1.08 + ci * 0.72
            _edge_box(p_struct, a_sw, b_sw, uc_b - 0.10, uc_b + 0.10, 0.02, 0.20, z_grp - 1.05, z_grp + 1.05, 'tile_grey')
    # 3 slender white vertical exhaust/vent stacks with neat caps rising near SW rooftop tip (official_drone_crop_mid_ed!)
    for t_v in (0.30, 0.50, 0.70):
        _quad_prism(p_balc, q, 0.056, 0.064, t_v - 0.014, t_v + 0.014, 15.05, 17.45, 'skylight_frame')
        _quad_prism(p_balc, q, 0.054, 0.066, t_v - 0.019, t_v + 0.019, 17.45, 17.60, 'tile_grey')

    # 5. Rooftop Parapet, Expansion Ribs, NE Stair Bulkhead & 3D Wing Code Plaque
    _parapet_loop(p_struct, q, thickness=0.38, z0=15.05, z1=z_para, mat='tile_cream')
    _parapet_loop(p_struct, q, thickness=0.44, z0=z_para, z1=z_para + 0.12, mat='granite_step', outer_shift=0.03)
    # Subtle modular concrete roof tile seam ribs along the 56 m flat roof (official_drone_crop!)
    for ri in range(1, 9):
        sr = ri / 9.0
        _quad_prism(p_balc, q, sr - 0.004, sr + 0.004, 0.06, 0.94, 15.08, 15.20, 'tile_grey')
    # Compact NE rooftop stair bulkhead
    _quad_prism(p_struct, q, 0.87, 0.96, 0.25, 0.75, 15.05, 17.35, 'tile_grey')
    # Direct raised 3D wing code on SW end parapet fascia (clean margin above top 3x3 waffle grid!)
    _add_sign_text(p_sign, a_sw, b_sw, um_sw, 0.03, 15.62, code, char_h=0.88, depth=0.16,
                   mat='sign_dark', vertical=False)


def _build_type_c(b, q, p_bars, p_win, p_sign):
    """Type C: SW Spine Courtyard-Head Classroom Bar (~608 m2, 49.5 x 12.3 m, h=15.5 m).
    Verified on official_drone_crop_nw_gf & mid_ed (bold zone letter F/E/D/C centered on top parapet!).
    q: edge 0->1 = SW courtyard facade (~49.4 m), 2->3 = NE spine facade (~49.7 m).
    """
    _, code, zone = BUILDING_META[b['id']]
    z_base = 0.16
    z_fls = (z_base, Z_FLOORS[0], Z_FLOORS[1], Z_FLOORS[2], 15.05)
    z_para = 16.25

    # Core building volume (recessed 0.70 m on 2F-4F so classroom mullions, louvers & glass NEVER clip core!)
    _quad_prism(p_bars, q, 0.02, 0.98, 0.14, 0.94, z_base, Z_FLOORS[0], 'tile_grey')
    _quad_prism(p_bars, q, 0.00, 1.00, 0.055, 0.945, Z_FLOORS[0], 15.05, 'tile_cream')
    _quad_prism(p_bars, q, 0.00, 1.00, 0.00, 1.00, 14.75, 15.10, 'concrete_slab')

    # SW Courtyard Facade (Edge 0->1) & NE Spine Facade (Edge 2->3)
    for is_sw, (a, c) in ((True, (q[0], q[1])), (False, (q[2], q[3]))):
        _, _, L = _edge_frame(a, c)
        u0, u1 = 0.04 * L, 0.96 * L
        n_bays = 7
        bw = (u1 - u0) / n_bays
        for k in range(n_bays + 1):
            uk = u0 + k * bw
            _edge_box(p_bars, a, c, uk - 0.30, uk + 0.30, -0.58, 0.22, z_base, 15.05, 'tile_grey')
        for zf in z_fls[1:]:
            _edge_box(p_bars, a, c, u0 - 0.25, u1 + 0.25, -0.55, 0.22, zf - 0.24, zf + 0.36, 'tile_cream')
        for fi, zf in enumerate(z_fls[:4]):
            zt = z_fls[fi + 1]
            for k in range(n_bays):
                ua = u0 + k * bw + 0.34
                ub = u0 + (k + 1) * bw - 0.34
                nw = -1.55 if (is_sw and fi == 0) else -0.02
                _add_recessed_window_bay(
                    p_win, p_win, a, c, ua, ub,
                    z_sill=zf + (0.85 if fi == 0 else 0.42), z_head=zt - 0.38, n_wall=nw,
                    mullions=4, has_louver=(is_sw and fi > 0), louver_h=0.68,
                    has_eyebrow=(fi > 0), eyebrow_proj=0.52,
                )

    # Rooftop parapet + 2 modular stair/mechanical roof bulkheads + central low equipment screen
    _parapet_loop(p_bars, q, thickness=0.40, z0=15.05, z1=z_para, mat='tile_cream')
    _parapet_loop(p_bars, q, thickness=0.46, z0=z_para, z1=z_para + 0.12, mat='granite_step', outer_shift=0.03)
    for sc in (0.16, 0.84):
        _quad_prism(p_bars, q, sc - 0.06, sc + 0.06, 0.22, 0.78, 15.05, 17.55, 'tile_grey')
    _quad_prism(p_bars, q, 0.38, 0.62, 0.32, 0.68, 15.05, 16.45, 'concrete_slab')

    # Iconic Bold Single Zone Letter (G/E/D/C) centered high on SW courtyard parapet (official_drone_crop_nw_gf!)
    a_sw, b_sw = q[0], q[1]
    _, _, L_sw = _edge_frame(a_sw, b_sw)
    # Recessed picture-frame tablet bezel + bold deep extruded zone letter (casts razor-sharp clay shadow!)
    u_m = 0.50 * L_sw
    _edge_box(p_bars, a_sw, b_sw, u_m - 1.25, u_m + 1.25, -0.02, 0.08, 14.95, 16.32, 'tile_grey')
    _edge_box(p_bars, a_sw, b_sw, u_m - 1.25, u_m + 1.25, 0.08, 0.24, 16.20, 16.32, 'tile_cream')
    _edge_box(p_bars, a_sw, b_sw, u_m - 1.25, u_m + 1.25, 0.08, 0.24, 14.95, 15.07, 'tile_cream')
    _edge_box(p_bars, a_sw, b_sw, u_m - 1.25, u_m - 1.13, 0.08, 0.24, 15.07, 16.20, 'tile_cream')
    _edge_box(p_bars, a_sw, b_sw, u_m + 1.13, u_m + 1.25, 0.08, 0.24, 15.07, 16.20, 'tile_cream')
    _add_sign_text(p_sign, a_sw, b_sw, u_m, 0.08, 15.63, zone, char_h=1.08, depth=0.22,
                   mat='sign_dark', vertical=False)
    if len(code) == 2:
        _add_sign_text(p_sign, a_sw, b_sw, 0.12 * L_sw, 0.05, 15.65, code, char_h=0.95, depth=0.18,
                       mat='sign_dark', vertical=False)


def _build_type_d(b, q, p_bars, p_win, p_sign):
    """Type D: NE Spine Linking Classroom Bar (~625 m2, 46.6 x 13.5 m, h=15.5 m).
    1F Minnan dark-red brick podium arcade + 2F-4F light-cream framed classroom bays + open top sky-frame beam.
    """
    _, code, _ = BUILDING_META[b['id']]
    z_base = 0.16
    z_fls = (z_base, Z_FLOORS[0], Z_FLOORS[1], Z_FLOORS[2], 15.05)

    # 1F Minnan dark-red brick podium core (recessed 0.74 m on both faces for crisp unclipped recessed portals & windows!)
    _quad_prism(p_bars, q, 0.00, 1.00, 0.055, 0.945, z_base, Z_FLOORS[0], 'brick_wall')
    # 2F-4F light-cream classroom volume
    _quad_prism(p_bars, q, 0.00, 1.00, 0.055, 0.945, Z_FLOORS[0], 15.05, 'tile_cream')
    _quad_prism(p_bars, q, 0.00, 1.00, 0.00, 1.00, 14.75, 15.10, 'concrete_slab')

    for is_ne, (a, c) in ((False, (q[0], q[1])), (True, (q[2], q[3]))):
        _, _, L = _edge_frame(a, c)
        u0, u1 = 0.04 * L, 0.96 * L
        n_bays = 7
        bw = (u1 - u0) / n_bays
        # 1F red-brick podium arcade piers & recessed entrance portals
        for k in range(n_bays + 1):
            uk = u0 + k * bw
            _edge_box(p_bars, a, c, uk - 0.42, uk + 0.42, -0.25, 0.26, z_base, Z_FLOORS[0], 'brick_wall')
            _edge_box(p_bars, a, c, uk - 0.30, uk + 0.30, -0.35, 0.22, Z_FLOORS[0], 16.15, 'tile_grey')
        # 1F brick entablature & upper floor bands + top open sky-frame beam (z = 16.15 m!)
        _edge_box(p_bars, a, c, u0 - 0.35, u1 + 0.35, -0.20, 0.28, Z_FLOORS[0] - 0.55, Z_FLOORS[0] + 0.20, 'brick_wall')
        for zf in z_fls[2:]:
            _edge_box(p_bars, a, c, u0 - 0.25, u1 + 0.25, -0.35, 0.22, zf - 0.22, zf + 0.32, 'tile_cream')
        _edge_box(p_bars, a, c, u0 - 0.25, u1 + 0.25, -0.22, 0.24, 15.80, 16.22, 'tile_grey')

        # 1F deep dark portal windows + 2F-4F classroom windows with louver grilles & sunshade eyebrows
        for fi, zf in enumerate(z_fls[:4]):
            zt = z_fls[fi + 1]
            for k in range(n_bays):
                ua = u0 + k * bw + 0.44
                ub = u0 + (k + 1) * bw - 0.44
                _add_recessed_window_bay(
                    p_win, p_win, a, c, ua, ub,
                    z_sill=zf + (0.65 if fi == 0 else 0.42), z_head=zt - (0.58 if fi == 0 else 0.38),
                    n_wall=-0.02, mullions=3, has_louver=(fi > 0), louver_h=0.62,
                    has_eyebrow=(fi > 0), eyebrow_proj=0.48,
                )
        if is_ne:
            # 3-step granite entrance threshold at central bay on NE courtyard side
            um = 0.5 * L
            for si in range(3):
                _edge_box(p_bars, a, c, um - 2.4, um + 2.4, 0.25 + si * 0.36, 0.65 + si * 0.36,
                          -0.05, 0.16 + (2 - si) * 0.14, 'granite_step')
            _add_sign_text(p_sign, a, c, 0.50 * L, 0.24, 15.50, code, char_h=0.95, depth=0.11,
                           mat='sign_dark', vertical=False, backing_mat='tile_cream', backing_pad=0.16)

    _parapet_loop(p_bars, q, thickness=0.38, z0=15.05, z1=15.80, mat='tile_cream')
    for sc in (0.18, 0.82):
        _quad_prism(p_bars, q, sc - 0.06, sc + 0.06, 0.25, 0.75, 15.05, 17.25, 'tile_grey')


def _build_type_e(b, q, p_wings, p_win, p_sign):
    """Type E: Spine-Flanking Slim Gallery / Classroom Wing (~310 m2, 51.4 x 6.1 m, h=15.5 m).
    Verified on official_hqu_spine_gallery.jpg: crisp 8-bay concrete open frame, red-brick 1F base,
    recessed cream inner classroom wall with dark-teal ribbon windows, stainless handrails & open sky-frame top beam.
    """
    _, code, _ = BUILDING_META[b['id']]
    z_base = 0.16
    z_fls = (z_base, Z_FLOORS[0], Z_FLOORS[1], Z_FLOORS[2], 15.05)

    # Recessed slim inner classroom core (t in [0.22, 0.78] -> 1.34 m inside so gallery windows never clip!)
    _quad_prism(p_wings, q, 0.02, 0.98, 0.22, 0.78, z_base, 15.05, 'tile_cream')
    # 1F red-brick walkway floor base + 2F/3F/4F/Roof full-width concrete deck slabs
    _quad_prism(p_wings, q, 0.00, 1.00, 0.00, 1.00, z_base, z_base + 0.12, 'brick_paving')
    for zf in z_fls[1:]:
        _quad_prism(p_wings, q, 0.00, 1.00, 0.00, 1.00, zf - 0.24, zf + 0.16, 'concrete_slab')

    for side_i, (a, c) in enumerate([(q[0], q[1]), (q[2], q[3])]):
        _, _, L = _edge_frame(a, c)
        u0, u1 = 0.02 * L, 0.98 * L
        n_bays = 8
        bw = (u1 - u0) / n_bays
        # 9 exposed concrete structural portal piers + top open sky-frame beam (z = 15.95 m!)
        for k in range(n_bays + 1):
            uk = u0 + k * bw
            _edge_box(p_wings, a, c, uk - 0.22, uk + 0.22, -0.44, 0.06, z_base, 15.95, 'tile_grey')
        _edge_box(p_wings, a, c, u0 - 0.20, u1 + 0.20, -0.36, 0.08, 15.58, 15.98, 'tile_grey')
        # Horizontal stainless handrail bars on 2F/3F/4F/Roof galleries + recessed classroom ribbon windows
        for fi, zf in enumerate(z_fls[:4]):
            zt = z_fls[fi + 1]
            if fi > 0:
                _edge_box(p_win, a, c, u0, u1, -0.10, -0.02, zf + 0.56, zf + 0.61, 'steel')
                _edge_box(p_win, a, c, u0, u1, -0.10, -0.02, zf + 1.04, zf + 1.11, 'steel')
            for k in range(n_bays):
                ua = u0 + k * bw + 0.35
                ub = u0 + (k + 1) * bw - 0.35
                _add_recessed_window_bay(p_win, p_win, a, c, ua, ub, zf + 0.95, zt - 0.45,
                                         n_wall=-0.82, mullions=3, has_louver=False, has_eyebrow=True, eyebrow_proj=0.18)
        if side_i == 0 and len(code) == 2:
            _add_sign_text(p_sign, a, c, 0.50 * L, 0.09, 15.42, code, char_h=0.82, depth=0.10,
                           mat='sign_dark', vertical=False, backing_mat='tile_cream', backing_pad=0.14)


def _build_red_roof_hall(spec, p_wall, p_roof, p_detail, p_sign):
    """Build 1:1 stepped terracotta-roof lecture hall verified on 8K drone #16/#18/#19/#30 & 8K SV sv_03:
    - Convex curved NE bow front (protruding past flanking Type A NE facade) with 3-course granite plinth,
      2-tier curved translucent frosted glass-block curtain wall, 3+3 flanking square recessed niches,
      curved concrete spandrel & coping cornice, and centered 3D light-blue zone letter (F/E/D/C).
    - Sloped terracotta-red auditorium roof rising smoothly SW->NE (z=8.15->11.15 m) with 10 crisp
      transverse white concrete ribs inside stepped white perimeter parapets and recessed gutters.
    - Flat SW terracotta foyer roof + semicircular SW courtyard apse rotunda with iconic white circular
      ring medallion, 45-deg diamond skylight, 4 longitudinal + 2 cross white bands, curved 1F entrance
      glazing and 3 granite entrance steps.
    - Asymmetric lower terracotta-roof side foyer connector wing bridging to adjacent Type A flank.
    """
    zone, u_left, u_right, v_sw_foyer, v_ne_shoulder, bow_sagitta, apse_proj, link_side, u_link_outer = spec
    W = u_right - u_left
    uc = 0.5 * (u_left + u_right)
    v_trans = v_sw_foyer + 5.60
    v_ne_apex = v_ne_shoulder + bow_sagitta

    z_base = 0.16
    z_foyer_roof = 8.15
    z_foyer_para = 8.95
    z_ne_roof = 11.15
    z_ne_para = 12.05

    def z_slope_roof(v):
        if v <= v_trans:
            return z_foyer_roof
        f = (v - v_trans) / max(v_ne_apex - v_trans, 1e-6)
        return z_foyer_roof + f * (z_ne_roof - z_foyer_roof)

    def z_slope_para(v):
        if v <= v_trans:
            return z_foyer_para
        f = (v - v_trans) / max(v_ne_apex - v_trans, 1e-6)
        return z_foyer_para + f * (z_ne_para - z_foyer_para)

    def bow_v(u, extra=0.0):
        t = (u - uc) / (W * 0.5)
        return v_ne_shoulder + (bow_sagitta + extra) * max(0.0, 1.0 - t * t)

    def uv_box(part, u0, u1, v0, v1, z0, z1, mat):
        """Watertight CCW prism in corridor (u, v) frame; z1 can be scalar or callable z(v)."""
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        xy = [_uv_to_bxy(u, v) for u, v in uvs]
        top = [z1(v) for _, v in uvs] if callable(z1) else z1
        bot = [z0(v) for _, v in uvs] if callable(z0) else z0
        part.prism(xy, bot, top, mat)

    def bow_arc_pts(u0, u1, n_seg, v_offset=0.0, sag_scale=1.0):
        pts = []
        for i in range(n_seg + 1):
            u = u0 + (u1 - u0) * (i / n_seg)
            t = (u - uc) / (W * 0.5)
            v = v_ne_shoulder + v_offset + bow_sagitta * sag_scale * max(0.0, 1.0 - t * t)
            pts.append((u, v))
        return pts

    # Semicircular SW apse parameters
    r_apse = min(W * 0.315, apse_proj + 0.42)
    v_ac = v_sw_foyer - apse_proj + r_apse
    n_bow = 12
    n_apse = 14

    # 1. Ground plinth slabs: main body + semicircular apse + curved NE forecourt terrace border (#19!)
    uv_box(p_wall, u_left - 0.12, u_right + 0.12, v_sw_foyer - 0.12, v_trans + 0.15, -0.055, z_base, 'paving')
    # Curved NE sloped body plinth + stepped curved forecourt terrace (+1.05 m past bow front)
    bow_outer = bow_arc_pts(u_left, u_right, n_bow, v_offset=0.0, sag_scale=1.0)
    bow_terrace = bow_arc_pts(u_left - 0.18, u_right + 0.18, n_bow, v_offset=1.05, sag_scale=1.08)
    aud_uv = [(u_left, v_trans), (u_right, v_trans)] + list(reversed(bow_outer))
    p_wall.prism([_uv_to_bxy(u, v) for u, v in aud_uv], -0.055, z_base, 'paving')
    terrace_uv = [(u_left - 0.18, v_ne_shoulder - 0.40), (u_right + 0.18, v_ne_shoulder - 0.40)] + list(reversed(bow_terrace))
    p_wall.prism([_uv_to_bxy(u, v) for u, v in terrace_uv], -0.055, 0.34, 'granite_step')
    # Apse circular plinth (strictly convex D-shape: back edge strictly NE of v_ac!)
    v_ap_back = max(v_sw_foyer + 0.35, v_ac + 0.35)
    apse_full_uv = [
        (uc + (r_apse + 0.12) * math.cos(math.pi + math.pi * i / n_apse),
         v_ac + (r_apse + 0.12) * math.sin(math.pi + math.pi * i / n_apse))
        for i in range(n_apse + 1)
    ] + [(uc + r_apse + 0.12, v_ap_back), (uc - r_apse - 0.12, v_ap_back)]
    p_wall.prism([_uv_to_bxy(u, v) for u, v in apse_full_uv], -0.055, z_base, 'paving')

    # 2. Main structural shell (100% planar-capped watertight solids!):
    # 2A. SW flat foyer volume (u_left..u_right, v_sw_foyer..v_trans, z = 0.16..8.15 m)
    uv_box(p_wall, u_left, u_right, v_sw_foyer, v_trans + 0.05, z_base, z_foyer_roof, 'tile_cream')
    # 2B. NE sloped curved-bow auditorium volume (exact inclined plane top cap!)
    aud_top = [z_slope_roof(v) for _, v in aud_uv]
    p_wall.prism([_uv_to_bxy(u, v) for u, v in aud_uv], z_base, aud_top, 'tile_cream')
    # 2C. SW semicircular apse rotunda volume (z = 0.16..8.15 m)
    apse_body_uv = [
        (uc + r_apse * math.cos(math.pi + math.pi * i / n_apse),
         v_ac + r_apse * math.sin(math.pi + math.pi * i / n_apse))
        for i in range(n_apse + 1)
    ] + [(uc + r_apse, v_ap_back), (uc - r_apse, v_ap_back)]
    p_wall.prism([_uv_to_bxy(u, v) for u, v in apse_body_uv], z_base, z_foyer_roof, 'tile_cream')

    # 3. Continuous stepped white perimeter parapet walls + crisp stone coping (#19 & #30!):
    tp = 0.48
    # 3A. Left & right straight foyer parapets (flat) + sloped auditorium parapets (inclined)
    for u0_p, u1_p in ((u_left, u_left + tp), (u_right - tp, u_right)):
        uv_box(p_wall, u0_p, u1_p, v_sw_foyer, v_trans + 0.04, z_foyer_roof - 0.08, z_foyer_para, 'tile_cream')
        uv_box(p_wall, u0_p - 0.04, u1_p + 0.04, v_sw_foyer - 0.04, v_trans + 0.04, z_foyer_para, z_foyer_para + 0.13, 'granite_step')
        uv_box(p_wall, u0_p, u1_p, v_trans, v_ne_shoulder + 0.05,
               lambda v: z_slope_roof(v) - 0.08, z_slope_para, 'tile_cream')
        uv_box(p_wall, u0_p - 0.04, u1_p + 0.04, v_trans, v_ne_shoulder + 0.05,
               z_slope_para, lambda v: z_slope_para(v) + 0.13, 'granite_step')
    # 3B. SW left & right shoulder parapets flanking the semicircular apse
    u_ap_l = uc - r_apse + 0.05
    u_ap_r = uc + r_apse - 0.05
    for u0_s, u1_s in ((u_left, u_ap_l), (u_ap_r, u_right)):
        if u1_s - u0_s > 0.20:
            uv_box(p_wall, u0_s, u1_s, v_sw_foyer, v_sw_foyer + tp, z_foyer_roof - 0.08, z_foyer_para, 'tile_cream')
            uv_box(p_wall, u0_s - 0.03, u1_s + 0.03, v_sw_foyer - 0.04, v_sw_foyer + tp + 0.04,
                   z_foyer_para, z_foyer_para + 0.13, 'granite_step')
    # 3C. Semicircular SW apse curved parapet & coping (closed ring segments!)
    for i in range(n_apse):
        a0 = math.pi + math.pi * i / n_apse
        a1 = math.pi + math.pi * (i + 1) / n_apse
        for r_in, r_out, zb, zt, mat in (
            (r_apse - tp, r_apse, z_foyer_roof - 0.08, z_foyer_para, 'tile_cream'),
            (r_apse - tp - 0.04, r_apse + 0.04, z_foyer_para, z_foyer_para + 0.13, 'granite_step'),
        ):
            seg_uv = [
                (uc + r_out * math.cos(a0), v_ac + r_out * math.sin(a0)),
                (uc + r_out * math.cos(a1), v_ac + r_out * math.sin(a1)),
                (uc + r_in * math.cos(a1),  v_ac + r_in * math.sin(a1)),
                (uc + r_in * math.cos(a0),  v_ac + r_in * math.sin(a0)),
            ]
            p_wall.prism([_uv_to_bxy(u, v) for u, v in seg_uv], zb, zt, mat)
    # 3D. Curved NE bow front parapet & overhanging coping cornice (LEVEL top crest at z_ne_para matching sv_03 & #30!)
    bow_in = bow_arc_pts(u_left, u_right, n_bow, v_offset=-0.54, sag_scale=0.96)
    bow_cop_out = bow_arc_pts(u_left - 0.06, u_right + 0.06, n_bow, v_offset=0.22, sag_scale=1.0)
    bow_cop_in = bow_arc_pts(u_left - 0.06, u_right + 0.06, n_bow, v_offset=-0.58, sag_scale=0.96)
    for i in range(n_bow):
        seg = [bow_in[i], bow_in[i + 1], bow_outer[i + 1], bow_outer[i]]
        p_wall.prism([_uv_to_bxy(u, v) for u, v in seg],
                     [z_slope_roof(v) - 0.08 for _, v in seg],
                     z_ne_para, 'tile_cream')
        cseg = [bow_cop_in[i], bow_cop_in[i + 1], bow_cop_out[i + 1], bow_cop_out[i]]
        p_wall.prism([_uv_to_bxy(u, v) for u, v in cseg],
                     z_ne_para, z_ne_para + 0.16, 'granite_step')

    # 4. Iconic Terracotta-Red Roof Surfaces (inset from parapets to show crisp recessed gutters!)
    # 4A. Sloped auditorium terracotta roof slab
    gutter = 0.62
    bow_tile = bow_arc_pts(u_left + gutter, u_right - gutter, n_bow, v_offset=-0.62, sag_scale=0.94)
    tile_aud_uv = [(u_left + gutter, v_trans), (u_right - gutter, v_trans)] + list(reversed(bow_tile))
    p_roof.prism([_uv_to_bxy(u, v) for u, v in tile_aud_uv],
                 [z_slope_roof(v) - 0.02 for _, v in tile_aud_uv],
                 [z_slope_roof(v) + 0.18 for _, v in tile_aud_uv], 'terracotta_roof')
    # 4B. Flat SW foyer + semicircular apse terracotta roof slab
    uv_box(p_roof, u_left + gutter, u_right - gutter, v_sw_foyer + gutter, v_trans + 0.04,
           z_foyer_roof - 0.02, z_foyer_roof + 0.18, 'terracotta_roof')
    r_ap_tile = r_apse - tp - 0.06
    v_ap_tile_back = max(v_sw_foyer + gutter + 0.15, v_ac + 0.35)
    ap_tile_uv = [
        (uc + r_ap_tile * math.cos(math.pi + math.pi * i / n_apse),
         v_ac + r_ap_tile * math.sin(math.pi + math.pi * i / n_apse))
        for i in range(n_apse + 1)
    ] + [(uc + r_ap_tile, v_ap_tile_back), (uc - r_ap_tile, v_ap_tile_back)]
    p_roof.prism([_uv_to_bxy(u, v) for u, v in ap_tile_uv], z_foyer_roof - 0.02, z_foyer_roof + 0.18, 'terracotta_roof')

    # 5. Iconic Geometric White Roof Pattern (verified on 8K nadir #19 & oblique #30!):
    # 5A. 10 crisp transverse white concrete structural ribs across the sloped terracotta auditorium roof!
    n_ribs = 10
    v_rib0 = v_trans + 0.25
    v_rib1 = v_ne_shoulder - 0.45
    rib_half = 0.155
    for ri in range(n_ribs):
        vr = v_rib0 + (v_rib1 - v_rib0) * (ri / (n_ribs - 1))
        uv_box(p_detail, u_left + gutter - 0.02, u_right - gutter + 0.02,
               vr - rib_half, vr + rib_half,
               lambda v: z_slope_roof(v) + 0.14, lambda v: z_slope_roof(v) + 0.30, 'tile_cream')

    # 5B. Iconic white circular medallion ring centered on the SW semicircular apse!
    r_ring_out = max(1.6, r_apse - 0.72)
    r_ring_in = max(1.25, r_ring_out - 0.34)
    n_ring = 24
    for i in range(n_ring):
        a0 = 2.0 * math.pi * i / n_ring
        a1 = 2.0 * math.pi * (i + 1) / n_ring
        rseg = [
            (uc + r_ring_out * math.cos(a0), v_ac + r_ring_out * math.sin(a0)),
            (uc + r_ring_out * math.cos(a1), v_ac + r_ring_out * math.sin(a1)),
            (uc + r_ring_in * math.cos(a1),  v_ac + r_ring_in * math.sin(a1)),
            (uc + r_ring_in * math.cos(a0),  v_ac + r_ring_in * math.sin(a0)),
        ]
        p_detail.prism([_uv_to_bxy(u, v) for u, v in rseg], z_foyer_roof + 0.15, z_foyer_roof + 0.28, 'tile_cream')

    # 5C. Centered 45-degree rotated HOLLOW white diamond skylight curb + recessed dark skylight pane (#19!)
    d_out = min(1.32, r_ring_in * 0.48)
    d_in = d_out * 0.54
    diam_out = [(uc, v_ac - d_out), (uc + d_out, v_ac), (uc, v_ac + d_out), (uc - d_out, v_ac)]
    diam_in = [(uc, v_ac - d_in), (uc + d_in, v_ac), (uc, v_ac + d_in), (uc - d_in, v_ac)]
    # 4 crisp curb walls around recessed glazed core so shadow depth reads sharply in clay & PBR!
    for di in range(4):
        dj = (di + 1) % 4
        c_uv = [diam_out[di], diam_out[dj], diam_in[dj], diam_in[di]]
        p_detail.prism([_uv_to_bxy(u, v) for u, v in c_uv], z_foyer_roof + 0.15, z_foyer_roof + 0.46, 'tile_cream')
    p_detail.prism([_uv_to_bxy(u, v) for u, v in diam_in], z_foyer_roof + 0.15, z_foyer_roof + 0.30, 'core')
    p_detail.prism([_uv_to_bxy(u, v) for u, v in diam_in], z_foyer_roof + 0.30, z_foyer_roof + 0.34, 'glazing')

    # 5D. 4 longitudinal white divider bands + 2 short cross tie-bands on SW flat terracotta roof!
    bw_h = 0.145
    inner_off = min(r_ring_out * 0.52, W * 0.16)
    outer_off = max(r_ring_out + 0.65, W * 0.34)
    for du in (-inner_off, inner_off):
        v_start = v_ac + math.sqrt(max(0.1, r_ring_out * r_ring_out - du * du)) - 0.15
        uv_box(p_detail, uc + du - bw_h, uc + du + bw_h, v_start, v_trans + 0.10,
               z_foyer_roof + 0.15, z_foyer_roof + 0.27, 'tile_cream')
    if outer_off < W * 0.5 - gutter - 0.35:
        for du in (-outer_off, outer_off):
            uv_box(p_detail, uc + du - bw_h, uc + du + bw_h, v_sw_foyer + gutter, v_trans + 0.10,
                   z_foyer_roof + 0.15, z_foyer_roof + 0.27, 'tile_cream')
    # Short horizontal cross-tie bands linking circle sides to apse shoulder corners
    for sgn in (-1, 1):
        u_a = uc + sgn * (r_ring_out - 0.10)
        u_b = uc + sgn * (r_apse - tp * 0.5)
        u0_c, u1_c = min(u_a, u_b), max(u_a, u_b)
        if u1_c - u0_c > 0.15:
            uv_box(p_detail, u0_c, u1_c, v_ac - bw_h, v_ac + bw_h,
                   z_foyer_roof + 0.15, z_foyer_roof + 0.27, 'tile_cream')

    # 6. Iconic Curved NE Bow Front Facade (exact match to 8K SV sv_03 & drone #30!):
    # Proud curved spandrel/attic fascia (+0.20 m) frames deeply recessed 2-tier glass-block curtain wall!
    for i in range(n_bow):
        ua, va = bow_outer[i]
        ub, vb = bow_outer[i + 1]
        a_pt, b_pt = _uv_to_bxy(ub, vb), _uv_to_bxy(ua, va)  # CCW outward normal points NE (+v)!
        _, _, L_seg = _edge_frame(a_pt, b_pt)
        _edge_box(p_detail, a_pt, b_pt, 0.0, L_seg, -0.02, 0.14, z_base, 1.44, 'joint')
        for ci in range(3):
            za = z_base + ci * 0.42
            _edge_box(p_detail, a_pt, b_pt, 0.03, L_seg - 0.03, 0.12, 0.23, za, za + 0.36, 'granite_rough')
        # Proud curved granite base sill, intermediate spandrel band & top attic fascia (pops in clay & PBR!)
        _edge_box(p_detail, a_pt, b_pt, -0.01, L_seg + 0.01, -0.02, 0.25, 1.44, 1.68, 'granite_step')
        _edge_box(p_detail, a_pt, b_pt, -0.01, L_seg + 0.01, -0.02, 0.22, 5.18, 6.24, 'tile_cream')
        _edge_box(p_detail, a_pt, b_pt, -0.01, L_seg + 0.01, 0.14, 0.28, 6.16, 6.30, 'granite_step')
        _edge_box(p_detail, a_pt, b_pt, -0.01, L_seg + 0.01, -0.02, 0.22, 9.76, z_ne_para, 'tile_cream')
        _edge_box(p_detail, a_pt, b_pt, -0.01, L_seg + 0.01, 0.14, 0.28, 9.76, 9.92, 'granite_step')
        # Horizontal ashlar reveal on proud top attic fascia
        _edge_box(p_detail, a_pt, b_pt, 0.0, L_seg, 0.20, 0.25, 10.75, 10.81, 'joint')

        if 1 <= i <= n_bow - 2:
            # Central 2-tier deeply recessed curved frosted glass-block curtain wall (lower 1.68..5.18, upper 6.30..9.76)!
            for z_lo, z_hi in ((1.68, 5.18), (6.30, 9.76)):
                _edge_box(p_detail, a_pt, b_pt, 0.02, L_seg - 0.02, -0.02, 0.06, z_lo, z_hi, 'glass_block')
                # Crisp proud vertical mullions & 4 horizontal glass-block course bars casting sharp shadows!
                _edge_box(p_detail, a_pt, b_pt, 0.0, 0.075, 0.03, 0.14, z_lo, z_hi, 'tile_grey')
                _edge_box(p_detail, a_pt, b_pt, L_seg - 0.075, L_seg, 0.03, 0.14, z_lo, z_hi, 'tile_grey')
                _edge_box(p_detail, a_pt, b_pt, 0.5 * L_seg - 0.032, 0.5 * L_seg + 0.032, 0.03, 0.12, z_lo, z_hi, 'tile_grey')
                for hi in range(1, 5):
                    zh = z_lo + (z_hi - z_lo) * (hi / 5.0)
                    _edge_box(p_detail, a_pt, b_pt, 0.02, L_seg - 0.02, 0.03, 0.12, zh - 0.035, zh + 0.035, 'tile_grey')
        else:
            # Flanking left & right end columns: proud cheek walls framing 3 stacked deep square recessed niches per tier!
            pad_u = L_seg * 0.22
            for z_lo, z_hi in ((1.68, 5.18), (6.30, 9.76)):
                # Proud outer/inner cheek pilasters
                _edge_box(p_detail, a_pt, b_pt, 0.0, pad_u, -0.02, 0.22, z_lo, z_hi, 'tile_cream')
                _edge_box(p_detail, a_pt, b_pt, L_seg - pad_u, L_seg, -0.02, 0.22, z_lo, z_hi, 'tile_cream')
                span_z = (z_hi - z_lo) / 3.0
                for ki in range(3):
                    za = z_lo + ki * span_z + 0.15
                    zb = z_lo + (ki + 1) * span_z - 0.15
                    _edge_box(p_detail, a_pt, b_pt, pad_u, L_seg - pad_u, -0.02, 0.05, za, zb, 'core')
                    _edge_box(p_detail, a_pt, b_pt, pad_u, L_seg - pad_u, 0.04, 0.22, zb, z_lo + (ki + 1) * span_z, 'tile_cream')
                    _edge_box(p_detail, a_pt, b_pt, pad_u, L_seg - pad_u, 0.04, 0.22, z_lo + ki * span_z, za, 'tile_cream')
                    _edge_box(p_detail, a_pt, b_pt, pad_u - 0.03, pad_u + 0.05, 0.03, 0.14, za, zb, 'teal_frame')
                    _edge_box(p_detail, a_pt, b_pt, L_seg - pad_u - 0.05, L_seg - pad_u + 0.03, 0.03, 0.14, za, zb, 'teal_frame')

    # 6B. Bold 3D Cerulean-Blue Zone Letter (F / E / D / C) centered on proud curved NE bow attic fascia (sv_03 & #30!)
    mid_i = n_bow // 2
    p_l = _uv_to_bxy(*bow_outer[mid_i + 1])
    p_r = _uv_to_bxy(*bow_outer[mid_i - 1])
    _, _, L_mid = _edge_frame(p_l, p_r)
    _add_sign_text(p_sign, p_l, p_r, 0.5 * L_mid, 0.22, 10.95, zone, char_h=1.55, depth=0.22,
                   mat='sign_blue', vertical=False)

    # 7. SW Semicircular Apse Courtyard Entrance (curved granite steps + glazed rotunda doors + 2F clerestory!)
    for si in range(3):
        r_st = r_apse + 1.10 - si * 0.34
        z_st = 0.08 + (si + 1) * 0.15
        for i in range(2, n_apse - 2):
            a0 = math.pi + math.pi * i / n_apse
            a1 = math.pi + math.pi * (i + 1) / n_apse
            st_uv = [
                (uc + r_st * math.cos(a0), v_ac + r_st * math.sin(a0)),
                (uc + r_st * math.cos(a1), v_ac + r_st * math.sin(a1)),
                (uc + (r_st - 0.38) * math.cos(a1), v_ac + (r_st - 0.38) * math.sin(a1)),
                (uc + (r_st - 0.38) * math.cos(a0), v_ac + (r_st - 0.38) * math.sin(a0)),
            ]
            p_wall.prism([_uv_to_bxy(u, v) for u, v in st_uv], -0.05, z_st, 'granite_step')
    for i in range(2, n_apse - 2):
        a0 = math.pi + math.pi * i / n_apse
        a1 = math.pi + math.pi * (i + 1) / n_apse
        pa = _uv_to_bxy(uc + r_apse * math.cos(a0), v_ac + r_apse * math.sin(a0))
        pb = _uv_to_bxy(uc + r_apse * math.cos(a1), v_ac + r_apse * math.sin(a1))
        _, _, L_ap = _edge_frame(pa, pb)
        # 1F entrance glazing & teal transom + 2F clerestory ribbon
        _edge_box(p_detail, pa, pb, 0.04, L_ap - 0.04, -0.04, 0.08, 0.56, 3.65, 'glazing')
        _edge_box(p_detail, pa, pb, 0.0, L_ap, 0.04, 0.14, 3.55, 3.72, 'teal_frame')
        _edge_box(p_detail, pa, pb, 0.0, 0.07, 0.04, 0.14, 0.56, 3.65, 'teal_frame')
        _edge_box(p_detail, pa, pb, 0.04, L_ap - 0.04, -0.04, 0.08, 5.20, 6.75, 'glazing')
        _edge_box(p_detail, pa, pb, 0.0, L_ap, 0.04, 0.16, 6.70, 6.84, 'tile_grey')

    # 8. Side Flank Clerestory Windows & Ashlar Stringcourses (NW & SE straight walls, drone #30!)
    for side_a, side_b in (
        (_uv_to_bxy(u_left, v_ne_shoulder), _uv_to_bxy(u_left, v_sw_foyer)),     # NW flank outward normal = -u
        (_uv_to_bxy(u_right, v_sw_foyer), _uv_to_bxy(u_right, v_ne_shoulder)),   # SE flank outward normal = +u
    ):
        _, _, L_fl = _edge_frame(side_a, side_b)
        _edge_box(p_wall, side_a, side_b, 0.2, L_fl - 0.2, -0.02, 0.12, 4.10, 4.42, 'tile_grey')
        for k in range(4):
            u0_w = 1.4 + k * ((L_fl - 2.8) / 4.0)
            u1_w = u0_w + ((L_fl - 2.8) / 4.0) - 0.55
            _edge_box(p_detail, side_a, side_b, u0_w, u1_w, -0.04, 0.07, 4.85, 6.45, 'glazing')
            _edge_box(p_detail, side_a, side_b, u0_w - 0.06, u1_w + 0.06, 0.04, 0.18, 6.42, 6.56, 'tile_grey')
            _edge_box(p_detail, side_a, side_b, u0_w, u1_w, 0.03, 0.11, 4.85, 4.94, 'teal_frame')

    # 9. Asymmetric Lower Terracotta-Roof Side Connector Wing (Foyer Link to flanking Type A, #19!)
    if link_side == 'NW':
        ul0, ul1 = u_link_outer, u_left + 0.15
    else:
        ul0, ul1 = u_right - 0.15, u_link_outer
    if ul1 - ul0 > 0.55:
        v_lk0, v_lk1 = v_sw_foyer + 0.55, v_trans + 0.45
        z_lk_roof, z_lk_para = 5.45, 6.08
        uv_box(p_wall, ul0, ul1, v_lk0, v_lk1, -0.055, z_base, 'paving')
        uv_box(p_wall, ul0, ul1, v_lk0, v_lk1, z_base, z_lk_roof, 'tile_cream')
        uv_box(p_roof, ul0 + 0.24, ul1 - 0.24, v_lk0 + 0.24, v_lk1 - 0.24,
               z_lk_roof - 0.02, z_lk_roof + 0.16, 'terracotta_roof')
        # White perimeter parapet along SW & NE edges of side connector
        uv_box(p_wall, ul0, ul1, v_lk0, v_lk0 + 0.26, z_lk_roof - 0.04, z_lk_para, 'tile_cream')
        uv_box(p_wall, ul0, ul1, v_lk1 - 0.26, v_lk1, z_lk_roof - 0.04, z_lk_para, 'tile_cream')
        # White roof skylight / access hatch + 4-step white roof stair stepping up toward hall parapet (#19!)
        u_mid_lk = 0.5 * (ul0 + ul1)
        if ul1 - ul0 > 1.25:
            uv_box(p_detail, u_mid_lk - 0.44, u_mid_lk + 0.44, v_lk1 - 1.65, v_lk1 - 0.55,
                   z_lk_roof + 0.14, z_lk_roof + 0.58, 'tile_cream')
            uv_box(p_detail, u_mid_lk - 0.30, u_mid_lk + 0.30, v_lk1 - 1.51, v_lk1 - 0.69,
                   z_lk_roof + 0.54, z_lk_roof + 0.60, 'glazing')
            # 4-step white concrete roof service steps beside hall flank wall (#19!)
            for sti in range(4):
                v_s0 = v_lk0 + 0.90 + sti * 0.45
                u_s0 = (u_left - 0.72) if link_side == 'NW' else (u_right + 0.06)
                u_s1 = (u_left - 0.06) if link_side == 'NW' else (u_right + 0.72)
                uv_box(p_detail, max(ul0 + 0.15, u_s0), min(ul1 - 0.15, u_s1),
                       v_s0, v_s0 + 0.42, z_lk_roof + 0.14, z_lk_roof + 0.40 + sti * 0.24, 'tile_cream')
        # 1F courtyard link entrance glazing
        la, lb = _uv_to_bxy(ul0 + 0.15, v_lk0), _uv_to_bxy(ul1 - 0.15, v_lk0)
        _, _, L_lk = _edge_frame(la, lb)
        if L_lk > 0.6:
            _edge_box(p_detail, la, lb, 0.15, L_lk - 0.15, -0.04, 0.08, 0.30, 3.40, 'glazing')
            _edge_box(p_detail, la, lb, 0.10, L_lk - 0.10, 0.04, 0.16, 3.35, 3.52, 'teal_frame')


def _set_status(ob, status):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def build(palette):
    """Build all 30 HQU C-G Teaching Buildings V4 + pixel-calibrated D-west & 4 stepped red-roof halls."""
    blds = load_cg_buildings()
    m = Model('HQU_TeachingCG_V4', (0.0, 0.0, 0.0), 0.0, palette)

    p_osm = m.part('CG4_OSM_Footprints')
    p_a_struct = m.part('CG4_TypeA_Main_Structure')
    p_a_win = m.part('CG4_TypeA_Main_Windows')
    p_a_roof = m.part('CG4_TypeA_Main_Roofs')
    p_b_struct = m.part('CG4_TypeB_Sawtooth_Structure')
    p_b_win = m.part('CG4_TypeB_Sawtooth_Windows')
    p_b_balc = m.part('CG4_TypeB_Sawtooth_Balconies')
    p_c_bars = m.part('CG4_TypeC_SpineHead_Bars')
    p_c_win = m.part('CG4_TypeC_SpineHead_Windows')
    p_d_bars = m.part('CG4_TypeD_SpineLink_Bars')
    p_d_win = m.part('CG4_TypeD_SpineLink_Windows')
    p_e_wings = m.part('CG4_TypeE_Gallery_Wings')
    p_e_win = m.part('CG4_TypeE_Gallery_Windows')
    p_sign = m.part('CG4_Building_Signage')
    p_added = m.part('CG4_Surveyed_Additions_Footprints')
    p_hall_walls = m.part('CG4_RedRoof_Halls_Structure')
    p_hall_roofs = m.part('CG4_RedRoof_Halls_Roofs')
    p_hall_details = m.part('CG4_RedRoof_Halls_Details')

    for b in blds:
        btype, _, _ = BUILDING_META[b['id']]
        exact_pts = _ccw_blender_pts(b['outer'])
        # Exact OSM footprint plinth slab (preserves 100% of campus.json vertices to <0.001 m!)
        p_osm.prism(exact_pts, -0.055, 0.16, 'paving')
        quad = _rotate_quad_for_type(_simplify_to_quad(exact_pts), btype)

        if btype == 'A':
            _build_type_a(b, quad, p_a_struct, p_a_win, p_a_roof, p_sign)
        elif btype == 'B':
            _build_type_b(b, quad, p_b_struct, p_b_win, p_b_balc, p_sign)
        elif btype == 'C':
            _build_type_c(b, quad, p_c_bars, p_c_win, p_sign)
        elif btype == 'D':
            _build_type_d(b, quad, p_d_bars, p_d_win, p_sign)
        elif btype == 'E':
            _build_type_e(b, quad, p_e_wings, p_e_win, p_sign)

    # Add pixel-calibrated D-west Type A building (Esri z19 + 8K nadir #18/#19, zero corridor/D4 clash)
    added = added_type_a_footprint(blds)
    p_added.prism(_ccw_blender_pts(added['outer']), -0.055, 0.16, 'paving')
    added_quad = _rotate_quad_for_type(_simplify_to_quad(_ccw_blender_pts(added['outer'])), 'A')
    _build_type_a(added, added_quad, p_a_struct, p_a_win, p_a_roof, p_sign)

    # Build all 4 pixel-calibrated stepped curved-bow terracotta-roof lecture halls (F, E, D, C)
    for spec in HALL_SPECS:
        _build_red_roof_hall(spec, p_hall_walls, p_hall_roofs, p_hall_details, p_sign)

    # Apply crisp architectural edge bevel ONLY to primary massing/structure meshes; keep fine windows/louvers/signs crisp!
    _set_status(p_osm.finish(bevel=0.0), 'Exact OSM footprints for all 30 C-G teaching_ag buildings (<0.001 m)')
    added_footprint_ob = _set_status(p_added.finish(bevel=0.0), 'Pixel-calibrated D-west Type A footprint (Esri z19 + #18/#19, RMS=0.515 m)')
    _set_status(p_a_struct.finish(bevel=0.015), '8 Type A NE main buildings: 8K drone #16/#18/#19/#30 + Esri z19')
    _set_status(p_a_win.finish(bevel=0.0), '8 Type A recessed teal aluminum windows, AC louvers, sunshades & roof rails')
    _set_status(p_a_roof.finish(bevel=0.015), '8 Type A rooftop skylights, parapets & NE penthouses')
    _set_status(p_b_struct.finish(bevel=0.014), '8 Type B SW sawtooth wings: 8K SV ref_08 + 5K drone + Esri z19')
    _set_status(p_b_win.finish(bevel=0.0), '8 Type B recessed teal windows & 3x3 SW louver grids (8K SV ref_08)')
    _set_status(p_b_balc.finish(bevel=0.012), '8 Type B NW planter troughs, SE terracotta open balconies & roof vents')
    _set_status(p_c_bars.finish(bevel=0.014), '4 Type C SW courtyard-head bars (5K drone + Esri z19)')
    _set_status(p_c_win.finish(bevel=0.0), '4 Type C recessed classroom ribbon windows & sunshades')
    _set_status(p_d_bars.finish(bevel=0.014), '4 Type D NE spine linking bars with 1F Minnan red-brick arcades (OSM plan)')
    _set_status(p_d_win.finish(bevel=0.0), '4 Type D recessed classroom windows & sunshades')
    _set_status(p_e_wings.finish(bevel=0.012), '7 Type E spine-flanking slim gallery wings (official spine photo + OSM plan)')
    _set_status(p_e_win.finish(bevel=0.0), '7 Type E recessed windows & stainless gallery railings')
    _set_status(p_sign.finish(bevel=0.0), '3D extruded C1-G4 plaques, zone letters & 4 hall blue curved bow signs')
    hall_wall_ob = _set_status(p_hall_walls.finish(bevel=0.012), '4 curved-bow & semicircular-apse stepped lecture hall shells + side links (#18/#19/#30/sv_03)')
    hall_roof_ob = _set_status(p_hall_roofs.finish(bevel=0.0), '4 sloped + flat terracotta lecture hall roofs & side link roofs (#18/#19/#30)')
    _set_status(p_hall_details.finish(bevel=0.0), '10 transverse white ribs, circular roof medallions, curved glass-block walls & courtyard entries')
    hall_wall_ob['surveyed_hall_count'] = len(HALL_SPECS)
    hall_roof_ob['surveyed_hall_count'] = len(HALL_SPECS)
    added_footprint_ob['surveyed_type_a_code'] = ADDED_TYPE_A_CODE
    return m.col
