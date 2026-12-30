"""Huaqiao University Xiamen Campus West Gate (西门 / 兑山西路主入口) — V4 1:1 parametric solids.

Metres in the gate local frame:
  +X : SW (right wing when facing campus from Duishan West Rd, towards Lin Guangchang)
  -X : NE (left wing when facing campus from Duishan West Rd, towards Fanhua Tech Bldg)
  -Y : NW (outward towards Duishan West Rd)
  +Y : SE (inward into campus along main west avenue)
  +Z : Up from finished road/plaza datum

Origin & yaw match the campus benchmark (-200.0, 228.0, 0.0) / 224.977 deg for 1:1
same-camera comparison with hero_west_east_gates.glb and campus road/tree clearances.
All architectural profiles are derived from 8K street-level panoramas (2017/2021) and
Esri z19 (0.27 m/px) rotated plan measurements; no official construction drawings exist yet.
"""
import math
from hero_geometry_v4 import Model, V, lerp, offset_loop

ORIGIN = (-200.0, 228.0, 0.0)
YAW = 0.785 + math.pi

DECK = 0.14
ROAD_Z = 0.170
DECK_PAVE = 0.202
MONUMENT_Y = 0.0
MONUMENT_W = 8.20
TABLET_W = 6.26
MOTTO_H = 1.66
MOTTO_FACE = 0.76
MOTTO_EDGES = (0, 1/6, 2/6, 4/6, .828, 1)

# Key plan parameters (metres, symmetric across X=0)
INNER_CLEAR_HALF = 11.75
TOWER_X = (12.85, 15.50, 18.20)  # Tier 1 (tall), Tier 2 (med), Tier 3 (low)
TOWER_Y = (0.0, 2.60, 5.20)      # Tight pyramidal stagger along Y (verified vs zoom_back_ne_wing)
REAR_INNER_X = 14.55             # Rear pedestrian passage inner pier P_B (100% front-occluded, ~2.0m clear walk)
OUTER_PIER_X = 25.10             # Tier 4 outermost pier framing the guardhouse portico
GUARD_X0, GUARD_X1 = 18.92, 24.38
GUARD_Y0, GUARD_Y1 = -4.65, 4.65
GUARD_H = 4.10

SURVEY_MAIN = 'DJI batch 2 #163/#172-177 (roof and paving); Baidu 8K SV (2017/2021) + Esri z19 (0.27m/px) estimate; no CAD drawings'
SURVEY_SIGN = 'Official HQU VI Liao Chengzhi calligraphy (hqu.edu.cn/whcc/xmxb.htm & sjxx.htm A-08); watertight 3D vector extrusion'
SURVEY_SITE = 'Project origin (-200,-228) benchmark; real z18/z19 centroid offset documented'


def _tag(ob, status=SURVEY_MAIN):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def _add_rusticated_block(part, cx, cy, z0, z1, wx, wy, seed=0):
    """True chamfered quarry-faced split granite plinth course (1 bold lofted pillow boss per stone,
    no multi-ribbed artifacts) over a recessed dark mortar core."""
    part.box((cx, cy, (z0 + z1) * 0.5), (wx - 0.024, wy - 0.024, z1 - z0), 'joint')
    gap = 0.018
    hz = z1 - z0 - gap
    zb0 = z0 + gap * 0.5
    zb1 = z1 - gap * 0.5
    nx = 2 if wx >= 0.95 else 1
    ny = 2 if wy >= 1.30 else 1
    for ix in range(nx):
        for iy in range(ny):
            bw = (wx - (nx - 1) * gap) / nx
            bd = (wy - (ny - 1) * gap) / ny
            bx = cx - wx * 0.5 + bw * 0.5 + ix * (bw + gap)
            by = cy - wy * 0.5 + bd * 0.5 + iy * (bd + gap)
            # Bold quarry-faced pillow profile: recessed edge -> proud split-face center -> recessed edge
            p_out = 0.026 + 0.008 * (((ix * 3 + iy * 5 + seed) % 3) - 1)
            ch_z = min(0.085, hz * 0.22)
            def rect(hx, hy, z):
                return [(bx - hx, by - hy, z), (bx + hx, by - hy, z),
                        (bx + hx, by + hy, z), (bx - hx, by + hy, z)]
            hx0, hy0 = bw * 0.5, bd * 0.5
            hx1, hy1 = bw * 0.5 + p_out, bd * 0.5 + p_out
            part.loft([
                rect(hx0, hy0, zb0),
                rect(hx1, hy1, zb0 + ch_z),
                rect(hx1, hy1, zb1 - ch_z),
                rect(hx0, hy0, zb1),
            ], 'granite_rough')


def _add_ashlar_beam(part, cx, cy, cz, wx, wy, hz, axis='x', n_horz=5, n_vert=2, seed=0):
    """Build a structural stone beam clad in individual ashlar granite panels over a recessed dark joint core."""
    part.box((cx, cy, cz), (wx - 0.026, wy - 0.026, hz - 0.022), 'joint')
    gap = 0.014
    ph = (hz - (n_vert - 1) * gap) / n_vert
    for iv in range(n_vert):
        pz = cz - hz * 0.5 + ph * 0.5 + iv * (ph + gap)
        if axis == 'x':
            pw = (wx - (n_horz - 1) * gap) / n_horz
            for ih in range(n_horz):
                px = cx - wx * 0.5 + pw * 0.5 + ih * (pw + gap)
                part.box((px, cy, pz), (pw, wy, ph), 'granite%d' % ((ih * 3 + iv * 5 + seed) % 3))
        else:
            pd = (wy - (n_horz - 1) * gap) / n_horz
            for ih in range(n_horz):
                py = cy - wy * 0.5 + pd * 0.5 + ih * (pd + gap)
                part.box((cx, py, pz), (wx, pd, ph), 'granite%d' % ((ih * 3 + iv * 5 + seed) % 3))


def _add_twin_pier(shafts, lamps, x, y, n_courses, wx=1.80, wy=1.82, z_base=DECK, seed=0):
    """Build one HQU West Gate clustered twin-shaft granite pier with chamfered quarry plinth,
    ashlar granite courses with recessed joints, vertical light-slot channel, and dark shadow neck.
    """
    z_toe = z_base + 0.11
    shafts.box((x, y, (z_base + z_toe) * 0.5), (wx - 0.12, wy - 0.12, z_toe - z_base), 'reveal')

    slot_x = 0.25
    slot_y = 0.25
    sub_x = (wx - slot_x) * 0.5
    sub_y = (wy - slot_y) * 0.5
    off_x = (sub_x + slot_x) * 0.5
    off_y = (sub_y + slot_y) * 0.5

    z_rust_top = z_toe + 0.96
    course_h = 0.59
    z_shaft_top = z_rust_top + n_courses * course_h
    z_neck_top = z_shaft_top + 0.34

    shafts.box((x, y, (z_toe + z_shaft_top) * 0.5), (wx - 0.38, wy - 0.38, z_shaft_top - z_toe), 'joint')
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx * off_x, y + sy * off_y
            shafts.box((px, py, (z_toe + z_shaft_top) * 0.5),
                       (sub_x - 0.038, sub_y - 0.038, z_shaft_top - z_toe), 'joint')
            for r in range(2):
                zr0 = z_toe + r * 0.48
                _add_rusticated_block(shafts, px, py, zr0, zr0 + 0.48, sub_x, sub_y, seed + r * 7 + sx + sy)
            for c in range(n_courses):
                zc0 = z_rust_top + c * course_h + 0.009
                zc1 = z_rust_top + (c + 1) * course_h - 0.009
                mat = 'granite%d' % ((c * 5 + (sx + 2) * 3 + (sy + 2) + seed) % 3)
                shafts.box((px, py, (zc0 + zc1) * 0.5), (sub_x, sub_y, zc1 - zc0), mat)

    # Recessed frosted white rectangular linear wall-washer light boxes inside ±X slots (ref_09!)
    if n_courses >= 5:
        for z_l in [z_rust_top + 0.92 + k * 2.15 for k in range(max(1, (n_courses - 2) // 3))]:
            if z_l + 0.38 < z_shaft_top:
                for sx in (-1, 1):
                    lamps.box((x + sx * (wx * 0.5 - 0.13), y, z_l), (0.14, 0.20, 0.46), 'light')

    shafts.box((x, y, (z_shaft_top + z_neck_top) * 0.5), (wx - 0.16, wy - 0.16, z_neck_top - z_shaft_top), 'reveal')
    return z_neck_top


def _add_miter_diamond_ring(part, x_min, x_max, cy, cz, r_out, r_in, mat):
    """Build a crisp, zero-overlap 45°-rotated hollow diamond ring as 4 watertight mitred prisms."""
    pts_o = [(cy, cz + r_out), (cy + r_out, cz), (cy, cz - r_out), (cy - r_out, cz)]
    pts_i = [(cy, cz + r_in),  (cy + r_in, cz),  (cy, cz - r_in),  (cy - r_in, cz)]
    for k in range(4):
        p0, p1 = pts_o[k], pts_o[(k + 1) % 4]
        q0, q1 = pts_i[k], pts_i[(k + 1) % 4]
        sec0 = [(x_min, p0[0], p0[1]), (x_min, p1[0], p1[1]), (x_min, q1[0], q1[1]), (x_min, q0[0], q0[1])]
        sec1 = [(x_max, p0[0], p0[1]), (x_max, p1[0], p1[1]), (x_max, q1[0], q1[1]), (x_max, q0[0], q0[1])]
        part.loft([sec0, sec1], mat)


def _add_hollow_capital(caps, x, y, z0, wx=1.94, wy=2.20, hz=1.74, s_dir=1):
    """Build the iconic HQU West Gate thick-walled hollow square-tunnel capital (镂空回纹方斗冠):
      - ±Y faces: bold heavy-walled square through-tunnel with clean single-step recessed Greek-key surround.
      - ±X faces: crenellated Greek-key fret base + razor-sharp 45° mitred diamond hollow medallion.
    """
    z_mid = z0 + hz * 0.5
    wall_t = 0.42
    slab_t = 0.36
    inner_w = wx - 2.0 * wall_t
    inner_h = hz - 2.0 * slab_t

    caps.box((x, y, z0 + slab_t * 0.5), (wx, wy, slab_t), 'granite0')
    caps.box((x, y, z0 + hz - slab_t * 0.5), (wx, wy, slab_t), 'granite1')
    for sx in (-1, 1):
        caps.box((x + sx * (wx * 0.5 - wall_t * 0.5), y, z_mid), (wall_t, wy, inner_h), 'granite2')

    for sy in (-1, 1):
        yf = y + sy * (wy * 0.5)
        fd = 0.028
        inset = 0.18
        caps.box((x, yf + sy * (fd * 0.5), z0 + hz - inset), (wx - 2.0 * inset, fd, 0.044), 'granite_dark')
        caps.box((x, yf + sy * (fd * 0.5), z0 + inset), (wx - 2.0 * inset, fd, 0.044), 'granite_dark')
        for sx in (-1, 1):
            caps.box((x + sx * (wx * 0.5 - inset), yf + sy * (fd * 0.5), z_mid),
                     (0.044, fd, hz - 2.0 * inset), 'granite_dark')
        for lx in (-0.54, 0.0, 0.54):
            for lz in (z0 + inset, z0 + hz - inset):
                caps.box((x + lx, yf + sy * (fd * 0.5 + 0.008), lz), (0.16, 0.020, 0.12), 'granite1')
        for sx in (-1, 1):
            caps.box((x + sx * (inner_w * 0.5 - 0.028), y + sy * (wy * 0.5 - 0.14), z_mid),
                     (0.056, 0.24, inner_h), 'granite0')
        for sz in (-1, 1):
            caps.box((x, y + sy * (wy * 0.5 - 0.14), z_mid + sz * (inner_h * 0.5 - 0.028)),
                     (inner_w - 0.112, 0.24, 0.056), 'granite0')

    for sx in (-1, 1):
        xf = x + sx * (wx * 0.5)
        caps.box((xf + sx * 0.045, y, z0 + 0.20), (0.09, wy - 0.08, 0.36), 'granite1')
        for sy in (-1, 1):
            caps.box((xf + sx * 0.060, y + sy * (wy * 0.5 - 0.37), z0 + 0.52), (0.12, 0.62, 0.34), 'granite1')
            caps.box((xf + sx * 0.118, y + sy * (wy * 0.5 - 0.37), z0 + 0.42), (0.024, 0.44, 0.046), 'granite_dark')
            caps.box((xf + sx * 0.118, y + sy * (wy * 0.5 - 0.37), z0 + 0.56), (0.024, 0.22, 0.046), 'granite_dark')
        caps.box((xf + sx * 0.092, y, z0 + 0.20), (0.022, wy - 0.32, 0.046), 'granite_dark')

        zc = z0 + 0.98
        xa, xb = sorted((xf, xf + sx * 0.075))
        _add_miter_diamond_ring(caps, xa, xb, y, zc, 0.44, 0.30, 'granite_dark')
        xa2, xb2 = sorted((xf + sx * 0.020, xf + sx * 0.095))
        _add_miter_diamond_ring(caps, xa2, xb2, y, zc, 0.30, 0.22, 'granite0')
        xa3, xb3 = sorted((xf, xf + sx * 0.024))
        _add_miter_diamond_ring(caps, xa3, xb3, y, zc, 0.22, 0.08, 'reveal')
        caps.box((xf + sx * 0.052, y, zc), (0.104, 0.17, 0.17), 'granite1')
        caps.box((xf + sx * 0.102, y, zc), (0.020, 0.095, 0.095), 'reveal')

    caps.box((x, y, z0 + hz + 0.03), (wx + 0.04, wy + 0.04, 0.06), 'granite0')
    # #163 / #176: diagonal inlay with a small concentric key and two fine joints.
    top = z0 + hz + 0.06
    for k, (w, mat) in enumerate(((0.65, 'granite_dark'), (0.51, 'granite0'),
                                  (0.40, 'granite2'), (0.20, 'granite_dark'))):
        caps.box((x, y, top + 0.005 + k * 0.010), (w, w, 0.010), mat, math.pi / 4)
    for sy in (-1, 1):
        for dx in (-0.055, 0.055):
            caps.wall((x + dx, y + sy * 0.45), (x + dx, y + sy * wy / 2),
                      top, top + 0.008, 0.022, 'granite_dark')
    return top + 0.04


def site(model):
    """Gate threshold asphalt aligned strictly to campus.json Duishan West Rd edge (ly=-7.65m),
    jointed granite plaza aprons, flush zebra crossing on Duishan West Rd, and compact forecourt bollards."""
    ground = model.part('WG4_Site_Plaza')
    # Dark asphalt gate threshold strictly within forecourt & portal throat (ly=-7.65..+11.2m),
    # sitting cleanly at ROAD_Z=0.170m above campus_main (0.158m) and flush with Duishan West Rd (0.168m)
    ground.prism([(-29.2, -7.65), (29.2, -7.65), (29.2, 11.2), (-29.2, 11.2)], -0.08, ROAD_Z, 'gate_asphalt')

    # Flush steel wheel-guide tracks embedded across both vehicle lanes under the concertina gates
    for s in (-1, 1):
        ground.box((s * 7.635, 0, ROAD_Z + 0.003), (8.03, 0.62, 0.006), 'granite2')
        for dy in (-0.20, 0.20):
            ground.box((s * 7.635, dy, ROAD_Z + 0.006), (8.03, 0.115, 0.006), 'reveal')
            ground.box((s * 7.635, MONUMENT_Y + dy, ROAD_Z + 0.007), (8.03, 0.055, 0.010), 'steel')

    # Raised granite portal & guardhouse paving aprons on both wings with transverse dark stripe bands (ref_08!)
    for s in (-1, 1):
        x0, x1 = sorted((s * (INNER_CLEAR_HALF - 0.35), s * 29.2))
        ground.prism([(x0, -7.45), (x1, -7.45), (x1, 10.2), (x0, 10.2)], ROAD_Z - 0.02, DECK_PAVE, 'paving')
        for ty in (-6.0, -3.6, -1.2, 1.2, 3.6, 6.0, 8.4):
            ground.box((s * 19.6, ty, DECK_PAVE + 0.005), (14.2, 0.28, 0.010), 'plinth')
        # Subtle longitudinal granite paving joint lines on rear & pedestrian apron
        for jx in (13.6, 15.8, 18.0, 20.6, 23.2, 26.0):
            ground.box((s * jx, 7.6, DECK_PAVE + 0.004), (0.04, 4.8, 0.008), 'joint')
        ground.box((s * (INNER_CLEAR_HALF - 0.25), 1.375, (ROAD_Z + DECK_PAVE) * 0.5 + 0.012),
                   (0.24, 17.65, DECK_PAVE - ROAD_Z + 0.024), 'granite1')

    # Central monument island granite pad (raised cleanly above ROAD_Z=0.170m, keeping monument steps clear!)
    for y0, y1, half in ((-2.1, -.32, 5.0), (-.32, .32, 3.6), (.32, 2.1, 5.0)):
        ground.prism([(-half, y0), (half, y0), (half, y1), (-half, y1)], -0.06, 0.184, 'paving')
    # Inboard lane dividers, transverse speed tables and stepped paving returns.
    for s in (-1, 1):
        for xx, yy in ((14.55, 5.20), (18.20, 5.20), (25.10, 3.75)):
            ground.box((s * xx, yy, DECK_PAVE + 0.009), (2.40, 2.45, 0.018), 'reveal')
            for dx in (-0.54, 0.54):
                ground.rod((s * xx + dx, yy + 1.03, DECK_PAVE + 0.018),
                           (s * xx + dx, yy + 1.03, DECK_PAVE + 0.036), 0.14, 'light', 10)
        for yy in (4.84, 5.55):
            ground.box((s * 21.65, yy, DECK_PAVE + 0.009), (4.50, 0.18, 0.018), 'reveal')
        ground.box((0, s * 1.94, 0.184 + 0.005), (9.6, 0.032, 0.010), 'joint')
        for sy in (-1, 1):
            ground.box((s * 4.88, sy * 1.20, 0.184 + 0.005), (0.15, 1.76, 0.010), 'granite_dark')
    for k in range(-4, 5):
        ground.box((k * 1.08, 1.645, 0.184 + 0.006), (0.018, 0.85, 0.012), 'joint')
    for yy in (2.12, 6.24):
        for j in range(24):
            ground.box((-11.36 + (j + 0.5) * 0.266, yy, ROAD_Z + 0.035),
                       (0.26, 0.32, 0.07), 'safety_black' if j % 3 else 'safety_yellow')
    ground.box((-8.15, 9.2, ROAD_Z + 0.009), (6.40, 0.26, 0.018), 'line_white')
    for x in (-11.45, -8.15, -4.85):
        ground.box((x, 3.12, ROAD_Z + 0.01), (0.085, 5.98, 0.02), 'line_white')
    # Flush white pedestrian zebra crossing aligned right along campus edge of Duishan West Rd (ly=-9.2m, #175/#176!)
    for i in range(-16, 17):
        ground.box((i * 1.02, -9.20, ROAD_Z + 0.012), (0.44, 3.00, 0.012), 'line_white')
    for j in range(6):
        ground.box((0, 3.3 + j * 1.3, ROAD_Z + 0.005), (9.42, 0.025, 0.01), 'joint')
    for xx in (-11.40, -4.86):
        ground.box((xx, 2.36, ROAD_Z + 0.095), (0.43, 3.82, 0.19), 'safety_yellow')
        ground.rod((xx, 4.0, ROAD_Z), (xx, 4.0, 1.05), 0.105, 'metal', 8)
        ground.rod((xx, 7.42, ROAD_Z), (xx, 7.42, 1.05), 0.105, 'metal', 8)
        for k in range(8):
            ground.rod((xx, 4.0 + k*0.43, 1.05), (xx, 4.43 + k*0.43, 1.05),
                       0.092, 'silver' if k % 2 else 'safety_black', 8)
    _tag(ground.finish(), SURVEY_SITE)

    bol = model.part('WG4_Forecourt_Bollards')
    # Compact, realistic forecourt bollards strictly inside ly in [-6.95, -2.55] —
    # stopping cleanly behind Duishan West Rd (ly=-7.65m) and keeping both vehicle lanes 100% open!
    loop_pts = [(-4.45, -2.55), (-4.55, -4.25), (-4.55, -5.85)]
    for k in range(1, 7):
        a = math.pi * k / 7.0
        loop_pts.append((-4.45 * math.cos(a), -5.85 - 1.10 * math.sin(a)))
    loop_pts.extend([(-x, y) for x, y in reversed(loop_pts[:3])])

    def build_bollard_chain(pts):
        for i, (bx, by) in enumerate(pts):
            bol.loft([
                [(bx - 0.14, by - 0.12, ROAD_Z), (bx + 0.14, by - 0.12, ROAD_Z),
                 (bx + 0.14, by + 0.12, ROAD_Z), (bx - 0.14, by + 0.12, ROAD_Z)],
                [(bx - 0.12, by - 0.10, ROAD_Z + 0.14), (bx + 0.12, by - 0.10, ROAD_Z + 0.14),
                 (bx + 0.12, by + 0.10, ROAD_Z + 0.14), (bx - 0.12, by + 0.10, ROAD_Z + 0.14)],
            ], 'safety_yellow')
            bol.box((bx, by, ROAD_Z + 0.21), (0.22, 0.18, 0.14), 'safety_black')
            bol.box((bx, by, ROAD_Z + 0.35), (0.20, 0.16, 0.14), 'safety_yellow')
            bol.box((bx, by, ROAD_Z + 0.48), (0.19, 0.15, 0.12), 'safety_black')
            bol.box((bx, by, ROAD_Z + 0.58), (0.18, 0.14, 0.08), 'safety_yellow')
            if i + 1 < len(pts):
                nx, ny = pts[i + 1]
                for rz in (ROAD_Z + 0.28, ROAD_Z + 0.51):
                    bol.rod((bx, by, rz), (nx, ny, rz), 0.032, 'safety_black')

    build_bollard_chain(loop_pts)
    for s in (-1, 1):
        side_pts = [
            (s * 11.25, -2.55),
            (s * 11.45, -4.20),
            (s * 12.10, -5.65),
            (s * 13.35, -6.65),
            (s * 14.95, -7.05),
        ]
        build_bollard_chain(side_pts)
    _tag(bol.finish(0.008), SURVEY_MAIN)


def _motto_wall(model, bottom, top, sleeve_top):
    """Inboard (+Y) cladding. The photograph reads left to right along local -X."""
    from pathlib import Path
    import json

    record = json.loads(Path(__file__).with_name('west_gate_motto_v4.json').read_text(encoding='utf8'))
    status = 'Ground survey 2026-12-26, rectified photo contours, dimensions scaled from existing tablet'
    face = MONUMENT_Y + MOTTO_FACE
    stone = model.part('WG4_Motto_Stone')
    # Two pairs of vertical joints and one wide, continuous centre panel.
    # The last joint falls between the last two signed characters.
    for i, (a, b) in enumerate(zip(MOTTO_EDGES, MOTTO_EDGES[1:])):
        left = TABLET_W * (0.5 - b) + (0.005 if b < 1 else 0)
        right = TABLET_W * (0.5 - a) - (0.005 if a > 0 else 0)
        stone.box(((left + right) / 2, face - 0.046, top - MOTTO_H / 2),
                  (right - left, 0.092, MOTTO_H), 'motto_stone' + str(i % 2))
    _tag(stone.finish(0.002), status)

    trim = model.part('WG4_Motto_Wings')
    # Dark recessed bed below the four open joints, then a light granite toe.
    trim.box((0, face - 0.196, top - MOTTO_H / 2), (TABLET_W, 0.208, MOTTO_H), 'joint')
    toe_h = top - MOTTO_H - bottom
    trim.box((0, face - 0.177, bottom + toe_h / 2), (TABLET_W, 0.246, toe_h), 'granite2')
    for sign in (-1, 1):
        # The old return ends at y=.57. Keep the gate's pocket open towards the lane.
        for i, (inner, outer) in enumerate(((TABLET_W / 2, 3.864), (3.872, 4.49))):
            trim.box((sign * (inner + outer) / 2, MONUMENT_Y + 0.634, (bottom + sleeve_top) / 2),
                     (outer - inner, 0.128, sleeve_top - bottom), 'granite%d' % i)
        trim.box((sign * 3.868, MONUMENT_Y + .625, (bottom + sleeve_top) / 2),
                 (.008, .108, sleeve_top - bottom), 'joint')
        trim.box((sign * 4.295, MONUMENT_Y + 0.445, (bottom + sleeve_top) / 2),
                 (0.39, 0.25, sleeve_top - bottom), 'granite1')
    _tag(trim.finish(0.003), status)

    groups = record['groups']
    for suffix, subset in (('Gold', groups[:8]), ('Signature', groups[8:12]), ('Seal', groups[12:])):
        part = model.part('WG4_Motto_' + suffix)
        for group in subset:
            # Every base lies flush on one slab, including the recessed seal floor.
            points = [((0.5 - u) * TABLET_W, face + mm * .001, top - v * MOTTO_H)
                      for u, v, mm in group['points']]
            part.solid(points, group['faces'], 'motto_red' if group['label'] == '印' else 'motto_gold')
        ob = _tag(part.finish(), status)
        ob['legend'] = ''.join(g['label'] for g in subset if g['label'] != '印底')


def monument_and_gates(model):
    """Central maroon granite「华侨大学」monument wall rising proud above ashlar-jointed twin stone pocket sleeves,
    jointed granite uplighter plinth, stainless-steel concertina gates, boom barriers, and lane traffic sign post."""
    y = MONUMENT_Y
    wall = model.part('WG4_Monument_Wall')

    # Leave a continuous wheel channel between the front and rear steps.
    # The solid spine stops inside the first concertina wheel on either side.
    for center, depth, lower_width, upper_width in (
            (-0.835, 1.03, 9.24, 8.98), (0.74, 0.84, 9.12, 9.24), (0, 0.64, 7.20, 7.20)):
        wall.box((0, y + center, DECK + .08), (lower_width, depth, .16), 'granite1')
        # The rear nosing projects beyond the lower course and shades its riser.
        if center > 0:
            center, depth = .765, .95
        width = upper_width / 8
        for i in range(8):
            sx = (i - 3.5) * width
            wall.box((sx, y + center, DECK + .22),
                     (width - .008, depth - (.06 if center else 0), .12), 'granite%d' % (i % 2))
            if i < 7:
                wall.box((sx + width / 2, y + center, DECK + .215),
                         (.008, depth - .08, .11), 'joint')

    z0 = DECK + 0.28
    z1_sleeve = z0 + 1.84
    z1_tablet = z0 + 2.00
    wall.box((0.0, y, (z0 + z1_tablet) * 0.5), (TABLET_W, 0.92, z1_tablet - z0), 'tablet')
    wall.box((0.0, y - 0.01, z1_tablet + 0.025), (TABLET_W + 0.04, 0.94, 0.05), 'tablet')
    _motto_wall(model, z0, z1_tablet + 0.05, z1_sleeve)
    for j in range(6):
        xx = (j - 2.5) * 1.02
        wall.rod((xx, y + 0.915, z0), (xx, y + 0.915, z0 + 0.018), 0.23, 'metal', 12)
        wall.rod((xx, y + 0.915, z0 + 0.018), (xx, y + 0.915, z0 + 0.026), 0.15, 'light', 12)

    # Twin Hollow Stone Gate-Pocket Sleeves (门箱石套) with 3 crisp ashlar granite courses (ref_10!)
    sleeve_w = (MONUMENT_W - TABLET_W) * 0.5
    for s in (-1, 1):
        sx_in = s * (TABLET_W * 0.5)
        sx_out = s * (MONUMENT_W * 0.5)
        sx_mid = (sx_in + sx_out) * 0.5
        wall.box((sx_in + s * 0.16, y, (z0 + z1_sleeve) * 0.5), (0.32, 1.10, z1_sleeve - z0), 'joint')
        wall.box((sx_mid, y, z1_sleeve - 0.14), (sleeve_w, 1.14, 0.28), 'granite0')
        # 3 ashlar granite courses on front & rear sleeve cheeks (over dark joint backing)
        cheek_h = (z1_sleeve - z0) - 0.28
        for sy in (-1, 1):
            wall.box((sx_mid, y + sy * 0.44, z0 + cheek_h * 0.5), (sleeve_w - 0.024, 0.21, cheek_h - 0.02), 'joint')
            ch = cheek_h / 3.0
            for ci in range(3):
                cz = z0 + (ci + 0.5) * ch
                wall.box((sx_mid, y + sy * 0.44, cz), (sleeve_w, 0.24, ch - 0.014), 'granite%d' % ((ci + 1) % 3))
        wall.box((sx_in + s * 0.34, y, (z0 + z1_sleeve - 0.28) * 0.5), (0.04, 0.62, (z1_sleeve - z0) - 0.28), 'reveal')
    _tag(wall.finish(0.0015), SURVEY_MAIN)

    model.letters('WG4_Inscription_Gold', (0.0, y - 0.495, z0 + 1.04), 1.12, 1.08, 0.068, 'gold')
    _tag(model.col.objects['WG4_Inscription_Gold'], SURVEY_SIGN)

    lights = model.part('WG4_Monument_Uplights')
    for i in range(6):
        lx = -2.55 + i * 1.02
        lights.rod((lx, y - 0.86, DECK + 0.27), (lx, y - 0.86, DECK + 0.305), 0.20, 'metal', 14)
        lights.rod((lx, y - 0.86, DECK + 0.302), (lx, y - 0.86, DECK + 0.315), 0.14, 'light', 12)
    _tag(lights.finish(), SURVEY_MAIN)

    for s in (-1, 1):
        side = 'ne' if s < 0 else 'sw'
        rails = model.part('WG4_Concertina_' + side)
        links = model.part('WG4_Concertina_Links_' + side)
        x_start = MONUMENT_W * 0.5 - 0.36
        # In #176 the NE gate is parked, the SW gate part extended.
        x_end = 5.05 if s < 0 else 8.45
        steps = 12 if s < 0 else 15
        pitch = (x_end - x_start) / steps
        for k in range(steps + 1):
            gx = s * (x_start + k * pitch)
            for dy in (-0.20, 0.20):
                ty = y + dy
                rails.box((gx, ty, ROAD_Z + 0.83), (0.046, 0.046, 1.44), 'steel')
                rails.box((gx, ty, ROAD_Z + 1.56), (0.078, 0.078, 0.095), 'safety_black')
                if k < steps:
                    for q in (0, 1):
                        for j in range(2):
                            h0 = ROAD_Z + 0.20 + j * 0.60
                            h1 = h0 + 0.62
                            links.rod((gx, ty + 0.035 * (2 * q - 1), h0 if q else h1),
                                      (gx + s * pitch, ty + 0.035 * (2 * q - 1), h1 if q else h0),
                                      0.026, 'steel')
                        links.rod((gx, ty - 0.055, ROAD_Z + 0.50 + q * 0.60),
                                  (gx, ty + 0.055, ROAD_Z + 0.50 + q * 0.60), 0.058, 'metal', 8)
                if k % 2 == 0:
                    rails.rod((gx, ty - 0.04, ROAD_Z + 0.095), (gx, ty + 0.04, ROAD_Z + 0.095), 0.17, 'rubber', 10)
            rails.box((gx, y, ROAD_Z + 1.50), (0.048, 0.44, 0.052), 'steel')
            rails.box((gx, y, ROAD_Z + 1.61), (0.088, 0.48, 0.056), 'safety_black')
            rails.box((gx, y, ROAD_Z + 0.20), (0.068, 0.44, 0.082), 'metal')
        mx = s * (x_end + 0.16)
        rails.box((mx, y, ROAD_Z + 0.81), (0.36, 0.58, 1.50), 'steel')
        rails.box((mx, y - 0.30, ROAD_Z + 1.30), (0.28, 0.04, 0.36), 'reveal')
        rails.box((mx, y, ROAD_Z + 1.59), (0.40, 0.60, 0.075), 'safety_black')
        _tag(rails.finish(), SURVEY_MAIN)
        _tag(links.finish(), SURVEY_MAIN)

    ctrl = model.part('WG4_Access_Control')
    for s in (-1, 1):
        # Boom barrier housing & red/white arm at inner lane edge
        bx = s * (INNER_CLEAR_HALF + 0.12)
        by = 1.95
        ctrl.box((bx, by, DECK + 0.52), (0.36, 0.34, 1.04), 'safety_yellow')
        ctrl.box((bx, by, DECK + 1.06), (0.38, 0.36, 0.06), 'safety_black')
        if s < 0:
            for xx, sign in ((-11.71, 1), (-4.82, -1)):
                ctrl.box((xx, 0.88, 0.72), (0.33, 0.36, 1.20), 'safety_yellow')
                for j in range(9):
                    ctrl.box((xx + sign * (j + 0.5) * 0.34, 0.88, 1.21),
                             (0.34, 0.085, 0.11), 'red' if j % 2 else 'silver')
        ctrl.rod((bx, by, DECK + 0.86), (bx - s * 0.22, by, DECK + 4.35), 0.075, 'silver')
        for bseg in range(4):
            z_b = DECK + 1.35 + bseg * 0.72
            ctrl.rod((bx - s * (0.04 + bseg * 0.045), by, z_b),
                     (bx - s * (0.06 + bseg * 0.045), by, z_b + 0.34), 0.082, 'red')
        # LPR camera pole beside monument wall
        px = s * 5.05
        py = -1.65
        ctrl.rod((px, py, ROAD_Z), (px, py, ROAD_Z + 2.15), 0.085, 'silver', 12)
        ctrl.rod((px, py, ROAD_Z + 2.10), (px + s * 0.45, py - 0.15, ROAD_Z + 2.10), 0.055, 'silver', 8)
        ctrl.box((px + s * 0.42, py - 0.24, ROAD_Z + 2.16), (0.14, 0.32, 0.14), 'silver')
    # Iconic campus speed-limit / no-honking dual circular traffic sign post at SW inner entrance (ref_04/09!)
    sx_p, sy_p = +INNER_CLEAR_HALF + 0.08, -1.55
    ctrl.rod((sx_p, sy_p, DECK), (sx_p, sy_p, DECK + 2.75), 0.065, 'silver', 10)
    for z_disc in (DECK + 1.98, DECK + 2.52):
        ctrl.rod((sx_p, sy_p - 0.05, z_disc), (sx_p, sy_p + 0.01, z_disc), 0.46, 'red', 18)
        ctrl.rod((sx_p, sy_p - 0.058, z_disc), (sx_p, sy_p - 0.042, z_disc), 0.34, 'light', 18)
    _tag(ctrl.finish(0.006), SURVEY_MAIN)


def portal_wing(model, s):
    """Build one symmetrical wing (NE for s=-1, SW for s=+1)."""
    side = 'ne' if s < 0 else 'sw'
    shafts = model.part(f'WG4_{side}_Pier_Shafts')
    caps = model.part(f'WG4_{side}_Hollow_Capitals')
    beams = model.part(f'WG4_{side}_Portal_Beams')
    lamps = model.part(f'WG4_{side}_Slot_Lights')
    guard = model.part(f'WG4_{side}_Guardhouse')
    glaze = model.part(f'WG4_{side}_Guard_Windows')

    x1, x2, x3 = [s * x for x in TOWER_X]
    y1, y2, y3 = TOWER_Y

    # --- 1. TIER 1 (Innermost, TALLEST: 11 smooth courses, H_top ~ 9.85 m) ---
    z_n1 = _add_twin_pier(shafts, lamps, x1, y1, n_courses=11, wx=1.86, wy=1.88, seed=11)
    _add_hollow_capital(caps, x1, y1, z_n1, wx=2.00, wy=2.32, hz=1.78, s_dir=s)

    # --- 2. TIER 2 (Middle symmetric pair at y = +-2.60: 8 smooth courses, H_top ~ 8.00 m) ---
    for sy in (-1, 1):
        z_n2 = _add_twin_pier(shafts, lamps, x2, sy * y2, n_courses=8, wx=1.80, wy=1.82, seed=23 + sy)
        _add_hollow_capital(caps, x2, sy * y2, z_n2, wx=1.96, wy=2.22, hz=1.74, s_dir=s)
    _add_ashlar_beam(beams, x2, 0.0, z_n2 + 0.87, 1.72, 2.0 * y2 - 2.10, 1.56, axis='y', n_horz=4, n_vert=3, seed=21)

    # --- 3. TIER 3 (Outer stepped pair at y = +-5.20: 5 smooth courses, H_top ~ 6.20 m) ---
    for sy in (-1, 1):
        z_n3 = _add_twin_pier(shafts, lamps, x3, sy * y3, n_courses=5, wx=1.74, wy=1.78, seed=37 + sy)
        _add_hollow_capital(caps, x3, sy * y3, z_n3, wx=1.92, wy=2.18, hz=1.70, s_dir=s)
    _add_ashlar_beam(beams, x3, 0.0, z_n3 + 0.85, 1.68, 2.0 * y3 - 2.06, 1.50, axis='y', n_horz=8, n_vert=3, seed=31)

    # Rear covered pedestrian passage flanking pier P_B + ashlar-jointed lintel beam
    x_pb = s * REAR_INNER_X
    z_pb = _add_twin_pier(shafts, lamps, x_pb, +y3, n_courses=5, wx=1.72, wy=1.76, seed=53)
    _add_hollow_capital(caps, x_pb, +y3, z_pb, wx=1.90, wy=2.16, hz=1.70, s_dir=s)
    _add_ashlar_beam(beams, (x_pb + x3) * 0.5, +y3, 3.66, abs(x3 - x_pb) - 0.84, 1.38, 0.88, axis='x', n_horz=3, n_vert=2, seed=55)
    beams.box(((x_pb + x3) * 0.5, +4.25, 3.52), (abs(x3 - x_pb) - 0.72, 1.85, 0.24), 'soffit')

    # --- 4. TIER 4 (Outermost piers framing the outer side of the guardhouse portico) ---
    x4 = s * OUTER_PIER_X
    z_n4f = _add_twin_pier(shafts, lamps, x4, -4.15, n_courses=5, wx=1.74, wy=1.78, seed=71)
    _add_hollow_capital(caps, x4, -4.15, z_n4f, wx=1.92, wy=2.18, hz=1.70, s_dir=s)
    z_n4r = _add_twin_pier(shafts, lamps, x4, +3.75, n_courses=5, wx=1.74, wy=1.78, seed=79)
    _add_hollow_capital(caps, x4, +3.75, z_n4r, wx=1.92, wy=2.18, hz=1.70, s_dir=s)

    # --- 5. FLAT-ROOFED GRANITE GUARDHOUSE & WALK-THROUGH PEDESTRIAN PORTICO (H = 4.10 m) ---
    gx0, gx1 = sorted((s * GUARD_X0, s * GUARD_X1))
    gxc = (gx0 + gx1) * 0.5
    gw = gx1 - gx0

    _add_ashlar_beam(guard, gxc, -4.15, 3.66, gw + 0.16, 0.96, 0.88, axis='x', n_horz=6, n_vert=2, seed=61)
    guard.box((gxc, -2.75, 3.44), (gw + 0.08, 3.00, 0.24), 'soffit')

    roof_outer = [(gx0 - 0.06, -4.62), (gx1 + 0.06, -4.62), (gx1 + 0.06, GUARD_Y1), (gx0 - 0.06, GUARD_Y1)]
    roof_inner = offset_loop(roof_outer, 0.28)
    guard.prism(roof_outer, 3.62, 3.88, 'plinth')
    for i in range(4):
        j = (i + 1) % 4
        guard.prism([roof_outer[i], roof_outer[j], roof_inner[j], roof_inner[i]], 3.88, 4.10, 'granite0')
    roof_cap_o = offset_loop(roof_outer, -0.025)
    roof_cap_i = offset_loop(roof_inner, 0.025)
    for i in range(4):
        j = (i + 1) % 4
        guard.prism([roof_cap_o[i], roof_cap_o[j], roof_cap_i[j], roof_cap_i[i]], 4.10, 4.14, 'zinc')

    def u_to_x(u):
        return s * (GUARD_X0 + u)

    z_rt = DECK + 0.11
    ba, bb = sorted((u_to_x(2.05), u_to_x(5.38)))
    bc, bw_booth = (ba + bb) * 0.5, bb - ba
    y_front_w = -1.65

    pa, pb = sorted((u_to_x(0.14), u_to_x(1.98)))
    pc, pw = (pa + pb) * 0.5, pb - pa
    for z_bar in (DECK + 0.22, DECK + 1.12, DECK + 1.92):
        glaze.box((pc, y_front_w, z_bar), (pw, 0.045, 0.045), 'safety_black')
    for p_i in range(9):
        px = pa + 0.06 + p_i * (pw - 0.12) / 8.0
        glaze.box((px, y_front_w, DECK + 1.07), (0.028, 0.028, 1.72), 'safety_black')

    guard.box((bc, y_front_w, (DECK + z_rt) * 0.5), (bw_booth, 0.36, z_rt - DECK), 'reveal')
    for r in range(2):
        _add_rusticated_block(guard, bc, y_front_w, z_rt + r * 0.48, z_rt + (r + 1) * 0.48, bw_booth, 0.36, 41 + r)
    guard.box((bc, y_front_w, z_rt + 1.00), (bw_booth + 0.04, 0.42, 0.08), 'plinth')
    guard.box((bc, y_front_w, 3.31), (bw_booth, 0.36, 0.66), 'granite0')
    glaze.box((bc, y_front_w + 0.08, 2.14), (bw_booth - 0.16, 0.04, 1.72), 'glazing')
    for zl in (1.30, 2.66, 2.98):
        glaze.box((bc, y_front_w, zl), (bw_booth - 0.06, 0.18, 0.065), 'metal')
    for m_i in range(4):
        mx = ba + 0.10 + m_i * (bw_booth - 0.20) / 3.0
        glaze.box((mx, y_front_w, 2.14), (0.072, 0.18, 1.72), 'metal')

    x_ret = u_to_x(2.05)
    guard.box((x_ret, -0.20, 0.72), (0.34, 2.90, 1.16), 'granite1')
    guard.box((x_ret, -0.20, 3.31), (0.34, 2.90, 0.66), 'granite0')
    glaze.box((x_ret + s * 0.06, -0.20, 2.14), (0.04, 2.66, 1.72), 'glazing')
    for zl in (1.30, 2.98):
        glaze.box((x_ret, -0.20, zl), (0.16, 2.80, 0.065), 'metal')
    for my in (-1.45, -0.20, 1.05):
        glaze.box((x_ret, my, 2.14), (0.16, 0.072, 1.72), 'metal')

    # #176: curved observation window on the campus side, with an open
    # passage under the square outer frame. Keep the front window returns.
    guard.box((bc, -0.15, 1.88), (bw_booth - 0.70, 2.40, 3.40), 'core')
    guard.box((u_to_x(5.26), 0.55, 1.90), (0.34, 4.44, 3.48), 'granite1')
    _add_ashlar_beam(guard, gxc, 4.39, 3.66, gw, 0.48, 0.88,
                     axis='x', n_horz=7, n_vert=2, seed=73)

    def radial(radius, angle):
        return (u_to_x(5.35 - radius * math.cos(angle)), radius * math.sin(angle))

    def curved_strip(r0, r1, a0, a1, bottom, top, mat, part=guard):
        part.prism([radial(r0, a0), radial(r1, a0), radial(r1, a1), radial(r0, a1)],
                   bottom, top, mat)

    for j in range(12):
        a0, a1 = j * math.pi / 24, (j + 1) * math.pi / 24
        for z0, z1, mat in ((DECK, 0.25, 'reveal'), (0.25, 0.72, 'granite1'),
                            (0.73, 1.21, 'granite0'), (1.21, 1.30, 'plinth'),
                            (2.99, 3.62, 'granite1')):
            curved_strip(3.13, 3.43, a0, a1, z0, z1, mat)
        curved_strip(3.26, 3.32, a0, a1, 1.30, 2.99, 'glazing', glaze)
        for z in (1.30, 2.68, 2.96):
            curved_strip(3.22, 3.36, a0, a1, z, z + 0.045, 'metal', glaze)
        if j % 2 == 0:
            glaze.box((*radial(3.30, a0), 2.145), (0.09, 0.09, 1.69), 'metal')
    # Crescent roof light, pale stone curbs and cross-bars over the recessed flat deck.
    for yy in (-2.32, 2.32):
        guard.box((gxc, yy, 4.005), (gw - 0.48, 0.19, 0.25), 'granite1')
    guard.box((u_to_x(4.39), 0, 4.005), (0.19, 8.69, 0.25), 'granite1')
    for j in range(24):
        a0, a1 = (j - 12) * math.pi / 24, (j - 11) * math.pi / 24
        for ri, ro, mat, z in ((3.27, 3.55, 'limestone', 4.27),
                               (3.55, 4.12, 'clerestory', 4.24),
                               (4.12, 4.38, 'granite0', 4.27)):
            curved_strip(ri, ro, a0, a1, 4.15 if mat == 'clerestory' else 3.88, z, mat)
        if j % 2 == 0:
            guard.wall(radial(3.27, a0), radial(4.38, a0), 4.24, 4.30, 0.055, 'silver')
    for yy in (-2.60, -1.20, 1.20, 2.60):
        beams.box((s * 16.69, yy, 4.02), (2.04, 0.32, 0.42), 'granite1')
    beams.box((x2, 0, 4.02), (0.48, 4.80, 0.42), 'granite1')

    _tag(shafts.finish(0.008), SURVEY_MAIN)
    _tag(caps.finish(0.002), SURVEY_MAIN)
    _tag(beams.finish(0.010), SURVEY_MAIN)
    _tag(lamps.finish(0.004), SURVEY_MAIN)
    _tag(guard.finish(0.009), SURVEY_MAIN)
    _tag(glaze.finish(0.005), SURVEY_MAIN)


def build(palette):
    m = Model('V4_West_Gate', ORIGIN, YAW, palette)
    site(m)
    monument_and_gates(m)
    for s in (-1, 1):
        portal_wing(m, s)
    return m.col
