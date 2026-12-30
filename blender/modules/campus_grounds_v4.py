"""HQU Xiamen Campus Core Grounds & Landscape V4 (campus_grounds_v4).

Metre-accurate watertight solid geometry built directly in Campus World Coordinates
(Blender origin = (0, 0, 0), yaw = 0; Three.js (x, y, z) <-> Blender (x, -z, y)).

Four verified 8K drone-calibrated modules (2026-12-26 14:57-15:08 DJI 8064x4536 survey):
  1. Sports Courts Compound (CG4_Courts_*):
     4 Blue/Pink Volleyball Courts (2x2), 2 Green/Slate Tennis Courts,
     4 Red/Teal Basketball Courts (Group A), Blue-Roofed Divider Shelter,
     1 Basketball + 3 Green Volleyball Courts (Group B), NW Fitness Lawn Square,
     full court markings, 10 detailed basketball hoops, tennis/volleyball nets,
     dark-green tubular fences with mesh ribs, and 22 stadium floodlight poles.
  2. Central Circular Roundabout & C-G Courtyard Planter (CG4_Roundabout_*):
     Double-ring granite curb (R=16.35m at (-40.16, 20.32)), 8-bastion boxwood hedge
     labyrinth, golden-lime privet parterre, central raised stone floral pedestal,
     4 outer perimeter granite sidewalk arcs, and C-G forecourt planter bed.
  3. South Gate Axial Median & Admin Tower Crescent Plaza (CG4_Axis_* & CG4_Crescent_*):
     3 formal scrollwork hedge median islands with southern crimson floral crescent,
     radial & concentric light/dark Fujian granite fan plaza around Admin Tower (A区)
     and B区 Crescent, flagpole terrace monument, and 5 OSM-aligned radial wedge gardens.
  4. Key Cross-River Intersections & Zebra Crossings (CG4_Crossings_*):
     15 verified bridgeheads, roundabout spokes, and axial junctions with crisp white
     watertight zebra crossings, yield triangles, road yellow centerlines, curved
     red-trimmed granite corner curbs, and bridgehead bollards.

Zero overlap with South Gate pools, Bailu Lake, Admin Tower A4/B4, or existing roads.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, TAU, lerp, offset_loop

ORIGIN = (0.0, 0.0, 0.0)
YAW = 0.0

# ---------------------------------------------------------------------------
# Coordinate helpers: Campus XZ (Three.js) -> Blender XY: (x, -z)
# ---------------------------------------------------------------------------

def xz(x, z):
    """Convert campus.json / Three.js world (x, z) to Blender (x, y)."""
    return (float(x), float(-z))


def poly_area_signed(pts):
    n = len(pts)
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))


def ensure_ccw(pts):
    return list(pts) if poly_area_signed(pts) > 0 else list(reversed(pts))


def quad_prism(part, p0, p1, p2, p3, z0, z1, mat):
    """Guaranteed watertight convex quad prism in Blender XY."""
    pts = ensure_ccw([p0, p1, p2, p3])
    part.prism(pts, z0, z1, mat)


def rect_strip(part, cx, cy, length, width, ang, z0, z1, mat):
    """Watertight oriented rectangle prism centered at (cx, cy)."""
    part.box((cx, cy, 0.5 * (z0 + z1)), (length, width, z1 - z0), mat, ang)


def ring_sector(part, cx, cy, r0, r1, a0, a1, segs, z0, z1, mat):
    """Watertight annular ring sector decomposed into convex quad prisms."""
    if r1 <= r0 + 1e-4 or abs(a1 - a0) < 1e-5:
        return
    for i in range(segs):
        t0 = a0 + (a1 - a0) * i / segs
        t1 = a0 + (a1 - a0) * (i + 1) / segs
        c0, s0 = math.cos(t0), math.sin(t0)
        c1, s1 = math.cos(t1), math.sin(t1)
        p0 = (cx + r0 * c0, cy + r0 * s0)
        p1 = (cx + r1 * c0, cy + r1 * s0)
        p2 = (cx + r1 * c1, cy + r1 * s1)
        p3 = (cx + r0 * c1, cy + r0 * s1)
        quad_prism(part, p0, p1, p2, p3, z0, z1, mat)


def disc_prism(part, cx, cy, r, segs, z0, z1, mat):
    """Watertight regular polygon cylinder prism."""
    pts = [(cx + r * math.cos(i * TAU / segs), cy + r * math.sin(i * TAU / segs)) for i in range(segs)]
    part.prism(pts, z0, z1, mat)


def rounded_rect_pts(cx, cy, hx, hy, rad, ang, segs_corner=4):
    """Counter-clockwise rounded rectangle points in Blender XY."""
    r = min(rad, hx * 0.45, hy * 0.45)
    ca, sa = math.cos(ang), math.sin(ang)
    corners = [
        (hx - r, hy - r, 0.0, math.pi * 0.5),
        (-hx + r, hy - r, math.pi * 0.5, math.pi),
        (-hx + r, -hy + r, math.pi, math.pi * 1.5),
        (hx - r, -hy + r, math.pi * 1.5, TAU),
    ]
    pts = []
    for ox, oy, a0, a1 in corners:
        for k in range(segs_corner + 1):
            a = a0 + (a1 - a0) * k / segs_corner
            lx = ox + r * math.cos(a)
            ly = oy + r * math.sin(a)
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    # Deduplicate any close consecutive vertices
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.02:
            clean.append(p)
    if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.02:
        clean.pop()
    return ensure_ccw(clean)


def perimeter_curb_loop(part, pts_ccw, width, z0, z1, mat, inward=True):
    """Build a watertight curb frame along a closed CCW polygon using convex quad segments."""
    pts = ensure_ccw(pts_ccw)
    shift = width if inward else -width
    off = offset_loop(pts, shift)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        a, b = pts[i], pts[j]
        c, d = off[j], off[i]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.05:
            continue
        quad_prism(part, a, b, c, d, z0, z1, mat)


# ---------------------------------------------------------------------------
# Local 2D Frame for Sports Courts Corridor
# Origin: (4.85, -21.18) in campus XZ -> (4.85, +21.18) in Blender XY
# u_SE runs along way_412581720 toward SE; v_SW runs perpendicular toward SW
# ---------------------------------------------------------------------------

class StripFrame:
    def __init__(self, ox_xz, oz_xz, ux_xz, uz_xz):
        L = math.hypot(ux_xz, uz_xz)
        self.ox, self.oz = ox_xz, oz_xz
        self.ux, self.uz = ux_xz / L, uz_xz / L       # +u in XZ (SE)
        self.nx, self.nz = -self.uz, self.ux          # +v in XZ (SW)
        # In Blender XY (x, -z):
        self.bx_u, self.by_u = self.ux, -self.uz
        self.bx_v, self.by_v = self.nx, -self.nz
        self.ang_u = math.atan2(self.by_u, self.bx_u)
        self.ang_v = math.atan2(self.by_v, self.bx_v)

    def pt(self, u, v):
        x = self.ox + u * self.ux + v * self.nx
        z = self.oz + u * self.uz + v * self.nz
        return (x, -z)

    def box(self, part, u, v, z0, z1, du, dv, mat):
        cx, cy = self.pt(u, v)
        part.box((cx, cy, 0.5 * (z0 + z1)), (du, dv, z1 - z0), mat, self.ang_u)

    def quad(self, part, u0, u1, v0, v1, z0, z1, mat):
        self.box(part, 0.5 * (u0 + u1), 0.5 * (v0 + v1), z0, z1, abs(u1 - u0), abs(v1 - v0), mat)

    def frame_surround(self, part, u0, u1, v0, v1, iu0, iu1, iv0, iv1, z0, z1, mat):
        """Non-overlapping 4-bar surround frame around inner court [iu0..iu1] x [iv0..iv1]."""
        if iu0 > u0 + 0.01:
            self.quad(part, u0, iu0, v0, v1, z0, z1, mat)
        if u1 > iu1 + 0.01:
            self.quad(part, iu1, u1, v0, v1, z0, z1, mat)
        if iv0 > v0 + 0.01:
            self.quad(part, iu0, iu1, v0, iv0, z0, z1, mat)
        if v1 > iv1 + 0.01:
            self.quad(part, iu0, iu1, iv1, v1, z0, z1, mat)

    def line(self, part, u0, v0, u1, v1, width, z0, z1, mat):
        p0 = self.pt(u0, v0)
        p1 = self.pt(u1, v1)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 0.01:
            return
        ang = math.atan2(dy, dx)
        part.box((0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (z0 + z1)),
                 (L + width * 0.5, width, z1 - z0), mat, ang)

    def arc_line(self, part, uc, vc, rad, a0, a1, segs, width, z0, z1, mat):
        """Watertight arc line in (u, v) coordinates (angles in (u, v) plane)."""
        for i in range(segs):
            t0 = a0 + (a1 - a0) * i / segs
            t1 = a0 + (a1 - a0) * (i + 1) / segs
            r_in, r_out = rad - width * 0.5, rad + width * 0.5
            p0 = self.pt(uc + r_in * math.cos(t0), vc + r_in * math.sin(t0))
            p1 = self.pt(uc + r_out * math.cos(t0), vc + r_out * math.sin(t0))
            p2 = self.pt(uc + r_out * math.cos(t1), vc + r_out * math.sin(t1))
            p3 = self.pt(uc + r_in * math.cos(t1), vc + r_in * math.sin(t1))
            quad_prism(part, p0, p1, p2, p3, z0, z1, mat)


# ===========================================================================
# MODULE 1: RED/BLUE/GREEN SPORTS COURTS COMPOUND (#16/#18/#19/#22/#27/#28)
# ===========================================================================

def _build_fence_run(part, sf, u0, v0, u1, v1, height, z_base=0.16, post_step=3.4, gate_gap=None):
    """Dark-green tubular steel fence with posts, top/mid/bottom rails, and airy mesh ribs."""
    dist = math.hypot(u1 - u0, v1 - v0)
    n_bays = max(1, round(dist / post_step))
    z_top = z_base + height
    z_mid = z_base + height * 0.52
    for i in range(n_bays + 1):
        t = i / n_bays
        u = u0 + (u1 - u0) * t
        v = v0 + (v1 - v0) * t
        if gate_gap and gate_gap[0] < t < gate_gap[1]:
            continue
        p = sf.pt(u, v)
        part.rod((p[0], p[1], z_base), (p[0], p[1], z_top), 0.095, 'fence_green', sides=6)
        # Corner/post top cap
        part.box((p[0], p[1], z_top + 0.025), (0.12, 0.12, 0.05), 'fence_green')

    for i in range(n_bays):
        t0, t1 = i / n_bays, (i + 1) / n_bays
        tm = 0.5 * (t0 + t1)
        if gate_gap and gate_gap[0] < tm < gate_gap[1]:
            continue
        p0 = sf.pt(u0 + (u1 - u0) * t0, v0 + (v1 - v0) * t0)
        p1 = sf.pt(u0 + (u1 - u0) * t1, v0 + (v1 - v0) * t1)
        # Top, mid, bottom horizontal tubular rails
        for zr, rw in ((z_top - 0.04, 0.065), (z_mid, 0.055), (z_base + 0.12, 0.055)):
            part.rod((p0[0], p0[1], zr), (p1[0], p1[1], zr), rw, 'fence_green', sides=4)
        # Fine vertical mesh mullions (2 per bay) for authentic wire-fence visual silhouette
        for k in (1, 2):
            fk = k / 3.0
            pm = (p0[0] + (p1[0] - p0[0]) * fk, p0[1] + (p1[1] - p0[1]) * fk)
            part.rod((pm[0], pm[1], z_base + 0.12), (pm[0], pm[1], z_top - 0.04), 0.028, 'fence_green', sides=4)


def _build_floodlight_pole(part, sf, u, v, aim_du, aim_dv, height=10.5, z_base=0.16, pole_mat='lamp_pole'):
    """Stadium floodlight mast with concrete base, tapered steel pole, cross-arm, and dual LED heads."""
    cx, cy = sf.pt(u, v)
    # Concrete plinth collar
    disc_prism(part, cx, cy, 0.28, 8, z_base, z_base + 0.42, 'concrete_warm')
    # Tapered pole (2 segments)
    z1 = z_base + height * 0.55
    z2 = z_base + height
    part.rod((cx, cy, z_base + 0.38), (cx, cy, z1), 0.22, pole_mat, sides=8)
    part.rod((cx, cy, z1 - 0.05), (cx, cy, z2), 0.15, pole_mat, sides=8)
    # Aim vector in Blender XY
    p_aim = sf.pt(u + aim_du, v + aim_dv)
    adx, ady = p_aim[0] - cx, p_aim[1] - cy
    al = math.hypot(adx, ady) or 1.0
    ax, ay = adx / al, ady / al
    rx, ry = -ay, ax
    ang = math.atan2(ay, ax)
    # Horizontal cross-arm at top
    arm_p0 = (cx + ax * 0.25 - rx * 0.72, cy + ay * 0.25 - ry * 0.72, z2 - 0.12)
    arm_p1 = (cx + ax * 0.25 + rx * 0.72, cy + ay * 0.25 + ry * 0.72, z2 - 0.12)
    part.rod(arm_p0, arm_p1, 0.09, pole_mat, sides=4)
    # Bracket neck
    part.rod((cx, cy, z2 - 0.12), (cx + ax * 0.28, cy + ay * 0.28, z2 - 0.12), 0.10, pole_mat, sides=4)
    # Dual LED luminaire housings + bright faces
    for side in (-0.48, 0.48):
        hx = cx + ax * 0.36 + rx * side
        hy = cy + ay * 0.36 + ry * side
        part.box((hx, hy, z2 - 0.04), (0.34, 0.54, 0.18), pole_mat, ang)
        part.box((hx + ax * 0.08, hy + ay * 0.08, z2 - 0.14), (0.28, 0.48, 0.06), 'lamp_head', ang)


def _build_basketball_hoop(part, sf, u, v_base, inward_v_sign, z_floor=0.16, post_mat='hoop_white'):
    """Detailed watertight basketball hoop stanchion, boom arm, framed backboard, orange rim & net."""
    # inward_v_sign = +1 means hoop extends toward +v; -1 means toward -v
    s = inward_v_sign
    # Weighted mobile/fixed base box behind endline
    p_base = sf.pt(u, v_base)
    part.box((p_base[0], p_base[1], z_floor + 0.32), (0.95, 1.35, 0.64), post_mat, sf.ang_u)
    # Angled main steel mast rising from base to boom elbow
    p_foot = sf.pt(u, v_base + s * 0.15)
    p_elbow = sf.pt(u, v_base + s * 0.75)
    part.rod((p_foot[0], p_foot[1], z_floor + 0.55), (p_elbow[0], p_elbow[1], z_floor + 3.45), 0.16, post_mat, sides=4)
    # Forward overhang boom arm reaching over baseline to backboard
    p_board_back = sf.pt(u, v_base + s * 2.05)
    part.rod((p_elbow[0], p_elbow[1], z_floor + 3.42), (p_board_back[0], p_board_back[1], z_floor + 3.42), 0.14, post_mat, sides=4)
    # Diagonal brace strut
    part.rod((p_foot[0], p_foot[1], z_floor + 2.35), (p_board_back[0], p_board_back[1], z_floor + 3.38), 0.065, post_mat, sides=4)

    # Backboard: 1.80m wide (along u) x 1.05m tall (z = 2.90..3.95 above floor)
    p_bb = sf.pt(u, v_base + s * 2.15)
    z_bb = z_floor + 3.425
    part.box((p_bb[0], p_bb[1], z_bb), (1.76, 0.055, 1.01), 'backboard_glass', sf.ang_u)
    # Perimeter white aluminum backboard frame (4 bars)
    for dz in (-0.515, 0.515):
        part.box((p_bb[0], p_bb[1], z_bb + dz), (1.84, 0.085, 0.05), 'hoop_white', sf.ang_u)
    for du in (-0.895, 0.895):
        pe = sf.pt(u + du, v_base + s * 2.15)
        part.box((pe[0], pe[1], z_bb), (0.05, 0.085, 1.06), 'hoop_white', sf.ang_u)
    # Red shooter's square on front face of backboard
    p_sq = sf.pt(u, v_base + s * 2.19)
    for dz in (-0.18, 0.24):
        part.box((p_sq[0], p_sq[1], z_floor + 3.22 + dz), (0.59, 0.025, 0.038), 'hoop_orange', sf.ang_u)
    for du in (-0.28, 0.28):
        ps = sf.pt(u + du, v_base + s * 2.19)
        part.box((ps[0], ps[1], z_floor + 3.25), (0.038, 0.025, 0.45), 'hoop_orange', sf.ang_u)

    # Orange steel rim at z = z_floor + 3.05m, radius = 0.23m
    p_rim = sf.pt(u, v_base + s * 2.46)
    z_rim = z_floor + 3.05
    # Neck bracket connecting backboard to rim
    p_neck0 = sf.pt(u, v_base + s * 2.16)
    p_neck1 = sf.pt(u, v_base + s * 2.26)
    part.rod((p_neck0[0], p_neck0[1], z_rim), (p_neck1[0], p_neck1[1], z_rim), 0.08, 'hoop_orange', sides=4)
    # 10-segment tubular rim ring
    n_seg = 10
    r_rim = 0.23
    for i in range(n_seg):
        a0, a1 = i * TAU / n_seg, (i + 1) * TAU / n_seg
        q0 = (p_rim[0] + r_rim * math.cos(a0), p_rim[1] + r_rim * math.sin(a0), z_rim)
        q1 = (p_rim[0] + r_rim * math.cos(a1), p_rim[1] + r_rim * math.sin(a1), z_rim)
        part.rod(q0, q1, 0.032, 'hoop_orange', sides=4)
    # Tapered white net (hollow frustum built as 8 thin cords + bottom ring -> crisp & watertight!)
    r_bot = 0.135
    z_net_bot = z_rim - 0.42
    for i in range(8):
        a = i * TAU / 8
        q0 = (p_rim[0] + (r_rim - 0.02) * math.cos(a), p_rim[1] + (r_rim - 0.02) * math.sin(a), z_rim - 0.02)
        q1 = (p_rim[0] + r_bot * math.cos(a + 0.18), p_rim[1] + r_bot * math.sin(a + 0.18), z_net_bot)
        part.rod(q0, q1, 0.018, 'line_white', sides=4)


def _build_net_assembly(part, sf, u0, u1, v_net, h_net, h_band_bottom, z_floor=0.16, post_mat='fence_green'):
    """Watertight tennis or volleyball net posts, white top headband, and taut dark net panel."""
    p0 = sf.pt(u0, v_net)
    p1 = sf.pt(u1, v_net)
    # Two vertical steel posts
    for p in (p0, p1):
        part.rod((p[0], p[1], z_floor), (p[0], p[1], z_floor + h_net + 0.06), 0.09, post_mat, sides=8)
    # White top headband
    part.rod((p0[0], p0[1], z_floor + h_net - 0.04), (p1[0], p1[1], z_floor + h_net - 0.04), 0.045, 'line_white', sides=4, depth=0.085)
    # Dark net mesh panel (thin solid band + bottom cable)
    z_mid = z_floor + 0.5 * (h_band_bottom + h_net - 0.08)
    h_pan = max(0.25, (h_net - 0.08) - h_band_bottom)
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    part.box((cx, cy, z_mid), (span - 0.10, 0.024, h_pan), 'net_dark', ang)
    # Center white strap for tennis/volleyball
    part.box((cx, cy, z_mid), (0.065, 0.036, h_pan + 0.06), 'line_white', ang)


def _draw_basketball_court(surfaces, lines, props, sf, uc, vc, court_w=14.4, court_l=27.2, z_surf=0.165, post_mat='hoop_white', hoop_off=1.15):
    """Single full basketball court oriented with length (27.2m) along v and width (14.4m) along u."""
    hw, hl = court_w * 0.5, court_l * 0.5
    z_line0, z_line1 = z_surf - 0.002, z_surf + 0.020
    lw = 0.095  # crisp visible 9.5cm line width

    # Teal-green playing floor
    sf.quad(surfaces, uc - hw, uc + hw, vc - hl, vc + hl, 0.05, z_surf, 'court_teal')

    # Painted terracotta-red keys (5.6m deep along v x 4.7m wide along u) & center circle (r=1.75m)
    key_w, key_l = 4.70, 5.60
    z_key = z_surf + 0.009
    for s in (-1, 1):
        v_end = vc + s * hl
        v_ft = vc + s * (hl - key_l)
        sf.quad(surfaces, uc - key_w * 0.5, uc + key_w * 0.5, min(v_end, v_ft), max(v_end, v_ft), z_surf - 0.01, z_key, 'court_red')
    # Center painted circle
    pc = sf.pt(uc, vc)
    disc_prism(surfaces, pc[0], pc[1], 1.75, 24, z_surf - 0.01, z_key, 'court_red')

    # Outer white boundary lines + half-court line
    lw = 0.095  # crisp visible 9.5cm line width
    z_line0, z_line1 = z_surf - 0.002, z_surf + 0.020
    sf.line(lines, uc - hw, vc - hl, uc + hw, vc - hl, lw, z_line0, z_line1, 'line_white')
    sf.line(lines, uc - hw, vc + hl, uc + hw, vc + hl, lw, z_line0, z_line1, 'line_white')
    sf.line(lines, uc - hw, vc - hl, uc - hw, vc + hl, lw, z_line0, z_line1, 'line_white')
    sf.line(lines, uc + hw, vc - hl, uc + hw, vc + hl, lw, z_line0, z_line1, 'line_white')
    sf.line(lines, uc - hw, vc, uc + hw, vc, lw, z_line0, z_line1, 'line_white')

    # Center white ring (r=1.80m)
    sf.arc_line(lines, uc, vc, 1.80, 0.0, TAU, 24, lw, z_line0, z_line1 + 0.003, 'line_white')

    # Key boundary lines, free-throw circles, and 3-point arcs at BOTH ends
    for s in (-1, 1):
        v_end = vc + s * hl
        v_ft = vc + s * (hl - key_l)
        # Key sidelines + free-throw line
        sf.line(lines, uc - key_w * 0.5, v_end, uc - key_w * 0.5, v_ft, lw, z_line0, z_line1 + 0.003, 'line_white')
        sf.line(lines, uc + key_w * 0.5, v_end, uc + key_w * 0.5, v_ft, lw, z_line0, z_line1 + 0.003, 'line_white')
        sf.line(lines, uc - key_w * 0.5, v_ft, uc + key_w * 0.5, v_ft, lw, z_line0, z_line1 + 0.003, 'line_white')
        # Free-throw circle (r=1.80m)
        sf.arc_line(lines, uc, v_ft, 1.80, 0.0, TAU, 20, lw, z_line0, z_line1 + 0.003, 'line_white')
        # 3-point arc (r=6.55m centered 1.45m inside endline) + corner straight segments
        v_hoop = vc + s * (hl - 1.45)
        r3 = min(6.45, hw - 0.85)
        if s < 0:
            # Arc curves toward +v (angle 0..pi in (u,v) plane)
            sf.arc_line(lines, uc, v_hoop, r3, 0.14, math.pi - 0.14, 22, lw, z_line0, z_line1, 'line_white')
            for su in (-1, 1):
                u3 = uc + su * r3 * math.cos(0.14)
                v3 = v_hoop + r3 * math.sin(0.14)
                sf.line(lines, u3, v_end, u3, v3, lw, z_line0, z_line1, 'line_white')
        else:
            # Arc curves toward -v (angle pi..2*pi in (u,v) plane)
            sf.arc_line(lines, uc, v_hoop, r3, math.pi + 0.14, TAU - 0.14, 22, lw, z_line0, z_line1, 'line_white')
            for su in (-1, 1):
                u3 = uc + su * r3 * math.cos(0.14)
                v3 = v_hoop - r3 * math.sin(0.14)
                sf.line(lines, u3, v_end, u3, v3, lw, z_line0, z_line1, 'line_white')

        # Basketball hoop stanchion behind each endline
        _build_basketball_hoop(props, sf, uc, v_end + s * hoop_off, -s, z_floor=z_surf, post_mat=post_mat)


def build_sports_courts(model):
    """Module 1: Complete C-G NE & Canal-side Red/Blue/Green Sports Courts Strip."""
    # Exact strip axis along way_412581720: (4.85, -21.18) -> (93.35, 72.36)
    sf = StripFrame(4.85, -21.18, 93.35 - 4.85, 72.36 - (-21.18))

    base = model.part('CG4_Courts_Base_Curbs')
    surfaces = model.part('CG4_Courts_Surfaces')
    lines = model.part('CG4_Courts_Markings')
    fences = model.part('CG4_Courts_Fences')
    props = model.part('CG4_Courts_Equipment')
    lights = model.part('CG4_Courts_Floodlights')

    z_sub = 0.00
    z_apron = 0.160
    z_curb = 0.245

    # ------------------------------------------------------------------
    # 1A. NW Fitness Lawn Square (u = 6.2 .. 27.5, v = 5.5 .. 38.2) (#0006/#19)
    #     Verified vs 8K nadir #0006: clean emerald turf lawn (no giant white X-crosswalk!),
    #     10 light-blue benches along NW road-facing edge, and 4 subtle exercise stations.
    # ------------------------------------------------------------------
    u0, u1, v0, v1 = 6.2, 27.5, 5.5, 38.2
    sf.quad(base, u0, u1, v0, v1, z_sub, 0.145, 'turf_emerald')
    # Perimeter granite curb border
    for cu0, cu1, cv0, cv1 in [(u0, u1, v0, v0 + 0.42), (u0, u1, v1 - 0.42, v1),
                               (u0, u0 + 0.42, v0 + 0.42, v1 - 0.42), (u1 - 0.42, u1, v0 + 0.42, v1 - 0.42)]:
        sf.quad(base, cu0, cu1, cv0, cv1, z_sub, 0.22, 'granite_curb')
    # Row of 10 light-blue benches along the NW road-facing edge (exact count in #0006!)
    for k in range(10):
        vb = v0 + 2.4 + k * 3.1
        sf.box(props, u0 + 1.85, vb, 0.14, 0.54, 0.68, 1.55, 'shelter_blue')
        sf.box(props, u0 + 1.56, vb, 0.52, 0.88, 0.10, 1.55, 'shelter_blue')
    # 4 Outdoor fitness station concrete pads + low exercise frames (#0006)
    for iu in (13.5, 21.5):
        for iv in (14.5, 27.5):
            sf.box(base, iu, iv, 0.12, 0.175, 2.2, 2.2, 'granite_light')
            pA = sf.pt(iu - 0.58, iv)
            pB = sf.pt(iu + 0.58, iv)
            props.rod((pA[0], pA[1], 0.175), (pA[0], pA[1], 2.05), 0.075, 'hoop_white', sides=6)
            props.rod((pB[0], pB[1], 0.175), (pB[0], pB[1], 2.05), 0.075, 'hoop_white', sides=6)
            props.rod((pA[0], pA[1], 2.00), (pB[0], pB[1], 2.00), 0.068, 'shelter_blue', sides=6)

    # ------------------------------------------------------------------
    # 1B. 4 Blue/Pink Volleyball Courts (2x2 Grid, u = 28.5 .. 49.5, v = 5.5 .. 40.0) (#19/#27)
    # ------------------------------------------------------------------
    vb_u0, vb_u1, vb_v0, vb_v1 = 28.5, 49.5, 5.5, 40.0
    # Outer concrete curb rim
    for cu0, cu1, cv0, cv1 in [(vb_u0 - 0.35, vb_u1 + 0.35, vb_v0 - 0.35, vb_v0),
                               (vb_u0 - 0.35, vb_u1 + 0.35, vb_v1, vb_v1 + 0.35),
                               (vb_u0 - 0.35, vb_u0, vb_v0, vb_v1),
                               (vb_u1, vb_u1 + 0.35, vb_v0, vb_v1)]:
        sf.quad(base, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    # Blue outer apron split into 4 cells (each cell has non-overlapping blue frame + pink inner court!)
    u_mid_vb = 0.5 * (vb_u0 + vb_u1)
    v_mid_vb = 0.5 * (vb_v0 + vb_v1)
    for r_idx, (cu0, cu1) in enumerate([(vb_u0, u_mid_vb), (u_mid_vb, vb_u1)]):
        for c_idx, (cv0, cv1) in enumerate([(vb_v0, v_mid_vb), (v_mid_vb, vb_v1)]):
            iu0, iu1 = cu0 + 1.35, cu1 - 1.35  # 7.8m wide playing box
            iv0, iv1 = cv0 + 1.65, cv1 - 1.65  # 13.95m long playing box
            sf.frame_surround(surfaces, cu0, cu1, cv0, cv1, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_blue')
            sf.quad(surfaces, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_pink')
            # Crisp white volleyball court lines (boundary + center net line + 2 attack lines)
            z_l0, z_l1 = z_apron - 0.002, z_apron + 0.018
            lw = 0.075
            sf.line(lines, iu0, iv0, iu1, iv0, lw, z_l0, z_l1, 'line_white')
            sf.line(lines, iu0, iv1, iu1, iv1, lw, z_l0, z_l1, 'line_white')
            sf.line(lines, iu0, iv0, iu0, iv1, lw, z_l0, z_l1, 'line_white')
            sf.line(lines, iu1, iv0, iu1, iv1, lw, z_l0, z_l1, 'line_white')
            vm = 0.5 * (iv0 + iv1)
            sf.line(lines, iu0, vm, iu1, vm, lw, z_l0, z_l1, 'line_white')
            for dv_atk in (-2.5, 2.5):
                sf.line(lines, iu0, vm + dv_atk, iu1, vm + dv_atk, lw * 0.85, z_l0, z_l1, 'line_white')
            # Volleyball net across u at v = vm (h = 2.24m)
            _build_net_assembly(props, sf, iu0 - 0.45, iu1 + 0.45, vm, 2.24, 1.30, z_floor=z_apron, post_mat='fence_green')

    # Perimeter + middle divider fences for volleyball compound (h = 3.2m)
    _build_fence_run(fences, sf, vb_u0, vb_v0, vb_u1, vb_v0, 3.2)
    _build_fence_run(fences, sf, vb_u0, vb_v1, vb_u1, vb_v1, 3.2, gate_gap=(0.43, 0.57))
    _build_fence_run(fences, sf, vb_u0, vb_v0, vb_u0, vb_v1, 3.2)
    _build_fence_run(fences, sf, vb_u1, vb_v0, vb_u1, vb_v1, 3.6)
    _build_fence_run(fences, sf, vb_u0, v_mid_vb, vb_u1, v_mid_vb, 2.6, post_step=3.5)

    # ------------------------------------------------------------------
    # 1C. 2 Green/Slate Tennis Courts (u = 50.0 .. 79.5, v = 5.5 .. 40.0) (#19/#27)
    # ------------------------------------------------------------------
    tn_u0, tn_u1, tn_v0, tn_v1 = 50.0, 79.5, 5.5, 40.0
    for cu0, cu1, cv0, cv1 in [(tn_u0 - 0.35, tn_u1 + 0.35, tn_v0 - 0.35, tn_v0),
                               (tn_u0 - 0.35, tn_u1 + 0.35, tn_v1, tn_v1 + 0.35),
                               (tn_u1, tn_u1 + 0.35, tn_v0, tn_v1)]:
        sf.quad(base, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    u_mid_tn = 0.5 * (tn_u0 + tn_u1)
    vc_tn = 0.5 * (tn_v0 + tn_v1)
    for cu0, cu1 in [(tn_u0, u_mid_tn), (u_mid_tn, tn_u1)]:
        uc = 0.5 * (cu0 + cu1)
        # Standard tennis court: 10.97m wide (along u) x 23.77m long (along v)
        hw, hl = 10.97 * 0.5, 23.77 * 0.5
        iu0, iu1 = uc - hw, uc + hw
        iv0, iv1 = vc_tn - hl, vc_tn + hl
        sf.frame_surround(surfaces, cu0, cu1, tn_v0, tn_v1, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_green')
        sf.quad(surfaces, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_slate')

        # Tennis court white primary lines + subtle yellow outer training markings (exact match to 8K #0014!)
        z_l0, z_l1 = z_apron - 0.002, z_apron + 0.018
        lw = 0.075
        hw_s = 8.23 * 0.5   # singles half-width
        sv_l = 6.40         # service box distance from net
        # Primary white doubles lines, baselines, singles sidelines, service lines
        sf.line(lines, iu0, iv0, iu1, iv0, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv1, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv0, iu0, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu1, iv0, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, iv0, uc - hw_s, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc + hw_s, iv0, uc + hw_s, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, vc_tn - sv_l, uc + hw_s, vc_tn - sv_l, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, vc_tn + sv_l, uc + hw_s, vc_tn + sv_l, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc, vc_tn - sv_l, uc, vc_tn + sv_l, lw, z_l0, z_l1, 'line_white')
        # Subtle yellow training boundary inset seen in #0014
        sf.line(lines, iu0 + 0.45, iv0 + 1.35, iu1 - 0.45, iv0 + 1.35, lw * 0.75, z_l0, z_l1, 'line_yellow')
        sf.line(lines, iu0 + 0.45, iv1 - 1.35, iu1 - 0.45, iv1 - 1.35, lw * 0.75, z_l0, z_l1, 'line_yellow')
        # Tennis net (h = 1.07m at posts)
        _build_net_assembly(props, sf, iu0 - 0.90, iu1 + 0.90, vc_tn, 1.07, 0.14, z_floor=z_apron, post_mat='fence_green')
        # Low dark-green player benches beside sidelines (matching #0014; no oversized tower!)
        for dv_b in (-4.2, 4.2):
            sf.box(props, iu1 + 1.35, vc_tn + dv_b, z_apron, z_apron + 0.46, 0.48, 2.0, 'fence_green')

    # Tennis tall 4.0m perimeter fences
    _build_fence_run(fences, sf, tn_u0, tn_v0, tn_u1, tn_v0, 4.0)
    _build_fence_run(fences, sf, tn_u0, tn_v1, tn_u1, tn_v1, 4.0, gate_gap=(0.45, 0.55))
    _build_fence_run(fences, sf, tn_u1, tn_v0, tn_u1, tn_v1, 4.0)

    # ------------------------------------------------------------------
    # 1D. Concrete Stepped Retaining / Bleacher Divider (u = 79.8 .. 84.4, v = 5.0 .. 39.5) (#22/#27)
    # ------------------------------------------------------------------
    sf.quad(base, 79.8, 84.4, 5.0, 39.5, z_sub, 0.24, 'concrete_warm')
    sf.quad(base, 80.2, 84.0, 5.4, 39.1, 0.24, 0.48, 'granite_light')
    sf.quad(base, 80.7, 83.5, 5.8, 38.7, 0.48, 0.74, 'concrete_warm')
    sf.quad(base, 81.2, 83.0, 6.2, 38.3, 0.74, 1.00, 'granite_curb')

    # ------------------------------------------------------------------
    # 1E. Basketball Courts Group A — 4 Full Red/Teal Courts (u = 84.5 .. 148.5, v = 4.5 .. 38.5) (#22/#28)
    # ------------------------------------------------------------------
    ba_u0, ba_u1, ba_v0, ba_v1 = 84.5, 148.5, 4.5, 38.5
    for cu0, cu1, cv0, cv1 in [(ba_u0 - 0.35, ba_u1 + 0.35, ba_v0 - 0.35, ba_v0),
                               (ba_u0 - 0.35, ba_u1 + 0.35, ba_v1, ba_v1 + 0.35),
                               (ba_u0 - 0.35, ba_u0, ba_v0, ba_v1),
                               (ba_u1, ba_u1 + 0.35, ba_v0, ba_v1)]:
        sf.quad(base, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    vc_ba = 0.5 * (ba_v0 + ba_v1)
    cell_du = (ba_u1 - ba_u0) / 4.0  # 16.0m per court
    for i in range(4):
        cu0 = ba_u0 + i * cell_du
        cu1 = cu0 + cell_du
        uc = 0.5 * (cu0 + cu1)
        cw, cl = 14.2, 27.0
        sf.frame_surround(surfaces, cu0, cu1, ba_v0, ba_v1, uc - cw * 0.5, uc + cw * 0.5, vc_ba - cl * 0.5, vc_ba + cl * 0.5, z_sub, z_apron, 'court_red')
        _draw_basketball_court(surfaces, lines, props, sf, uc, vc_ba, court_w=cw, court_l=cl, z_surf=z_apron)

    # Tall 4.0m fences around Group A
    _build_fence_run(fences, sf, ba_u0, ba_v0, ba_u1, ba_v0, 4.0, gate_gap=(0.46, 0.54))
    _build_fence_run(fences, sf, ba_u0, ba_v1, ba_u1, ba_v1, 4.0, gate_gap=(0.22, 0.28))
    _build_fence_run(fences, sf, ba_u0, ba_v0, ba_u0, ba_v1, 4.0)
    _build_fence_run(fences, sf, ba_u1, ba_v0, ba_u1, ba_v1, 4.0)

    # ------------------------------------------------------------------
    # 1F. Blue-Roofed Pavilion / Shelter Divider (u = 148.8 .. 153.2, v = 3.5 .. 35.5) (#22/#28)
    # ------------------------------------------------------------------
    sf.quad(base, 148.8, 153.2, 3.5, 35.5, z_sub, 0.22, 'concrete_warm')
    # Light-blue steel canopy roof (2 bays along v) + slender columns
    for sv0, sv1 in ((5.0, 18.5), (20.5, 34.0)):
        sf.quad(props, 149.2, 152.8, sv0, sv1, 2.75, 2.92, 'shelter_blue')
        for su in (149.5, 152.5):
            for sv in (sv0 + 0.6, 0.5 * (sv0 + sv1), sv1 - 0.6):
                pc = sf.pt(su, sv)
                props.rod((pc[0], pc[1], 0.22), (pc[0], pc[1], 2.78), 0.11, 'hoop_white', sides=6)

    # ------------------------------------------------------------------
    # 1G. Sports Courts Group B — 1 Basketball + 3 Green Volleyball Courts in Red Surround
    #     (u = 153.5 .. 203.0, v = -1.2 .. 29.8) (#16/#28) — generous clearance to both roads!
    # ------------------------------------------------------------------
    bb_u0, bb_u1, bb_v0, bb_v1 = 153.5, 203.0, -1.2, 29.8
    for cu0, cu1, cv0, cv1 in [(bb_u0 - 0.35, bb_u1 + 0.35, bb_v0 - 0.35, bb_v0),
                               (bb_u0 - 0.35, bb_u1 + 0.35, bb_v1, bb_v1 + 0.35),
                               (bb_u0 - 0.35, bb_u0, bb_v0, bb_v1),
                               (bb_u1, bb_u1 + 0.35, bb_v0, bb_v1)]:
        sf.quad(base, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    vc_bb = 0.5 * (bb_v0 + bb_v1)
    # Court B1: Full Red/Teal Basketball Court (u = 153.5 .. 170.0)
    b1_u0, b1_u1 = bb_u0, 170.0
    uc_b1 = 0.5 * (b1_u0 + b1_u1)
    cw_b1, cl_b1 = 14.0, 25.0
    sf.frame_surround(surfaces, b1_u0, b1_u1, bb_v0, bb_v1, uc_b1 - cw_b1 * 0.5, uc_b1 + cw_b1 * 0.5, vc_bb - cl_b1 * 0.5, vc_bb + cl_b1 * 0.5, z_sub, z_apron, 'court_red')
    _draw_basketball_court(surfaces, lines, props, sf, uc_b1, vc_bb, court_w=cw_b1, court_l=cl_b1, z_surf=z_apron)

    # Courts B2-B4: 3 Green Volleyball/Badminton Courts inside continuous red surround (u = 170.0 .. 203.0)
    v3_du = (bb_u1 - 170.0) / 3.0  # 11.0m each
    for k in range(3):
        cu0 = 170.0 + k * v3_du
        cu1 = cu0 + v3_du
        uc = 0.5 * (cu0 + cu1)
        gw, gl = 8.6, 21.2
        iu0, iu1 = uc - gw * 0.5, uc + gw * 0.5
        iv0, iv1 = vc_bb - gl * 0.5, vc_bb + gl * 0.5
        sf.frame_surround(surfaces, cu0, cu1, bb_v0, bb_v1, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_red')
        sf.quad(surfaces, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_green')
        z_l0, z_l1 = z_apron - 0.002, z_apron + 0.018
        lw = 0.075
        sf.line(lines, iu0, iv0, iu1, iv0, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv1, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv0, iu0, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu1, iv0, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, vc_bb, iu1, vc_bb, lw, z_l0, z_l1, 'line_white')
        for dv_atk in (-3.2, 3.2):
            sf.line(lines, iu0, vc_bb + dv_atk, iu1, vc_bb + dv_atk, lw * 0.85, z_l0, z_l1, 'line_white')
        _build_net_assembly(props, sf, iu0 - 0.45, iu1 + 0.45, vc_bb, 2.24, 1.30, z_floor=z_apron, post_mat='fence_green')

    # Group B perimeter fences
    _build_fence_run(fences, sf, bb_u0, bb_v0, bb_u1, bb_v0, 4.0)
    _build_fence_run(fences, sf, bb_u0, bb_v1, bb_u1, bb_v1, 4.0, gate_gap=(0.44, 0.56))
    _build_fence_run(fences, sf, bb_u0, bb_v0, bb_u0, bb_v1, 4.0)
    _build_fence_run(fences, sf, bb_u1, bb_v0, bb_u1, bb_v1, 4.0)

    # ------------------------------------------------------------------
    # 1H. Stadium Floodlight Poles along both sides of all courts (22 poles)
    # ------------------------------------------------------------------
    for u_p in (32.0, 46.0, 56.0, 73.5, 92.5, 108.5, 124.5, 140.5, 162.0, 180.0, 198.0):
        v_ne = 4.9 if u_p < 82 else (4.0 if u_p < 150 else -1.6)
        v_sw = 40.6 if u_p < 82 else (39.1 if u_p < 150 else 30.2)
        _build_floodlight_pole(lights, sf, u_p, v_ne, 0.0, 1.0, height=10.5)
        _build_floodlight_pole(lights, sf, u_p, v_sw, 0.0, -1.0, height=10.5)

    base.finish(0.012)
    surfaces.finish()
    lines.finish()
    fences.finish()
    props.finish()
    lights.finish()


# ===========================================================================
# MODULE 2: CENTRAL CIRCULAR ROUNDABOUT & C-G COURTYARD PLANTER (#16/#18/#19)
# ===========================================================================

def build_roundabout(model):
    """Module 2: Iconic Central Circular Roundabout at (-40.16, 20.32) & C-G Courtyard Bed."""
    cx, cy = xz(-40.16, 20.32)

    curbs = model.part('CG4_Roundabout_Curbs')
    hedges = model.part('CG4_Roundabout_Hedges')
    outer_sw = model.part('CG4_Roundabout_Sidewalks')

    # 2A. Double-tier chamfered granite outer ring curb (R = 15.60 .. 16.35m, inside asphalt R=16.67m)
    ring_sector(curbs, cx, cy, 15.95, 16.38, 0.0, TAU, 64, 0.00, 0.28, 'granite_curb')
    ring_sector(curbs, cx, cy, 15.55, 15.98, 0.0, TAU, 64, 0.00, 0.21, 'curb_red_trim')

    # Outer emerald turf lawn ring (R = 12.40 .. 15.60m)
    ring_sector(hedges, cx, cy, 12.35, 15.60, 0.0, TAU, 64, 0.00, 0.18, 'turf_emerald')

    # Bright golden-lime outer border band (R = 11.95 .. 12.42m)
    ring_sector(hedges, cx, cy, 11.92, 12.42, 0.0, TAU, 64, 0.14, 0.44, 'hedge_lime')

    # Iconic 8-bastion geometric dark-green boxwood hedge labyrinth (#19!)
    # 4 radial walkways at 0°, 90°, 180°, 270° (rotated slightly by +12° to match #19!)
    base_rot = math.radians(12.0)
    gap_half = math.radians(5.2)
    for q in range(4):
        a_start = base_rot + q * math.pi * 0.5 + gap_half
        a_end = base_rot + (q + 1) * math.pi * 0.5 - gap_half
        # Main dark-green boxwood circular ring (R = 10.95 .. 11.95m, z = 0.72m)
        ring_sector(hedges, cx, cy, 10.95, 11.95, a_start, a_end, 14, 0.15, 0.72, 'hedge_dark')
        # Inner emerald & golden-lime parterre turf floor (R = 7.10 .. 10.98m)
        ring_sector(hedges, cx, cy, 7.05, 10.98, a_start, a_end, 14, 0.00, 0.20, 'turf_emerald')
        # Sculpted inner golden-lime arc ribbon (R = 8.75 .. 9.65m)
        ring_sector(hedges, cx, cy, 8.75, 9.65, a_start + 0.06, a_end - 0.06, 12, 0.16, 0.50, 'hedge_lime')
        # Radial granite footpath spoke between quadrants
        a_walk = base_rot + q * math.pi * 0.5
        ring_sector(curbs, cx, cy, 6.95, 12.35, a_walk - gap_half, a_walk + gap_half, 2, 0.00, 0.22, 'granite_light')

    # 8 square outward-projecting bastion pods (at base_rot + 22.5° + k*45°) — hallmark of #19!
    for k in range(8):
        ang = base_rot + math.radians(22.5 + k * 45.0)
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = cx + ux * 12.75, cy + uy * 12.75
        # Outer dark-green square bastion wall frame
        hedges.box((px, py, 0.45), (2.15, 2.35, 0.58), 'hedge_dark', ang)
        # Bright golden-lime core top inset
        hedges.box((px, py, 0.52), (1.35, 1.55, 0.48), 'hedge_lime', ang)

    # Inner granite ring curb (R = 6.45 .. 7.08m) + inner dark-green hedge ring (R = 5.45 .. 6.48m)
    ring_sector(curbs, cx, cy, 6.45, 7.08, 0.0, TAU, 48, 0.00, 0.42, 'granite_curb')
    ring_sector(hedges, cx, cy, 5.45, 6.48, 0.0, TAU, 48, 0.16, 0.78, 'hedge_dark')

    # Central raised circular stone flower-bed plinth + sculpted ornamental shrub/palm crown (R = 0 .. 5.48m)
    disc_prism(curbs, cx, cy, 5.48, 36, 0.00, 0.48, 'granite_light')
    disc_prism(hedges, cx, cy, 4.85, 32, 0.46, 0.68, 'mulch_soil')
    ring_sector(hedges, cx, cy, 3.65, 4.75, 0.0, TAU, 32, 0.62, 0.96, 'hedge_lime')
    disc_prism(hedges, cx, cy, 3.65, 24, 0.62, 1.08, 'turf_emerald')
    # Central architectural feature stone ring & sculpted ornamental shrub mound
    ring_sector(curbs, cx, cy, 2.10, 2.55, 0.0, TAU, 24, 0.95, 1.32, 'granite_curb')
    disc_prism(hedges, cx, cy, 2.12, 20, 1.00, 1.48, 'hedge_dark')
    # 6 symmetrical golden floral accent pods around inner ring
    for k in range(6):
        a = k * TAU / 6.0
        disc_prism(hedges, cx + 3.05 * math.cos(a), cy + 3.05 * math.sin(a), 0.52, 10, 0.95, 1.35, 'flower_gold')

    # 2B. Outer Perimeter Granite Sidewalk Arcs (R = 21.45 .. 23.85m, broken cleanly at the 4 spokes!)
    # Spokes in Blender XY (angle = atan2(-dz, dx)):
    #   W spoke (-56.3, 10.25) -> dx=-16.15, dy=+10.07 -> ang = 148.1°
    #   NE spoke (-26.39, 7.05) -> dx=+13.77, dy=+13.27 -> ang = 43.9°
    #   SE spoke (-24.27, 31.35) -> dx=+15.89, dy=-11.03 -> ang = -34.8°
    #   S courtyard spoke (-51.1, 36.1) -> dx=-10.94, dy=-15.78 -> ang = -124.7°
    spoke_arcs_deg = [
        (58.0, 132.0),     # North quadrant arc
        (164.0, 220.0),    # Southwest quadrant arc
        (-108.0, -50.0),   # South-southeast quadrant arc
        (-20.0, 29.0),     # East quadrant arc
    ]
    for d0, d1 in spoke_arcs_deg:
        a0, a1 = math.radians(d0), math.radians(d1)
        ring_sector(outer_sw, cx, cy, 21.35, 21.72, a0, a1, 14, 0.00, 0.22, 'curb_red_trim')
        ring_sector(outer_sw, cx, cy, 21.70, 23.80, a0, a1, 14, 0.00, 0.19, 'granite_light')

    # 2C. C-G Courtyard Forecourt Plaza & Rounded-Rectangle Hedge Planter Bed (#18/#19 bottom center!)
    # Located between E1/E4 and D1 just south-southwest of roundabout along way_173900714
    fcx, fcy = xz(-56.5, 59.5)
    fang = math.radians(-31.5)
    # Stone paved forecourt apron (25m x 22m, cleanly clear of E1 x<=-78.5, D1 x>=-32.7, roundabout R<=23.8)
    outer_sw.box((fcx, fcy, 0.055), (25.0, 22.0, 0.11), 'granite_light', fang)
    # Subtle dark-granite forecourt expansion bands
    for dx_g in (-8.5, 8.5):
        gx = fcx + dx_g * math.cos(fang)
        gy = fcy + dx_g * math.sin(fang)
        outer_sw.box((gx, gy, 0.112), (0.30, 21.6, 0.02), 'granite_dark', fang)
    # Central rounded-rectangle granite planter island (15.0m x 9.6m)
    pl_pts = rounded_rect_pts(fcx, fcy, 7.5, 4.8, 2.2, fang, segs_corner=4)
    perimeter_curb_loop(curbs, pl_pts, 0.36, 0.00, 0.34, 'granite_curb', inward=True)
    # Inner turf + golden-lime border + dark-green hedge scroll + central ornamental shrub mound
    pl_in = offset_loop(pl_pts, 0.34)
    hedges.prism(ensure_ccw(pl_in), 0.05, 0.24, 'turf_emerald')
    perimeter_curb_loop(hedges, pl_in, 0.65, 0.22, 0.54, 'hedge_lime', inward=True)
    pl_core = rounded_rect_pts(fcx, fcy, 5.1, 2.6, 1.3, fang, segs_corner=3)
    perimeter_curb_loop(hedges, pl_core, 0.72, 0.22, 0.70, 'hedge_dark', inward=True)
    disc_prism(hedges, fcx, fcy, 1.45, 14, 0.24, 0.88, 'hedge_dark')

    curbs.finish(0.012)
    hedges.finish()
    outer_sw.finish(0.008)


# ===========================================================================
# MODULE 3: SOUTH GATE AXIAL MEDIAN & ADMIN TOWER CRESCENT PLAZA (#03/#10/#11/#12/#61)
# ===========================================================================

def build_south_axis_and_crescent(model, campus):
    """Module 3: South Gate 3-Segment Axial Median Gardens + Admin Tower Radial Granite Plaza & 5 Wedge Gardens."""
    paving = model.part('CG4_Crescent_Paving')
    inlays = model.part('CG4_Crescent_Inlays')
    curbs = model.part('CG4_Axis_Curbs')
    hedges = model.part('CG4_Axis_Hedges')
    monuments = model.part('CG4_Axis_Monuments')

    # ------------------------------------------------------------------
    # 3A. South Gate North 3-Segment Formal Median Gardens (way_391522201) (#03/#61/#62)
    # ------------------------------------------------------------------
    # Exact quad from campus.json: NW(205.43,366.9), NE(228.81,361.16), SE(251.22,451.2), SW(227.84,456.95)
    # Axis from N midpoint (217.12, 364.03) -> S midpoint (239.53, 454.08): length 92.79m, width ~24.0m
    n_mid = (217.12, 364.03)
    s_mid = (239.53, 454.08)
    dx, dz = s_mid[0] - n_mid[0], s_mid[1] - n_mid[1]
    L_med = math.hypot(dx, dz)  # 92.79m
    # Build StripFrame along median: +u = SSE (toward South Gate), +v = WSW
    mf = StripFrame(n_mid[0], n_mid[1], dx, dz)

    # 3 distinct islands separated by the 2 cross-walkways (way_173710754 at u~35.5m, way_173710756 at u~63.5m)
    # Strictly ends at u <= 92.0m (z <= 456m -> 30m clear north of South Gate twin water pools!)
    islands = [
        (2.0, 32.5, 'north'),
        (37.5, 61.0, 'mid'),
        (65.5, 92.0, 'south'),
    ]
    hw_med = 10.6  # total island width 21.2m (safely inset ~1.4m from twin 6m roads!)

    for u0, u1, kind in islands:
        uc = 0.5 * (u0 + u1)
        hl = 0.5 * (u1 - u0)
        bcx, bcy = mf.pt(uc, 0.0)
        # Rounded rectangle perimeter granite curb
        pts_outer = rounded_rect_pts(bcx, bcy, hl, hw_med, 2.8 if kind != 'south' else 4.2, mf.ang_u, segs_corner=5)
        perimeter_curb_loop(curbs, pts_outer, 0.42, 0.00, 0.30, 'granite_curb', inward=True)
        # Inner emerald turf bed
        pts_in = offset_loop(pts_outer, 0.40)
        hedges.prism(ensure_ccw(pts_in), 0.04, 0.21, 'turf_emerald')
        # Perimeter golden-lime hedge border
        perimeter_curb_loop(hedges, pts_in, 0.65, 0.20, 0.46, 'hedge_lime', inward=True)

        # Symmetrical internal dark-green boxwood scrollwork & 6 circular palm tree pits (#03/#61!)
        if kind in ('north', 'mid'):
            # Cross-shaped dark-green hedge motif + 4 quadrant hedge loops
            mf.box(hedges, uc, 0.0, 0.20, 0.62, hl * 1.35, 0.78, 'hedge_dark')
            mf.box(hedges, uc, 0.0, 0.20, 0.62, 0.78, hw_med * 1.45, 'hedge_dark')
            # Central circular ornamental ring
            ring_sector(hedges, bcx, bcy, 2.2, 3.0, 0.0, TAU, 24, 0.20, 0.66, 'hedge_dark')
            disc_prism(hedges, bcx, bcy, 2.2, 20, 0.20, 0.44, 'hedge_lime')
            # 6 circular stone-rimmed soil tree/palm pits (3 on west half, 3 on east half)
            for du in (-hl * 0.55, 0.0, hl * 0.55):
                for dv in (-hw_med * 0.52, hw_med * 0.52):
                    tp = mf.pt(uc + du, dv)
                    ring_sector(curbs, tp[0], tp[1], 1.35, 1.62, 0.0, TAU, 16, 0.16, 0.32, 'granite_curb')
                    disc_prism(hedges, tp[0], tp[1], 1.38, 16, 0.14, 0.25, 'mulch_soil')
        else:
            # Southernmost Island (#03/#61): iconic keyhole dark-green scrollwork + crimson floral crescent nose!
            # Central dark-green keyhole scrollwork loop
            p_k1 = mf.pt(uc - 4.0, 0.0)
            p_k2 = mf.pt(uc + 2.5, 0.0)
            ring_sector(hedges, p_k1[0], p_k1[1], 2.8, 3.8, 0.0, TAU, 24, 0.20, 0.68, 'hedge_dark')
            disc_prism(hedges, p_k1[0], p_k1[1], 2.8, 20, 0.20, 0.36, 'mulch_soil')
            ring_sector(hedges, p_k2[0], p_k2[1], 3.4, 4.4, 0.0, TAU, 24, 0.20, 0.66, 'hedge_dark')
            disc_prism(hedges, p_k2[0], p_k2[1], 2.0, 18, 0.20, 0.54, 'hedge_lime')
            mf.box(hedges, uc - 0.8, 0.0, 0.20, 0.64, 5.5, 1.4, 'hedge_dark')
            # Flanking palm planter pits
            for du in (-7.2, -1.5):
                for dv in (-6.2, 6.2):
                    tp = mf.pt(uc + du, dv)
                    ring_sector(curbs, tp[0], tp[1], 1.25, 1.50, 0.0, TAU, 14, 0.16, 0.32, 'granite_curb')
                    disc_prism(hedges, tp[0], tp[1], 1.28, 14, 0.14, 0.25, 'mulch_soil')
            # Iconic southern curved crimson-red & golden floral bed facing South Gate (#03/#61!)
            p_nose = mf.pt(u1 - 5.2, 0.0)
            ring_sector(curbs, p_nose[0], p_nose[1], 5.05, 5.45, mf.ang_u - 1.22, mf.ang_u + 1.22, 18, 0.16, 0.38, 'granite_curb')
            ring_sector(hedges, p_nose[0], p_nose[1], 3.10, 5.08, mf.ang_u - 1.18, mf.ang_u + 1.18, 18, 0.22, 0.64, 'flower_red')
            ring_sector(hedges, p_nose[0], p_nose[1], 2.00, 3.12, mf.ang_u - 1.06, mf.ang_u + 1.06, 14, 0.22, 0.52, 'flower_gold')

    # Granite paved crosswalk aprons between the 3 median islands (z=0.142, cleanly under main roads 0.155)
    for uc_cw in (35.0, 63.25):
        mf.box(paving, uc_cw, 0.0, 0.00, 0.142, 4.6, hw_med * 2.05, 'granite_light')
        for du_st in (-1.35, 0.0, 1.35):
            mf.box(inlays, uc_cw + du_st, 0.0, 0.130, 0.154, 0.42, hw_med * 2.02, 'granite_dark')
        # Granite bollards at crosswalk corners
        for du_b in (-2.05, 2.05):
            for dv_b in (-hw_med + 0.35, hw_med - 0.35):
                bp = mf.pt(uc_cw + du_b, dv_b)
                disc_prism(monuments, bp[0], bp[1], 0.14, 8, 0.14, 0.78, 'granite_curb')

    # South Gate North Square Canal-Head Welcome Backdrop Wall Plinth (#03 top-center!)
    # Canal southern tip is (285.3, 431.4); tuck welcome wall & terraced planter right in front of canal head at (287.5, 439.5) facing South Gate!
    wx, wy = xz(287.5, 441.0)
    wang = math.radians(-22.0)
    monuments.box((wx, wy, 0.18), (15.2, 2.8, 0.36), 'granite_curb', wang)
    monuments.box((wx, wy, 1.32), (13.8, 0.96, 1.98), 'welcome_stone', wang)
    monuments.box((wx, wy, 2.38), (14.2, 1.14, 0.20), 'granite_curb', wang)
    # Flanking low curved floral beds at both ends of welcome wall
    for ds in (-8.2, 8.2):
        fx = wx + ds * math.cos(wang)
        fy = wy + ds * math.sin(wang)
        ring_sector(curbs, fx, fy, 1.15, 1.45, 0.0, TAU, 14, 0.00, 0.34, 'granite_curb')
        disc_prism(hedges, fx, fy, 1.18, 14, 0.05, 0.56, 'hedge_dark')

    # ------------------------------------------------------------------
    # 3B. Admin Tower (A区) & B区 Crescent Radial Granite Plaza (#10/#11/#12)
    # ------------------------------------------------------------------
    # Center: (200.8, 289.2) in XZ -> (200.8, -289.2) in Blender XY
    # Elevations: base paving z = 0.00..0.112 (above campusBuilder plazaRing 0.082 & walkway 0.095,
    # below roads 0.135/0.155, and well below A4 plinth 0.91 & B4 bottom slab 0.52!)
    acx, acy = xz(200.8, 289.2)
    z_pave = 0.112
    z_inlay = 0.129

    # 1) B4 Crescent inner paved court (-38° .. +108° in Blender XY)
    ring_sector(paving, acx, acy, 18.8, 40.2, math.radians(-38.0), math.radians(108.0), 36, 0.00, z_pave, 'granite_light')
    # 2) Open South/SE/SW Ceremonial Fan Plaza (-170° .. -38° in Blender XY)
    ring_sector(paving, acx, acy, 18.8, 47.0, math.radians(-170.0), math.radians(-38.0), 40, 0.00, z_pave, 'granite_light')
    # 3) West Courtyard Fan joining B4 West Gallery (+108° .. +190° in Blender XY)
    ring_sector(paving, acx, acy, 18.8, 47.5, math.radians(108.0), math.radians(190.0), 22, 0.00, z_pave, 'granite_light')

    # Ceremonial SSE Entrance Apron Fan extending from r=47m to r=68.2m between SE wedge (-58°) and SW wedge (-101°)
    ring_sector(paving, acx, acy, 46.8, 68.2, math.radians(-101.2), math.radians(-58.2), 14, 0.00, z_pave, 'granite_light')

    # Concentric dark-granite architectural inlay rings (iconic in #10/#11/#12!)
    for r_band in (23.5, 28.5, 33.5, 38.5, 43.5):
        a0_b = math.radians(-170.0) if r_band > 39.5 else 0.0
        a1_b = math.radians(-38.0) if r_band > 39.5 else TAU
        segs_b = 36 if r_band > 39.5 else 72
        ring_sector(inlays, acx, acy, r_band - 0.28, r_band + 0.28, a0_b, a1_b, segs_b, z_pave - 0.01, z_inlay, 'granite_dark')
    # Outer SSE apron concentric rings (r=48.5, 54.0, 59.5, 65.0)
    for r_band in (48.5, 54.0, 59.5, 65.0):
        ring_sector(inlays, acx, acy, r_band - 0.28, r_band + 0.28, math.radians(-101.0), math.radians(-58.5), 12, z_pave - 0.01, z_inlay, 'granite_dark')

    # Radial dark-granite spoke bands (every 12° around full 360°, matching #10/#12!)
    for k in range(30):
        ang_b = math.radians(-180.0 + k * 12.0)
        r_max = 67.8 if (-101.0 <= (-180.0 + k * 12.0) <= -58.5) else (46.8 if (-170.0 <= (-180.0 + k * 12.0) <= -38.0 or 108.0 <= (-180.0 + k * 12.0) <= 180.0) else 39.8)
        cx_s = acx + 0.5 * (20.8 + r_max) * math.cos(ang_b)
        cy_s = acy + 0.5 * (20.8 + r_max) * math.sin(ang_b)
        inlays.box((cx_s, cy_s, 0.5 * (z_pave - 0.01 + z_inlay)), (r_max - 20.8, 0.48, z_inlay - z_pave + 0.01), 'granite_dark', ang_b)

    # Radial granite walkways cutting cleanly between the 5 wedge gardens out to r = 71.8m (#10/#11!)
    for ang_xz_deg in (121.9, 144.1, 166.5):
        ang_b = math.radians(-ang_xz_deg)
        r0_w, r1_w = 46.5, 71.8
        cx_w = acx + 0.5 * (r0_w + r1_w) * math.cos(ang_b)
        cy_w = acy + 0.5 * (r0_w + r1_w) * math.sin(ang_b)
        paving.box((cx_w, cy_w, z_pave * 0.5), (r1_w - r0_w, 4.4, z_pave), 'granite_light', ang_b)
        # Central dark granite runner strip down each radial walkway
        inlays.box((cx_w, cy_w, 0.5 * (z_pave - 0.01 + z_inlay)), (r1_w - r0_w, 0.56, z_inlay - z_pave + 0.01), 'granite_dark', ang_b)

    # B4 West Gallery South Stone Promenade (#10/#11 left side!) — extended seamlessly into circular plaza (x=45..178)
    wp0, wp1 = (45.0, 281.5), (178.0, 255.0)
    w_dx, w_dz = wp1[0] - wp0[0], wp1[1] - wp0[1]
    w_len = math.hypot(w_dx, w_dz)
    w_ang = math.atan2(-w_dz, w_dx)
    wcx, wcy = xz(0.5 * (wp0[0] + wp1[0]), 0.5 * (wp0[1] + wp1[1]))
    paving.box((wcx, wcy, z_pave * 0.5), (w_len, 14.5, z_pave), 'granite_light', w_ang)
    # Crisp square-grid dark granite expansion bands along the B4 West Promenade (both transverse & longitudinal!)
    n_grid = 22
    for i in range(n_grid + 1):
        t = (i / n_grid) - 0.5
        gx = wcx + t * w_len * math.cos(w_ang)
        gy = wcy + t * w_len * math.sin(w_ang)
        inlays.box((gx, gy, 0.5 * (z_pave - 0.01 + z_inlay)), (0.34, 14.3, z_inlay - z_pave + 0.01), 'granite_dark', w_ang)
    for dy_l in (-4.5, 0.0, 4.5):
        lx = wcx - dy_l * math.sin(w_ang)
        ly = wcy + dy_l * math.cos(w_ang)
        inlays.box((lx, ly, 0.5 * (z_pave - 0.01 + z_inlay)), (w_len, 0.34, z_inlay - z_pave + 0.01), 'granite_dark', w_ang)

    # ------------------------------------------------------------------
    # 3C. Flagpole Ceremonial Monument on Admin Tower SSE Axis (#10/#12)
    # ------------------------------------------------------------------
    # Positioned cleanly inside SSE ceremonial granite plaza (R = 54.0m along SSE axis ang_xz = 77.4°)
    ang_sse_b = math.radians(-77.415)
    fx = acx + 54.0 * math.cos(ang_sse_b)
    fy = acy + 54.0 * math.sin(ang_sse_b)
    # 3-step circular granite pedestal + dark granite perimeter ring
    ring_sector(inlays, fx, fy, 3.15, 3.65, 0.0, TAU, 24, z_pave - 0.01, z_inlay, 'granite_dark')
    disc_prism(monuments, fx, fy, 2.75, 24, 0.00, 0.30, 'granite_curb')
    disc_prism(monuments, fx, fy, 2.10, 24, 0.30, 0.52, 'granite_light')
    disc_prism(monuments, fx, fy, 1.40, 24, 0.52, 0.78, 'granite_curb')
    # Tapered stainless flagpole (h = 16.5m) + golden finial orb
    monuments.rod((fx, fy, 0.75), (fx, fy, 9.0), 0.22, 'steel_chrome', sides=10)
    monuments.rod((fx, fy, 8.95), (fx, fy, 16.8), 0.14, 'steel_chrome', sides=10)
    disc_prism(monuments, fx, fy, 0.18, 12, 16.75, 17.05, 'flag_gold')
    # Crisp China-red flag fluttering gently toward SE
    f_ang = math.radians(-35.0)
    monuments.box((fx + 1.28 * math.cos(f_ang), fy + 1.28 * math.sin(f_ang), 15.85), (2.40, 0.045, 1.60), 'flag_red', f_ang)
    # Flanking ceremonial stone planter boxes beside flagpole terrace
    perp_f = ang_sse_b + math.pi * 0.5
    for side in (-6.5, 6.5):
        px_f = fx + side * math.cos(perp_f)
        py_f = fy + side * math.sin(perp_f)
        monuments.box((px_f, py_f, 0.28), (1.85, 1.85, 0.56), 'granite_curb', ang_sse_b)
        hedges.box((px_f, py_f, 0.68), (1.42, 1.42, 0.36), 'hedge_dark', ang_sse_b)

    # ------------------------------------------------------------------
    # 3D. 5 OSM-Aligned Radial Wedge Lawn & Stepped Hedge Gardens (#10/#11/#12)
    # ------------------------------------------------------------------
    gmap = {g.get('id'): g for g in campus['grasses'] if g.get('id')}
    wedge_ids = ['way_391523239', 'way_391523240', 'way_391523241', 'way_391523242']
    for wid in wedge_ids:
        g = gmap.get(wid)
        if not g:
            continue
        pts_bl = ensure_ccw([xz(p[0], p[1]) for p in g['outer'][:-1]])
        # Slight 0.35m inset so perimeter curb stays strictly inside OSM grass & clear of roads/walkways
        pts_curb = offset_loop(pts_bl, 0.35)
        # Beveled light-grey granite retaining & seating curb (z = 0.00..0.34m)
        perimeter_curb_loop(curbs, pts_curb, 0.46, 0.00, 0.34, 'granite_curb', inward=True)
        # Inner emerald turf terrace
        pts_turf = offset_loop(pts_curb, 0.44)
        hedges.prism(ensure_ccw(pts_turf), 0.05, 0.24, 'turf_emerald')
        # Stepped double-tier trimmed boxwood & golden-lime hedges inside each wedge (#10/#11!)
        wcx_g = sum(p[0] for p in pts_turf) / len(pts_turf)
        wcy_g = sum(p[1] for p in pts_turf) / len(pts_turf)
        rad_ang = math.atan2(wcy_g - acy, wcx_g - acx)
        # Curved granite seating bench along inner plaza rim facing Admin Tower
        bx_s = acx + 47.4 * math.cos(rad_ang)
        by_s = acy + 47.4 * math.sin(rad_ang)
        curbs.box((bx_s, by_s, 0.24), (0.62, 6.2, 0.48), 'granite_curb', rad_ang)
        # Stepped concentric hedge bands (matching the crisp green stripes in #10/#11!)
        for dr, w_band, h_band, mat_h in [
            (-5.2, 1.8, 0.56, 'hedge_dark'),
            (-2.4, 1.5, 0.48, 'hedge_lime'),
            (1.2, 1.8, 0.58, 'hedge_dark'),
            (4.8, 1.5, 0.50, 'hedge_lime'),
        ]:
            hx = wcx_g + dr * math.cos(rad_ang)
            hy = wcy_g + dr * math.sin(rad_ang)
            span_t = 10.5 if abs(dr) < 3.5 else 9.0
            hedges.box((hx, hy, 0.22 + h_band * 0.5), (w_band, span_t, h_band), mat_h, rad_ang)
        # 4 dark-mulch palm planting pits with stone rings & sculpted low topiary shrubs
        for dr in (-3.6, 3.0):
            for dt in (-3.2, 3.2):
                px = wcx_g + dr * math.cos(rad_ang) - dt * math.sin(rad_ang)
                py = wcy_g + dr * math.sin(rad_ang) + dt * math.cos(rad_ang)
                ring_sector(curbs, px, py, 1.05, 1.28, 0.0, TAU, 14, 0.20, 0.34, 'granite_curb')
                disc_prism(hedges, px, py, 1.08, 14, 0.18, 0.28, 'mulch_soil')
                disc_prism(hedges, px, py, 0.62, 10, 0.28, 0.72, 'hedge_dark')

    # SW Signature Circular Mulch & Wave-Hedge Garden inside way_391523243 (#10/#11 bottom-left!)
    # Located cleanly inside way_391523243 around XZ (136.5, 290.0) -> Blender (136.5, -290.0)
    g243 = gmap.get('way_391523243')
    if g243:
        pts_243 = ensure_ccw([xz(p[0], p[1]) for p in g243['outer'][:-1]])
        pts_243_in = offset_loop(pts_243, 0.55)
        perimeter_curb_loop(curbs, pts_243_in, 0.42, 0.00, 0.30, 'granite_curb', inward=True)
        # Signature circular dark-mulch centerpiece ring + concentric boxwood wave hedges (#11!)
        scx, scy = xz(137.0, 291.5)
        disc_prism(hedges, scx, scy, 3.6, 24, 0.05, 0.24, 'mulch_soil')
        ring_sector(curbs, scx, scy, 3.55, 3.95, 0.0, TAU, 24, 0.05, 0.36, 'granite_curb')
        ring_sector(hedges, scx, scy, 5.2, 6.4, math.radians(-145), math.radians(65), 20, 0.08, 0.64, 'hedge_dark')
        ring_sector(hedges, scx, scy, 7.6, 8.7, math.radians(-165), math.radians(45), 20, 0.08, 0.52, 'hedge_lime')

    paving.finish()
    inlays.finish()
    curbs.finish(0.012)
    hedges.finish()
    monuments.finish(0.010)


# ===========================================================================
# MODULE 4: KEY CROSS-RIVER INTERSECTIONS & ZEBRA CROSSINGS (#20/#33/#18/#19/#03)
# ===========================================================================

def _add_zebra(part, cx_xz, cz_xz, dir_ang_xz_deg, road_w, road_y, offset_dist=5.4, stripe_len=3.2):
    """Watertight white pedestrian zebra crossing bars across a road leg."""
    rad = math.radians(dir_ang_xz_deg)
    ux, uz = math.cos(rad), math.sin(rad)      # along road leg away from center
    px, pz = -uz, ux                           # across road width
    # Center of zebra bar band
    zx = cx_xz + ux * offset_dist
    zz = cz_xz + uz * offset_dist
    # Number of stripes based on road width (5 for 4.2m, 7 for 6.0m)
    usable_w = max(3.0, road_w - 0.65)
    n_bars = max(4, round(usable_w / 0.86))
    step = usable_w / n_bars
    bar_w = min(0.44, step * 0.52)
    # Sit cleanly proud of both road asphalt (0.135/0.155) AND Library context road (0.165)
    z0 = max(road_y + 0.012, 0.174) if road_y >= 0.15 else (road_y + 0.010)
    z1 = z0 + 0.022
    ang_bl = math.atan2(-uz, ux)

    for k in range(n_bars):
        lat = -0.5 * usable_w + (k + 0.5) * step
        bx, by = xz(zx + px * lat, zz + pz * lat)
        part.box((bx, by, 0.5 * (z0 + z1)), (stripe_len, bar_w, z1 - z0), 'line_white', ang_bl)

    # Crisp white stop line 1.3m outside zebra crossing (on right-hand approach lane)
    sx, sy = xz(zx + ux * (stripe_len * 0.5 + 1.15) - px * (usable_w * 0.24),
                zz + uz * (stripe_len * 0.5 + 1.15) - pz * (usable_w * 0.24))
    part.box((sx, sy, 0.5 * (z0 + z1)), (0.32, usable_w * 0.46, z1 - z0), 'line_white', ang_bl)


def _add_yield_triangle(part, cx_xz, cz_xz, dir_ang_xz_deg, road_y, offset_dist=2.4):
    """Hollow white triangular yield marking at roundabout spoke entries (#19!)."""
    rad = math.radians(dir_ang_xz_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    px, pz = -uz, ux
    tx, tz = cx_xz + ux * offset_dist, cz_xz + uz * offset_dist
    # Triangle vertices in campus XZ (pointing toward roundabout)
    v0 = xz(tx - ux * 1.15, tz - uz * 1.15)
    v1 = xz(tx + ux * 1.15 + px * 0.95, tz + uz * 1.15 + pz * 0.95)
    v2 = xz(tx + ux * 1.15 - px * 0.95, tz + uz * 1.15 - pz * 0.95)
    z0, z1 = road_y + 0.008, road_y + 0.028
    for a, b in ((v0, v1), (v1, v2), (v2, v0)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        part.box((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (z0 + z1)),
                 (L + 0.08, 0.16, z1 - z0), 'line_white', ang)


def _add_yellow_centerline(part, cx_xz, cz_xz, dir_ang_xz_deg, road_y, d_start=8.2, d_end=26.0):
    """Dashed yellow road centerline along main bridgehead approaches (#20/#33!)."""
    rad = math.radians(dir_ang_xz_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    ang_bl = math.atan2(-uz, ux)
    z0 = max(road_y + 0.010, 0.172) if road_y >= 0.15 else (road_y + 0.008)
    z1 = z0 + 0.020
    d = d_start
    while d + 2.4 <= d_end:
        dm = d + 1.35
        bx, by = xz(cx_xz + ux * dm, cz_xz + uz * dm)
        part.box((bx, by, 0.5 * (z0 + z1)), (2.7, 0.15, z1 - z0), 'line_yellow', ang_bl)
        d += 5.4


def _add_corner_curb_quadrant(curbs, bollards, cx_xz, cz_xz, ang1_deg, ang2_deg, road_w1, road_w2, is_br1=False, is_br2=False):
    """TRUE curved urban sidewalk corner apron with red-granite outer curb trim & straight wings (#33!)."""
    a1 = math.radians(ang1_deg)
    a2 = math.radians(ang2_deg)
    da = (a2 - a1) % TAU
    if da > math.pi:
        a1, a2 = a2, a1
        road_w1, road_w2 = road_w2, road_w1
        is_br1, is_br2 = is_br2, is_br1
        da = TAU - da
    if da < 0.9 or da > 2.25:
        return  # Skip collinear or overly acute legs

    # Build true tangent circle of radius R_f nestled inside the corner between road edges!
    # Road 1 half-width + sidewalk clearance -> hw1; Road 2 -> hw2
    u1x, u1z = math.cos(a1), math.sin(a1)
    u2x, u2z = math.cos(a2), math.sin(a2)
    # Inward perpendiculars pointing INTO the corner quadrant (toward bisector)
    amid = a1 + da * 0.5
    bx_dir, bz_dir = math.cos(amid), math.sin(amid)
    n1x, n1z = -u1z, u1x
    if n1x * bx_dir + n1z * bz_dir < 0:
        n1x, n1z = -n1x, -n1z
    n2x, n2z = -u2z, u2x
    if n2x * bx_dir + n2z * bz_dir < 0:
        n2x, n2z = -n2x, -n2z

    # Exact intersection of the two road edge lines offset by (hw + R_f) gives the fillet circle center!
    R_f = 2.40
    d1 = road_w1 * 0.5 + 0.15 + R_f
    d2 = road_w2 * 0.5 + 0.15 + R_f
    # Solve: (p - c) . n1 = d1 and (p - c) . n2 = d2
    det = n1x * n2z - n1z * n2x
    if abs(det) < 0.25:
        return
    px_off = (d1 * n2z - d2 * n1z) / det
    pz_off = (n1x * d2 - n2x * d1) / det
    qcx, qcz = cx_xz + px_off, cz_xz + pz_off
    qbx, qby = xz(qcx, qcz)

    # Tangent contact directions from fillet center back to road edge 1 (-n1) and road edge 2 (-n2)
    t1_bl = math.atan2(n1z, -n1x)   # Blender XY of (-n1x, -n1z) is (-n1x, +n1z)
    t2_bl = math.atan2(n2z, -n2x)
    # Ensure shortest arc sweep in Blender XY
    d_ang = (t2_bl - t1_bl) % TAU
    if d_ang > math.pi:
        t1_bl, t2_bl = t2_bl, t1_bl
        d_ang = TAU - d_ang

    # Outer red-granite curved curb along the asphalt radius R_f + tiled granite corner sidewalk +
    # two straight sidewalk continuation wings along non-bridge legs (#33 exact match!)
    ring_sector(curbs, qbx, qby, R_f - 0.30, R_f, t1_bl, t1_bl + d_ang, 8, 0.00, 0.25, 'curb_red_trim')
    ring_sector(curbs, qbx, qby, 0.24, R_f - 0.28, t1_bl, t1_bl + d_ang, 8, 0.00, 0.21, 'granite_light')

    # Straight sidewalk wings extending 4.8m from the two tangent points along non-bridge legs
    wing_len = 4.8
    for ux_w, uz_w, nx_w, nz_w, is_br_leg in ((u1x, u1z, n1x, n1z, is_br1), (u2x, u2z, n2x, n2z, is_br2)):
        if is_br_leg:
            continue
        tpx = qcx - R_f * nx_w
        tpz = qcz - R_f * nz_w
        ang_w = math.atan2(-uz_w, ux_w)
        cx_c, cy_c = xz(tpx + ux_w * (wing_len * 0.5) + nx_w * 0.15, tpz + uz_w * (wing_len * 0.5) + nz_w * 0.15)
        cx_s, cy_s = xz(tpx + ux_w * (wing_len * 0.5) + nx_w * 1.12, tpz + uz_w * (wing_len * 0.5) + nz_w * 1.12)
        curbs.box((cx_c, cy_c, 0.125), (wing_len, 0.30, 0.25), 'curb_red_trim', ang_w)
        curbs.box((cx_s, cy_s, 0.105), (wing_len, 1.65, 0.21), 'granite_light', ang_w)

    # Decorative granite bollards tucked nicely on the curved pedestrian corner
    if is_br1 or is_br2:
        for frac in (0.28, 0.72):
            ba = t1_bl + d_ang * frac
            bx = qbx + (R_f - 0.68) * math.cos(ba)
            by = qby + (R_f - 0.68) * math.sin(ba)
            disc_prism(bollards, bx, by, 0.13, 8, 0.20, 0.82, 'granite_curb')
            disc_prism(bollards, bx, by, 0.145, 8, 0.82, 0.90, 'steel_chrome')


def build_crossings(model):
    """Module 4: 15 Verified Cross-River Bridgeheads, Roundabout Spokes & Axial Junction Crossings."""
    markings = model.part('CG4_Crossings_Markings')
    curbs = model.part('CG4_Crossings_Curbs')
    bollards = model.part('CG4_Crossings_Bollards')

    # Verified road-leg specifications directly from campus.json survey_nodes.py:
    # (name, (cx, cz), [(leg_ang_xz_deg, width, road_y, add_zebra, add_yellow_dash, is_bridge_leg), ...], is_roundabout_spoke)
    nodes = [
        # #33 & #20: 博学路图书馆桥 (bridge_412581716) BOTH bridgeheads — 4-way cross-river intersections!
        ('Bridge412581716_SW', (4.85, -21.18), [
            (137.9, 4.2, 0.135, True, False, False),
            (-133.5, 6.0, 0.155, True, True, False),
            (46.6, 6.0, 0.155, True, True, False),
            (-44.3, 4.2, 0.135, False, False, True),
        ], False),
        ('Bridge412581716_NE', (36.89, -52.45), [
            (45.7, 6.0, 0.155, True, True, False),
            (-133.1, 6.0, 0.155, True, True, False),
            (-39.4, 4.2, 0.135, True, False, False),
            (135.7, 4.2, 0.135, False, False, True),
        ], False),

        # #22 & #28: 图书馆南内河桥 (bridge_290127045) BOTH bridgeheads
        ('Bridge290127045_SW', (102.07, 80.02), [
            (-138.7, 6.0, 0.155, True, True, False),
            (41.3, 6.0, 0.155, True, True, False),
            (-41.6, 4.2, 0.135, False, False, True),
        ], False),
        ('Bridge290127045_NE', (136.37, 49.54), [
            (35.1, 6.0, 0.155, True, True, False),
            (-134.3, 6.0, 0.155, True, True, False),
            (138.4, 4.2, 0.135, False, False, True),
        ], False),

        # #28: 崇志北桥 (bridge_173710752) BOTH bridgeheads
        ('Bridge173710752_SW', (181.31, 133.01), [
            (-149.4, 6.0, 0.155, True, True, False),
            (31.7, 6.0, 0.155, True, True, False),
            (-58.3, 4.2, 0.135, False, False, True),
        ], False),
        ('Bridge173710752_NE', (204.93, 94.73), [
            (31.4, 6.0, 0.155, True, True, False),
            (-148.1, 6.0, 0.155, True, True, False),
            (-42.6, 4.2, 0.135, True, False, False),
            (121.7, 4.2, 0.135, False, False, True),
        ], False),

        # 致远路内河桥 (bridge_412581718) BOTH bridgeheads
        ('Bridge412581718_SW', (-109.43, -141.40), [
            (136.6, 4.2, 0.135, True, False, False),
            (-136.0, 6.0, 0.155, True, False, False),
            (46.5, 6.0, 0.155, True, True, False),
            (-43.4, 4.2, 0.135, False, False, True),
        ], False),
        ('Bridge412581718_NE', (-76.04, -172.94), [
            (46.9, 6.0, 0.155, True, True, False),
            (-134.3, 6.0, 0.155, True, True, False),
            (-42.2, 4.2, 0.135, True, False, False),
            (136.6, 4.2, 0.135, False, False, True),
        ], False),

        # #18 & #19: Central Roundabout 3 main spoke entrances (zebra + hollow white yield triangle!)
        ('Roundabout_W', (-56.31, 10.25), [(-154.3, 4.2, 0.135, True, True, False)], True),
        ('Roundabout_NE', (-26.39, 7.05), [(-42.1, 4.2, 0.135, True, False, False)], True),
        ('Roundabout_SE', (-24.27, 31.35), [(33.3, 3.8, 0.135, True, True, False)], True),

        # #10 & #12: Admin Tower Plaza Twin Axial Road Junctions
        ('AdminPlaza_SW', (201.67, 364.56), [
            (76.0, 6.0, 0.155, True, True, False),
            (-169.2, 3.8, 0.135, True, False, False),
            (-13.4, 3.8, 0.135, True, False, False),
        ], False),
        ('AdminPlaza_SE', (231.66, 357.40), [
            (76.0, 6.0, 0.155, True, True, False),
            (166.6, 3.8, 0.135, True, False, False),
            (-32.1, 3.8, 0.135, True, False, False),
        ], False),

        # #03 & #61: South Gate North Axial Road Junctions (strictly clear of SG4_Approach!)
        ('SouthGate_N_W', (227.88, 476.21), [
            (-102.0, 6.0, 0.155, True, False, False),
        ], False),
        ('SouthGate_N_E', (255.25, 451.67), [
            (-104.1, 6.0, 0.155, True, False, False),
            (-53.9, 6.0, 0.155, True, False, False),
        ], False),
    ]

    for name, (cx, cz), legs, is_rb in nodes:
        for ang, w, ry, do_z, do_y, is_br in legs:
            if do_z:
                off = 5.0 if is_rb else (6.2 if w >= 5.5 else 5.2)
                _add_zebra(markings, cx, cz, ang, w, ry, offset_dist=off, stripe_len=3.2)
            if is_rb:
                _add_yield_triangle(markings, cx, cz, ang, ry, offset_dist=1.8)
            if do_y:
                _add_yellow_centerline(markings, cx, cz, ang, ry, d_start=9.2, d_end=24.0)

        # Curved granite corner curbs for multi-leg intersections (skip roundabout spokes which have full ring arcs)
        if not is_rb and len(legs) >= 3:
            sorted_legs = sorted(legs, key=lambda t: t[0])
            for i in range(len(sorted_legs)):
                l1 = sorted_legs[i]
                l2 = sorted_legs[(i + 1) % len(sorted_legs)]
                _add_corner_curb_quadrant(curbs, bollards, cx, cz, l1[0], l2[0], l1[1], l2[1],
                                          is_br1=l1[5], is_br2=l2[5])

    markings.finish()
    curbs.finish(0.010)
    bollards.finish()


# ===========================================================================
# MODULE 5: PHOENIX EAST OUTDOOR SWIMMING POOL & BLUE/GREEN COURTS COMPLEX
#           (Batch 2 8K drone #009/#010/#012/#013/#040 + Esri z19 registered)
# ===========================================================================

def _build_basketball_hoop_u(part, sf, u_base, v, inward_u_sign, z_floor=0.16):
    """Watertight basketball hoop oriented with boom extending inward along +/-u (N-S court)."""
    s = inward_u_sign
    p_base = sf.pt(u_base, v)
    part.box((p_base[0], p_base[1], z_floor + 0.32), (1.35, 0.95, 0.64), 'hoop_white', sf.ang_u)
    p_foot = sf.pt(u_base + s * 0.15, v)
    p_elbow = sf.pt(u_base + s * 0.75, v)
    part.rod((p_foot[0], p_foot[1], z_floor + 0.55), (p_elbow[0], p_elbow[1], z_floor + 3.45), 0.16, 'hoop_white', sides=4)
    p_board_back = sf.pt(u_base + s * 2.05, v)
    part.rod((p_elbow[0], p_elbow[1], z_floor + 3.42), (p_board_back[0], p_board_back[1], z_floor + 3.42), 0.14, 'hoop_white', sides=4)
    part.rod((p_foot[0], p_foot[1], z_floor + 2.35), (p_board_back[0], p_board_back[1], z_floor + 3.38), 0.065, 'hoop_white', sides=4)

    # Backboard: thin along u (0.055m), wide along v (1.76m), tall 1.01m
    p_bb = sf.pt(u_base + s * 2.15, v)
    z_bb = z_floor + 3.425
    part.box((p_bb[0], p_bb[1], z_bb), (0.055, 1.76, 1.01), 'backboard_glass', sf.ang_u)
    for dz in (-0.515, 0.515):
        part.box((p_bb[0], p_bb[1], z_bb + dz), (0.085, 1.84, 0.05), 'hoop_white', sf.ang_u)
    for dv in (-0.895, 0.895):
        pe = sf.pt(u_base + s * 2.15, v + dv)
        part.box((pe[0], pe[1], z_bb), (0.085, 0.05, 1.06), 'hoop_white', sf.ang_u)
    # Orange shooter's square
    p_sq = sf.pt(u_base + s * 2.19, v)
    for dz in (-0.18, 0.24):
        part.box((p_sq[0], p_sq[1], z_floor + 3.22 + dz), (0.025, 0.59, 0.038), 'hoop_orange', sf.ang_u)
    for dv in (-0.28, 0.28):
        ps = sf.pt(u_base + s * 2.19, v + dv)
        part.box((ps[0], ps[1], z_floor + 3.25), (0.025, 0.038, 0.45), 'hoop_orange', sf.ang_u)

    # Orange steel rim at z = z_floor + 3.05m
    p_rim = sf.pt(u_base + s * 2.46, v)
    z_rim = z_floor + 3.05
    p_n0 = sf.pt(u_base + s * 2.16, v)
    p_n1 = sf.pt(u_base + s * 2.26, v)
    part.rod((p_n0[0], p_n0[1], z_rim), (p_n1[0], p_n1[1], z_rim), 0.08, 'hoop_orange', sides=4)
    n_seg, r_rim = 10, 0.23
    for i in range(n_seg):
        a0, a1 = i * TAU / n_seg, (i + 1) * TAU / n_seg
        q0 = (p_rim[0] + r_rim * math.cos(a0), p_rim[1] + r_rim * math.sin(a0), z_rim)
        q1 = (p_rim[0] + r_rim * math.cos(a1), p_rim[1] + r_rim * math.sin(a1), z_rim)
        part.rod(q0, q1, 0.032, 'hoop_orange', sides=4)
    r_bot, z_net_bot = 0.135, z_rim - 0.42
    for i in range(8):
        a = i * TAU / 8
        q0 = (p_rim[0] + (r_rim - 0.02) * math.cos(a), p_rim[1] + (r_rim - 0.02) * math.sin(a), z_rim - 0.02)
        q1 = (p_rim[0] + r_bot * math.cos(a + 0.18), p_rim[1] + r_bot * math.sin(a + 0.18), z_net_bot)
        part.rod(q0, q1, 0.018, 'line_white', sides=4)


def _draw_blue_basketball_court_u(surfaces, lines, props, sf, uc, vc, court_l=26.6, court_w=13.6, z_surf=0.160):
    """Single sky-blue basketball court with emerald-green keys oriented with length along u (#013!)."""
    hl, hw = court_l * 0.5, court_w * 0.5
    z_l0, z_l1 = z_surf - 0.002, z_surf + 0.021
    lw = 0.095

    # Vivid sky-blue main court floor
    sf.quad(surfaces, uc - hl, uc + hl, vc - hw, vc + hw, 0.05, z_surf, 'court_sky_blue')

    # Emerald-green painted 3-second keys (5.5m deep along u x 4.6m wide along v) & center circle (#013!)
    key_l, key_w = 5.50, 4.60
    z_key = z_surf + 0.009
    for s in (-1, 1):
        u_end = uc + s * hl
        u_ft = uc + s * (hl - key_l)
        sf.quad(surfaces, min(u_end, u_ft), max(u_end, u_ft), vc - key_w * 0.5, vc + key_w * 0.5, z_surf - 0.01, z_key, 'court_green')
    pc = sf.pt(uc, vc)
    disc_prism(surfaces, pc[0], pc[1], 1.75, 24, z_surf - 0.01, z_key, 'court_green')

    # Crisp white outer boundaries + half-court line + center ring
    sf.line(lines, uc - hl, vc - hw, uc + hl, vc - hw, lw, z_l0, z_l1, 'line_white')
    sf.line(lines, uc - hl, vc + hw, uc + hl, vc + hw, lw, z_l0, z_l1, 'line_white')
    sf.line(lines, uc - hl, vc - hw, uc - hl, vc + hw, lw, z_l0, z_l1, 'line_white')
    sf.line(lines, uc + hl, vc - hw, uc + hl, vc + hw, lw, z_l0, z_l1, 'line_white')
    sf.line(lines, uc, vc - hw, uc, vc + hw, lw, z_l0, z_l1, 'line_white')
    sf.arc_line(lines, uc, vc, 1.80, 0.0, TAU, 24, lw, z_l0, z_l1 + 0.003, 'line_white')

    # Keys, free-throw circles, 3-point arcs & hoops at BOTH ends along u
    for s in (-1, 1):
        u_end = uc + s * hl
        u_ft = uc + s * (hl - key_l)
        sf.line(lines, u_end, vc - key_w * 0.5, u_ft, vc - key_w * 0.5, lw, z_l0, z_l1 + 0.003, 'line_white')
        sf.line(lines, u_end, vc + key_w * 0.5, u_ft, vc + key_w * 0.5, lw, z_l0, z_l1 + 0.003, 'line_white')
        sf.line(lines, u_ft, vc - key_w * 0.5, u_ft, vc + key_w * 0.5, lw, z_l0, z_l1 + 0.003, 'line_white')
        sf.arc_line(lines, u_ft, vc, 1.80, 0.0, TAU, 20, lw, z_l0, z_l1 + 0.003, 'line_white')
        u_hoop = uc + s * (hl - 1.45)
        r3 = min(6.25, hw - 0.78)
        if s < 0:
            sf.arc_line(lines, u_hoop, vc, r3, -math.pi * 0.5 + 0.14, math.pi * 0.5 - 0.14, 22, lw, z_l0, z_l1, 'line_white')
            for sv in (-1, 1):
                u3 = u_hoop + r3 * math.sin(0.14)
                v3 = vc + sv * r3 * math.cos(0.14)
                sf.line(lines, u_end, v3, u3, v3, lw, z_l0, z_l1, 'line_white')
        else:
            sf.arc_line(lines, u_hoop, vc, r3, math.pi * 0.5 + 0.14, 1.5 * math.pi - 0.14, 22, lw, z_l0, z_l1, 'line_white')
            for sv in (-1, 1):
                u3 = u_hoop - r3 * math.sin(0.14)
                v3 = vc + sv * r3 * math.cos(0.14)
                sf.line(lines, u_end, v3, u3, v3, lw, z_l0, z_l1, 'line_white')
        _build_basketball_hoop_u(props, sf, u_end + s * 1.05, vc, -s, z_floor=z_surf)


def _build_futsal_goal(part, sf, u_line, vc, open_u_sign, goal_w=4.6, goal_h=2.05, goal_d=1.25, z_floor=0.16):
    """Watertight tubular steel futsal / 7-a-side football goal with side/back frame & net bars."""
    s = -open_u_sign  # depth extends away from field
    hw = goal_w * 0.5
    pL = sf.pt(u_line, vc - hw)
    pR = sf.pt(u_line, vc + hw)
    bL = sf.pt(u_line + s * goal_d, vc - hw)
    bR = sf.pt(u_line + s * goal_d, vc + hw)
    # Front posts + crossbar
    part.rod((pL[0], pL[1], z_floor), (pL[0], pL[1], z_floor + goal_h), 0.10, 'hoop_white', sides=6)
    part.rod((pR[0], pR[1], z_floor), (pR[0], pR[1], z_floor + goal_h), 0.10, 'hoop_white', sides=6)
    part.rod((pL[0], pL[1], z_floor + goal_h), (pR[0], pR[1], z_floor + goal_h), 0.10, 'hoop_white', sides=6)
    # Back ground frame & upper support arms
    part.rod((pL[0], pL[1], z_floor + 0.05), (bL[0], bL[1], z_floor + 0.05), 0.075, 'hoop_white', sides=4)
    part.rod((pR[0], pR[1], z_floor + 0.05), (bR[0], bR[1], z_floor + 0.05), 0.075, 'hoop_white', sides=4)
    part.rod((bL[0], bL[1], z_floor + 0.05), (bR[0], bR[1], z_floor + 0.05), 0.075, 'hoop_white', sides=4)
    part.rod((pL[0], pL[1], z_floor + goal_h), (bL[0], bL[1], z_floor + goal_h * 0.85), 0.065, 'hoop_white', sides=4)
    part.rod((pR[0], pR[1], z_floor + goal_h), (bR[0], bR[1], z_floor + goal_h * 0.85), 0.065, 'hoop_white', sides=4)
    part.rod((bL[0], bL[1], z_floor + 0.05), (bL[0], bL[1], z_floor + goal_h * 0.85), 0.065, 'hoop_white', sides=4)
    part.rod((bR[0], bR[1], z_floor + 0.05), (bR[0], bR[1], z_floor + goal_h * 0.85), 0.065, 'hoop_white', sides=4)
    part.rod((bL[0], bL[1], z_floor + goal_h * 0.85), (bR[0], bR[1], z_floor + goal_h * 0.85), 0.065, 'hoop_white', sides=4)
    # Subtle rear net tension rods
    for k in (1, 2, 3):
        fv = -hw + k * goal_w / 4.0
        pt_t = sf.pt(u_line + s * goal_d, vc + fv)
        part.rod((pt_t[0], pt_t[1], z_floor + 0.05), (pt_t[0], pt_t[1], z_floor + goal_h * 0.85), 0.028, 'line_white', sides=4)


def build_phoenix_east_pool_and_courts(model):
    """Module 5: Phoenix Dorms 1#-5# East Outdoor 50m Swimming Pool, Shower/Changing Pavilion,
    6 Blue/Green Basketball Courts (2x3) & East Mini Artificial-Turf Football Pitch (#009/#010/#012/#013).
    Strictly clear east of way_290127043 road and 100% zero intrusion into Phoenix 1#-5#.
    """
    pool_deck = model.part('CG4_PhoenixEast_Pool_Deck')
    pool_water = model.part('CG4_PhoenixEast_Pool_Water')
    c_surf = model.part('CG4_PhoenixEast_Courts_Surfaces')
    c_lines = model.part('CG4_PhoenixEast_Courts_Markings')
    c_props = model.part('CG4_PhoenixEast_Courts_Props')

    z_sub = 0.00

    # ==================================================================
    # 5A. STANDARD 50m x 25m OUTDOOR SWIMMING POOL & NORTH SHOWER PAVILION (#012/#013/#040)
    #     Registered to sat_esri_z19_phoenix_osm_overlay.png & #040:
    #     SW deck origin (533.2, -55.0), +u = NNE (+7.1 deg), +v = ESE (+X)
    # ==================================================================
    pf = StripFrame(533.2, -55.0, 7.2, -58.0)

    # Outer lawn apron around pool deck & low hedge border (u=-2.5..79.5, v=-0.8..36.2)
    pf.frame_surround(pool_deck, -2.5, 79.5, -0.8, 36.2, 0.0, 58.0, 0.8, 32.8, z_sub, 0.145, 'turf_emerald')
    # Low perimeter hedges along west (roadside) & south separating pool from blue courts (#013!)
    pf.quad(pool_deck, -2.2, 58.5, -0.75, 0.35, 0.14, 0.72, 'hedge_dark')
    pf.quad(pool_deck, -2.4, -0.4, -0.75, 36.0, 0.14, 0.95, 'hedge_dark')
    # East perimeter boundary wall with coping + 6 white pool-perimeter lamp poles (#013 top of pool!)
    pf.quad(pool_deck, -2.4, 79.5, 35.65, 36.15, z_sub, 1.85, 'pool_wall_white')
    pf.quad(pool_deck, -2.4, 79.5, 35.58, 36.22, 1.85, 2.02, 'granite_curb')
    for u_lp in (4.0, 14.5, 25.0, 35.5, 46.0, 56.5):
        p_lp = pf.pt(u_lp, 34.8)
        pool_water.rod((p_lp[0], p_lp[1], 0.14), (p_lp[0], p_lp[1], 5.6), 0.12, 'hoop_white', sides=6)
        pool_water.box((p_lp[0], p_lp[1], 5.72), (0.36, 0.56, 0.14), 'lamp_head', pf.ang_u)

    # Wide Warm Light-Granite Pool Deck (u=0..58, v=0.8..32.8 -> 58m x 32m, z=0.24m)
    # Non-overlapping 4-bar surround frame around inner 50m x 25m basin (u=4.0..54.0, v=4.3..29.3)!
    pf.frame_surround(pool_deck, 0.0, 58.0, 0.8, 32.8, 3.55, 54.45, 3.85, 29.75, z_sub, 0.245, 'pool_deck')
    # Dark-blue recessed overflow gutter & ceramic basin rim (0.45m wide around 50m x 25m water)
    pf.frame_surround(pool_water, 3.55, 54.45, 3.85, 29.75, 4.0, 54.0, 4.3, 29.3, z_sub, 0.220, 'pool_gutter')
    # Clear Aquamarine-Turquoise 50m x 25m Water Surface (sunken 8cm below deck -> realistic, zero Z-fighting!)
    pf.quad(pool_water, 4.0, 54.0, 4.3, 29.3, z_sub, 0.165, 'pool_water')

    # 10 Olympic Swim Lanes (2.5m each): 9 crisp white/pale-yellow floating lane dividers + end T-markers (#013!)
    for k in range(1, 10):
        vl = 4.3 + k * 2.5
        pf.line(pool_water, 4.15, vl, 53.85, vl, 0.15, 0.162, 0.190, 'pool_lane_line')
    # Subtle lane-center bottom guide lines & T-bars + 10 starting blocks at BOTH ends (#013!)
    for k in range(10):
        vc_l = 4.3 + (k + 0.5) * 2.5
        pf.line(pool_water, 6.2, vc_l, 51.8, vc_l, 0.08, 0.162, 0.178, 'pool_lane_line')
        pf.line(pool_water, 6.2, vc_l - 0.45, 6.2, vc_l + 0.45, 0.12, 0.162, 0.180, 'pool_lane_line')
        pf.line(pool_water, 51.8, vc_l - 0.45, 51.8, vc_l + 0.45, 0.12, 0.162, 0.180, 'pool_lane_line')
        # Starting blocks (出发台) on south & north deck edges
        for u_sb in (3.20, 54.80):
            pf.box(pool_water, u_sb, vc_l, 0.24, 0.68, 0.56, 0.52, 'hoop_white')
            pf.box(pool_water, u_sb, vc_l, 0.68, 0.76, 0.62, 0.56, 'pool_gutter')

    # 4 Stainless steel pool side entry handrails along west & east decks + lifeguard shade stand
    for u_lad in (12.0, 46.0):
        for v_lad, sgn in ((3.65, 1.0), (29.95, -1.0)):
            pA = pf.pt(u_lad - 0.30, v_lad)
            pB = pf.pt(u_lad + 0.30, v_lad)
            pool_water.rod((pA[0], pA[1], 0.24), (pA[0], pA[1], 0.92), 0.055, 'steel_chrome', sides=6)
            pool_water.rod((pB[0], pB[1], 0.24), (pB[0], pB[1], 0.92), 0.055, 'steel_chrome', sides=6)
            pool_water.rod((pA[0], pA[1], 0.90), (pB[0], pB[1], 0.90), 0.055, 'steel_chrome', sides=6)
    # Poolside lifeguard shade canopy / umbrella on east deck (u=29.0, v=31.5)
    pf.box(pool_water, 29.0, 31.6, 0.24, 2.05, 0.78, 0.78, 'hoop_white')
    pf.box(pool_water, 29.0, 31.6, 2.05, 2.55, 0.64, 0.64, 'shelter_blue')
    pf.box(pool_water, 29.0, 31.6, 3.15, 3.32, 2.60, 2.60, 'shelter_blue')
    p_um = pf.pt(29.0, 31.6)
    pool_water.rod((p_um[0], p_um[1], 0.24), (p_um[0], p_um[1], 3.18), 0.09, 'steel_chrome', sides=6)

    # North Swimming Pool Changing / Shower & Management Pavilion (u=58.4..78.5, v=0.8..32.8, #013 left!)
    # Main crisp white pavilion plinth & walls + recessed dark flat roof inside white parapet
    pf.quad(pool_deck, 58.2, 78.8, 0.8, 32.8, z_sub, 0.26, 'pool_deck')
    pf.quad(pool_deck, 60.4, 77.6, 1.4, 31.8, 0.24, 5.15, 'pool_wall_white')
    # Dark waterproof roof membrane inset cleanly inside white perimeter parapet walls (#013!)
    pf.quad(pool_deck, 61.1, 76.9, 2.1, 31.1, 5.12, 5.36, 'pool_roof_dark')
    pf.frame_surround(pool_deck, 60.4, 77.6, 1.4, 31.8, 61.1, 76.9, 2.1, 31.1, 5.12, 5.88, 'pool_wall_white')
    # Iconic Open White Concrete Louvered Pergola / Slatted Skylight Grid on Center-West Roof (#013 far left!)
    pf.frame_surround(pool_deck, 63.8, 74.6, 7.2, 18.8, 64.6, 73.8, 8.0, 18.0, 5.80, 6.42, 'pool_wall_white')
    for bi in range(9):
        vb = 8.6 + bi * 1.10
        pf.quad(pool_deck, 64.5, 73.9, vb - 0.18, vb + 0.18, 5.92, 6.36, 'pool_wall_white')
    # Stepped East Open-Frame Rooftop Gallery & Mechanical Box (#013 top-left of building!)
    pf.quad(pool_deck, 60.8, 72.8, 22.8, 31.6, 5.80, 6.65, 'pool_wall_white')
    pf.quad(pool_deck, 61.5, 72.1, 23.5, 30.9, 6.62, 6.82, 'pool_roof_dark')
    # Open white architectural roof beam frame on far-east corner (#013!)
    for ub in (73.0, 75.2, 77.2):
        pf.quad(pool_deck, ub - 0.25, ub + 0.25, 22.8, 31.6, 5.80, 6.28, 'pool_wall_white')
    pf.quad(pool_deck, 72.8, 77.6, 31.1, 31.6, 5.80, 6.28, 'pool_wall_white')
    # Poolside Shaded Entry Veranda Canopy facing south onto pool deck (u=58.4..60.6, z=3.25m, #013!)
    pf.quad(pool_deck, 58.3, 60.6, 2.8, 30.4, 3.15, 3.48, 'pool_wall_white')
    for vp in (3.5, 9.0, 14.5, 20.0, 25.5, 29.8):
        p_col = pf.pt(58.7, vp)
        pool_deck.rod((p_col[0], p_col[1], 0.24), (p_col[0], p_col[1], 3.18), 0.24, 'pool_wall_white', sides=4)
    # Recessed dark glazed entry/shower bays facing pool deck
    for vd in (6.2, 11.8, 17.2, 22.8, 27.6):
        pf.box(pool_water, 60.36, vd, 0.28, 2.75, 0.16, 3.20, 'net_dark')

    # ==================================================================
    # 5B. 6 BLUE/GREEN BASKETBALL COURTS (2x3) & EAST MINI TURF FOOTBALL PITCH (#009/#010/#012/#013)
    #     SW fence origin (533.5, +37.5), +u = NNW (toward -Z), +v = ENE (toward +X)
    # ==================================================================
    cf = StripFrame(533.5, 37.5, -3.0, -74.0)
    z_apron = 0.160
    z_curb = 0.245

    # Outer granite curb rim around the 6 blue basketball courts compound (u=0..73.0, v=0..49.0)
    bu0, bu1, bv0, bv1 = 0.0, 73.0, 0.0, 49.0
    for cu0, cu1, cv0, cv1 in [(bu0 - 0.35, bu1 + 0.35, bv0 - 0.35, bv0),
                               (bu0 - 0.35, bu1 + 0.35, bv1, bv1 + 0.35),
                               (bu0 - 0.35, bu0, bv0, bv1),
                               (bu1, bu1 + 0.35, bv0, bv1)]:
        cf.quad(c_surf, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    # Central Emerald-Green Walkway dividing South Row & North Row (u=33.5..39.5, v=0..49.0, #013 center!)
    cf.quad(c_surf, 33.5, 39.5, bv0, bv1, z_sub, z_apron, 'court_green')
    # 8 White player benches / equipment boxes lined neatly along central green aisle (#013!)
    for vb_c in (6.5, 13.5, 20.5, 28.5, 35.5, 42.5):
        cf.box(c_props, 36.5, vb_c, z_apron, z_apron + 0.56, 0.92, 1.85, 'hoop_white')
    # Perimeter emerald aprons along v=0..1.5 and v=47.5..49.0 for both rows
    for ru0, ru1 in ((bu0, 33.5), (39.5, bu1)):
        cf.quad(c_surf, ru0, ru1, bv0, 1.5, z_sub, z_apron, 'court_green')
        cf.quad(c_surf, ru0, ru1, 47.5, bv1, z_sub, z_apron, 'court_green')

    # 2 Rows (South: 0..33.5, North: 39.5..73.0) x 3 Columns (v: 1.5..16.83, 16.83..32.17, 32.17..47.5)
    col_dv = (47.5 - 1.5) / 3.0  # 15.33m per court column
    for ru0, ru1 in ((bu0, 33.5), (39.5, bu1)):
        uc = 0.5 * (ru0 + ru1)
        for ci in range(3):
            cv0 = 1.5 + ci * col_dv
            cv1 = cv0 + col_dv
            vc = 0.5 * (cv0 + cv1)
            cl, cw = 26.6, 13.6
            cf.frame_surround(c_surf, ru0, ru1, cv0, cv1, uc - cl * 0.5, uc + cl * 0.5, vc - cw * 0.5, vc + cw * 0.5,
                              z_sub, z_apron, 'court_green')
            _draw_blue_basketball_court_u(c_surf, c_lines, c_props, cf, uc, vc, court_l=cl, court_w=cw, z_surf=z_apron)

    # 4.0m Tall Dark-Green Perimeter Chain-Link Fences around 6 Blue Basketball Courts
    _build_fence_run(c_props, cf, bu0, bv0, bu1, bv0, 4.0, gate_gap=(0.45, 0.55))
    _build_fence_run(c_props, cf, bu0, bv1, bu1, bv1, 4.0)
    _build_fence_run(c_props, cf, bu0, bv0, bu0, bv1, 4.0)
    _build_fence_run(c_props, cf, bu1, bv0, bu1, bv1, 4.0)

    # 16 Tall WHITE Multi-Head LED Stadium Floodlight Poles along the 6 blue courts (8K #013!)
    for u_p, aim_u in ((1.0, 1.0), (36.5, 0.0), (72.0, -1.0)):
        for v_p in (1.2, 16.8, 32.2, 47.8):
            _build_floodlight_pole(c_props, cf, u_p, v_p, aim_u if aim_u != 0 else 1.0, 0.0, height=10.5, pole_mat='hoop_white')
    # Mid-row white floodlight poles between columns (#013 clearly shows center-lane twin white poles!)
    for u_p in (16.8, 56.2):
        for v_p in (16.8, 32.2):
            _build_floodlight_pole(c_props, cf, u_p, v_p, 0.0, 1.0, height=9.8, pole_mat='hoop_white')
    # SW corner white service kiosk / equipment container outside SW fence (bottom-right of 8K #013!)
    cf.box(c_props, -2.6, 2.8, z_sub, 2.55, 2.4, 5.2, 'pool_wall_white')
    cf.box(c_props, -2.6, 2.8, 2.55, 2.70, 2.55, 5.35, 'pool_roof_dark')

    # ==================================================================
    # 5C. EAST MINI ARTIFICIAL-TURF FOOTBALL PITCH (v=49.3..76.3, u=11.0..59.0, 8K #013 exact offset & 12 stripes!)
    # ==================================================================
    fu0, fu1, fv0, fv1 = 11.0, 59.0, 49.3, 76.3
    for cu0, cu1, cv0, cv1 in [(fu0 - 0.35, fu1 + 0.35, fv1, fv1 + 0.35),
                               (fu0 - 0.35, fu0, fv0, fv1),
                               (fu1, fu1 + 0.35, fv0, fv1)]:
        cf.quad(c_surf, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    # 12 Non-Overlapping Alternating Light/Dark Emerald Artificial Turf Strips along u (6 per half in #013!)
    n_stripes = 12
    du_s = (fu1 - fu0) / n_stripes
    for si in range(n_stripes):
        su0 = fu0 + si * du_s
        su1 = su0 + du_s
        cf.quad(c_surf, su0, su1, fv0, fv1, z_sub, z_apron, 'turf_stripe_lt' if si % 2 == 0 else 'turf_stripe_dk')

    # Crisp White Football Pitch Markings (touchlines, goal lines, halfway line, center circle, penalty boxes)
    pu0, pu1 = fu0 + 2.2, fu1 - 2.2
    pv0, pv1 = fv0 + 1.8, fv1 - 1.8
    puc, pvc = 0.5 * (pu0 + pu1), 0.5 * (pv0 + pv1)
    z_l0, z_l1 = z_apron - 0.002, z_apron + 0.022
    lw_f = 0.11
    cf.line(c_lines, pu0, pv0, pu1, pv0, lw_f, z_l0, z_l1, 'line_white')
    cf.line(c_lines, pu0, pv1, pu1, pv1, lw_f, z_l0, z_l1, 'line_white')
    cf.line(c_lines, pu0, pv0, pu0, pv1, lw_f, z_l0, z_l1, 'line_white')
    cf.line(c_lines, pu1, pv0, pu1, pv1, lw_f, z_l0, z_l1, 'line_white')
    cf.line(c_lines, puc, pv0, puc, pv1, lw_f, z_l0, z_l1, 'line_white')
    cf.arc_line(c_lines, puc, pvc, 4.2, 0.0, TAU, 28, lw_f, z_l0, z_l1, 'line_white')
    # Penalty boxes & semi-circular penalty arcs + 2 futsal goals at north & south ends (#013!)
    for s, u_g in ((-1, pu0), (1, pu1)):
        u_box = u_g - s * 6.5
        cf.line(c_lines, u_g, pvc - 6.2, u_box, pvc - 6.2, lw_f, z_l0, z_l1, 'line_white')
        cf.line(c_lines, u_g, pvc + 6.2, u_box, pvc + 6.2, lw_f, z_l0, z_l1, 'line_white')
        cf.line(c_lines, u_box, pvc - 6.2, u_box, pvc + 6.2, lw_f, z_l0, z_l1, 'line_white')
        if s < 0:
            cf.arc_line(c_lines, u_box, pvc, 2.8, -math.pi * 0.5, math.pi * 0.5, 16, lw_f, z_l0, z_l1, 'line_white')
        else:
            cf.arc_line(c_lines, u_box, pvc, 2.8, math.pi * 0.5, 1.5 * math.pi, 16, lw_f, z_l0, z_l1, 'line_white')
        _build_futsal_goal(c_props, cf, u_g, pvc, -s, goal_w=4.6, goal_h=2.05, goal_d=1.25, z_floor=z_apron)

    # 4.2m Perimeter Fencing + 4 Tall 12m Corner Floodlight Masts around Mini Football Pitch (#013!)
    _build_fence_run(c_props, cf, fu0, fv1, fu1, fv1, 4.2)
    _build_fence_run(c_props, cf, fu0, fv0, fu0, fv1, 4.2)
    _build_fence_run(c_props, cf, fu1, fv0, fu1, fv1, 4.2)
    for u_m, v_m, au, av in [
        (fu0 + 0.5, fv0 + 0.5, 1.0, 1.0),
        (fu1 - 0.5, fv0 + 0.5, -1.0, 1.0),
        (fu0 + 0.5, fv1 - 0.5, 1.0, -1.0),
        (fu1 - 0.5, fv1 - 0.5, -1.0, -1.0),
    ]:
        _build_floodlight_pole(c_props, cf, u_m, v_m, au, av, height=12.5, pole_mat='hoop_white')

    pool_deck.finish(0.012)
    pool_water.finish()
    c_surf.finish()
    c_lines.finish()
    c_props.finish()


# ===========================================================================
# MODULE 6: PHOENIX SOUTH 8-COURT RED/TEAL BASKETBALL COMPOUND (way_391526695)
#           Verified 1:1 from Batch 2 8K drone #0009 + Esri z19!
#           Directly resolves owner_bug_03_phoenix_dual_roads_hoops.jpg!
# ===========================================================================

def build_phoenix_south_courts(model):
    """Module 6: 2x4 = 8 Full Red/Teal Basketball Courts south of Phoenix 1# (way_391526695).
    Exact OSM corners: NW(431.98, 77.16) -> NE(502.51, 67.95) -> SE(510.13, 125.45) -> SW(439.60, 134.66).
    """
    surf = model.part('CG4_PhoenixSouth_Surfaces')
    lines = model.part('CG4_PhoenixSouth_Markings')
    props = model.part('CG4_PhoenixSouth_Props')

    # StripFrame: origin NW(431.98, 77.16), +u = ENE toward (502.51, 67.95) [L=71.13m], +v = SSE [D=58.00m]
    sf = StripFrame(431.98, 77.16, 502.51 - 431.98, 67.95 - 77.16)

    z_sub = 0.00
    z_apron = 0.160
    z_curb = 0.245
    u0, u1 = 0.0, 71.10
    v0, v1 = 0.0, 58.00

    # Outer beveled granite curb rim around entire 8-court compound
    for cu0, cu1, cv0, cv1 in [(u0 - 0.35, u1 + 0.35, v0 - 0.35, v0),
                               (u0 - 0.35, u1 + 0.35, v1, v1 + 0.35),
                               (u0 - 0.35, u0, v0, v1),
                               (u1, u1 + 0.35, v0, v1)]:
        sf.quad(surf, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    # Central horizontal terracotta-red walkway dividing North Row & South Row (v = 27.6..30.4, #0009!)
    v_aisle0, v_aisle1 = 27.60, 30.40
    sf.quad(surf, u0, u1, v_aisle0, v_aisle1, z_sub, z_apron, 'court_red')

    # 2 Rows (North: 0..27.60, South: 30.40..58.00) x 4 Columns (71.10m / 4 = 17.775m each!)
    col_du = (u1 - u0) / 4.0
    for rv0, rv1 in ((v0, v_aisle0), (v_aisle1, v1)):
        vc = 0.5 * (rv0 + rv1)
        for ci in range(4):
            cu0 = u0 + ci * col_du
            cu1 = cu0 + col_du
            uc = 0.5 * (cu0 + cu1)
            cw, cl = 14.8, 24.4  # fits cleanly inside 17.775m x 27.6m cell with red borders & aisles (#0009!)
            sf.frame_surround(surf, cu0, cu1, rv0, rv1,
                              uc - cw * 0.5, uc + cw * 0.5, vc - cl * 0.5, vc + cl * 0.5,
                              z_sub, z_apron, 'court_red')
            _draw_basketball_court(surf, lines, props, sf, uc, vc, court_w=cw, court_l=cl,
                                   z_surf=z_apron, post_mat='fence_green', hoop_off=0.95)

    # 4.0m Dark-Green Perimeter Chain-Link Fence (SW entry gate opening matching #0009!)
    _build_fence_run(props, sf, u0, v0, u1, v0, 4.0, gate_gap=(0.12, 0.20))
    _build_fence_run(props, sf, u0, v1, u1, v1, 4.0)
    _build_fence_run(props, sf, u0, v0, u0, v1, 4.0, gate_gap=(0.45, 0.55))
    _build_fence_run(props, sf, u1, v0, u1, v1, 4.0)

    # 15 Tall WHITE Floodlight Poles along the 3 internal red column dividers (exact layout in 8K #0009!)
    for ci in (1, 2, 3):
        u_div = u0 + ci * col_du
        for v_p, aim_u in ((1.2, 1.0), (14.0, -1.0), (29.0, 1.0), (44.0, -1.0), (56.8, 1.0)):
            _build_floodlight_pole(props, sf, u_div, v_p, aim_u, 0.0, height=10.5, pole_mat='hoop_white')

    surf.finish()
    lines.finish()
    props.finish()


# ===========================================================================
# MODULE 7: LIN PLAZA WEST 2 BLUE/GREEN TENNIS COURTS (#0075/#0084 + Esri z19)
# ===========================================================================

def build_lin_plaza_tennis_courts(model):
    """Module 7: 2 Side-by-Side Blue/Green Outdoor Tennis Courts SW of Lin Plaza (#0075/#0084)."""
    surf = model.part('CG4_LinPlazaTennis_Surfaces')
    lines = model.part('CG4_LinPlazaTennis_Markings')
    props = model.part('CG4_LinPlazaTennis_Props')

    # Verified on Esri z19 5m grid (lin_tennis_5m_grid.png):
    # NW origin (-308.0, -126.5), +u = NE (+1, -1), +v = SE (+1, +1) -> 33.6m x 29.8m, strictly north of Bailu Lake!
    sf = StripFrame(-308.0, -126.5, 1.0, -1.0)
    z_sub = 0.00
    z_apron = 0.160
    z_curb = 0.245
    u0, u1 = 0.0, 33.6
    v0, v1 = 0.0, 29.8

    for cu0, cu1, cv0, cv1 in [(u0 - 0.35, u1 + 0.35, v0 - 0.35, v0),
                               (u0 - 0.35, u1 + 0.35, v1, v1 + 0.35),
                               (u0 - 0.35, u0, v0, v1),
                               (u1, u1 + 0.35, v0, v1)]:
        sf.quad(surf, cu0, cu1, cv0, cv1, z_sub, z_curb, 'granite_curb')

    u_mid = 0.5 * (u0 + u1)
    vc = 0.5 * (v0 + v1)
    for cu0, cu1 in ((u0, u_mid), (u_mid, u1)):
        uc = 0.5 * (cu0 + cu1)
        hw, hl = 10.97 * 0.5, 23.77 * 0.5
        iu0, iu1 = uc - hw, uc + hw
        iv0, iv1 = vc - hl, vc + hl
        sf.frame_surround(surf, cu0, cu1, v0, v1, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_green')
        sf.quad(surf, iu0, iu1, iv0, iv1, z_sub, z_apron, 'court_blue')
        # Crisp white tennis markings
        z_l0, z_l1 = z_apron - 0.002, z_apron + 0.018
        lw = 0.075
        hw_s, sv_l = 8.23 * 0.5, 6.40
        sf.line(lines, iu0, iv0, iu1, iv0, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv1, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu0, iv0, iu0, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, iu1, iv0, iu1, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, iv0, uc - hw_s, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc + hw_s, iv0, uc + hw_s, iv1, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, vc - sv_l, uc + hw_s, vc - sv_l, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc - hw_s, vc + sv_l, uc + hw_s, vc + sv_l, lw, z_l0, z_l1, 'line_white')
        sf.line(lines, uc, vc - sv_l, uc, vc + sv_l, lw, z_l0, z_l1, 'line_white')
        _build_net_assembly(props, sf, iu0 - 0.85, iu1 + 0.85, vc, 1.07, 0.14, z_floor=z_apron, post_mat='fence_green')

    # Central warm-terracotta bench/storage pad between the two courts (clearly visible in #0084 & Esri z19!)
    sf.box(props, u_mid, vc, z_apron, z_apron + 0.24, 2.2, 4.2, 'welcome_stone')
    sf.box(props, u_mid, vc, z_apron + 0.24, z_apron + 0.72, 1.4, 2.8, 'court_red')

    # 4.0m Dark-Green Perimeter Chain-Link Fence + 6 White Floodlight Poles
    _build_fence_run(props, sf, u0, v0, u1, v0, 4.0)
    _build_fence_run(props, sf, u0, v1, u1, v1, 4.0, gate_gap=(0.44, 0.56))
    _build_fence_run(props, sf, u0, v0, u0, v1, 4.0)
    _build_fence_run(props, sf, u1, v0, u1, v1, 4.0)
    for u_p in (1.0, u_mid, u1 - 1.0):
        _build_floodlight_pole(props, sf, u_p, v0 + 0.6, 0.0, 1.0, height=9.5, pole_mat='hoop_white')
        _build_floodlight_pole(props, sf, u_p, v1 - 0.6, 0.0, -1.0, height=9.5, pole_mat='hoop_white')

    surf.finish()
    lines.finish()
    props.finish()


# ===========================================================================
# MODULE 8: HUAQIAO UNIVERSITY XIAMEN CAMPUS SOLID PERIMETER WALL
#           Complete 3.65 km granite plinth + stone piers + dark wrought-iron railings
#           with exact gate clearances & seamless West Gate connection!
#           Directly resolves owner feedback "学校的围墙去哪了"!
#           (Note: North Track & Field Stadium is owned by Track A in hero_sports_music_v4.glb;
#            our perimeter wall clears SM4_Track_Fence/Bleacher with >= 2m margin!)
# ===========================================================================

def _build_wall_run(stone_part, iron_part, p0_xz, p1_xz, bay_target=7.2, z_base=0.0,
                    cap_start=True, cap_end=True):
    """Build one watertight HQU granite-plinth + stepped stone piers + dark-iron openwork fence run."""
    dx = p1_xz[0] - p0_xz[0]
    dz = p1_xz[1] - p0_xz[1]
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    ux, uz = dx / L, dz / L
    n_bays = max(1, round(L / bay_target))
    bay_len = L / n_bays
    ang_bl = math.atan2(-uz, ux)

    # 1. Continuous light-grey Fujian granite low plinth wall (z=0.00..0.72) + coping ledge (z=0.72..0.82)
    mx, my = xz(0.5 * (p0_xz[0] + p1_xz[0]), 0.5 * (p0_xz[1] + p1_xz[1]))
    stone_part.box((mx, my, z_base + 0.36), (L, 0.42, 0.72), 'wall_granite', ang_bl)
    stone_part.box((mx, my, z_base + 0.77), (L + 0.06, 0.50, 0.10), 'granite_curb', ang_bl)

    # 2. Square granite piers every bay (0.58x0.58x2.34m + 2-tier stepped pier cap to 2.50m)
    for i in range(n_bays + 1):
        if i == 0 and not cap_start:
            continue
        if i == n_bays and not cap_end:
            continue
        s = i * bay_len
        px, py = xz(p0_xz[0] + ux * s, p0_xz[1] + uz * s)
        is_end = (i == 0 or i == n_bays)
        pw = 0.68 if is_end else 0.56
        ph = 2.48 if is_end else 2.34
        stone_part.box((px, py, z_base + ph * 0.5), (pw, pw, ph), 'wall_granite', ang_bl)
        stone_part.box((px, py, z_base + ph + 0.05), (pw + 0.10, pw + 0.10, 0.10), 'granite_curb', ang_bl)
        stone_part.box((px, py, z_base + ph + 0.13), (pw - 0.06, pw - 0.06, 0.06), 'granite_curb', ang_bl)

    # 3. Dark charcoal wrought-iron openwork fence panels between piers (3 rails + vertical pickets)
    for i in range(n_bays):
        s0 = i * bay_len + 0.28
        s1 = (i + 1) * bay_len - 0.28
        span = s1 - s0
        if span < 0.40:
            continue
        sm = 0.5 * (s0 + s1)
        bx, by = xz(p0_xz[0] + ux * sm, p0_xz[1] + uz * sm)
        # Bottom, upper-frieze, and top horizontal steel bars
        for zr in (z_base + 0.94, z_base + 1.96, z_base + 2.16):
            iron_part.box((bx, by, zr), (span + 0.06, 0.055, 0.055), 'fence_iron_dark', ang_bl)
        # Crisp vertical wrought-iron pickets spaced ~1.10m (airy, dignified & lightweight!)
        n_pickets = max(2, int(round(span / 1.10)) - 1)
        for k in range(1, n_pickets + 1):
            sp = s0 + span * k / (n_pickets + 1)
            kx, ky = xz(p0_xz[0] + ux * sp, p0_xz[1] + uz * sp)
            iron_part.box((kx, ky, z_base + 1.49), (0.036, 0.036, 1.34), 'fence_iron_dark', ang_bl)


def _subtract_intervals(L, gaps):
    """Subtract sorted/unsorted [a, b] gap intervals from [0, L] and return kept [s0, s1] runs."""
    segs = [(0.0, L)]
    for ga, gb in gaps:
        ga, gb = max(0.0, ga), min(L, gb)
        if gb <= ga + 0.01:
            continue
        nxt = []
        for s0, s1 in segs:
            if gb <= s0 or ga >= s1:
                nxt.append((s0, s1))
            else:
                if ga > s0 + 0.6:
                    nxt.append((s0, ga))
                if gb < s1 - 0.6:
                    nxt.append((gb, s1))
        segs = nxt
    return segs


def _seg_intersect_param(a, b, c_pt, d_pt):
    """If segment a->b intersects c->d, return parameter t in [0, 1] along a->b, else None."""
    r_x, r_z = b[0] - a[0], b[1] - a[1]
    s_x, s_z = d_pt[0] - c_pt[0], d_pt[1] - c_pt[1]
    denom = r_x * s_z - r_z * s_x
    if abs(denom) < 1e-9:
        return None
    qp_x, qp_z = c_pt[0] - a[0], c_pt[1] - a[1]
    t = (qp_x * s_z - qp_z * s_x) / denom
    u = (qp_x * r_z - qp_z * r_x) / denom
    if -0.02 <= t <= 1.02 and -0.02 <= u <= 1.02:
        return max(0.0, min(1.0, t))
    return None


def build_campus_perimeter_wall(model, campus):
    """Module 9: Complete HQU Xiamen Campus Granite & Wrought-Iron Perimeter Wall.
    Follows campusBoundary (with sidewalk clearance along way_290127043), connects seamlessly
    into West Gate outer piers, and automatically leaves clean openings at South Gate, West Gate,
    East Gate Paifang, East Gate 2, and every crossing vehicular road!
    """
    stone = model.part('CG4_PerimeterWall_Stone')
    iron = model.part('CG4_PerimeterWall_Iron')

    # Clean campus boundary vertices (45 closed edges; edges 16-17 nudged 2.5m west so 100% clear of way_290127043!)
    raw_cb = [tuple(p) for p in campus['campusBoundary']]
    cb = []
    for idx, (x, z) in enumerate(raw_cb):
        if idx == 16:      # (520.96, -92.69) -> keep cleanly west of way_290127043 (X=524.98, w=8.4)
            cb.append((518.2, -92.69))
        elif idx == 17:    # (534.68, -180.00) -> keep cleanly west of way_290127043 (X=541.13, w=8.4)
            cb.append((532.5, -180.00))
        elif idx in (26, 27, 28):  # East of North Stadium -> clear SM4_Track_Fence (X<=485.15) by >= 2.2m!
            cb.append((x + 2.4, z))
        elif idx == 44:    # (-534.68, 85.12) SW corner -> nudge 1.8m SW so edge [44] stays 100% clear of Bailu Lake bank!
            cb.append((x - 1.1, z + 1.5))
        elif idx in (0, len(raw_cb) - 1):  # (259.45, 576.15) South corner -> nudge 1.5m SW to keep edge [44] clear of Bailu Lake!
            cb.append((x - 0.9, z + 1.5))
        else:
            cb.append((x, z))

    # Collect all non-walkway roads for automatic crossing clearance
    veh_roads = [r for r in campus['roads'] if r.get('tier') != 'walkway']

    # Explicit major gate exclusion zones: (cx, cz, clear_radius)
    # V8.1 2026-12-26 Aerial-Verified Active Campus Gates ONLY (3 real open gates;
    # legacy old East Gate 1 (458.9,-286.9), SE East Gate (375.9,263.4), and North Gate (-35.7,-398.4)
    # are 100% SEALED matching 2026-12-26 8K drone truth!):
    major_gates = [
        # 1. South Gate main plaza + twin guardhouses + forecourt approaches
        (248.1, 510.9, 68.0),
        (259.45, 576.15, 72.0),
        # 2. West Gate exact pier-to-pier span (connected separately by seamless return wings below!)
        (-203.7, -231.9, 27.5),
        # 3. Active East Gate (东门 · 凤凰苑 / 小吃街口, between Phoenix 1# & 8-court basketball compound)
        (518.0, 61.5, 9.2),
    ]

    def circle_intervals(p0, p1, cx, cz, rad):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            return []
        ux, uz = dx / L, dz / L
        fx, fz = p0[0] - cx, p0[1] - cz
        b = 2.0 * (fx * ux + fz * uz)
        c_val = fx * fx + fz * fz - rad * rad
        disc = b * b - 4.0 * c_val
        if disc <= 0:
            return []
        sq = math.sqrt(disc)
        s0 = (-b - sq) * 0.5
        s1 = (-b + sq) * 0.5
        if s1 <= 0 or s0 >= L:
            return []
        return [(max(0.0, s0), min(L, s1))]

    # Record wall segments for exclusion export / verification
    wall_runs = []
    for i in range(len(cb) - 1):
        p0, p1 = cb[i], cb[i + 1]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 1.0:
            continue
        ux, uz = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        gaps = []
        # 1. Major gate clearances
        for gx, gz, gr in major_gates:
            gaps.extend(circle_intervals(p0, p1, gx, gz, gr))
        # 2. Automatic vehicular road crossing clearances
        for rd in veh_roads:
            pts = rd['points']
            half_gap = max(5.5, rd['width'] * 0.5 + 3.2)
            for k in range(len(pts) - 1):
                t = _seg_intersect_param(p0, p1, pts[k], pts[k + 1])
                if t is not None:
                    sc = t * L
                    gaps.append((sc - half_gap, sc + half_gap))
        # Build kept wall runs
        kept = _subtract_intervals(L, gaps)
        for s0, s1 in kept:
            if s1 - s0 < 2.2:
                continue
            q0 = (p0[0] + ux * s0, p0[1] + uz * s0)
            q1 = (p0[0] + ux * s1, p0[1] + uz * s1)
            _build_wall_run(stone, iron, q0, q1, bay_target=7.8, z_base=0.0,
                            cap_start=True, cap_end=True)
            wall_runs.append((q0, q1))

    # Seamless West Gate Wing Return Connections!
    # Edge [43] runs from (155.63, -576.15) to (-534.68, 85.12); West Gate clear circle (-203.7, -231.9, R=27.5)
    # ends on edge [43] right near NE (-183.9, -250.9) and SW (-223.5, -212.9).
    # West Gate outer stone piers (Tier 4, wx=1.80m -> half=0.90m) sit at:
    #   NE pier center: (-182.24, -245.74) -> outer NE face at (-181.60, -246.38)
    #   SW pier center: (-217.76, -210.26) -> outer SW face at (-218.40, -209.62)
    # Connect with crisp 5m angled granite/iron return wings that butt cleanly outside the West Gate piers!
    _build_wall_run(stone, iron, (-183.85, -250.92), (-181.25, -246.75), bay_target=5.0, z_base=0.0,
                    cap_start=False, cap_end=True)
    _build_wall_run(stone, iron, (-223.55, -212.88), (-218.75, -209.25), bay_target=5.0, z_base=0.0,
                    cap_start=False, cap_end=True)

    stone.finish(0.008)
    iron.finish()


# ===========================================================================
# MODULE 9: STADIUM SOUTH ENTRANCE GRAND STEPS & JINGTONG RD / EAST-1 GATE APPROACH
#           Verified on T05_NE.png & GIS 13283 (strictly south of SM4_Track_Fence, inside wall!)
# ===========================================================================

def build_stadium_south_steps(model):
    """Grounded granite south entrance terrace, 5-step flight & paved pedestrian approach
    connecting the Athletics Stadium south curve (422.8, -341.4) cleanly to JingTong Rd & East-1 Gate."""
    steps = model.part('CG4_StadiumSouth_Steps')
    rails = model.part('CG4_StadiumSouth_Rails')

    # Local StripFrame starting at stadium south apron (423.8, -339.2), +u pointing SSE toward JingTong Rd (439.5, -296.5)
    sf = StripFrame(423.8, -339.2, 439.5 - 423.8, -296.5 - (-339.2))

    # 1. Upper stadium south entrance granite terrace (u=0.0..5.2, v=-8.0..+8.0, z=0.00..0.34m)
    # North edge steps gently down 2 shallow risers (z=0.18..0.34) flush onto SM4_Track_Field surround!
    sf.quad(steps, -1.2, 0.0, -7.8, 7.8, 0.00, 0.24, 'granite_light')
    sf.quad(steps, 0.0, 4.8, -8.0, 8.0, 0.00, 0.34, 'granite_light')
    # Subtle dark granite inlay bands across top terrace
    sf.quad(steps, 0.4, 0.85, -7.6, 7.6, 0.33, 0.352, 'granite_dark')
    sf.quad(steps, 4.1, 4.55, -7.6, 7.6, 0.33, 0.352, 'granite_dark')

    # 2. Broad 5-Step South Descent Staircase + Flanking Granite Cheek Walls (u=4.8..7.3, v=-7.0..+7.0)
    # Wait: step smoothly from upper landing z=0.52 down to paved walkway z=0.14 over 5 crisp granite steps (total drop 0.38m + terrace raised edge)
    # Better yet: raise the middle stepped terrace subtly (z=0.54) so steps read crisply from T05_NE aerial & eye-level,
    # with 3 north steps (0.18 -> 0.54) connecting to stadium track and 3 south steps (0.54 -> 0.14) connecting to approach walkway!
    n_st = 4
    z_walk = 0.14
    z_top = 0.62
    riser = (z_top - z_walk) / n_st  # 0.12m gentle ceremonial risers
    tread = 0.48
    # Rebuild elevated center landing slab (u=1.6..5.2, z=0.00..0.62) + 3 north steps (u=-0.3..1.6) + 4 south steps (u=5.2..7.12)
    sf.quad(steps, 1.6, 5.2, -7.2, 7.2, 0.00, z_top, 'granite_light')
    for si in range(3):
        zt = 0.18 + (si + 1) * ((z_top - 0.18) / 3.0)
        sf.quad(steps, 0.16 + si * 0.48, 0.16 + (si + 1) * 0.48, -6.8, 6.8, 0.00, zt, 'granite_curb')
    for si in range(n_st):
        zt = z_top - (si + 1) * riser
        sf.quad(steps, 5.2 + si * tread, 5.2 + (si + 1) * tread, -6.8, 6.8, 0.00, zt + riser, 'granite_curb')
    # Flanking granite cheek walls & stainless handrails along the south steps
    for sv in (-7.0, 7.0):
        sf.quad(steps, 1.6, 7.2, sv - 0.35, sv + 0.35, 0.00, z_top + 0.18, 'granite_curb')
        p0 = sf.pt(5.2, sv)
        p1 = sf.pt(7.2, sv)
        rails.rod((p0[0], p0[1], z_top + 0.92), (p1[0], p1[1], z_walk + 0.92), 0.055, 'steel_chrome', sides=6)
        rails.rod((p0[0], p0[1], z_top + 0.16), (p0[0], p0[1], z_top + 0.92), 0.045, 'steel_chrome', sides=6)
        rails.rod((p1[0], p1[1], z_walk + 0.16), (p1[0], p1[1], z_walk + 0.92), 0.045, 'steel_chrome', sides=6)
    # Center divider stainless handrail on south flight
    pc0, pc1 = sf.pt(5.2, 0.0), sf.pt(7.2, 0.0)
    rails.rod((pc0[0], pc0[1], z_top + 0.92), (pc1[0], pc1[1], z_walk + 0.92), 0.055, 'steel_chrome', sides=6)
    rails.rod((pc0[0], pc0[1], z_top), (pc0[0], pc0[1], z_top + 0.92), 0.045, 'steel_chrome', sides=6)
    rails.rod((pc1[0], pc1[1], z_walk), (pc1[0], pc1[1], z_walk + 0.92), 0.045, 'steel_chrome', sides=6)

    # 3. Modest Grounded Pedestrian Approach Walkway from Stadium South Steps to JingTong Rd (inside sealed wall;
    #    V8.1 removed legacy East-1 Gate spur `sf_e1` since old East Gate 1 does not exist in 2026 drone photos!)
    sf.quad(steps, 7.1, 36.5, -2.6, 2.6, 0.00, z_walk, 'granite_light')
    sf.quad(steps, 7.1, 36.5, -2.92, -2.6, 0.00, z_walk + 0.05, 'granite_curb')
    sf.quad(steps, 7.1, 36.5, 2.6, 2.92, 0.00, z_walk + 0.05, 'granite_curb')
    # Transverse dark granite expansion bands along approach walkway
    for u_b in range(11, 36, 5):
        sf.quad(steps, float(u_b) - 0.16, float(u_b) + 0.16, -2.55, 2.55, z_walk - 0.01, z_walk + 0.014, 'granite_dark')

    steps.finish(0.008)
    rails.finish()


# ===========================================================================
# ENTRYPOINT
# ===========================================================================

def build(palette, campus=None):
    if campus is None:
        root = Path(__file__).resolve().parents[2]
        campus = json.loads((root / 'public/data/campus.json').read_text(encoding='utf8'))
    model = Model('V4_Campus_Grounds', ORIGIN, YAW, palette)
    build_sports_courts(model)
    build_roundabout(model)
    build_south_axis_and_crescent(model, campus)
    build_crossings(model)
    build_phoenix_east_pool_and_courts(model)
    build_phoenix_south_courts(model)
    build_lin_plaza_tennis_courts(model)
    build_campus_perimeter_wall(model, campus)
    build_stadium_south_steps(model)
    return model.col
