"""HQU Xiamen Campus Academic & Research Laboratory Complex V4
(All 7 academic_lab buildings in public/data/campus.json:
  1. rel_6140107          机电信息实验大楼
  2. way_410479775        泛华科技大楼
  3. way_410484806        李朝耀大楼
  4. civil_lab_jinlun     土木学科实验大楼
  5. fire_resist_lab      结构抗火实验室
  6. comprehensive_lab_nw 综合实验大楼
  7. arch_discipline_lab  建筑学科实验大楼)

Watertight metre-based closed solids via hero_geometry_v4.py. Zero rendering in this module.
"""
import json
import math
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from hero_geometry_v4 import Model, offset_loop

ROOT = Path(__file__).resolve().parents[2]

TARGET_IDS = (
    'rel_6140107',
    'way_410479775',
    'way_410484806',
    'civil_lab_jinlun',
    'fire_resist_lab',
    'comprehensive_lab_nw',
    'arch_discipline_lab',
)

BUILDING_META = {
    'rel_6140107':          ('机电信息实验大楼', 'ME_Lab',   20.5, 5),
    'way_410479775':        ('泛华科技大楼',     'Fanhua',   34.0, 9),
    'way_410484806':        ('李朝耀大楼',       'LCY_Anx',  20.0, 5),
    'civil_lab_jinlun':     ('土木学科实验大楼', 'CivilLab', 21.5, 5),
    'fire_resist_lab':      ('结构抗火实验室',   'FireLab',  16.5, 3),
    'comprehensive_lab_nw': ('综合实验大楼',     'CompLab',  44.5, 12),
    'arch_discipline_lab':  ('建筑学科实验大楼', 'ArchLab',  18.5, 4),
}

# Center of the 7-building Academic Labs cluster in Blender world coordinates (bx=wx, by=-wz)
CLUSTER_ORIGIN = (22.0, 265.0, 0.0)


def load_al_buildings():
    """Load all 7 target academic_lab buildings from public/data/campus.json in canonical order."""
    doc = json.loads((ROOT / 'public/data/campus.json').read_text(encoding='utf8'))
    by_id = {b['id']: b for b in doc['buildings'] if b['id'] in TARGET_IDS}
    assert len(by_id) == 7, f'Expected 7 target academic_lab buildings, got {len(by_id)}'
    return [by_id[k] for k in TARGET_IDS]


def _ccw_blender(ring):
    """Convert Three.js (wx, wz) closed ring to strictly CCW Blender (bx, by) = (wx, -wz) open list."""
    pts = [(float(p[0]), -float(p[1])) for p in ring[:-1]]
    n = len(pts)
    area2 = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if area2 < 0:
        pts.reverse()
    return pts


def _cw_blender(ring):
    pts = _ccw_blender(ring)
    pts.reverse()
    return pts


def _poly_prism_general(part, outer_ccw, z0, z1, mat, holes_cw=None):
    """Watertight extruded prism for ANY simple concave polygon with optional holes using
    Blender's tessellate_polygon. Produces strictly manifold closed solid with zero degenerate faces.
    """
    rings = [outer_ccw]
    if holes_cw:
        rings.extend(holes_cw)
    # Build flat vertex list: bottom ring verts then top ring verts
    flat_xy = []
    ring_ranges = []
    for r in rings:
        start = len(flat_xy)
        flat_xy.extend(r)
        ring_ranges.append((start, len(r)))
    N = len(flat_xy)

    poly_vecs = [[Vector((x, y, 0.0)) for x, y in r] for r in rings]
    tris = tessellate_polygon(poly_vecs)

    pts = [(x, y, z0) for x, y in flat_xy] + [(x, y, z1) for x, y in flat_xy]
    faces = []
    # Top cap (CCW looking from +Z) and Bottom cap (reversed)
    for a, b, c in tris:
        # Ensure positive 2D signed area for top cap
        ax, ay = flat_xy[a]
        bx, by = flat_xy[b]
        cx, cy = flat_xy[c]
        area2 = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area2) < 1e-8:
            continue
        if area2 > 0:
            faces.append((N + a, N + b, N + c))
            faces.append((c, b, a))
        else:
            faces.append((N + a, N + c, N + b))
            faces.append((b, c, a))

    # Side walls for each ring (outer is CCW -> outward normal to right; hole is CW -> inward to hole)
    for start, count in ring_ranges:
        for i in range(count):
            j = (i + 1) % count
            v0, v1 = start + i, start + j
            faces.append((v0, v1, N + v1, N + v0))
    part.solid(pts, faces, mat)


def _safe_offset(poly, shift):
    """Mitered parallel offset with clamping for reflex vertices to prevent spike blowups."""
    n = len(poly)
    out = []
    for i in range(n):
        a = poly[i - 1]
        b = poly[i]
        c = poly[(i + 1) % n]
        dx1, dy1 = b[0] - a[0], b[1] - a[1]
        dx2, dy2 = c[0] - b[0], c[1] - b[1]
        l1, l2 = math.hypot(dx1, dy1), math.hypot(dx2, dy2)
        n1x, n1y = -dy1 / l1, dx1 / l1
        n2x, n2y = -dy2 / l2, dx2 / l2
        denom = 1.0 + n1x * n2x + n1y * n2y
        if denom < 0.25:
            denom = 0.25
        scale = max(-2.2 * abs(shift), min(2.2 * abs(shift), shift / denom))
        out.append((b[0] + (n1x + n2x) * scale, b[1] + (n1y + n2y) * scale))
    return out


def _parapet_ring(part, poly_ccw, thickness, z0, z1, mat, outer_shift=0.0):
    """Watertight mitered parapet ring around a CCW polygon."""
    outer = _safe_offset(poly_ccw, -outer_shift) if abs(outer_shift) > 1e-6 else list(poly_ccw)
    inner = _safe_offset(poly_ccw, thickness - outer_shift)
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
        faces.append((i, j, n + j, n + i))
        faces.append((n + i, n + j, 3 * n + j, 3 * n + i))
        faces.append((2 * n + i, 2 * n + j, j, i))
        faces.append((3 * n + i, 3 * n + j, 2 * n + j, 2 * n + i))
    part.solid(pts, faces, mat)


def _edge_frame(a, b):
    """Unit tangent (tx, ty), outward normal (nx, ny) for CCW edge a->b, and length L."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = ty, -tx
    return (tx, ty), (nx, ny), L


def _edge_pt(a, b, u, n):
    (tx, ty), (nx, ny), _ = _edge_frame(a, b)
    return (a[0] + tx * u + nx * n, a[1] + ty * u + ny * n)


def _edge_box(part, a, b, u0, u1, n0, n1, z0, z1, mat):
    """Watertight box aligned to CCW edge a->b.
    u in [u0, u1] along edge from a toward b;
    n in [n0, n1] along outward normal (negative = inside building, positive = outward).
    """
    if u1 - u0 < 1e-4 or n1 - n0 < 1e-4 or z1 - z0 < 1e-4:
        return
    (tx, ty), (nx, ny), _ = _edge_frame(a, b)
    def pt(u, n):
        return (a[0] + tx * u + nx * n, a[1] + ty * u + ny * n)
    xy = [pt(u0, n0), pt(u1, n0), pt(u1, n1), pt(u0, n1)]
    part.prism(xy, z0, z1, mat)


def _quad_pt(q, s, t):
    """Bilinear map on CCW quad [p0, p1, p2, p3]: s along 0->1, t from 0->1 toward 3->2."""
    p0, p1, p2, p3 = q
    x0 = p0[0] + (p1[0] - p0[0]) * s
    y0 = p0[1] + (p1[1] - p0[1]) * s
    x1 = p3[0] + (p2[0] - p3[0]) * s
    y1 = p3[1] + (p2[1] - p3[1]) * s
    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def _quad_prism(part, q, s0, s1, t0, t1, z0, z1, mat):
    xy = [_quad_pt(q, s0, t0), _quad_pt(q, s1, t0), _quad_pt(q, s1, t1), _quad_pt(q, s0, t1)]
    part.prism(xy, z0, z1, mat)


def _edge_railing(part, a, b, u0, u1, n_pos, z0, h=1.10, mat='steel', rails=3, post_step=2.0):
    """Watertight tubular metal architectural guardrail along edge a->b."""
    if u1 - u0 < 0.4:
        return
    # Top rail + intermediate horizontal bars
    for k in range(rails):
        zr = z0 + h * (0.28 + 0.72 * (k / max(1, rails - 1)))
        bar_h = 0.055 if k == rails - 1 else 0.032
        _edge_box(part, a, b, u0, u1, n_pos - 0.025, n_pos + 0.025, zr - bar_h * 0.5, zr + bar_h * 0.5, mat)
    # Posts
    n_posts = max(2, int(round((u1 - u0) / post_step)) + 1)
    for i in range(n_posts):
        up = u0 + (u1 - u0) * i / (n_posts - 1)
        _edge_box(part, a, b, up - 0.028, up + 0.028, n_pos - 0.028, n_pos + 0.028, z0, z0 + h, mat)


def _edge_louvers(part, a, b, u0, u1, n0, n1, z0, z1, mat='louver_dark', pitch=0.18, slat_t=0.036):
    """Watertight horizontal louver blades between z0 and z1."""
    count = max(2, int((z1 - z0) / pitch))
    step = (z1 - z0) / count
    for k in range(count):
        zc = z0 + (k + 0.5) * step
        _edge_box(part, a, b, u0, u1, n0, n1, zc - slat_t * 0.5, zc + slat_t * 0.5, mat)


def _edge_steps(part, a, b, u0, u1, n_start, n_depth, z0, z1, steps=4, mat='granite_step'):
    """Watertight stepped stone staircase projecting from n_start to n_start+n_depth."""
    dz = (z1 - z0) / steps
    dn = n_depth / steps
    for i in range(steps):
        _edge_box(part, a, b, u0, u1, n_start, n_start + n_depth - i * dn,
                  z0 + i * dz, z0 + (i + 1) * dz, mat)


def _bay_lframe_window(parts, a, b, u0, u1, z0, z1, n_wall=0.0,
                       wall_mat='ashlar0', mullion_mat='white_frame',
                       spandrel_mat='spandrel_taupe', louver_mat='louver_dark',
                       has_ac_box=True):
    """HQU academic lab signature bay (verified on ME Lab ref_01/ref_15 & Civil Lab ref_09):
    - Proud stone structural surround (spandrel beam + vertical pier)
    - Recessed dark shadow core + glazing plane
    - Crisp white vertical L-frame mullion splitting left narrow casement + AC louver grille
      from right wide 2-pane window + recessed horizontal-ribbed spandrel panel.
    """
    p_shell, p_wtrim, p_glass, p_metal = parts[:4]
    p_spandrel = parts[4] if len(parts) > 4 else p_shell
    W = u1 - u0
    H = z1 - z0
    if W < 1.8 or H < 2.2:
        return
    # Horizontal spandrel slab band at bottom (0.85m) and pier at left/right (0.45m each)
    pier = min(0.46, W * 0.12)
    beam_h = min(0.72, H * 0.20)
    # Stone pier left & right (2cm architectural expansion reveal between bays -> zero coplanar overlap!)
    _edge_box(p_shell, a, b, u0 + 0.01, u0 + pier, n_wall - 0.55, n_wall, z0 + 0.01, z1 - 0.01, wall_mat)
    _edge_box(p_shell, a, b, u1 - pier, u1 - 0.01, n_wall - 0.55, n_wall, z0 + 0.01, z1 - 0.01, wall_mat)
    _edge_box(p_shell, a, b, u0 + pier + 0.005, u1 - pier - 0.005, n_wall - 0.55, n_wall, z1 - beam_h, z1 - 0.01, wall_mat)
    # Recessed bay bounds
    bu0, bu1 = u0 + pier, u1 - pier
    bz0, bz1 = z0, z1 - beam_h
    bw = bu1 - bu0
    bh = bz1 - bz0
    # Split ratio: left ~28% narrow casement + AC louver, right ~72% wide window + ribbed sill
    u_split = bu0 + bw * 0.28
    z_sill = bz0 + bh * 0.30
    z_transom = bz1 - bh * 0.22

    # White L-frame mullion (vertical divider + horizontal transom + sill trim)
    _edge_box(p_wtrim, a, b, u_split - 0.08, u_split + 0.08, n_wall - 0.42, n_wall - 0.14, bz0, bz1, mullion_mat)
    _edge_box(p_wtrim, a, b, bu0, u_split, n_wall - 0.40, n_wall - 0.16, z_sill - 0.06, z_sill + 0.06, mullion_mat)
    _edge_box(p_wtrim, a, b, bu0, bu1, n_wall - 0.42, n_wall - 0.22, z_transom - 0.05, z_transom + 0.05, mullion_mat)

    # Left bottom: AC louver grille
    if has_ac_box:
        _edge_louvers(p_metal, a, b, bu0 + 0.06, u_split - 0.08, n_wall - 0.36, n_wall - 0.18,
                      bz0 + 0.06, z_sill - 0.06, louver_mat, pitch=0.14, slat_t=0.03)
    # Right bottom: recessed horizontal-ribbed warm taupe spandrel apron + proud sill drip ledge (+0.08m shadow!)
    _edge_box(p_spandrel, a, b, u_split + 0.08, bu1, n_wall - 0.46, n_wall - 0.28, bz0, z_sill, spandrel_mat)
    _edge_box(p_wtrim, a, b, bu0, bu1, n_wall - 0.44, n_wall + 0.06, z_sill - 0.06, z_sill + 0.05, mullion_mat)
    _edge_box(p_wtrim, a, b, bu0, bu1, n_wall - 0.46, n_wall + 0.06, bz1 - 0.06, bz1 + 0.02, mullion_mat)

    # Glazing plane (recessed cleanly behind frames)
    _edge_box(p_glass, a, b, bu0 + 0.03, u_split - 0.08, n_wall - 0.48, n_wall - 0.41, z_sill + 0.04, bz1 - 0.04, 'glazing')
    _edge_box(p_glass, a, b, u_split + 0.08, bu1 - 0.03, n_wall - 0.48, n_wall - 0.41, z_sill + 0.04, bz1 - 0.04, 'glazing')

    # Dark aluminum window mullions inside glazing
    um = (u_split + 0.08 + bu1) * 0.5
    _edge_box(p_metal, a, b, um - 0.035, um + 0.035, n_wall - 0.44, n_wall - 0.34, z_sill + 0.04, bz1 - 0.04, 'teal_frame')
    _edge_box(p_metal, a, b, bu0, bu1, n_wall - 0.45, n_wall - 0.35, bz1 - 0.08, bz1, 'teal_frame')


def _bay_ribbon_window(parts, a, b, u0, u1, z0, z1, n_wall=0.0,
                       wall_mat='tile_cream', sill_mat='ashlar1', frame_mat='teal_frame',
                       spandrel_h=1.15, recess=0.42, panes=3, overhang=0.0):
    """Clean modern research lab horizontal ribbon window bay with stone piers & deep recessed glazing."""
    p_shell, p_trim, p_glass, p_metal = parts[:4]
    W = u1 - u0
    H = z1 - z0
    if W < 1.2 or H < 2.0:
        return
    pier = min(0.42, W * 0.13)
    _edge_box(p_shell, a, b, u0 + 0.01, u0 + pier, n_wall - recess - 0.18, n_wall, z0 + 0.01, z1 - 0.01, wall_mat)
    _edge_box(p_shell, a, b, u1 - pier, u1 - 0.01, n_wall - recess - 0.18, n_wall, z0 + 0.01, z1 - 0.01, wall_mat)
    _edge_box(p_shell, a, b, u0 + pier + 0.005, u1 - pier - 0.005, n_wall - recess - 0.18, n_wall, z0 + 0.01, z0 + spandrel_h, sill_mat)
    head_h = min(0.48, H * 0.14)
    _edge_box(p_shell, a, b, u0 + pier + 0.005, u1 - pier - 0.005, n_wall - recess - 0.18, n_wall, z1 - head_h, z1 - 0.01, wall_mat)

    bu0, bu1 = u0 + pier, u1 - pier
    bz0, bz1 = z0 + spandrel_h, z1 - head_h
    if bz1 - bz0 < 0.6 or bu1 - bu0 < 0.5:
        return
    # Window sill drip cap & optional sunshade overhang
    _edge_box(p_trim, a, b, bu0 - 0.04, bu1 + 0.04, n_wall - recess, n_wall + 0.06, bz0 - 0.06, bz0 + 0.03, 'white_frame')
    if overhang > 0.02:
        _edge_box(p_trim, a, b, bu0 - 0.06, bu1 + 0.06, n_wall - 0.10, n_wall + overhang, bz1 - 0.05, bz1 + 0.08, 'white_frame')

    # Recessed glass + vertical & horizontal mullions
    _edge_box(p_glass, a, b, bu0 + 0.02, bu1 - 0.02, n_wall - recess - 0.04, n_wall - recess + 0.03, bz0 + 0.03, bz1 - 0.03, 'glazing')
    _edge_box(p_metal, a, b, bu0, bu1, n_wall - recess - 0.02, n_wall - recess + 0.08, bz0, bz0 + 0.06, frame_mat)
    _edge_box(p_metal, a, b, bu0, bu1, n_wall - recess - 0.02, n_wall - recess + 0.08, bz1 - 0.06, bz1, frame_mat)
    zt = bz1 - (bz1 - bz0) * 0.26
    _edge_box(p_metal, a, b, bu0, bu1, n_wall - recess - 0.02, n_wall - recess + 0.08, zt - 0.03, zt + 0.03, frame_mat)
    for k in range(1, panes):
        um = bu0 + (bu1 - bu0) * k / panes
        _edge_box(p_metal, a, b, um - 0.03, um + 0.03, n_wall - recess - 0.02, n_wall - recess + 0.09, bz0, bz1, frame_mat)


def _curtain_wall_strip(p_glass, p_metal, a, b, u0, u1, z0, z1, n_face=0.0,
                        u_pitch=1.65, z_pitch=1.80, glass_mat='glazing', frame_mat='metal',
                        spandrel_zs=None, spandrel_h=0.65):
    """True-depth glass curtain wall with recessed dark spandrel bands + proud exterior mullions."""
    W = u1 - u0
    H = z1 - z0
    if W < 0.6 or H < 0.6:
        return
    # Continuous recessed glazing sheet
    _edge_box(p_glass, a, b, u0 + 0.04, u1 - 0.04, n_face - 0.14, n_face - 0.06, z0 + 0.04, z1 - 0.04, glass_mat)
    # Spandrel bands behind glazing at floor slabs
    if spandrel_zs:
        for zs in spandrel_zs:
            if z0 < zs < z1:
                _edge_box(p_metal, a, b, u0 + 0.04, u1 - 0.04, n_face - 0.30, n_face - 0.15,
                          max(z0, zs - spandrel_h * 0.5), min(z1, zs + spandrel_h * 0.5), 'spandrel')
    # Vertical mullions
    nu = max(2, int(round(W / u_pitch)) + 1)
    for i in range(nu):
        u = u0 + W * i / (nu - 1)
        mw = 0.075 if (i == 0 or i == nu - 1) else 0.048
        _edge_box(p_metal, a, b, u - mw, u + mw, n_face - 0.12, n_face + 0.04, z0, z1, frame_mat)
    # Horizontal transoms
    nz = max(2, int(round(H / z_pitch)) + 1)
    for j in range(nz):
        z = z0 + H * j / (nz - 1)
        mh = 0.070 if (j == 0 or j == nz - 1) else 0.040
        _edge_box(p_metal, a, b, u0, u1, n_face - 0.10, n_face + 0.03, z - mh, z + mh, frame_mat)


def _planter_shrub_dome(part, cx, cy, z0, rx, ry, h, mat='courtyard_green', segs=10):
    """Watertight multi-ring hemispherical dome shrub for architectural stepped granite planters."""
    rings = []
    lat_fracs = (0.0, 0.34, 0.66, 0.88)
    for frac in lat_fracs:
        ang = frac * (math.pi * 0.5)
        sc = max(0.18, math.cos(ang))
        zz = z0 + h * math.sin(ang)
        rings.append([
            (cx + rx * sc * math.cos(2.0 * math.pi * k / segs),
             cy + ry * sc * math.sin(2.0 * math.pi * k / segs), zz)
            for k in range(segs)
        ])
    part.loft(rings, mat, caps=True)


def _sloped_glass_balustrade(p_glass, p_metal, a, b, u_rail, n_bot, z_bot, n_top, z_top, h_rail=0.98, n_posts=5):
    """Watertight sloped stainless steel handrail + tempered glass panel balustrade along normal n."""
    p0 = _edge_pt(a, b, u_rail, n_bot)
    p1 = _edge_pt(a, b, u_rail, n_top)
    # Continuous top stainless pipe rail + mid horizontal rail
    p_metal.rod((p0[0], p0[1], z_bot + h_rail), (p1[0], p1[1], z_top + h_rail), 0.058, 'silver', sides=8)
    p_metal.rod((p0[0], p0[1], z_bot + h_rail * 0.50), (p1[0], p1[1], z_top + h_rail * 0.50), 0.026, 'steel', sides=6)
    # Vertical posts grounded on steps
    for k in range(n_posts):
        t = k / max(1, n_posts - 1)
        nk = n_bot + (n_top - n_bot) * t
        zk = z_bot + (z_top - z_bot) * t
        pk = _edge_pt(a, b, u_rail, nk)
        p_metal.rod((pk[0], pk[1], zk - 0.02), (pk[0], pk[1], zk + h_rail), 0.048, 'silver', sides=6)
    # Sloped tempered glass infill panel (6-face closed solid)
    ht = 0.012
    q_lo0 = _edge_pt(a, b, u_rail - ht, n_bot - 0.06)
    q_hi0 = _edge_pt(a, b, u_rail - ht, n_top + 0.06)
    q_lo1 = _edge_pt(a, b, u_rail + ht, n_bot - 0.06)
    q_hi1 = _edge_pt(a, b, u_rail + ht, n_top + 0.06)
    pts_g = [
        (q_lo0[0], q_lo0[1], z_bot + 0.14), (q_hi0[0], q_hi0[1], z_top + 0.14),
        (q_hi0[0], q_hi0[1], z_top + h_rail - 0.08), (q_lo0[0], q_lo0[1], z_bot + h_rail - 0.08),
        (q_lo1[0], q_lo1[1], z_bot + 0.14), (q_hi1[0], q_hi1[1], z_top + 0.14),
        (q_hi1[0], q_hi1[1], z_top + h_rail - 0.08), (q_lo1[0], q_lo1[1], z_bot + h_rail - 0.08),
    ]
    faces_g = [
        (0, 1, 2, 3), (4, 7, 6, 5),
        (0, 4, 5, 1), (3, 2, 6, 7),
        (0, 3, 7, 4), (1, 5, 6, 2),
    ]
    p_glass.solid(pts_g, faces_g, 'glazing')


# ==============================================================================
# 1. rel_6140107 — 机电信息实验大楼 (9,909 m², 5F dual-courtyard complex)
# ==============================================================================
def build_me_lab(b, parts_all):
    p_osm, p_core, p_shell, p_shell2, p_spandrel, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])
    hole_cw = [_cw_blender(h) for h in b.get('holes', [])]
    hole_ccw = [_ccw_blender(h) for h in b.get('holes', [])]

    # Exact OSM footprint plinth (verified < 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth', hole_cw)

    # V8.0 1:1 GIS/VR FIX (S11.png, V26.png, T09_labs.png):
    # Open the monumental SW central sky-pergola atrium & 3F flanking wings cleanly into the NW courtyard (hole_ccw[0])!
    # The 5F main body forms a C-shaped simple CCW polygon around the open sky atrium:
    #   - u in [0.0, 6.0]: 5F NW-SW corner tower
    #   - u in [6.0, 21.2]: stepped back to n=-10.5m behind the 3F terracotta curved drum wing so blue sky crowns the lintel
    #   - u in [21.2, 54.6]: 100% OPEN TO THE SKY through the 4-column white louver pergola into hole_ccw[0] courtyard
    #   - u in [54.6, 65.0]: 3F deep-blue reflective glass curtain-wall wing (flat roof at z=12.4m, open sky above)
    #   - u in [65.0, 126.74]: 5F SE-SW wing with cantilevered gallery overhang & double-height red-brick portal
    a0, c0 = outer[0], outer[1]
    hc0 = hole_ccw[0]
    outer_c = [
        outer[0],
        _edge_pt(a0, c0, 6.0, 0.0),
        _edge_pt(a0, c0, 6.0, -10.5),
        _edge_pt(a0, c0, 21.2, -10.5),
        hc0[0],
        hc0[3],
        hc0[2],
        hc0[1],
        _edge_pt(a0, c0, 65.0, 0.0),
    ] + outer[1:]

    # Recessed dark shadow core for 5F C-shaped main body:
    # - 5F (z=15.35..19.35m): full inset 0.72m across all edges including SE e05 top ribbon
    # - 3F-4F (z=8.25..15.35m): notches SE e05 center entrance bay (u=37.8..49.6m) back to n=-3.40m for deep open loggia
    # - 1F-2F (z=0.20..8.25m): sets SW Segment B back 1.65m for red-brick portal AND notches SE e05 (u=32.4..55.3m)
    #   back to n=-3.90m for the 2F 4-bay recessed glass entrance lobby, left piloti & right racing-team workshop!
    a5, c5 = outer[5], outer[6]
    outer_c_in = _safe_offset(outer_c, 0.72)
    def _notch_e05(poly, u0_n, u1_n, depth_n):
        return (
            poly[:14]
            + [
                _edge_pt(a5, c5, u0_n, -0.72),
                _edge_pt(a5, c5, u0_n, depth_n),
                _edge_pt(a5, c5, u1_n, depth_n),
                _edge_pt(a5, c5, u1_n, -0.72),
            ]
            + poly[14:]
        )
    _poly_prism_general(p_core, outer_c_in, 15.35, 19.35, 'core')
    outer_c_in_mid = _notch_e05(outer_c_in, 37.8, 49.6, -3.40)
    _poly_prism_general(p_core, outer_c_in_mid, 8.25, 15.35, 'core')
    (tx0, ty0), (nx0, ny0), _ = _edge_frame(a0, c0)
    outer_c_in_sw = list(outer_c_in)
    # Indices 8 and 9 in outer_c are the Segment B SW edge (u=65.0 -> outer[1])
    outer_c_in_sw[8] = (outer_c_in[8][0] - nx0 * 1.15, outer_c_in[8][1] - ny0 * 1.15)
    outer_c_in_sw[9] = (outer_c_in[9][0] - nx0 * 1.15, outer_c_in[9][1] - ny0 * 1.15)
    outer_c_in_low = _notch_e05(outer_c_in_sw, 32.4, 55.3, -3.90)
    _poly_prism_general(p_core, outer_c_in_low, 0.20, 8.25, 'core')
    # Close shadow backing directly behind flanking 3F windows in z=7.15..8.25m
    _edge_box(p_core, a5, c5, 32.5, 37.9, -1.20, -0.78, 7.15, 8.25, 'core')
    _edge_box(p_core, a5, c5, 49.5, 55.2, -1.20, -0.78, 7.15, 8.25, 'core')

    # Courtyard ground paving within the exact NW OSM courtyard opening (verified on Batch 2 #166/#167).
    for hc in hole_ccw:
        courtyard_floor = _safe_offset(hc, -0.38)
        _poly_prism_general(p_trim, courtyard_floor, 0.025, 0.14, 'paving')
        cx_h = sum(x for x, _ in courtyard_floor) / len(courtyard_floor)
        cy_h = sum(y for _, y in courtyard_floor) / len(courtyard_floor)
        (txh, tyh), _, _ = _edge_frame(hc[0], hc[1])
        ang_h = math.atan2(tyh, txh)
        p_metal.box((cx_h + 7.5, cy_h - 6.8, 1.55), (10.2, 5.2, 2.85), 'concrete_dark', ang_h)
        p_trim.box((cx_h + 7.5, cy_h - 6.8, 3.05), (10.5, 5.5, 0.18), 'concrete_slab', ang_h)

    # The southeast U-shaped courtyard is the open notch in the concave OSM outline (between outer vertices 2..6).
    if len(outer) >= 7:
        se_court = outer[2:7]
        area2 = sum(se_court[i][0] * se_court[(i + 1) % len(se_court)][1] -
                    se_court[(i + 1) % len(se_court)][0] * se_court[i][1]
                    for i in range(len(se_court)))
        if area2 < 0:
            se_court.reverse()
        se_floor = _safe_offset(se_court, -0.38)
        _poly_prism_general(p_trim, se_floor, 0.025, 0.14, 'paving')

    # Roof deck slab & perimeter parapet strictly on the C-shaped 5F body (ZERO solid roof over the open sky pergola!)
    _poly_prism_general(p_roof, _safe_offset(outer_c, 0.35), 19.35, 19.72, 'roof_tile_tan')
    _parapet_ring(p_shell, outer_c, 0.42, 19.45, 20.50, 'ashlar1')
    _parapet_ring(p_trim, outer_c, 0.50, 20.46, 20.62, 'white_frame', outer_shift=0.05)

    # Floor elevations: 1F=0.20..4.30, 2F=4.30..8.10, 3F=8.10..11.90, 4F=11.90..15.70, 5F=15.70..19.50
    Z_FL = [0.20, 4.30, 8.10, 11.90, 15.70, 19.50]
    win_parts_s = (p_shell, p_wtrim, p_glass, p_metal, p_spandrel)
    win_parts_n = (p_shell2, p_wtrim, p_glass, p_metal, p_spandrel)

    # Clad the newly exposed 5F C-notch return facades around the open atrium so ZERO dark core ever shows!
    notch_return_edges = [
        (outer_c[1], outer_c[2]),  # u=6.0 return inward
        (outer_c[2], outer_c[3]),  # n=-10.5 stepped SW wall behind terracotta drum
        (outer_c[3], outer_c[4]),  # u=21.2 left atrium side wall
        (outer_c[7], outer_c[8]),  # u=65.0 right side wall behind 3F blue glass wing
    ]
    for ra, rc in notch_return_edges:
        _, _, rL = _edge_frame(ra, rc)
        nb_r = max(2, int(round(rL / 5.2)))
        for bi in range(nb_r):
            bu0, bu1 = rL * bi / nb_r, rL * (bi + 1) / nb_r
            for fl in range(5):
                _bay_ribbon_window(win_parts_n, ra, rc, bu0, bu1, Z_FL[fl], Z_FL[fl + 1], n_wall=0.0,
                                   wall_mat='ashlar1', sill_mat='ashlar0', panes=3)

    # Walk all 14 outer edges!
    n_out = len(outer)
    for ei in range(n_out):
        a, c = outer[ei], outer[(ei + 1) % n_out]
        _, _, L = _edge_frame(a, c)
        # Base granite plinth skirt (skip open grand staircase portals on SW ei==0 & SE ei==5!)
        if ei == 0:
            _edge_box(p_shell, a, c, 0.02, 6.0, 0.005, 0.06, 0.18, 0.85, 'granite_plinth')
            _edge_box(p_shell, a, c, 64.8, L - 0.02, 0.005, 0.06, 0.18, 0.85, 'granite_plinth')
        elif ei == 5:
            _edge_box(p_shell, a, c, 0.02, 32.45, 0.005, 0.06, 0.18, 0.85, 'granite_plinth')
            _edge_box(p_shell, a, c, 55.25, L - 0.02, 0.005, 0.06, 0.18, 0.85, 'granite_plinth')
        else:
            _edge_box(p_shell, a, c, 0.02, L - 0.02, 0.005, 0.06, 0.18, 0.85, 'granite_plinth')

        if ei == 0:
            # ==================================================================
            # SIGNATURE SW CANAL FRONTAGE (L=126.74m) — V8.0 1:1 REBUILD (S11.png, V26.png, T09_labs.png)
            # ==================================================================
            # NW-SW corner 5F stair tower (u=0..6.0m)
            _edge_box(p_shell, a, c, 0.0, 6.0, -0.75, 0.06, 0.20, 21.40, 'ashlar0')
            _edge_box(p_trim, a, c, 0.0, 6.0, -0.75, 0.12, 21.35, 21.55, 'white_frame')

            # 1) FOUR MONUMENTAL SQUARE GRANITE COLUMNS + FAR-LEFT PIER + TOP SKY PERGOLA (S11.png & V26.png!)
            # Monumental horizontal lintel beam across entire portal + wings (u=5.8..65.2m, z=12.10..13.38m)
            _edge_box(p_shell, a, c, 5.8, 65.2, -0.82, 0.68, 12.10, 13.38, 'ashlar0')
            _edge_box(p_trim, a, c, 5.8, 65.2, -0.86, 0.74, 13.34, 13.52, 'white_frame')
            # Rear horizontal cross-beam at top of open atrium (n=-17.2..-16.1m, z=12.10..13.20m)
            _edge_box(p_shell, a, c, 21.2, 55.8, -17.20, -16.10, 12.10, 13.20, 'ashlar0')
            # Longitudinal overhead tie-beams linking the 2 central columns front-to-back & side framing beams
            for u_beam in (23.2, 34.0, 45.4, 55.6):
                _edge_box(p_shell, a, c, u_beam - 0.42, u_beam + 0.42, -16.80, -0.40, 11.95, 13.15, 'ashlar0')
            # 4 iconic monumental tall square granite front columns (u=23.2, 34.0, 45.4, 55.6) + far-left framing column (u=12.6)
            for uc in (12.6, 23.2, 34.0, 45.4, 55.6):
                z_col_bot = 0.18 if uc in (12.6, 23.2, 55.6) else 2.18
                _edge_box(p_shell, a, c, uc - 0.60, uc + 0.60, -0.62, 0.58, z_col_bot, 12.14, 'ashlar0')
                # Crisp recessed reveal band & stone base collar on front giant columns
                _edge_box(p_trim, a, c, uc - 0.66, uc + 0.66, -0.68, 0.64, z_col_bot, z_col_bot + 0.45, 'granite_plinth')
                _edge_box(p_trim, a, c, uc - 0.64, uc + 0.64, -0.66, 0.62, 11.75, 12.14, 'white_frame')
            # 2 monumental rear square granite columns standing on 2F atrium terrace (u=34.0, 45.4 at n=-16.65m, V26.png!)
            for uc in (34.0, 45.4):
                _edge_box(p_shell, a, c, uc - 0.52, uc + 0.52, -17.15, -16.15, 4.24, 12.14, 'ashlar0')
                _edge_box(p_trim, a, c, uc - 0.58, uc + 0.58, -17.20, -16.10, 4.24, 4.65, 'granite_plinth')
            # 28 Crisp Pure-White Open Sky Pergola Louver Beams spanning front-to-back across all 3 open sky bays!
            # (Clarity to blue sky + sharp striped shadow projection — exact match to S11.png & V26.png!)
            louver_bays = [
                (24.0, 33.2, 9),   # Left sky louver bay
                (34.8, 44.6, 10),  # Central grand stair sky louver bay
                (46.2, 54.8, 9),   # Right sky louver bay
            ]
            for ub0, ub1, n_louv in louver_bays:
                for li in range(n_louv):
                    ul = ub0 + (ub1 - ub0) * (li + 0.5) / n_louv
                    _edge_box(p_trim, a, c, ul - 0.11, ul + 0.11, -16.35, -0.60, 12.22, 12.96, 'white_frame')
            # Transverse white purlin tie-bars under the louvers at mid-span for structural crispness
            for n_tie in (-5.6, -11.2):
                _edge_box(p_trim, a, c, 23.4, 55.4, n_tie - 0.14, n_tie + 0.14, 12.05, 12.35, 'white_frame')

            # 2) THREE-PART MONUMENTAL GRANITE GRAND STAIRCASE GROUP (1:1 V26.png & S11.png!)
            # Centered at u=39.7m (matching official GIS stair cluster u=40.23m, span u=25.4..55.0m!)
            # Grounded foreground granite arrival plaza apron (z=0.00..0.18m, n=+3.20..+6.80m)
            _edge_box(p_trim, a, c, 16.5, 62.5, 3.15, 6.80, 0.00, 0.18, 'paving')
            _edge_box(p_wtrim, a, c, 16.5, 62.5, 6.72, 6.88, 0.00, 0.16, 'granite_step')

            # 2a. Central Wide Double-Flight Grand Staircase (24 total steps: 12 lower + mid-landing + 12 upper -> z=4.26m!)
            z_base = 0.18
            n_st1 = 12
            riser = 0.170
            tread1 = 0.450
            z_mid = z_base + n_st1 * riser   # 2.220m
            n_f1_bot = 3.20
            n_f1_top = n_f1_bot - n_st1 * tread1  # -2.20m
            # Lower flight (u=31.0..48.4m = 17.4m wide, grounded solid mass from z=0.02m)
            for si in range(n_st1):
                zs0 = 0.02 if si == 0 else (z_base + si * riser)
                zs1 = z_base + (si + 1) * riser
                nf = n_f1_bot - si * tread1
                _edge_box(p_trim, a, c, 31.0, 48.4, n_f1_top - 0.10, nf, zs0, zs1, 'granite_step')
                _edge_box(p_wtrim, a, c, 31.0, 48.4, nf - tread1, nf + 0.02, zs1 - 0.032, zs1, 'concrete_slab')
            # Mid-landing platform (n=-2.20..-5.00m, z=0.02..2.22m, u=31.0..48.4m)
            _edge_box(p_trim, a, c, 31.0, 48.4, -5.05, n_f1_top + 0.02, 0.02, z_mid, 'granite_step')
            # Upper flight (12 steps, n=-5.00..-11.00m, z=2.22..4.26m, u=34.2..45.2m = 11.0m wide between central columns!)
            n_st2 = 12
            tread2 = 0.500
            z_top_atrium = z_mid + n_st2 * riser  # 4.260m (exact 2F podium/atrium level!)
            n_f2_bot = -5.00
            n_f2_top = n_f2_bot - n_st2 * tread2  # -11.00m
            for si in range(n_st2):
                zs0 = 0.02 if si == 0 else (z_mid + si * riser)
                zs1 = z_mid + (si + 1) * riser
                nf = n_f2_bot - si * tread2
                _edge_box(p_trim, a, c, 34.2, 45.2, n_f2_top - 0.10, nf, zs0, zs1, 'granite_step')
                _edge_box(p_wtrim, a, c, 34.2, 45.2, nf - tread2, nf + 0.02, zs1 - 0.032, zs1, 'concrete_slab')
            # Top 2F Open Atrium Podium Terrace Deck (n=-11.00..-18.60m, z=0.02..4.26m, u=22.6..56.0m)
            _edge_box(p_shell, a, c, 22.6, 56.0, -18.60, n_f2_top + 0.02, 0.02, z_top_atrium - 0.18, 'ashlar1')
            _edge_box(p_trim, a, c, 22.6, 56.0, -18.60, n_f2_top + 0.02, z_top_atrium - 0.18, z_top_atrium, 'granite_step')
            # Courtyard-overlook stainless guardrail along rear rim of 2F atrium terrace (n=-18.45m)
            _edge_railing(p_metal, a, c, 23.2, 55.4, -18.45, z_top_atrium, h=1.08, mat='steel', rails=3, post_step=2.2)

            # 2b. Dual Sleek Stainless Steel + Tempered Glass Balustrade Handrails inside Central Staircase (V26.png!)
            for u_hr in (35.8, 43.6):
                _sloped_glass_balustrade(p_glass, p_metal, a, c, u_hr, n_f1_bot - 0.15, z_base + riser,
                                         n_f1_top + 0.10, z_mid, h_rail=0.98, n_posts=5)
                # Horizontal mid-landing bridge handrail
                p_ml0 = _edge_pt(a, c, u_hr, n_f1_top + 0.10)
                p_ml1 = _edge_pt(a, c, u_hr, n_f2_bot - 0.10)
                p_metal.rod((p_ml0[0], p_ml0[1], z_mid + 0.98), (p_ml1[0], p_ml1[1], z_mid + 0.98), 0.058, 'silver', sides=8)
                _sloped_glass_balustrade(p_glass, p_metal, a, c, u_hr, n_f2_bot - 0.10, z_mid + riser,
                                         n_f2_top + 0.10, z_top_atrium, h_rail=0.98, n_posts=5)

            # 2c. 5-Tier Symmetrical Stepped Granite Planter Cascade + Rounded Green Shrub Domes (1:1 V26.png & S11.png!)
            planter_tiers = [
                # (u_left0, u_left1, u_right0, u_right1, n0, n1, z_top, dome_r, dome_h)
                (26.8, 31.0, 48.4, 52.6,  0.80,  3.35, 1.32, 1.55, 1.02),
                (28.4, 32.0, 47.4, 51.0, -1.95,  0.80, 2.15, 1.38, 0.94),
                (29.8, 33.2, 46.2, 49.6, -4.95, -1.95, 2.98, 1.28, 0.88),
                (31.2, 34.2, 45.2, 48.2, -8.00, -4.95, 3.82, 1.18, 0.82),
                (32.0, 34.4, 45.0, 47.4, -11.05, -8.00, 4.68, 1.05, 0.76),
            ]
            for ul0, ul1, ur0, ur1, pn0, pn1, pz_top, d_r, d_h in planter_tiers:
                for pu0, pu1 in ((ul0, ul1), (ur0, ur1)):
                    # Solid grounded granite planter pedestal box + overhanging cap coping + soil bed
                    _edge_box(p_shell2, a, c, pu0, pu1, pn0, pn1, 0.02, pz_top - 0.10, 'ashlar1')
                    _edge_box(p_wtrim, a, c, pu0 - 0.06, pu1 + 0.06, pn0 - 0.06, pn1 + 0.06, pz_top - 0.10, pz_top, 'white_frame')
                    _edge_box(p_shell2, a, c, pu0 + 0.16, pu1 - 0.16, pn0 + 0.16, pn1 - 0.16, pz_top - 0.04, pz_top + 0.04, 'granite_plinth')
                    # Lush rounded dome shrub sitting cleanly atop planter (unbeveled p_wtrim -> zero Draco quantization collapse!)
                    scx, scy = _edge_pt(a, c, 0.5 * (pu0 + pu1), 0.5 * (pn0 + pn1))
                    rx_s = min(d_r, 0.48 * (pu1 - pu0))
                    ry_s = min(d_r, 0.48 * (pn1 - pn0))
                    _planter_shrub_dome(p_wtrim, scx, scy, pz_top + 0.02, rx_s, ry_s, d_h, 'courtyard_green', segs=10)

            # 2d. Left & Right Flanking Wing Auxiliary Staircases (11 steps each, rising z=0.18..2.22m, V26.png!)
            n_aux = 11
            riser_a = (z_mid - z_base) / n_aux
            tread_a = 0.440
            n_aux_top = 3.20 - n_aux * tread_a  # -1.64m
            for au0, au1 in ((19.2, 26.8), (52.6, 60.2)):
                for si in range(n_aux):
                    zs0 = 0.02 if si == 0 else (z_base + si * riser_a)
                    zs1 = z_base + (si + 1) * riser_a
                    nf = 3.20 - si * tread_a
                    _edge_box(p_trim, a, c, au0, au1, n_aux_top - 0.10, nf, zs0, zs1, 'granite_step')
                    _edge_box(p_wtrim, a, c, au0, au1, nf - tread_a, nf + 0.02, zs1 - 0.030, zs1, 'concrete_slab')
                # Stainless handrails on outer edge & center of each auxiliary wing staircase
                for u_ah in (au0 + 0.25, 0.5 * (au0 + au1), au1 - 0.25):
                    p_ah0 = _edge_pt(a, c, u_ah, 3.05)
                    p_ah1 = _edge_pt(a, c, u_ah, n_aux_top + 0.10)
                    p_metal.rod((p_ah0[0], p_ah0[1], z_base + riser_a + 0.96),
                                (p_ah1[0], p_ah1[1], z_mid + 0.96), 0.048, 'silver', sides=6)
                    for pk in range(4):
                        tk = pk / 3.0
                        nk = 3.05 + (n_aux_top + 0.10 - 3.05) * tk
                        zk = (z_base + riser_a) + (z_mid - z_base - riser_a) * tk
                        ppk = _edge_pt(a, c, u_ah, nk)
                        p_metal.rod((ppk[0], ppk[1], zk - 0.02), (ppk[0], ppk[1], zk + 0.96), 0.040, 'silver', sides=6)
            # Wing 2F transition terrace decks behind both flanking staircases (z=0.02..2.22m & stepped 4.26m podium)
            _edge_box(p_shell, a, c, 6.2, 28.4, -10.60, n_aux_top + 0.02, 0.02, z_mid, 'granite_step')
            _edge_box(p_shell, a, c, 51.0, 64.8, -10.60, n_aux_top + 0.02, 0.02, z_mid, 'granite_step')

            # 3) LEFT WING (NW, u=6.2..24.2m) — SIGNATURE WARM TERRACOTTA CURVED SOLID DRUM WING (V26.png & S11.png!)
            # Solid granite 2F podium terrace (z=2.22..4.30m) + terrace guardrail
            _edge_box(p_shell, a, c, 6.2, 24.4, -10.60, -2.05, z_mid, 4.30, 'ashlar0')
            _edge_box(p_wtrim, a, c, 6.2, 24.4, -2.15, -1.95, 4.22, 4.38, 'white_frame')
            _edge_railing(p_metal, a, c, 6.8, 24.0, -2.15, 4.38, h=1.08, mat='steel', rails=3, post_step=2.0)
            # Iconic sweeping curved warm terracotta-orange/brown wall volume (z=4.30..12.10m, 10 watertight facets!)
            n_seg_d = 10
            drum_xy = []
            # Sweeps smoothly from (u=6.4, n=-2.6) curving gracefully forward then back into the atrium at (u=24.0, n=-12.8)
            for si in range(n_seg_d + 1):
                t_s = si / n_seg_d
                uu = 6.4 + 17.6 * t_s
                nn = -2.8 - 10.2 * (t_s ** 1.65) + 2.2 * math.sin(math.pi * t_s)
                drum_xy.append(_edge_pt(a, c, uu, nn))
            drum_xy.append(_edge_pt(a, c, 21.4, -13.6))
            drum_xy.append(_edge_pt(a, c, 6.2, -11.0))
            p_brick.prism(drum_xy, 4.30, 12.10, 'brick_terracotta')
            p_trim.prism(drum_xy, 12.05, 12.35, 'white_frame')
            # Crisp curved horizontal dark-blue ribbon window strips + bronze-teal mullions wrapping the terracotta curve (V26.png!)
            for zk0, zk1 in ((5.35, 7.55), (8.75, 10.95)):
                for si in range(1, n_seg_d - 1):
                    fa, fb = drum_xy[si], drum_xy[si + 1]
                    _, _, fL = _edge_frame(fa, fb)
                    _edge_box(p_glass, fa, fb, 0.06, fL - 0.06, 0.01, 0.10, zk0, zk1, 'glazing')
                    _edge_box(p_metal, fa, fb, 0.02, fL - 0.02, 0.03, 0.16, zk0 - 0.05, zk0 + 0.06, 'teal_frame')
                    _edge_box(p_metal, fa, fb, 0.02, fL - 0.02, 0.03, 0.16, zk1 - 0.06, zk1 + 0.05, 'teal_frame')
                    _edge_box(p_metal, fa, fb, 0.02, 0.14, 0.03, 0.16, zk0, zk1, 'teal_frame')

            # 4) RIGHT WING (SE, u=54.6..64.8m) — SIGNATURE DEEP-BLUE REFLECTIVE GLASS CURTAIN WALL WING (V26.png & S11.png!)
            # Solid light-grey granite 1F-2F stone podium base (z=0.20..4.30m) + 2F terrace guardrail
            _edge_box(p_shell, a, c, 54.4, 64.9, -18.80, -1.10, 0.20, 4.30, 'ashlar0')
            _edge_box(p_wtrim, a, c, 54.4, 64.9, -1.20, -1.00, 4.22, 4.38, 'white_frame')
            _edge_railing(p_metal, a, c, 54.6, 64.6, -1.22, 4.38, h=1.08, mat='steel', rails=3, post_step=2.0)
            # Dark shadow interior core behind glass curtain wall (z=4.30..12.10m) + flat concrete roof deck (z=12.10..12.48m)
            _edge_box(p_core, a, c, 55.10, 64.45, -18.40, -1.95, 4.30, 12.10, 'core')
            _edge_box(p_shell, a, c, 54.65, 64.85, -18.70, -1.55, 12.08, 12.48, 'concrete_arch')
            _edge_box(p_trim, a, c, 54.60, 64.90, -18.75, -1.50, 12.45, 12.60, 'white_frame')
            # SW front face deep-blue reflective glass curtain wall (u=54.8..64.6, n=-1.60m, z=4.35..12.10m)
            _curtain_wall_strip(p_glass, p_metal, a, c, 54.80, 64.60, 4.35, 12.10, n_face=-1.58,
                                u_pitch=1.40, z_pitch=1.55, glass_mat='glazing', frame_mat='teal_frame',
                                spandrel_zs=[8.15])
            # NW atrium-facing return glass curtain wall (facing straight onto the grand stairs, V26.png right!)
            rg_a = _edge_pt(a, c, 54.80, -18.30)
            rg_b = _edge_pt(a, c, 54.80, -1.65)
            _curtain_wall_strip(p_glass, p_metal, rg_a, rg_b, 0.0, 16.65, 4.35, 12.10, n_face=0.0,
                                u_pitch=1.50, z_pitch=1.55, glass_mat='glazing', frame_mat='teal_frame',
                                spandrel_zs=[8.15])
            # 2F terrace guardrail along NW atrium-facing return edge
            _edge_railing(p_metal, rg_a, rg_b, 0.4, 16.2, 0.18, 4.38, h=1.08, mat='steel', rails=3, post_step=2.0)

            # Segment B (u=65.0..126.74m): SE-SW 5F wing with 2F-3F cantilever overhang & red-brick portal (ref_02!)
            nb_b = 11
            for bi in range(nb_b):
                bu0 = 65.0 + (L - 65.5) * bi / nb_b
                bu1 = 65.0 + (L - 65.5) * (bi + 1) / nb_b
                for fl in range(5):
                    # Leave 1F-2F clear for red-brick portal at bi in (7, 8)
                    if bi in (7, 8) and fl in (0, 1):
                        continue
                    use_wp = win_parts_s if ei <= 6 else win_parts_n
                    _bay_lframe_window(use_wp, a, c, bu0, bu1, Z_FL[fl], Z_FL[fl + 1], n_wall=0.0,
                                       wall_mat=('ashlar0' if (bi + fl) % 2 == 0 else 'ashlar2'),
                                       has_ac_box=(fl >= 1))
            # Projecting cantilevered 2F-3F gallery overhang (ref_02: u=81..94m, projecting +2.15m!)
            _edge_box(p_shell, a, c, 81.0, 94.5, -0.50, 2.15, 4.25, 6.95, 'ashlar1')
            _edge_box(p_trim, a, c, 81.0, 94.5, 0.0, 2.22, 4.16, 4.35, 'white_frame')
            _edge_box(p_trim, a, c, 81.0, 94.5, 0.0, 2.22, 6.88, 7.06, 'white_frame')
            # Structural soffit support brackets beneath cantilevered overhang (ref_02!)
            for ub in (81.6, 85.8, 90.0, 93.9):
                _edge_box(p_trim, a, c, ub - 0.16, ub + 0.16, 0.0, 2.00, 3.85, 4.20, 'white_frame')
            # Cantilevered glass-and-steel louvered sunshade canopy over upper window next to overhang (ref_02!)
            _edge_box(p_metal, a, c, 81.8, 86.2, 0.0, 1.45, 8.05, 8.18, 'steel')
            for sb_k in range(6):
                us_k = 82.0 + sb_k * 0.80
                _edge_box(p_metal, a, c, us_k - 0.03, us_k + 0.03, 0.0, 1.42, 7.95, 8.12, 'steel')
            # Double-height terracotta red-brick portal (PIERCED frame around recessed glass entrance, ref_02!)
            _edge_box(p_brick, a, c, 104.0, 105.9, -1.60, 0.45, 0.20, 8.25, 'brick_terracotta')
            _edge_box(p_brick, a, c, 113.7, 115.6, -1.60, 0.45, 0.20, 8.25, 'brick_terracotta')
            _edge_box(p_brick, a, c, 105.9, 113.7, -1.60, 0.45, 6.85, 8.25, 'brick_terracotta')
            _curtain_wall_strip(p_glass, p_metal, a, c, 105.9, 113.7, 0.75, 6.85, n_face=-1.15,
                                u_pitch=1.90, z_pitch=2.00, glass_mat='glazing', frame_mat='teal_frame',
                                spandrel_zs=[4.15])
            _edge_steps(p_trim, a, c, 105.5, 114.1, -0.20, 1.65, 0.18, 0.75, steps=3, mat='granite_step')
        elif ei == 5:
            # ==================================================================
            # SIGNATURE SE BOWWEN ROAD MAIN FRONTAGE (L=66.66m) — V9.5 1:1 REBUILD
            # Verified on aerial survey & facade reference:
            # - Computer Science & Cyber Security College 15-step granite & glass-balustrade grand staircase
            # - Deep recessed 2F 4-bay glass lobby + 3 red-header college plaques + 2F GREE dual-fan AC unit
            # - Right '承志赛车车队' cantilevered glass awning + deeply recessed 3F-4F open loggia balcony
            # - Dark interlocking brick forecourt plaza reaching Bowwen Road curb + curved green planter islands
            # - Left sunken underground parking garage ramp (white tapered retaining wall + yellow lane arrows)
            # - Right NE fire-lane hardstand passage + yellow cross-hatched no-parking grid box
            # ==================================================================
            def _sloped_box(part, u0_s, u1_s, n0_s, n1_s, z_bot_s, z_t0_s, z_t1_s, mat_s):
                if u1_s - u0_s < 1e-4 or n1_s - n0_s < 1e-4:
                    return
                xy_s = [
                    _edge_pt(a, c, u0_s, n0_s),
                    _edge_pt(a, c, u1_s, n0_s),
                    _edge_pt(a, c, u1_s, n1_s),
                    _edge_pt(a, c, u0_s, n1_s),
                ]
                part.prism(xy_s, z_bot_s, [z_t0_s, z_t1_s, z_t1_s, z_t0_s], mat_s)

            # Vertical elevations calibrated to 08_fanhua_cs_college_grand_stairs.jpg & 0029_D.JPG
            z_plaza = 0.05
            n_steps = 15
            riser = (2.71 - z_plaza) / n_steps  # 0.17733m -> exact z_top = 2.710m
            tread = 0.350
            z_top = 2.710                       # 2F entrance landing
            z_lob_top = 6.05                    # 2F lobby ceiling / lintel underside
            z_f3 = 7.15                         # 3F slab top (1.10m deep concrete entrance lintel)
            z_f4 = 11.25                        # 4F slab top
            z_f5 = 15.35                        # 5F slab top
            z_roof5 = 19.50                     # 5F top matching Z_FL[5]
            Z_E05 = [0.20, z_top, z_f3, z_f4, z_f5, z_roof5]

            # Horizontal u stations along e05 (L=66.66m, SW u=0 -> NE u=66.66)
            u_lb0, u_lb1 = 32.50, 38.00         # Left flanking bay (5.50m, 1F piloti + 2F GREE dual-fan AC)
            u_lp0, u_lp1 = 38.00, 40.00         # Massive left travertine pier (2.00m, 2 plaques)
            u_cb0, u_cb1 = 40.00, 47.40         # Center 2F entrance lobby & 3F-4F deep recessed loggia (7.40m)
            u_rp0, u_rp1 = 47.40, 49.40         # Massive right travertine pier (2.00m, 1 plaque)
            u_rb0, u_rb1 = 49.40, 55.20         # Right flanking bay (5.80m, 承志赛车车队 glass awning)
            u_sp0, u_sp1 = 55.20, 56.80         # Right intermediate structural pier (1.60m)
            u_cr0, u_cr1 = 56.80, L - 1.10      # Far-right corner double-window loggia bay (8.76m)
            u_mid = (u_cb0 + u_cb1) * 0.5       # 43.70m (~65.6% along e05)

            # SW & NE corner stone pilasters
            _edge_box(p_shell, a, c, 0.0, 1.00, -0.75, 0.04, 0.20, z_roof5, 'ashlar1')
            _edge_box(p_shell, a, c, L - 1.10, L, -0.75, 0.04, 0.20, z_roof5, 'ashlar1')

            # 1) LEFT 5 STANDARD BAYS (u=1.00..32.50m, 5 bays x 6.30m — exact match to 0029_D.JPG left half!)
            nb_left = 5
            bw_left = (u_lb0 - 1.00) / nb_left
            for bi in range(nb_left):
                bu0 = 1.00 + bi * bw_left
                bu1 = bu0 + bw_left
                # 1F ground/semi-basement ribbon bay (z=0.20..2.71m)
                _bay_ribbon_window(win_parts_s, a, c, bu0, bu1, Z_E05[0], Z_E05[1], n_wall=0.0,
                                   wall_mat='ashlar1', sill_mat='granite_plinth', frame_mat='teal_frame',
                                   spandrel_h=0.68, recess=0.40, panes=3)
                # 2F-5F signature L-frame bays + outdoor AC boxes on 2F-4F
                for fl in range(1, 5):
                    _bay_lframe_window(win_parts_s, a, c, bu0, bu1, Z_E05[fl], Z_E05[fl + 1], n_wall=0.0,
                                       wall_mat=('ashlar0' if (bi + fl) % 2 == 0 else 'ashlar2'),
                                       has_ac_box=True)
                    if fl in (1, 2, 3):
                        _edge_box(p_wtrim, a, c, bu0 + 0.56, bu0 + 1.32, -0.32, 0.14,
                                  Z_E05[fl] + 0.16, Z_E05[fl] + 0.82, 'white_frame')
                # Continuous 5F top-floor balcony railing (clearly visible across 5F in 0029_D.JPG!)
                _edge_railing(p_metal, a, c, bu0 + 0.35, bu1 - 0.35, 0.06, Z_E05[4] + 0.06,
                              h=0.95, mat='sage_louver', rails=4, post_step=2.0)

            # 2) MASSIVE LEFT & RIGHT WARM-WHITE TRAVERTINE ENTRANCE PIERS (z=0.05..19.50m, n=-2.75..+0.34m)
            for up0, up1 in ((u_lp0, u_lp1), (u_rp0, u_rp1)):
                _edge_box(p_shell, a, c, up0, up1, -2.75, 0.32, z_plaza, z_roof5, 'tile_cream')
                n_courses = 15
                ch = (z_roof5 - 0.18) / n_courses
                for ci_p in range(n_courses):
                    zc0 = 0.18 + ci_p * ch + 0.011
                    zc1 = 0.18 + (ci_p + 1) * ch - 0.011
                    _edge_box(p_wtrim, a, c, up0 + 0.015, up1 - 0.015, 0.32, 0.355, zc0, zc1, 'tile_cream')

            # 3) COLLEGE PLAQUES (Left pier: 2 stacked CS College / Cyber Security; Right pier: 1 centered plaque)
            plaques = [
                (u_lp0 + 0.40, u_lp1 - 0.40, 5.12, 5.80, 'limestone'),
                (u_lp0 + 0.40, u_lp1 - 0.40, 4.34, 5.02, 'white_frame'),
                (u_rp0 + 0.40, u_rp1 - 0.40, 4.68, 5.36, 'limestone'),
            ]
            for pq_u0, pq_u1, pq_z0, pq_z1, pq_body in plaques:
                pq_h = pq_z1 - pq_z0
                pq_z_hdr = pq_z1 - pq_h * 0.26
                _edge_box(p_metal, a, c, pq_u0 - 0.015, pq_u1 + 0.015, 0.355, 0.375, pq_z0 - 0.012, pq_z1 + 0.012, 'steel')
                _edge_box(p_wtrim, a, c, pq_u0, pq_u1, 0.375, 0.405, pq_z0, pq_z_hdr, pq_body)
                _edge_box(p_wtrim, a, c, pq_u0, pq_u1, 0.375, 0.408, pq_z_hdr, pq_z1, 'red')
            # Inner vestibule wall notice boards mounted cleanly on inner faces of both entrance piers
            for nb_u0, nb_u1 in ((u_lp1, u_lp1 + 0.045), (u_rp0 - 0.045, u_rp0)):
                _edge_box(p_wtrim, a, c, nb_u0, nb_u1, -2.15, -0.35, 3.72, 4.92, 'white_frame')
                _edge_box(p_wtrim, a, c, nb_u0, nb_u1, -2.15, -0.35, 4.92, 5.14, 'red')

            # 4) DEEP RECESSED 2F 4-BAY DARK-GREEN ALUMINUM GLASS ENTRANCE LOBBY (u=40.00..47.40m, n=-2.45m)
            n_top = 1.35                        # Top landing outer nosing (+1.35m proud of wall)
            n_bot = n_top + n_steps * tread     # 6.60m (bottom 1st step nosing -> 11.8m dark brick plaza to Bowwen Rd!)
            st_u0, st_u1 = u_cb0 - 0.85, u_cb1 + 0.85  # 39.15..48.25m (9.10m wide)
            # Solid granite landing deck + buried foundation block extending to z=-0.50m (zero floating on slopes!)
            _edge_box(p_shell, a, c, st_u0, st_u1, -2.80, n_top - 0.05, -0.50, z_top - 0.22, 'granite_step')
            _edge_box(p_trim, a, c, st_u0, st_u1, -2.80, n_top, z_top - 0.22, z_top, 'granite_step')
            # Deep cantilevered concrete entrance lintel beam & soffit ceiling (z=6.05..7.15m)
            _edge_box(p_shell, a, c, u_cb0, u_cb1, -2.75, 0.36, z_lob_top, z_f3, 'tile_cream')
            # Dark interior lobby recess walls & glowing ceiling light strip behind 4-bay glass doors
            _edge_box(p_core, a, c, u_cb0 - 0.10, u_cb1 + 0.10, -3.90, -3.55, z_top, z_lob_top, 'core')
            _edge_box(p_core, a, c, u_cb0 - 0.10, u_cb0 + 0.15, -3.55, -2.48, z_top, z_lob_top, 'core')
            _edge_box(p_core, a, c, u_cb1 - 0.15, u_cb1 + 0.10, -3.55, -2.48, z_top, z_lob_top, 'core')
            _edge_box(p_wtrim, a, c, u_mid - 1.25, u_mid + 1.25, -3.40, -2.70, z_lob_top - 0.14, z_lob_top - 0.04, 'light')
            # 4-bay dark green-grey aluminum glass entrance wall (z=2.71..6.05m, at n=-2.45m)
            gl_u0, gl_u1 = u_cb0 + 0.10, u_cb1 - 0.10
            gl_w = gl_u1 - gl_u0
            z_trans = 5.02
            _edge_box(p_glass, a, c, gl_u0 + 0.06, gl_u1 - 0.06, -2.50, -2.43, z_top + 0.05, z_lob_top - 0.05, 'glazing')
            _edge_box(p_metal, a, c, gl_u0, gl_u1, -2.52, -2.36, z_top, z_top + 0.09, 'teal_frame')
            _edge_box(p_metal, a, c, gl_u0, gl_u1, -2.52, -2.36, z_trans - 0.055, z_trans + 0.055, 'teal_frame')
            _edge_box(p_metal, a, c, gl_u0, gl_u1, -2.52, -2.36, z_lob_top - 0.09, z_lob_top, 'teal_frame')
            for bi_g in range(5):
                ug = gl_u0 + gl_w * bi_g / 4
                mw = 0.075 if bi_g in (0, 4) else 0.055
                _edge_box(p_metal, a, c, ug - mw, ug + mw, -2.52, -2.34, z_top, z_lob_top, 'teal_frame')
            for su0, su1 in ((gl_u0 + 0.08, gl_u0 + gl_w * 0.25 - 0.06), (gl_u0 + gl_w * 0.75 + 0.06, gl_u1 - 0.08)):
                _edge_box(p_wtrim, a, c, su0, su1, -2.43, -2.40, 3.68, 3.76, 'gold')
                um_s = (su0 + su1) * 0.5
                _edge_box(p_metal, a, c, um_s - 0.028, um_s + 0.028, -2.50, -2.38, z_top, z_trans, 'teal_frame')
            for du_h in (-0.18, 0.18):
                p_metal.rod((*_edge_pt(a, c, u_mid + du_h, -2.30), 3.45),
                            (*_edge_pt(a, c, u_mid + du_h, -2.30), 4.15), 0.032, 'silver', sides=8)

            # 5) 15-STEP WIDE SOLID GRANITE GRAND STAIRCASE (u=39.15..48.25m, 9.10m wide, grounded to z=-0.50m!)
            for si in range(n_steps):
                zs0 = -0.50 if si == 0 else (z_plaza + si * riser)
                zs1 = z_plaza + (si + 1) * riser
                nf = n_bot - si * tread
                _edge_box(p_trim, a, c, st_u0, st_u1, -0.25, nf, zs0, zs1, 'granite_step')
                _edge_box(p_wtrim, a, c, st_u0 - 0.012, st_u1 + 0.012, nf - tread, nf + 0.024, zs1 - 0.036, zs1, 'concrete_slab')
                _edge_box(p_wtrim, a, c, st_u0 + 0.06, st_u1 - 0.06, nf - 0.058, nf - 0.042, zs1, zs1 + 0.006, 'granite_plinth')
                _edge_box(p_wtrim, a, c, st_u0 + 0.06, st_u1 - 0.06, nf - 0.092, nf - 0.076, zs1, zs1 + 0.006, 'granite_plinth')
            _edge_box(p_wtrim, a, c, st_u0 - 0.012, st_u1 + 0.012, n_top - 0.35, n_top + 0.024, z_top - 0.036, z_top, 'concrete_slab')
            _edge_box(p_wtrim, a, c, st_u0 + 0.06, st_u1 - 0.06, n_top - 0.058, n_top - 0.042, z_top, z_top + 0.006, 'granite_plinth')
            # Smooth monolithic granite side cheek skirts (left & right outer faces)
            for sc_u0, sc_u1 in ((st_u0 - 0.045, st_u0 + 0.015), (st_u1 - 0.015, st_u1 + 0.045)):
                _edge_box(p_wtrim, a, c, sc_u0, sc_u1, -0.25, n_top, -0.50, z_top - 0.04, 'granite_step')
                q_t0, q_b0 = _edge_pt(a, c, sc_u0, n_top), _edge_pt(a, c, sc_u0, n_bot)
                q_t1, q_b1 = _edge_pt(a, c, sc_u1, n_top), _edge_pt(a, c, sc_u1, n_bot)
                pts_sc = [
                    (q_t0[0], q_t0[1], -0.50), (q_b0[0], q_b0[1], -0.50),
                    (q_b0[0], q_b0[1], z_plaza + riser - 0.04), (q_t0[0], q_t0[1], z_top - 0.04),
                    (q_t1[0], q_t1[1], -0.50), (q_b1[0], q_b1[1], -0.50),
                    (q_b1[0], q_b1[1], z_plaza + riser - 0.04), (q_t1[0], q_t1[1], z_top - 0.04),
                ]
                p_wtrim.solid(pts_sc, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
                                       (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], 'granite_step')

            # 6) DUAL STAINLESS-STEEL ROUND-PIPE & TEMPERED GLASS BALUSTRADES (Left & Right)
            h_rail = 0.96
            n_r_bot = n_bot - 0.14
            z_r_bot = (z_plaza + riser) + h_rail
            n_r_top = n_top - 0.08
            z_r_top = z_top + h_rail
            n_r_wall = 0.34
            def _glass_panel_me(u_c, n_hi, z_hi0, z_hi1, n_lo, z_lo0, z_lo1, half_t=0.012):
                q_lo0 = _edge_pt(a, c, u_c - half_t, n_lo)
                q_hi0 = _edge_pt(a, c, u_c - half_t, n_hi)
                q_lo1 = _edge_pt(a, c, u_c + half_t, n_lo)
                q_hi1 = _edge_pt(a, c, u_c + half_t, n_hi)
                pts_g = [
                    (q_lo0[0], q_lo0[1], z_lo0), (q_hi0[0], q_hi0[1], z_hi0),
                    (q_hi0[0], q_hi0[1], z_hi1), (q_lo0[0], q_lo0[1], z_lo1),
                    (q_lo1[0], q_lo1[1], z_lo0), (q_hi1[0], q_hi1[1], z_hi0),
                    (q_hi1[0], q_hi1[1], z_hi1), (q_lo1[0], q_lo1[1], z_lo1),
                ]
                p_glass.solid(pts_g, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
                                      (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], 'glazing')

            post_steps = (0, 3, 6, 9, 12, 15)
            for u_rail in (st_u0 + 0.18, st_u1 - 0.18):
                p_bot_base = (*_edge_pt(a, c, u_rail, n_r_bot), z_plaza + riser - 0.01)
                p_bot_knee = (*_edge_pt(a, c, u_rail, n_r_bot), z_r_bot)
                p_top_knee = (*_edge_pt(a, c, u_rail, n_r_top), z_r_top)
                p_wall_end = (*_edge_pt(a, c, u_rail, n_r_wall), z_r_top)
                p_metal.rod(p_bot_base, p_bot_knee, 0.062, 'silver', sides=12)
                p_metal.rod(p_bot_knee, p_top_knee, 0.066, 'silver', sides=12)
                p_metal.rod(p_top_knee, p_wall_end, 0.066, 'silver', sides=12)
                _edge_box(p_metal, a, c, u_rail - 0.055, u_rail + 0.055, n_r_bot - 0.055, n_r_bot + 0.055,
                          z_plaza + riser, z_plaza + riser + 0.025, 'silver')
                _edge_box(p_metal, a, c, u_rail - 0.06, u_rail + 0.06, n_r_wall - 0.01, n_r_wall + 0.035,
                          z_r_top - 0.06, z_r_top + 0.06, 'silver')
                post_coords = []
                for ps in post_steps:
                    if ps == 0:
                        np_i, zp_base, zp_rail = n_r_bot, z_plaza + riser, z_r_bot
                    elif ps == 15:
                        np_i, zp_base, zp_rail = n_r_top, z_top, z_r_top
                    else:
                        np_i = n_bot - ps * tread - 0.14
                        zp_base = z_plaza + (ps + 1) * riser
                        frac = (n_r_bot - np_i) / (n_r_bot - n_r_top)
                        zp_rail = z_r_bot + frac * (z_r_top - z_r_bot)
                        p_metal.rod((*_edge_pt(a, c, u_rail, np_i), zp_base - 0.01),
                                    (*_edge_pt(a, c, u_rail, np_i), zp_rail - 0.01), 0.056, 'steel', sides=4)
                        _edge_box(p_metal, a, c, u_rail - 0.052, u_rail + 0.052, np_i - 0.052, np_i + 0.052,
                                  zp_base, zp_base + 0.024, 'silver')
                    if ps == 15:
                        p_metal.rod((*_edge_pt(a, c, u_rail, np_i), zp_base - 0.01),
                                    (*_edge_pt(a, c, u_rail, np_i), zp_rail - 0.01), 0.058, 'steel', sides=4)
                        _edge_box(p_metal, a, c, u_rail - 0.055, u_rail + 0.055, np_i - 0.055, np_i + 0.055,
                                  zp_base, zp_base + 0.024, 'silver')
                    post_coords.append((np_i, zp_base, zp_rail))
                for pi_g in range(len(post_coords) - 1):
                    n_hi, zb_hi, zr_hi = post_coords[pi_g]
                    n_lo, zb_lo, zr_lo = post_coords[pi_g + 1]
                    _glass_panel_me(u_rail,
                                    n_hi - 0.045, zb_hi + 0.07, zr_hi - 0.07,
                                    n_lo + 0.045, zb_lo + 0.07, zr_lo - 0.07, half_t=0.012)
                    for nc, zc_b, zc_r in ((n_hi - 0.045, zb_hi, zr_hi), (n_lo + 0.045, zb_lo, zr_lo)):
                        for z_cl in (zc_b + 0.18, zc_r - 0.18):
                            _edge_box(p_metal, a, c, u_rail - 0.024, u_rail + 0.024, nc - 0.028, nc + 0.028,
                                      z_cl - 0.024, z_cl + 0.024, 'silver')
                p_metal.rod((*_edge_pt(a, c, u_rail, n_r_wall + 0.06), z_top - 0.01),
                            (*_edge_pt(a, c, u_rail, n_r_wall + 0.06), z_r_top - 0.01), 0.052, 'steel', sides=4)
                _glass_panel_me(u_rail,
                                n_r_top - 0.045, z_top + 0.07, z_r_top - 0.07,
                                n_r_wall + 0.10, z_top + 0.07, z_r_top - 0.07, half_t=0.012)

            # 7) DEEPLY RECESSED 3F-4F OPEN LOGGIA BALCONIES + FLUSH 5F RIBBON BAY (exact match to 0029_D.JPG!)
            # 3F (z=7.15..11.25m) & 4F (z=11.25..15.35m): deeply recessed open terrace deck (n=-2.55..-0.15m)
            # framed between the massive flanking travertine piers, with rear recessed twin windows at n=-2.35m!
            _edge_box(p_wtrim, a, c, u_mid - 0.20, u_mid + 0.20, -2.45, -1.95, z_f3, z_f5, 'white_frame')
            for fl_z0, fl_z1, rail_n in ((z_f3, z_f4, -0.35), (z_f4, z_f5, -0.35)):
                slab_bot = fl_z1 - 0.55
                # Open loggia ceiling/floor balcony slab (recessed back from outer pier face +0.34m!)
                _edge_box(p_shell, a, c, u_cb0, u_cb1, -2.75, -0.15, slab_bot, fl_z1, 'concrete_slab')
                for wu0, wu1 in ((u_cb0 + 0.04, u_mid - 0.20), (u_mid + 0.20, u_cb1 - 0.04)):
                    _edge_box(p_shell, a, c, wu0, wu1, -2.75, -2.22, fl_z0, fl_z0 + 0.52, 'spandrel_taupe')
                    _edge_box(p_glass, a, c, wu0 + 0.04, wu1 - 0.04, -2.42, -2.35, fl_z0 + 0.52, slab_bot - 0.04, 'glazing')
                    _edge_box(p_metal, a, c, wu0, wu1, -2.40, -2.26, fl_z0 + 0.50, fl_z0 + 0.58, 'teal_frame')
                    _edge_box(p_metal, a, c, wu0, wu1, -2.40, -2.26, slab_bot - 0.10, slab_bot, 'teal_frame')
                    zt_c = slab_bot - (slab_bot - (fl_z0 + 0.52)) * 0.26
                    _edge_box(p_metal, a, c, wu0, wu1, -2.40, -2.26, zt_c - 0.035, zt_c + 0.035, 'teal_frame')
                    for mk in (1, 2):
                        um_c = wu0 + (wu1 - wu0) * mk / 3
                        _edge_box(p_metal, a, c, um_c - 0.032, um_c + 0.032, -2.40, -2.26, fl_z0 + 0.52, slab_bot, 'teal_frame')
                    # Horizontal sage-green open loggia balcony guardrail
                    _edge_railing(p_metal, a, c, wu0 + 0.06, wu1 - 0.06, rail_n, fl_z0 + 0.06,
                                  h=1.02, mat='sage_louver', rails=5, post_step=1.6)
            # 5F top center bay (z=15.35..19.50m): steps forward flush to close top of the recessed frame (0029_D.JPG!)
            _edge_box(p_shell, a, c, u_cb0, u_cb1, -2.75, 0.30, z_f5 - 0.35, z_f5 + 0.10, 'concrete_slab')
            _edge_box(p_shell, a, c, u_cb0, u_cb1, -0.90, 0.30, z_roof5 - 0.65, z_roof5, 'tile_cream')
            _edge_box(p_wtrim, a, c, u_mid - 0.20, u_mid + 0.20, -0.65, 0.16, z_f5, z_roof5, 'white_frame')
            for wu0, wu1 in ((u_cb0 + 0.04, u_mid - 0.20), (u_mid + 0.20, u_cb1 - 0.04)):
                _edge_box(p_shell, a, c, wu0, wu1, -0.78, -0.30, z_f5 + 0.10, z_f5 + 0.65, 'spandrel_taupe')
                _edge_box(p_glass, a, c, wu0 + 0.04, wu1 - 0.04, -0.62, -0.55, z_f5 + 0.65, z_roof5 - 0.65, 'glazing')
                _edge_box(p_metal, a, c, wu0, wu1, -0.60, -0.46, z_f5 + 0.62, z_f5 + 0.70, 'teal_frame')
                _edge_box(p_metal, a, c, wu0, wu1, -0.60, -0.46, z_roof5 - 0.72, z_roof5 - 0.64, 'teal_frame')
                for mk in (1, 2):
                    um_c = wu0 + (wu1 - wu0) * mk / 3
                    _edge_box(p_metal, a, c, um_c - 0.032, um_c + 0.032, -0.60, -0.46, z_f5 + 0.65, z_roof5 - 0.65, 'teal_frame')
            _edge_railing(p_metal, a, c, u_cb0 + 0.12, u_cb1 - 0.12, 0.08, z_f5 + 0.08,
                          h=0.96, mat='sage_louver', rails=4, post_step=1.8)

            # 8) LEFT FLANKING BAY (u=32.50..38.00m: 1F piloti glass + 2F GREE dual-fan AC + 3F-5F windows!)
            _edge_box(p_shell, a, c, u_lb0, u_lb1, -2.50, 0.24, z_top - 0.22, z_top + 0.04, 'concrete_slab')
            _edge_box(p_shell, a, c, u_lb0, u_lb0 + 0.45, -2.50, 0.24, 0.05, z_top, 'tile_cream')
            _curtain_wall_strip(p_glass, p_metal, a, c, u_lb0 + 0.45, u_lb1 - 0.05, 0.12, z_top - 0.22,
                                n_face=-1.95, u_pitch=1.40, z_pitch=1.20, glass_mat='glazing', frame_mat='teal_frame')
            for fl_idx, (fl_z0, fl_z1, has_rail) in enumerate((
                (z_top, z_f3, False), (z_f3, z_f4, False), (z_f4, z_f5, False), (z_f5, z_roof5, True)
            )):
                slab_bot = fl_z1 - (1.10 if fl_idx == 0 else 0.72)
                _edge_box(p_shell, a, c, u_lb0, u_lb1, -1.10, 0.30, slab_bot, fl_z1, 'concrete_slab')
                _edge_box(p_shell, a, c, u_lb0, u_lb0 + 0.42, -0.85, 0.16, fl_z0, slab_bot, 'tile_cream')
                wu0, wu1 = u_lb0 + 0.42, u_lb1 - 0.02
                _edge_box(p_shell, a, c, wu0, wu1, -0.78, -0.28, fl_z0, fl_z0 + 0.62, 'spandrel_taupe')
                _edge_box(p_glass, a, c, wu0 + 0.04, wu1 - 0.04, -0.60, -0.53, fl_z0 + 0.62, slab_bot - 0.04, 'glazing')
                _edge_box(p_metal, a, c, wu0, wu1, -0.58, -0.44, fl_z0 + 0.60, fl_z0 + 0.68, 'teal_frame')
                _edge_box(p_metal, a, c, wu0, wu1, -0.58, -0.44, slab_bot - 0.46, slab_bot - 0.38, 'teal_frame')
                for mk in (1, 2):
                    um_l = wu0 + (wu1 - wu0) * mk / 3
                    _edge_box(p_metal, a, c, um_l - 0.03, um_l + 0.03, -0.58, -0.44, fl_z0 + 0.62, slab_bot, 'teal_frame')
                if has_rail:
                    _edge_railing(p_metal, a, c, wu0 + 0.08, wu1 - 0.08, 0.06, fl_z0 + 0.08,
                                  h=0.96, mat='sage_louver', rails=4, post_step=1.8)
            # Signature white GREE dual-fan AC outdoor unit mounted on 2F sill beside left pier (photo 08!)
            ac_u0, ac_u1 = u_lb1 - 1.38, u_lb1 - 0.28
            _edge_box(p_wtrim, a, c, ac_u0, ac_u1, -0.28, 0.34, z_top + 0.04, z_top + 1.56, 'white_frame')
            _edge_box(p_metal, a, c, ac_u0 + 0.14, ac_u0 + 0.68, 0.34, 0.37, z_top + 0.16, z_top + 0.72, 'louver_dark')
            _edge_box(p_metal, a, c, ac_u0 + 0.14, ac_u0 + 0.68, 0.34, 0.37, z_top + 0.86, z_top + 1.42, 'louver_dark')
            _edge_box(p_wtrim, a, c, u_lb0 + 2.10, u_lb0 + 2.90, -0.22, 0.26, z_f4 + 0.05, z_f4 + 1.05, 'white_frame')

            # 9) RIGHT FLANKING BAY (u=49.40..55.20m: 1F 承志赛车车队 glass awning + 2F-5F sage railings!)
            _edge_box(p_shell, a, c, u_rb1 - 0.45, u_rb1, -2.50, 0.24, 0.05, z_top, 'tile_cream')
            _edge_box(p_shell, a, c, u_rb0, u_rb1, -2.50, 0.24, z_top - 0.22, z_top + 0.04, 'concrete_slab')
            _curtain_wall_strip(p_glass, p_metal, a, c, u_rb0 + 0.05, u_rb1 - 0.45, 0.12, z_top - 0.22,
                                n_face=-1.65, u_pitch=1.40, z_pitch=1.20, glass_mat='glazing', frame_mat='teal_frame')
            # Cantilevered dark-frame tempered glass entrance canopy awning (承志赛车车队, 0029_D.JPG & photo 08!)
            _edge_box(p_metal, a, c, u_rb0 + 0.08, u_rb1 - 0.15, 0.0, 2.05, z_top - 0.10, z_top + 0.04, 'teal_frame')
            _edge_box(p_glass, a, c, u_rb0 + 0.16, u_rb1 - 0.23, 0.08, 1.97, z_top + 0.04, z_top + 0.09, 'clerestory')
            for rib_k in range(4):
                ur_a = u_rb0 + 0.40 + (u_rb1 - u_rb0 - 0.85) * rib_k / 3
                _edge_box(p_metal, a, c, ur_a - 0.04, ur_a + 0.04, 0.0, 2.00, z_top - 0.18, z_top - 0.08, 'steel')
            # Warm backlit workshop signboard fascia beneath glass awning (photo 08 right!)
            _edge_box(p_wtrim, a, c, u_rb0 + 0.20, u_rb1 - 0.28, 0.45, 0.76, z_top - 0.62, z_top - 0.14, 'ashlar2')
            _edge_box(p_wtrim, a, c, u_rb0 + 0.24, u_rb1 - 0.32, 0.76, 0.80, z_top - 0.22, z_top - 0.14, 'light')
            for fl_idx, (fl_z0, fl_z1, has_rail) in enumerate((
                (z_top, z_f3, False), (z_f3, z_f4, True), (z_f4, z_f5, True), (z_f5, z_roof5, True)
            )):
                slab_bot = fl_z1 - (1.10 if fl_idx == 0 else 0.72)
                _edge_box(p_shell, a, c, u_rb0, u_rb1, -1.10, 0.30, slab_bot, fl_z1, 'concrete_slab')
                _edge_box(p_shell, a, c, u_rb1 - 0.42, u_rb1, -0.85, 0.16, fl_z0, slab_bot, 'tile_cream')
                wu0, wu1 = u_rb0 + 0.02, u_rb1 - 0.42
                _edge_box(p_shell, a, c, wu0, wu1, -0.78, -0.28, fl_z0, fl_z0 + 0.62, 'spandrel_taupe')
                _edge_box(p_glass, a, c, wu0 + 0.04, wu1 - 0.04, -0.60, -0.53, fl_z0 + 0.62, slab_bot - 0.04, 'glazing')
                _edge_box(p_metal, a, c, wu0, wu1, -0.58, -0.44, fl_z0 + 0.60, fl_z0 + 0.68, 'teal_frame')
                _edge_box(p_metal, a, c, wu0, wu1, -0.58, -0.44, slab_bot - 0.46, slab_bot - 0.38, 'teal_frame')
                for mk in (1, 2):
                    um_r = wu0 + (wu1 - wu0) * mk / 3
                    _edge_box(p_metal, a, c, um_r - 0.03, um_r + 0.03, -0.58, -0.44, fl_z0 + 0.62, slab_bot, 'teal_frame')
                if has_rail:
                    _edge_railing(p_metal, a, c, wu0 + 0.08, wu1 - 0.08, 0.06, fl_z0 + 0.08,
                                  h=0.96, mat='sage_louver', rails=4, post_step=1.8)

            # 10) RIGHT STRUCTURAL PIER (u=55.20..56.80m) & FAR-RIGHT DOUBLE LOGGIA BAY (u=56.80..65.56m, 0029_D.JPG!)
            _edge_box(p_shell, a, c, u_sp0, u_sp1, -0.85, 0.24, 0.05, z_roof5, 'tile_cream')
            u_cr_mid = 0.5 * (u_cr0 + u_cr1)
            _edge_box(p_shell, a, c, u_cr_mid - 0.26, u_cr_mid + 0.26, -0.80, 0.14, 0.20, z_roof5, 'ashlar1')
            for fl in range(5):
                fz0, fz1 = Z_E05[fl], Z_E05[fl + 1]
                for sub_u0, sub_u1 in ((u_cr0, u_cr_mid - 0.26), (u_cr_mid + 0.26, u_cr1)):
                    _bay_ribbon_window(win_parts_s, a, c, sub_u0, sub_u1, fz0, fz1, n_wall=0.0,
                                       wall_mat='ashlar1', sill_mat='spandrel_taupe', frame_mat='teal_frame',
                                       spandrel_h=(0.68 if fl == 0 else 0.92), recess=0.45, panes=3)
                    if fl >= 1:
                        _edge_railing(p_metal, a, c, sub_u0 + 0.30, sub_u1 - 0.30, 0.06, fz0 + 0.06,
                                      h=0.96, mat='sage_louver', rails=4, post_step=1.8)

            # 11) DARK INTERLOCKING-BRICK FORECOURT PLAZA REACHING BOWWEN ROAD + CURVED GREEN PLANTER ISLANDS!
            # Strictly grounded at z=0.05m with buried solid foundation down to z=-0.55m (zero floating on 3D slopes!)
            # Bowwen Road NW curb runs smoothly from n=19.2m (u=10) to n=18.0m (u=66)
            def _ensure_ccw_xy(pts_list):
                n_p = len(pts_list)
                a2 = sum(pts_list[i][0] * pts_list[(i + 1) % n_p][1] -
                         pts_list[(i + 1) % n_p][0] * pts_list[i][1] for i in range(n_p))
                return list(reversed(pts_list)) if a2 < 0 else list(pts_list)

            plaza_main_xy = _ensure_ccw_xy([
                _edge_pt(a, c, 32.2, -0.10),
                _edge_pt(a, c, 55.6, -0.10),
                _edge_pt(a, c, 55.6,  5.60),
                _edge_pt(a, c, 65.2,  5.60),
                _edge_pt(a, c, 65.2, 18.05),
                _edge_pt(a, c, 24.4, 18.95),
                _edge_pt(a, c, 24.4, 16.30),
                _edge_pt(a, c, 35.6, 16.30),
                _edge_pt(a, c, 35.6,  7.40),
                _edge_pt(a, c, 32.2,  7.40),
            ])
            _poly_prism_general(p_wtrim, plaza_main_xy, -0.55, z_plaza, 'granite_plinth')
            # Building-side rear service walkway behind left planter (u=0.0..32.2m, n=-0.10..3.60m) & NE skirt
            _edge_box(p_wtrim, a, c, 0.0, 32.2, -0.10, 3.60, -0.55, z_plaza, 'paving')
            _edge_box(p_wtrim, a, c, 55.6, 65.2, -0.10, 5.60, -0.55, z_plaza, 'granite_plinth')
            # Subtle dark paving expansion grid joints across central arrival plaza (reads as interlocking brick!)
            for uj_p in (36.8, 39.2, 41.5, 43.7, 45.9, 48.2, 50.6):
                _edge_box(p_wtrim, a, c, uj_p - 0.04, uj_p + 0.04, 6.65, 18.25, z_plaza, z_plaza + 0.008, 'plinth')
            for nj_p in (8.6, 11.2, 13.8, 16.4):
                _edge_box(p_wtrim, a, c, 35.8, 51.8, nj_p - 0.04, nj_p + 0.04, z_plaza, z_plaza + 0.008, 'plinth')
            # Crisp light-grey granite Bowwen Road curb strip along plaza frontage (u=24.4..65.2m)
            curb_xy = _ensure_ccw_xy([
                _edge_pt(a, c, 24.4, 18.65),
                _edge_pt(a, c, 65.2, 17.78),
                _edge_pt(a, c, 65.2, 18.08),
                _edge_pt(a, c, 24.4, 18.98),
            ])
            _poly_prism_general(p_wtrim, curb_xy, -0.55, 0.14, 'concrete_slab')

            # Left curved green planter island (u=24.6..36.2m, n=3.8..16.2m — smooth 6-segment arc corner at u=36.2, n=16.2!)
            left_isl_raw = [
                _edge_pt(a, c, 24.6, 3.80),
                _edge_pt(a, c, 32.6, 3.80),
                _edge_pt(a, c, 36.2, 7.20),
            ]
            for ak in range(7):
                ang = (math.pi * 0.5) * ak / 6.0
                left_isl_raw.append(_edge_pt(a, c, 32.2 + 4.0 * math.cos(ang), 12.20 + 4.0 * math.sin(ang)))
            left_isl_raw.append(_edge_pt(a, c, 24.6, 16.20))
            left_isl = _ensure_ccw_xy(left_isl_raw)
            _poly_prism_general(p_wtrim, left_isl, -0.55, 0.20, 'concrete_slab')
            _poly_prism_general(p_wtrim, _safe_offset(left_isl, 0.24), 0.14, 0.26, 'courtyard_green')
            for (du_s, dn_s, dr_s, dh_s) in ((29.2, 8.8, 2.3, 1.05), (33.0, 12.0, 1.9, 0.92), (27.4, 13.6, 1.8, 0.85)):
                sx, sy = _edge_pt(a, c, du_s, dn_s)
                _planter_shrub_dome(p_wtrim, sx, sy, 0.24, dr_s, dr_s * 0.92, dh_s, 'courtyard_green', segs=10)

            # Right curved green planter island (u=51.4..64.2m, n=5.6..16.2m — smooth 6-segment arc corner at u=51.4, n=16.2!)
            right_isl_raw = [
                _edge_pt(a, c, 51.4, 5.60),
                _edge_pt(a, c, 63.8, 5.60),
                _edge_pt(a, c, 64.2, 14.80),
            ]
            for ak in range(7):
                ang = math.pi * 0.5 + (math.pi * 0.5) * ak / 6.0
                right_isl_raw.append(_edge_pt(a, c, 55.2 + 3.8 * math.cos(ang), 12.40 + 3.8 * math.sin(ang)))
            right_isl = _ensure_ccw_xy(right_isl_raw)
            _poly_prism_general(p_wtrim, right_isl, -0.55, 0.20, 'concrete_slab')
            _poly_prism_general(p_wtrim, _safe_offset(right_isl, 0.24), 0.14, 0.26, 'courtyard_green')
            for (du_s, dn_s, dr_s, dh_s) in ((56.8, 9.6, 2.2, 1.00), (60.8, 11.4, 1.9, 0.88), (54.4, 12.8, 1.6, 0.78)):
                sx, sy = _edge_pt(a, c, du_s, dn_s)
                _planter_shrub_dome(p_wtrim, sx, sy, 0.24, dr_s, dr_s * 0.90, dh_s, 'courtyard_green', segs=10)

            # 12) LEFT UNDERGROUND PARKING GARAGE ENTRANCE RAMP (u=1.5..25.2m, n=10.6..18.9m — 0029_D.JPG bottom-left!)
            # Landscape strip between building service walkway & garage retaining wall (u=0.0..24.6m, n=3.6..10.75m)
            _edge_box(p_wtrim, a, c, 0.2, 24.6, 3.60, 10.75, -0.55, 0.20, 'courtyard_green')
            # Flat entry concrete apron connecting Bowwen Road to the ramp head (u=1.5..6.0m, n=11.4..18.9m)
            _edge_box(p_wtrim, a, c, 1.5, 6.0, 11.40, 18.95, -0.55, 0.14, 'concrete_slab')
            _edge_box(p_wtrim, a, c, 1.2, 1.5, 11.40, 18.95, -0.55, 0.08, 'concrete_slab')
            # Gently descending ribbed concrete garage ramp deck (z=0.14m at u=6.0 -> z=0.04m at u=23.8m, strictly above terrain!)
            u_r0, u_r1 = 6.0, 23.8
            z_r0, z_r1 = 0.14, 0.04
            def _ramp_z(u_val):
                return z_r0 + (z_r1 - z_r0) * ((u_val - u_r0) / (u_r1 - u_r0))
            _sloped_box(p_wtrim, u_r0, u_r1, 11.40, 17.50, -0.55, z_r0, z_r1, 'concrete_arch')
            # Transverse anti-slip concrete ramp ribs (15 crisp grooves matching 0029_D.JPG!)
            for rk in range(15):
                ur_k = u_r0 + 0.6 + (u_r1 - u_r0 - 1.2) * rk / 14.0
                zrk = _ramp_z(ur_k)
                _edge_box(p_wtrim, a, c, ur_k - 0.06, ur_k + 0.06, 11.55, 17.35, zrk - 0.01, zrk + 0.014, 'concrete_slab')
            # Yellow bi-directional lane guide lines & directional arrows along the ramp slope (0029_D.JPG!)
            for n_ln in (11.78, 14.32, 14.58, 17.12):
                _sloped_box(p_wtrim, u_r0 + 0.4, u_r1 - 0.4, n_ln - 0.065, n_ln + 0.065,
                            z_r1 - 0.02, _ramp_z(u_r0 + 0.4) + 0.020, _ramp_z(u_r1 - 0.4) + 0.020, 'gold')
            # Bi-directional yellow lane arrows (outbound left-pointing arrow on NW lane + inbound right-pointing arrow on SE lane)
            for (ua0, ua1, na_c, dir_sign) in ((9.2, 12.0, 13.05, -1), (15.5, 18.3, 13.05, -1),
                                                (9.2, 12.0, 15.85,  1), (15.5, 18.3, 15.85,  1)):
                _sloped_box(p_wtrim, ua0, ua1, na_c - 0.09, na_c + 0.09,
                            z_r1 - 0.02, _ramp_z(ua0) + 0.022, _ramp_z(ua1) + 0.022, 'gold')
                uh_tip = ua1 + 0.72 if dir_sign > 0 else ua0 - 0.72
                uh_base = ua1 if dir_sign > 0 else ua0
                zt_tip, zt_base = _ramp_z(uh_tip) + 0.022, _ramp_z(uh_base) + 0.022
                tri_a = [_edge_pt(a, c, uh_base, na_c - 0.34), _edge_pt(a, c, uh_tip, na_c), _edge_pt(a, c, uh_base, na_c + 0.34)]
                if dir_sign < 0:
                    tri_a.reverse()
                p_wtrim.prism(tri_a, z_r1 - 0.02, [zt_base, zt_tip, zt_base], 'gold')
            # Iconic WHITE TAPERED SIDE RETAINING WALL rising from z=0.38m (left) to z=1.42m (right) + sloped coping cap + dark fence!
            _sloped_box(p_wtrim, 5.6, 24.4, 10.75, 11.40, -0.55, 0.38, 1.42, 'white_frame')
            cap_xy = [
                _edge_pt(a, c, 5.55, 10.70), _edge_pt(a, c, 24.45, 10.70),
                _edge_pt(a, c, 24.45, 11.45), _edge_pt(a, c, 5.55, 11.45),
            ]
            p_wtrim.prism(cap_xy, [0.36, 1.40, 1.40, 0.36], [0.44, 1.48, 1.48, 0.44], 'concrete_slab')
            # Dark tubular railing fence running behind top of white retaining wall
            p_rf0 = (*_edge_pt(a, c, 6.0, 10.72), 1.15)
            p_rf1 = (*_edge_pt(a, c, 24.2, 10.72), 1.98)
            p_metal.rod(p_rf0, p_rf1, 0.045, 'louver_dark', sides=6)
            for pk_r in range(8):
                tk_r = pk_r / 7.0
                ur_p = 6.0 + 18.2 * tk_r
                z_w_top = 0.44 + (1.48 - 0.44) * ((ur_p - 5.55) / (24.45 - 5.55))
                z_f_top = 1.15 + (1.98 - 1.15) * tk_r
                pp_r = _edge_pt(a, c, ur_p, 10.72)
                p_metal.rod((pp_r[0], pp_r[1], z_w_top - 0.05), (pp_r[0], pp_r[1], z_f_top), 0.036, 'louver_dark', sides=4)
            # Road-side concrete curb & low trimmed green hedge strip separating ramp from Bowwen Road (n=17.50..18.75m)
            _edge_box(p_wtrim, a, c, 5.8, 24.4, 17.50, 18.75, -0.55, 0.24, 'concrete_slab')
            _edge_box(p_wtrim, a, c, 6.2, 24.0, 17.72, 18.52, 0.20, 0.56, 'courtyard_green')
            # Recessed dark underground garage portal opening & concrete head beam tucked into left green grove (u=23.4..25.2m)
            _edge_box(p_wtrim, a, c, 23.4, 25.0, 11.20, 17.65, 1.18, 1.62, 'concrete_slab')
            _edge_box(p_core, a, c, 23.7, 24.8, 11.45, 17.45, 0.04, 1.18, 'core')

            # 13) RIGHT NE FIRE-LANE HARDSTAND PASSAGE & YELLOW CROSS-HATCHED NO-PARKING BOX (0029_D.JPG top-right!)
            # Clean pale concrete passage apron linking Bowwen Road to the ME/Civil inner courtyard (u=64.5..77.5m)
            _edge_box(p_wtrim, a, c, 65.2, 77.5, 0.40, 18.05, -0.55, 0.045, 'limestone')
            _edge_box(p_wtrim, a, c, 66.8, 77.5, -3.50, 0.45, -0.55, 0.045, 'limestone')
            # Yellow cross-hatched fire-lane no-parking box (u=67.2..75.2m, n=3.2..11.2m, z=0.045..0.068m)
            yu0, yu1, yn0, yn1 = 67.2, 75.2, 3.2, 11.2
            _edge_box(p_wtrim, a, c, yu0, yu1, yn0, yn0 + 0.22, 0.045, 0.068, 'gold')
            _edge_box(p_wtrim, a, c, yu0, yu1, yn1 - 0.22, yn1, 0.045, 0.068, 'gold')
            _edge_box(p_wtrim, a, c, yu0, yu0 + 0.22, yn0 + 0.22, yn1 - 0.22, 0.045, 0.068, 'gold')
            _edge_box(p_wtrim, a, c, yu1 - 0.22, yu1, yn0 + 0.22, yn1 - 0.22, 0.045, 0.068, 'gold')
            # Diagonal X-cross & inner lattice stripes inside yellow fire-lane box
            p_wtrim.wall(_edge_pt(a, c, yu0 + 0.15, yn0 + 0.15), _edge_pt(a, c, yu1 - 0.15, yn1 - 0.15), 0.045, 0.068, 0.18, 'gold')
            p_wtrim.wall(_edge_pt(a, c, yu0 + 0.15, yn1 - 0.15), _edge_pt(a, c, yu1 - 0.15, yn0 + 0.15), 0.045, 0.068, 0.18, 'gold')
            p_wtrim.wall(_edge_pt(a, c, 0.5 * (yu0 + yu1), yn0 + 0.15), _edge_pt(a, c, yu1 - 0.15, 0.5 * (yn0 + yn1)), 0.045, 0.068, 0.14, 'gold')
            p_wtrim.wall(_edge_pt(a, c, yu0 + 0.15, 0.5 * (yn0 + yn1)), _edge_pt(a, c, 0.5 * (yu0 + yu1), yn1 - 0.15), 0.045, 0.068, 0.14, 'gold')
            p_wtrim.wall(_edge_pt(a, c, 0.5 * (yu0 + yu1), yn0 + 0.15), _edge_pt(a, c, yu0 + 0.15, 0.5 * (yn0 + yn1)), 0.045, 0.068, 0.14, 'gold')
            p_wtrim.wall(_edge_pt(a, c, yu1 - 0.15, 0.5 * (yn0 + yn1)), _edge_pt(a, c, 0.5 * (yu0 + yu1), yn1 - 0.15), 0.045, 0.068, 0.14, 'gold')
        elif L < 9.5:
            # Short chamfer / return walls: crisp ashlar cladding with subtle horizontal band courses
            _edge_box(p_shell, a, c, 0.0, L, -0.72, 0.0, 0.20, 19.50, 'ashlar1')
            for zf in Z_FL[1:]:
                _edge_box(p_trim, a, c, 0.0, L, -0.72, 0.05, zf - 0.18, zf + 0.18, 'ashlar2')
        else:
            # Standard 5F HQU lab facades (NE, NW, and SE courtyard wings)
            # Corner stone return pilasters at each end
            corner = min(1.25, L * 0.06)
            _edge_box(p_shell, a, c, 0.0, corner, -0.75, 0.02, 0.20, 19.50, 'ashlar1')
            _edge_box(p_shell, a, c, L - corner, L, -0.75, 0.02, 0.20, 19.50, 'ashlar1')
            span = L - 2 * corner
            nb = max(2, int(round(span / 5.4)))
            bw = span / nb
            for bi in range(nb):
                bu0 = corner + bi * bw
                bu1 = bu0 + bw
                for fl in range(5):
                    use_wp = win_parts_s if ei <= 6 else win_parts_n
                    _bay_lframe_window(use_wp, a, c, bu0, bu1, Z_FL[fl], Z_FL[fl + 1], n_wall=0.0,
                                       wall_mat=('ashlar0' if (bi + fl) % 2 == 0 else 'ashlar2'),
                                       has_ac_box=(fl >= 1))
            # NE entrance steps, structurally braced white canopy & recessed glass vestibule (e12 only)
            if ei == 12:
                uc = L * 0.50
                _edge_box(p_trim, a, c, uc - 4.5, uc + 4.5, -0.20, 2.35, 4.15, 4.65, 'white_frame')
                # Flanking slender square steel entrance support piers & diagonal canopy tie-rods
                for du_c in (-4.15, 4.15):
                    _edge_box(p_trim, a, c, uc + du_c - 0.18, uc + du_c + 0.18, 1.75, 2.15, 0.20, 4.18, 'white_frame')
                _edge_steps(p_trim, a, c, uc - 4.2, uc + 4.2, 0.0, 1.85, 0.18, 0.85, steps=4, mat='granite_step')
                # Flanking low granite entrance planter curbs
                _edge_box(p_shell, a, c, uc - 6.8, uc - 4.3, 0.02, 1.55, 0.18, 0.72, 'granite_plinth')
                _edge_box(p_shell, a, c, uc + 4.3, uc + 6.8, 0.02, 1.55, 0.18, 0.72, 'granite_plinth')

    # Inner NW courtyard (hole0) facades: 5F continuous gallery windows & rooftop safety rail
    # Skip hi == 0 (SW courtyard edge hole_ccw[1]->hole_ccw[0]) because the V8.0 open sky atrium opens straight into it!
    for hc in hole_ccw:
        nh = len(hc)
        for hi in range(nh):
            if hi == 0:
                continue
            # Reverse direction so outward normal points INTO the courtyard!
            a, c = hc[(hi + 1) % nh], hc[hi]
            _, _, L = _edge_frame(a, c)
            _edge_railing(p_metal, a, c, 0.4, L - 0.4, -0.18, 20.52, h=0.95, mat='steel', rails=2, post_step=2.6)
            nb = max(4, int(round(L / 5.2)))
            for bi in range(nb):
                bu0 = L * bi / nb
                bu1 = L * (bi + 1) / nb
                for fl in range(5):
                    _bay_ribbon_window(win_parts_n, a, c, bu0, bu1, Z_FL[fl], Z_FL[fl + 1], n_wall=0.0,
                                       wall_mat='ashlar1', sill_mat='ashlar0', panes=3)

    # 3 Rooftop stair/elevator penthouses & mechanical screens (verified on official_drone_crop_me_civil.jpg & Esri z19)
    # Placed safely inside the 3 main wings of rel_6140107
    penthouses = [
        ((-12.0, 186.0), (14.0, 9.5), math.radians(-45.0), 19.65, 23.40),
        (( 38.0, 190.0), (15.0, 9.5), math.radians(-37.0), 19.65, 23.60),
        (( 86.0, 126.0), (14.5, 9.0), math.radians( 42.0), 19.65, 23.40),
        (( 58.0, 102.0), (11.0, 7.5), math.radians( 42.0), 19.65, 22.80),
    ]
    for (px, py), (pw, pd), ang, z0, z1 in penthouses:
        p_shell.box((px, py, (z0 + z1) * 0.5), (pw, pd, z1 - z0), 'ashlar1', ang)
        p_trim.box((px, py, z1 + 0.12), (pw + 0.35, pd + 0.35, 0.24), 'white_frame', ang)
        p_metal.box((px, py, (z0 + z1) * 0.5 + 0.3), (pw + 0.08, pd * 0.55, 1.10), 'louver_dark', ang)


# ==============================================================================
# 2. way_410479775 — 泛华科技大楼 (3,294 m², 9F NW tower + 5F SW/SE wings)
# ==============================================================================
def build_fanhua_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Clean geometric decomposition of the 15-vertex L-shape into its TWO real-world height wings
    # (verified on official_drone_crop_fh_comp.jpg, ref_04, ref_05, ref_06, Esri z19 & hqu.edu.cn):
    #   - NW 9-Story Tower Wing: vertices 14 -> 0 -> 1 -> 2 -> 10 -> 11 -> 12 -> 13 (approx [-122..-56, 261..329])
    #   - SW/SE 5-Story Wing:    vertices 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 10
    # Shared internal dividing line: v2 (-122.29, 261.26) -> v10 (-104.15, 267.96)?
    # Even cleaner: project along the NW wing axis (e00: (-67.05, 328.66) -> (-117.35, 283.61), L=67.52m, dir=-138.2deg)!
    # Notice v0=(-67.05, 328.66), v1=(-117.35, 283.61), v10=(-104.15, 267.96), v11=(-56.45, 310.66) form a crisp
    # 67.5m x 20.5m rectangle for the 9-story NW tower, while v2..v10 form the 5-story SW+SE L-wing!
    # Let's check exact seam with v1->v2->v10:
    # v1=(-117.35, 283.61), v2=(-108.37, 273.73) is indented, v3=(-122.29, 261.26), v4=(-75.83, 210.10), v5=(-36.08, 245.70)
    # Wait: let's build the 5-story base over the ENTIRE 15-vertex polygon first (0.20..20.50m),
    # and then rise the 9-story NW tower (20.50..34.0m) cleanly over the NW rectangular block!
    # That guarantees ZERO seam gaps at the L-junction AND exact <1mm OSM outer perimeter everywhere!

    # Base 5F core across entire footprint:
    # CRITICAL REAL-WORLD FIX (verified on zoom_sw_portal_deep.jpg, drone_fanhua_zoom.jpg & pano_fh_nw_road_2021.jpg):
    # - 4F-5F (12.0..19.5m) spans the FULL 15-vertex footprint (forming the dramatic 4F-5F glass bridge over the portal!)
    # - 1F-3F (0.20..12.0m) is COMPLETELY OPEN THROUGH under the SW 3-story portal (e03 left u=0..24.4m) AND stepped
    #   down to a 2F terracotta red-brick terrace podium at the West notch (e01/e02)!
    outer_in = _safe_offset(outer, 0.65)
    _poly_prism_general(p_core, outer_in, 12.00, 19.50, 'core')
    # Build 1F-3F core ONLY under (a) the 9F NW tower and (b) the SE/right portion of the 5F L-wing (leaving u=0..24.4m
    # of e03 100% OPEN THROUGH to the inner courtyard!)
    # Exact perpendicular depths of SW wing (e03->e10 = 17.92m) and SE wing (e04->e09 = 18.46m): keep core >=0.67m inside!
    (tx3c, ty3c), (nx3c, ny3c), L3c = _edge_frame(outer[3], outer[4])
    sw_solid_q = [
        _edge_pt(outer[3], outer[4], 24.4, -0.65),
        _edge_pt(outer[3], outer[4], L3c - 0.65, -0.65),
        _edge_pt(outer[3], outer[4], L3c - 0.65, -17.22),
        _edge_pt(outer[3], outer[4], 24.4, -17.22),
    ]
    p_core.prism(sw_solid_q, 0.20, 12.00, 'core')
    (tx4c, ty4c), (nx4c, ny4c), L4c = _edge_frame(outer[4], outer[5])
    se_solid_q = [
        _edge_pt(outer[4], outer[5], 0.65, -0.65),
        _edge_pt(outer[4], outer[5], L4c - 0.65, -0.65),
        _edge_pt(outer[4], outer[5], L4c - 0.65, -17.75),
        _edge_pt(outer[4], outer[5], 0.65, -17.75),
    ]
    p_core.prism(se_solid_q, 0.20, 12.00, 'core')
    _poly_prism_general(p_roof, _safe_offset(outer, 0.35), 19.50, 19.85, 'roof_tile_tan')
    _parapet_ring(p_shell, outer, 0.38, 19.60, 20.55, 'tile_cream')
    _parapet_ring(p_trim, outer, 0.44, 20.52, 20.68, 'white_frame', outer_shift=0.04)

    # 9F NW Tower volume (1F..9F: z=0.20..34.0m) strictly aligned to NW wing edges e00, e11, e14
    p_nw0 = outer[0]    # (-67.05, 328.66)
    p_nw1 = outer[1]    # (-117.35, 283.61)
    (tx0, ty0), (nx0, ny0), L0 = _edge_frame(p_nw0, p_nw1)
    w_nw = 20.15
    nw_quad = [
        p_nw0,
        p_nw1,
        (p_nw1[0] - nx0 * w_nw, p_nw1[1] - ny0 * w_nw),
        (p_nw0[0] - nx0 * w_nw, p_nw0[1] - ny0 * w_nw),
    ]
    nw_core_q = _safe_offset(nw_quad, 0.62)
    # 6F-9F core (z=19.60..33.10m) keeps full nw_quad footprint (enclosed by 6F-9F tower walls);
    # 3F-5F core (z=7.20..19.60m) clamps NE end inside outer[12] (+tx0*4.20) so ZERO raw core pokes past e12;
    # 1F-2F core (z=0.20..7.20m) also steps back 3.10m along e11 to open deep 2F lobby & piloti shadow depth!
    p_core.prism(nw_core_q, 19.60, 33.10, 'core')
    nw_core_mid = [
        (nw_core_q[0][0] + tx0 * 4.20, nw_core_q[0][1] + ty0 * 4.20),
        nw_core_q[1],
        nw_core_q[2],
        (nw_core_q[3][0] + tx0 * 4.20, nw_core_q[3][1] + ty0 * 4.20),
    ]
    p_core.prism(nw_core_mid, 7.20, 19.60, 'core')
    nw_core_low = [
        nw_core_mid[0],
        nw_core_mid[1],
        (nw_core_mid[2][0] + nx0 * 3.10, nw_core_mid[2][1] + ny0 * 3.10),
        (nw_core_mid[3][0] + nx0 * 3.10, nw_core_mid[3][1] + ny0 * 3.10),
    ]
    p_core.prism(nw_core_low, 0.20, 7.20, 'core')
    # Standard shallow core backing behind entire e11 facade (u=0.5..63.2m, strictly behind n=-0.75)
    _edge_box(p_core, outer[11], outer[12], 0.5, 63.2, -3.95, -0.78, 0.20, 7.20, 'core')
    p_roof.prism(_safe_offset(nw_quad, 0.35), 33.10, 33.45, 'concrete_dark')
    _parapet_ring(p_shell, nw_quad, 0.40, 33.15, 34.15, 'ashlar1')
    _parapet_ring(p_trim, nw_quad, 0.46, 34.12, 34.28, 'white_frame', outer_shift=0.04)

    # 9F NW Tower authentic roofscape (verified on Batch 2 #135/#160/#163!):
    # 1) Full-length open concrete rooftop pergola grid along NW half (t in [0.06, 0.46])
    for t_lb in (0.06, 0.26, 0.46):
        _quad_prism(p_trim, nw_quad, 0.10, 0.94, t_lb - 0.015, t_lb + 0.015, 34.18, 34.85, 'white_frame')
    for ri_p in range(18):
        sr_p = 0.10 + 0.84 * ri_p / 17
        _quad_prism(p_trim, nw_quad, sr_p - 0.004, sr_p + 0.004, 0.05, 0.47, 34.18, 34.85, 'white_frame')
    # 2) White mechanical room + dark stair penthouse + lab fume exhaust ductwork along SE half (t in [0.54, 0.90])
    _quad_prism(p_shell, nw_quad, 0.14, 0.28, 0.56, 0.88, 33.40, 36.20, 'white_frame')
    _quad_prism(p_trim, nw_quad, 0.135, 0.285, 0.555, 0.885, 36.15, 36.38, 'white_frame')
    _quad_prism(p_shell, nw_quad, 0.52, 0.66, 0.58, 0.86, 33.40, 35.60, 'white_frame')
    _quad_prism(p_metal, nw_quad, 0.30, 0.88, 0.66, 0.78, 33.45, 34.65, 'silver')
    for fi_9 in range(6):
        sf_9 = 0.32 + 0.54 * fi_9 / 5
        _quad_prism(p_metal, nw_quad, sf_9 - 0.018, sf_9 + 0.018, 0.56, 0.86, 33.45, 35.15, 'white_frame')

    Z_5F = [0.20, 4.40, 8.20, 12.00, 15.80, 19.60]
    Z_9F = [0.20, 4.30, 7.90, 11.50, 15.10, 18.70, 22.30, 25.90, 29.50, 33.10]
    win_parts = (p_shell, p_wtrim, p_glass, p_metal)

    # Facades of 9F NW Tower (upper 6F..9F on all 4 sides, + full 1F..9F on NW e00 & NE e14!)
    for qi in range(4):
        qa, qb = nw_quad[qi], nw_quad[(qi + 1) % 4]
        _, _, QL = _edge_frame(qa, qb)
        _edge_railing(p_metal, qa, qb, 0.5, QL - 0.5, -0.18, 34.25, h=1.05, mat='steel')
        if qi in (0, 2):
            # Long NW (e00, ref_06) and SE courtyard faces of 9F tower
            # Solid stone stair gable bay at left end (0..9.5m) with paired narrow slot windows (ref_06!)
            _edge_box(p_shell, qa, qb, 0.0, 9.2, -0.65, 0.02, 19.60 if qi == 2 else 0.20, 33.15, 'ashlar1')
            start_fl = 5 if qi == 2 else 0
            for fl in range(start_fl, 9):
                z0, z1 = Z_9F[fl], Z_9F[fl + 1]
                _edge_box(p_glass, qa, qb, 3.6, 5.6, -0.35, -0.25, z0 + 1.4, z0 + 2.2, 'glazing')
                _edge_box(p_metal, qa, qb, 3.6, 5.6, -0.30, -0.18, z0 + 1.75, z0 + 1.85, 'teal_frame')
            # Vertical full-height blue-glass stair curtain wall slot (9.2..13.8m, ref_06!)
            _curtain_wall_strip(p_glass, p_metal, qa, qb, 9.2, 13.8, 19.60 if qi == 2 else 0.40, 33.10,
                                n_face=-0.10, u_pitch=1.55, z_pitch=1.80, glass_mat='glazing', frame_mat='teal_frame')
            # Main 9-bay rhythmic concrete/cream frame + dark taupe spandrel + dark blue glass (ref_06!)
            nb = 9
            u_start, u_end = 13.8, QL - 1.2
            bw = (u_end - u_start) / nb
            for bi in range(nb):
                bu0 = u_start + bi * bw
                bu1 = bu0 + bw
                for fl in range(start_fl, 9):
                    _bay_ribbon_window(win_parts, qa, qb, bu0, bu1, Z_9F[fl], Z_9F[fl + 1], n_wall=0.0,
                                       wall_mat='ashlar1', sill_mat='spandrel_taupe', frame_mat='teal_frame',
                                       spandrel_h=1.18, recess=0.45, panes=3)
        else:
            # Gable end walls of 9F tower (qi=1 SW gable visible in official_drone_crop_fh_comp.jpg!, qi=3 NE gable)
            # Extend SW gable (qi=1) all the way down to z=7.20m (above West 2F red-brick podium!) so ZERO dark core shows!
            z_bot = 7.20 if qi == 1 else 19.60
            _edge_box(p_shell, qa, qb, 0.0, 2.5, -0.65, 0.02, z_bot, 33.15, 'ashlar0')
            _edge_box(p_shell, qa, qb, 5.8, QL, -0.65, 0.02, z_bot, 33.15, 'ashlar0')
            # Deep recessed vertical glazing strip near corner (official_drone_crop_fh_comp.jpg left!)
            _curtain_wall_strip(p_glass, p_metal, qa, qb, 2.5, 5.8, z_bot + 0.2, 32.8,
                                n_face=-0.32, u_pitch=1.1, z_pitch=1.8, glass_mat='glazing', frame_mat='teal_frame')
            # Horizontal relief band courses & paired upper ventilation louvers matching 5K drone photo
            for zf in Z_9F[2 if qi == 1 else 6:]:
                _edge_box(p_trim, qa, qb, 0.0, QL, -0.02, 0.09, zf - 0.14, zf + 0.14, 'ashlar2')
            if qi == 1:
                _edge_louvers(p_metal, qa, qb, QL - 6.2, QL - 2.6, 0.01, 0.12, 29.8, 32.2, 'louver_dark', pitch=0.22, slat_t=0.05)

    # Walk all 15 outer edges of the 5F body (e05..e08 abut 1F red-brick podium way_410484806 -> 2F..5F OPEN onto the 2F terrace!)
    SEAM_EDGES = {5, 6, 7, 8}
    n_out = len(outer)
    for ei in range(n_out):
        a, c = outer[ei], outer[(ei + 1) % n_out]
        _, _, L = _edge_frame(a, c)
        if ei in SEAM_EDGES:
            # 1F (z=0.20..5.10m) is flush party-wall behind way_410484806 red-brick podium;
            # 2F..5F (z=5.10..19.60m) face directly onto the giant 2F terrace platform ("大平台", verified on ref_07!)
            _edge_box(p_shell, a, c, 0.0, L, -0.65, -0.02, 0.20, 5.10, 'ashlar1')
            if ei in (7, 8):
                # Exposed 2F..5F facades with full ribbon windows + 2F glass terrace access bay opening onto 2F platform!
                nb = 3 if ei == 7 else 2
                bw = (L - 0.6) / nb
                _edge_box(p_shell, a, c, 0.0, 0.3, -0.65, 0.02, 5.10, 19.60, 'tile_cream')
                _edge_box(p_shell, a, c, L - 0.3, L, -0.65, 0.02, 5.10, 19.60, 'tile_cream')
                for bi in range(nb):
                    bu0 = 0.3 + bi * bw
                    bu1 = bu0 + bw
                    for fl in range(1, 5):
                        z0_f = 5.10 if fl == 1 else Z_5F[fl]
                        sp_h = 0.22 if (fl == 1 and bi == 1) else 1.05
                        _bay_ribbon_window(win_parts, a, c, bu0, bu1, z0_f, Z_5F[fl + 1], n_wall=0.0,
                                           wall_mat='tile_cream', sill_mat='spandrel_taupe', frame_mat='teal_frame',
                                           spandrel_h=sp_h, recess=0.38, panes=3)
            else:
                _edge_box(p_shell, a, c, 0.0, L, -0.65, 0.02, 5.10, 19.60, 'tile_cream')
                for zf in Z_5F[2:]:
                    _edge_box(p_trim, a, c, 0.0, L, -0.02, 0.06, zf - 0.14, zf + 0.14, 'ashlar2')
            continue
        if ei == 0:
            # Already built full 1F..9F on NW tower face! Just add proud ground plinth skirt
            _edge_box(p_shell, a, c, 0.02, L - 0.02, 0.005, 0.06, 0.18, 0.90, 'granite_plinth')
            continue

        # Rooftop perimeter tubular guardrail along 5F wings (ref_04, ref_05!)
        if ei in (3, 4, 9, 10, 11):
            _edge_railing(p_metal, a, c, 0.5, L - 0.5, -0.18, 20.66, h=1.05, mat='steel')

        if ei == 3:
            # ICONIC SW Entrance Facade facing 承志北路 (L=69.11m, verified on zoom_sw_portal_deep.jpg, drone_fanhua_zoom.jpg!)
            # Left third (u=0..24.4m): TRUE OPEN-THROUGH 3-STORY BREEZEWAY PORTAL (0.20..12.0m) looking straight into
            # the central courtyard! Supported by 3 giant square front piers & 3 rear courtyard piers (flush to e10 at n=-17.92m)!
            for up_c in (1.3, 9.4, 23.1):
                _edge_box(p_shell, a, c, up_c - 1.25, up_c + 1.25, -2.20, 0.10, 0.20, 12.00, 'tile_cream')
                if up_c > 7.0:
                    _edge_box(p_shell, a, c, up_c - 1.05, up_c + 1.05, -17.92, -16.10, 0.20, 12.00, 'tile_cream')
                    _edge_box(p_shell, a, c, up_c - 0.55, up_c + 0.55, -17.92, 0.10, 11.10, 12.10, 'tile_cream')
                else:
                    _edge_box(p_shell, a, c, up_c - 0.55, up_c + 0.55, -14.00, 0.10, 11.10, 12.10, 'tile_cream')
            # Front & rear lintel beams + breezeway soffit ceiling deck at z=11.4..12.2m
            _edge_box(p_shell, a, c, 0.0, 24.4, -17.92, 0.14, 11.55, 12.25, 'tile_cream')
            # Left bay inside portal (u=1.8..9.2m, verified 1:1 on Batch 2 #178 at H=30m!):
            # Smooth recessed terracotta red-brick lobby wall with tall corner windows +
            # wide terracotta red-brown soffit/lintel beam spanning straight across the open through-portal!
            _edge_box(p_brick, a, c, 1.8, 9.2, -16.80, -3.40, 0.20, 11.35, 'brick_terracotta')
            _edge_box(p_glass, a, c, 2.2, 3.8, -3.42, -3.32, 0.85, 10.60, 'glazing')
            _edge_box(p_metal, a, c, 2.2, 3.8, -3.38, -3.22, 4.30, 4.42, 'teal_frame')
            _edge_box(p_metal, a, c, 2.2, 3.8, -3.38, -3.22, 7.60, 7.72, 'teal_frame')
            _edge_box(p_glass, a, c, 7.4, 8.9, -3.42, -3.32, 0.85, 10.60, 'glazing')
            _edge_box(p_metal, a, c, 7.4, 8.9, -3.38, -3.22, 4.30, 4.42, 'teal_frame')
            # Iconic terracotta red-brown overhead lintel/soffit beam spanning across the open through-passage (#178!)
            _edge_box(p_brick, a, c, 9.2, 23.2, -17.85, -1.60, 9.65, 11.45, 'brick_terracotta')
            # FLAT GREY GRANITE PEDESTRIAN THROUGH-PASSAGE + LEFT-SIDE 6-STEP ENTRANCE STAIRS & RAMP (#178!)
            _edge_box(p_trim, a, c, 9.6, 22.8, -18.20, 0.15, 0.03, 0.16, 'paving')
            # Raised lobby entrance terrace & 6 wide granite steps on left side of passage (climbing toward red-brick lobby!)
            _edge_box(p_trim, a, c, 9.2, 10.6, -16.50, -4.20, 0.16, 1.08, 'granite_step')
            for si_p in range(6):
                z_s0 = 0.16 + si_p * (0.92 / 6)
                z_s1 = 0.16 + (si_p + 1) * (0.92 / 6)
                u_step_r = 10.6 + (6 - si_p) * 0.34
                _edge_box(p_trim, a, c, 10.6, u_step_r, -13.20, -4.40, z_s0, z_s1, 'granite_step')
            # Low concrete cheek wall + stainless steel handrail at courtyard end of steps (#178!)
            _edge_box(p_shell, a, c, 10.5, 12.7, -13.55, -13.15, 0.16, 1.12, 'concrete_slab')
            p_hr0 = _edge_pt(a, c, 10.75, -16.40)
            p_hr1 = _edge_pt(a, c, 10.75, -13.45)
            _edge_railing(p_metal, p_hr0, p_hr1, 0.0, math.hypot(p_hr1[0] - p_hr0[0], p_hr1[1] - p_hr0[1]),
                          0.0, 1.08, h=0.92, mat='steel', rails=2, post_step=1.4)
            # AUTHENTIC CENTRAL COURTYARD & EAST ENTRANCE INTERLOCKING-BRICK PLAZA (Batch 2 #135/#160 & ground 08!)
            # Unified watertight polygon extending cleanly along e11 up to outer[12] while staying >4m clear of LCY e06!
            fh_court_poly = [
                outer[11],
                outer[10],
                outer[9],
                (-65.59, 282.39),
                _edge_pt(outer[11], outer[12], 64.02, 14.80),
                outer[12],
            ]
            _poly_prism_general(p_trim, _safe_offset(fh_court_poly, 0.35), 0.03, 0.16, 'paving')
            # East-central raised landscaped courtyard garden bed leaving L-shaped pedestrian walkway wide open (#160!)
            _edge_box(p_shell, outer[9], outer[10], 2.5, 20.5, 2.2, 20.5, 0.16, 0.44, 'granite_plinth')
            _edge_box(p_trim, outer[9], outer[10], 2.9, 20.1, 2.6, 20.1, 0.24, 0.48, 'courtyard_green')
            # Full-height vertical blue-glass stair curtain wall slot right beside portal (u=24.4..28.8m, ref_05 & #178!)
            _curtain_wall_strip(p_glass, p_metal, a, c, 24.4, 28.8, 0.30, 12.00, n_face=-0.22,
                                u_pitch=1.45, z_pitch=1.95, glass_mat='glazing', frame_mat='teal_frame')
            # Right two-thirds (u=28.8..L, 1F-3F): TRUE PIERCED stone wall with deeply recessed 2F-3F vertical punched
            # windows + crisp protruding AC louver cages underneath (verified 1:1 on ref_05, ref_18 & #178!)
            # 1F dark framed horizontal lab windows & stone piers
            _curtain_wall_strip(p_glass, p_metal, a, c, 29.4, L - 1.0, 0.35, 3.85, n_face=-0.42,
                                u_pitch=1.90, z_pitch=1.75, glass_mat='glazing', frame_mat='teal_frame')
            for up in range(30, int(L - 2), 8):
                _edge_box(p_shell, a, c, up, up + 1.15, -0.68, 0.04, 0.20, 4.20, 'tile_cream')
            # Horizontal spandrel bands separating 1F/2F/3F/4F across u=28.8..L
            _edge_box(p_shell, a, c, 28.8, L, -0.68, 0.02, 3.85, 5.10, 'tile_cream')
            _edge_box(p_shell, a, c, 28.8, L, -0.68, 0.02, 7.65, 8.95, 'tile_cream')
            _edge_box(p_shell, a, c, 28.8, L, -0.68, 0.02, 11.45, 12.10, 'tile_cream')
            # Pierced 2F & 3F rhythmic vertical punched windows (11 columns across 40m -> true 0.45m deep recesses!)
            nw = 11
            uw_span = (L - 29.4)
            u_cur = 28.8
            for wi in range(nw):
                uc = 29.4 + uw_span * (wi + 0.5) / nw
                w_l, w_r = uc - 0.72, uc + 0.72
                # Solid stone pier between previous window and this window (for both 2F & 3F)
                for z0_w, z1_w in ((5.10, 7.65), (8.95, 11.45)):
                    _edge_box(p_shell, a, c, u_cur, w_l, -0.68, 0.02, z0_w + 0.01, z1_w - 0.01, 'tile_cream')
                    # Deep recessed dark core + blue glazing + aluminum mullion + protruding AC louver cage!
                    _edge_box(p_core, a, c, w_l, w_r, -0.70, -0.50, z0_w, z1_w, 'core')
                    _edge_box(p_glass, a, c, w_l + 0.04, w_r - 0.04, -0.46, -0.38, z0_w + 0.62, z1_w - 0.06, 'glazing')
                    _edge_box(p_metal, a, c, w_l, w_r, -0.44, -0.30, z1_w - 0.08, z1_w, 'teal_frame')
                    _edge_box(p_metal, a, c, w_l, w_r, -0.44, -0.30, z0_w + 0.58, z0_w + 0.65, 'teal_frame')
                    _edge_box(p_metal, a, c, uc - 0.03, uc + 0.03, -0.44, -0.32, z0_w + 0.62, z1_w - 0.06, 'teal_frame')
                    # Protruding horizontal AC louver grille at window sill (ref_18!)
                    _edge_louvers(p_metal, a, c, w_l + 0.02, w_r - 0.02, -0.25, 0.16, z0_w + 0.04, z0_w + 0.56, 'silver', pitch=0.11, slat_t=0.028)
                u_cur = w_r
            for z0_w, z1_w in ((5.10, 7.65), (8.95, 11.45)):
                _edge_box(p_shell, a, c, u_cur, L, -0.68, 0.02, z0_w + 0.01, z1_w - 0.01, 'tile_cream')
            # 4F–5F (z=12.00..19.65m, verified 1:1 on Batch 2 #178 at H=30m!):
            # Left wider horizontal louver bay (u=1.4..9.4m) + narrower second louver bay (u=10.6..16.2m)
            # + continuous 2-story dark blue-green glass curtain wall from u=16.2m to L-2.6m + corner vertical windows!
            _edge_box(p_shell, a, c, 0.0, 1.4, -0.65, 0.08, 12.00, 19.65, 'tile_cream')
            _edge_box(p_shell, a, c, 9.4, 10.6, -0.65, 0.08, 12.00, 19.65, 'tile_cream')
            _edge_box(p_core, a, c, 1.4, 9.4, -0.62, -0.44, 12.20, 19.20, 'core')
            _edge_box(p_core, a, c, 10.6, 16.2, -0.62, -0.44, 12.20, 19.20, 'core')
            _edge_box(p_glass, a, c, 1.4, 9.4, -0.42, -0.34, 12.20, 19.20, 'glazing')
            _edge_box(p_glass, a, c, 10.6, 16.2, -0.42, -0.34, 12.20, 19.20, 'glazing')
            _edge_louvers(p_metal, a, c, 1.4, 9.4, -0.22, 0.06, 12.35, 19.15, 'concrete_arch', pitch=0.82, slat_t=0.22)
            _edge_louvers(p_metal, a, c, 10.6, 16.2, -0.22, 0.06, 12.35, 19.15, 'concrete_arch', pitch=0.82, slat_t=0.22)
            _curtain_wall_strip(p_glass, p_metal, a, c, 16.2, L - 2.6, 12.10, 19.55, n_face=-0.08,
                                u_pitch=1.50, z_pitch=1.82, glass_mat='glazing', frame_mat='teal_frame',
                                spandrel_zs=[15.80])
            # Proud aluminum vertical fins & 4 horizontal transom bands matching #178 pixel-for-pixel!
            n_cw = 32
            for ci in range(n_cw + 1):
                uc_f = 16.2 + (L - 18.8) * ci / n_cw
                _edge_box(p_metal, a, c, uc_f - 0.045, uc_f + 0.045, -0.10, 0.12, 12.10, 19.55, 'teal_frame')
            for zc_f in (12.15, 13.85, 15.80, 17.55, 19.45):
                _edge_box(p_metal, a, c, 16.2, L - 2.6, -0.10, 0.10, zc_f - 0.05, zc_f + 0.05, 'teal_frame')
            # Right corner stone pier with stacked corner vertical windows (#178 far right!)
            _edge_box(p_shell, a, c, L - 2.6, L, -0.65, 0.08, 12.00, 19.65, 'tile_cream')
            _edge_box(p_glass, a, c, L - 2.0, L - 0.55, -0.16, -0.06, 12.40, 15.20, 'glazing')
            _edge_box(p_glass, a, c, L - 2.0, L - 0.55, -0.16, -0.06, 16.20, 19.10, 'glazing')
            # Crisp overhanging white cornice fascia along 5F SW top edge (#178!)
            _edge_box(p_trim, a, c, 0.0, L, -0.10, 0.24, 19.55, 20.52, 'white_frame')
        elif ei == 4:
            # SE Facade facing road toward ME Lab (L=53.36m, verified on ref_04_fh_se_facade.png!)
            nb = 8
            bw = (L - 2.0) / nb
            _edge_box(p_shell, a, c, 0.0, 1.0, -0.65, 0.02, 0.20, 19.60, 'tile_cream')
            _edge_box(p_shell, a, c, L - 1.0, L, -0.65, 0.02, 0.20, 19.60, 'tile_cream')
            for bi in range(nb):
                bu0 = 1.0 + bi * bw
                bu1 = bu0 + bw
                # Narrow vertical louver chase between bays (ref_04!)
                if bi in (1, 4, 6):
                    _edge_louvers(p_metal, a, c, bu0, bu0 + 0.85, -0.25, -0.02, 4.40, 19.20, 'louver_dark', pitch=0.22, slat_t=0.045)
                    bu0 += 0.90
                for fl in range(5):
                    _bay_ribbon_window(win_parts, a, c, bu0, bu1, Z_5F[fl], Z_5F[fl + 1], n_wall=0.0,
                                       wall_mat='tile_cream', sill_mat='spandrel_taupe', frame_mat='teal_frame',
                                       spandrel_h=1.05, recess=0.38, panes=3)
        elif ei == 1:
            # West notch e01 (v1->v2, L=13.35m): lower SW gable of 9F tower already clad down to z=7.20m above;
            # below z=7.20m sits the 2F terracotta red-brick stepped terrace podium!
            _edge_box(p_brick, a, c, 0.0, L, -0.65, 0.02, 0.20, 7.20, 'brick_terracotta')
        elif ei == 2:
            # West notch e02 (v2->v3, L=18.69m):
            # 1) 4F-5F overhanging cream-tile side wall above the open portal (z=12.00..19.60m) + relief courses
            _edge_box(p_shell, a, c, 0.0, L, -0.65, 0.02, 12.00, 19.60, 'tile_cream')
            for zf in (15.80, 19.55):
                _edge_box(p_trim, a, c, 0.0, L, -0.02, 0.08, zf - 0.14, zf + 0.14, 'white_frame')
            _edge_railing(p_metal, a, c, 0.5, L - 0.5, -0.18, 20.66, h=1.05, mat='steel')
            # 2) WEST 2F TERRACOTTA RED-BRICK STEPPED TERRACE PODIUM ("西侧二层红砖大平台", verified on
            #    pano_fh_nw_road_2021.jpg & drone_fanhua_zoom.jpg!) tucked cleanly INSIDE the concave v1-v2-v3 notch
            #    (u=0..15.6m, n=0..+12.4m, z=0.20..7.20m) with 2 rows of dark blue windows + white terrace slab & railings!
            _edge_box(p_brick, a, c, 0.0, 15.6, -0.20, 12.40, 0.20, 7.05, 'brick_terracotta')
            _edge_box(p_trim, a, c, -0.05, 15.70, -0.25, 12.50, 7.02, 7.30, 'white_frame')
            # Two rows of recessed horizontal blue-glass windows on the NW road-facing face (n=12.40) & SW plaza face (u=15.6)
            for z0_p, z1_p in ((1.10, 3.15), (4.20, 6.25)):
                _edge_box(p_core, a, c, 1.4, 14.2, 12.28, 12.42, z0_p, z1_p, 'core')
                _edge_box(p_glass, a, c, 1.4, 14.2, 12.42, 12.48, z0_p, z1_p, 'glazing')
                _edge_box(p_metal, a, c, 1.4, 14.2, 12.40, 12.52, z0_p - 0.06, z0_p + 0.04, 'teal_frame')
                _edge_box(p_metal, a, c, 1.4, 14.2, 12.40, 12.52, z1_p - 0.04, z1_p + 0.06, 'teal_frame')
                for mu_p in (1.4, 4.6, 7.8, 11.0, 14.2):
                    _edge_box(p_metal, a, c, mu_p - 0.06, mu_p + 0.06, 12.40, 12.52, z0_p, z1_p, 'teal_frame')
                # SW plaza face windows (u=15.6, n=1.4..11.0) with dark core backing & vertical mullions
                _edge_box(p_core, a, c, 15.48, 15.62, 1.4, 11.0, z0_p, z1_p, 'core')
                _edge_box(p_glass, a, c, 15.62, 15.68, 1.4, 11.0, z0_p, z1_p, 'glazing')
                _edge_box(p_metal, a, c, 15.60, 15.72, 1.4, 11.0, z0_p - 0.06, z0_p + 0.04, 'teal_frame')
                _edge_box(p_metal, a, c, 15.60, 15.72, 1.4, 11.0, z1_p - 0.04, z1_p + 0.06, 'teal_frame')
                for mn_p in (1.4, 3.8, 6.2, 8.6, 11.0):
                    _edge_box(p_metal, a, c, 15.60, 15.72, mn_p - 0.06, mn_p + 0.06, z0_p, z1_p, 'teal_frame')
            # Full perimeter stainless guardrails along both exposed outer terrace edges (NW face + SW face!)
            _edge_railing(p_metal, a, c, 0.4, 15.4, 12.25, 7.30, h=1.08, mat='steel', rails=3, post_step=1.8)
            pw0 = _edge_pt(a, c, 15.45, 12.25)
            pw1 = _edge_pt(a, c, 15.45, 0.35)
            _edge_railing(p_metal, pw0, pw1, 0.0, math.hypot(pw1[0]-pw0[0], pw1[1]-pw0[1]), 0.0, 7.30, h=1.08, mat='steel', rails=3, post_step=1.8)
        elif L < 15.0:
            _edge_box(p_shell, a, c, 0.0, L, -0.65, 0.0, 0.20, 19.60, 'tile_cream')
            for zf in Z_5F[1:]:
                _edge_box(p_trim, a, c, 0.0, L, -0.65, 0.05, zf - 0.14, zf + 0.14, 'ashlar2')
        elif ei == 11:
            # EAST MAIN COURTYARD FACADE (e11: L=64.02m, out_n=+E-SE — restored to authentic Fanhua Tech Building!)
            # Verified on T09_labs.png & 2026 drone aerials (CS College 15-step grand staircase moved back to ME Lab e05!):
            # - Segment A (u=0.0..38.0m): 7 bays of gridded white piers, recessed windows & horizontal sage railings
            # - Segment B (u=38.0..44.5m): deep vertical dark blue-glass stair/atrium shaft (#163!)
            # - Segment C (u=44.5..64.02m): 4 regular continuation bays matching Segment A on 2F-5F + clean 1F podium
            #   glazed entrance vestibule, slim cantilevered white canopy & low 3-step granite threshold!
            nb_a = 7
            bw_a = 38.0 / nb_a
            for bi in range(nb_a):
                bu0, bu1 = bi * bw_a, (bi + 1) * bw_a
                for fl in range(5):
                    _bay_ribbon_window(win_parts, a, c, bu0, bu1, Z_5F[fl], Z_5F[fl + 1], n_wall=0.0,
                                       wall_mat='tile_cream', sill_mat='ashlar1', frame_mat='teal_frame',
                                       spandrel_h=1.10, recess=0.38, panes=3)
                    if fl >= 1:
                        _edge_railing(p_metal, a, c, bu0 + 0.45, bu1 - 0.45, -0.04, Z_5F[fl] + 0.12,
                                      h=0.98, mat='sage_louver', rails=4, post_step=2.2)
            # Segment B: deep recessed full-height dark blue-glass stair/atrium shaft (u=38.0..44.5m, #163/#134!)
            _edge_box(p_shell, a, c, 38.0, 38.65, -0.75, 0.10, 0.20, 19.60, 'tile_cream')
            _edge_box(p_shell, a, c, 43.85, 44.50, -0.75, 0.10, 0.20, 19.60, 'tile_cream')
            _curtain_wall_strip(p_glass, p_metal, a, c, 38.65, 43.85, 0.35, 19.50, n_face=-0.34,
                                u_pitch=1.30, z_pitch=1.90, glass_mat='glazing', frame_mat='teal_frame',
                                spandrel_zs=Z_5F[1:5], spandrel_h=0.55)
            # Segment C (u=44.50..64.02m): clean 4-bay regular continuation + restrained 1F podium entrance
            _edge_box(p_trim, a, c, 44.50, L, -0.10, 0.45, 0.02, 0.16, 'paving')
            nb_c = 4
            bw_c = (L - 44.50) / nb_c
            for bi in range(nb_c):
                bu0 = 44.50 + bi * bw_c
                bu1 = bu0 + bw_c
                for fl in range(5):
                    if fl == 0 and bi in (1, 2):
                        # Clean recessed 1F ground-level podium glazed entrance bay (u=49.38..59.14m)
                        _edge_box(p_shell, a, c, bu0 + 0.01, bu0 + 0.42, -0.72, 0.02, 0.20, Z_5F[1], 'tile_cream')
                        _edge_box(p_shell, a, c, bu1 - 0.42, bu1 - 0.01, -0.72, 0.02, 0.20, Z_5F[1], 'tile_cream')
                        _edge_box(p_shell, a, c, bu0 + 0.42, bu1 - 0.42, -0.72, 0.02, 3.85, Z_5F[1], 'tile_cream')
                        _curtain_wall_strip(p_glass, p_metal, a, c, bu0 + 0.42, bu1 - 0.42, 0.56, 3.85,
                                            n_face=-0.42, u_pitch=1.45, z_pitch=1.65, glass_mat='glazing', frame_mat='teal_frame')
                        continue
                    _bay_ribbon_window(win_parts, a, c, bu0, bu1, Z_5F[fl], Z_5F[fl + 1], n_wall=0.0,
                                       wall_mat='tile_cream', sill_mat='ashlar1', frame_mat='teal_frame',
                                       spandrel_h=1.10, recess=0.38, panes=3)
                    if fl >= 1:
                        _edge_railing(p_metal, a, c, bu0 + 0.45, bu1 - 0.45, -0.04, Z_5F[fl] + 0.12,
                                      h=0.98, mat='sage_louver', rails=4, post_step=2.2)
            # Restrained 1F podium cantilevered canopy & low 3-step granite threshold (u=49.8..58.7m)
            _edge_box(p_trim, a, c, 49.8, 58.7, -0.15, 1.85, 3.92, 4.32, 'white_frame')
            _edge_steps(p_trim, a, c, 50.0, 58.5, 0.0, 1.20, 0.16, 0.56, steps=3, mat='granite_step')
        else:
            # Courtyard & side facades (e09, e10): leave open 1F-3F on e10's portal end (u > L - 18m)!
            nb = max(3, int(round(L / 5.4)))
            bw = L / nb
            for bi in range(nb):
                bu0, bu1 = bi * bw, (bi + 1) * bw
                start_f = 3 if (ei == 10 and bu0 > L - 20.0) else 0
                for fl in range(start_f, 5):
                    _bay_ribbon_window(win_parts, a, c, bu0, bu1, Z_5F[fl], Z_5F[fl + 1], n_wall=0.0,
                                       wall_mat='tile_cream', sill_mat='ashlar1', frame_mat='teal_frame',
                                       spandrel_h=1.10, recess=0.38, panes=3)

    # Authentic 5F SW & SE rooftop mechanical equipment, stair penthouses, fume-hood exhaust blowers & solar PV
    # Verified 1:1 on Batch 2 #135/#160/#178!
    a3, b3 = outer[3], outer[4]
    a4, b4 = outer[4], outer[5]
    # 1) SW 5F wing: white equipment room + 2 dark-roofed stair penthouses + lab centrifugal exhaust blowers & silver ducts (#178!)
    _edge_box(p_shell, a3, b3, 19.5, 26.5, -14.8, -8.2, 19.85, 22.35, 'white_frame')
    _edge_box(p_shell, a3, b3, 35.5, 42.0, -16.5, -10.2, 19.85, 22.65, 'ashlar1')
    _edge_box(p_roof, a3, b3, 35.7, 41.8, -16.3, -10.4, 22.62, 22.85, 'concrete_dark')
    _edge_box(p_shell, a3, b3, 47.0, 54.5, -16.8, -10.0, 19.85, 22.80, 'ashlar1')
    _edge_box(p_roof, a3, b3, 47.2, 54.3, -16.6, -10.2, 22.78, 22.98, 'concrete_dark')
    # Lab fume-hood centrifugal blowers & silver horizontal exhaust ducts along SW roof (#178!)
    _edge_box(p_metal, a3, b3, 5.5, 18.5, -7.8, -4.8, 19.90, 21.15, 'silver')
    _edge_box(p_metal, a3, b3, 44.0, 65.5, -7.5, -4.5, 19.90, 21.15, 'silver')
    for u_bl in (8.0, 11.5, 15.0, 41.5, 55.5, 59.5, 63.5):
        _edge_box(p_trim, a3, b3, u_bl - 0.9, u_bl + 0.9, -7.6, -4.4, 20.15, 22.05, 'white_frame')
    # 2) SE 5F wing: large angled blue solar PV array + 3 dark skylight/exhaust wells + NE penthouse + ducts (#160/#135!)
    _edge_box(p_shell, a4, b4, 38.5, 46.5, -16.2, -9.0, 19.85, 22.80, 'ashlar1')
    _edge_box(p_roof, a4, b4, 38.7, 46.3, -16.0, -9.2, 22.78, 22.98, 'concrete_dark')
    # 3 dark skylight / exhaust wells along SE wing center
    for uw0, uw1 in ((10.5, 16.5), (19.0, 25.0), (26.5, 32.5)):
        _edge_box(p_shell, a4, b4, uw0, uw1, -11.5, -6.2, 19.85, 20.55, 'concrete_arch')
        _edge_box(p_roof, a4, b4, uw0 + 0.35, uw1 - 0.35, -11.15, -6.55, 20.42, 20.62, 'concrete_dark')
    # Prominent blue solar PV panel array on inner SE wing roof (u=24.0..38.0m, n=-17.2..-11.8m, #160/#135!)
    for pi_pv in range(4):
        u_pv0 = 24.5 + pi_pv * 3.3
        _edge_box(p_metal, a4, b4, u_pv0, u_pv0 + 2.95, -17.0, -11.8, 20.05, 20.42, 'solar_pv')
    # Silver lab exhaust ductwork & white blowers along outer SE parapet
    _edge_box(p_metal, a4, b4, 6.0, 44.0, -5.0, -2.6, 19.90, 21.05, 'silver')
    for u_se_b in (9.0, 15.0, 22.0, 30.0, 37.0):
        _edge_box(p_trim, a4, b4, u_se_b - 0.85, u_se_b + 0.85, -5.2, -2.5, 20.10, 21.85, 'white_frame')


# ==============================================================================
# 3. way_410484806 — 李朝耀大楼 / 泛华东南连体红砖大平台裙房 (810.4 m², 1F red-brick hall + huge 2F rooftop terrace!)
# Verified 100% on pano_fh_se_road_ne_corner.jpg, pano_arch_s_road.jpg, zoom_se_underpass.jpg & esri_courtyard_3x.jpg:
# There is NO 5-story tower on top of way_410484806! The ENTIRE footprint is a 1-story terracotta red-brick podium hall
# crowned by a massive open 2F rooftop terrace platform ("大平台", z=5.10m) with sage-green guardrails, an open SE
# portico underpass (e04), a white cantilevered rolling-door canopy on the NE road face, and an exterior staircase
# connecting the central courtyard up to the 2F terrace platform!
# ==============================================================================
def build_lichaoyao_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Recessed 1F core (set back 0.72m from East face e05 & 6.2m from SE open underpass e04!)
    (tx4, ty4), (nx4, ny4), L4 = _edge_frame(outer[4], outer[5])
    (tx5, ty5), (nx5, ny5), L5 = _edge_frame(outer[5], outer[6])
    podium_core = list(outer)
    podium_core[4] = (outer[4][0] - nx4 * 5.8, outer[4][1] - ny4 * 5.8)
    podium_core[5] = (outer[5][0] - nx5 * 0.72 - nx4 * 5.8, outer[5][1] - ny5 * 0.72 - ny4 * 5.8)
    podium_core[6] = (outer[6][0] - nx5 * 0.72, outer[6][1] - ny5 * 0.72)
    _poly_prism_general(p_brick, podium_core, 0.20, 4.92, 'brick_terracotta')

    # GIANT OPEN 2F ROOFTOP TERRACE PLATFORM ("大平台", z=4.90..5.10m) across the South/Central podium +
    # NE bright white standing-seam metal roofed hall with blue solar PV array (verified 1:1 on Batch 2 #135/#160!)
    _poly_prism_general(p_roof, _safe_offset(outer, 0.20), 4.88, 5.08, 'concrete_slab')
    a6, b6 = outer[6], outer[7]
    _, _, L6 = _edge_frame(a6, b6)
    # Taller NE hall (u=0..L6 along e06, depth 21.2m along e05, z=4.90..6.20m) with bright white standing-seam roof!
    _edge_box(p_brick, a6, b6, 0.0, L6, -21.2, 0.02, 4.90, 6.12, 'brick_terracotta')
    _edge_box(p_roof, a6, b6, 0.25, L6 - 0.25, -20.95, -0.25, 6.08, 6.38, 'metal_white_rib')
    # Fine standing-seam white metal roof ribs + white perimeter flashing (#160/#135!)
    for ri_l in range(14):
        ur_l = 1.0 + (L6 - 2.0) * ri_l / 13
        _edge_box(p_trim, a6, b6, ur_l - 0.04, ur_l + 0.04, -20.85, -0.35, 6.36, 6.46, 'white_frame')
    # Crisp blue solar PV panel array on NW half of white standing-seam metal roof (#160/#135!)
    for row_pv in range(2):
        n_pv0 = -15.5 + row_pv * 4.4
        for col_pv in range(4):
            u_pv0 = 11.2 + col_pv * 2.25
            _edge_box(p_metal, a6, b6, u_pv0, u_pv0 + 1.95, n_pv0, n_pv0 + 3.65, 6.42, 6.62, 'solar_pv')
    # Compact HVAC chiller units on the South open 2F red-brick terrace deck (tucked next to Fanhua SE wing, #160!)
    _edge_box(p_metal, a6, b6, 1.8, 7.2, -32.0, -23.5, 5.08, 6.15, 'silver')
    _edge_box(p_trim, a6, b6, 2.2, 6.8, -31.5, -27.5, 5.10, 6.35, 'white_frame')
    # NE face (e06, verified 1:1 on pano_arch_s_road.jpg!): cantilevered white concrete canopy + rolling shutter door + corner tall windows!
    _edge_box(p_metal, a6, b6, 6.2, 13.8, -0.35, 0.06, 0.22, 4.10, 'silver')
    _edge_box(p_trim, a6, b6, 5.0, 15.0, -0.10, 1.95, 4.12, 4.62, 'white_frame')
    for uw60, uw61 in ((1.8, 3.6), (17.2, 18.8), (19.8, 21.4)):
        _edge_box(p_glass, a6, b6, uw60 + 0.04, uw61 - 0.04, -0.30, 0.05, 0.55, 3.85, 'glazing')
        _edge_louvers(p_metal, a6, b6, uw60 + 0.06, uw61 - 0.06, -0.22, 0.08, 3.88, 4.55, 'silver', pitch=0.14, slat_t=0.03)
        _edge_box(p_metal, a6, b6, uw60, uw61, -0.28, 0.08, 2.20, 2.28, 'teal_frame')

    # Terracotta red-brick parapet coping around outer edges + stone ledge
    _parapet_ring(p_brick, outer, 0.34, 4.78, 5.20, 'brick_terracotta')

    # SE OPEN DRIVE-THROUGH / WALK-THROUGH RED-BRICK UNDERPASS (e04, verified 1:1 on zoom_se_underpass.jpg!)
    a4, b4 = outer[4], outer[5]
    _edge_box(p_brick, a4, b4, 0.0, 1.35, -5.8, 0.02, 0.20, 4.95, 'brick_terracotta')
    _edge_box(p_brick, a4, b4, L4 - 1.35, L4, -5.8, 0.02, 0.20, 4.95, 'brick_terracotta')
    _edge_box(p_brick, a4, b4, 0.0, L4, -5.8, 0.02, 3.85, 5.15, 'brick_terracotta')
    # Recessed dark glazed entrance doors inside the SE underpass (zoom_se_underpass.jpg!)
    _curtain_wall_strip(p_glass, p_metal, a4, b4, 1.4, L4 - 1.4, 0.22, 3.85, n_face=-5.65,
                        u_pitch=1.80, z_pitch=1.85, glass_mat='glazing', frame_mat='teal_frame')
    _edge_box(p_trim, a4, b4, 0.0, L4, -0.36, 0.10, 5.10, 5.22, 'ashlar1')
    _edge_railing(p_metal, a4, b4, 0.4, L4 - 0.4, -0.15, 5.22, h=1.12, mat='sage_louver', rails=4, post_step=1.8)

    # EAST ROAD TERRACOTTA RED-BRICK FACADE (e05, L=44.93m, verified on ref_07 + pano_arch_s_road.jpg!):
    # South half (u=0..24.4m): lower 2F open terrace (z=5.10m) with sage-green guardrail + pierced slots + dark louver bay (ref_07)
    # North half (u=24.4..44.93m): taller NE red-brick hall (z=6.12m) with rolling shutter cargo door + tall corner window!
    a5, b5 = outer[5], outer[6]
    _edge_box(p_trim, a5, b5, 0.0, 24.4, -0.36, 0.10, 5.10, 5.22, 'ashlar1')
    _edge_railing(p_metal, a5, b5, 0.4, 24.1, -0.15, 5.22, h=1.12, mat='sage_louver', rails=4, post_step=1.8)
    solid_spans = [(0.0, 4.4), (5.9, 8.0), (12.6, 17.0), (22.5, 29.0), (35.5, 40.5), (42.5, L5)]
    for u0_s, u1_s in solid_spans:
        if u1_s > u0_s + 0.1:
            _edge_box(p_brick, a5, b5, u0_s, u1_s, -0.72, 0.02, 0.20, 4.92, 'brick_terracotta')
    _edge_box(p_brick, a5, b5, 0.0, L5, -0.72, 0.02, 0.20, 0.62, 'brick_terracotta')
    _edge_box(p_brick, a5, b5, 0.0, L5, -0.72, 0.02, 4.32, 4.92, 'brick_terracotta')
    # Large dark intake louver bay (u=8.0..12.6, ref_07!)
    _edge_box(p_metal, a5, b5, 8.0, 12.6, -0.45, -0.02, 0.62, 0.76, 'teal_frame')
    _edge_box(p_metal, a5, b5, 8.0, 12.6, -0.45, -0.02, 4.20, 4.32, 'teal_frame')
    _edge_louvers(p_metal, a5, b5, 8.1, 12.5, -0.35, -0.02, 0.78, 4.18, 'louver_dark', pitch=0.28, slat_t=0.068)
    # Pierced paired vertical slot opening (u=4.4..5.9, ref_07!)
    _edge_box(p_brick, a5, b5, 4.4, 5.9, -0.72, 0.02, 2.30, 2.75, 'brick_terracotta')
    _edge_box(p_core, a5, b5, 4.44, 5.86, -0.68, -0.55, 0.62, 2.30, 'core')
    _edge_box(p_core, a5, b5, 4.44, 5.86, -0.68, -0.55, 2.75, 4.32, 'core')
    # Rolling steel cargo doors along East road (u=17.0..22.5 with white canopy, + u=29.0..35.5 in grey frame, pano_arch_s_road!)
    for du0, du1, has_canopy in ((17.0, 22.5, True), (29.0, 35.5, False)):
        _edge_box(p_metal, a5, b5, du0 + 0.05, du1 - 0.05, -0.52, -0.38, 0.22, 3.85, 'silver')
        _edge_box(p_brick, a5, b5, du0, du1, -0.72, 0.02, 3.85, 4.32, 'brick_terracotta')
        if has_canopy:
            _edge_box(p_trim, a5, b5, du0 - 1.0, du1 + 1.0, -0.10, 1.55, 3.85, 4.25, 'white_frame')
    # NE corner tall vertical window (u=40.5..42.5, pano_arch_s_road!)
    _edge_box(p_glass, a5, b5, 40.55, 42.45, -0.45, -0.37, 0.62, 3.85, 'glazing')
    _edge_box(p_metal, a5, b5, 40.50, 42.50, -0.42, -0.28, 2.20, 2.28, 'teal_frame')
    # Subtle horizontal architectural brick relief grooves across East wall
    for zb in (1.45, 2.72, 3.95):
        _edge_box(p_brick, a5, b5, 0.0, L5, 0.01, 0.055, zb, zb + 0.08, 'brick_terracotta')

    # COURTYARD (e07) terrace guardrails (South open-terrace half, leaving open landing at stair top u=23.0..27.2!)
    a7, b7 = outer[7], outer[0]
    _, _, L7 = _edge_frame(a7, b7)
    _edge_railing(p_metal, a7, b7, 27.4, L7 - 0.4, -0.15, 5.22, h=1.12, mat='sage_louver', rails=4, post_step=1.8)
    # Compact, grounded 2-flight exterior granite staircase tucked neatly along the South red-brick terrace edge,
    # connecting Fanhua's central courtyard up onto the 2F red-brick terrace without intruding into the open walkway!
    st7_u0, st7_u1 = 23.0, 27.2
    stair_bottom_n, stair_top_n = 5.6, 0.20
    stair_bottom_z, stair_top_z = 0.20, 4.88
    flight_run, landing_run, flight_steps = 2.20, 1.00, 10
    flight_rise = (stair_top_z - stair_bottom_z) * 0.5
    tread_run = flight_run / flight_steps
    riser = flight_rise / flight_steps
    landing_far_n = stair_bottom_n - flight_run
    landing_near_n = landing_far_n - landing_run
    landing_z = stair_bottom_z + flight_rise
    stair_flights = (
        (stair_bottom_n, stair_bottom_z),
        (landing_near_n, landing_z),
    )
    for n_start, z_start in stair_flights:
        for si in range(flight_steps):
            n_outer = n_start - si * tread_run
            zn0 = z_start + si * riser
            zn1 = z_start + (si + 1) * riser
            _edge_box(p_trim, a7, b7, st7_u0, st7_u1,
                      n_outer - tread_run, n_outer, zn0, zn1, 'granite_step')
    # Full-width mid-landing between the two flights.
    _edge_box(p_trim, a7, b7, st7_u0, st7_u1, landing_near_n, landing_far_n,
              landing_z - 0.16, landing_z, 'granite_step')

    # Sloped stone cheek walls retain the stair edges. Metal posts and rails sit
    # above them, with one continuous change of direction at the landing.
    for u_side in (st7_u0 - 0.22, st7_u1 + 0.22):
        # Solid triangular stair cheeks extend to grade and wrap beneath the
        # intermediate landing, eliminating the floating wedge at the switchback.
        for n0, z0, n1, z1 in (
            (stair_bottom_n, stair_bottom_z, landing_far_n, landing_z),
            (landing_near_n, landing_z, stair_top_n, stair_top_z),
        ):
            uc0, uc1 = u_side - 0.16, u_side + 0.16
            q00, q01 = _edge_pt(a7, b7, uc0, n0), _edge_pt(a7, b7, uc0, n1)
            q10, q11 = _edge_pt(a7, b7, uc1, n0), _edge_pt(a7, b7, uc1, n1)
            pts = [(q00[0], q00[1], 0.02), (q01[0], q01[1], 0.02),
                   (q01[0], q01[1], z1), (q00[0], q00[1], z0),
                   (q10[0], q10[1], 0.02), (q11[0], q11[1], 0.02),
                   (q11[0], q11[1], z1), (q10[0], q10[1], z0)]
            p_shell.solid(pts, [(0, 1, 2, 3), (4, 7, 6, 5),
                                (0, 4, 5, 1), (1, 5, 6, 2),
                                (2, 6, 7, 3), (3, 7, 4, 0)], 'granite_step')
        # Continuous solid landing seat between both flights.
        u0, u1 = u_side - 0.16, u_side + 0.16
        p_shell.prism([_edge_pt(a7, b7, u0, landing_near_n),
                       _edge_pt(a7, b7, u0, landing_far_n),
                       _edge_pt(a7, b7, u1, landing_far_n),
                       _edge_pt(a7, b7, u1, landing_near_n)],
                      0.02, landing_z, 'granite_step')
        rail_offset = 0.98
        rail_segments = (
            (stair_bottom_n, stair_bottom_z + rail_offset,
             landing_far_n, landing_z + rail_offset),
            (landing_far_n, landing_z + rail_offset,
             landing_near_n, landing_z + rail_offset),
            (landing_near_n, landing_z + rail_offset,
             stair_top_n, stair_top_z + rail_offset),
        )
        for n0, z0, n1, z1 in rail_segments:
            p_metal.rod((*_edge_pt(a7, b7, u_side, n0), z0),
                        (*_edge_pt(a7, b7, u_side, n1), z1), 0.065, 'steel')
        for n_start, z_start in stair_flights:
            for si in range(0, flight_steps + 1, 2):
                n_post = n_start - si * tread_run
                z_post = z_start + si * riser
                p_metal.rod((*_edge_pt(a7, b7, u_side, n_post), z_post + 0.12),
                            (*_edge_pt(a7, b7, u_side, n_post), z_post + rail_offset),
                            0.045, 'steel')


# ==============================================================================
# 4. civil_lab_jinlun — 土木学科实验大楼 (2,379 m², 5F concrete wing + arched dynamic hall)
# ==============================================================================
def build_civil_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])
    # Vertices: 0=(105,192), 1=(123,210) [SE junction e00, L=25.46m], 2=(54,276) [NE long e01, L=95.48m],
    #           3=(36,260) [NW end e02, L=24.08m], 0=(105,192) [SW road e03, L=96.88m]
    # Canonical quad q: edge 0->1 = SW road frontage (3 -> 0, L=96.88m), t=0..1 from SW toward NE (25m width)
    q = [outer[3], outer[0], outer[1], outer[2]]

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Leave SE 5.6m (s in [0.942, 1.0]) as the iconic open 4-level skybridge breezeway junction with fire_resist_lab (ref_10!)
    s_main_end = 0.942
    # Main volume core (0.20..19.50m)
    _quad_prism(p_core, q, 0.008, s_main_end - 0.008, 0.028, 0.972, 0.20, 19.50, 'core')

    # Main 5F fair-faced concrete perimeter wing along SW side (t in [0.0, 0.34]) and NW head (s in [0.0, 0.24])
    # Warm tan ceramic-tiled flat roof deck + inner lightwell recess + L-shaped dark penthouses (Batch 2 #119/#129!)
    _quad_prism(p_roof, q, 0.004, s_main_end, 0.008, 0.32, 19.40, 19.75, 'roof_tile_tan')
    _quad_prism(p_roof, q, 0.004, 0.24, 0.32, 0.992, 19.40, 19.75, 'roof_tile_tan')
    # Recessed dark inner lightwell slot between SW 5F wing & arched hall (s in [0.26, 0.56], t in [0.22, 0.32], #129!)
    _quad_prism(p_core, q, 0.26, 0.56, 0.22, 0.32, 19.72, 19.86, 'core')
    # L-shaped dark waterproofed stair/elevator penthouse at NW-SW junction + NW-NE penthouse (#119/#129!)
    _quad_prism(p_shell, q, 0.16, 0.26, 0.18, 0.42, 19.72, 22.85, 'concrete_arch')
    _quad_prism(p_roof, q, 0.165, 0.255, 0.185, 0.415, 22.82, 23.02, 'concrete_dark')
    _quad_prism(p_shell, q, 0.22, 0.32, 0.28, 0.42, 19.72, 22.55, 'concrete_arch')
    _quad_prism(p_roof, q, 0.225, 0.315, 0.285, 0.415, 22.52, 22.72, 'concrete_dark')
    _quad_prism(p_shell, q, 0.05, 0.14, 0.74, 0.92, 19.72, 21.85, 'concrete_arch')
    _quad_prism(p_roof, q, 0.055, 0.135, 0.745, 0.915, 21.82, 22.00, 'concrete_dark')
    # Iconic NW end triangular/tapered white steel pergola sunshade louver canopy (15 parallel white rafters, #119/#129!)
    _quad_prism(p_trim, q, 0.006, 0.014, 0.04, 0.96, 20.52, 20.92, 'white_frame')
    _quad_prism(p_trim, q, 0.072, 0.080, 0.04, 0.96, 20.52, 20.92, 'white_frame')
    for pi_c in range(15):
        tp_c = 0.06 + 0.88 * pi_c / 14
        s_span = 0.012 + 0.068 * (1.0 - 0.55 * tp_c)
        _quad_prism(p_trim, q, 0.008, s_span, tp_c - 0.006, tp_c + 0.006, 20.58, 20.90, 'white_frame')
    # Perimeter parapet around main body
    main_poly = [_quad_pt(q, 0.0, 0.0), _quad_pt(q, s_main_end, 0.0),
                 _quad_pt(q, s_main_end, 1.0), _quad_pt(q, 0.0, 1.0)]
    _parapet_ring(p_shell, main_poly, 0.42, 19.45, 20.55, 'concrete_arch')
    _parapet_ring(p_trim, main_poly, 0.48, 20.50, 20.66, 'white_frame', outer_shift=0.04)

    # ICONIC LONG-SPAN ARCHED WHITE STANDING-SEAM METAL BARREL ROOF (动力实验室, Batch 2 #119/#129/#135!)
    # Spans s in [0.24, 0.938] (~68m long!), t in [0.31, 0.98] (~17m wide!)
    n_arc = 12
    t0_r, t1_r = 0.31, 0.98
    z_spring, z_rise = 19.55, 1.95
    sec_s0, sec_s1 = [], []
    # Build curved barrel-vault shell with thickness 0.38m
    for k in range(n_arc + 1):
        u = k / n_arc
        t_val = t0_r + (t1_r - t0_r) * u
        arch = math.sin(u * math.pi) * z_rise
        p0 = _quad_pt(q, 0.24, t_val)
        p1 = _quad_pt(q, 0.938, t_val)
        sec_s0.append((p0[0], p0[1], z_spring + arch))
        sec_s1.append((p1[0], p1[1], z_spring + arch))
    # Close arch profile underneath along chord to make a strictly watertight closed loft!
    for k in range(n_arc - 1, 0, -1):
        u = k / n_arc
        t_val = t0_r + (t1_r - t0_r) * u
        arch = math.sin(u * math.pi) * z_rise - 0.42
        p0 = _quad_pt(q, 0.24, t_val)
        p1 = _quad_pt(q, 0.938, t_val)
        sec_s0.append((p0[0], p0[1], z_spring + arch))
        sec_s1.append((p1[0], p1[1], z_spring + arch))
    p_roof.loft([sec_s0, sec_s1], 'metal_white_rib', caps=True)

    # Clean raised white longitudinal ridge skylight / exhaust monitor along the arched roof spine (#119/#129!)
    _quad_prism(p_trim, q, 0.29, 0.91, 0.59, 0.70, z_spring + z_rise - 0.16, z_spring + z_rise + 0.68, 'metal_white_rib')
    _quad_prism(p_trim, q, 0.286, 0.914, 0.582, 0.708, z_spring + z_rise + 0.66, z_spring + z_rise + 0.78, 'white_frame')
    # Crisp low-profile white standing-seam structural roof ribs hugging the barrel shell (#119/#129!)
    for ri in range(14):
        sr = 0.26 + (0.92 - 0.26) * ri / 13
        r_s0, r_s1 = [], []
        for k in range(n_arc + 1):
            u = k / n_arc
            t_val = t0_r + (t1_r - t0_r) * u
            arch = math.sin(u * math.pi) * z_rise
            p0 = _quad_pt(q, sr - 0.0016, t_val)
            p1 = _quad_pt(q, sr + 0.0016, t_val)
            r_s0.append((p0[0], p0[1], z_spring + arch + 0.08))
            r_s1.append((p1[0], p1[1], z_spring + arch + 0.08))
        for k in range(n_arc - 1, 0, -1):
            u = k / n_arc
            t_val = t0_r + (t1_r - t0_r) * u
            arch = math.sin(u * math.pi) * z_rise
            p0 = _quad_pt(q, sr - 0.0016, t_val)
            p1 = _quad_pt(q, sr + 0.0016, t_val)
            r_s0.append((p0[0], p0[1], z_spring + arch - 0.05))
            r_s1.append((p1[0], p1[1], z_spring + arch - 0.05))
        p_roof.loft([r_s0, r_s1], 'white_frame', caps=True)

    # SW Fair-Faced Concrete Main Facade (e03: q[0]->q[1] up to s_main_end, verified on ref_09_civil_lab_sw.png!)
    a_sw = q[0]
    b_sw = _quad_pt(q, s_main_end, 0.0)
    _, _, L_sw = _edge_frame(a_sw, b_sw)
    Z_CIV = [0.20, 5.10, 8.85, 12.55, 16.25, 19.65]
    win_parts = (p_shell, p_wtrim, p_glass, p_metal)

    # 1F Double-height concrete testing bays + cantilevered white concrete canopies + heavy steel cargo doors (ref_09!)
    nb_sw = 14
    bw_sw = L_sw / nb_sw
    for bi in range(nb_sw):
        bu0, bu1 = bi * bw_sw, (bi + 1) * bw_sw
        # 1F heavy concrete piers + header strictly between piers (1cm joint reveal)
        _edge_box(p_shell, a_sw, b_sw, bu0 + 0.01, bu0 + 0.65, -0.75, 0.02, 0.21, 5.09, 'concrete_arch')
        _edge_box(p_shell, a_sw, b_sw, bu1 - 0.65, bu1 - 0.01, -0.75, 0.02, 0.21, 5.09, 'concrete_arch')
        _edge_box(p_shell, a_sw, b_sw, bu0 + 0.66, bu1 - 0.66, -0.75, 0.02, 4.35, 5.09, 'concrete_arch')
        if bi in (3, 9):
            # Heavy 2x4 paneled double-leaf steel equipment bay door + twin vent grilles + cantilevered white canopy (ref_09 left!)
            du0, du1 = bu0 + 0.65, bu1 - 0.65
            _edge_box(p_metal, a_sw, b_sw, du0, du1, -0.50, -0.40, 0.22, 3.65, 'metal')
            # Vertical & horizontal steel door stiles/rails (4 cols x 4 rows matching ref_09!)
            for ci in range(5):
                ud = du0 + (du1 - du0) * ci / 4
                _edge_box(p_metal, a_sw, b_sw, ud - 0.045, ud + 0.045, -0.42, -0.32, 0.22, 3.65, 'zinc')
            for ri_d in range(5):
                zd = 0.22 + (3.65 - 0.22) * ri_d / 4
                _edge_box(p_metal, a_sw, b_sw, du0, du1, -0.42, -0.32, zd - 0.045, zd + 0.045, 'zinc')
            # Twin upper door ventilation louver grilles
            _edge_louvers(p_metal, a_sw, b_sw, du0 + 0.35, (du0 + du1) * 0.5 - 0.20, -0.41, -0.31, 2.25, 2.75, 'louver_dark', pitch=0.10, slat_t=0.025)
            _edge_louvers(p_metal, a_sw, b_sw, (du0 + du1) * 0.5 + 0.20, du1 - 0.35, -0.41, -0.31, 2.25, 2.75, 'louver_dark', pitch=0.10, slat_t=0.025)
            _edge_box(p_glass, a_sw, b_sw, du0, du1, -0.48, -0.40, 3.65, 4.35, 'glazing')
            _edge_box(p_trim, a_sw, b_sw, bu0 + 0.20, bu1 - 0.20, -0.10, 1.55, 3.55, 4.02, 'white_frame')
        elif bi in (4, 10):
            # Glazed entrance vestibule + cantilevered white canopy (ref_09 right!)
            _edge_box(p_glass, a_sw, b_sw, bu0 + 0.65, bu1 - 0.65, -0.52, -0.44, 0.22, 4.35, 'glazing')
            _edge_box(p_trim, a_sw, b_sw, bu0 + 0.30, bu1 - 0.30, -0.10, 1.45, 3.45, 3.92, 'white_frame')
        else:
            _edge_box(p_glass, a_sw, b_sw, bu0 + 0.65, bu1 - 0.65, -0.50, -0.42, 1.15, 4.35, 'glazing')
            _edge_box(p_shell, a_sw, b_sw, bu0 + 0.65, bu1 - 0.65, -0.60, -0.10, 0.20, 1.15, 'concrete_dark')
            _edge_box(p_metal, a_sw, b_sw, bu0 + 0.65, bu1 - 0.65, -0.46, -0.36, 2.80, 2.88, 'teal_frame')

        # 2F–5F fair-faced concrete bays with white L-frame mullions + observation balcony at bi in (4, 10) (ref_09!)
        for fl in range(1, 5):
            if bi in (4, 10) and fl == 1:
                _edge_box(p_shell, a_sw, b_sw, bu0, bu1, -0.75, 0.0, Z_CIV[fl], Z_CIV[fl] + 0.38, 'concrete_arch')
                _edge_railing(p_metal, a_sw, b_sw, bu0 + 0.25, bu1 - 0.25, -0.08, Z_CIV[fl] + 0.38, h=1.08, mat='steel', rails=2)
                _edge_box(p_glass, a_sw, b_sw, bu0 + 0.30, bu1 - 0.30, -0.68, -0.60, Z_CIV[fl] + 0.38, Z_CIV[fl + 1] - 0.35, 'glazing')
                continue
            _bay_lframe_window(win_parts, a_sw, b_sw, bu0, bu1, Z_CIV[fl], Z_CIV[fl + 1], n_wall=0.0,
                               wall_mat='concrete_arch', mullion_mat='white_frame',
                               spandrel_mat='concrete_dark', has_ac_box=True)

    # NE High-Bay Facade (q[2]->q[3] from s_main_end back to 0): concrete piers + high-bay clerestory windows
    a_ne = _quad_pt(q, s_main_end, 1.0)
    b_ne = q[3]
    _, _, L_ne = _edge_frame(a_ne, b_ne)
    nb_ne = 14
    bw_ne = L_ne / nb_ne
    for bi in range(nb_ne):
        bu0, bu1 = bi * bw_ne, (bi + 1) * bw_ne
        _edge_box(p_shell, a_ne, b_ne, bu0 + 0.01, bu0 + 0.55, -0.72, 0.04, 0.21, 19.54, 'concrete_arch')
        _edge_box(p_shell, a_ne, b_ne, bu1 - 0.55, bu1 - 0.01, -0.72, 0.04, 0.21, 19.54, 'concrete_arch')
        _edge_box(p_shell, a_ne, b_ne, bu0 + 0.56, bu1 - 0.56, -0.72, -0.06, 0.21, 13.50, 'concrete_dark')
        # Tall upper clerestory industrial ribbon windows (z=13.5..18.2m)
        _edge_box(p_glass, a_ne, b_ne, bu0 + 0.55, bu1 - 0.55, -0.45, -0.37, 13.50, 18.20, 'glazing')
        _edge_box(p_metal, a_ne, b_ne, bu0 + 0.55, bu1 - 0.55, -0.42, -0.32, 15.80, 15.88, 'teal_frame')
        _edge_box(p_shell, a_ne, b_ne, bu0 + 0.56, bu1 - 0.56, -0.72, 0.02, 18.20, 19.54, 'concrete_arch')

    # NW End Wall (q[3]->q[0], L=24.08m): 5F fair-faced concrete end facade with rhythmic studio windows
    a_nw, b_nw = q[3], q[0]
    _, _, L_nw = _edge_frame(a_nw, b_nw)
    nb_nw = 4
    for bi in range(nb_nw):
        bu0, bu1 = L_nw * bi / nb_nw, L_nw * (bi + 1) / nb_nw
        for fl in range(5):
            _bay_ribbon_window(win_parts, a_nw, b_nw, bu0, bu1, Z_CIV[fl], Z_CIV[fl + 1], n_wall=0.0,
                               wall_mat='concrete_arch', sill_mat='concrete_dark', frame_mat='teal_frame',
                               spandrel_h=1.10, recess=0.42, panes=3)

    # SE Breezeway End Wall (q[1] at s_main_end) + 4 STACKED CONCRETE SKYBRIDGES to fire_resist_lab (ref_10!)
    p_se0 = _quad_pt(q, s_main_end, 0.0)
    p_se1 = _quad_pt(q, s_main_end, 1.0)
    _edge_box(p_shell, p_se0, p_se1, 0.0, 25.0, -0.65, 0.0, 0.20, 19.55, 'concrete_arch')
    for z_br in (5.10, 8.85, 12.55, 16.25):
        # Watertight concrete skybridge deck spanning s in [s_main_end, 1.0] across t in [0.12, 0.34]
        _quad_prism(p_shell, q, s_main_end - 0.002, 1.002, 0.12, 0.34, z_br - 0.55, z_br + 0.12, 'concrete_arch')
        # Stainless steel bridge railings on SW & NE sides of bridge (ref_10!)
        ba0, ba1 = _quad_pt(q, s_main_end, 0.12), _quad_pt(q, 1.0, 0.12)
        bb0, bb1 = _quad_pt(q, 1.0, 0.34), _quad_pt(q, s_main_end, 0.34)
        _edge_railing(p_metal, ba0, ba1, 0.1, 5.4, 0.08, z_br + 0.12, h=1.08, mat='steel', rails=2, post_step=1.8)
        _edge_railing(p_metal, bb0, bb1, 0.1, 5.4, 0.08, z_br + 0.12, h=1.08, mat='steel', rails=2, post_step=1.8)


# ==============================================================================
# 5. fire_resist_lab — 结构抗火实验室 (1,476 m², high-bay white/concrete hall + 4F annex)
# ==============================================================================
def build_fire_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])
    # Vertices: 0=(146,151), 1=(164,169) [SE end e00, L=25.46m], 2=(123,210) [NE long e01, L=57.98m],
    #           3=(105,192) [NW seam e02, L=25.46m], 0=(146,151) [SW road e03, L=57.98m]
    # Canonical quad q: edge 0->1 = SW road frontage (3 -> 0, L=57.98m), t=0..1 SW->NE
    q = [outer[3], outer[0], outer[1], outer[2]]

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Two clearly observed architectural zones on ref_11_fire_lab_se.png & Esri z19:
    #   - Zone 1 (NW annex, s in [0.0, 0.38], ~22m): 4-story fair-faced concrete lab annex (H = 16.5m) with
    #     external steel louver/equipment cages (ref_11 left!) & rooftop guardrail
    #   - Zone 2 (SE High-Bay Fire Testing Hall, s in [0.38, 1.0], ~36m): 15.5m tall monolithic high-bay hall
    #     with bright white vertically-ribbed metal SE end wall + 3-tier asymmetric dark-framed industrial glass
    #     window stack (ref_11 right!) + weathered rust-brown corrugated roof recessed inside parapet (Esri z19!)
    s_split = 0.38

    # --- Zone 1: NW 4F Concrete Annex (H=16.5m) ---
    q1 = [_quad_pt(q, 0.0, 0.0), _quad_pt(q, s_split, 0.0), _quad_pt(q, s_split, 1.0), _quad_pt(q, 0.0, 1.0)]
    p_core.prism(_safe_offset(q1, 0.62), 0.20, 15.70, 'core')
    p_roof.prism(_safe_offset(q1, 0.32), 15.70, 16.00, 'concrete_slab')
    _parapet_ring(p_shell, q1, 0.38, 15.75, 16.55, 'concrete_arch')
    _parapet_ring(p_trim, q1, 0.44, 16.52, 16.66, 'white_frame', outer_shift=0.04)

    Z_ANX = [0.20, 4.40, 8.20, 12.00, 15.75]
    win_parts = (p_shell, p_wtrim, p_glass, p_metal)
    # SW & NE facades of annex
    for qa, qb in ((q1[0], q1[1]), (q1[2], q1[3])):
        _, _, aL = _edge_frame(qa, qb)
        _edge_railing(p_metal, qa, qb, 0.4, aL - 0.4, -0.18, 16.66, h=1.05, mat='steel')
        nb = 4
        bw = aL / nb
        for bi in range(nb):
            bu0, bu1 = bi * bw, (bi + 1) * bw
            for fl in range(4):
                _bay_ribbon_window(win_parts, qa, qb, bu0, bu1, Z_ANX[fl], Z_ANX[fl + 1], n_wall=0.0,
                                   wall_mat='concrete_arch', sill_mat='concrete_dark', frame_mat='teal_frame',
                                   spandrel_h=1.05, recess=0.40, panes=3)
            # External dark steel louver equipment cage on bays 1 & 2 of SW facade (ref_11 left!)
            if qa == q1[0] and bi in (1, 2):
                _edge_box(p_metal, qa, qb, bu0 + 0.45, bu0 + 1.55, 0.0, 0.55, 4.40, 15.60, 'louver_dark')
                _edge_box(p_metal, qa, qb, bu0 + 0.40, bu0 + 1.60, 0.52, 0.58, 4.40, 15.60, 'teal_frame')
    # NW seam wall (clean concrete wall receiving the 4 civil-lab skybridges!)
    _edge_box(p_shell, q1[3], q1[0], 0.0, 25.46, -0.62, 0.0, 0.20, 15.80, 'concrete_arch')

    # --- Zone 2: SE High-Bay Fire Testing Hall (H=15.5m, verified on Batch 2 #135 & ref_11!) ---
    # Batch 2 #135 proves Zone 2 has a bright WHITE standing-seam low-arched metal roof + matching white ridge monitor
    # continuing Civil Lab's architectural roof language, paired with a narrow tan flat-roofed concrete strip on SW!
    q2 = [_quad_pt(q, s_split, 0.0), _quad_pt(q, 1.0, 0.0), _quad_pt(q, 1.0, 1.0), _quad_pt(q, s_split, 1.0)]
    p_core.prism(_safe_offset(q2, 0.55), 0.20, 14.30, 'core')
    _quad_prism(p_roof, q, s_split + 0.005, 0.995, 0.015, 0.24, 14.25, 14.60, 'roof_tile_tan')
    # Bright white standing-seam low-arched metal roof deck spanning NE 75% of Fire Lab (#135!)
    n_af = 8
    tf0, tf1 = 0.22, 0.98
    zf_s, zf_r = 14.65, 1.35
    fs0, fs1 = [], []
    for k in range(n_af + 1):
        u = k / n_af
        tv = tf0 + (tf1 - tf0) * u
        ar = math.sin(u * math.pi) * zf_r
        p0, p1 = _quad_pt(q, s_split + 0.006, tv), _quad_pt(q, 0.994, tv)
        fs0.append((p0[0], p0[1], zf_s + ar))
        fs1.append((p1[0], p1[1], zf_s + ar))
    for k in range(n_af - 1, 0, -1):
        u = k / n_af
        tv = tf0 + (tf1 - tf0) * u
        ar = math.sin(u * math.pi) * zf_r - 0.34
        p0, p1 = _quad_pt(q, s_split + 0.006, tv), _quad_pt(q, 0.994, tv)
        fs0.append((p0[0], p0[1], zf_s + ar))
        fs1.append((p1[0], p1[1], zf_s + ar))
    p_roof.loft([fs0, fs1], 'metal_white_rib', caps=True)
    # Matching raised white longitudinal ridge smoke-exhaust monitor along Fire Lab spine (#135!)
    _quad_prism(p_trim, q, s_split + 0.06, 0.94, 0.53, 0.67, zf_s + zf_r - 0.14, zf_s + zf_r + 0.62, 'metal_white_rib')
    _quad_prism(p_trim, q, s_split + 0.055, 0.945, 0.522, 0.678, zf_s + zf_r + 0.60, zf_s + zf_r + 0.72, 'white_frame')

    # Perimeter parapet framing the high-bay hall
    _parapet_ring(p_shell, q2, 0.42, 14.30, 15.55, 'metal_white_rib')
    _parapet_ring(p_trim, q2, 0.48, 15.50, 15.68, 'white_frame', outer_shift=0.04)

    # Dark grey concrete plinth band along high-bay walls (z=0.20..1.04m, ref_11!)
    for qa, qb in ((q2[0], q2[1]), (q2[1], q2[2]), (q2[2], q2[3])):
        _, _, hL = _edge_frame(qa, qb)
        _edge_box(p_shell, qa, qb, 0.02, hL - 0.02, -0.55, 0.05, 0.20, 1.04, 'granite_plinth')

    # SE Monumental White Vertically-Ribbed End Wall (q2[1]->q2[2], L=25.46m, ref_11 right!)
    a_se, b_se = q2[1], q2[2]
    _, _, L_se = _edge_frame(a_se, b_se)
    # Main white vertical-ribbed wall cladding (with cutout openings for the 3-tier industrial glass stack)
    _edge_box(p_shell, a_se, b_se, 0.0, 11.4, -0.55, 0.02, 1.05, 15.55, 'metal_white_rib')
    _edge_box(p_shell, a_se, b_se, 19.4, L_se, -0.55, 0.02, 1.05, 15.55, 'metal_white_rib')
    # Spandrel strips between the 3 tiers of glass (u in [11.4, 19.4])
    _edge_box(p_shell, a_se, b_se, 11.4, 19.4, -0.55, 0.02, 6.20, 7.10, 'metal_white_rib')
    _edge_box(p_shell, a_se, b_se, 11.4, 19.4, -0.55, 0.02, 10.90, 11.60, 'metal_white_rib')
    _edge_box(p_shell, a_se, b_se, 11.4, 19.4, -0.55, 0.02, 14.65, 15.55, 'metal_white_rib')
    # Vertical rib fins across the monolithic white cladding (ref_11!)
    for ui in range(1, 14):
        ur = ui * 0.80
        if ur < 11.2:
            _edge_box(p_trim, a_se, b_se, ur - 0.03, ur + 0.03, 0.0, 0.09, 1.05, 15.45, 'white_frame')
    for ui in range(1, 8):
        ur = 19.6 + ui * 0.80
        if ur < L_se - 0.2:
            _edge_box(p_trim, a_se, b_se, ur - 0.03, ur + 0.03, 0.0, 0.09, 1.05, 15.45, 'white_frame')
    # 3-Tier Asymmetric Industrial Glass Window Stack (deeply recessed -0.34m + bold dark mullions, exact match to ref_11 right!):
    # Tier 1 (bottom wide 4x3 bay: u=11.4..19.4, z=1.05..6.20)
    _curtain_wall_strip(p_glass, p_metal, a_se, b_se, 11.4, 19.4, 1.05, 6.20, n_face=-0.34,
                        u_pitch=1.95, z_pitch=1.70, glass_mat='glazing', frame_mat='teal_frame')
    _edge_box(p_metal, a_se, b_se, 11.4, 19.4, -0.36, -0.06, 6.10, 6.22, 'teal_frame')
    _edge_box(p_metal, a_se, b_se, 11.4, 19.4, -0.36, -0.06, 1.05, 1.18, 'teal_frame')
    # Tier 2 (middle twin tall bays separated by white mullion pier: u=11.4..14.8 & 15.9..19.4, z=7.10..10.90)
    _edge_box(p_shell, a_se, b_se, 14.8, 15.9, -0.55, 0.02, 7.10, 10.90, 'metal_white_rib')
    _curtain_wall_strip(p_glass, p_metal, a_se, b_se, 11.4, 14.8, 7.10, 10.90, n_face=-0.34,
                        u_pitch=1.70, z_pitch=1.90, glass_mat='glazing', frame_mat='teal_frame')
    _curtain_wall_strip(p_glass, p_metal, a_se, b_se, 15.9, 19.4, 7.10, 10.90, n_face=-0.34,
                        u_pitch=1.70, z_pitch=1.90, glass_mat='glazing', frame_mat='teal_frame')
    # Tier 3 (upper single left clerestory bay: u=11.4..14.8, z=11.60..14.65; right solid white!)
    _edge_box(p_shell, a_se, b_se, 14.8, 19.4, -0.55, 0.02, 11.60, 14.65, 'metal_white_rib')
    _curtain_wall_strip(p_glass, p_metal, a_se, b_se, 11.4, 14.8, 11.60, 14.65, n_face=-0.34,
                        u_pitch=1.70, z_pitch=1.50, glass_mat='glazing', frame_mat='teal_frame')

    # SW & NE High-Bay Side Walls (ref_11 mid-left: concrete panels + deep recessed rolling cargo door + 6 upper clerestory slots!)
    for qa, qb in ((q2[0], q2[1]), (q2[2], q2[3])):
        _, _, sL = _edge_frame(qa, qb)
        du0, du1 = sL * 0.42, sL * 0.64
        _edge_box(p_shell, qa, qb, 0.0, du0, -0.55, 0.0, 1.05, 10.20, 'concrete_arch')
        _edge_box(p_shell, qa, qb, du1, sL, -0.55, 0.0, 1.05, 10.20, 'concrete_arch')
        _edge_box(p_shell, qa, qb, du0, du1, -0.55, 0.0, 9.50, 10.20, 'concrete_arch')
        _edge_box(p_shell, qa, qb, 0.0, sL, -0.55, 0.0, 14.20, 15.55, 'concrete_arch')
        _edge_box(p_metal, qa, qb, du0 + 0.05, du1 - 0.05, -0.45, -0.34, 0.25, 7.20, 'steel')
        for zk_s in range(1, 9):
            zz = 0.25 + (7.20 - 0.25) * zk_s / 9
            _edge_box(p_metal, qa, qb, du0 + 0.05, du1 - 0.05, -0.36, -0.28, zz - 0.03, zz + 0.03, 'zinc')
        _edge_box(p_trim, qa, qb, du0 - 0.20, du1 + 0.20, -0.30, 0.42, 7.15, 7.50, 'concrete_arch')
        _edge_louvers(p_metal, qa, qb, du0 + 0.10, du1 - 0.10, -0.35, -0.05, 7.55, 9.45, 'louver_dark', pitch=0.22, slat_t=0.05)
        # 5 tall vertical upper clerestory window/louver slots (z=10.2..14.2m, ref_11!)
        n_cl = 6
        bw = sL / n_cl
        for ci in range(n_cl):
            u0_c, u1_c = ci * bw, (ci + 1) * bw
            _edge_box(p_shell, qa, qb, u0_c, u0_c + 1.15, -0.55, 0.02, 10.20, 14.20, 'concrete_arch')
            _edge_box(p_shell, qa, qb, u1_c - 1.15, u1_c, -0.55, 0.02, 10.20, 14.20, 'concrete_arch')
            _curtain_wall_strip(p_glass, p_metal, qa, qb, u0_c + 1.15, u1_c - 1.15, 10.20, 14.20,
                                n_face=-0.18, u_pitch=1.20, z_pitch=1.95, glass_mat='glazing', frame_mat='teal_frame')


# ==============================================================================
# 6. arch_discipline_lab — 建筑学科实验大楼 (1,213 m², 4F studio lab with iconic white frame box)
# ==============================================================================
def build_arch_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])
    # Vertices: e00=(-22,322)->(-32,304), e01=(-32,304)->(-12,296), e02=(-12,296)->(1,326) [East main road L=32.70m!],
    #           e03=(1,326)->(-27,356) [NE L=41.04m], e04=(-27,356)->(-41,342) [NW L=19.80m], e05=(-41,342)->(-22,322) [SW L=27.59m]

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Recessed core + warm tiled roof deck + mitered parapet (4F: 0.20..17.20m, parapet 18.50m)
    _poly_prism_general(p_core, _safe_offset(outer, 0.65), 0.20, 17.20, 'core')
    _poly_prism_general(p_roof, _safe_offset(outer, 0.35), 17.20, 17.55, 'roof_tile_tan')
    _parapet_ring(p_shell, outer, 0.42, 17.25, 18.50, 'ashlar0')
    _parapet_ring(p_trim, outer, 0.48, 18.46, 18.62, 'white_frame', outer_shift=0.04)

    # AUTHENTIC ARCH LAB ROOFSCAPE (verified 1:1 on Batch 2 #129 at 151m -90deg vertical ortho!):
    # 1) 2x9 Open Rectangular Concrete Pergola Grid along NE wing e03 (v3->v4, L=41.04m)
    a3_ar, b3_ar = outer[3], outer[4]
    for n_pg in (-1.1, -4.9, -8.7):
        _edge_box(p_trim, a3_ar, b3_ar, 2.2, 37.8, n_pg - 0.18, n_pg + 0.18, 18.10, 18.72, 'white_frame')
    for k_pg in range(10):
        u_pg = 2.4 + 35.2 * k_pg / 9
        _edge_box(p_trim, a3_ar, b3_ar, u_pg - 0.18, u_pg + 0.18, -8.85, -0.95, 18.10, 18.72, 'white_frame')
        for n_col in (-1.1, -8.7):
            _edge_box(p_trim, a3_ar, b3_ar, u_pg - 0.16, u_pg + 0.16, n_col - 0.16, n_col + 0.16, 17.52, 18.12, 'white_frame')
    # 2) ICONIC CENTRAL TRIANGULAR 3-BAY GLASS SKYLIGHT ATRIUM crossed by 2 thick white diagonal beams (#129!)
    t_p0 = _edge_pt(outer[2], outer[3], 14.0, -8.8)
    t_p1 = _edge_pt(outer[3], outer[4], 10.2, -10.8)
    t_p2 = _edge_pt(outer[3], outer[4], 30.8, -11.2)
    tri_ccw = [t_p0, t_p1, t_p2]
    ta2 = (t_p1[0]-t_p0[0])*(t_p2[1]-t_p0[1]) - (t_p2[0]-t_p0[0])*(t_p1[1]-t_p0[1])
    if ta2 < 0:
        tri_ccw.reverse()
    p_shell.prism(tri_ccw, 17.52, 18.28, 'white_frame')
    p_glass.prism(_safe_offset(tri_ccw, 0.55), 17.55, 18.36, 'glazing')
    # Two bold white diagonal concrete structural crossbeams dividing the triangular atrium into 3 glass bays (#129!)
    m_01 = ((tri_ccw[0][0] + tri_ccw[1][0]) * 0.5, (tri_ccw[0][1] + tri_ccw[1][1]) * 0.5)
    m_12 = ((tri_ccw[1][0] + tri_ccw[2][0]) * 0.5, (tri_ccw[1][1] + tri_ccw[2][1]) * 0.5)
    m_20 = ((tri_ccw[2][0] + tri_ccw[0][0]) * 0.5, (tri_ccw[2][1] + tri_ccw[0][1]) * 0.5)
    p_trim.wall(m_01, m_12, 18.25, 18.68, 0.55, 'white_frame')
    p_trim.wall(m_12, m_20, 18.25, 18.68, 0.55, 'white_frame')
    # 3) 3 Crisp Blue Solar PV Panel Arrays + Circular Domed Skylight behind East main facade e02 (#129!)
    a2_ar, b2_ar = outer[2], outer[3]
    for u_s0, u_s1, n_s0, n_s1 in ((12.2, 15.2, -6.8, -2.0), (16.2, 18.8, -6.5, -2.2), (19.6, 22.8, -6.8, -1.8)):
        _edge_box(p_metal, a2_ar, b2_ar, u_s0, u_s1, n_s0, n_s1, 17.65, 17.92, 'solar_pv')
    # Circular octagonal skylight dome near south-east corner of triangular atrium (#129!)
    dc = _edge_pt(a2_ar, b2_ar, 10.5, -6.2)
    dome_ring = [(dc[0] + 1.85 * math.cos(2 * math.pi * i / 10), dc[1] + 1.85 * math.sin(2 * math.pi * i / 10)) for i in range(10)]
    p_glass.prism(dome_ring, 17.55, 18.25, 'clerestory')
    # 4) Sunken rooftop garden / wooden-trellis deck along NW edge e05 (v5->v0, #129!)
    a5_ar, b5_ar = outer[5], outer[0]
    _edge_box(p_shell, a5_ar, b5_ar, 2.5, 22.5, -7.2, -0.9, 17.52, 17.85, 'concrete_arch')
    _edge_box(p_trim, a5_ar, b5_ar, 3.0, 22.0, -6.8, -1.3, 17.60, 17.92, 'courtyard_green')
    for u_t0, u_t1 in ((4.5, 10.5), (12.5, 19.5)):
        _edge_box(p_trim, a5_ar, b5_ar, u_t0, u_t1, -6.2, -1.8, 18.55, 18.75, 'spandrel_taupe')

    Z_ARCH = [0.20, 4.60, 8.80, 13.00, 17.20]
    win_parts = (p_shell, p_wtrim, p_glass, p_metal)

    for ei in range(len(outer)):
        a, c = outer[ei], outer[(ei + 1) % len(outer)]
        _, _, L = _edge_frame(a, c)
        _edge_box(p_shell, a, c, 0.02, L - 0.02, 0.005, 0.05, 0.18, 0.65, 'granite_plinth')

        if ei == 2:
            # ICONIC EAST MAIN FACADE (L=32.70m, verified 1:1 on ref_08_arch_lab_e_main.png, ref_14 & ref_17!)
            # Left/South bay (u=0..9.6m): TRUE PIERCED 1F 4 tall narrow vertical slot windows + 2F-4F huge 3-story
            # gridded blue-grey glass curtain wall recessed under 4 cantilevered concrete sunshade brackets (ref_17!)
            _edge_box(p_shell, a, c, 0.0, 9.6, -0.65, 0.02, 0.20, 0.85, 'ashlar0')
            _edge_box(p_shell, a, c, 0.0, 9.6, -0.65, 0.02, 3.85, 4.60, 'ashlar0')
            u_prev = 0.0
            for wi in range(4):
                uw = 1.05 + wi * 2.10
                _edge_box(p_shell, a, c, u_prev, uw, -0.65, 0.02, 0.85, 3.85, 'ashlar0')
                _edge_box(p_glass, a, c, uw + 0.03, uw + 0.95, -0.45, -0.37, 0.85, 3.85, 'glazing')
                _edge_box(p_metal, a, c, uw, uw + 0.98, -0.42, -0.30, 2.35, 2.43, 'teal_frame')
                _edge_box(p_metal, a, c, uw, uw + 0.98, -0.42, -0.30, 0.85, 0.92, 'teal_frame')
                _edge_box(p_metal, a, c, uw, uw + 0.98, -0.42, -0.30, 3.78, 3.85, 'teal_frame')
                u_prev = uw + 0.98
            _edge_box(p_shell, a, c, u_prev, 9.6, -0.65, 0.02, 0.85, 3.85, 'ashlar0')
            # 2F-4F 3-story curtain wall (u=1.2..9.4, z=4.60..16.00) + 4 concrete roof brackets (ref_17!)
            _edge_box(p_shell, a, c, 0.0, 1.2, -0.65, 0.02, 4.60, 17.25, 'ashlar0')
            _edge_box(p_shell, a, c, 1.2, 9.6, -0.65, 0.04, 16.00, 17.25, 'ashlar0')
            _curtain_wall_strip(p_glass, p_metal, a, c, 1.2, 9.4, 4.60, 16.00, n_face=-0.38,
                                u_pitch=1.18, z_pitch=1.42, glass_mat='glazing', frame_mat='teal_frame')
            for bk in range(4):
                ub = 2.2 + bk * 2.15
                _edge_box(p_trim, a, c, ub - 0.18, ub + 0.18, -0.40, 0.04, 15.35, 16.05, 'ashlar1')

            # Center bay (u=9.6..23.6m):
            # 1F: recessed dark-green glass entrance lobby + wide stone steps + cantilevered steel-and-glass canopy (ref_14!)
            _curtain_wall_strip(p_glass, p_metal, a, c, 10.2, 23.0, 0.35, 4.45, n_face=-0.35,
                                u_pitch=1.60, z_pitch=1.45, glass_mat='glazing', frame_mat='teal_frame')
            _edge_box(p_shell, a, c, 9.6, 10.2, -0.65, 0.02, 0.20, 4.60, 'ashlar0')
            _edge_box(p_shell, a, c, 23.0, 23.6, -0.65, 0.02, 0.20, 4.60, 'ashlar0')
            _edge_steps(p_trim, a, c, 10.0, 23.2, 0.0, 1.65, 0.18, 0.56, steps=3, mat='granite_step')
            # Cantilevered dark-green steel & glass entrance canopy + tension hangers + flanking granite planter curbs (ref_14!)
            _edge_box(p_metal, a, c, 10.2, 23.0, -0.10, 2.35, 3.65, 3.82, 'teal_frame')
            _edge_box(p_glass, a, c, 10.4, 22.8, 0.05, 2.25, 3.82, 3.92, 'clerestory')
            for sk in range(7):
                us = 10.8 + sk * 1.90
                _edge_box(p_metal, a, c, us - 0.06, us + 0.06, -0.10, 2.30, 3.45, 3.68, 'teal_frame')
                # Vertical steel tension hanger rod tying canopy up to 2F white picture-frame soffit
                _edge_box(p_metal, a, c, us - 0.03, us + 0.03, 0.85, 0.92, 3.85, 4.58, 'steel')
            # Flanking low stone entrance planter curbs matching ref_08!
            _edge_box(p_shell, a, c, 2.5, 9.6, 0.02, 1.85, 0.18, 0.62, 'granite_step')
            _edge_box(p_shell, a, c, 23.6, 29.8, 0.02, 1.85, 0.18, 0.62, 'granite_step')

            # 2F–3F Center: ICONIC PROJECTING PURE-WHITE RECTANGULAR PICTURE-FRAME BOX (projecting +1.08m!, ref_08 & ref_14!)
            _edge_box(p_trim, a, c, 9.6, 23.6, -0.40, 1.08, 4.55, 5.15, 'white_frame')
            _edge_box(p_trim, a, c, 9.6, 23.6, -0.40, 1.08, 12.65, 13.35, 'white_frame')
            _edge_box(p_trim, a, c, 9.6, 10.35, -0.40, 1.08, 5.15, 12.65, 'white_frame')
            _edge_box(p_trim, a, c, 22.85, 23.6, -0.40, 1.08, 5.15, 12.65, 'white_frame')
            _edge_box(p_trim, a, c, 10.35, 22.85, -0.40, 0.92, 8.65, 9.12, 'white_frame')
            # Continuous sage-green horizontal louver balustrades on 2F & 3F inside the white frame (ref_14!)
            _edge_louvers(p_metal, a, c, 10.35, 22.85, 0.72, 0.94, 5.15, 6.28, 'sage_louver', pitch=0.14, slat_t=0.04)
            _edge_louvers(p_metal, a, c, 10.35, 22.85, 0.72, 0.94, 9.12, 10.25, 'sage_louver', pitch=0.14, slat_t=0.04)
            # TRUE PIERCED recessed 4-bay studio windows inside the white box (ref_14!)
            for fl_z0, fl_z1 in ((5.15, 8.65), (9.12, 12.65)):
                _edge_box(p_shell, a, c, 10.35, 22.85, -0.65, -0.18, fl_z0, fl_z0 + 1.05, 'tile_cream')
                _edge_box(p_shell, a, c, 10.35, 22.85, -0.65, -0.18, fl_z1 - 0.35, fl_z1, 'tile_cream')
                u_p = 10.35
                for sb in range(4):
                    us0 = 10.75 + sb * 3.00
                    us1 = us0 + 2.25
                    _edge_box(p_shell, a, c, u_p, us0, -0.65, -0.18, fl_z0 + 1.05, fl_z1 - 0.35, 'tile_cream')
                    _curtain_wall_strip(p_glass, p_metal, a, c, us0, us1, fl_z0 + 1.05, fl_z1 - 0.35,
                                        n_face=-0.38, u_pitch=1.12, z_pitch=1.10, glass_mat='glazing', frame_mat='teal_frame')
                    u_p = us1
                _edge_box(p_shell, a, c, u_p, 22.85, -0.65, -0.18, fl_z0 + 1.05, fl_z1 - 0.35, 'tile_cream')
            # 4F recessed ribbon windows directly above the white box (z=13.35..17.20m)
            _bay_ribbon_window(win_parts, a, c, 9.6, 23.6, 13.20, 17.20, n_wall=0.0,
                               wall_mat='ashlar0', sill_mat='ashlar1', frame_mat='teal_frame',
                               spandrel_h=0.95, recess=0.45, panes=6)

            # Right/North bay (u=23.6..L=32.7m): TRUE PIERCED cream stone wall with rhythmic TRIPLE vertical slot windows
            # per floor (deeply recessed 0.45m so every slot window reads razor-sharp in white clay, ref_08 right!)
            for fl in range(4):
                z0, z1 = Z_ARCH[fl], Z_ARCH[fl + 1]
                zb, zt = z0 + 0.85, z1 - 0.55
                _edge_box(p_shell, a, c, 23.6, L, -0.65, 0.02, z0 + 0.01, zb, 'ashlar0')
                _edge_box(p_shell, a, c, 23.6, L, -0.65, 0.02, zt, z1 - 0.01, 'ashlar0')
                u_p = 23.6
                for wk in range(3):
                    uw = 24.85 + wk * 2.25
                    if uw + 0.96 < L - 0.6:
                        _edge_box(p_shell, a, c, u_p, uw, -0.65, 0.02, zb, zt, 'ashlar0')
                        _edge_box(p_glass, a, c, uw + 0.03, uw + 0.93, -0.46, -0.38, zb + 0.04, zt - 0.04, 'glazing')
                        _edge_box(p_metal, a, c, uw, uw + 0.96, -0.44, -0.32, zb, zb + 0.06, 'teal_frame')
                        _edge_box(p_metal, a, c, uw, uw + 0.96, -0.44, -0.32, zt - 0.06, zt, 'teal_frame')
                        _edge_box(p_metal, a, c, uw, uw + 0.96, -0.44, -0.32, (zb + zt) * 0.5 - 0.03, (zb + zt) * 0.5 + 0.03, 'teal_frame')
                        u_p = uw + 0.96
                _edge_box(p_shell, a, c, u_p, L, -0.65, 0.02, zb, zt, 'ashlar0')
            # Blank recessed architectural info board cleanly on the stone pier right of 1F entrance (zero window overlap!)
            _edge_box(p_trim, a, c, 23.66, 24.72, 0.02, 0.09, 1.35, 2.50, 'white_frame')
        else:
            # Other 5 perimeter facades of arch_discipline_lab: warm cream stone + rhythmic studio windows
            nb = max(3, int(round(L / 4.8)))
            bw = L / nb
            for bi in range(nb):
                bu0, bu1 = bi * bw, (bi + 1) * bw
                for fl in range(4):
                    _bay_ribbon_window(win_parts, a, c, bu0, bu1, Z_ARCH[fl], Z_ARCH[fl + 1], n_wall=0.0,
                                       wall_mat='ashlar0', sill_mat='ashlar1', frame_mat='teal_frame',
                                       spandrel_h=1.05, recess=0.40, panes=3, overhang=0.14)


# ==============================================================================
# 7. comprehensive_lab_nw — 综合实验大楼 (3,415 m², 12F main slab flush on SE + SW/NE 5F podium wings!)
# Calibrated 1:1 on Batch 2 #121/#122 (H=127m, completely resolving the 2017 SE construction blind spot!)
# ==============================================================================
def build_comp_lab(b, parts_all):
    p_osm, p_core, p_shell, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick = parts_all
    outer = _ccw_blender(b['outer'])
    # Vertices: 0=(7,364), 1=(92,439) [SE long e00, L=113.36m], 2=(75,457) [NE end e01, L=24.76m],
    #           3=(-18,389) [NW road e02, L=115.21m], 0=(7,364) [SW end e03, L=35.36m]
    # Canonical quad q: edge 0->1 = SE long campus plaza side (SW s=0 -> NE s=1), t=0..1 from SE toward NW road!
    q = [outer[0], outer[1], outer[2], outer[3]]

    # Exact OSM footprint plinth (< 1mm)
    _poly_prism_general(p_osm, outer, -0.05, 0.20, 'plinth')

    # Real-world massing verified on Batch 2 #122:
    #   - SW 5F Podium Wing: s in [0.00, 0.14], t in [0.00, 1.00], H = 20.6m (tan roof + 3 rows of blue solar PV!)
    #   - 12F Main Research Slab: s in [0.135, 0.875], t in [0.00, 1.00], H = 44.6m (FLUSH straight down to 1F SE plaza!)
    #   - NE 5F Podium Wing: s in [0.87, 1.00], t in [0.00, 1.00], H = 20.6m (clean white/cream stone cube wing!)
    s_sw, s_ne = 0.135, 0.875
    q_sw = [_quad_pt(q, 0.0, 0.0), _quad_pt(q, s_sw, 0.0), _quad_pt(q, s_sw, 1.0), _quad_pt(q, 0.0, 1.0)]
    q_ne = [_quad_pt(q, s_ne, 0.0), _quad_pt(q, 1.0, 0.0), _quad_pt(q, 1.0, 1.0), _quad_pt(q, s_ne, 1.0)]
    q_up = [_quad_pt(q, s_sw, 0.0), _quad_pt(q, s_ne, 0.0), _quad_pt(q, s_ne, 1.0), _quad_pt(q, s_sw, 1.0)]

    Z_POD = [0.20, 4.50, 8.35, 12.15, 15.95, 19.75]
    Z_12F = [0.20, 4.60, 8.20, 11.75, 15.30, 18.85, 22.40, 25.95, 29.50, 33.05, 36.60, 40.15, 43.70]
    win_parts = (p_shell, p_wtrim, p_glass, p_metal)

    # --- A. SW 5F Podium Wing (s in [0, 0.135], #122 bottom-left!) ---
    p_core.prism(_safe_offset(q_sw, 0.65), 0.20, 19.65, 'core')
    p_roof.prism(_safe_offset(q_sw, 0.35), 19.65, 19.98, 'roof_tile_tan')
    _parapet_ring(p_shell, q_sw, 0.42, 19.65, 20.65, 'tile_cream')
    _parapet_ring(p_trim, q_sw, 0.48, 20.62, 20.78, 'white_frame', outer_shift=0.04)
    # 3 crisp rows of angled blue solar PV panels + long SW parapet exhaust duct (#122 bottom-left!)
    for pi_c in range(3):
        sp0 = 0.045 + pi_c * 0.028
        _quad_prism(p_metal, q, sp0, sp0 + 0.020, 0.18, 0.62, 20.02, 20.42, 'solar_pv')
    _quad_prism(p_metal, q, 0.015, 0.032, 0.12, 0.88, 20.00, 20.95, 'concrete_dark')
    # SW podium exposed facades (SE qi=0, NW qi=2, SW qi=3)
    for qi in (0, 2, 3):
        qa, qb = q_sw[qi], q_sw[(qi + 1) % 4]
        _, _, fL = _edge_frame(qa, qb)
        nb = max(2, int(round(fL / 5.5)))
        bw = fL / nb
        for bi in range(nb):
            bu0, bu1 = bi * bw, (bi + 1) * bw
            for fl in range(5):
                _bay_ribbon_window(win_parts, qa, qb, bu0, bu1, Z_POD[fl], Z_POD[fl + 1], n_wall=0.0,
                                   wall_mat='tile_cream', sill_mat='ashlar0', frame_mat='teal_frame',
                                   spandrel_h=1.10, recess=0.44, panes=3, overhang=0.16)

    # --- B. NE 5F Podium Wing (s in [0.875, 1.0], #122 far-right white stone cube!) ---
    p_core.prism(_safe_offset(q_ne, 0.65), 0.20, 19.65, 'core')
    p_roof.prism(_safe_offset(q_ne, 0.35), 19.65, 19.98, 'roof_tile_tan')
    _parapet_ring(p_shell, q_ne, 0.42, 19.65, 20.65, 'tile_cream')
    _parapet_ring(p_trim, q_ne, 0.48, 20.62, 20.78, 'white_frame', outer_shift=0.04)
    # Clean light-cream stone cube facades with tall vertical recessed glass/louver slot on NE end (#122 right!)
    for qi in (0, 1, 2):
        qa, qb = q_ne[qi], q_ne[(qi + 1) % 4]
        _, _, fL = _edge_frame(qa, qb)
        if qi == 1:
            _edge_box(p_shell, qa, qb, 0.0, fL * 0.38, -0.68, 0.04, 0.20, 19.75, 'tile_cream')
            _edge_box(p_shell, qa, qb, fL * 0.62, fL, -0.68, 0.04, 0.20, 19.75, 'tile_cream')
            _curtain_wall_strip(p_glass, p_metal, qa, qb, fL * 0.38, fL * 0.62, 1.20, 18.80, n_face=-0.38,
                                u_pitch=1.80, z_pitch=2.10, glass_mat='glazing', frame_mat='teal_frame')
        else:
            _edge_box(p_shell, qa, qb, 0.0, fL, -0.68, 0.04, 0.20, 19.75, 'tile_cream')
            _curtain_wall_strip(p_glass, p_metal, qa, qb, fL * 0.22, fL * 0.78, 0.35, 3.90, n_face=-0.38,
                                u_pitch=2.20, z_pitch=1.75, glass_mat='glazing', frame_mat='teal_frame')

    # --- C. 12F Main Research Slab (s in [0.135, 0.875], t in [0.0, 1.0], H=44.6m, #122!) ---
    # Continuous core 1F..10F (0.20..36.60m), split into 3 segments on 11F..12F (36.60..43.45m) around the
    # TWO symmetric 3-bay recessed open sky-court lightwells (verified 1:1 on #122 roof & ref_16 NW!)
    p_core.prism(_safe_offset(q_up, 0.68), 0.20, 36.60, 'core')
    s_sc1_0, s_sc1_1 = 0.25, 0.39
    s_sc2_0, s_sc2_1 = 0.63, 0.77
    # Full SE strip of 11F-12F core (t in [0.03, 0.44]) runs uninterrupted behind the SE crown fascia (#122!),
    # while the NW strip (t in [0.46, 0.96]) opens into the TWO 3-bay sky-court lightwells!
    _quad_prism(p_core, q, s_sw + 0.008, s_ne - 0.008, 0.03, 0.44, 36.60, 43.45, 'core')
    _quad_prism(p_roof, q, s_sw + 0.004, s_ne - 0.004, 0.015, 0.45, 43.45, 43.82, 'roof_tile_tan')
    for s0_seg, s1_seg in ((s_sw + 0.008, s_sc1_0 - 0.004), (s_sc1_1 + 0.004, s_sc2_0 - 0.004), (s_sc2_1 + 0.004, s_ne - 0.008)):
        _quad_prism(p_core, q, s0_seg, s1_seg, 0.44, 0.965, 36.60, 43.45, 'core')
        _quad_prism(p_roof, q, s0_seg - 0.003, s1_seg + 0.003, 0.44, 0.98, 43.45, 43.82, 'roof_tile_tan')

    # TWO SYMMETRIC 3-BAY RECESSED OPEN SKY-COURT LIGHTWELLS ON 12F ROOF (#122 top!)
    # Each has white perimeter walls + 2 thick white concrete structural cross-beams creating 3 crisp open squares!
    for sc0, sc1 in ((s_sc1_0, s_sc1_1), (s_sc2_0, s_sc2_1)):
        _quad_prism(p_roof, q, sc0, sc1, 0.45, 0.97, 36.55, 36.90, 'concrete_slab')
        _quad_prism(p_shell, q, sc0 - 0.006, sc0 + 0.004, 0.45, 0.97, 36.75, 44.55, 'white_frame')
        _quad_prism(p_shell, q, sc1 - 0.004, sc1 + 0.006, 0.45, 0.97, 36.75, 44.55, 'white_frame')
        _quad_prism(p_shell, q, sc0, sc1, 0.44, 0.49, 43.45, 44.55, 'white_frame')
        _quad_prism(p_shell, q, sc0, sc1, 0.93, 0.985, 43.45, 44.55, 'white_frame')
        # Two thick concrete cross-beams dividing each lightwell into 3 exact squares (#122!)
        for k_sq in (1, 2):
            sk = sc0 + (sc1 - sc0) * k_sq / 3
            _quad_prism(p_trim, q, sk - 0.007, sk + 0.007, 0.46, 0.96, 43.85, 44.58, 'white_frame')

    _parapet_ring(p_shell, q_up, 0.48, 43.45, 44.75, 'tile_cream')
    _parapet_ring(p_trim, q_up, 0.54, 44.70, 44.92, 'white_frame', outer_shift=0.04)

    # 12F Rooftop Central White Penthouse + NE Mechanical Block + Dense Silver/White HVAC Ductwork (#122 top!)
    _quad_prism(p_shell, q, 0.51, 0.62, 0.52, 0.92, 43.75, 46.85, 'white_frame')
    _quad_prism(p_trim, q, 0.506, 0.624, 0.515, 0.925, 46.80, 47.02, 'white_frame')
    _quad_prism(p_shell, q, 0.78, 0.85, 0.52, 0.86, 43.75, 46.30, 'white_frame')
    # Dense rooftop HVAC chiller units & meandering silver exhaust ducts along SE half of 12F roof (#122!)
    _quad_prism(p_metal, q, 0.16, 0.50, 0.12, 0.36, 43.82, 45.25, 'silver')
    _quad_prism(p_metal, q, 0.54, 0.82, 0.14, 0.32, 43.82, 44.85, 'silver')
    for s_ch in (0.19, 0.26, 0.34, 0.42, 0.48, 0.62, 0.72):
        _quad_prism(p_trim, q, s_ch - 0.018, s_ch + 0.018, 0.10, 0.38, 43.85, 45.65, 'white_frame')

    # --- D. 12F Main Slab Facades (SE qi=0 calibrated 1:1 on #122; NW qi=2 calibrated on ref_16!) ---
    for qi in range(4):
        qa, qb = q_up[qi], q_up[(qi + 1) % 4]
        _, _, uL = _edge_frame(qa, qb)
        if qi == 0:
            # ICONIC SE CAMPUS PLAZA FACADE (1F..12F, verified pixel-for-pixel on Batch 2 #122!):
            # Bold uninterrupted 12F crown cornice fascia across the entire SE top (z=40.3..44.75m!)
            _edge_box(p_shell, qa, qb, 0.0, uL, -0.72, 0.22, 40.30, 44.75, 'tile_cream')
            _edge_box(p_trim, qa, qb, 0.0, uL, -0.10, 0.28, 44.65, 44.90, 'white_frame')
            # Structural bay grid: 14 bays across uL (~84m)
            #   bi=0..1 (left bays): 1F-11F ribbed windows
            #   bi=2..3 (LEFT MONUMENTAL 4-STORY PORTAL, z=0.20..16.2m, proud stone frame + 1F canopy + 2F-4F dark louver grille!)
            #   bi=4..10 (central 7 wide rhythmic bays): 1F-11F recessed ribbon windows + bold white horizontal sunshade bands
            #   bi=11..12 (RIGHT MONUMENTAL 4-STORY PORTAL + tall solid framing pier with stacked narrow louvered windows up to 11F!)
            #   bi=13 (rightmost solid cream-stone end pier up to 12F!)
            nb = 14
            bw = uL / nb
            for bi in range(nb):
                bu0, bu1 = bi * bw, (bi + 1) * bw
                if bi == 13:
                    # Bold solid cream-stone vertical framing pier at far NE right (#122!)
                    _edge_box(p_shell, qa, qb, bu0, bu1, -0.72, 0.24, 0.20, 40.30, 'tile_cream')
                    continue
                # Vertical stone structural piers (skip central dividing piers inside the 2 monumental 4F entrance portals!)
                z_pier_l = 16.40 if bi in (3, 12) else 0.21
                z_pier_r = 16.40 if bi in (2, 11) else 0.21
                _edge_box(p_shell, qa, qb, bu0 + 0.01, bu0 + 0.50, -0.74, 0.22, z_pier_l, 40.30, 'tile_cream')
                _edge_box(p_shell, qa, qb, bu1 - 0.50, bu1 - 0.01, -0.74, 0.22, z_pier_r, 40.30, 'tile_cream')
                for fl in range(11):
                    z0, z1 = Z_12F[fl], Z_12F[fl + 1]
                    if bi in (2, 3, 11, 12) and fl < 4:
                        # Handled as monumental 4-story framed entrance portals below!
                        continue
                    if bi == 12 and fl >= 4:
                        # Stacked narrow recessed louvered windows inside the tall right stone pier (#122 right!)
                        _edge_box(p_shell, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.70, 0.16, z0, z0 + 1.15, 'tile_cream')
                        _edge_box(p_glass, qa, qb, bu0 + 0.85, bu1 - 0.85, -0.52, -0.44, z0 + 1.15, z1 - 0.45, 'glazing')
                        _edge_louvers(p_metal, qa, qb, bu0 + 0.85, bu1 - 0.85, -0.30, 0.05, z0 + 1.20, z1 - 0.50, 'louver_dark', pitch=0.28, slat_t=0.06)
                        _edge_box(p_shell, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.70, 0.16, z1 - 0.45, z1, 'tile_cream')
                        continue
                    # Standard rhythmic SE bay: recessed blue ribbon window + bold white horizontal floor sunshade + AC louver
                    _edge_box(p_shell, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.70, -0.18, z0, z0 + 1.05, 'ashlar0')
                    _edge_box(p_glass, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.58, -0.50, z0 + 1.05, z1 - 0.34, 'glazing')
                    _edge_box(p_metal, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.54, -0.44, z1 - 0.38, z1 - 0.30, 'teal_frame')
                    # Continuous bold horizontal white concrete floor/sunshade band (+0.28m proud, #122!)
                    _edge_box(p_trim, qa, qb, bu0 + 0.45, bu1 - 0.45, -0.24, 0.28, z1 - 0.32, z1 + 0.02, 'white_frame')
                    if fl >= 1:
                        _edge_louvers(p_metal, qa, qb, bu0 + 0.70, bu0 + 2.30, -0.32, -0.04, z0 + 0.22, z0 + 0.96, 'louver_dark', pitch=0.14, slat_t=0.03)
            # Build BOTH Monumental 4-Story Framed Entrance Portals on SE facade (left bi=2..3, right bi=11..12, #122!)
            for p_b0, p_b1 in ((2, 4), (11, 13)):
                pu0, pu1 = p_b0 * bw, p_b1 * bw
                # Proud stone portal surround frame (+0.52m proud!)
                _edge_box(p_shell, qa, qb, pu0, pu0 + 1.65, -0.68, 0.52, 0.20, 16.40, 'tile_cream')
                _edge_box(p_shell, qa, qb, pu1 - 1.65, pu1, -0.68, 0.52, 0.20, 16.40, 'tile_cream')
                _edge_box(p_shell, qa, qb, pu0, pu1, -0.68, 0.52, 14.80, 16.40, 'tile_cream')
                # Deep recessed 1F glazed main entrance + wide cantilevered white entrance canopy (#122!)
                _curtain_wall_strip(p_glass, p_metal, qa, qb, pu0 + 1.65, pu1 - 1.65, 0.25, 4.35, n_face=-1.45,
                                    u_pitch=1.85, z_pitch=2.05, glass_mat='glazing', frame_mat='teal_frame')
                _edge_box(p_trim, qa, qb, pu0 + 1.40, pu1 - 1.40, -0.80, 2.15, 4.25, 4.72, 'white_frame')
                # Iconic 2F-4F dense horizontal ventilation louver grille filling the entire uninterrupted portal opening (#122!)
                _edge_box(p_core, qa, qb, pu0 + 1.65, pu1 - 1.65, -0.68, -0.40, 4.72, 14.80, 'core')
                _edge_louvers(p_metal, qa, qb, pu0 + 1.70, pu1 - 1.70, -0.35, 0.22, 4.85, 14.65, 'zinc', pitch=0.42, slat_t=0.14)
        elif qi == 2:
            # NW Road Facade (verified on ref_12 & ref_16): 1F granite plinth + 2F-12F rhythmic piers +
            # projecting horizontal brise-soleil fins + 2 open 11F-12F sky-court openings!
            nb = 14
            bw = uL / nb
            for bi in range(nb):
                bu0, bu1 = bi * bw, (bi + 1) * bw
                is_sc = (bi in (2, 3, 9, 10))
                top_l = 36.60 if bi in (3, 10) else 43.75
                top_r = 36.60 if bi in (2, 9) else 43.75
                _edge_box(p_shell, qa, qb, bu0 + 0.01, bu0 + 0.50, -0.74, 0.24, 0.21, top_l, 'tile_cream')
                _edge_box(p_shell, qa, qb, bu1 - 0.50, bu1 - 0.01, -0.74, 0.24, 0.21, top_r, 'tile_cream')
                for fl in range(12):
                    z0, z1 = Z_12F[fl], Z_12F[fl + 1]
                    if is_sc and fl >= 10:
                        if fl == 11:
                            _edge_box(p_trim, qa, qb, bu0, bu1, -0.74, 0.26, z1 - 0.55, z1 + 0.15, 'white_frame')
                        continue
                    sill_m = 'granite_plinth' if fl == 0 else 'ashlar0'
                    _edge_box(p_shell, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.70, -0.18, z0, z0 + 1.05, sill_m)
                    _edge_box(p_glass, qa, qb, bu0 + 0.50, bu1 - 0.50, -0.58, -0.50, z0 + 1.05, z1 - 0.32, 'glazing')
                    _edge_box(p_trim, qa, qb, bu0 + 0.46, bu1 - 0.46, -0.24, 0.26, z1 - 0.30, z1, 'white_frame')
                    if fl >= 5 and bi not in (0, nb - 1):
                        _edge_box(p_wtrim, qa, qb, bu0 + 0.46, bu1 - 0.46, -0.18, 0.22, z0 + 1.65, z0 + 1.84, 'white_frame')
                        _edge_box(p_wtrim, qa, qb, bu0 + 0.46, bu1 - 0.46, -0.18, 0.22, z0 + 2.38, z0 + 2.57, 'white_frame')
        else:
            # Gable end walls of 12F main slab (above the 5F SW & NE podium roofs: z=19.75..43.75m, #122!)
            _edge_box(p_shell, qa, qb, 0.0, uL, -0.72, 0.04, 19.75, 43.75, 'tile_cream')
            for fl in range(5, 11):
                z0, z1 = Z_12F[fl], Z_12F[fl + 1]
                for wk in (0.28, 0.50, 0.72):
                    uc = uL * wk
                    _edge_box(p_glass, qa, qb, uc - 1.15, uc + 1.15, -0.26, -0.18, z0 + 1.00, z1 - 0.55, 'glazing')
                    _edge_box(p_trim, qa, qb, uc - 1.25, uc + 1.25, -0.10, 0.12, z1 - 0.55, z1 - 0.40, 'white_frame')


# ==============================================================================
# MASTER ENTRY POINT
# ==============================================================================
def build(palette):
    """Build all 7 academic_lab buildings into one clean V4 Blender collection."""
    m = Model('HQU_AcademicLabs_V4', (0.0, 0.0, 0.0), 0.0, palette)

    p_osm    = m.part('AL4_OSM_Footprints')
    p_core   = m.part('AL4_Shadow_Cores')
    p_sh_me  = m.part('AL4_ME_Stone_Shell')
    p_sh_me2 = m.part('AL4_ME_Accent_Shell')
    p_spand  = m.part('AL4_Spandrel_Panels')
    p_sh_fh  = m.part('AL4_FH_LCY_Stone_Shell')
    p_sh_cf  = m.part('AL4_Civil_Fire_Concrete')
    p_sh_ac  = m.part('AL4_Arch_Comp_Stone_Shell')
    p_trim   = m.part('AL4_Canopies_Frames')
    p_wtrim  = m.part('AL4_Window_Trims')
    p_glass  = m.part('AL4_Glazing_CurtainWalls')
    p_metal  = m.part('AL4_Metals_Louvers_Rails')
    p_roof   = m.part('AL4_Roofs_Skylights')
    p_brick  = m.part('AL4_Terracotta_Brick')

    shell_for = {
        'rel_6140107':          p_sh_me,
        'way_410479775':        p_sh_fh,
        'way_410484806':        p_sh_fh,
        'civil_lab_jinlun':     p_sh_cf,
        'fire_resist_lab':      p_sh_cf,
        'comprehensive_lab_nw': p_sh_ac,
        'arch_discipline_lab':  p_sh_ac,
    }

    builders = {
        'rel_6140107':          build_me_lab,
        'way_410479775':        build_fanhua_lab,
        'way_410484806':        build_lichaoyao_lab,
        'civil_lab_jinlun':     build_civil_lab,
        'fire_resist_lab':      build_fire_lab,
        'comprehensive_lab_nw': build_comp_lab,
        'arch_discipline_lab':  build_arch_lab,
    }

    blds = load_al_buildings()
    for b in blds:
        bid = b['id']
        if bid == 'rel_6140107':
            parts_b = (p_osm, p_core, p_sh_me, p_sh_me2, p_spand, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick)
        else:
            parts_b = (p_osm, p_core, shell_for[bid], p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick)
        builders[bid](b, parts_b)

    all_parts = (p_osm, p_core, p_sh_me, p_sh_me2, p_spand, p_sh_fh, p_sh_cf, p_sh_ac, p_trim, p_wtrim, p_glass, p_metal, p_roof, p_brick)

    # Finalize watertight solids with clean architectural edge bevels where safe & crisp
    survey_notes = {
        'AL4_OSM_Footprints':        'Exact campus.json OSM polygons (7 buildings + 1 courtyard hole, <1mm)',
        'AL4_Shadow_Cores':          'Recessed interior shadow volumes; floor heights calibrated from 8K SV & 5K drone',
        'AL4_ME_Stone_Shell':        '8K Baidu SV (2017) + 5K drone calibrated ME Lab 5F stone courtyard facades',
        'AL4_ME_Accent_Shell':       '8K Baidu SV (2017) + 5K drone calibrated ME Lab alternating ashlar stone bays',
        'AL4_Spandrel_Panels':       '8K Baidu SV calibrated recessed warm taupe ribbed spandrel panels',
        'AL4_FH_LCY_Stone_Shell':    '8K Baidu SV (2017/2021) + 5K drone calibrated Fanhua (9F+5F) & Lichaoyao shells',
        'AL4_Civil_Fire_Concrete':   '8K Baidu SV (2017) + 5K drone calibrated Civil Lab concrete & Fire Lab white cladding',
        'AL4_Arch_Comp_Stone_Shell': '8K Baidu SV (2017/2021) + Esri z19 calibrated Arch Lab (4F) & Comp Lab (5F+12F) shells',
        'AL4_Canopies_Frames':       '8K Baidu SV calibrated Arch Lab picture box, colonnade, canopies, steps & sky-pergolas',
        'AL4_Window_Trims':          '8K Baidu SV calibrated L-frame window mullions & sill drip caps',
        'AL4_Glazing_CurtainWalls':  '8K Baidu SV calibrated glazing & curtain walls; interior depths estimated',
        'AL4_Metals_Louvers_Rails':  '8K Baidu SV calibrated mullions, AC louvers, fire lab vents & guardrails',
        'AL4_Roofs_Skylights':       'Esri z19 + Amap z18 + 5K drone calibrated roofs (arched civil hall, rust fire hall)',
        'AL4_Terracotta_Brick':      '8K Baidu SV calibrated terracotta brick portals (ME Lab, Fanhua, Lichaoyao podium)',
    }

    bevel_cfg = {
        'AL4_OSM_Footprints':        0.0,
        'AL4_Shadow_Cores':          0.0,
        'AL4_ME_Stone_Shell':        0.015,
        'AL4_ME_Accent_Shell':       0.015,
        'AL4_Spandrel_Panels':       0.012,
        'AL4_FH_LCY_Stone_Shell':    0.015,
        'AL4_Civil_Fire_Concrete':   0.015,
        'AL4_Arch_Comp_Stone_Shell': 0.015,
        'AL4_Canopies_Frames':       0.014,
        'AL4_Window_Trims':          0.0,
        'AL4_Glazing_CurtainWalls':  0.0,
        'AL4_Metals_Louvers_Rails':  0.0,
        'AL4_Roofs_Skylights':       0.015,
        'AL4_Terracotta_Brick':      0.014,
    }

    for pt in all_parts:
        ob = pt.finish(bevel=bevel_cfg[pt.name], merge=False)
        if ob:
            ob['survey_status'] = survey_notes[pt.name]

    return m.col
