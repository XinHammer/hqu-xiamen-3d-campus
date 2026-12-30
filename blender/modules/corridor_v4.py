"""HQU Xiamen Campus 683m Teaching Corridor V4 (way_991683488 Lakeside Wing-Canopy Corridor
+ Central Red-Tower Teaching Corridor Spine + SE Steel-Truss Skybridge + NW WYX Bridge).
Watertight metre-based closed solids via hero_geometry_v4.py. No rendering in this module.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, TAU, V

ROOT = Path(__file__).resolve().parents[2]

# Exact datum derived from campus.json way_991683488 SW edge:
# Three.js world NW=(-347.09, 37.83) -> SE=(24.45, 270.96), length=438.6222 m
# Blender (bx, by, bz) = (wx, -wz, wy)
P_NW = (-347.09, -37.83)
P_SE = (24.45, -270.96)
LAKESIDE_LEN = math.hypot(P_SE[0] - P_NW[0], P_SE[1] - P_NW[1])
ORIGIN = (P_NW[0], P_NW[1], 0.0)
YAW = math.atan2(P_SE[1] - P_NW[1], P_SE[0] - P_NW[0])  # -0.560384056 rad (-32.10764 deg)

# Surveyed modular coordinates along local +u (NW=0 -> SE=438.62 m)
# 9 rounded granite service towers along way_991683488 (52.5 m module verified on Esri z19 + 8K SV)
LAKESIDE_TOWER_US = [15.0, 67.5, 120.0, 172.5, 225.0, 277.5, 330.0, 382.5, 434.0]
# 8 pairs (= 16 towers) of crimson cylindrical stair towers along central spine (NE = +74.5 m)
# #18: ~290 px vs ~382 px intervals in a 672 px / 106.5 m repeat (1/4-size image).
# Anchor the four group midpoints to the previous Esri baseline. #14 checks the last pair.
SPINE_TOWER_US = [69.5, 115.5, 176.0, 222.0, 282.5, 328.5, 389.0, 435.0]
SPINE_V_CENTER = 74.5
SPINE_TOWER_V_SW = 62.2
SPINE_TOWER_V_NE = 86.8
LANDINGS = [u + (3.0 if i % 2 == 0 else -3.0) for i, u in enumerate(SPINE_TOWER_US)]


# Floor elevations (metres above datum)
Z_FLOORS = (3.95, 7.65, 11.35)


def _world_xz_to_local(wx, wz):
    bx, by = wx, -wz
    dx, dy = bx - ORIGIN[0], by - ORIGIN[1]
    c, s = math.cos(-YAW), math.sin(-YAW)
    return (dx * c - dy * s, dx * s + dy * c)


def _load_osm_outer_local():
    doc = json.loads((ROOT / 'public/data/campus.json').read_text(encoding='utf8'))
    b = next(x for x in doc['buildings'] if x['id'] == 'way_991683488')
    pts = [_world_xz_to_local(p[0], p[1]) for p in b['outer'][:-1]]
    # Ensure CCW winding for upward prism normals
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                for i in range(len(pts)))
    if area2 < 0:
        pts.reverse()
    return pts


def _capsule_ring(uc, vc, half_u, v_back, v_front, r_nose, segs=12):
    """Watertight D-shaped / rounded-lakeside-nose plan loop (CCW) for lakeside granite towers.
    Flat NE back face at v_back, straight side cheeks, semicircular SW lakeside nose centered at v_front + r_nose.
    """
    pts = []
    # NE back corners (from SE back to NW back -> CCW around loop)
    # Wait: let's build strictly CCW:
    # Start at SE back (uc+half_u, v_back), go to NW back (uc-half_u, v_back) -> Wait:
    # Let's check: (+u, +v) -> (-u, +v) -> (-u, vc_nose) -> arc around -v nose -> (+u, vc_nose) -> (+u, +v)
    # Signed area: top edge goes left (from +u to -u at +v), left edge goes down (from +v to -v at -u) -> CCW!
    vc_nose = v_front + r_nose
    pts.append((uc + half_u, v_back))
    pts.append((uc - half_u, v_back))
    # Semicircular SW lakeside nose from angle pi (NW cheek) through -pi/2 (SW apex) to 0 (SE cheek)
    for i in range(segs + 1):
        a = math.pi + math.pi * (i / segs)
        pts.append((uc + r_nose * math.cos(a), vc_nose + r_nose * math.sin(a)))
    return pts


def _cyl_ring(uc, vc, r, segs=20, z=0.0):
    return [(uc + r * math.cos(i * TAU / segs), vc + r * math.sin(i * TAU / segs), z) for i in range(segs)]


def _set_status(ob, status):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def _build_lakeside_osm_footprint(m):
    """Exact OSM way_991683488 pavement plinth + lakeside promenade curb, red-brick stripe & stone bollards."""
    p = m.part('CR4_Lakeside_OSM_Footprint')
    osm_xy = _load_osm_outer_local()
    p.prism(osm_xy, -0.055, 0.14, 'paving')

    # Lakeside promenade edge curb & red-brick tactile accent stripe aligned cleanly to way_991683488 (ref_04/06/08)
    p.box((LAKESIDE_LEN * 0.5, -1.25, 0.045), (LAKESIDE_LEN, 2.50, 0.19), 'granite1')
    p.box((LAKESIDE_LEN * 0.5, -2.15, 0.055), (LAKESIDE_LEN, 0.52, 0.195), 'brick_paving')
    p.box((LAKESIDE_LEN * 0.5, -2.55, 0.040), (LAKESIDE_LEN, 0.30, 0.18), 'granite0')

    # Rhythmic cylindrical stone sidewalk bollards along lakeside edge (ref_04/06/08)
    bollard_segs = 10
    for u in range(4, int(LAKESIDE_LEN), 6):
        r0 = _cyl_ring(u, -0.55, 0.14, bollard_segs, 0.14)
        r1 = _cyl_ring(u, -0.55, 0.13, bollard_segs, 0.66)
        r2 = _cyl_ring(u, -0.55, 0.10, bollard_segs, 0.72)
        p.loft([r0, r1, r2], 'granite1')

    return _set_status(p.finish(bevel=0.0), 'OSM way_991683488 exact plan (<0.001 m); promenade curb from 8K SV')


def _build_lakeside_stone_towers(m):
    """9 monumental capsule-plan Fujian granite service towers with 5-course rusticated plinths,
    smooth ashlar shafts, recessed shadow joints, and 4x(3x3) recessed square punch windows on both flanks."""
    p = m.part('CR4_Lakeside_Stone_Towers')
    half_u = 3.55
    v_back = 7.15
    v_front = 0.25
    r_nose = half_u

    for ut in LAKESIDE_TOWER_US:
        # 5-course rusticated split-face granite plinth (z = 0.14 .. 2.74 m, ref_04/06/08)
        # Segmented into staggered individual split-face granite blocks around the capsule perimeter!
        for ci in range(5):
            z0 = 0.14 + ci * 0.52
            z1 = z0 + 0.45
            # Solid inner plinth core behind mortar joints
            ring_j = _capsule_ring(ut, 0.0, half_u + 0.05, v_back + 0.02, v_front - 0.05, r_nose + 0.05, segs=16)
            p.prism(ring_j, z0, z0 + 0.52, 'joint')
            # Individual staggered rough-split granite blocks along semicircular SW nose (10 blocks per course)
            vc_nose = v_front + r_nose
            n_arc = 10
            shift_a = 0.5 if ci % 2 else 0.0
            for k in range(n_arc):
                a0 = math.pi + math.pi * max(0.0, (k + shift_a - 0.03) / n_arc)
                a1 = math.pi + math.pi * min(1.0, (k + 1.0 + shift_a - 0.06) / n_arc)
                if a1 - a0 < 0.05:
                    continue
                ri = r_nose + 0.04
                ro = r_nose + 0.21
                rm = r_nose + 0.16
                c0, s0 = math.cos(a0), math.sin(a0)
                c1, s1 = math.cos(a1), math.sin(a1)
                quad_i = [(ut + ri * c0, vc_nose + ri * s0), (ut + ri * c1, vc_nose + ri * s1)]
                quad_m = [(ut + rm * c1, vc_nose + rm * s1), (ut + rm * c0, vc_nose + rm * s0)]
                quad_o = [(ut + ro * c1, vc_nose + ro * s1), (ut + ro * c0, vc_nose + ro * s0)]
                b0 = [(x, y, z0) for x, y in quad_i + quad_m]
                b1 = [(x, y, z0 + 0.06) for x, y in quad_i + quad_o]
                b2 = [(x, y, z1 - 0.06) for x, y in quad_i + quad_o]
                b3 = [(x, y, z1) for x, y in quad_i + quad_m]
                p.loft([b0, b1, b2, b3], 'granite_rough')
            # Staggered split-face granite blocks along both straight side cheeks (v = vc_nose .. v_back)
            n_chk = 4
            chk_len = (v_back - vc_nose) / n_chk
            for side in (-1, 1):
                for k in range(n_chk):
                    va = vc_nose + k * chk_len + 0.03
                    vb = vc_nose + (k + 1) * chk_len - 0.03
                    p.box((ut + side * (half_u + 0.11), 0.5 * (va + vb), 0.5 * (z0 + z1)),
                          (0.18, vb - va, z1 - z0), 'granite_rough')

        # Main smooth granite ashlar shaft (z = 2.74 .. 14.62 m — terminates cleanly into canopy soffit, ref_04/06!)
        z_cur = 2.74
        n_courses = 13
        course_h = (14.62 - 2.74) / n_courses
        ring_shaft = _capsule_ring(ut, 0.0, half_u, v_back, v_front, r_nose, segs=16)
        ring_joint = _capsule_ring(ut, 0.0, half_u - 0.045, v_back - 0.04, v_front + 0.045, r_nose - 0.045, segs=16)
        for ci in range(n_courses):
            za = z_cur + ci * course_h
            zb = za + course_h - 0.04
            zc = za + course_h
            mat = 'granite0' if ci % 2 == 0 else 'granite1'
            p.prism(ring_shaft, za, zb, mat)
            if ci < n_courses - 1:
                p.prism(ring_joint, zb, zc, 'joint')

        # Subtle recessed vertical ashlar panel seam ribs along the curved nose (ref_06!)
        vc_nose = v_front + r_nose
        for k in range(1, 8):
            a = math.pi + math.pi * (k / 8.0)
            p.box((ut + (r_nose - 0.01) * math.cos(a), vc_nose + (r_nose - 0.01) * math.sin(a), 8.68),
                  (0.05, 0.05, 11.88), 'joint', a=a)

        # 4 stacked clusters of 3x3 FLUSH deeply recessed square punch windows on BOTH flat side cheeks
        # (Zero protruding waffle pads on curved nose silhouette — verified directly against ref_04/06/08!)
        for side in (-1, 1):
            # Build flush recessed granite window panel along straight cheek (v = 3.10 .. 5.25 m)
            # Only +1.5 cm proud of shaft so zero silhouette bumps, with deep dark reveal backing & crisp stone mullions!
            u_back = ut + side * (half_u - 0.02)
            u_bar = ut + side * (half_u + 0.032)
            for floor_z in (3.15, 6.00, 8.85, 11.70):
                p.box((u_back, 4.18, floor_z + 0.87), (0.064, 1.80, 1.80), 'reveal')
                for row in range(4):
                    rz = floor_z + row * 0.58
                    p.box((u_bar, 4.18, rz), (0.064, 1.94, 0.20), 'granite1')
                for col in range(4):
                    cv = 3.31 + col * 0.58
                    p.box((u_bar, cv, floor_z + 0.87), (0.064, 0.20, 1.94), 'granite1')

    return _set_status(p.finish(bevel=0.015), '8K SV + Esri z19 measured (9 capsule granite towers, 52.5 m pitch)')


def _twin_column_bay_us():
    """All 17 twin-column bay center u coordinates along way_991683488."""
    us = [3.6]  # NW end pair just NW of Tower 0 (15.0 m), verified in ref_08
    for i in range(len(LAKESIDE_TOWER_US) - 1):
        u0, u1 = LAKESIDE_TOWER_US[i], LAKESIDE_TOWER_US[i + 1]
        span = u1 - u0
        us.append(u0 + span * 0.24)
        us.append(u0 + span * 0.76)
    return us


def _arch_bay_us():
    """8 semicircular granite arch centers at exact midpoints between adjacent stone towers."""
    return [0.5 * (LAKESIDE_TOWER_US[i] + LAKESIDE_TOWER_US[i + 1]) for i in range(len(LAKESIDE_TOWER_US) - 1)]


def _build_lakeside_twin_columns(m):
    """17 pairs (= 34) giant metallic-silver columns with grooved granite drum bases, raised stone basins,
    flared mushroom capitals, and cantilevered 2F curved-belly granite viewing balcony boxes."""
    p = m.part('CR4_Lakeside_Twin_Columns')
    bay_us = _twin_column_bay_us()
    v_col, du = 2.57, 2.54
    # The flares must meet the soffit outside the oculus, including on the NW pair.
    assert math.hypot(du, v_col-1.15) > 1.38+1.48
    segs = 22

    for uc in bay_us:
        # Raised rectangular granite curb basin surrounding each twin column pair (ref_05/06)
        p.box((uc, v_col, 0.24), (7.10, 2.75, 0.22), 'granite1')
        # Curb walls around basin
        for sy in (-1.22, 1.22):
            p.box((uc, v_col + sy, 0.45), (7.10, 0.30, 0.24), 'granite0')
        for sx in (-3.40, 3.40):
            p.box((uc + sx, v_col, 0.45), (0.30, 2.14, 0.24), 'granite0')
        # Dark recessed gravel/water basin bed
        p.box((uc, v_col, 0.37), (6.50, 2.14, 0.06), 'basin')

        for s in (-1, 1):
            u_col = uc + s * du
            # Grooved granite drum plinth base (z = 0.38 .. 2.95 m, 5 banded courses, ref_05/06)
            for ci in range(5):
                z0 = 0.38 + ci * 0.51
                z1 = z0 + 0.45
                p.loft([_cyl_ring(u_col, v_col, 0.76, segs, z0),
                        _cyl_ring(u_col, v_col, 0.76, segs, z1)], 'granite1')
                if ci < 4:
                    p.loft([_cyl_ring(u_col, v_col, 0.70, segs, z1),
                            _cyl_ring(u_col, v_col, 0.70, segs, z0 + 0.51)], 'joint')

            # Smooth metallic-silver clad cylindrical column shaft (z = 2.95 .. 12.10 m) with subtle seam rings
            z_levels = [2.87, 5.24, 7.53, 9.82, 12.10]
            for a, b in zip(z_levels, z_levels[1:]):
                p.loft([_cyl_ring(u_col, v_col, 0.63, segs, a),
                        _cyl_ring(u_col, v_col, 0.63, segs, b - 0.035)], 'silver_canopy')
                p.loft([_cyl_ring(u_col, v_col, 0.605, segs, b - 0.035),
                        _cyl_ring(u_col, v_col, 0.605, segs, b)], 'metal')

            # Sleek flared concave mushroom / funnel capital (z = 12.10 .. 14.52 m, smooth 8-step curve!)
            # Top radius 1.38 m flows seamlessly into canopy soffit without clipping circular oculus!
            flare = [
                (12.10, 0.63), (12.55, 0.66), (13.00, 0.72), (13.45, 0.82),
                (13.85, 0.96), (14.15, 1.12), (14.38, 1.26), (14.52, 1.38),
            ]
            p.loft([_cyl_ring(u_col, v_col, rad, segs, zz) for zz, rad in flare], 'silver_canopy')

        # 2F Cantilevered curved-belly granite viewing balcony box nestled between twin columns (ref_06/07)
        # Quarter-cylinder curved bottom on SW side (-v) from z=3.75 up to z=5.45 m, projecting to v=0.35 m
        prof_pts = [
            (v_col + 2.85, 3.75),
            (v_col + 2.85, 5.45),
            (v_col - 1.55, 5.45),
        ]
        # Curved SW belly arc from (v_col-1.55, 5.45) down-back to (v_col-0.25, 3.75)
        n_arc = 7
        for k in range(1, n_arc + 1):
            t = k / n_arc
            ang = math.pi * 0.5 * t
            vv = (v_col - 0.25) - 1.30 * math.cos(ang)
            zz = 5.45 - 1.70 * math.sin(ang)
            prof_pts.append((vv, zz))
        # Loft balcony along u from uc - 1.91 to uc + 1.91 (cleanly engaging inner column faces!)
        s_nw = [(uc - 1.91, vv, zz) for vv, zz in prof_pts]
        s_se = [(uc + 1.91, vv, zz) for vv, zz in prof_pts]
        p.loft([s_nw, s_se], 'granite1')
        # Crisp horizontal stone reveal courses on balcony SW face (ref_06/07!)
        for bz in (4.55, 5.02):
            p.box((uc, v_col - 1.56, bz), (3.82, 0.05, 0.045), 'joint')
        # Stepped coping lip & raised side ear cheeks on balcony parapet (ref_06/07!)
        p.box((uc, v_col - 1.48, 5.58), (3.82, 0.28, 0.22), 'granite0')
        for sx in (-1.74, 1.74):
            p.box((uc + sx, v_col - 0.55, 5.72), (0.34, 2.05, 0.36), 'granite0')
        # Twin stainless lamp/uplight frames inside the granite curb basin (ref_05/06!)
        for sl in (-1.05, 1.05):
            p.box((uc + sl, v_col - 0.65, 1.35), (0.06, 0.06, 1.95), 'steel')
            p.box((uc + sl + 0.32, v_col - 0.65, 1.35), (0.06, 0.06, 1.95), 'steel')
            p.box((uc + sl + 0.16, v_col - 0.65, 2.30), (0.44, 0.18, 0.12), 'metal')

    return _set_status(p.finish(bevel=0.015), '8K SV + ChinaNews photo measured (17 twin-column bays + 2F cantilevered boxes)')


def _build_lakeside_stone_arches(m):
    """8 monumental semicircular granite arch portals at midpoints between stone towers (ref_05/07)."""
    p = m.part('CR4_Lakeside_Stone_Arches')
    v_arch = 2.55
    depth = 1.32
    r_in = 3.05
    r_out = 4.18
    z_spring = 2.72
    n_vous = 16

    for ua in _arch_bay_us():
        # Banded granite impost piers (z = 0.14 .. 2.72 m) with crisp horizontal grooves
        for side in (-1, 1):
            up = ua + side * (r_in + (r_out - r_in) * 0.5)
            pw = r_out - r_in + 0.26
            for ci in range(5):
                z0 = 0.14 + ci * 0.516
                z1 = z0 + 0.45
                p.box((up, v_arch, 0.5 * (z0 + z1)), (pw, depth + 0.20, z1 - z0), 'granite1')
                if ci < 4:
                    p.box((up, v_arch, z1 + 0.033), (pw - 0.08, depth + 0.12, 0.066), 'joint')
            # Impost capital slab
            p.box((up, v_arch, z_spring - 0.06), (pw + 0.14, depth + 0.30, 0.18), 'granite0')

        # 16 watertight voussoir segments forming semicircular granite arch (apex z = 6.90 m)
        for k in range(n_vous):
            a0 = math.pi * (k / n_vous)
            a1 = math.pi * ((k + 1) / n_vous)
            am = 0.5 * (a0 + a1)
            # Subtle 1.5 cm radial bevel gap visual via alternating granite tone
            pts_sw = [
                (ua + r_in * math.cos(a0), v_arch - depth * 0.5, z_spring + r_in * math.sin(a0)),
                (ua + r_out * math.cos(a0), v_arch - depth * 0.5, z_spring + r_out * math.sin(a0)),
                (ua + r_out * math.cos(a1), v_arch - depth * 0.5, z_spring + r_out * math.sin(a1)),
                (ua + r_in * math.cos(a1), v_arch - depth * 0.5, z_spring + r_in * math.sin(a1)),
            ]
            pts_ne = [(x, v_arch + depth * 0.5, z) for x, _, z in pts_sw]
            p.loft([pts_sw, pts_ne], 'granite0' if k % 2 == 0 else 'granite1')
            # Outer arch molding step on SW face
            r_trim_in = r_out - 0.18
            r_trim_out = r_out + 0.08
            tsw = [
                (ua + r_trim_in * math.cos(a0), v_arch - depth * 0.5 - 0.08, z_spring + r_trim_in * math.sin(a0)),
                (ua + r_trim_out * math.cos(a0), v_arch - depth * 0.5 - 0.08, z_spring + r_trim_out * math.sin(a0)),
                (ua + r_trim_out * math.cos(a1), v_arch - depth * 0.5 - 0.08, z_spring + r_trim_out * math.sin(a1)),
                (ua + r_trim_in * math.cos(a1), v_arch - depth * 0.5 - 0.08, z_spring + r_trim_in * math.sin(a1)),
            ]
            tne = [(x, v_arch - depth * 0.5 + 0.02, z) for x, _, z in tsw]
            p.loft([tsw, tne], 'granite2')

    return _set_status(p.finish(bevel=0.015), '8K SV + ChinaNews photo measured (8 semicircular granite arches)')


def _build_lakeside_walkways(m):
    """4-tier continuous open-air gallery behind lakeside colonnade (2F/3F/4F/Roof parapet + 4-bar railings
    + structural concrete colonnade + SE diagonal concrete buttress stair frame)."""
    p = m.part('CR4_Lakeside_Walkways')
    u0, u1 = 1.8, 438.4
    L = u1 - u0
    uc = 0.5 * (u0 + u1)
    v_sw, v_ne = 5.45, 10.65
    vc = 0.5 * (v_sw + v_ne)
    w_deck = v_ne - v_sw

    # Continuous 2F, 3F, 4F walkway slabs & 4F roof cornice slab (ref_04/06/08)
    for zf in Z_FLOORS + (14.85,):
        p.box((uc, vc, zf - 0.24), (L, w_deck, 0.48), 'concrete_grey')
        # Outer SW deep fascia beam with crisp shadow step
        p.box((uc, v_sw + 0.20, zf - 0.36), (L, 0.40, 0.72), 'ashlar0')
        # Inner NE fascia beam
        p.box((uc, v_ne - 0.18, zf - 0.30), (L, 0.36, 0.60), 'concrete_grey')

    # Structural square concrete columns every 5.25 m along both SW and NE edges of walkways
    n_cols = int(round(L / 5.25))
    for i in range(n_cols + 1):
        u_col = u0 + i * (L / n_cols)
        # Skip columns that would sit inside the solid stone towers
        in_tower = any(abs(u_col - ut) < 3.1 for ut in LAKESIDE_TOWER_US)
        if not in_tower:
            p.box((u_col, v_sw + 0.26, 7.55), (0.52, 0.52, 14.85), 'ashlar0')
        p.box((u_col, v_ne - 0.26, 7.55), (0.52, 0.52, 14.85), 'concrete_grey')
        # Transverse ceiling beams under each floor
        if not in_tower:
            for zf in Z_FLOORS + (14.85,):
                p.box((u_col, vc, zf - 0.44), (0.38, w_deck - 0.4, 0.36), 'concrete_grey')

    # Horizontal 4-bar stainless-steel railings along SW & NE edges on 2F, 3F, 4F AND roof edge (ref_04/06/08)
    for zf in Z_FLOORS + (14.85,):
        for side_v in (v_sw + 0.12, v_ne - 0.12):
            # Low concrete curb kickboard
            p.box((uc, side_v, zf + 0.10), (L, 0.16, 0.20), 'concrete_grey')
            # 4 horizontal stainless bars + top handrail
            for dz, thick in ((0.38, 0.035), (0.58, 0.035), (0.78, 0.035), (0.98, 0.035), (1.16, 0.055)):
                p.box((uc, side_v, zf + dz), (L, thick, thick), 'steel')
            # Vertical railing stanchions every 2.625 m
            for i in range(0, n_cols * 2 + 1):
                ur = u0 + i * (L / (n_cols * 2))
                if side_v < vc and any(abs(ur - ut) < 3.4 for ut in LAKESIDE_TOWER_US):
                    continue
                p.box((ur, side_v, zf + 0.68), (0.045, 0.045, 1.00), 'steel')

    # SE End Sloping Triangular Concrete Buttress & Stair Frame (u = 438.4..449.5, ref_04 / pano_03)
    for bv in (5.65, 8.15, 10.45):
        # Diagonal raking concrete buttress beam from (438.4, z=14.6) down to (449.2, z=0.14)
        p.rod((438.4, bv, 14.55), (448.3, bv, 0.14), 0.56, 'ashlar0', sides=4, depth=0.82)
        # Stepped concrete wing wall under raking buttress at lower half (ref_04 right side)
        butt_xy = [(438.4, 0.14), (448.45, 0.14), (444.45, 5.8), (438.4, 5.8)]
        s_a = [(uu, bv - 0.24, zz) for uu, zz in butt_xy]
        s_b = [(uu, bv + 0.24, zz) for uu, zz in butt_xy]
        p.loft([s_a, s_b], 'granite1')
    # Connecting horizontal tie beams & stair flights on SE buttress
    for zf in Z_FLOORS:
        u_reach = 438.4 + (14.55 - zf) / 14.41 * 9.9
        p.box((0.5 * (438.4 + u_reach), 8.05, zf - 0.22), (u_reach - 438.4, 5.1, 0.44), 'concrete_grey')

    return _set_status(p.finish(bevel=0.012), '8K SV measured (4-tier open gallery, 5.25 m bays, 4-bar railings, SE buttress)')


def _build_lakeside_wing_canopy(m):
    """Streamlined 444 m silver-grey curved wing canopy with 17 watertight circular skylight oculi,
    bullnose overhanging SW rim, NW curved steel-frame glazed wing-tip prow, and courtyard skylight bands."""
    p = m.part('CR4_Lakeside_Wing_Canopy')
    bay_us = _twin_column_bay_us()

    # Outer SW nose section (v = -2.25 .. -0.95): sleek overhanging airfoil bullnose fascia!
    nose_prof = [
        (-0.95, 14.52),
        (-1.45, 14.62),
        (-1.92, 14.88),
        (-2.22, 15.22),
        (-2.28, 15.52),
        (-2.08, 15.86),
        (-1.55, 16.12),
        (-0.95, 16.24),
    ]
    # #14/15/16: exposed red deck, paired stripes and independent dark D-shaped
    # crowns. Keep the historically documented silver oculus bays as requested.
    front_spans = []
    cursor = 0.0
    for ut in LAKESIDE_TOWER_US:
        front_spans.append((cursor, ut-3.63))
        cursor = ut+3.63
        outer = _capsule_ring(ut, 0, 3.62, 7.17, .18, 3.62, 24)
        inner = _capsule_ring(ut, 0, 3.45, 7.00, .35, 3.45, 24)
        p.prism(outer, 14.58, 16.22, 'granite0')
        p.prism(inner, 16.22, 16.25, 'roof_well')
        _ring_solid(p, outer, inner, 16.22, 16.54, 'coping')
        p.box((ut, 4.38, 16.28), (.70, .70, .06), 'granite1')
        p.box((ut, 4.38, 16.32), (.51, .51, .02), 'metal')
    front_spans.append((cursor, 440.5))
    for a, b in front_spans:
        p.loft([[(x, v, z) for v,z in nose_prof] for x in (a,b)], 'silver_canopy')
        p.loft([[(x, v, z) for v,z in ((3.25,14.52),(5.45,14.72),(5.45,15.25),
                                       (4.92,15.97),(3.25,16.26))] for x in (a,b)], 'silver_canopy')
    p.box((220.1, 8.90, 14.88), (436.6, 3.40, .06), 'terra_tile')
    for a,b in zip(LAKESIDE_TOWER_US, LAKESIDE_TOWER_US[1:]):
        for k in range(1,9):
            for s in (-.30,.30):
                p.box((a+k*(b-a)/9+s, 8.90, 14.923), (.115, 3.4, .026), 'coping')
        for delta in (-2.35,0,2.35):
            for i in (-1,0,1):
                for j in (-1,0,1):
                    p.box(((a+b)/2+delta+i*.48, 8.90+j*.48, 14.925), (.38,.38,.03), 'coping')

    # Middle oculus strip (v = -0.95 .. 3.25 m, width = 4.20 m, centered at v_mid = 1.15 m —
    # slightly SW of twin columns at v=2.57 so the large glowing circular skylight oculi are
    # unmistakably visible between flared capitals from 会通南路 just like official_chinanews & ref_05!)
    v_lo, v_hi = -0.95, 3.25
    v_mid = 0.5 * (v_lo + v_hi)  # 1.15 m
    z_bot, z_top = 14.52, 16.26
    oc_half_u = 2.25
    r_oc_bot = 1.48
    r_oc_top = 1.72  # dramatic tapered funnel skylight throat visible in ref_05 & official_chinanews!

    for a,b in front_spans:
        cursor = a
        for center in [u for u in bay_us if a<u<b]+[b+oc_half_u]:
            end = center-oc_half_u
            assert end >= cursor
            if end > cursor:
                p.box(((cursor+end)/2, v_mid, (z_bot+z_top)/2),
                      (end-cursor, v_hi-v_lo, z_top-z_bot), 'silver_canopy')
            cursor = center+oc_half_u
    for u_oc in bay_us:
        ua, ub = u_oc-oc_half_u, u_oc+oc_half_u
        # Watertight pierced circular oculus block: exact perimeter walk including ALL 4 rectangle corners
        # (ZERO clipped corner triangles!) paired radially with 16-gon tapered circular aperture!
        hu = 0.5 * (ub - ua)
        hv = 0.5 * (v_hi - v_lo)
        uc = 0.5 * (ua + ub)
        # Walk CCW around rectangle [uc-hu, uc+hu] x [v_mid-hv, v_mid+hv], 4 subdivisions per side = 16 exact points
        outer_ring = []
        for k in range(4):
            t = k / 4.0
            outer_ring.append((uc + hu - 2 * hu * t, v_mid + hv))        # NE edge (+v): SE -> NW
        for k in range(4):
            t = k / 4.0
            outer_ring.append((uc - hu, v_mid + hv - 2 * hv * t))        # NW edge (-u): NE -> SW
        for k in range(4):
            t = k / 4.0
            outer_ring.append((uc - hu + 2 * hu * t, v_mid - hv))        # SW edge (-v): NW -> SE
        for k in range(4):
            t = k / 4.0
            outer_ring.append((uc + hu, v_mid - hv + 2 * hv * t))        # SE edge (+u): SW -> NE
        n_seg = len(outer_ring)
        inner_bot = []
        inner_top = []
        for ox, oy in outer_ring:
            ang = math.atan2(oy - v_mid, ox - uc)
            ca, sa = math.cos(ang), math.sin(ang)
            inner_bot.append((uc + ca * r_oc_bot, v_mid + sa * r_oc_bot))
            inner_top.append((uc + ca * r_oc_top, v_mid + sa * r_oc_top))
        pts = (
            [(x, y, z_bot) for x, y in outer_ring] +
            [(x, y, z_top) for x, y in outer_ring] +
            [(x, y, z_bot) for x, y in inner_bot] +
            [(x, y, z_top) for x, y in inner_top]
        )
        faces = []
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            ob0, ob1 = k, kn
            ot0, ot1 = n_seg + k, n_seg + kn
            ib0, ib1 = 2 * n_seg + k, 2 * n_seg + kn
            it0, it1 = 3 * n_seg + k, 3 * n_seg + kn
            faces.append((ob0, ob1, ot1, ot0))  # outer vertical wall
            faces.append((ot0, ot1, it1, it0))  # top deck
            faces.append((ib0, ib1, ob1, ob0))  # bottom soffit
            faces.append((it0, it1, ib1, ib0))  # inner tapered oculus funnel wall
        p.solid(pts, faces, 'silver_canopy')
        # Subtle skylight trim ring & structural skylight crossbars inside oculus throat (ref_05)
        p.rod((uc - r_oc_top * 0.991, v_mid, z_top - 0.14), (uc + r_oc_top * 0.991, v_mid, z_top - 0.14),
              0.08, 'truss_steel', sides=4, depth=0.12)
        p.rod((uc, v_mid - r_oc_top * 0.991, z_top - 0.14), (uc, v_mid + r_oc_top * 0.991, z_top - 0.14),
              0.08, 'truss_steel', sides=4, depth=0.12)
        ring = [(uc+1.82*math.cos(i*TAU/32),v_mid+1.82*math.sin(i*TAU/32)) for i in range(32)]
        hole = [(uc+1.72*math.cos(i*TAU/32),v_mid+1.72*math.sin(i*TAU/32)) for i in range(32)]
        _ring_solid(p, ring, hole, z_top, z_top+.09, 'coping')

    # SE Rounded Canopy End Cap (u = 440.5 .. 443.2 m, curving gently down at tip, ref_04 / pano_03)
    cap_secs = []
    for t in (0.0, 0.45, 0.85, 1.0):
        u_c = 440.5 + t * 2.6
        dz = -0.35 * t * t
        s_half = 1.0 - 0.25 * t * t
        vm = 4.9
        sec = [
            (u_c, vm - 6.6 * s_half, 14.95 + dz),
            (u_c, vm - 5.2 * s_half, 14.55 + dz),
            (u_c, vm + 5.8 * s_half, 14.65 + dz),
            (u_c, vm + 6.5 * s_half, 15.35 + dz),
            (u_c, vm + 5.2 * s_half, 16.05 + dz),
            (u_c, vm - 4.8 * s_half, 16.20 + dz),
            (u_c, vm - 6.4 * s_half, 15.65 + dz),
        ]
        cap_secs.append(sec)
    p.loft(cap_secs, 'silver_canopy')

    # NW End Dramatic Tapering Open Curved Steel-Trellis Wing-Tip Prow (u = -10.5 .. 0.0 m, ref_08 / pano_05!)
    # Open, light, airy steel-tube trellis (no dark solid underside slab!) matching pano_05 left side!
    n_ribs = 9
    prow_spine_sw = []
    prow_spine_ne = []
    prow_spine_mid = []
    for k in range(n_ribs + 1):
        t = k / n_ribs  # 0 at u=0.0 (canopy root) -> 1 at u=-10.5 (wingtip prow)
        u_r = -10.5 * t
        z_r = 15.55 - 1.65 * (t ** 1.35)
        v_sw_r = -2.15 + 4.8 * (t ** 1.45)
        v_ne_r = 10.85 - 5.4 * (t ** 1.25)
        v_m_r = 0.5 * (v_sw_r + v_ne_r)
        prow_spine_sw.append((u_r, v_sw_r, z_r - 0.14))
        prow_spine_ne.append((u_r, v_ne_r, z_r - 0.10))
        prow_spine_mid.append((u_r, v_m_r, z_r + 0.32 * (1.0 - 0.35 * t)))
        # Curved arched transverse steel rib across prow (4-segment graceful arch!)
        pts_arch = []
        for j in range(5):
            s = j / 4.0
            va = v_sw_r + (v_ne_r - v_sw_r) * s
            za = z_r - 0.12 + 0.44 * math.sin(math.pi * s) * (1.0 - 0.35 * t)
            pts_arch.append((u_r, va, za))
        for j in range(4):
            p.rod(pts_arch[j], pts_arch[j + 1], 0.14, 'truss_steel', sides=4, depth=0.18)
    # NW canopy root collar fairing beam smoothing the transition from bullnose canopy into open steel prow (ref_08!)
    p.rod((0.0, -2.18, 15.48), (0.0, 10.95, 15.55), 0.34, 'silver_canopy', sides=8)
    # Longitudinal prow edge chords & 3 intermediate slim steel purlins (open trellis lattice!)
    for k in range(n_ribs):
        p.rod(prow_spine_sw[k], prow_spine_sw[k + 1], 0.24, 'silver_canopy', sides=8)
        p.rod(prow_spine_ne[k], prow_spine_ne[k + 1], 0.22, 'silver_canopy', sides=8)
        p.rod(prow_spine_mid[k], prow_spine_mid[k + 1], 0.14, 'truss_steel', sides=6)
        for frac in (0.25, 0.75):
            pa = tuple(prow_spine_sw[k][d] * (1 - frac) + prow_spine_ne[k][d] * frac for d in range(3))
            pb = tuple(prow_spine_sw[k + 1][d] * (1 - frac) + prow_spine_ne[k + 1][d] * frac for d in range(3))
            p.rod((pa[0], pa[1], pa[2] + 0.22), (pb[0], pb[1], pb[2] + 0.22), 0.08, 'truss_steel', sides=4)

    return _set_status(p.finish(bevel=0.0), '8K SV + ChinaNews photo measured (444 m wing canopy, 17 oculi, NW steel prow)')


def _ring_solid(p, outer, inner, bottom, top, mat):
    """Two corresponding CCW boundaries. The hole is open through the entire solid."""
    n = len(outer)
    assert n == len(inner)
    verts = [(x, y, z) for z in (bottom, top) for loop in (outer, inner) for x, y in loop]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend([(i, j, 2*n+j, 2*n+i), (n+j, n+i, 3*n+i, 3*n+j),
                      (j, i, n+i, n+j), (2*n+i, 2*n+j, 3*n+j, 3*n+i)])
    p.solid(verts, faces, mat)


def _build_spine_red_towers(m):
    """#14, #15, #18, #30. The slit faces away from the short teaching group along u."""
    p = m.part('CR4_Spine_Red_Towers')
    caps = m.part('CR4_Spine_Recessed_Crowns')
    for index, ut in enumerate(SPINE_TOWER_US):
        sign = 1 if index % 2 else -1
        for side, vt in ((-1, SPINE_TOWER_V_SW), (1, SPINE_TOWER_V_NE)):
            def circle(r):
                return [(x, y) for x, y, _ in _cyl_ring(ut, vt, r, 48)]

            def drum(radius):
                # Cut the 0.72 m light slot into every course, with solid returns to the glazing.
                a = math.asin(0.36 / radius)
                arc = [a + (TAU - 2*a) * j / 40 for j in range(41)]
                loop = [(radius*math.cos(t), radius*math.sin(t)) for t in arc]
                loop += [(3.03, -0.36), (3.03, 0.36)]
                return [(ut + sign*x, vt + sign*y) for x, y in loop]

            p.prism(circle(3.38), 0.0, 1.45, 'tower_base')
            levels = (1.45, 4.1, 8.2, 12.3, 16.4, 18.86)
            for k, (a, b) in enumerate(zip(levels, levels[1:])):
                p.prism(drum(3.38), a, b - .032, 'tower_crimson' if k % 2 else 'tower_fired')
                p.prism(drum(3.356), b - .032, b, 'tower_base')
            p.prism(circle(3.38), 18.86, 20.12, 'tower_crimson')
            # Recessed twelve-light assembly with repeated top-hung sashes.
            def slot(dx, dy, z, w, depth, h, mat):
                caps.box((ut + sign*dx, vt + dy, z), (depth, w, h), mat)
            slot(3.06, 0, 10.155, .72, .06, 17.41, 'reveal')
            for dy in (-.33, .33):
                slot(3.21, dy, 10.155, .06, .24, 17.41, 'silver')
            bay = 17.41 / 12
            for j in range(12):
                z0 = 1.45 + j*bay
                slot(3.21, 0, z0 + .055, .60, .24, .11, 'silver')
                slot(3.13, 0, z0 + bay/2 + .055, .60, .08, bay-.11, 'glazing')
                if j % 3 == 1:
                    for dy in (-.28, .28):
                        caps.rod((ut+sign*3.19, vt+dy, z0+bay), (ut+sign*3.40, vt+dy, z0+.58),
                                 .045, 'silver')
                    slot(3.39, 0, z0+.58, .60, .06, .064, 'silver')
            # #30 shows a red outer lip, ivory inner lining, square dark depressed floor.
            # Match all four corners exactly, using the same angles as the outer ring.
            square = []
            for x, y in circle(1):
                s = 1.98 / max(abs(x-ut), abs(y-vt))
                square.append((ut + (x-ut)*s, vt + (y-vt)*s))
            caps.box((ut, vt, 20.135), (3.96, 3.96, .03), 'roof_well')
            _ring_solid(caps, circle(3.21), square, 20.12, 20.44, 'coping')
            _ring_solid(caps, circle(3.38), circle(3.21), 20.12, 20.61, 'tower_crimson')
            _ring_solid(caps, circle(3.395), circle(3.19), 20.61, 20.69, 'tower_fired')
            _ring_solid(caps, circle(3.21), circle(3.15), 20.44, 20.58, 'limestone')
            for k in range(4):
                a = k*TAU/4
                caps.box((ut+2.56*math.cos(a), vt+2.56*math.sin(a), 20.448),
                         (1.10, .025, .016), 'granite1', a=a)
            if side == 1 and index % 2:
                caps.box((ut+.16, vt-.12, 20.20), (.78, .78, .10), 'granite1', a=.22)
                caps.box((ut+.16, vt-.12, 20.26), (.60, .60, .02), 'zinc', a=.22)
            ang = math.radians(42) * side
            u, v = ut + 3.45*math.cos(ang), vt + 3.45*math.sin(ang)
            caps.rod((u, v, .25), (u, v, 20.15), .105, 'silver', sides=8)
            # Flared tangent from the stair drum to the inner walkway edge.
            for zf in (*Z_FLOORS, 14.85):
                p.box((ut, vt-side*4.20, zf-.22), (3.40, 2.80, .44), 'concrete_grey')
                for du in (-1.61, 1.61):
                    p.box((ut+du, vt-side*4.20, zf+.50), (.12, 2.80, 1.00), 'steel')
    _set_status(caps.finish(), 'DJI #14/18/30: 16 square wells, pale inner ring and terracotta coping')
    return _set_status(p.finish(), 'DJI #15/16/18/30: 8 pairs, alternating axial slit recesses')


def _build_spine_redbrick_podium(m):
    """Central spine 1F red-brick paved concourse, dark terracotta-red brick NE courtyard screen walls
    with grand granite entrance stairs (ref_12), 8 raised terracotta transverse bridge pavilions,
    and clean C/D/E/F/G teaching-building link-bridge interface stubs."""
    p = m.part('CR4_Spine_RedBrick_Podium')

    # Continuous 1F red-brick paved pedestrian concourse with grey granite cross bands (ref_10)
    p.box((252.25, SPINE_V_CENTER, 0.05), (365.3, 16.5, 0.21), 'paving')
    for u_band in range(72, 435, 12):
        p.box((u_band, SPINE_V_CENTER, 0.065), (0.95, 16.4, 0.20), 'granite1')

    # The eight landings are open on the gallery sides. The inlay is in the roof trade.
    for ut in LANDINGS:
        for z in (*Z_FLOORS, 14.85):
            p.box((ut, SPINE_V_CENTER, z-.22), (5.8, 6.60, .44), 'concrete_grey')
        for du in (-2.77, 2.77):
            for dv in (-3.54, 3.54):
                p.box((ut+du, SPINE_V_CENTER+dv, 7.42), (.40, .46, 14.84), 'ashlar0')

    # Dark terracotta-red brick podium screen walls & grand granite entrance staircases
    # facing the 3 wide NE open courtyards (u = 113..179, 219..285, 326..392 m, ref_12_ne_courtyard_spine_c.png!)
    courtyards = [(113.0, 179.0), (219.0, 285.0), (326.0, 392.0)]
    for ua, ub in courtyards:
        um = 0.5 * (ua + ub)
        v_wall = SPINE_V_CENTER + 9.20  # NE podium face at v = 83.7 m
        # 2-story dark terracotta-red brick colonnade screen wall (z = 0.0 .. 6.85 m, ref_12!)
        # Top continuous red-brick entablature lintel beam (z = 5.45 .. 6.85 m)
        p.box((um, v_wall, 6.15), (ub - ua - 9.0, 0.92, 1.40), 'brick_wall')
        # Piers dividing bays + grand central portal opening (width 6.8 m) for granite staircase!
        span_len = ub - ua - 9.0
        n_bays = 7
        bay_w = span_len / n_bays
        for k in range(n_bays + 1):
            uk = um - span_len * 0.5 + k * bay_w
            p.box((uk, v_wall, 2.80), (1.15, 0.96, 5.60), 'brick_wall')
        # Mid-height spandrel beam across non-stair bays (creating crisp square punch windows, ref_12 right!)
        # Bay 3 = central grand stair; Bay 5 = secondary SE courtyard stair (left side in ref_12!)
        for k in range(n_bays):
            if k in (3, 5):
                continue  # Open stair portals!
            uk = um - span_len * 0.5 + (k + 0.5) * bay_w
            p.box((uk, v_wall, 3.30), (bay_w - 1.1, 0.72, 0.72), 'brick_wall')
            if k in (0, 1, 6):
                # 2x2 punch window mullion grid inside outer red-brick bays
                p.box((uk, v_wall, 4.55), (0.42, 0.68, 1.90), 'brick_wall')
                p.box((uk, v_wall, 4.55), (bay_w - 1.1, 0.68, 0.38), 'brick_wall')

        # Grand central NE courtyard granite staircase ascending from ground (v=92.2, z=0) to 2F portal (v=83.2, z=3.95)
        # Bold slightly projecting red-brick central portal surround framing the staircase (ref_12!)
        for du_f in (-3.65, 3.65):
            p.box((um + du_f, v_wall + 0.28, 3.42), (1.28, 0.65, 6.85), 'brick_wall')
        p.box((um, v_wall + 0.28, 6.20), (8.58, 0.65, 1.32), 'brick_wall')
        n_steps = 16
        for si in range(n_steps):
            t = si / n_steps
            sz = (si + 0.5) * (3.95 / n_steps)
            sv = (v_wall + 8.6) - t * 8.6
            p.box((um, sv, sz * 0.5), (5.80, 0.62, sz), 'granite1')
        # Angled concrete stair cheek balustrades on left & right of grand staircase (ref_12!)
        for du_b in (-3.15, 3.15):
            cheek = [
                (um + du_b - 0.25, v_wall + 8.8, 0.0),
                (um + du_b - 0.25, v_wall + 8.8, 1.05),
                (um + du_b - 0.25, v_wall - 0.2, 4.95),
                (um + du_b - 0.25, v_wall - 0.2, 0.0),
            ]
            cheek_r = [(x + 0.50, y, z) for x, y, z in cheek]
            p.loft([cheek, cheek_r], 'ashlar0')
        # Secondary side courtyard staircase aligned cleanly with Bay 5 (SE / left side in ref_12!)
        u_sec = um - span_len * 0.5 + 5.5 * bay_w
        for si in range(14):
            t = si / 14.0
            sz = (si + 0.5) * (3.95 / 14.0)
            sv = (v_wall + 7.6) - t * 7.6
            p.box((u_sec, sv, sz * 0.5), (3.40, 0.60, sz), 'granite1')
        for du_b in (-1.88, 1.88):
            ch_l = [
                (u_sec + du_b - 0.20, v_wall + 7.8, 0.0),
                (u_sec + du_b - 0.20, v_wall + 7.8, 0.98),
                (u_sec + du_b - 0.20, v_wall - 0.2, 4.88),
                (u_sec + du_b - 0.20, v_wall - 0.2, 0.0),
            ]
            p.loft([ch_l, [(x + 0.40, y, z) for x, y, z in ch_l]], 'ashlar0')

    return _set_status(p.finish(bevel=0.015), '8K SV ref_12 + Esri z19 measured (red-brick courtyard screens, stairs & node bridges)')


def _build_spine_open_galleries(m):
    """Paired galleries, open central courts, patterned paving and independent sky frames."""
    p = m.part('CR4_Spine_Open_Galleries')
    roof = m.part('CR4_Spine_Drone_Roof')
    vc = SPINE_V_CENTER
    start, end = LANDINGS[0]-2.9, LANDINGS[-1]+2.9
    mid, length = (start+end)/2, end-start

    for side in (-1, 1):
        v = vc+side*5.05
        for z in (*Z_FLOORS, 14.85):
            p.box((mid, v, z-.23), (length, 3.50, .46), 'concrete_grey')
            for edge in (-1, 1):
                y = v+edge*1.60
                p.box((mid, y, z-.34), (length, .30, .68), 'concrete_grey')
                # Leave the transverse landings open through the railing.
                for a, b in zip(LANDINGS, LANDINGS[1:]):
                    span = b-a-5.80
                    x = (a+b)/2
                    p.box((x, y, z+.09), (span, .14, .18), 'concrete_grey')
                    for dz in (.35, .60, .85, 1.12):
                        p.box((x, y, z+dz), (span, .045, .045), 'steel')
                    count = math.ceil(span/2.30)
                    for j in range(count+1):
                        p.box((x-span/2+j*span/count, y, z+.64), (.04, .04, .98), 'steel')
        roof.box((mid, v, 14.88), (length, 3.5, .06), 'terra_tile')
        for dv in (-1.57, 1.57):
            roof.box((mid, v+dv, 17.53), (length, .36, .54), 'frame_grey')

    # The paired axial roof beams terminate at the landings, clear of the open centre.
    for x in (start,end):
        for s in (-1,1):
            for t in (-1,1):
                p.box((x-.17 if x==end else x+.17,vc+s*5.05+t*1.57,8.63),(.34,.36,17.26),'concrete_grey')
    # Cross-and-key paving in the open landing between each pair, #14/18.
    for u in LANDINGS:
        roof.box((u, vc, 14.88), (5.80, 6.60, .06), 'terra_tile')
        for sign in (-1, 1):
            roof.box((u+sign*2.81, vc, 15.38), (.18, 6.6, .94), 'granite1')
            roof.box((u+sign*.54, vc, 14.926), (.095, 6.60, .032), 'coping')
            roof.box((u, vc+sign*.54, 14.927), (5.42, .095, .034), 'coping')
            for e in (-1, 1):
                roof.box((u+sign*1.58, vc+e*1.06, 14.926), (.095, 1.04, .032), 'coping')
                roof.box((u+sign*1.06, vc+e*1.58, 14.926), (1.14, .095, .032), 'coping')

    for i, (a, b) in enumerate(zip(LANDINGS, LANDINGS[1:])):
        # Short group: seven tiled cells. Long court: seven open structural bays.
        group = i % 2 == 0
        lo, hi = a+2.90, b-2.90
        pitch = (hi-lo)/7
        for j in range(8):
            u = lo+j*pitch
            for side in (-1, 1):
                v = vc+side*5.05
                for s in (-1, 1):
                    p.box((u, v+s*1.57, 8.63), (.34, .36, 17.26), 'concrete_grey')
                    roof.box((u+s*.32, v, 14.925), (.09, 2.98, .03), 'coping')
                roof.box((u, v, 17.53), (.30, 2.78, .48), 'frame_grey')
            if not group:
                # Two fine ties: the drone sees the ground, not a louvred cover.
                roof.box((u, vc, 17.34), (.086, 6.60, .135), 'metal')
        if not group:
            for s in (-1, 1):
                roof.box(((a+b)/2, vc+s*1.57, 17.45), (hi-lo, .075, .085), 'metal')
            for j in (1, 2, 4, 5):
                roof.box((lo+(j+.5)*pitch, vc, .173), (3.45, 3.45, .036), 'brick_paving')
            continue

        # Roof terraces flanking the open galleries. #18: two by seven pavers,
        # each with five isolated ceramic inserts.
        lo, hi = a+3.20, b-3.20
        pitch = (hi-lo)/7
        for side in (-1, 1):
            v = vc+side*11.50
            terrace_begin = len(roof.v)
            for s in (-1, 1):
                y = v+s*2.35
                roof.box(((lo+hi)/2, y, 16.39), (hi-lo, 4.70, .28), 'soffit')
                for k in range(7):
                    x = lo+(k+.5)*pitch
                    tile = 'roof_cream' if (k+i+side*s) % 3 else 'ashlar1'
                    roof.box((x, y, 16.56), (pitch-.02, 4.68, .06), tile)
                    for dx, dy in ((0,0), (-1,-1), (-1,1), (1,-1), (1,1)):
                        roof.box((x+.49*dx, y+.49*dy, 16.607), (.475, .475, .034), 'terra_tile')
            roof.box(((lo+hi)/2, v, 16.61), (hi-lo, .36, .04), 'terra_tile')
            for j in range(8):
                x = lo+j*pitch
                roof.box((x, v, 16.605), (.36, 9.40, .03), 'terra_tile')
                roof.box((x, v, 16.65), (.48, .48, .04), 'coping')
                roof.box((x, v, 16.06), (.34, 9.4, .38), 'frame_grey')
                for e in (-1, 1):
                    roof.box((x, v+e*4.51, 8.01), (.39, .38, 15.72), 'concrete_grey')
                if j < 7:
                    # Under-deck diagonal ties remain visible from the open side.
                    for d in (-1, 1):
                        z = 16.04+d*.065
                        roof.rod((x+.17, v+d*4.45, z), (x+pitch-.17, v-d*4.45, z),
                                 .11, 'truss_steel', depth=.13)
            for e in (-1, 1):
                roof.box(((lo+hi)/2, v+e*4.64, 16.76), (hi-lo, .12, .34), 'granite1')
                roof.box((lo if e<0 else hi, v, 16.76), (.20, 9.40, .34), 'frame_grey')
            # Low single fall, estimated, without tilting the supporting piers.
            for vertex in range(terrace_begin, len(roof.v)):
                x, y, z = roof.v[vertex]
                if z > 16.25:
                    roof.v[vertex] = (x, y, z + .018*(16.2-abs(y-vc)))
            # Slender bowed chord along the inner frame in #18.
            for j in range(7):
                def chord(t):
                    return lo+t*(hi-lo), vc+side*6.65, 17.80+.63*math.sin(math.pi*t)
                roof.rod(chord(j/7), chord((j+1)/7), .105, 'coping', sides=6)
                if j:
                    x, y, z = chord(j/7)
                    roof.rod((x, y, 17.80), (x, y, z), .085, 'silver')
    _set_status(roof.finish(), 'DJI #16/18/30: 8 x 2 x 7 ceramic grids, open centre, narrow ties')
    return _set_status(p.finish(bevel=.012), 'DJI #16/18/30: continuous galleries and eight open landings')


def _b_interface():
    """Mirror admin_tower_v4.b_zone slab offset on the 33 -> 0 west facade, in this datum."""
    doc = json.loads((ROOT / 'public/data/campus.json').read_text(encoding='utf8'))
    way = next(b for b in doc['buildings'] if b['id'] == 'way_530134088')
    a, b = [_world_xz_to_local(*way['outer'][k]) for k in (33, 0)]
    assert len(way['outer']) == 35 and 503 < a[0] < 504 and 439 < b[0] < 440
    slope = (a[0]-b[0])/(a[1]-b[1])
    def face_u(v, setback=.263):
        return a[0]+slope*(v-a[1])-setback*math.hypot(1, slope)
    # Centre the landing in the clear interval between B4 colonnade posts 1 and 2.
    return face_u, a[1]+1.5*(b[1]-a[1])/round(math.dist(a, b)/5.96)


def _build_se_skybridge_plaza(m):
    """DJI #14 & #41: twin open gate frames, continuous three-lane braced crown and stepped court."""
    p = m.part('CR4_SE_Skybridge_Plaza')
    steel = m.part('CR4_SE_Truss')
    landing = m.part('CR4_SE_B4_Landing')
    face, centre = _b_interface()
    u_c_port, u_b_port = 443.5, 487.6
    v_br, w_br = 77.11, 5.0
    start, finish = LANDINGS[-1]+2.9, 491.85
    z_deck = Z_FLOORS[1]
    def deck(u):
        return z_deck+(8.942-z_deck)*(u-start)/(finish-start)
    def crown(u):
        t = (u-start)/(finish-start)
        return deck(u)+3.26+.24*math.sin(math.pi*t)
    for up in (u_c_port, u_b_port):
        # The bridge is visible through the portals in plan: no solid top slab.
        for side in (-1, 1):
            y = v_br+side*2.93
            p.box((up, y, 6.90), (3.96, .76, 13.8), 'granite0')
            p.box((up, y, 13.92), (3.96, .76, .24), 'roof_well')
        for du in (-1.84, 1.84):
            p.box((up+du, v_br, 13.76), (.28, 6.62, .56), 'granite1')
            p.box((up+du, v_br, 14.095), (.33, 6.65, .11), 'coping')
        # Tall stepped stone returns on plaza side.
        p.box((up, v_br+4.68, 6.4), (3.96, 2.74, 12.8), 'ashlar1')
        p.box((up, v_br+4.68, 12.85), (3.54, 2.34, .10), 'roof_well')
        for gz in (2.2, 6.0, 9.8):
            p.box((up, v_br+6.08, gz), (3.50, .06, 2.85), 'clerestory')
            for dz in (-1.42, -.48, .48, 1.42):
                p.box((up, v_br+6.14, gz+dz), (3.60, .06, .10), 'granite1')
            for du in (-1.75, -.875, 0, .875, 1.75):
                p.box((up+du, v_br+6.14, gz), (.10, .06, 2.74), 'granite1')

    # Continuous walk surface, from the 3F landing to B4 slab top. Split at frame axes.
    stations = [start, (start+u_c_port)/2]
    stations += [u_c_port+(u_b_port-u_c_port)*k/10 for k in range(11)]
    stations += [(finish+u_b_port)/2, finish]
    left, right = v_br-w_br/2, v_br+w_br/2
    xy = [(start,left), (finish,left), (finish,right), (start,right)]
    steel.prism(xy, [deck(x)-.37 for x,y in xy], [deck(x) for x,y in xy], 'frame_grey')
    for j, u in enumerate(stations):
        z = crown(u)
        steel.box((u, v_br, deck(u)-.47), (.24, w_br, .20), 'truss_steel')
        steel.box((u, v_br, z), (.13, w_br, .14), 'bridge_white')
        for side in (-1, 1):
            y = v_br+side*2.40
            steel.box((u, y, (deck(u)+z)/2), (.14, .14, z-deck(u)), 'bridge_white')
            steel.rod((u,y,z), (u,v_br,z+.27), .13, 'bridge_white')
        if u == finish:
            break
        b = stations[j+1]
        for side in (-1, 1):
            y = v_br+side*2.40
            steel.rod((u,y,deck(u)), (b,y,deck(b)), .18, 'bridge_white', depth=.22)
            steel.rod((u,y,z), (b,y,crown(b)), .19, 'bridge_white', depth=.20)
            a1,b1 = (u,b) if j%2 else (b,u)
            steel.rod((a1,y,deck(a1)), (b1,y,crown(b1)), .14, 'bridge_white')
            for dz in (.34,.61,.88,1.15):
                steel.rod((u,y-side*.15,deck(u)+dz), (b,y-side*.15,deck(b)+dz), .048, 'steel')
        # Raised ridge and X diagonals split at the ridge. Offset the two families vertically.
        for side in (-1, 1):
            for d in (-1, 1):
                x, x2 = (u,b) if d==side else (b,u)
                steel.rod((x,v_br+side*2.4,crown(x)+.065*d),
                          ((x+x2)/2,v_br,(z+crown(b))/2+.27+.065*d), .13, 'bridge_white')
            y = v_br+side*.82
            steel.rod((u,y,z+.17), (b,y,crown(b)+.17), .068, 'bridge_white')
        steel.rod((u,v_br,z+.27), (b,v_br,crown(b)+.27), .095, 'bridge_white')

    # B terrace tapers between existing columns and finishes flush with the diagonal slab.
    # Only the deck touches B4. Stop the rails short of the protruding column faces.
    low, high = centre-1.68, centre+1.68
    landing.prism([(finish,left), (face(low),low), (face(high),high), (finish,right)],
                  8.535, 8.942, 'granite1')
    for y0,y1 in ((left,low), (right,high)):
        end = face(y1,.52)
        for dz in (.34,.61,.88,1.15):
            landing.rod((finish,y0,8.942+dz), (end,y1,8.942+dz), .05, 'steel')
        for t in (.33,.66,1):
            landing.box((finish+t*(end-finish), y0+t*(y1-y0), 9.52), (.075,.075,1.16), 'silver')
    _set_status(landing.finish(), 'way_530134088 [33:0], B4 slab offset .263, top 8.942 m')
    _set_status(steel.finish(), 'DJI #14/41: 2 + 10 + 2 roof truss bays and sloped 3F deck')

    # 3. Dark Terracotta-Red Brick Perforated Screen Wall under the Skybridge (ref_01 & ref_02!)
    v_red = v_br - .90
    # Upper continuous red-brick spandrel wall under skybridge (z = 4.65 .. 6.45 m)
    p.box((460.0, v_red, 5.55), (39.0, 0.85, 1.80), 'brick_wall')
    # Solid lower red-brick wall on SE wing + open wide underpass bay at u=468..475 (ref_01 left!)
    p.box((476.8, v_red, 2.35), (5.5, 0.85, 4.70), 'brick_wall')
    # Perforated mid-section (u = 447.5 .. 468.5) with 6 pairs of crisp 2x2 stacked square openings (ref_01!)
    p.box((458.0, v_red, 1.10), (21.0, 0.85, 2.20), 'brick_wall')
    p.box((458.0, v_red, 3.42), (21.0, 0.85, 0.34), 'brick_wall')
    for k in range(8):
        up = 447.8 + k * 2.90
        p.box((up, v_red, 3.45), (0.64, 0.88, 2.50), 'brick_wall')
    # NW pass-through portal pier framing staircase landing (ref_02)
    p.box((443.5, v_red, 2.35), (3.0, 0.85, 4.70), 'brick_wall')

    # Cap the screen with an inclined lintel following the bridge soffit.
    top = [(440.50,v_red-.425),(479.50,v_red-.425),(479.50,v_red+.425),(440.50,v_red+.425)]
    p.prism(top, 6.45, [deck(x)-.57 for x,y in top], 'brick_wall')
    # #14: three nested right-angled flights and two deep landings, clear of both portals.
    # Recess the NW upper corner as on the orthophoto. No solid box pokes through the treads.
    x0, y0 = 445.55, v_red+.46
    z = .155
    for stage, (x1, y1, count, tread) in enumerate(((480.6,95.30,6,.40),
                                                    (474.4,91.75,8,.38),
                                                    (466.3,86.65,10,.38))):
        for j in range(count):
            x, y = x1-j*tread, y1-j*tread
            notch = max(0, min(4.3, y-91.00))
            loop = [(x0,y0),(x,y0),(x,y),(x0+notch,y)]
            if notch:
                loop += [(x0+notch,y-notch),(x0,y-notch)]
            next_z = z+(4.15-.155)/24
            p.prism(loop, z, next_z, 'granite0' if j%2 else 'granite1')
            if j%2 == 1:
                for u in range(450, int(x)-1, 6):
                    p.box((u,y+.026,(z+next_z)/2), (.34,.052,.095), 'light')
            z = next_z
    p.box((463.075, (y0+91.00)/2, .0775), (35.05, 91.00-y0, .155), 'granite2')
    p.box((465.225,93.15,.0775), (30.75,4.30,.155), 'granite2')
    return _set_status(p.finish(bevel=.012), 'DJI #14/41/43: stepped stone plaza and open portal frames')


def _build_nw_wyx_bridge(m):
    """NW Interface connecting G-zone central spine to Wang Yuanxing International Conference Center
    (u = 43.0..72.0 m, v = 67.5..81.5 m): two-tier open concrete skybridge with square stone-clad columns,
    4-bar stainless railings, red-brick ground terrace & low planter curbs (ref_10_nw_wyx_bridge_red_tower.png)."""
    p = m.part('CR4_NW_WYX_Bridge')
    u0, u1 = 43.5, LANDINGS[0]-2.90
    L = u1 - u0
    uc = 0.5 * (u0 + u1)
    v_sw, v_ne = 68.0, 81.0
    vc = 0.5 * (v_sw + v_ne)

    # Keep the existing WYX plaza paving below this terrace. The road end has a deeper base.
    p.box(((56.2+u1)/2, vc, .230), (u1-56.2, 14.5, .148), 'granite1')
    p.box((uc, vc, .327), (L, 14.5, .046), 'brick_paving')
    for ub in (47.0, 54.0, 61.0, 68.0):
        p.box((ub, vc, .370), (0.85, 14.4, .040), 'granite1')
    # Low granite entrance steps & planter boxes on SW side facing courtyard road (ref_10 foreground!)
    for si in range(3):
        p.box((58.5, v_sw - 0.9 - si * 0.36, 0.18 + (2 - si) * .034), (5.8, 0.36, .068 + (2 - si) * .068), 'granite0')
    for up in (49.5, 65.5):
        p.box((up, v_sw - 1.15, .58), (7.5, 1.25, .54), 'granite1')

    # Match the central 2F / 3F walking surfaces without a 200 mm step.
    for zf in Z_FLOORS[:2]:
        for va, vb in ((v_sw, v_sw + 4.4), (v_ne - 4.4, v_ne)):
            p.box((uc, 0.5 * (va + vb), zf - 0.24), (L, 4.4, 0.48), 'concrete_grey')
            p.box((uc, va + 0.18, zf - 0.36), (L, 0.36, 0.72), 'ashlar0')
            p.box((uc, vb - 0.18, zf - 0.36), (L, 0.36, 0.72), 'ashlar0')
            for rv in (va + 0.12, vb - 0.12):
                p.box((uc, rv, zf + 0.10), (L, 0.14, 0.20), 'concrete_grey')
                for dz, th in ((0.35, 0.035), (0.60, 0.035), (0.85, 0.035), (1.12, 0.055)):
                    p.box((uc, rv, zf + dz), (L, th, th), 'steel')
                # Vertical stainless railing stanchions every 1.78 m (NO floating horizontal bars! ref_10!)
                for k in range(17):
                    up_r = u0 + k * (L / 16.0)
                    p.box((up_r, rv, zf + 0.64), (0.045, 0.045, 0.98), 'steel')
        # Central transverse connector slabs at mid-span & ends
        for um in (u0 + 2.0, uc, u1 - 2.0):
            p.box((um, vc, zf - 0.24), (4.2, 4.6, 0.48), 'concrete_grey')

    # Square stone-clad concrete columns along NW bridge (ref_10!)
    for u_col in (44.5, 51.4, 58.2, 65.0, u1-.32):
        for v_col in (v_sw + 0.32, v_sw + 4.08, v_ne - 4.08, v_ne - 0.32):
            p.box((u_col, v_col, 4.15), (0.62, 0.62, 7.60), 'ashlar0')
            # Horizontal stone joint bands on columns (ref_10)
            for zj in (1.4, 2.8, 5.4, 6.8):
                p.box((u_col, v_col, zj), (0.64, 0.64, 0.04), 'joint')

    return _set_status(p.finish(bevel=0.014), '8K SV ref_10/11 measured (NW 2-tier concrete skybridge to Wang Yuanxing interface)')


def build(mats):
    m = Model('HQU_Corridor_V4', ORIGIN, YAW, mats)
    _build_lakeside_osm_footprint(m)
    _build_lakeside_stone_towers(m)
    _build_lakeside_twin_columns(m)
    _build_lakeside_stone_arches(m)
    _build_lakeside_walkways(m)
    _build_lakeside_wing_canopy(m)
    _build_spine_red_towers(m)
    _build_spine_redbrick_podium(m)
    _build_spine_open_galleries(m)
    _build_se_skybridge_plaza(m)
    _build_nw_wyx_bridge(m)
    return m.col
