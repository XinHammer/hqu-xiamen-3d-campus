"""Huaqiao University Xiamen Campus — Wang Yuanxing International Conference Center (王源兴国际会议中心, #33 / OSM way_991683475)
V4 1:1 parametric watertight architectural solids.

Local architectural frame (ORIGIN = (-306.94, +23.58, 0.0) in Blender XY, YAW = +12.569 deg CCW):
  +X : ESE along the straight South facade (V2 -> V1)
  +Y : NNE along the straight East facade (V0 -> V7)
  -X : WNW towards the sweeping curved West main entrance & Bailu Lake (会通北路)
  +Z : Up from finished road/plaza datum (0.00 m)

Exact plan geometry reconciled from OSM way_991683475, Esri z19 (0.2715 m/px), AMap z18, and 10 full 8K
Baidu Street View panoramas (2017-04-05) covering 360 degrees around the building:
  - Quarter-circle fan wedge centered near the virtual SE apex (CX_ARC = +35.0, CY_ARC = -34.5), R_ROOF = 70.50 m
  - Main curved roof parapet top Z = 12.60 m; roof deck Z = 11.40 m
  - Terracotta elliptical main auditorium drum (603 seats) rising to Z = 16.50 m (matches campus.json 16.5m)
  - Sweeping curved glass-and-steel louvered skylight gallery from NNW open-air portal to SE circular rotunda
  - West curved 4-column portico + 15-step grand staircase + 3 radial granite fin piers + ochre curved inner drum
  - Maroon granite sloped monument stele with 8K-traced true calligraphy「王源興國際會議中心」(R-to-L) + English subtitle
  - Sculptural crimson-red (NE corner) & cobalt-blue (SW south facade) cantilevered exterior switchback staircases
  - Full Fujian sesame-grey rusticated plinth & alternating rough/smooth banded granite cladding + dark-green mullions
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, V

ORIGIN = (-306.94, 23.58, 0.0)
YAW = math.radians(12.569)

# Quarter-circle geometric anchor in local (X, Y)
CX_ARC = 35.0
CY_ARC = -34.5
R_ROOF = 70.50

# Straight facade planes in local (X, Y)
X_EAST = 35.50
Y_SOUTH = -34.90
X_SW = CX_ARC - R_ROOF          # -35.50
Y_NE = CY_ARC + R_ROOF          # +36.00
CHAMFER_X = 23.20               # SE chamfer start on South wall
CHAMFER_Y = -22.60              # SE chamfer end on East wall

# Vertical architectural datum (metres)
ROAD_Z = 0.00
SIDEWALK_Z = 0.14
DECK_Z = 2.25                   # Main West portico landing (15 steps x 0.15m)
FL1_TOP = 5.85                  # Floor 1 slab / Floor 2 sill datum
ROOF_DECK_Z = 11.40             # Main flat roof slab top
FASCIA_BOT_Z = 10.65            # Underside of curved fascia & slatted soffit
PARAPET_Z = 12.60               # Main perimeter parapet top
DRUM_EAVE_Z = 15.55             # Elliptical auditorium drum perimeter rim
DRUM_CROWN_Z = 16.50            # Elliptical auditorium dome crown

# Angular zones along the 90 deg NW circular arc (degrees CCW from +X: 90 = NE V7, 180 = SW V2)
ANG_NE = 90.0
ANG_ATRIUM_E = 102.5            # East wall edge of NNW open-air skylit atrium portal
ANG_ATRIUM_W = 116.5            # West (ochre drum) edge of NNW open-air atrium portal
ANG_OCHRE_END = 136.0           # Transition from ochre inner drum to 3 radial stone fin piers
ANG_FIN_END = 152.5             # Transition from 3 radial fin piers to north podium wing box
ANG_PODIUM_END = 158.0          # North edge of grand 15-step curved entrance staircase
ANG_STAIR_END = 174.5           # South edge of grand curved staircase -> SW solid corner prow
ANG_SW = 180.0

SURVEY_OSM = 'OSM way_991683475 + Esri z19 (0.27m/px) quarter-circle plan; elevations from 8K Baidu SV'
SURVEY_SV = 'Baidu 8K SV (2017-04-05) 360-deg perimeter rectification; no CAD construction drawings'
SURVEY_ROOF = 'DJI B2 #80/81/161/169/170 + Esri z19 plan; heights and concealed junctions estimated'
SURVEY_SIGN = 'Baidu 8K SV (sid=09001900011704051019010328F) perspective-unwarped true calligraphy vector solid'
SURVEY_SITE = 'Tight perimeter granite sidewalk & red-brick trim strictly clear of campus.json roads (duplicate road ribbons removed)'


def _tag(ob, status=SURVEY_SV):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def arc_pt(r, deg):
    rad = math.radians(deg)
    return CX_ARC + r * math.cos(rad), CY_ARC + r * math.sin(rad)


def arc_dir(deg):
    """Outward unit radial vector (ux, uy) and CCW tangent (tx, ty) at angle deg."""
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return (c, s), (-s, c)


def _add_curved_band(part, r_in, r_out, a0, a1, z0, z1, segs, mat):
    """Build a watertight concentric circular arc solid sector between r_in..r_out, a0..a1 deg, z0..z1."""
    angs = [a0 + (a1 - a0) * i / segs for i in range(segs + 1)]
    outer = [arc_pt(r_out, a) for a in angs]
    inner = [arc_pt(r_in, a) for a in reversed(angs)]
    ring_xy = outer + inner
    part.prism(ring_xy, z0, z1, mat)


def _add_banded_wall_seg(part, p0, p1, thick, z0, z1, outward_sign=1.0, seed=0, include_plinth=True):
    """Build a Fujian banded-granite straight wall segment from p0 to p1 with:
      - 4-course rough quarry-faced split granite plinth (z0..z0+2.20m)
      - Smooth honed ashlar stone bands alternating with protruding rough quarry-faced horizontal stringcourses!
    Wall thickness extends INWARD from the outer face line p0->p1 by `thick`."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 0.05:
        return
    tx, ty = dx / L, dy / L
    # Outward normal: if walking CCW around exterior, right-hand normal (+ty, -tx) points outward!
    nx, ny = ty * outward_sign, -tx * outward_sign
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    ang = math.atan2(dy, dx)

    # Structural core slab slightly inset from outer face
    core_cx = cx - nx * (thick * 0.5 + 0.025)
    core_cy = cy - ny * (thick * 0.5 + 0.025)
    part.box((core_cx, core_cy, 0.5 * (z0 + z1)), (L, thick - 0.04, z1 - z0), 'granite1', a=ang)

    # Subtle vertical ashlar joint rhythm along outer cladding
    n_cols = max(1, int(round(L / 1.05)))
    col_w = L / n_cols

    # 1. Quarry-faced rusticated plinth courses (4 courses of 0.54m = 2.16m)
    z_cur = z0
    if include_plinth and z1 > z0 + 0.5:
        for r in range(4):
            zb0 = z0 + r * 0.54
            zb1 = min(z1, zb0 + 0.525)
            if zb1 <= zb0 + 0.05:
                break
            # Smooth recessed band at course 1 (matching ref_03/ref_05 where row 2 is smooth honed between rough rows!)
            is_rough = (r != 1)
            proj = 0.052 if is_rough else 0.016
            mat = 'granite_rough' if is_rough else 'granite0'
            for ic in range(n_cols):
                s0 = -0.5 * L + (ic + 0.5) * col_w
                w_blk = col_w - (0.018 if is_rough else 0.010)
                bx = cx + tx * s0 - nx * (0.025 - proj * 0.5)
                by = cy + ty * s0 - ny * (0.025 - proj * 0.5)
                part.box((bx, by, 0.5 * (zb0 + zb1)), (w_blk, proj + 0.05, zb1 - zb0), mat, a=ang)
        z_cur = min(z1, z0 + 2.18)

    # 2. Upper wall alternating smooth honed ashlar courses (~0.98m) & proud rough stringcourses (~0.24m)!
    band_idx = 0
    while z_cur < z1 - 0.08:
        # Rough stringcourse band
        zr1 = min(z1, z_cur + 0.23)
        if zr1 > z_cur + 0.06:
            # Dark joint shadow strip behind stringcourse
            jx = cx - nx * 0.018
            jy = cy - ny * 0.018
            part.box((jx, jy, 0.5 * (z_cur + zr1)), (L, 0.036, zr1 - z_cur), 'joint', a=ang)
            for ic in range(n_cols):
                s0 = -0.5 * L + (ic + 0.5) * col_w
                bx = cx + tx * s0 + nx * 0.024
                by = cy + ty * s0 + ny * 0.024
                part.box((bx, by, 0.5 * (z_cur + zr1)), (col_w - 0.016, 0.058, zr1 - z_cur - 0.014), 'granite_rough', a=ang)
        z_cur = zr1 + 0.012
        if z_cur >= z1 - 0.05:
            break
        # Smooth honed granite band (2 horizontal ashlar panel rows)
        zs1 = min(z1, z_cur + 1.04)
        zh = zs1 - z_cur
        n_sub = 2 if zh > 0.72 else 1
        sub_h = zh / n_sub
        for ir in range(n_sub):
            za = z_cur + ir * sub_h + 0.006
            zb = z_cur + (ir + 1) * sub_h - 0.006
            for ic in range(n_cols):
                s0 = -0.5 * L + (ic + 0.5) * col_w
                bx = cx + tx * s0 - nx * 0.006
                by = cy + ty * s0 - ny * 0.006
                mkey = 'granite%d' % ((ic * 3 + ir * 5 + band_idx + seed) % 3)
                part.box((bx, by, 0.5 * (za + zb)), (col_w - 0.012, 0.044, zb - za), mkey, a=ang)
        z_cur = zs1 + 0.012
        band_idx += 1


def _add_curved_banded_wall(part, r_out, thick, a0, a1, z0, z1, segs, include_plinth=True, block_pitch_m=1.05):
    """Build a sweeping curved Fujian banded-granite wall sector with TRUE individual vertical-jointed
    quarry-faced plinth blocks and horizontal ashlar/rough stringcourse bands (matching ref_03/ref_04/ref_08!)."""
    # Core smooth curved wall slightly inset to create crisp recessed stone mortar joints
    _add_curved_band(part, r_out - thick, r_out - 0.025, a0, a1, z0, z1, segs, 'granite1')

    arc_len = abs(math.radians(a1 - a0)) * r_out
    n_blocks = max(2, int(round(arc_len / block_pitch_m)))
    da_block = (a1 - a0) / n_blocks
    gap_deg = math.degrees(0.018 / max(r_out, 1.0))

    # 1. Rusticated plinth courses (4 courses of 0.54m, with course 1 smooth honed between rough rows — ref_03/05!)
    z_cur = z0
    if include_plinth and z1 > z0 + 0.5:
        for r in range(4):
            zb0 = z0 + r * 0.54
            zb1 = min(z1, zb0 + 0.522)
            if zb1 <= zb0 + 0.05:
                break
            is_rough = (r != 1)
            r_face = r_out + (0.048 if is_rough else 0.014)
            mat = 'granite_rough' if is_rough else 'granite0'
            for ib in range(n_blocks):
                ba0 = a0 + ib * da_block + gap_deg * 0.5
                ba1 = a0 + (ib + 1) * da_block - gap_deg * 0.5
                if ba1 <= ba0 + 0.02:
                    continue
                _add_curved_band(part, r_out - 0.03, r_face, ba0, ba1, zb0, zb1, 1, mat)
        z_cur = min(z1, z0 + 2.18)

    # 2. Alternating proud rough stringcourses (0.23m) & smooth ashlar panel courses (2 rows per 1.04m band!)
    b_idx = 0
    while z_cur < z1 - 0.08:
        zr1 = min(z1, z_cur + 0.23)
        if zr1 > z_cur + 0.06:
            for ib in range(n_blocks):
                ba0 = a0 + ib * da_block + gap_deg * 0.5
                ba1 = a0 + (ib + 1) * da_block - gap_deg * 0.5
                if ba1 > ba0 + 0.02:
                    _add_curved_band(part, r_out - 0.025, r_out + 0.048, ba0, ba1, z_cur + 0.008, zr1 - 0.008, 1, 'granite_rough')
        z_cur = zr1 + 0.012
        if z_cur >= z1 - 0.05:
            break
        zs1 = min(z1, z_cur + 1.04)
        zh = zs1 - z_cur
        n_sub = 2 if zh > 0.72 else 1
        sub_h = zh / n_sub
        for ir in range(n_sub):
            za = z_cur + ir * sub_h + 0.007
            zb = z_cur + (ir + 1) * sub_h - 0.007
            for ib in range(n_blocks):
                ba0 = a0 + ib * da_block + gap_deg * 0.4
                ba1 = a0 + (ib + 1) * da_block - gap_deg * 0.4
                if ba1 > ba0 + 0.02:
                    _add_curved_band(part, r_out - 0.028, r_out + 0.010, ba0, ba1, za, zb, 1,
                                     'granite%d' % ((ib * 3 + ir * 5 + b_idx) % 3))
        z_cur = zs1 + 0.012
        b_idx += 1


def _add_recessed_window_bay(part, p0, p1, z_sill, z_head, recess=0.68, outward_sign=1.0,
                             has_sloped_sill=True, has_clerestory=True, n_panes=4):
    """Build a true 3-layer deeply recessed Wang Yuanxing window bay (ref_10/ref_11):
      - Dark interior shadow core + interior Venetian/curtain backing plane
      - Recessed dark blue-green aluminum outer frame, vertical mullions, horizontal transom & side operable vents
      - Recessed tinted glass sheet (separate watertight pane)
      - 45-degree chamfered sloped granite sill apron & stone lintel soffit!
    """
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = ty * outward_sign, -tx * outward_sign
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    ang = math.atan2(dy, dx)

    # Interior dark backing wall behind glass (true architectural depth!)
    back_d = recess + 0.55
    part.box((cx - nx * back_d, cy - ny * back_d, 0.5 * (z_sill + z_head)), (L + 0.10, 0.14, z_head - z_sill + 0.20), 'core', a=ang)

    # Jamb reveals (left & right stone cheeks)
    for sgn in (-1, 1):
        jx = cx + tx * (sgn * (L * 0.5 + 0.04)) - nx * (recess * 0.5)
        jy = cy + ty * (sgn * (L * 0.5 + 0.04)) - ny * (recess * 0.5)
        part.box((jx, jy, 0.5 * (z_sill + z_head)), (0.08, recess + 0.08, z_head - z_sill), 'granite0', a=ang)

    # 45-degree chamfered sloped stone sill apron below window (iconic ref_11 detail!)
    if has_sloped_sill:
        sh = 0.52
        z_bot = z_sill - sh
        # Build watertight trapezoidal prism along the window bay!
        def edge_pts(depth_in, z):
            return [
                (p0[0] - nx * depth_in, p0[1] - ny * depth_in, z),
                (p1[0] - nx * depth_in, p1[1] - ny * depth_in, z),
            ]
        # Loft bottom wide base -> top sloped recessed sill
        a_bot = edge_pts(0.00, z_bot)
        b_bot = edge_pts(recess + 0.08, z_bot)
        a_top = edge_pts(recess - 0.06, z_sill)
        b_top = edge_pts(recess + 0.08, z_sill)
        part.loft([
            [a_bot[0], a_bot[1], b_bot[1], b_bot[0]],
            [a_top[0], a_top[1], b_top[1], b_top[0]],
        ], 'granite0')
        # Crisp window sill drip ledge
        part.box((cx - nx * (recess - 0.04), cy - ny * (recess - 0.04), z_sill + 0.025),
                 (L + 0.04, 0.16, 0.05), 'granite1', a=ang)

    # Top lintel soffit panel
    z_glass_top = z_head - (0.58 if has_clerestory else 0.08)
    part.box((cx - nx * (recess * 0.5), cy - ny * (recess * 0.5), z_head - 0.04),
             (L + 0.08, recess + 0.06, 0.08), 'granite0', a=ang)

    # Upper spandrel/header fascia panel inside reveal (between main window head and soffit, ref_11!)
    if has_clerestory:
        part.box((cx - nx * (recess * 0.72), cy - ny * (recess * 0.72), 0.5 * (z_glass_top + z_head - 0.08)),
                 (L, 0.12, z_head - 0.08 - z_glass_top), 'stone', a=ang)

    # Recessed glass sheet
    gl_d = recess - 0.04
    gl_h = z_glass_top - z_sill - 0.06
    gl_z = z_sill + 0.03 + gl_h * 0.5
    part.box((cx - nx * (gl_d + 0.04), cy - ny * (gl_d + 0.04), gl_z), (L - 0.08, 0.04, gl_h), 'glazing', a=ang)

    # Dark blue-green aluminum outer perimeter frame
    fw = 0.065
    fd = 0.11
    fx, fy = cx - nx * gl_d, cy - ny * gl_d
    part.box((fx, fy, z_sill + 0.055), (L, fd, fw), 'mullion_green', a=ang)
    part.box((fx, fy, z_glass_top - 0.03), (L, fd, fw), 'mullion_green', a=ang)
    for sgn in (-1, 1):
        part.box((fx + tx * (sgn * (L * 0.5 - fw * 0.5)), fy + ty * (sgn * (L * 0.5 - fw * 0.5)), gl_z),
                 (fw, fd, gl_h), 'mullion_green', a=ang)

    # Horizontal transom bar at ~72% window height (matching ref_11!)
    z_tr = z_sill + 0.05 + gl_h * 0.72
    part.box((fx, fy, z_tr), (L - 0.06, fd, 0.058), 'mullion_green', a=ang)

    # Vertical mullions (including narrow operable side vent strips on outer edges, ref_11!)
    xs_mul = [-L * 0.5 + 0.55, L * 0.5 - 0.55]
    inner_span = L - 1.10
    if inner_span > 1.2:
        for k in range(1, n_panes):
            xs_mul.append(-inner_span * 0.5 + inner_span * k / n_panes)
    for xm in xs_mul:
        part.box((fx + tx * xm, fy + ty * xm, gl_z), (0.055, fd, gl_h), 'mullion_green', a=ang)
    # Mid-height crossbar inside the two narrow operable side vent strips
    for sgn in (-1, 1):
        sx = sgn * (L * 0.5 - 0.275)
        part.box((fx + tx * sx, fy + ty * sx, z_sill + 0.05 + gl_h * 0.36), (0.50, fd * 0.9, 0.048), 'mullion_green', a=ang)


def _add_louver_vent(part, p0, p1, z0, z1, outward_sign=1.0):
    """Recessed horizontal metallic louver vent window (seen in solid service bays of East & South walls)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = ty * outward_sign, -tx * outward_sign
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    ang = math.atan2(dy, dx)
    part.box((cx - nx * 0.36, cy - ny * 0.36, 0.5 * (z0 + z1)), (L, 0.10, z1 - z0), 'reveal', a=ang)
    part.box((cx - nx * 0.22, cy - ny * 0.22, z0 + 0.03), (L + 0.04, 0.24, 0.06), 'mullion_green', a=ang)
    part.box((cx - nx * 0.22, cy - ny * 0.22, z1 - 0.03), (L + 0.04, 0.24, 0.06), 'mullion_green', a=ang)
    n_slats = max(3, int((z1 - z0) / 0.11))
    for i in range(1, n_slats):
        zs = z0 + (z1 - z0) * i / n_slats
        part.box((cx - nx * 0.22, cy - ny * 0.22, zs), (L - 0.06, 0.12, 0.032), 'mullion_green', a=ang)


def _add_column(part, x, y, z0, z1, r=0.45, has_base=True, has_coffer_halo=True, base_h=1.22):
    """Monumental Wang Yuanxing portico cylindrical column with dark-grey granite drum base,
    collar molding, pale warm-white shaft, and luminous recessed circular ceiling coffer halo (ref_02)."""
    segs = 20
    def cyl(r0, r1, za, zb, mat):
        sec0 = [(x + r0 * math.cos(i * 2 * math.pi / segs), y + r0 * math.sin(i * 2 * math.pi / segs), za) for i in range(segs)]
        sec1 = [(x + r1 * math.cos(i * 2 * math.pi / segs), y + r1 * math.sin(i * 2 * math.pi / segs), zb) for i in range(segs)]
        part.loft([sec0, sec1], mat)

    if has_base:
        cyl(r + 0.035, r + 0.035, z0, z0 + base_h - 0.10, 'granite_dark')
        cyl(r + 0.055, r + 0.055, z0 + base_h - 0.10, z0 + base_h, 'granite_dark')
        z_shaft0 = z0 + base_h
    else:
        z_shaft0 = z0

    z_shaft1 = z1 - (0.14 if has_coffer_halo else 0.0)
    cyl(r, r, z_shaft0, z_shaft1, 'col_white')

    if has_coffer_halo:
        # Recessed circular luminous ceiling coffer collar + 4 cruciform light fins (ref_02!)
        cyl(r + 0.04, r + 0.04, z_shaft1, z1 + 0.02, 'granite_dark')
        # Outer white circular coffer rim embedded at soffit Z = z1
        r_coffer = r + 0.44
        r_ring = r + 0.34
        ring_out = [(x + r_coffer * math.cos(i * 2 * math.pi / segs), y + r_coffer * math.sin(i * 2 * math.pi / segs)) for i in range(segs)]
        ring_in = [(x + r_ring * math.cos(i * 2 * math.pi / segs), y + r_ring * math.sin(i * 2 * math.pi / segs)) for i in range(segs)]
        # Build 20 crisp solid arc segments for the circular coffer bezel ring (100% manifold!)
        for i in range(segs):
            j = (i + 1) % segs
            part.prism([ring_out[i], ring_out[j], ring_in[j], ring_in[i]], z1 - 0.08, z1 + 0.04, 'col_white')
        # Recessed warm-white luminous halo disk inside coffer
        cyl(r_ring + 0.02, r_ring + 0.02, z1 + 0.04, z1 + 0.12, 'light')
        # 4 radial cruciform structural fins inside the glowing coffer (visible in ref_02!)
        for k in range(4):
            a = k * math.pi * 0.5 + math.pi * 0.25
            mx = x + math.cos(a) * (r + 0.17)
            my = y + math.sin(a) * (r + 0.17)
            part.box((mx, my, z1 - 0.01), (0.34, 0.06, 0.12), 'col_white', a=a)


def build_site(model):
    """Tight perimeter granite sidewalk with iconic HQU twin red-brick border bands & plaza apron.
    Duplicate surrounding road ribbons removed so campus.json roads render cleanly with zero overlap!"""
    site = model.part('WYX4_Site_Plaza')

    # Curved granite sidewalk with iconic twin red-brick border bands wrapping the NW arc (deg 90..180, clear of way_166403406!)
    _add_curved_band(site, R_ROOF - 0.5, R_ROOF + 5.2, 90.0, 180.0, -0.10, SIDEWALK_Z, 52, 'paving')
    # Outer & inner red-brick sidewalk trim stripes
    _add_curved_band(site, R_ROOF + 4.55, R_ROOF + 5.00, 90.0, 180.0, SIDEWALK_Z - 0.01, SIDEWALK_Z + 0.008, 52, 'brick_trim')
    _add_curved_band(site, R_ROOF + 3.40, R_ROOF + 3.85, 90.0, 180.0, SIDEWALK_Z - 0.01, SIDEWALK_Z + 0.008, 52, 'brick_trim')

    # Tight East & South plaza paving aprons with red-brick sidewalk border strips (trimmed cleanly clear of way_412580390!)
    site.prism([(X_EAST - 0.5, Y_SOUTH - 4.4), (X_EAST + 4.4, Y_SOUTH - 4.4), (X_EAST + 4.4, Y_NE + 1.5), (X_EAST - 0.5, Y_NE + 1.5)],
               -0.10, SIDEWALK_Z, 'paving')
    site.box((X_EAST + 3.2, -1.5, SIDEWALK_Z + 0.004), (0.42, 74.0, 0.012), 'brick_trim')
    site.box((X_EAST + 4.1, -1.5, SIDEWALK_Z + 0.004), (0.42, 74.0, 0.012), 'brick_trim')

    site.prism([(X_SW - 2.6, Y_SOUTH - 4.4), (X_EAST + 4.4, Y_SOUTH - 4.4), (X_EAST + 4.4, Y_SOUTH + 0.5), (X_SW - 2.6, Y_SOUTH + 0.5)],
               -0.10, SIDEWALK_Z, 'paving')
    site.box((1.0, Y_SOUTH - 3.2, SIDEWALK_Z + 0.004), (74.0, 0.42, 0.012), 'brick_trim')
    site.box((1.0, Y_SOUTH - 4.1, SIDEWALK_Z + 0.004), (74.0, 0.42, 0.012), 'brick_trim')

    # SE red-tile covered portico floor slab (ref E_s_17!)
    site.prism([(16.0, -35.2), (35.8, -35.2), (35.8, -16.0), (16.0, -16.0)], ROAD_Z, SIDEWALK_Z + 0.16, 'brick_trim')

    # Building interior ground plinth pad
    fan_pts = [(CHAMFER_X, Y_SOUTH), (X_EAST, CHAMFER_Y), (X_EAST, Y_NE)]
    for i in range(1, 33):
        a = 90.0 + 90.0 * i / 32.0
        fan_pts.append(arc_pt(R_ROOF - 0.2, a))
    site.prism(fan_pts, -0.10, SIDEWALK_Z + 0.04, 'paving')
    _tag(site.finish(0.010), SURVEY_SITE)


def build_roof_and_fascia(model):
    """Main quarter-circle roof deck, sweeping curved overhanging fascia + slatted soffit,
    perimeter parapet coping, terracotta elliptical auditorium drum with radial ribbed collar,
    sweeping curved glass-and-steel skylight gallery, SE circular skylight rotunda,
    NW stadium skylight penthouse, and NE roof concrete structural beam grid."""
    # 1. Main sweeping curved fascia, cantilevered soffit & perimeter parapet coping
    roof = model.part('WYX4_Roof_Fascia_Parapet')

    # Sweeping curved outer granite fascia band from SW corner (180 deg) to NE corner (90 deg)
    # With true vertical ashlar panel courses & proud rough lower lip stringcourse (ref_01/04/06!)
    _add_curved_band(roof, R_ROOF - 1.45, R_ROOF - 0.025, ANG_NE, ANG_SW, FASCIA_BOT_Z, PARAPET_Z, 56, 'granite1')
    # Vertical-jointed ashlar fascia stone cladding panels (2 courses across the 1.65m fascia height, ref_01!)
    n_fp = 72
    da_fp = (ANG_SW - ANG_NE) / n_fp
    gap_fp = math.degrees(0.016 / R_ROOF)
    for ir, (zf0, zf1) in enumerate([(FASCIA_BOT_Z + 0.26, FASCIA_BOT_Z + 1.05), (FASCIA_BOT_Z + 1.07, PARAPET_Z - 0.02)]):
        for ip in range(n_fp):
            a_p0 = ANG_NE + ip * da_fp + gap_fp * 0.5
            a_p1 = ANG_NE + (ip + 1) * da_fp - gap_fp * 0.5
            _add_curved_band(roof, R_ROOF - 0.03, R_ROOF + 0.012, a_p0, a_p1, zf0, zf1, 1, 'granite%d' % ((ip * 3 + ir) % 3))
    # Rough quarry-faced lower lip & smooth upper coping cap on the sweeping curved fascia
    _add_curved_band(roof, R_ROOF - 0.04, R_ROOF + 0.055, ANG_NE, ANG_SW, FASCIA_BOT_Z, FASCIA_BOT_Z + 0.24, 56, 'granite_rough')
    _add_curved_band(roof, R_ROOF - 1.50, R_ROOF + 0.08, ANG_NE, ANG_SW, PARAPET_Z, PARAPET_Z + 0.14, 56, 'granite0')
    # Clean deep portal soffit beam across the NNW atrium entrance mouth (matches ref_06 rectangular overhead beam with zero gap!)
    _add_curved_band(roof, R_ROOF - 5.4, R_ROOF - 0.85, ANG_ATRIUM_E - 3.5, ANG_ATRIUM_W + 2.5,
                     FASCIA_BOT_Z + 0.02, FASCIA_BOT_Z + 0.44, 18, 'col_white')

    # Main roof structural slab (West + South + East wings, leaving an OPEN void for the curved skylight gallery!)
    # Divide main roof deck into 2 watertight zones flanking the curved skylight gallery:
    # (a) West/South main quadrant (housing the elliptical auditorium & ochre drum)
    west_slab = []
    # Trace outer arc from ANG_ATRIUM_W (116.5 deg) to ANG_SW (180 deg)
    for i in range(33):
        a = ANG_ATRIUM_W + (ANG_SW - ANG_ATRIUM_W) * i / 32.0
        west_slab.append(arc_pt(R_ROOF - 0.35, a))
    # South edge to SE rotunda west edge (X=+20.5, Y=-34.5)
    west_slab.append((20.5, Y_SOUTH + 0.35))
    # Curve back up along inner west boundary of curved skylight gallery to NNW atrium west edge!
    gal_w_pts = [
        (19.2, -23.0), (17.4, -12.5), (15.2, -2.0), (12.0, 9.0), (7.6, 19.5), arc_pt(R_ROOF - 0.8, ANG_ATRIUM_W)
    ]
    west_slab.extend(gal_w_pts[:-1])
    roof.prism(west_slab, FASCIA_BOT_Z + 0.15, ROOF_DECK_Z, 'paving')

    # (b) Northeast roof quadrant (tightly meeting the curved skylight gallery east edge with zero triangular sky gap!)
    east_slab = [
        arc_pt(R_ROOF - 0.35, ANG_ATRIUM_E),
        (X_EAST - 0.35, Y_NE - 0.35),
        (X_EAST - 0.35, CHAMFER_Y + 0.35),
        (28.5, -21.0),
        (26.2, -9.5),
        (23.5, 2.5),
        (19.8, 14.5),
        (15.2, 26.0),
        arc_pt(R_ROOF - 1.5, ANG_ATRIUM_E + 2.5),
    ]
    roof.prism(east_slab, FASCIA_BOT_Z + 0.15, ROOF_DECK_Z, 'paving')

    # Solid roof deck ring around SE circular rotunda connecting West & East roof slabs
    roof.prism([
        (20.40, Y_SOUTH + 0.35), (CHAMFER_X - 0.2, Y_SOUTH + 0.35),
        (X_EAST - 0.35, CHAMFER_Y + 0.2), (X_EAST - 0.35, -16.5),
        # Continue under the end fan to the west deck. The old diagonal
        # exposed a triangle of the brick porch beside the circular curb.
        (26.5, -16.5), (19.3, -16.5), (18.30, -16.85), (18.98, -23.0)
    ], FASCIA_BOT_Z + 0.15, ROOF_DECK_Z - 0.15, 'paving')

    # Continuous cantilevered slatted soffit & high-density radial linear louver slats under the West portico (ref_01/02/04!)
    _add_curved_band(roof, R_ROOF - 10.5, R_ROOF - 0.9, ANG_OCHRE_END - 2.0, ANG_STAIR_END + 2.5,
                     FASCIA_BOT_Z + 0.06, FASCIA_BOT_Z + 0.26, 36, 'soffit')
    # 112 crisp radial linear soffit slats (splitting around the 4 circular column coffers so zero slats pierce the glowing rings!)
    col_angles = (155.4, 160.2, 164.6, 169.0, 173.4)
    col_radii = (R_ROOF - 3.2, R_ROOF - 2.45, R_ROOF - 2.45, R_ROOF - 2.45, R_ROOF - 2.45)
    for i in range(112):
        a = (ANG_OCHRE_END + 0.4) + (ANG_STAIR_END + 1.4 - (ANG_OCHRE_END + 0.4)) * i / 111.0
        # Check if this radial slat passes through any circular column coffer (radius 0.92m -> ~0.78 deg half-width)
        hit = None
        for ca, cr in zip(col_angles, col_radii):
            if abs(a - ca) < 0.85:
                hit = cr
                break
        if hit is not None:
            roof.rod((*arc_pt(R_ROOF - 9.8, a), FASCIA_BOT_Z + 0.01), (*arc_pt(hit - 0.95, a), FASCIA_BOT_Z + 0.01),
                     0.055, 'soffit_slat', depth=0.09)
            roof.rod((*arc_pt(hit + 0.95, a), FASCIA_BOT_Z + 0.01), (*arc_pt(R_ROOF - 1.2, a), FASCIA_BOT_Z + 0.01),
                     0.055, 'soffit_slat', depth=0.09)
        else:
            roof.rod((*arc_pt(R_ROOF - 9.8, a), FASCIA_BOT_Z + 0.01), (*arc_pt(R_ROOF - 1.2, a), FASCIA_BOT_Z + 0.01),
                     0.055, 'soffit_slat', depth=0.09)

    # Straight East & South roof parapet copings (matching curved parapet height Z = 12.60 + 0.14m!)
    roof.wall((X_EAST - 0.32, CHAMFER_Y), (X_EAST - 0.32, Y_NE), ROOF_DECK_Z, PARAPET_Z, 0.64, 'granite1')
    roof.wall((X_EAST - 0.32, CHAMFER_Y - 0.05), (X_EAST - 0.32, Y_NE + 0.05), PARAPET_Z, PARAPET_Z + 0.14, 0.78, 'granite0')
    roof.wall((X_SW, Y_SOUTH + 0.32), (CHAMFER_X, Y_SOUTH + 0.32), ROOF_DECK_Z, PARAPET_Z, 0.64, 'granite1')
    roof.wall((X_SW - 0.05, Y_SOUTH + 0.32), (CHAMFER_X + 0.05, Y_SOUTH + 0.32), PARAPET_Z, PARAPET_Z + 0.14, 0.78, 'granite0')
    # SE chamfer parapet coping
    roof.wall((CHAMFER_X, Y_SOUTH + 0.32), (X_EAST - 0.32, CHAMFER_Y), ROOF_DECK_Z, PARAPET_Z, 0.64, 'granite1')
    roof.wall((CHAMFER_X, Y_SOUTH + 0.32), (X_EAST - 0.32, CHAMFER_Y), PARAPET_Z, PARAPET_Z + 0.14, 0.78, 'granite0')

    # NE roof structural concrete rib grid (clearly visible on Esri z19 sat_esri_z19_wyx_local_5m_grid.png!)
    for gy in (29.5, 22.0, 14.5):
        # X from gallery east edge to East parapet
        x_start = 15.8 + (29.5 - gy) * 0.35
        roof.box((0.5 * (x_start + X_EAST - 0.8), gy, ROOF_DECK_Z + 0.32),
                 (X_EAST - 0.8 - x_start, 0.55, 0.64), 'granite0')
    for gx in (22.8, 29.2):
        roof.box((gx, 25.5, ROOF_DECK_Z + 0.32), (0.55, 16.5, 0.64), 'granite0')

    _tag(roof.finish(0.015), SURVEY_ROOF)

    # 2. Monumental Terracotta-Red Elliptical Auditorium Drum (Esri z19 & AMap z18!)
    drum = model.part('WYX4_Elliptical_Auditorium_Drum')
    # #80/81: project the major axis against the two straight roof edges.
    ex, ey = -4.9, -15.65
    ea, eb = 16.8, 12.45
    e_rot = math.radians(-16.5)
    ce, se = math.cos(e_rot), math.sin(e_rot)

    def ell_ring(a_rad, b_rad, z, segs=48):
        pts = []
        for i in range(segs):
            th = 2.0 * math.pi * i / segs
            lx, ly = a_rad * math.cos(th), b_rad * math.sin(th)
            pts.append((ex + lx * ce - ly * se, ey + lx * se + ly * ce, z))
        return pts

    # An upright, horizontally banded drum rises through a pleated glass skirt.
    # #169 and #170 show triangular end lights, not a conical metal collar.
    drum.loft([ell_ring(ea, eb, ROOF_DECK_Z - 0.12, 96),
               ell_ring(ea, eb, 16.10, 96)], 'granite1')
    for level in (13.96, 14.68, 15.40, 16.10):
        drum.loft([ell_ring(ea + 0.11, eb + 0.11, level - 0.12, 96),
                   ell_ring(ea + 0.11, eb + 0.11, level, 96)], 'col_white')
    folds = model.part('WYX4_Folded_Roof_Lights')
    bays = 60
    def collar(t, d, z):
        u = (ea + d) * math.cos(math.tau * t / bays)
        v = (eb + d) * math.sin(math.tau * t / bays)
        return (ex + ce * u - se * v, ey + se * u + ce * v, z)
    for i in range(bays):
        for step in (0, 0.5):
            a, b = i + step, i + step + 0.5
            za, zb = (0, 0.76) if step == 0 else (0.76, 0)
            panel = [collar(a, -0.04, 13.52 + za), collar(a, 3.03, 12.02 + za),
                     collar(b, 3.03, 12.02 + zb), collar(b, -0.04, 13.52 + zb)]
            folds.prism([p[:2] for p in panel], [p[2] - 0.09 for p in panel],
                        [p[2] for p in panel], 'clerestory')
            folds.rod(panel[0], panel[1], 0.082, 'silver')
            folds.rod(panel[1], panel[2], 0.088, 'metal')
            folds.loft([[collar(a, d, 11.39), collar(b, d, 11.39),
                         collar(b, d, 12.02 + zb), collar(a, d, 12.02 + za)]
                        for d in (2.90, 3.02)], 'clerestory')

    # The warm flat panels meet at a paired longitudinal cap with cross seams.
    drum.loft([ell_ring(ea - 0.30, eb - 0.30, 16.10, 96),
               ell_ring(ea - 0.30, eb - 0.30, 16.25, 96)], 'terra_roof')
    outer, inner = ell_ring(ea + 0.13, eb + 0.13, 0, 96), ell_ring(ea - 0.32, eb - 0.32, 0, 96)
    for i in range(96):
        j = (i + 1) % 96
        drum.prism([p[:2] for p in (outer[i], outer[j], inner[j], inner[i])],
                   16.10, DRUM_CROWN_Z, 'col_white')
    for k in range(-22, 23):
        u = k * 0.72
        span = (eb - 0.34) * math.sqrt(1.0 - (u / (ea - 0.34)) ** 2)
        folds.box((ex + u * ce, ey + u * se, 16.27), (0.044, span * 2, 0.055),
                  'brick_trim', a=e_rot)
    for offset in (-0.24, 0.24):
        folds.box((ex - offset * se, ey + offset * ce, 16.34),
                  (2 * ea - 0.60, 0.105, 0.14), 'granite0', a=e_rot)
    for i in range(-8, 9):
        folds.box((ex + i * 1.86 * ce, ey + i * 1.86 * se, 16.35),
                  (0.09, 0.56, 0.10), 'granite0', a=e_rot)
    _tag(drum.finish(0.014), SURVEY_ROOF)

    # 3. Sweeping Curved Glass-and-Steel Louvered Skylight Gallery + SE Circular Skylight Rotunda!
    sky = model.part('WYX4_Curved_Skylight_Gallery')
    # Parametric spine strictly INSIDE the outer curved granite fascia (starting at R = R_ROOF - 2.2m!)
    # and sweeping smoothly down to the SE circular rotunda at (25.8, -24.0)!
    spine_ctrl = [
        (10.0,  29.8, 11.4),   # Just inside the curved outer fascia at NNW portal mouth
        (13.2,  21.5, 10.8),
        (16.2,  12.2, 10.2),
        (19.0,   2.2,  9.5),
        (21.5,  -7.8,  8.8),
        (23.6, -16.8,  8.0),
    ]

    def sample_gallery(u):
        """Piecewise cubic/Catmull-like smooth interpolation along spine_ctrl."""
        n = len(spine_ctrl) - 1
        s = max(0.0, min(n - 1e-6, u * n))
        i = int(s)
        t = s - i
        p0 = spine_ctrl[max(0, i - 1)]
        p1 = spine_ctrl[i]
        p2 = spine_ctrl[min(n, i + 1)]
        p3 = spine_ctrl[min(n, i + 2)]
        def cr(a, b, c, d):
            return 0.5 * ((2*b) + (-a + c)*t + (2*a - 5*b + 4*c - d)*t*t + (-a + 3*b - 3*c + d)*t*t*t)
        return cr(p0[0], p1[0], p2[0], p3[0]), cr(p0[1], p1[1], p2[1], p3[1]), cr(p0[2], p1[2], p2[2], p3[2])

    N_GAL = 26
    g_pts = [sample_gallery(i / N_GAL) for i in range(N_GAL + 1)]
    # Compute smooth normals along gallery spine
    left_edge, right_edge = [], []
    for i, (gx, gy, gw) in enumerate(g_pts):
        p_prev = g_pts[max(0, i - 1)]
        p_next = g_pts[min(N_GAL, i + 1)]
        dx, dy = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        dl = math.hypot(dx, dy)
        nx, ny = -dy / dl, dx / dl  # Points East (+X) when moving South (-Y)
        left_edge.append((gx + nx * gw * 0.5, gy + ny * gw * 0.5))
        right_edge.append((gx - nx * gw * 0.5, gy - ny * gw * 0.5))

    # Raised edge curbs framing the curved skylight gallery on roof deck
    for edge in (left_edge, right_edge):
        for i in range(N_GAL):
            sky.wall(edge[i], edge[i + 1], FASCIA_BOT_Z + 0.10, ROOF_DECK_Z + 0.36, 0.45, 'granite0')

    # #161 / #169: each transverse bay is its own gable. Ridge and valley
    # bars run across the gallery, with five shorter panel joints per slope.
    for i in range(N_GAL):
        def station(t, f, z):
            p, q = left_edge[i], left_edge[i + 1]
            r, s = right_edge[i], right_edge[i + 1]
            return (*((1-f)*((1-t)*p[k] + t*q[k]) + f*((1-t)*r[k] + t*s[k])
                      for k in range(2)), z)
        for t0, t1, z0, z1 in ((0, 0.5, 11.86, 12.58), (0.5, 1, 12.58, 11.86)):
            a, b = station(t0, 0, z0), station(t0, 1, z0)
            c, d = station(t1, 1, z1), station(t1, 0, z1)
            folds.prism([p[:2] for p in (a, b, c, d)], [z0-0.105, z0-0.105, z1-0.105, z1-0.105],
                        [z0, z0, z1, z1], 'clerestory')
            folds.rod(a, b, 0.12, 'silver', depth=0.19)
            for k in range(7):
                folds.rod(station(t0, k/6, z0), station(t1, k/6, z1),
                          0.095 if k in (0, 6) else 0.040, 'metal')
            for f in (0, 1):
                folds.loft([[station(t0, u, 11.70), station(t1, u, 11.70),
                             station(t1, u, z1), station(t0, u, z0)]
                            for u in (f, 0.014 if f == 0 else 0.986)], 'col_white')
    # The gallery ties into the circular light and terminates on a dark end curb.
    for j in (0, N_GAL):
        sky.wall(left_edge[j], right_edge[j], 11.09, 11.86, 0.28, 'metal')

    # Short fan-like end transition from the gallery to the SE drum and the
    # last four panes meeting the elliptical collar, visible in #81 and #161.
    ends = [left_edge[-1], right_edge[-1]]
    for j in range(8):
        def seam(i):
            f = i / 8
            a = math.radians(62 + 63 * f)
            return (tuple((1-f) * ends[0][k] + f * ends[1][k] for k in range(2)),
                    (25.8 + 6.02 * math.cos(a), -24.0 + 6.02 * math.sin(a)))
        u, v = seam(j)
        w, x = seam(j+1)
        folds.prism([u, v, x, w], [11.75, 12.28, 12.28, 11.75],
                    [11.86, 12.39, 12.39, 11.86], 'clerestory')
        folds.rod((*u,11.86), (*v,12.39), 0.078, 'silver')
    for j in range(4):
        p, q = right_edge[-5+j], right_edge[-4+j]
        a, b = collar(4-j, 2.90, 12.03), collar(3-j, 2.90, 12.03)
        folds.prism([p,q,b[:2],a[:2]], 11.58, 11.83, 'clerestory')
        folds.rod((*p,11.86), (*a[:2],11.86), 0.09, 'silver')

    # SE Circular Skylight Rotunda (right at the SE chamfer corner, X=+25.8, Y=-24.0, R=6.2m, Esri z19!)
    rx, ry = 25.8, -24.0
    r_rot = 6.15
    segs = 32
    def rot_ring(rad, z):
        return [(rx + rad * math.cos(i * 2 * math.pi / segs), ry + rad * math.sin(i * 2 * math.pi / segs), z) for i in range(segs)]
    # Raised outer stone/metal drum parapet ring
    for i in range(segs):
        j = (i + 1) % segs
        a0, a1 = i * 2 * math.pi / segs, j * 2 * math.pi / segs
        p0o = (rx + r_rot * math.cos(a0), ry + r_rot * math.sin(a0))
        p1o = (rx + r_rot * math.cos(a1), ry + r_rot * math.sin(a1))
        p0i = (rx + (r_rot - 0.65) * math.cos(a0), ry + (r_rot - 0.65) * math.sin(a0))
        p1i = (rx + (r_rot - 0.65) * math.cos(a1), ry + (r_rot - 0.65) * math.sin(a1))
        sky.prism([p0o, p1o, p1i, p0i], ROOF_DECK_Z - 0.2, ROOF_DECK_Z + 1.55, 'granite0')
    # #81: light central disc with a square lattice and radial perimeter glazing.
    sky.loft([rot_ring(5.54, 12.40), rot_ring(5.54, 12.84)], 'clerestory')
    sky.loft([rot_ring(3.80, 12.84), rot_ring(3.80, 13.08)], 'col_white')
    for k in range(24):
        a = k * math.tau / 24
        folds.rod((rx + 3.8 * math.cos(a), ry + 3.8 * math.sin(a), 12.88),
                  (rx + 5.55 * math.cos(a), ry + 5.55 * math.sin(a), 12.88), 0.078, 'silver')
    for k in range(-3, 4):
        half = math.sqrt(3.78 ** 2 - k * k)
        folds.box((rx + k, ry, 13.1), (0.044, 2 * half, 0.04), 'silver')
        folds.box((rx, ry + k, 13.1), (2 * half, 0.044, 0.04), 'silver')

    # NW Stadium-shaped Ochre Penthouse / Roof Skylight (between curved gallery & NW arc, Esri z19 & ref_07!)
    px, py = -0.60, 13.90
    p_ang = math.radians(-69.0)
    cp, sp = math.cos(p_ang), math.sin(p_ang)
    def stadium_ring(half_l, r_end, z, n_arc=10):
        pts = []
        for i in range(n_arc + 1):
            th = -math.pi * 0.5 + math.pi * i / n_arc
            lx, ly = half_l + r_end * math.cos(th), r_end * math.sin(th)
            pts.append((px + lx * cp - ly * sp, py + lx * sp + ly * cp, z))
        for i in range(n_arc + 1):
            th = math.pi * 0.5 + math.pi * i / n_arc
            lx, ly = -half_l + r_end * math.cos(th), r_end * math.sin(th)
            pts.append((px + lx * cp - ly * sp, py + lx * sp + ly * cp, z))
        return pts
    sky.loft([stadium_ring(5.50, 2.93, ROOF_DECK_Z - 0.1),
              stadium_ring(5.50, 2.93, 15.12)], 'ashlar0')
    sky.loft([stadium_ring(5.56, 3.00, 15.12), stadium_ring(5.56, 3.00, 15.29)], 'reveal')
    def lantern(x, y, z):
        return (px + x * cp - y * sp, py + x * sp + y * cp, z)
    for j in range(6):
        u = -6.0 + 2 * j
        for side in (-1, 1):
            folds.loft([[lantern(u + 1, v, 15.91), lantern(u + 1 + side, v, 15.37),
                         lantern(u + 1 + side, v, 15.28), lantern(u + 1, v, 15.82)]
                        for v in (-1.88, 1.88)], 'ashlar1')
        folds.rod(lantern(u+1, -1.9, 15.91), lantern(u+1, 1.9, 15.91), 0.08, 'silver')
    # Paired boxes on the east roof grid and round upstands inside the western arc.
    for y in (22.90, 25.10):
        sky.box((25.55, y, 11.70), (2.32, 1.98, 0.60), 'granite1')
        sky.box((25.55, y, 12.51), (2.12, 1.82, 1.02), 'col_white')
        for j in range(7):
            sky.box((26.63, y, 12.18 + j * 0.11), (0.065, 1.35, 0.06), 'metal')
    for ang in (157, 162, 167, 172):
        x, y = arc_pt(R_ROOF - 3.7, ang)
        sky.rod((x,y,11.40), (x,y,11.78), 1.72, 'granite0', 24)
        sky.rod((x,y,11.78), (x,y,11.88), 1.42, 'clerestory', 24)

    _tag(folds.finish(), SURVEY_ROOF)
    _tag(sky.finish(0.012), SURVEY_ROOF)


def build_west_entrance_and_arc(model):
    """Iconic West / Northwest Curved Main Entrance Facade (ref_01..ref_07):
      - 15-step sweeping curved granite grand staircase with 45-deg chamfered north return
      - 4 monumental cylindrical portico columns + 5th shorter column on north podium wing
      - Deep recessed curved 2-story glass curtain wall lobby with dark-green mullions & double entry doors
      - Protruding north banded-granite podium wing box + 3 massive radial granite fin piers
      - Warm ochre-amber curved inner drum wall + NNW open-air skylit atrium entrance with 8 steps,
        5 tall concrete columns, concrete tie-beams, open grand stair, 2nd-floor skybridge & dark-blue balcony box!
      - Solid curved SW corner prow wrapping cleanly to V2!
    """
    # 1. SW solid curved prow (between grand stairs south edge ANG_STAIR_END and SW corner ANG_SW)
    arc_wall = model.part('WYX4_West_Arc_Masonry')
    _add_curved_banded_wall(arc_wall, R_ROOF, 1.45, ANG_STAIR_END, ANG_SW, SIDEWALK_Z, FASCIA_BOT_Z, 12, include_plinth=True)

    # South cheek wall flanking the grand staircase (inside the recessed portico — outward_sign=+1.0 faces NORTH into portico, ref_01!)
    p_s_out = arc_pt(R_ROOF - 0.6, ANG_STAIR_END)
    p_s_in = arc_pt(R_ROOF - 10.5, ANG_STAIR_END)
    _add_banded_wall_seg(arc_wall, p_s_in, p_s_out, 1.2, SIDEWALK_Z, FASCIA_BOT_Z, outward_sign=1.0, seed=3)
    # Recessed upper dark-framed transom window & lower framed panel on south portico cheek wall (visible in ref_01 right!)
    p_sw0 = arc_pt(R_ROOF - 8.2, ANG_STAIR_END)
    p_sw1 = arc_pt(R_ROOF - 2.6, ANG_STAIR_END)
    _add_recessed_window_bay(arc_wall, p_sw0, p_sw1, 7.65, 9.55, recess=0.32, outward_sign=1.0,
                             has_sloped_sill=False, has_clerestory=False, n_panes=3)

    # North protruding banded-granite podium wing box (just north of grand stairs, ANG_FIN_END..ANG_PODIUM_END, ref_01/03!)
    _add_curved_banded_wall(arc_wall, R_ROOF - 1.15, 6.2, ANG_FIN_END, ANG_PODIUM_END, SIDEWALK_Z, 7.15, 8, include_plinth=True)
    # Wrap Fujian stone banding continuously around the radial side cheeks of the north podium wing box (ref_03/04!)
    _add_banded_wall_seg(arc_wall, arc_pt(R_ROOF - 7.3, ANG_PODIUM_END), arc_pt(R_ROOF - 1.15, ANG_PODIUM_END),
                         0.45, SIDEWALK_Z, 7.15, outward_sign=-1.0, seed=6)
    _add_banded_wall_seg(arc_wall, arc_pt(R_ROOF - 1.15, ANG_FIN_END), arc_pt(R_ROOF - 7.3, ANG_FIN_END),
                         0.45, SIDEWALK_Z, 7.15, outward_sign=-1.0, seed=7)
    # Stone coping cap atop podium wing box
    _add_curved_band(arc_wall, R_ROOF - 7.45, R_ROOF - 1.05, ANG_FIN_END - 0.2, ANG_PODIUM_END + 0.2, 7.15, 7.32, 8, 'granite0')
    # Lower stepped rusticated cheek terrace projecting along the north side of the 15 steps (ref_03/05!)
    _add_curved_banded_wall(arc_wall, R_ROOF + 0.20, 2.2, ANG_PODIUM_END - 2.6, ANG_PODIUM_END + 2.2, SIDEWALK_Z, 3.35, 6, include_plinth=True)
    _add_curved_band(arc_wall, R_ROOF - 2.05, R_ROOF + 0.28, ANG_PODIUM_END - 2.7, ANG_PODIUM_END + 2.3, 3.35, 3.48, 6, 'granite0')

    # 3 Massive Radial Granite Fin Piers with 360-deg wrapped stone banding on radial cheek faces + glazed slits (ref_04!)
    fin_angles = [139.2, 144.2, 149.2]
    for idx, fa in enumerate(fin_angles):
        _add_curved_banded_wall(arc_wall, R_ROOF - 0.85, 3.6, fa - 1.25, fa + 1.25, SIDEWALK_Z, FASCIA_BOT_Z, 4, include_plinth=True)
        # Wrap continuous rough/smooth Fujian stone banding around BOTH radial cheek faces of each fin pier (ref_04!)
        _add_banded_wall_seg(arc_wall, arc_pt(R_ROOF - 4.4, fa + 1.25), arc_pt(R_ROOF - 0.85, fa + 1.25),
                             0.40, SIDEWALK_Z, FASCIA_BOT_Z, outward_sign=-1.0, seed=10 + idx)
        _add_banded_wall_seg(arc_wall, arc_pt(R_ROOF - 0.85, fa - 1.25), arc_pt(R_ROOF - 4.4, fa - 1.25),
                             0.40, SIDEWALK_Z, FASCIA_BOT_Z, outward_sign=-1.0, seed=20 + idx)
    # Recessed dark-green framed vertical glazing slots between the 3 radial fin piers & podium box (ref_04/05!)
    for ga0, ga1 in [(136.2, 138.0), (140.4, 143.0), (145.4, 148.0), (150.4, 152.5)]:
        _add_curved_band(arc_wall, R_ROOF - 4.4, R_ROOF - 4.1, ga0, ga1, SIDEWALK_Z, FASCIA_BOT_Z, 3, 'core')
        _add_curved_band(arc_wall, R_ROOF - 3.6, R_ROOF - 3.52, ga0, ga1, SIDEWALK_Z + 0.2, FASCIA_BOT_Z - 0.3, 3, 'glazing')
        for zt in (1.6, 3.2, 4.8, 6.4, 8.0, 9.6):
            _add_curved_band(arc_wall, R_ROOF - 3.62, R_ROOF - 3.44, ga0, ga1, zt, zt + 0.08, 3, 'mullion_green')

    # Elevated portico terrace deck behind the 15-step grand staircase (Z = 0.14..DECK_Z = 2.25m)
    _add_curved_band(arc_wall, R_ROOF - 13.0, R_ROOF - 0.9, ANG_PODIUM_END, ANG_STAIR_END, SIDEWALK_Z, DECK_Z, 24, 'paving')
    _tag(arc_wall.finish(0.014), SURVEY_SV)

    # 2. 15-Step Wide Curved Granite Grand Staircase with crisp 45-deg chamfered north return (ref_01/03/05!)
    stairs = model.part('WYX4_West_Grand_Staircase')
    n_steps = 15
    riser = (DECK_Z - ROAD_Z) / n_steps  # 0.15 m
    tread = 0.38
    for s in range(n_steps):
        z0 = ROAD_Z + s * riser
        z1 = z0 + riser
        # Each lower step projects further radially AND extends cleanly at 45 deg around the north corner!
        k_out = (n_steps - 1 - s)
        r_outer = (R_ROOF - 0.85) + k_out * tread
        # Angle sweep widens slightly on the north edge to create the exact mitered corner seen in ref_03 & ref_05!
        a_north = ANG_PODIUM_END + 2.2 - k_out * 0.22
        a_south = ANG_STAIR_END - 0.2
        _add_curved_band(stairs, R_ROOF - 2.0, r_outer, a_north, a_south, z0, z1, 20, 'granite0' if s % 2 == 0 else 'granite1')
        # Dark recessed shadow groove under each granite tread nosing (gives razor-sharp horizontal lines in clay & PBR!)
        _add_curved_band(stairs, r_outer - 0.03, r_outer + 0.025, a_north, a_south, z1 - 0.04, z1, 20, 'granite0')
        for a in (161.4, 163.6, 165.8, 168.0, 170.2, 172.4):
            stairs.wall(arc_pt(r_outer - tread, a), arc_pt(r_outer - 0.035, a),
                        z1 - 0.018, z1 + 0.008, 0.028, 'granite_dark')
    # Continue the radial stone joints between the four columns to the lobby.
    for a in (160.2, 162.4, 164.6, 166.8, 169.0, 171.2, 173.4):
        stairs.wall(arc_pt(R_ROOF - 8.65, a), arc_pt(R_ROOF - 1.22, a),
                    DECK_Z - 0.014, DECK_Z + 0.012, 0.035, 'granite_dark')
    _tag(stairs.finish(0.008), SURVEY_SV)

    # 3. 4 Monumental Portico Columns + 5th Shorter Column on North Podium Box (ref_01/02/03!)
    cols = model.part('WYX4_West_Portico_Columns')
    r_col_arc = R_ROOF - 2.45
    for ca in (160.2, 164.6, 169.0, 173.4):
        cx_, cy_ = arc_pt(r_col_arc, ca)
        _add_column(cols, cx_, cy_, DECK_Z, FASCIA_BOT_Z, r=0.46, has_base=True, has_coffer_halo=True)
    # 5th shorter column rising above the north podium wing box (ref_01/03 left!)
    cx5, cy5 = arc_pt(R_ROOF - 3.2, 155.4)
    _add_column(cols, cx5, cy5, 7.32, FASCIA_BOT_Z, r=0.42, has_base=False, has_coffer_halo=True)
    _tag(cols.finish(0.010), SURVEY_SV)

    # 4. Deep Recessed Curved 2-Story Glass Curtain Wall Lobby (ref_02!)
    cw = model.part('WYX4_West_Curved_CurtainWall')
    r_cw = R_ROOF - 8.8
    a_cw0, a_cw1 = ANG_PODIUM_END + 0.8, ANG_STAIR_END - 0.6
    # Dark interior lobby shadow core & visible interior 2nd-floor mezzanine slab + 4 interior round columns (ref_02!)
    _add_curved_band(cw, r_cw - 5.5, r_cw - 4.8, a_cw0, a_cw1, DECK_Z, FASCIA_BOT_Z, 18, 'core')
    _add_curved_band(cw, r_cw - 5.0, r_cw - 1.2, a_cw0, a_cw1, FL1_TOP + 0.4, FL1_TOP + 0.95, 18, 'granite0')
    for ca in (161.2, 164.8, 168.4, 172.0):
        ix, iy = arc_pt(r_cw - 1.9, ca)
        _add_column(cw, ix, iy, DECK_Z, FASCIA_BOT_Z, r=0.34, has_base=False, has_coffer_halo=False)

    # Translucent recessed curved glass glazing sheet
    _add_curved_band(cw, r_cw - 0.08, r_cw - 0.02, a_cw0, a_cw1, DECK_Z + 0.04, FASCIA_BOT_Z, 24, 'glazing')

    # Fine 3D dark blue-green vertical mullions & 4 horizontal transoms (ref_02!)
    n_mul = 17
    for i in range(n_mul + 1):
        ma = a_cw0 + (a_cw1 - a_cw0) * i / n_mul
        mx, my = arc_pt(r_cw, ma)
        cw.box((mx, my, 0.5 * (DECK_Z + FASCIA_BOT_Z)), (0.09, 0.16, FASCIA_BOT_Z - DECK_Z), 'mullion_green',
               a=math.radians(ma + 90.0))
    for zt in (DECK_Z + 0.06, DECK_Z + 2.35, DECK_Z + 4.45, DECK_Z + 6.55, FASCIA_BOT_Z - 0.08):
        _add_curved_band(cw, r_cw - 0.09, r_cw + 0.07, a_cw0, a_cw1, zt, zt + 0.075, 24, 'mullion_green')

    # Wide central double glass entrance door portal + crimson horizontal safety bar + twin stainless handles (ref_02!)
    a_door0, a_door1 = 165.4, 168.2
    _add_curved_band(cw, r_cw - 0.10, r_cw + 0.12, a_door0, a_door1, DECK_Z + 2.62, DECK_Z + 2.74, 6, 'silver')
    _add_curved_band(cw, r_cw - 0.06, r_cw + 0.09, a_door0 + 0.15, a_door1 - 0.15, DECK_Z + 1.15, DECK_Z + 1.32, 6, 'stair_red')
    for da in (166.55, 167.05):
        hx, hy = arc_pt(r_cw + 0.14, da)
        cw.box((hx, hy, DECK_Z + 1.25), (0.04, 0.05, 1.05), 'silver', a=math.radians(da + 90.0))
    _tag(cw.finish(0.008), SURVEY_SV)

    # 5. Warm Ochre-Amber Curved Inner Drum Wall & NNW Grand Open-Air Skylit Atrium Portal (ref_06 & ref_07!)
    atrium = model.part('WYX4_NNW_Atrium_and_Ochre_Drum')

    # Warm ochre-amber curved drum wall sweeping SMOOTHLY from NW_04 (ANG_OCHRE_END) around behind ALL 5 atrium columns
    # Built as a single silky 36-segment Catmull-Rom lofted watertight curved ribbon (zero polygonal vertical kinks, ref_06/07!)
    ochre_ctrl = [
        arc_pt(R_ROOF - 4.2, 136.0),
        arc_pt(R_ROOF - 4.8, 130.5),
        arc_pt(R_ROOF - 6.0, 125.5),
        (-1.4, 24.0),
        (2.4,  21.4),
        (5.6,  17.2),
        (8.4,  11.8),
        (11.0,  5.4),
        (13.5, -1.5),
    ]
    def sample_ochre(u):
        n = len(ochre_ctrl) - 1
        s = max(0.0, min(n - 1e-6, u * n))
        i = int(s); t = s - i
        p0 = ochre_ctrl[max(0, i - 1)]; p1 = ochre_ctrl[i]
        p2 = ochre_ctrl[min(n, i + 1)]; p3 = ochre_ctrl[min(n, i + 2)]
        def cr(a, b, c, d):
            return 0.5 * ((2*b) + (-a + c)*t + (2*a - 5*b + 4*c - d)*t*t + (-a + 3*b - 3*c + d)*t*t*t)
        return cr(p0[0], p1[0], p2[0], p3[0]), cr(p0[1], p1[1], p2[1], p3[1])

    N_OCH = 36
    oc_pts = [sample_ochre(i / N_OCH) for i in range(N_OCH + 1)]
    oc_out, oc_in = [], []
    for i, (ox, oy) in enumerate(oc_pts):
        pp = oc_pts[max(0, i - 1)]; pn = oc_pts[min(N_OCH, i + 1)]
        dx, dy = pn[0] - pp[0], pn[1] - pp[1]
        dl = math.hypot(dx, dy)
        nx, ny = -dy / dl, dx / dl
        oc_out.append((ox + nx * 0.42, oy + ny * 0.42))
        oc_in.append((ox - nx * 0.42, oy - ny * 0.42))
    atrium.prism(oc_out + list(reversed(oc_in)), SIDEWALK_Z, FASCIA_BOT_Z + 0.15, 'ochre_wall')
    # Dark-framed tall recessed window cut cleanly into the outer NW ochre curve near ANG=127 deg (ref_06/07!)
    wx_, wy_ = arc_pt(R_ROOF - 5.6, 127.0)
    atrium.box((wx_, wy_, 6.8), (2.4, 0.96, 4.6), 'glazing', a=math.radians(127.0 + 90.0))
    atrium.box((wx_, wy_, 6.8), (2.5, 1.02, 0.10), 'mullion_green', a=math.radians(127.0 + 90.0))

    # Row of 5 tall exposed-concrete cylindrical atrium columns + crisp horizontal concrete tie-beams to ochre drum (ref_06!)
    atrium_cols = [
        (5.4,  26.8),
        (8.4,  20.0),
        (11.3, 13.0),
        (14.0,  5.8),
        (16.4, -1.6),
    ]
    tie_targets = [(1.8, 22.0), (5.2, 17.8), (8.2, 12.2), (10.8, 5.6), (13.4, -1.5)]
    for ci, ((cx_, cy_), (tx_, ty_)) in enumerate(zip(atrium_cols, tie_targets)):
        _add_column(atrium, cx_, cy_, 1.25, FASCIA_BOT_Z + 0.15, r=0.44, has_base=False, has_coffer_halo=False)
        # Bold horizontal rectangular concrete tie-beam bracing each free-standing column back into the ochre drum (ref_06!)
        atrium.rod((cx_, cy_, 4.65), (tx_, ty_, 4.65), 0.42, 'granite1', depth=0.88)

    # 2nd-floor recessed glass gallery & balcony deck starting behind column 3..5 so columns 1 & 2 stand
    # completely free in front of the warm ochre-amber curved inner drum wall just like ref_06!
    atrium.prism([(10.6, 14.2), (17.2, -2.5), (13.8, -4.0), (7.6, 12.8)], 4.85, 5.35, 'granite0')
    for i in range(2, 4):
        p0, p1 = atrium_cols[i], atrium_cols[i + 1]
        atrium.wall(p0, p1, 5.35, 6.25, 0.14, 'mullion_green')
        atrium.wall((p0[0] - 1.8, p0[1] - 0.8), (p1[0] - 1.8, p1[1] - 0.8), 1.25, FASCIA_BOT_Z, 0.12, 'glazing')

    # NNW Open-Air Atrium Concourse Platform & 8-Step Granite Entrance Staircase (ref_06!)
    p_a_e = arc_pt(R_ROOF - 1.2, ANG_ATRIUM_E)
    p_a_w = arc_pt(R_ROOF - 1.2, ANG_ATRIUM_W)
    atrium.prism([
        p_a_w, p_a_e, (22.5, 11.0), (26.5, -18.0), (18.5, -19.0), (14.5, 0.0), (10.5, 2.0), (5.5, 22.0)
    ], ROAD_Z, 1.25, 'paving')
    # Polished dark granite border/stripe bands across the concourse floor (distinct in ref_06!)
    for k in range(6):
        t = 0.08 + k * 0.16
        sx0 = p_a_w[0] + (10.5 - p_a_w[0]) * t
        sy0 = p_a_w[1] + (2.0 - p_a_w[1]) * t
        sx1 = p_a_e[0] + (21.0 - p_a_e[0]) * t
        sy1 = p_a_e[1] + (12.0 - p_a_e[1]) * t
        atrium.rod((sx0, sy0, 1.26), (sx1, sy1, 1.26), 0.72, 'granite_dark', depth=0.03)

    # 8 wide granite entrance steps descending from NNW atrium concourse (Z=1.25m) to curved lakeside road (Z=0.0m)
    for s in range(8):
        z0 = ROAD_Z + s * (1.25 / 8.0)
        z1 = z0 + (1.25 / 8.0)
        r_st = (R_ROOF - 1.0) + (7 - s) * 0.42
        _add_curved_band(atrium, R_ROOF - 1.6, r_st, ANG_ATRIUM_E - 0.5, ANG_ATRIUM_W + 0.5, z0, z1, 14,
                         'granite0' if s % 2 == 0 else 'granite1')

    # East interior banded-granite wall of the NNW atrium + Grand flush interior staircase + 2nd-floor concrete skybridge
    # + iconic curved dark-blue-grey cantilevered balcony projection box on the left wall (ALL visible in ref_06!!)
    e_wall_pts = [arc_pt(R_ROOF - 0.6, ANG_ATRIUM_E), (20.8, 13.5), (25.2, -5.5), (27.8, -18.0)]
    for i in range(len(e_wall_pts) - 1):
        _add_banded_wall_seg(atrium, e_wall_pts[i], e_wall_pts[i + 1], 0.90, 1.25, FASCIA_BOT_Z + 0.15, outward_sign=1.0, seed=9, include_plinth=False)
    # 2nd-floor concrete skybridge spanning cleanly from east wall to west colonnade at Z = 5.10m (ref_06!)
    atrium.box((15.4, 15.2, 5.10), (11.8, 3.0, 0.52), 'granite0', a=math.radians(20.0))
    atrium.box((14.9, 16.6, 5.88), (11.8, 0.16, 1.05), 'granite1', a=math.radians(20.0))
    atrium.box((15.9, 13.8, 5.88), (11.8, 0.16, 1.05), 'granite1', a=math.radians(20.0))
    # Grand open staircase climbing FLUSH along the left (east) wall from concourse up to skybridge (ref_06 left!)
    st_p0 = (17.6, 27.6)
    st_p1 = (19.6, 16.5)
    st_ang = math.atan2(st_p1[1] - st_p0[1], st_p1[0] - st_p0[0])
    # Solid sloped stair waist slab tucked UNDERNEATH the crisp steps so every individual tread reads cleanly!
    atrium.rod((*st_p0, 0.96), (*st_p1, 4.78), 2.15, 'granite1', depth=0.28)
    # Outer metal stair balustrade handrail + vertical balusters
    atrium.rod((st_p0[0] - 1.02, st_p0[1] - 0.18, 2.22), (st_p1[0] - 1.02, st_p1[1] - 0.18, 6.08), 0.08, 'silver', depth=0.10)
    for bp in range(6):
        fb = bp / 5.0
        bx = st_p0[0] - 1.02 + (st_p1[0] - st_p0[0]) * fb
        by = st_p0[1] - 0.18 + (st_p1[1] - st_p0[1]) * fb
        bz = 1.25 + fb * 3.85
        atrium.box((bx, by, bz + 0.50), (0.06, 0.06, 1.00), 'silver')
    for st in range(22):
        f = (st + 0.5) / 22.0
        sx = st_p0[0] + (st_p1[0] - st_p0[0]) * f
        sy = st_p0[1] + (st_p1[1] - st_p0[1]) * f
        sz = 1.25 + f * 3.85
        atrium.box((sx, sy, sz - 0.07), (0.54, 2.15, 0.15), 'granite_dark', a=st_ang)
    # Iconic curved dark-blue-grey cantilevered balcony projection box tucked flush against the left atrium wall (ref_06!)
    atrium.box((19.0, 24.4, 6.55), (1.15, 3.0, 2.05), 'metal', a=math.radians(-10.0))
    _add_column(atrium, 18.45, 24.4, 5.52, 7.58, r=0.58, has_base=False, has_coffer_halo=False)

    # Recessed far SE interior enclosure wall closing the atrium smoothly into the SE circular rotunda (zero sky leak!)
    atrium.wall((17.2, -14.5), (27.2, -16.8), 1.25, FASCIA_BOT_Z + 0.15, 0.65, 'core')
    atrium.wall((17.4, -14.0), (27.0, -16.2), 1.25, 9.8, 0.14, 'glazing')
    for k in range(1, 6):
        f = k / 6.0
        atrium.box((17.4 + (27.0 - 17.4) * f, -14.0 + (-16.2 + 14.0) * f, 5.5), (0.10, 0.18, 8.6), 'mullion_green')

    _tag(atrium.finish(0.012), SURVEY_SV)


def build_calligraphy_stele(model):
    """True-calligraphy dark maroon polished granite monument stele (卧碑) on black granite plinth slab
    directly in front of the 3 radial granite fin piers (ref_04 & ref_05_stele_8k_nw01_full.png):
      - Gilded gold 3D running-script calligraphy「王源興國際會議中心」(right-to-left + left colophon)
      - Engraved 3D English subtitle `WANG YUANXING INTERNATIONAL CONFERENCE CENTER`
      - 100% watertight manifold meshes loaded from blender/modules/wangyuanxing_inscription_v4.json!
    """
    ins = json.loads(Path(__file__).with_name('wangyuanxing_inscription_v4.json').read_text(encoding='utf8'))
    stele = model.part('WYX4_Calligraphy_Stele')

    # Position on the curved lawn verge directly facing 会通北路 in front of the 3 radial fin piers!
    ang_deg = 146.5
    r_stele = R_ROOF + 1.85
    scx, scy = arc_pt(r_stele, ang_deg)
    # Outward normal points radially along ang_deg; tangent (+U = viewer's right when looking AT stele!)
    # Wait: when standing OUTSIDE at r > r_stele looking INWARD (along -radial),
    # viewer's RIGHT is clockwise (-tangent) and viewer's LEFT is CCW (+tangent)!
    # Let's verify: at ang = 146.5 deg (NW):
    #   Outward normal = (-0.834, +0.552) (points NW toward road!)
    #   Standing on road looking SE (inward = (+0.834, -0.552)):
    #     Viewer's RIGHT = SW (toward the grand stairs, larger angle ~158 deg -> CCW tangent (-sin, +cos) = (-0.552, -0.834)!)
    #     Wait: cross(inward, +Z) = (in_y, -in_x, 0) = (-0.552, -0.834, 0) -> points SW (toward stairs)!
    #     YES!! Look at ref_04_nw_oblique_arc.png:
    #       On the stele, `王` is on the RIGHT (closest to the grand stairs!) and `心` + colophon is on the LEFT (closest to the palm tree/ochre drum)!
    #     So +U (right in image) = (-0.552, -0.834) = CCW tangent `(-sin(ang), +cos(ang))`!!
    rad = math.radians(ang_deg)
    nx, ny = math.cos(rad), math.sin(rad)      # Outward toward road (NW)
    rx, ry = -math.sin(rad), math.cos(rad)     # Viewer's RIGHT (SW, toward grand stairs!)
    stele_ang = math.atan2(ry, rx)             # Local X-axis of box aligns with viewer's RIGHT!

    # 1. Jet-black polished granite plinth slab resting on the lawn verge
    stele.box((scx, scy, SIDEWALK_Z + 0.07), (7.60, 2.20, 0.14), 'granite_black', a=stele_ang)
    # Subtle stepped black shadow reveal under the maroon monolith
    stele.box((scx, scy, SIDEWALK_Z + 0.18), (6.55, 1.05, 0.08), 'reveal', a=stele_ang)

    # 2. Sloped-face dark maroon polished granite stele monolith (6.80m wide x 1.32m tall, sloped front face!)
    # Profile in (right_u, out_n, z):
    #   Bottom recessed English bevel: z = 0.22..0.44m, out_n = +0.50 -> +0.47
    #   Main sloped calligraphy face: z = 0.44..1.48m, out_n = +0.47 -> +0.26 (gentle ~11.5 deg backward tilt!)
    #   Top flat polished cap: z = 1.48..1.52m, out_n = +0.26 -> -0.34
    #   Vertical back face: out_n = -0.34
    hw = 3.40
    z_base = SIDEWALK_Z + 0.22
    def stele_sec(u):
        pts_2d = [
            (0.50, z_base),
            (0.47, z_base + 0.22),
            (0.26, z_base + 1.26),
            (0.22, z_base + 1.30),
            (-0.34, z_base + 1.30),
            (-0.34, z_base),
        ]
        return [(scx + rx * u + nx * dn, scy + ry * u + ny * dn, z) for dn, z in pts_2d]

    stele.loft([stele_sec(-hw), stele_sec(hw)], 'maroon_stele')

    # 3. Map the 100% true-calligraphy 3D gilded solid directly onto the sloped front face!
    # Slope vector along front face from (0.47, z_base+0.22) to (0.26, z_base+1.26):
    #   dz = 1.04, dn = -0.21 -> face tangent UP = (dn/L, dz/L), face outward normal = (dz/L, -dn/L)!
    f_len = math.hypot(0.21, 1.04)
    up_n, up_z = -0.21 / f_len, 1.04 / f_len
    fn_n, fn_z = 1.04 / f_len, 0.21 / f_len

    # Center of main calligraphy panel on the sloped front face
    c_n = 0.5 * (0.47 + 0.26)
    c_z = z_base + 0.5 * (0.22 + 1.26)
    cal_w = 5.35          # Width of the 9 calligraphy characters + left colophon across the 6.8m stele
    cal_depth = 0.036     # Crisp proud gilded 3D relief extrusion!

    cal = ins['calligraphy']
    c_verts = []
    for u, d, v in cal['points']:
        # u in [-0.5, 0.5] -> along viewer's RIGHT (rx, ry); v -> along sloped face UP; d in [0,1] -> along face normal!
        su = u * cal_w
        sv = v * cal_w
        sd = -0.004 + d * cal_depth
        dn = c_n + sv * up_n + sd * fn_n
        dz = c_z + sv * up_z + sd * fn_z
        c_verts.append((scx + rx * su + nx * dn, scy + ry * su + ny * dn, dz))
    stele.solid(c_verts, cal['faces'], 'gold_callig')

    # 4. Map the 3D English subtitle onto the lower front bevel (WANG YUANXING INTERNATIONAL CONFERENCE CENTER)
    en_w = 4.65
    en_depth = 0.020
    e_n = 0.486
    e_z = z_base + 0.11
    en = ins['english']
    e_verts = []
    for u, d, v in en['points']:
        su = u * en_w
        sv = v * en_w
        sd = -0.003 + d * en_depth
        dn = e_n + sd
        dz = e_z + sv
        e_verts.append((scx + rx * su + nx * dn, scy + ry * su + ny * dn, dz))
    stele.solid(e_verts, en['faces'], 'gold_callig')

    _tag(stele.finish(0.006), SURVEY_SIGN)


def build_east_south_north_facades(model):
    """Build the 3 straight / chamfered facades with 100% photo-verified window bays, sloped stone sills,
    louver vents, SE open 2-story portico, Zone G blue 3D parapet sign, and the iconic pair of
    sculptural cantilevered exterior staircases (CRIMSON-RED at NE corner & COBALT-BLUE on South facade!)."""
    ins = json.loads(Path(__file__).with_name('wangyuanxing_inscription_v4.json').read_text(encoding='utf8'))

    # 1. EAST FACADE (X = X_EAST, Y = CHAMFER_Y..Y_NE, outward = +X!)
    east = model.part('WYX4_East_Facade')
    # Solid masonry piers & bays along East wall (walking South -> North: p0->p1 = +Y, right-hand normal = +X outward!)
    # Bay layout (Y from -22.6 to +36.0 = 58.6m):
    #   [-22.6 .. -15.2]: SE open 2-story portico transition (covered ground floor + 2nd-floor balcony railing, E_s_17!)
    #   [-15.2 ..  -5.4]: Solid banded-granite acoustic wall bay (9.8m, E_s_17!)
    #   [ -5.4 ..  +0.2]: Recessed 2-story window bay 1 (5.6m)
    #   [ +0.2 ..  +1.1]: Banded granite structural pier (0.9m)
    #   [ +1.1 ..  +6.7]: Recessed 2-story window bay 2 (5.6m)
    #   [ +6.7 ..  +7.6]: Pier (0.9m)
    #   [ +7.6 .. +13.2]: Recessed 2-story window bay 3 (5.6m)
    #   [+13.2 .. +14.1]: Pier (0.9m)
    #   [+14.1 .. +19.7]: Recessed 2-story window bay 4 (5.6m)
    #   [+19.7 .. +24.8]: Solid Zone 'G' service/stair bay with paired louver vents + blue 3D 'G' sign (ref_10!)
    #   [+24.8 .. +30.0]: Recessed 2-story window bay 5 (5.2m)
    #   [+30.0 .. +36.0]: Solid NE corner anchor wall behind crimson-red exterior staircase (ref_09!)

    # Solid bays (full height SIDEWALK_Z .. ROOF_DECK_Z) — NE corner bay expanded to 28.8..Y_NE so red stair clears window bay 5!
    for y0, y1 in [(-15.2, -5.4), (0.2, 1.1), (6.7, 7.6), (13.2, 14.1), (28.8, Y_NE)]:
        _add_banded_wall_seg(east, (X_EAST, y0), (X_EAST, y1), 0.95, SIDEWALK_Z, ROOF_DECK_Z, outward_sign=1.0, seed=int(abs(y0)))

    # Zone G solid bay (Y = 19.7..24.8) with TRUE recessed horizontal louver vent cutouts on Floor 1 & Floor 2 (ref_10!)
    _add_banded_wall_seg(east, (X_EAST, 19.7), (X_EAST, 24.8), 0.95, SIDEWALK_Z, 2.35, outward_sign=1.0, seed=21)
    _add_banded_wall_seg(east, (X_EAST, 19.7), (X_EAST, 24.8), 0.95, 3.20, 8.20, outward_sign=1.0, seed=22, include_plinth=False)
    _add_banded_wall_seg(east, (X_EAST, 19.7), (X_EAST, 24.8), 0.95, 9.05, ROOF_DECK_Z, outward_sign=1.0, seed=23, include_plinth=False)
    for zva, zvb in [(2.35, 3.20), (8.20, 9.05)]:
        for py0, py1 in [(19.7, 20.4), (21.95, 22.55), (24.1, 24.8)]:
            _add_banded_wall_seg(east, (X_EAST, py0), (X_EAST, py1), 0.95, zva, zvb, outward_sign=1.0, seed=24, include_plinth=False)
        for yv0, yv1 in [(20.4, 21.95), (22.55, 24.1)]:
            _add_louver_vent(east, (X_EAST, yv0), (X_EAST, yv1), zva, zvb, outward_sign=1.0)

    # 5 deeply recessed 2-story window bays with 45-deg sloped granite sills (ref_10 & ref_11!)
    for yb0, yb1 in [(-5.4, 0.2), (1.1, 6.7), (7.6, 13.2), (14.1, 19.7), (24.8, 28.8)]:
        # Ground plinth wall below Floor 1 sloped sill
        _add_banded_wall_seg(east, (X_EAST, yb0), (X_EAST, yb1), 0.95, SIDEWALK_Z, 1.05, outward_sign=1.0, seed=2)
        # Floor 1 window (z_sill=1.55, z_head=5.15)
        _add_recessed_window_bay(east, (X_EAST, yb0), (X_EAST, yb1), 1.55, 5.15, recess=0.66, outward_sign=1.0, has_sloped_sill=True, has_clerestory=True)
        # Spandrel band between Floor 1 head & Floor 2 sloped sill
        _add_banded_wall_seg(east, (X_EAST, yb0), (X_EAST, yb1), 0.95, 5.15, 6.00, outward_sign=1.0, seed=5, include_plinth=False)
        # Floor 2 window (z_sill=6.50, z_head=10.35)
        _add_recessed_window_bay(east, (X_EAST, yb0), (X_EAST, yb1), 6.50, 10.35, recess=0.66, outward_sign=1.0, has_sloped_sill=True, has_clerestory=True)
        # Upper frieze above Floor 2 head to roof slab
        _add_banded_wall_seg(east, (X_EAST, yb0), (X_EAST, yb1), 0.95, 10.35, ROOF_DECK_Z, outward_sign=1.0, seed=7, include_plinth=False)

    # SE Open 2-Story Covered Portico & Chamfered Corridor Connector (E_s_17!, Y=-22.6..-15.2 + SE chamfer V0-V1!)
    # Upper spandrel fascia spanning over SE portico
    _add_banded_wall_seg(east, (X_EAST, CHAMFER_Y), (X_EAST, -15.2), 0.95, 9.60, ROOF_DECK_Z, outward_sign=1.0, seed=1, include_plinth=False)
    _add_banded_wall_seg(east, (CHAMFER_X, Y_SOUTH), (X_EAST, CHAMFER_Y), 0.95, 9.60, ROOF_DECK_Z, outward_sign=1.0, seed=2, include_plinth=False)
    # 2nd-floor concrete walkway slab wrapping SE chamfer + stainless steel horizontal-bar balcony railing (E_s_17!)
    east.prism([
        (22.6, Y_SOUTH + 0.3), (X_EAST - 0.25, CHAMFER_Y + 0.2), (X_EAST - 0.25, -15.2),
        (27.5, -15.2), (20.5, -24.5), (20.5, Y_SOUTH + 0.3)
    ], 4.88, 5.45, 'granite0')
    for rz in (5.68, 5.92, 6.16, 6.40):
        east.rod((X_EAST - 0.22, -22.2, rz), (X_EAST - 0.22, -15.3, rz), 0.04, 'silver')
        # Rail returns stop either side of the corridor mouth in #81.
        for t0, t1 in ((0, 0.16), (0.38, 1)):
            east.rod((23.50 + 11.78*t0, -34.65 + 12.15*t0, rz),
                     (23.50 + 11.78*t1, -34.65 + 12.15*t1, rz), 0.04, 'silver')
    for t in (0, 0.08, 0.16, 0.38, 0.46, 0.55, 0.64, 0.73, 0.82, 0.91, 1):
        east.box((23.50 + 11.78*t, -34.65 + 12.15*t, 5.93), (0.065, 0.065, 1.0), 'silver')
    # Only the building-side threshold and the first return, no off-site corridor mesh.
    for j in range(5):
        x = 26.68 + (j - 2) * 0.52
        east.box((x, -31.38 - (j - 2) * 0.52, 5.462), (3.63, 0.71, 0.056),
                 'brick_trim', a=math.pi / 4)
    for x, y in ((25.38, -32.71), (27.98, -30.04)):
        east.wall((x, y), (x+1.48, y-1.48), 4.88, 5.45, 0.22, 'granite0')
        for z in (5.68, 5.92, 6.16, 6.40):
            east.rod((x,y,z), (x+1.48,y-1.48,z), 0.057, 'silver')
        east.box((x+1.48, y-1.48, 5.94), (0.09,0.09,1.02), 'silver')
    east.box((27.42, -32.12, 5.15), (3.67, 2.10, 0.54), 'granite0', a=math.pi / 4)
    for py_ in (-21.5, -19.5, -17.5, -15.5):
        east.box((X_EAST - 0.22, py_, 5.95), (0.06, 0.06, 1.02), 'silver')
    # Square chamfered granite portico columns at SE corner (E_s_17!)
    for px_, py_ in [(X_EAST - 0.55, -22.1), (29.4, -28.6), (CHAMFER_X + 0.55, Y_SOUTH + 0.55)]:
        east.box((px_, py_, 5.05), (0.95, 0.95, 9.55), 'granite0')
    # Curved cylindrical recessed SE rotunda foyer enclosure underneath the circular skylight (eliminates hollow SE void!)
    rx_se, ry_se, r_se = 25.8, -24.0, 5.55
    for i in range(16):
        a0 = math.radians(-115.0 + 185.0 * i / 16.0)
        a1 = math.radians(-115.0 + 185.0 * (i + 1) / 16.0)
        p0 = (rx_se + r_se * math.cos(a0), ry_se + r_se * math.sin(a0))
        p1 = (rx_se + r_se * math.cos(a1), ry_se + r_se * math.sin(a1))
        east.wall(p0, p1, SIDEWALK_Z + 0.16, 9.60, 0.18, 'glazing')
        east.wall((rx_se + (r_se - 0.8) * math.cos(a0), ry_se + (r_se - 0.8) * math.sin(a0)),
                  (rx_se + (r_se - 0.8) * math.cos(a1), ry_se + (r_se - 0.8) * math.sin(a1)),
                  SIDEWALK_Z + 0.16, 9.60, 0.30, 'core')
        east.box((*p0, 4.9), (0.10, 0.14, 9.4), 'mullion_green')
    # Recessed ground-floor glass lobby wall inside SE East portico
    _add_recessed_window_bay(east, (X_EAST - 3.6, -21.5), (X_EAST - 3.6, -15.5), SIDEWALK_Z + 0.16, 4.80,
                             recess=0.35, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=3)

    # 3D BLUE LETTER 'G' sign mounted on the East parapet above the Zone G solid bay (ref_10!)
    g_data = ins['zone_g']
    g_size = 1.65
    g_depth = 0.18
    gy_c, gz_c = 22.25, 11.45
    g_verts = [(X_EAST + 0.03 + d * g_depth, gy_c + u * g_size, gz_c + v * g_size) for u, d, v in g_data['points']]
    east.solid(g_verts, g_data['faces'], 'sign_blue')

    _tag(east.finish(0.012), SURVEY_SV)

    # 2. NORTH-NORTHEAST STRAIGHT/CURVED CONNECTOR WALL (between NNW Atrium East edge ANG_ATRIUM_E and NE corner V7, N_25!)
    north = model.part('WYX4_North_Facade')
    p_n0 = arc_pt(R_ROOF - 0.35, ANG_ATRIUM_E)
    p_n1 = (X_EAST, Y_NE)
    # Outward normal for walking p_n0 (west) -> p_n1 (east) is left-hand = +Y (outward_sign = -1.0!)
    # Solid lower/mid/upper masonry framing 2 ground-floor recessed windows & 1 continuous upper clerestory ribbon (N_25!)
    dnx, dny = p_n1[0] - p_n0[0], p_n1[1] - p_n0[1]
    def npt(f):
        return (p_n0[0] + dnx * f, p_n0[1] + dny * f)
    _add_banded_wall_seg(north, npt(0.0), npt(0.14), 0.95, SIDEWALK_Z, ROOF_DECK_Z, outward_sign=-1.0, seed=4)
    _add_banded_wall_seg(north, npt(0.46), npt(0.54), 0.95, SIDEWALK_Z, 6.20, outward_sign=-1.0, seed=5)
    _add_banded_wall_seg(north, npt(0.84), npt(1.0), 0.95, SIDEWALK_Z, ROOF_DECK_Z, outward_sign=-1.0, seed=6)
    # 2 large deep-recessed ground-floor dark-green multi-pane windows (N_25!)
    for f0, f1 in [(0.14, 0.46), (0.54, 0.84)]:
        _add_banded_wall_seg(north, npt(f0), npt(f1), 0.95, SIDEWALK_Z, 0.90, outward_sign=-1.0, seed=7)
        _add_recessed_window_bay(north, npt(f0), npt(f1), 0.90, 5.45, recess=0.85, outward_sign=-1.0, has_sloped_sill=False, has_clerestory=False, n_panes=4)
        _add_banded_wall_seg(north, npt(f0), npt(f1), 0.95, 5.45, 7.20, outward_sign=-1.0, seed=8, include_plinth=False)
    # Continuous recessed upper clerestory strip window (N_25!)
    _add_recessed_window_bay(north, npt(0.14), npt(0.84), 7.20, 8.65, recess=0.62, outward_sign=-1.0, has_sloped_sill=False, has_clerestory=False, n_panes=8)
    _add_banded_wall_seg(north, npt(0.14), npt(0.84), 0.95, 8.65, ROOF_DECK_Z, outward_sign=-1.0, seed=9, include_plinth=False)
    _tag(north.finish(0.012), SURVEY_SV)

    # 3. SOUTH STRAIGHT FACADE (Y = Y_SOUTH, X = X_SW..CHAMFER_X, outward = -Y!)
    # Walking West (X_SW) -> East (CHAMFER_X) is +X, so right-hand normal (outward_sign=+1.0) points -Y (South)!
    south = model.part('WYX4_South_Facade')
    # Layout along X from -35.5 to +23.2 (58.7m):
    #   [-35.5 .. -33.2]: SW corner solid banded granite prow (2.3m, ref_08!)
    #   [-33.2 .. -29.2]: Tall 2-story stairwell glass curtain window (ref_08!)
    #   [-29.2 .. -17.5]: Solid wall behind sculptural COBALT-BLUE exterior switchback staircase (ref_08!)
    #   [-17.5 .. -12.5]: Recessed 2nd-floor open loggia + ground entry side bay + top ribbon window (ref_12!)
    #   [-12.5 ..  -4.8]: Mid-South DOUBLE-HEIGHT RECESSED ENTRANCE PORCH with ceiling beams, 4 steps & glass doors (ref_12!)
    #   [ -4.8 ..  +2.5]: Fenestrated bay with recessed loggia & upper ribbon window (ref_12!)
    #   [ +2.5 .. +23.2]: Long SE solid banded-granite auditorium acoustic wall with 2 recessed louver vents (SE_12!)

    for x0, x1 in [(X_SW, -33.2), (-29.2, -17.5), (9.2, CHAMFER_X)]:
        _add_banded_wall_seg(south, (x0, Y_SOUTH), (x1, Y_SOUTH), 0.95, SIDEWALK_Z, ROOF_DECK_Z, outward_sign=1.0, seed=int(abs(x0)))
    # SE acoustic wall bay (2.5..9.2) with TRUE recessed horizontal louver vent cutouts (SE_12!)
    _add_banded_wall_seg(south, (2.5, Y_SOUTH), (9.2, Y_SOUTH), 0.95, SIDEWALK_Z, 2.35, outward_sign=1.0, seed=31)
    _add_banded_wall_seg(south, (2.5, Y_SOUTH), (9.2, Y_SOUTH), 0.95, 3.25, 8.20, outward_sign=1.0, seed=32, include_plinth=False)
    _add_banded_wall_seg(south, (2.5, Y_SOUTH), (9.2, Y_SOUTH), 0.95, 9.10, ROOF_DECK_Z, outward_sign=1.0, seed=33, include_plinth=False)
    for zva, zvb in [(2.35, 3.25), (8.20, 9.10)]:
        for px0, px1 in [(2.5, 4.1), (5.8, 6.7), (8.4, 9.2)]:
            _add_banded_wall_seg(south, (px0, Y_SOUTH), (px1, Y_SOUTH), 0.95, zva, zvb, outward_sign=1.0, seed=34, include_plinth=False)
        for xv0, xv1 in [(4.1, 5.8), (6.7, 8.4)]:
            _add_louver_vent(south, (xv0, Y_SOUTH), (xv1, Y_SOUTH), zva, zvb, outward_sign=1.0)

    # SW Corner tall 2-story stairwell window (ref_08!)
    _add_banded_wall_seg(south, (-33.2, Y_SOUTH), (-29.2, Y_SOUTH), 0.95, SIDEWALK_Z, 2.85, outward_sign=1.0, seed=3)
    _add_recessed_window_bay(south, (-33.2, Y_SOUTH), (-29.2, Y_SOUTH), 2.85, 10.25, recess=0.62, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=3)
    _add_banded_wall_seg(south, (-33.2, Y_SOUTH), (-29.2, Y_SOUTH), 0.95, 10.25, ROOF_DECK_Z, outward_sign=1.0, seed=4, include_plinth=False)

    # Mid-South Recessed Double-Height Entrance Porch (X = -12.5 .. -4.8, ref_12!)
    # Recessed back wall & glass doors at Y = Y_SOUTH + 5.2m
    south.box((-8.65, Y_SOUTH + 5.4, 3.60), (8.2, 0.45, 7.0), 'granite1')
    _add_recessed_window_bay(south, (-10.8, Y_SOUTH + 5.1), (-6.5, Y_SOUTH + 5.1), SIDEWALK_Z + 0.52, 4.40,
                             recess=0.28, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=3)
    # Recessed porch ceiling slab & 3 transverse dark ceiling beams (distinct in ref_12!)
    south.box((-8.65, Y_SOUTH + 2.6, 6.75), (8.0, 5.2, 0.45), 'col_white')
    for bx in (-11.0, -8.65, -6.3):
        south.box((bx, Y_SOUTH + 2.6, 6.45), (0.28, 5.1, 0.32), 'granite_dark')
    # 4 granite porch entry steps (ref_12!)
    for st in range(4):
        south.box((-8.65, Y_SOUTH + 0.8 + st * 0.38, SIDEWALK_Z + 0.07 + st * 0.13), (5.2, 1.8 - st * 0.36, 0.13), 'granite0')
    # Upper 3rd-floor ribbon window spanning above the recessed porch (ref_12!)
    _add_banded_wall_seg(south, (-12.5, Y_SOUTH), (-4.8, Y_SOUTH), 0.95, 6.85, 7.75, outward_sign=1.0, seed=5, include_plinth=False)
    _add_recessed_window_bay(south, (-12.5, Y_SOUTH), (-4.8, Y_SOUTH), 7.75, 10.35, recess=0.60, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=5)
    _add_banded_wall_seg(south, (-12.5, Y_SOUTH), (-4.8, Y_SOUTH), 0.95, 10.35, ROOF_DECK_Z, outward_sign=1.0, seed=6, include_plinth=False)

    # Flanking South bays ([-17.5..-12.5] & [-4.8..+2.5]): ground glazing + 2nd-floor open loggia + 3rd-floor ribbon window (ref_12!)
    for xb0, xb1 in [(-17.5, -12.5), (-4.8, 2.5)]:
        _add_recessed_window_bay(south, (xb0 + 0.4, Y_SOUTH), (xb1 - 0.4, Y_SOUTH), SIDEWALK_Z + 0.15, 4.35,
                                 recess=0.80, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=3)
        _add_banded_wall_seg(south, (xb0, Y_SOUTH), (xb1, Y_SOUTH), 0.95, 4.35, 5.45, outward_sign=1.0, seed=8, include_plinth=False)
        # 2nd-floor recessed open loggia slot
        south.box((0.5 * (xb0 + xb1), Y_SOUTH + 1.8, 6.30), (xb1 - xb0, 0.25, 1.85), 'core')
        _add_banded_wall_seg(south, (xb0, Y_SOUTH), (xb1, Y_SOUTH), 0.95, 7.10, 7.75, outward_sign=1.0, seed=9, include_plinth=False)
        _add_recessed_window_bay(south, (xb0 + 0.2, Y_SOUTH), (xb1 - 0.2, Y_SOUTH), 7.75, 10.35,
                                 recess=0.60, outward_sign=1.0, has_sloped_sill=False, has_clerestory=False, n_panes=4)
        _add_banded_wall_seg(south, (xb0, Y_SOUTH), (xb1, Y_SOUTH), 0.95, 10.35, ROOF_DECK_Z, outward_sign=1.0, seed=10, include_plinth=False)

    _tag(south.finish(0.012), SURVEY_SV)

    # 4. ICONIC TWIN SCULPTURAL CANTILEVERED EXTERIOR SWITCHBACK STAIRCASES!
    #    (a) CRIMSON-RED staircase at NE corner (ref_09!) — strictly inside Y=30.0..35.8 solid NE bay!
    #    (b) COBALT-BLUE staircase on SW South facade (ref_08 & ref_12!) — strictly inside X=-28.8..-19.5 solid bay!
    def build_sculptural_stair(name, anchor_xy, rot_z_deg, mat_body, flip_x=1.0):
        """Build the exact sculptural HQU 2-story cantilevered concrete switchback exterior staircase (ref_09!):
          - Central painted concrete shear spine wall with crisp recessed upper relief
          - Lower ascending flight from ground -> curved semicircular mid-landing (Z=3.20m)
          - Upper return flight -> curved upper landing (Z=6.20m), white ribbed soffit underside!
        """
        st = model.part(name)
        ax, ay = anchor_xy
        rad = math.radians(rot_z_deg)
        c, s = math.cos(rad), math.sin(rad)

        def to_w(lx, ly, lz):
            fx = lx * flip_x
            return (ax + fx * c - ly * s, ay + fx * s + ly * c, lz)

        def loc_box(cx, cy, cz, wx, wy, hz, mat):
            p = to_w(cx, cy, cz)
            st.box(p, (wx, wy, hz), mat, a=rad)

        # Central concrete shear spine wall with iconic upper arched cutout (matching ref_09!)
        loc_box(-0.2, 1.55, 2.30, 2.75, 0.36, 4.40, mat_body)
        loc_box(-1.15, 1.55, 5.20, 0.85, 0.36, 1.50, mat_body)
        loc_box(0.75, 1.55, 5.20, 0.85, 0.36, 1.50, mat_body)
        loc_box(-0.2, 1.55, 5.95, 2.75, 0.36, 0.42, mat_body)

        def flight_loft(x0, x1, y_in, y_out, z0, z1, wall_h, mat_w, mat_sof):
            sec0 = [to_w(x0, y_in, z0 - 0.30), to_w(x0, y_out, z0 - 0.30), to_w(x0, y_out, z0), to_w(x0, y_in, z0)]
            sec1 = [to_w(x1, y_in, z1 - 0.30), to_w(x1, y_out, z1 - 0.30), to_w(x1, y_out, z1), to_w(x1, y_in, z1)]
            st.loft([sec0, sec1], mat_sof)
            w0 = [to_w(x0, y_out - 0.24, z0 - 0.32), to_w(x0, y_out + 0.04, z0 - 0.32),
                  to_w(x0, y_out + 0.04, z0 + wall_h), to_w(x0, y_out - 0.24, z0 + wall_h)]
            w1 = [to_w(x1, y_out - 0.24, z1 - 0.32), to_w(x1, y_out + 0.04, z1 - 0.32),
                  to_w(x1, y_out + 0.04, z1 + wall_h), to_w(x1, y_out - 0.24, z1 + wall_h)]
            st.loft([w0, w1], mat_w)
            n_st = 12
            for k in range(n_st):
                f = (k + 0.5) / n_st
                sx = x0 + (x1 - x0) * f
                sz = z0 + (z1 - z0) * f
                loc_box(sx, 0.5 * (y_in + y_out - 0.24), sz, abs(x1 - x0) / n_st + 0.04, abs(y_out - y_in) - 0.22, 0.18, 'granite0')

        def curved_landing(x_base, z_top, r_y=1.55, x_dir=1.0):
            cy_l = 1.55
            segs = 16
            pts_o = []
            for i in range(segs + 1):
                th = -math.pi * 0.5 + math.pi * i / segs
                pts_o.append((x_base + x_dir * r_y * math.cos(th), cy_l + r_y * math.sin(th)))
            w_pts = [to_w(px, py, 0.0)[:2] for px, py in pts_o]
            st.prism(w_pts, z_top - 0.32, z_top, 'col_white')
            # Underside transverse structural soffit ribs (visible in ref_09!)
            for ry_off in (0.75, 1.55, 2.35):
                loc_box(x_base + x_dir * 0.55, ry_off, z_top - 0.42, 1.15, 0.16, 0.22, 'col_white')
            ring_out = [(x_base + x_dir * (r_y + 0.04) * math.cos(-math.pi * 0.5 + math.pi * i / segs),
                         cy_l + (r_y + 0.04) * math.sin(-math.pi * 0.5 + math.pi * i / segs)) for i in range(segs + 1)]
            ring_in = [(x_base + x_dir * (r_y - 0.24) * math.cos(-math.pi * 0.5 + math.pi * i / segs),
                        cy_l + (r_y - 0.24) * math.sin(-math.pi * 0.5 + math.pi * i / segs)) for i in range(segs, -1, -1)]
            w_ring = [to_w(px, py, 0.0)[:2] for px, py in (ring_out + ring_in)]
            st.prism(w_ring, z_top - 0.34, z_top + 1.48, mat_body)

        # Compact 5.2m-long sculptural 2-story switchback stair (matching ref_09 exact proportions & corner alignment!)
        flight_loft(-2.35, 1.05, 1.55, 2.90, SIDEWALK_Z + 0.18, 3.20, 1.44, mat_body, 'col_white')
        loc_box(-2.55, 2.22, 0.90, 0.45, 1.40, 1.60, mat_body)
        curved_landing(1.05, 3.20, r_y=1.45, x_dir=1.0)
        flight_loft(1.05, -1.65, 0.05, 1.40, 3.20, 6.15, 1.42, mat_body, 'col_white')
        curved_landing(-1.65, 6.15, r_y=1.45, x_dir=-1.0)
        flight_loft(-1.65, 1.05, 1.55, 2.90, 6.15, 8.95, 1.42, mat_body, 'col_white')
        curved_landing(1.05, 8.95, r_y=1.45, x_dir=1.0)

        _tag(st.finish(0.014), SURVEY_SV)

    # (a) NE Corner Crimson-Red Staircase flush at NE corner inside Y = 28.8..36.0 solid bay (zero window overlap, ref_09!)
    build_sculptural_stair('WYX4_NE_Red_Staircase', (X_EAST, 33.4), -90.0, 'stair_red', flip_x=-1.0)
    # Low granite concrete entry stoop & recessed service exit doorway tucked directly beneath the NE red landing (ref_09!)
    ne_stoop = model.part('WYX4_NE_Corner_Stoop')
    ne_stoop.box((X_EAST + 0.65, 34.4, SIDEWALK_Z + 0.36), (1.35, 2.30, 0.72), 'granite_dark')
    ne_stoop.box((X_EAST + 0.04, 34.4, SIDEWALK_Z + 1.85), (0.14, 1.45, 2.25), 'mullion_green')
    ne_stoop.box((X_EAST + 0.02, 34.4, SIDEWALK_Z + 1.85), (0.08, 1.28, 2.10), 'glazing')
    _tag(ne_stoop.finish(0.008), SURVEY_SV)
    # (b) SW South Facade Cobalt-Blue Staircase strictly inside X = -28.8..-18.5 solid bay (ref_08 & ref_12!)
    build_sculptural_stair('WYX4_SW_Blue_Staircase', (-23.6, Y_SOUTH), 180.0, 'stair_blue', flip_x=1.0)


def build(palette):
    model = Model('V4_WangYuanxing_Conference', ORIGIN, YAW, palette)
    build_site(model)
    build_roof_and_fascia(model)
    build_west_entrance_and_arc(model)
    build_calligraphy_stele(model)
    build_east_south_north_facades(model)
    return model.col
