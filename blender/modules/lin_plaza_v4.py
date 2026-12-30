"""Huaqiao University Xiamen Campus — Lin Plaza Academic Exchange Center Cluster
(林广场学术交流中心 way_412580215 + 林广场南池水榭 way_412580216 + 林广场曲桥廊架 way_412580217)
V4 1:1 parametric watertight architectural solids.

World / Blender origin: ORIGIN = (-210.38, 164.52, 0.0), YAW = 0.0 rad (exact Blender XY alignment
with campus.json OSM coordinates bx = world_x, by = -world_z, bz = height).

Reconstructed from Esri World Imagery z19 (0.2715 m/px), AMap z18, OSM way_412580215/216/217,
and 15 full 8K (8192x4096) Baidu Street View panoramas encircling 360 degrees (2017-04-05):
  1. North Circular Banquet Rotunda (R=13.75m drum, R=14.55m cantilevered eave, Z~12.6m):
     - Recessed 1F circular glass hall + 12 white cylindrical columns + curved granite hedge planter
     - Cantilevered 2F sky-blue mosaic tile drum + white horizontal sills + double white vertical pilasters
       + exterior sill uplights + recessed clerestory ribbon + sweeping white eave ring
  2. Central NE Main Lobby & Diagonal-Tie-Rod Entrance Canopy (Z~11.15m):
     - Tall silver-grid glass curtain wall + roof plant and court railings
     - Deep cantilevered metallic canopy with 5 soffit ribs, 2 diagonal steel tie-rods, dark LED fascia,
       six glass lights, 4-step granite entrance terrace & flanking granite planters
  3. NW 2-Story Restaurant / Banquet Wing (Z=9.55m eave / 11.1m roof):
     - Polished black granite ground-level reflecting water trench wrapping the NW perimeter
     - Recessed 1F glass curtain wall & round columns + 3 cantilevered 2F white-framed spider-glass bay boxes
     - SW solid white prow with vertical slot + 4x4 grid of 16 recessed square openings
     - Recessed side-entrance link with cantilevered glass/steel canopy & wheelchair ramp rail
  4. Tall 7-Story Curved/Angled Hotel & Guestroom Wing (Z=25.8m parapet / 27.1m roof + 29.2m Elevator Tower):
     - Iconic 8-story twin-bay curved spider-glass panoramic elevator tower on NE bend + white stair shaft
     - NE wing east of tower: 1F sky-blue/white horizontal bands + 2-7F horizontal white slabs, recessed windows
       & terracotta-red horizontal wood-slat louver columns + East sculptural curved white/blue gable fin
     - SE/Central South sweeping 14-bay curved balcony facade: 1F white podium with 3x3 square openings &
       open colonnade; 2-7F sky-blue vertical fin piers, projecting white balcony slabs, split solid/glass
       balustrades & central protruding 2-bay glass stair atrium
     - SW angled wing: 2-7F 5-bay terracotta-red horizontal louver columns & recessed windows + curved white
       SW blank gable end with vertical louvered stairwell column
     - Dark charcoal sloped/stepped roof with 3 sections of rhythmic white rooftop pergola louver strips
  5. South Pond Elevated Stilt Pavilion (way_412580216, Z=7.95m):
     - Exact Catmull-Rom smooth twin-lobe peanut loop passing through all 22 OSM vertices over a curved
       cobblestone-edged dark reflecting lotus pond
     - Open-air ground waterfront platform with low white stone benches, 10 thick white cylindrical stilt
       columns & dark slatted soffit; floating 2F white-fascia 360-deg greenish-grey curved glass pavilion
  6. Elevated Zigzag Skybridge (way_412580217, Z=4.55m deck / 5.55m rail):
     - Exact 16-vertex OSM zigzag open-air concrete elevated walkway connecting Pavilion 2F to Hotel 2F
     - Stilt column pairs in the pond, thick white fascia beams, dark underside soffit & 3-bar stainless rails
  7. East Plaza Maroon Granite Monument Stele & 2 Sloped Commemorative Plaques:
     - 8K-orthorectified true calligraphy 3D solid 「林廣場學術交流中心」 + English subtitle
       'LIN GUANGCHANG ACADEMIC COMMUNICATION CENTER' on polished maroon granite stele
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, V, offset_loop

# World/Blender anchor = way_412580215 centroid in campus.json: world (-210.38, -164.52) -> Blender (-210.38, +164.52, 0.0)
ORIGIN = (-210.38, 164.52, 0.0)
YAW = 0.0

OX, OY = ORIGIN[0], ORIGIN[1]


def loc(bx, by):
    """Convert absolute Blender XY (bx = world_x, by = -world_z) to model-local XY."""
    return (bx - OX, by - OY)


# Exact OSM vertices of way_412580215 (Main Complex) in local XY (CCW exterior order check: let's keep exact coords)
OSM_215_B = [
    (-247.46, 129.88), (-240.46, 136.62), (-245.65, 141.92), (-254.61, 133.29),
    (-260.65, 139.47), (-222.66, 176.10), (-223.19, 178.65), (-222.84, 183.10),
    (-221.51, 187.65), (-218.38, 191.64), (-213.35, 194.42), (-207.42, 195.30),
    (-202.94, 193.64), (-198.70, 190.32), (-195.91, 185.43), (-195.68, 178.32),
    (-197.69, 173.77), (-201.07, 170.44), (-192.09, 161.44), (-181.26, 172.10),
    (-175.40, 166.23), (-179.58, 162.12), (-167.73, 164.34), (-157.00, 152.68),
    (-201.69, 143.59), (-205.53, 142.81), (-220.84, 139.69), (-239.48, 121.72),
]

# Exact OSM vertices of way_412580216 (South Pond Pavilion) in Blender XY
OSM_216_B = [
    (-223.59, 109.98), (-225.29, 113.07), (-225.70, 117.18), (-224.27, 120.75),
    (-221.90, 122.98), (-218.77, 124.26), (-214.36, 124.19), (-210.56, 124.39),
    (-207.44, 125.88), (-205.13, 128.24), (-202.08, 129.31), (-198.96, 128.44),
    (-197.12, 126.28), (-197.40, 123.12), (-199.50, 120.82), (-203.03, 120.21),
    (-206.02, 118.66), (-207.98, 116.03), (-209.61, 111.32), (-211.85, 108.28),
    (-215.79, 106.67), (-220.40, 107.28),
]

# Exact OSM vertices of way_412580217 (Zigzag Elevated Bridge) in Blender XY
OSM_217_B = [
    (-210.56, 124.39), (-212.78, 126.76), (-210.03, 129.31), (-212.05, 131.47),
    (-207.19, 135.98), (-209.39, 138.32), (-205.08, 142.32), (-205.53, 142.81),
    (-201.69, 143.59), (-200.44, 142.25), (-204.86, 138.21), (-202.22, 135.38),
    (-207.23, 130.79), (-205.74, 129.18), (-208.30, 126.82), (-207.44, 125.88),
]

# Rotunda center (fitted to OSM_215_B[5..16])
ROT_C_B = (-209.30, 181.18)
ROT_C = loc(*ROT_C_B)
ROT_R_DRUM = 13.72
ROT_R_EAVE = 14.55

# Vertical architectural datum (metres)
PLAZA_Z = 0.00
DECK_Z = 0.45
ROT_FL1_Z = 3.85
ROT_FL2_TOP = 9.92
ROT_ROOF_Z = 12.60

NW_FL1_Z = 4.05
NW_FL2_TOP = 8.85
NW_ROOF_Z = 9.55

# 7-story Hotel Wing floors (exact count verified in ref_04, ref_10, ref_14, ref_15)
HOTEL_FL = [0.00, 4.35, 7.75, 11.15, 14.55, 17.95, 21.35, 24.85]
HOTEL_PARAPET_Z = 25.85
HOTEL_ROOF_PEAK_Z = 27.15
ELEV_TOP_Z = 29.20

# South Pond Pavilion & Zigzag Bridge datum (verified in ref_10, ref_11, ref_12, ref_13)
POND_WATER_Z = -0.18
PAV_BASE_Z = 0.50
PAV_SOFFIT_Z = 3.75
PAV_SILL_Z = 4.65
PAV_HEAD_Z = 7.05
PAV_TOP_Z = 7.95

BRIDGE_SOFFIT_Z = 3.75
BRIDGE_DECK_Z = 4.45
BRIDGE_RAIL_Z = 5.55

# Stele anchor in Blender XY (clearly in front of V21..V22 NE striped blue ground wall, 100% clear of elevator tower fin)
STELE_C_B = (-169.80, 168.40)
STELE_C = loc(*STELE_C_B)
STELE_ANG = math.radians(10.6)

SURVEY_OSM = 'OSM way_412580215/216/217 + Esri z19 (0.27m/px) + AMap z18 plan; elevations from 15 8K Baidu SV'
SURVEY_SV = 'Baidu 8K SV (2017-04-05) 360-deg perimeter rectification; no CAD construction drawings'
SURVEY_ROOF = 'DJI B2 #85/161-163/171/183 + Esri z19; roof heights and hidden junctions estimated'
SURVEY_SIGN = 'Baidu 8K SV (sid=09001900011704051050259528F) perspective-unwarped true calligraphy vector solid'
SURVEY_SITE = 'Plaza paving, reflecting ponds & curbs surrounding Lin Plaza cluster; trees omitted per V4 spec'


def _tag(ob, status=SURVEY_SV):
    if ob is not None:
        ob['survey_status'] = status
    return ob


def _signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _ensure_ccw(pts):
    return list(pts) if _signed_area(pts) > 0 else list(reversed(pts))


def _offset_in(ccw_pts, dist):
    """Offset a CCW polygon strictly INWARD by positive dist (offset_loop shifts LEFT = INWARD on CCW)."""
    return offset_loop(ccw_pts, abs(dist))


def _offset_out(ccw_pts, dist):
    """Offset a CCW polygon strictly OUTWARD by positive dist."""
    return offset_loop(ccw_pts, -abs(dist))


def _catmull_rom_closed(pts, subdiv=4):
    """Smooth closed Catmull-Rom spline passing exactly through every control vertex."""
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for k in range(subdiv):
            t = k / subdiv
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2*p1[0]) + (-p0[0] + p2[0])*t + (2*p0[0] - 5*p1[0] + 4*p2[0] - p3[0])*t2 + (-p0[0] + 3*p1[0] - 3*p2[0] + p3[0])*t3)
            y = 0.5 * ((2*p1[1]) + (-p0[1] + p2[1])*t + (2*p0[1] - 5*p1[1] + 4*p2[1] - p3[1])*t2 + (-p0[1] + 3*p1[1] - 3*p2[1] + p3[1])*t3)
            out.append((x, y))
    return out


def _ring_solid(part, outer_xy, inner_xy, z0, z1, mat):
    """Watertight hollow annular extrusion between outer_xy (CCW) and inner_xy (CCW), same vertex count."""
    n = len(outer_xy)
    assert len(inner_xy) == n
    verts = []
    for x, y in outer_xy:
        verts.append((x, y, z0))
    for x, y in outer_xy:
        verts.append((x, y, z1))
    for x, y in inner_xy:
        verts.append((x, y, z0))
    for x, y in inner_xy:
        verts.append((x, y, z1))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        # Outer wall
        faces.append((i, j, n + j, n + i))
        # Inner wall (reversed)
        faces.append((2*n + j, 2*n + i, 3*n + i, 3*n + j))
        # Top cap
        faces.append((n + i, n + j, 3*n + j, 3*n + i))
        # Bottom cap
        faces.append((j, i, 2*n + i, 2*n + j))
    part.solid(verts, faces, mat)


def _arc_band(part, cx, cy, r_in, r_out, a0_deg, a1_deg, z0, z1, segs, mat):
    """Watertight concentric circular arc sector between r_in..r_out, a0..a1 deg, z0..z1."""
    angs = [math.radians(a0_deg + (a1_deg - a0_deg) * i / segs) for i in range(segs + 1)]
    outer = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a)) for a in angs]
    inner = [(cx + r_in * math.cos(a), cy + r_in * math.sin(a)) for a in reversed(angs)]
    part.prism(outer + inner, z0, z1, mat)


def _cyl(part, cx, cy, r, z0, z1, segs, mat):
    ring = [(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    part.prism(ring, z0, z1, mat)


def _seg_frame(p0, p1):
    """Return length L, angle ang, tangent (tx,ty), right-hand outward normal (nx,ny) for segment p0->p1."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    # Left-hand normal (-ty, tx), right-hand normal (ty, -tx)
    return L, math.atan2(dy, dx), (tx, ty), (ty, -tx)


def _add_wall_box(part, p0, p1, offset_n, thick, z0, z1, mat, t0=0.0, t1=1.0, normal_sign=1.0):
    """Place a box aligned along segment p0->p1 between fractional t0..t1, centered at offset_n along normal."""
    L, ang, (tx, ty), (rnx, rny) = _seg_frame(p0, p1)
    nx, ny = rnx * normal_sign, rny * normal_sign
    seg_l = L * (t1 - t0)
    if seg_l < 0.01:
        return
    tm = 0.5 * (t0 + t1)
    cx = p0[0] + tx * (L * tm) + nx * offset_n
    cy = p0[1] + ty * (L * tm) + ny * offset_n
    part.box((cx, cy, 0.5 * (z0 + z1)), (seg_l, thick, z1 - z0), mat, a=ang)


def _add_curtain_wall(part, p0, p1, offset_n, z0, z1, n_cols, n_rows, normal_sign=1.0,
                      frame_mat='silver', glass_mat='glazing', core_mat='core',
                      mullion_w=0.075, mullion_d=0.14, add_core=True, spider=False):
    """True 3-layer glass curtain wall: dark core backing -> recessed glazing -> proud aluminum mullions/transoms."""
    L, ang, (tx, ty), (rnx, rny) = _seg_frame(p0, p1)
    nx, ny = rnx * normal_sign, rny * normal_sign
    if add_core:
        _add_wall_box(part, p0, p1, offset_n - 0.55, 0.20, z0 + 0.02, z1 - 0.02, core_mat, normal_sign=normal_sign)
    # Recessed glazing pane
    _add_wall_box(part, p0, p1, offset_n - 0.06, 0.04, z0 + 0.03, z1 - 0.03, glass_mat, normal_sign=normal_sign)
    # Vertical mullions
    for i in range(n_cols + 1):
        u = i / n_cols
        px = p0[0] + tx * (L * u) + nx * (offset_n + 0.02)
        py = p0[1] + ty * (L * u) + ny * (offset_n + 0.02)
        part.box((px, py, 0.5 * (z0 + z1)), (mullion_w, mullion_d, z1 - z0), frame_mat, a=ang)
    # Horizontal transoms
    for r in range(n_rows + 1):
        zz = z0 + (z1 - z0) * (r / n_rows)
        _add_wall_box(part, p0, p1, offset_n + 0.015, mullion_d * 0.85, zz - 0.035, zz + 0.035, frame_mat, normal_sign=normal_sign)
    # Optional spider-glass stainless cross brackets at internal grid intersections
    if spider:
        for i in range(1, n_cols):
            u = i / n_cols
            for r in range(1, n_rows):
                zz = z0 + (z1 - z0) * (r / n_rows)
                px = p0[0] + tx * (L * u) + nx * (offset_n + 0.09)
                py = p0[1] + ty * (L * u) + ny * (offset_n + 0.09)
                part.box((px, py, zz), (0.28, 0.05, 0.06), 'steel', a=ang)
                part.box((px, py, zz), (0.06, 0.05, 0.28), 'steel', a=ang)


# ==============================================================================
# 1. NORTH CIRCULAR BANQUET ROTUNDA (way_412580215 V05..V17)
# ==============================================================================
def build_rotunda(model):
    cx, cy = ROT_C
    # Exterior arc of the Rotunda faces roughly from -55 deg (SE lobby link) CCW around North (+90) to +215 deg (SW NW-wing link)!
    # Let's build a full 360-deg watertight structural core + full 360-deg cantilevered blue drum (seamless join into lobby/podium!)
    p_shell = model.part('LP4_Rotunda_Shell')
    p_glaze = model.part('LP4_Rotunda_Glazing')
    p_trim = model.part('LP4_Rotunda_Details')

    # --- 1F Recessed Circular Glass Hall & Columns (Z = 0.0..3.85m) ---
    # Dark recessed interior core cylinder (R = 9.95m)
    _cyl(p_shell, cx, cy, 9.95, 0.0, ROT_FL1_Z, 48, 'core')
    # Recessed circular glass curtain wall (R = 10.65m)
    segs = 48
    out_g = [(cx + 10.70 * math.cos(2*math.pi*i/segs), cy + 10.70 * math.sin(2*math.pi*i/segs)) for i in range(segs)]
    in_g = [(cx + 10.62 * math.cos(2*math.pi*i/segs), cy + 10.62 * math.sin(2*math.pi*i/segs)) for i in range(segs)]
    _ring_solid(p_glaze, out_g, in_g, 0.12, ROT_FL1_Z - 0.05, 'glazing')
    # 1F silver vertical mullions, horizontal transom rings & inset awning window sub-frames (ref_01 & ref_05!)
    for i in range(36):
        a = 2 * math.pi * i / 36
        mx = cx + 10.73 * math.cos(a)
        my = cy + 10.73 * math.sin(a)
        p_trim.box((mx, my, 0.5 * ROT_FL1_Z), (0.10, 0.07, ROT_FL1_Z - 0.10), 'silver', a=a)
        # Signature mid-height rectangular awning window sub-frame on every 3rd panel
        if i % 3 == 1:
            am = 2 * math.pi * (i + 0.5) / 36
            ax = cx + 10.76 * math.cos(am)
            ay = cy + 10.76 * math.sin(am)
            p_trim.box((ax, ay, 1.48), (0.10, 1.25, 0.08), 'silver', a=am)
            p_trim.box((ax, ay, 2.38), (0.10, 1.25, 0.08), 'silver', a=am)
            for sgn in (-1, 1):
                aa = am + sgn * 0.055
                p_trim.box((cx + 10.76 * math.cos(aa), cy + 10.76 * math.sin(aa), 1.93), (0.10, 0.08, 0.94), 'silver', a=aa)
    for zz in (0.12, 1.35, 2.55, ROT_FL1_Z - 0.08):
        ro = [(cx + 10.76 * math.cos(2*math.pi*i/segs), cy + 10.76 * math.sin(2*math.pi*i/segs)) for i in range(segs)]
        ri = [(cx + 10.66 * math.cos(2*math.pi*i/segs), cy + 10.66 * math.sin(2*math.pi*i/segs)) for i in range(segs)]
        _ring_solid(p_trim, ro, ri, zz - 0.035, zz + 0.035, 'silver')

    # 12 slender white cylindrical structural columns around R = 11.45m (Z = 0.0..3.85m)
    for i in range(12):
        a = math.radians(i * 30.0 + 15.0)
        _cyl(p_shell, cx + 11.45 * math.cos(a), cy + 11.45 * math.sin(a), 0.36, 0.0, ROT_FL1_Z + 0.05, 16, 'white_wall')

    # Curved granite planter curb & trimmed hedge plinth wrapping exterior arc (-40..+215 deg)
    _arc_band(p_trim, cx, cy, 11.90, 13.55, -42.0, 212.0, 0.0, 0.32, 42, 'granite_curb')
    _arc_band(p_trim, cx, cy, 12.05, 13.38, -40.0, 210.0, 0.32, 0.88, 42, 'hedge')

    # --- 2F Cantilevered Sky-Blue Mosaic Tile Drum (Z = 3.85..9.92m) ---
    # White cantilevered lower belly slab & soffit (R = 13.86m, Z = 3.85..4.52m)
    _cyl(p_shell, cx, cy, ROT_R_DRUM + 0.14, ROT_FL1_Z, 4.52, 64, 'white_wall')
    # Sky-blue mosaic tile lower spandrel ring (R = 13.74m, Z = 4.52..5.58m)
    _cyl(p_shell, cx, cy, ROT_R_DRUM, 4.52, 5.58, 64, 'blue_tile')
    # Projecting white horizontal sill band (R = 13.94m, Z = 5.58..5.84m)
    _cyl(p_shell, cx, cy, ROT_R_DRUM + 0.22, 5.58, 5.84, 64, 'white_wall')

    # 2F Window Zone (Z = 5.84..8.16m): dark interior core + recessed glazing + alternating sky-blue mosaic piers & paired white pilasters!
    _cyl(p_shell, cx, cy, ROT_R_DRUM - 0.55, 5.84, 8.16, 48, 'core')
    out_g2 = [(cx + (ROT_R_DRUM - 0.16) * math.cos(2*math.pi*i/64), cy + (ROT_R_DRUM - 0.16) * math.sin(2*math.pi*i/64)) for i in range(64)]
    in_g2 = [(cx + (ROT_R_DRUM - 0.22) * math.cos(2*math.pi*i/64), cy + (ROT_R_DRUM - 0.22) * math.sin(2*math.pi*i/64)) for i in range(64)]
    _ring_solid(p_glaze, out_g2, in_g2, 5.86, 8.14, 'glazing')

    # B2 #183: narrower three-light bays and alternating paired pilasters.
    n_bays = 18
    bay_span = 360.0 / n_bays
    for k in range(n_bays):
        a_mid = k * bay_span + 10.0
        # Window opening spans [a_mid - 4.8, a_mid + 4.8] -> white frame mullions inside
        for sub in (-4.8, -1.60, 1.60, 4.8):
            aa = math.radians(a_mid + sub)
            r_m = ROT_R_DRUM - 0.14
            p_trim.box((cx + r_m * math.cos(aa), cy + r_m * math.sin(aa), 7.00), (0.10, 0.08, 2.30), 'silver', a=aa)
        for hz in (6.58, 7.62):
            _arc_band(p_trim, cx, cy, ROT_R_DRUM - 0.20, ROT_R_DRUM - 0.10, a_mid - 4.8, a_mid + 4.8, hz - 0.035, hz + 0.035, 6, 'silver')
        # White vertical window jamb trims flanking the window
        _arc_band(p_shell, cx, cy, ROT_R_DRUM - 0.24, ROT_R_DRUM + 0.08, a_mid - 5.6, a_mid - 4.8, 5.84, 8.16, 2, 'white_wall')
        _arc_band(p_shell, cx, cy, ROT_R_DRUM - 0.24, ROT_R_DRUM + 0.08, a_mid + 4.8, a_mid + 5.6, 5.84, 8.16, 2, 'white_wall')
        # Sky-blue mosaic tile pier between windows: [a_mid + 5.6, a_mid + 14.4]
        _arc_band(p_shell, cx, cy, ROT_R_DRUM - 0.35, ROT_R_DRUM + 0.01, a_mid + 5.6, a_mid + 14.4, 5.84, 8.16, 6, 'blue_tile')
        # Signature paired slender white vertical pilasters centered on alternate blue piers (ref_01 & ref_05!)
        if k % 2 == 0:
            _arc_band(p_shell, cx, cy, ROT_R_DRUM - 0.02, ROT_R_DRUM + 0.12, a_mid + 8.9, a_mid + 9.65, 5.84, 8.16, 2, 'white_wall')
            _arc_band(p_shell, cx, cy, ROT_R_DRUM - 0.02, ROT_R_DRUM + 0.12, a_mid + 10.35, a_mid + 11.1, 5.84, 8.16, 2, 'white_wall')
        # Exterior sill uplight fixtures (small silver cylinders mounted on sill band!)
        for uoff in (-5.15, 5.15, 10.0):
            aa = math.radians(a_mid + uoff)
            if -45.0 <= ((a_mid + uoff + 180.0) % 360.0 - 180.0) <= 215.0:
                ux = cx + (ROT_R_DRUM + 0.24) * math.cos(aa)
                uy = cy + (ROT_R_DRUM + 0.24) * math.sin(aa)
                _cyl(p_trim, ux, uy, 0.11, 5.82, 6.08, 10, 'silver')

    # The continuous blue spandrel above the windows is visible in #171 and #183.
    _cyl(p_shell, cx, cy, ROT_R_DRUM + 0.12, 8.16, 8.35, 96, 'white_wall')
    _cyl(p_shell, cx, cy, ROT_R_DRUM, 8.35, 9.68, 96, 'blue_tile')
    _cyl(p_shell, cx, cy, ROT_R_DRUM + 0.18, 9.68, ROT_FL2_TOP, 96, 'white_wall')

    def circle(radius):
        return [(cx + radius * math.cos(math.tau * i / 96),
                 cy + radius * math.sin(math.tau * i / 96)) for i in range(96)]

    _cyl(p_shell, cx, cy, 12.82, ROT_FL2_TOP, 11.60, 96, 'core')
    _ring_solid(p_glaze, circle(13.25), circle(13.17), ROT_FL2_TOP, 11.60, 'clerestory')
    _ring_solid(p_trim, circle(13.31), circle(13.18), 11.21, 11.27, 'silver')
    for i in range(60):
        a = math.tau * i / 60
        p_trim.box((cx + 13.27 * math.cos(a), cy + 13.27 * math.sin(a), 10.76),
                   (0.11, 0.065, 1.68), 'silver', a=a)
    # Dark raised centre, recessed tiled walk and radial joints. Two northern
    # sectors have lost their bright finish in the near-vertical #163 view.
    _cyl(p_shell, cx, cy, ROT_R_EAVE, 11.60, 11.94, 96, 'white_wall')
    _ring_solid(p_shell, circle(ROT_R_EAVE), circle(14.05), 11.94, 12.23, 'roof_slate')
    _cyl(p_shell, cx, cy, 11.84, 11.94, 12.49, 96, 'white_wall')
    _cyl(p_shell, cx, cy, 11.90, 12.49, ROT_ROOF_Z, 96, 'dark_soffit')
    for i in range(8):
        start = i * 45.0 - 22.5
        _arc_band(p_trim, cx, cy, 11.84, 14.05, start + 0.24, start + 44.76,
                  11.94, 12.03, 12, 'cobble' if i in (2, 3) else 'limestone')
        a = math.radians(start)
        p_trim.wall((cx + 11.84 * math.cos(a), cy + 11.84 * math.sin(a)),
                    (cx + 14.05 * math.cos(a), cy + 14.05 * math.sin(a)),
                    11.94, 12.24, 0.105, 'granite_curb')
    for a in (0.32, 0.32 + math.pi / 2):
        p_trim.box((cx, cy, ROT_ROOF_Z + 0.012), (23.73, 0.095, 0.024), 'zinc', a=a)

    _tag(p_shell.finish(bevel=0.018), SURVEY_ROOF)
    _tag(p_glaze.finish(bevel=0.0), SURVEY_SV)
    _tag(p_trim.finish(bevel=0.010), SURVEY_SV)


# ==============================================================================
# 2. MAIN NE LOBBY & DIAGONAL-TIE-ROD ENTRANCE CANOPY (V17 -> V18)
# ==============================================================================
def build_main_lobby(model):
    p_lob = model.part('LP4_Main_Lobby')
    p_can = model.part('LP4_Entrance_Canopy')
    p_glz = model.part('LP4_Lobby_Glazing')

    v17 = loc(*OSM_215_B[17])  # (-201.07, 170.44)
    v18 = loc(*OSM_215_B[18])  # (-192.09, 161.44)
    L, ang, (tx, ty), (rnx, rny) = _seg_frame(v17, v18)
    # Note: v17->v18 goes SE (-45 deg), so LEFT-hand normal (-ty, tx) points NE (+45 deg, OUTWARD)!
    nx, ny = -ty, tx
    nsign = -1.0  # normal_sign=-1.0 flips right-hand normal to left-hand outward normal (+NE)

    # Solid 2-story courtyard podium connecting Rotunda, Lobby, NW Wing & Hotel Wing (inset 1.5m behind V17-V18 so 1F doors & 2F curtain wall stay deeply recessed!)
    v17_back = (v17[0] - nx * 1.45, v17[1] - ny * 1.45)
    v18_back = (v18[0] - nx * 1.45, v18[1] - ny * 1.45)
    # #85 / #161: cut back the podium to the curved edge of the open court.
    # Samples run from the hotel to the rear link of the restaurant wing.
    edge = [loc(-198.5 - 17.5 * i / 20,
                157.4 + 8.6 * i / 20 + 1.18 * math.sin(i * math.pi / 10))
            for i in range(21)]
    podium_xy = _ensure_ccw([v17_back, v18_back, *edge, loc(-212.0, 178.0)])
    p_lob.prism(podium_xy, 0.0, 10.77, 'white_wall')
    p_lob.prism(_offset_in(podium_xy, 0.10), 10.77, 10.89, 'roof_terrace')
    patio = model.part('LP4_Inner_Court')
    for a, b in zip(edge, edge[1:]):
        patio.wall(a, b, 10.77, 11.06, 0.25, 'granite_curb')
        patio.wall(a, b, 11.91, 11.97, 0.082, 'steel')
        for k in range(5):
            pt = tuple(u + (v - u) * k / 5 for u, v in zip(a, b))
            patio.rod((*pt, 11.06), (*pt, 11.92), 0.032, 'metal')
    # Clip the tile joints to the terrace, leaving the curved void open.
    for axis in (0, 1):
        for j in range(-30, 31):
            v = j * 0.64
            hits = []
            for a, b in zip(podium_xy, podium_xy[1:] + podium_xy[:1]):
                if (a[axis] <= v) != (b[axis] <= v):
                    f = (v - a[axis]) / (b[axis] - a[axis])
                    hits.append(a[1-axis] + f * (b[1-axis] - a[1-axis]))
            hits.sort()
            for lo, hi in zip(hits[::2], hits[1::2]):
                if hi - lo > 0.65:
                    patio.wall((v, lo + 0.30)[::1-2*axis], (v, hi - 0.30)[::1-2*axis],
                               10.89, 10.897, 0.014, 'granite_curb')
    _tag(patio.finish(), SURVEY_ROOF)

    # Lobby NE architectural facade (Z = 0.45..11.15m)
    # White perimeter piers & top spandrel/parapet (3 bays: left 0.00..0.22, center 0.25..0.75, right 0.78..1.00)
    for t0, t1 in ((0.00, 0.04), (0.21, 0.26), (0.74, 0.79), (0.96, 1.00)):
        _add_wall_box(p_lob, v17, v18, 0.15, 0.55, 0.45, 11.15, 'white_wall', t0=t0, t1=t1, normal_sign=nsign)
    _add_wall_box(p_lob, v17, v18, 0.15, 0.55, 10.80, 11.15, 'white_wall', normal_sign=nsign)
    # Horizontal floor beam separating 1F entrance and 2F curtain wall
    _add_wall_box(p_lob, v17, v18, 0.10, 0.45, 4.10, 4.55, 'white_wall', normal_sign=nsign)

    # 2F Silver-grid glass curtain walls in all 3 bays (Z = 4.55..10.80m) + recessed 2F interior balcony guard rail behind glass (ref_04!)
    for t0, t1, nc in ((0.04, 0.21, 3), (0.26, 0.74, 8), (0.79, 0.96, 3)):
        pa = (v17[0] + tx * L * t0, v17[1] + ty * L * t0)
        pb = (v17[0] + tx * L * t1, v17[1] + ty * L * t1)
        _add_curtain_wall(p_glz, pa, pb, 0.05, 4.55, 10.80, nc, 4, normal_sign=nsign,
                          frame_mat='silver', glass_mat='glazing', core_mat='core')
        # Recessed interior mezzanine slab & railing band visible through 2F glass (Z = 6.75..7.65m)
        _add_wall_box(p_lob, v17, v18, -0.35, 0.28, 6.65, 6.85, 'soffit', t0=t0, t1=t1, normal_sign=nsign)
        _add_wall_box(p_lob, v17, v18, -0.32, 0.06, 7.55, 7.62, 'metal', t0=t0, t1=t1, normal_sign=nsign)

    # 1F Entrance Glazing, Stone Portal & Dark LED Welcome Fascia (Z = 0.45..4.10m)
    for t0, t1, nc in ((0.04, 0.21, 2), (0.79, 0.96, 2)):
        pa = (v17[0] + tx * L * t0, v17[1] + ty * L * t0)
        pb = (v17[0] + tx * L * t1, v17[1] + ty * L * t1)
        _add_curtain_wall(p_glz, pa, pb, -0.15, 0.45, 4.10, nc, 2, normal_sign=nsign,
                          frame_mat='metal', glass_mat='glazing', core_mat='core')
    # Central main doors recessed stone frame + glass double doors with vertical door pulls + dark LED fascia
    pa = (v17[0] + tx * L * 0.26, v17[1] + ty * L * 0.26)
    pb = (v17[0] + tx * L * 0.74, v17[1] + ty * L * 0.74)
    _add_curtain_wall(p_glz, pa, pb, -0.45, 0.45, 3.45, 4, 2, normal_sign=nsign,
                      frame_mat='metal', glass_mat='glazing', core_mat='core')
    # Vertical brushed-steel pull handles on central double doors + recessed vestibule soffit
    for uh in (0.475, 0.525):
        hx = v17[0] + tx * L * uh - nx * 0.34
        hy = v17[1] + ty * L * uh - ny * 0.34
        p_can.rod((hx, hy, 1.05), (hx, hy, 2.05), 0.045, 'steel', sides=8)
    _add_wall_box(p_lob, v17, v18, -0.22, 0.45, 3.45, 4.10, 'dark_fascia', t0=0.25, t1=0.75, normal_sign=nsign)
    # Stone flanking portal piers
    for t0, t1 in ((0.24, 0.29), (0.71, 0.76)):
        _add_wall_box(p_lob, v17, v18, 0.05, 0.85, 0.45, 4.10, 'limestone', t0=t0, t1=t1, normal_sign=nsign)

    # 4 small rooftop white vent/skylight domes on the lobby roof parapet (ref_04_ene_hotel_rotunda_full.png!)
    for idx in range(4):
        u = 0.56 + idx * 0.085
        vx = v17[0] + tx * L * u - nx * 0.65
        vy = v17[1] + ty * L * u - ny * 0.65
        p_lob.box((vx, vy, 11.00), (0.90, 0.90, 0.22), 'metal', a=ang)
        p_lob.box((vx, vy, 11.69), (0.76, 0.76, 1.16), 'white_wall', a=ang)
        _cyl(p_lob, vx, vy, 0.29, 12.27, 12.33, 16, 'reveal')

    # --- Grand Cantilevered Metallic Entrance Canopy + 5 Soffit Ribs + 2 Diagonal Tension Tie-Rods ---
    # Projects 5.3m outward from lobby face, spanning t = 0.14..0.86 (width ~9.2m)
    # Six top lights with separate pressure plates over the lower soffit ribs.
    for j in range(6):
        ua = 0.14 + j * 0.12
        _add_wall_box(p_can, v17, v18, 2.72, 5.08, 4.66, 4.82, 'glazing',
                      t0=ua + 0.006, t1=ua + 0.114, normal_sign=nsign)
    for j in range(7):
        u = 0.14 + j * 0.12
        _add_wall_box(p_can, v17, v18, 2.72, 5.08, 4.58, 4.92, 'metal',
                      t0=u - 0.006, t1=u + 0.006, normal_sign=nsign)
    # Thick outer metallic fascia skirt (Z = 4.28..4.92m) with subtle stepped bullnose lip
    _add_wall_box(p_can, v17, v18, 5.38, 0.32, 4.28, 4.96, 'silver', t0=0.135, t1=0.865, normal_sign=nsign)
    _add_wall_box(p_can, v17, v18, 2.75, 5.45, 4.28, 4.62, 'silver', t0=0.14, t1=0.19, normal_sign=nsign)
    _add_wall_box(p_can, v17, v18, 2.75, 5.45, 4.28, 4.62, 'silver', t0=0.81, t1=0.86, normal_sign=nsign)
    # 5 recessed structural ceiling ribs beneath canopy soffit (ref_01 & ref_02!)
    for rib_i in range(5):
        ur = 0.26 + rib_i * 0.12
        _add_wall_box(p_can, v17, v18, 2.65, 5.00, 4.30, 4.62, 'soffit', t0=ur - 0.014, t1=ur + 0.014, normal_sign=nsign)
    # 2 Diagonal Stainless-Steel Tension Tie-Rods anchored at t=0.235 and t=0.765 up to Z=7.95m on the white piers!
    for ut in (0.235, 0.765):
        p_bot = (v17[0] + tx * L * ut + nx * 4.55, v17[1] + ty * L * ut + ny * 4.55, 4.88)
        p_top = (v17[0] + tx * L * ut + nx * 0.38, v17[1] + ty * L * ut + ny * 0.38, 7.85)
        p_can.rod(p_bot, p_top, 0.11, 'steel', sides=10)
        # Anchor gusset plates
        p_can.box((p_top[0], p_top[1], p_top[2]), (0.28, 0.24, 0.36), 'steel', a=ang)
        p_can.box((p_bot[0], p_bot[1], p_bot[2] + 0.05), (0.26, 0.26, 0.16), 'steel', a=ang)

    # 4-step Granite Entrance Terrace & 2 Flanking Granite Planters (Z = 0.00..0.45m)
    for step_i in range(4):
        sz0 = step_i * 0.1125
        sz1 = (step_i + 1) * 0.1125
        ext = 7.60 - step_i * 0.36
        _add_wall_box(p_lob, v17, v18, 0.5 * ext, ext, sz0, sz1, 'granite_curb', t0=0.02, t1=0.98, normal_sign=nsign)
    for t0, t1 in ((0.06, 0.28), (0.72, 0.94)):
        _add_wall_box(p_lob, v17, v18, 6.20, 1.85, 0.45, 1.05, 'granite_curb', t0=t0, t1=t1, normal_sign=nsign)
        _add_wall_box(p_lob, v17, v18, 6.20, 1.45, 1.05, 1.40, 'hedge', t0=t0 + 0.015, t1=t1 - 0.015, normal_sign=nsign)

    _tag(p_lob.finish(bevel=0.015), SURVEY_OSM)
    _tag(p_can.finish(bevel=0.008), SURVEY_SV)
    _tag(p_glz.finish(bevel=0.0), SURVEY_SV)


# ==============================================================================
# 3. NW 2-STORY RESTAURANT / BANQUET WING (V04 -> V05, 3 Glass Bay Boxes + SW Prow)
# ==============================================================================
def build_nw_wing(model):
    p_nw = model.part('LP4_NW_Wing_Shell')
    p_glz = model.part('LP4_NW_Wing_Glazing')
    p_wat = model.part('LP4_NW_Reflecting_Trench')

    v04 = loc(*OSM_215_B[4])   # (-260.65, 139.47) SW tip of NW facade
    v05 = loc(*OSM_215_B[5])   # (-222.66, 176.10) NE join with Rotunda
    v03 = loc(*OSM_215_B[3])   # (-254.61, 133.29)
    v02 = loc(*OSM_215_B[2])   # (-245.65, 141.92)
    L, ang, (tx, ty), (rnx, rny) = _seg_frame(v04, v05)
    # v04->v05 goes NE (+44 deg), so LEFT-hand normal (-ty, tx) points NW (+134 deg, OUTWARD)!
    nx, ny = -ty, tx
    nsign = -1.0

    # Main 2-story structural body footprint (depth ~13.5m SE behind V04->V05, with notch at V02-V03)
    # Walk cleanly behind V04->V05 to link seamlessly into the Hotel SW Wing & Courtyard Podium
    def pt_at(u, off_n):
        return (v04[0] + tx * L * u + nx * off_n, v04[1] + ty * L * u + ny * off_n)

    # Recessed 1F & 2F structural core behind the cantilevered boxes
    core_xy = [pt_at(0.0, -1.6), pt_at(0.98, -1.6), pt_at(0.98, -13.5), pt_at(0.24, -13.5), pt_at(0.24, -8.5), pt_at(0.0, -8.5)]
    p_nw.prism(_ensure_ccw(core_xy), 0.0, NW_FL2_TOP, 'white_wall')

    # Sweeping cantilevered white roof fascia & dark sloped roof behind (Z = 8.85..11.2m)
    eave_xy = [pt_at(-0.01, 0.35), pt_at(1.00, 0.35), pt_at(1.00, -13.8), pt_at(0.23, -13.8), pt_at(0.23, -8.7), pt_at(-0.01, -8.7)]
    p_nw.prism(_ensure_ccw(eave_xy), NW_FL2_TOP, NW_ROOF_Z, 'white_wall')
    # Dark sloped roof deck rising gently toward the SE hotel wing (Z = 9.55..11.15m)
    roof_xy = [pt_at(0.01, -0.45), pt_at(0.96, -0.45), pt_at(0.96, -13.2), pt_at(0.25, -13.2), pt_at(0.25, -8.3), pt_at(0.01, -8.3)]
    roof_ccw = _ensure_ccw(roof_xy)
    # Compute sloped top heights higher on the SE side (-off_n larger)
    def roof_z(p):
        d = (p[0] - v04[0]) * (-nx) + (p[1] - v04[1]) * (-ny)
        return NW_ROOF_Z + min(1.55, max(0.0, d * 0.115))
    p_nw.prism(roof_ccw, NW_ROOF_Z, [roof_z(p) for p in roof_ccw], 'roof_slate')
    # Standing-seam roof ribs across the NW Wing dark sloped roof (matches sat_esri_z19_lp.png!)
    for ri in range(1, 20):
        ru = 0.03 + ri * (0.91 / 20.0)
        p_nw_a = pt_at(ru, -0.75)
        p_nw_b = pt_at(ru, -8.10 if ru < 0.25 else -12.90)
        za = roof_z(p_nw_a) + 0.04
        zb = roof_z(p_nw_b) + 0.04
        p_nw.rod((p_nw_a[0], p_nw_a[1], za), (p_nw_b[0], p_nw_b[1], zb), 0.14, 'roof_slate', sides=4, depth=0.14)

    # --- Ground Level Polished Black Granite Reflecting Water Trench (S78 & ref_08_nw_glass_boxes.png!) ---
    # Runs from u = 0.08 to u = 0.78 along the NW facade!
    _add_wall_box(p_wat, v04, v05, 0.95, 2.25, 0.0, 0.12, 'basin', t0=0.08, t1=0.78, normal_sign=nsign)
    _add_wall_box(p_wat, v04, v05, 1.98, 0.28, 0.0, 0.56, 'granite_black', t0=0.08, t1=0.78, normal_sign=nsign)
    _add_wall_box(p_wat, v04, v05, -0.10, 0.28, 0.0, 0.56, 'granite_black', t0=0.08, t1=0.78, normal_sign=nsign)
    _add_wall_box(p_wat, v04, v05, 0.95, 2.25, 0.0, 0.56, 'granite_black', t0=0.08, t1=0.086, normal_sign=nsign)
    _add_wall_box(p_wat, v04, v05, 0.95, 2.25, 0.0, 0.56, 'granite_black', t0=0.774, t1=0.78, normal_sign=nsign)
    _add_wall_box(p_wat, v04, v05, 0.95, 1.84, 0.12, 0.42, 'water', t0=0.086, t1=0.774, normal_sign=nsign)
    # Stepped black granite coping piers along the NW water trench (ref_08_nw_glass_boxes.png!)
    for step_u in (0.24, 0.42, 0.60, 0.76):
        _add_wall_box(p_wat, v04, v05, 1.98, 0.36, 0.50, 0.72, 'granite_black', t0=step_u - 0.015, t1=step_u + 0.015, normal_sign=nsign)
    # Low trimmed hedge behind trench
    _add_wall_box(p_nw, v04, v05, -0.62, 0.78, 0.0, 0.85, 'hedge', t0=0.09, t1=0.77, normal_sign=nsign)

    # --- THREE Signature Cantilevered 2F White-Framed Spider-Glass Bay Boxes (ref_08_nw_glass_boxes.png!) ---
    # Occupying u = 0.24..0.77 along the 52.77m facade (~28m total -> 3 boxes of 8.0m wide with 1.8m recessed shadow bays!)
    box_spans = [(0.24, 0.395), (0.425, 0.580), (0.610, 0.765)]
    for b_idx, (u0, u1) in enumerate(box_spans):
        # 1F recessed glass curtain wall + paired awning frames + paired white cylindrical columns beneath each cantilevered box
        pa1 = pt_at(u0 + 0.01, -1.55)
        pb1 = pt_at(u1 - 0.01, -1.55)
        _add_curtain_wall(p_glz, pa1, pb1, 0.0, 0.15, NW_FL1_Z, 5, 2, normal_sign=nsign,
                          frame_mat='silver', glass_mat='glazing', core_mat='core', add_core=False)
        for u_aw in (u0 + 0.025, u1 - 0.025):
            ax, ay = pt_at(u_aw, -1.48)
            p_glz.box((ax, ay, 1.38), (1.05, 0.08, 0.07), 'silver', a=ang)
            p_glz.box((ax, ay, 2.28), (1.05, 0.08, 0.07), 'silver', a=ang)
        for uc in (u0 + 0.015, u1 - 0.015):
            cc = pt_at(uc, -0.75)
            _cyl(p_nw, cc[0], cc[1], 0.34, 0.0, NW_FL1_Z + 0.05, 14, 'white_wall')

        # 2F Cantilevered White Box Frame (Z = 4.05..8.75m, projecting to offset_n = +0.15m!)
        # Bottom sill slab, top lintel slab, left/right side cheeks -> deep recessed spider-glass picture window!
        _add_wall_box(p_nw, v04, v05, -0.75, 1.85, NW_FL1_Z, 4.65, 'white_wall', t0=u0, t1=u1, normal_sign=nsign)
        _add_wall_box(p_nw, v04, v05, -0.75, 1.85, 8.20, 8.75, 'white_wall', t0=u0, t1=u1, normal_sign=nsign)
        _add_wall_box(p_nw, v04, v05, -0.75, 1.85, 4.65, 8.20, 'white_wall', t0=u0, t1=u0 + 0.014, normal_sign=nsign)
        _add_wall_box(p_nw, v04, v05, -0.75, 1.85, 4.65, 8.20, 'white_wall', t0=u1 - 0.014, t1=u1, normal_sign=nsign)
        # Point-supported spider-glass curtain wall (4x3 grid with stainless spider cross brackets!)
        pg0 = pt_at(u0 + 0.014, -0.05)
        pg1 = pt_at(u1 - 0.014, -0.05)
        _add_curtain_wall(p_glz, pg0, pg1, 0.0, 4.65, 8.20, 4, 3, normal_sign=nsign,
                          frame_mat='silver', glass_mat='glazing', core_mat='core',
                          mullion_w=0.055, mullion_d=0.09, add_core=True, spider=True)

    # Shadowed recessed gap windows between the 3 cantilevered boxes
    for g0, g1 in ((0.395, 0.425), (0.580, 0.610)):
        pa = pt_at(g0, -1.55)
        pb = pt_at(g1, -1.55)
        _add_curtain_wall(p_glz, pa, pb, 0.0, 0.25, 8.55, 2, 4, normal_sign=nsign,
                          frame_mat='metal', glass_mat='glazing', core_mat='core', add_core=False)

    # --- SW Solid White Prow Box with Vertical Slot & 4x4 Grid of 16 Square Openings (u = 0.00..0.21, S67 & S61!) ---
    # 1F recessed glass & columns beneath SW prow
    _add_curtain_wall(p_glz, pt_at(0.03, -1.55), pt_at(0.20, -1.55), 0.0, 0.15, NW_FL1_Z, 5, 2, normal_sign=nsign,
                      frame_mat='silver', glass_mat='glazing', core_mat='core', add_core=False)
    for uc in (0.04, 0.19):
        cc = pt_at(uc, -0.75)
        _cyl(p_nw, cc[0], cc[1], 0.34, 0.0, NW_FL1_Z + 0.05, 14, 'white_wall')
    # 2F solid cantilevered box with TRUE RECESSED 4x4 square vent holes & tall vertical slot window (S67 & S61!)
    # Recessed dark backing slab (offset_n = -0.95..+0.02) + outer white masonry skin built around real 0.24m deep openings!
    _add_wall_box(p_nw, v04, v05, -0.95, 1.45, NW_FL1_Z, 8.75, 'white_wall', t0=0.00, t1=0.21, normal_sign=nsign)
    # Outer white skin left of 4x4 square grid (0.00..0.052), between 4x4 grid & slot (0.094..0.148), right of slot (0.168..0.21)
    # 0.042 * 52.77m = 2.22m wide x 2.15m tall -> 16 PERFECT 0.36m x 0.36m recessed squares (ref_09_wnw_wing_vents.png!)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, NW_FL1_Z, 8.75, 'white_wall', t0=0.00, t1=0.052, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, NW_FL1_Z, 8.75, 'white_wall', t0=0.094, t1=0.148, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, NW_FL1_Z, 8.75, 'white_wall', t0=0.168, t1=0.210, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, NW_FL1_Z, 5.75, 'white_wall', t0=0.052, t1=0.094, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, 7.90, 8.75, 'white_wall', t0=0.052, t1=0.094, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, -0.15, 0.10, 5.75, 7.90, 'reveal', t0=0.052, t1=0.094, normal_sign=nsign)
    for r_i in range(1, 4):
        zr = 5.75 + r_i * (2.15 / 4.0)
        _add_wall_box(p_nw, v04, v05, 0.03, 0.28, zr - 0.085, zr + 0.085, 'white_wall', t0=0.052, t1=0.094, normal_sign=nsign)
    for c_i in range(1, 4):
        uc = 0.052 + c_i * ((0.094 - 0.052) / 4.0)
        _add_wall_box(p_nw, v04, v05, 0.03, 0.28, 5.75, 7.90, 'white_wall', t0=uc - 0.0018, t1=uc + 0.0018, normal_sign=nsign)
    # Tall vertical slot window with true 0.28m recessed reveal at u = 0.148..0.168, z = 5.45..8.05
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, NW_FL1_Z, 5.45, 'white_wall', t0=0.148, t1=0.168, normal_sign=nsign)
    _add_wall_box(p_nw, v04, v05, 0.03, 0.28, 8.05, 8.75, 'white_wall', t0=0.148, t1=0.168, normal_sign=nsign)
    _add_curtain_wall(p_glz, pt_at(0.148, -0.08), pt_at(0.168, -0.08), 0.0, 5.45, 8.05, 1, 3, normal_sign=nsign,
                      frame_mat='silver', glass_mat='glazing', core_mat='core', add_core=True)

    # --- NE Side-Entrance Link next to Rotunda (u = 0.78..0.98, S87 & ref_nw_sign_8k_S87_exact.png!) ---
    _add_curtain_wall(p_glz, pt_at(0.78, -1.55), pt_at(0.97, -1.55), 0.0, 0.15, 8.55, 6, 4, normal_sign=nsign,
                      frame_mat='silver', glass_mat='glazing', core_mat='core', add_core=False)
    # Cantilevered curved dark-steel & glass side canopy (Z = 3.65..4.05m)
    _add_wall_box(p_nw, v04, v05, 0.75, 4.40, 3.68, 3.98, 'metal', t0=0.80, t1=0.95, normal_sign=nsign)
    _add_wall_box(p_glz, v04, v05, 0.85, 4.60, 3.98, 4.04, 'glazing', t0=0.795, t1=0.955, normal_sign=nsign)
    # Red transom accent over side entrance + red lantern
    _add_wall_box(p_nw, v04, v05, -1.50, 0.08, 2.65, 3.55, 'lantern_red', t0=0.84, t1=0.92, normal_sign=nsign)
    # Stainless steel ramp balustrade
    _add_wall_box(p_nw, v04, v05, 0.15, 0.08, 0.10, 1.05, 'steel', t0=0.81, t1=0.94, normal_sign=nsign)

    _tag(p_nw.finish(bevel=0.016), SURVEY_OSM)
    _tag(p_glz.finish(bevel=0.0), SURVEY_SV)
    _tag(p_wat.finish(bevel=0.010), SURVEY_SV)


# ==============================================================================
# 4. TALL 7-STORY CURVED/ANGLED HOTEL WING + 8-STORY TWIN GLASS ELEVATOR TOWER
# ==============================================================================
def build_hotel_wing(model):
    p_shell = model.part('LP4_Hotel_Shell')
    p_balc = model.part('LP4_Hotel_Balconies')
    p_louver = model.part('LP4_Hotel_Louvers_Tiles')
    p_glz = model.part('LP4_Hotel_Glazing')
    p_elev = model.part('LP4_Glass_Elevator_Tower')
    p_roof = model.part('LP4_Hotel_Roof_Pergola')

    # Key OSM vertices in local XY
    v27 = loc(*OSM_215_B[27])  # (-239.48, 121.72) SW outer corner
    v00 = loc(*OSM_215_B[0])   # (-247.46, 129.88) SW NW corner
    v01 = loc(*OSM_215_B[1])   # (-240.46, 136.62)
    v26 = loc(*OSM_215_B[26])  # (-220.84, 139.69) South facade bend (SW terracotta wing meets SE blue balcony wing!)
    v25 = loc(*OSM_215_B[25])  # (-205.53, 142.81) Zigzag bridge north west corner
    v24 = loc(*OSM_215_B[24])  # (-201.69, 143.59) Zigzag bridge north east corner
    v23 = loc(*OSM_215_B[23])  # (-157.00, 152.68) SE outer corner!
    v22 = loc(*OSM_215_B[22])  # (-167.73, 164.34) NE outer corner of East wing!
    v21 = loc(*OSM_215_B[21])  # (-179.58, 162.12) Inner corner east of Glass Elevator Tower
    v20 = loc(*OSM_215_B[20])  # (-175.40, 166.23) East front corner of Glass Elevator Tower
    v19 = loc(*OSM_215_B[19])  # (-181.26, 172.10) North front corner of Glass Elevator Tower
    v18 = loc(*OSM_215_B[18])  # (-192.09, 161.44) Lobby east corner

    # --- Main 7-Story Structural Core Footprint (inset ~1.3m from South balconies & East/North faces so balconies & louvers sit proud!) ---
    # Outer structural envelope of the angled boomerang hotel wing:
    # South line: v27 -> v26 -> v23; North line: v00 -> inner bend -> v21 -> v22
    # Compute exact inner bend parallel to v27->v26 and v26->v23 at depth ~14.5m!
    # Check thickness: dist(v27, v00) = 11.41m; dist(v23, v22) = 15.85m!
    # Let's build two cleanly mitered structural wings meeting seamlessly at the bend near v26:
    # Wing A (SW Terracotta Wing): v27 -> v26 (south face), back face v00 -> p_bend_nw
    # Wing B (SE/Central Blue Balcony Wing): v26 -> v23 (south face), back face p_bend_nw -> v21 -> v22
    p_bend_nw = loc(-228.50, 152.20)
    p_mid_n = loc(-192.50, 159.50)

    hotel_outer = _ensure_ccw([v27, v26, v23, v22, v21, p_mid_n, p_bend_nw, v00])
    hotel_core = _offset_in(hotel_outer, 1.35)

    # Full-height 7-story core mass (Z = 0.0..HOTEL_FL[-1]=24.85m)
    p_shell.prism(hotel_core, 0.0, HOTEL_FL[-1], 'core')
    # Solid white roof slab & sweeping cantilevered cornice + parapet (Z = 24.85..25.85m)
    hotel_cornice = _offset_out(hotel_outer, 0.55)
    p_shell.prism(hotel_cornice, HOTEL_FL[-1], HOTEL_FL[-1] + 0.42, 'white_wall')
    _ring_solid(p_shell, hotel_cornice, _offset_in(hotel_cornice, 0.55), HOTEL_FL[-1] + 0.42, HOTEL_PARAPET_Z, 'white_wall')

    # --- Dark Charcoal Sloped Roof + 3 Rhythmic White Rooftop Pergola Louver Strips (Esri z19!) ---
    roof_base = _offset_in(hotel_outer, 0.35)
    # Compute ridge line along the north half of the boomerang wing so roof gently pitches down to the south balconies
    def hotel_roof_z(p):
        # Distance north from south line v26->v23
        L_s, _, (stx, sty), _ = _seg_frame(v26, v23)
        snx, sny = -sty, stx  # points NNW
        d = (p[0] - v26[0]) * snx + (p[1] - v26[1]) * sny
        return HOTEL_FL[-1] + 0.55 + max(0.0, min(1.85, d * 0.125))
    p_roof.prism(roof_base, HOTEL_FL[-1] + 0.40, [hotel_roof_z(p) for p in roof_base], 'roof_slate')

    # Standing-seam roof ribs across the dark sloped Hotel Wing roof (clipped strictly inside the tapered East gable!)
    for pa_r, pb_r, nr, depth_r in [(v27, v26, 26, 9.0), (v26, v23, 65, 12.0)]:
        Lr, _, (txr, tyr), (nxr, nyr) = _seg_frame(pa_r, pb_r)
        for ri in range(1, nr):
            u = ri / nr
            if pb_r == v23 and 0.62 <= u <= 0.76:
                continue
            d_eff = depth_r if pb_r != v23 else min(depth_r, (1 - u) * Lr * 1.49 - 0.65)
            if d_eff <= 4.75:
                continue
            p_a = (pa_r[0] + txr * Lr * u - nxr * 4.4, pa_r[1] + tyr * Lr * u - nyr * 4.4)
            p_b = (pa_r[0] + txr * Lr * u - nxr * d_eff, pa_r[1] + tyr * Lr * u - nyr * d_eff)
            p_roof.rod((p_a[0], p_a[1], hotel_roof_z(p_a) + 0.05), (p_b[0], p_b[1], hotel_roof_z(p_b) + 0.05), 0.062, 'zinc', sides=4, depth=0.12)

    # 3 Rhythmic White Rooftop Pergola Louver Strips along South edge (matching sat_esri_z19_lp.png white bars!)
    # Strip 1: SW wing (v27 -> v26, 9 louver crossbars)
    # Strip 2: Central-South wing (v26 -> east atrium, 14 louver crossbars)
    # Strip 3: SE wing (east atrium -> v23, 8 louver crossbars)
    def add_roof_pergola(pa, pb, t0, t1, n_slats, normal_sign=1.0):
        Ls, ang_s, (tx_s, ty_s), (rnx_s, rny_s) = _seg_frame(pa, pb)
        nx_s, ny_s = rnx_s * normal_sign, rny_s * normal_sign
        # #85: broad light fields sit between two dark service strips.
        z_p = 26.66
        for d in (2.25, 9.65):
            _add_wall_box(p_roof, pa, pb, -d, 0.24, z_p - 0.14, z_p + 0.14,
                          'white_wall', t0=t0, t1=t1, normal_sign=normal_sign)
        for i in range(n_slats + 1):
            u = t0 + (t1 - t0) * i / n_slats
            def pt(d):
                return (pa[0] + tx_s * Ls * u - nx_s * d, pa[1] + ty_s * Ls * u - ny_s * d)
            p_roof.box((*pt(5.95), z_p + 0.14), (0.29, 7.64, 0.27), 'white_wall', a=ang_s)
            if i % 3 == 0 or i == n_slats:
                for d in (2.25, 9.65):
                    p_roof.rod((*pt(d), 25.27), (*pt(d), z_p), 0.23, 'white_wall')
            if i < n_slats:
                mid = u + (t1 - t0) * 0.5 / n_slats
                width = Ls * (t1 - t0) / n_slats - 0.29
                for k in range(3):
                    d = 2.30 + (k + 0.5) * 2.42
                    p_roof.box((pa[0] + tx_s * Ls * mid - nx_s * d,
                                pa[1] + ty_s * Ls * mid - ny_s * d, z_p + 0.06),
                               (width, 2.38, 0.095), 'roof_terrace', a=ang_s)

    # Note: for v27->v26 (NE +44 deg), right-hand normal (+ty, -tx) points SE (OUTWARD)! -> normal_sign = +1.0
    # For v26->v23 (ENE +11.5 deg), right-hand normal (+ty, -tx) points SSE (OUTWARD)! -> normal_sign = +1.0
    add_roof_pergola(v27, v26, 0.12, 0.82, 10, normal_sign=1.0)
    add_roof_pergola(v26, v23, 0.11, 0.565, 19, normal_sign=1.0)
    add_roof_pergola(v26, v23, 0.748, 0.885, 9, normal_sign=1.0)

    # --- A. SE / CENTRAL SOUTH 7-STORY CURVED SKY-BLUE BALCONY FACADE (v26 -> v23, 65.15m, ref_14 & ref_12!) ---
    L_se, ang_se, (tx_se, ty_se), (nx_se, ny_se) = _seg_frame(v26, v23)  # outward normal (nx_se, ny_se) points SSE!
    # 1F Ground Podium (Z = 0.0..4.35m):
    #   - East end (u = 0.65..1.00): White solid podium wall with TRUE RECESSED 3x3 square vent grid + recessed upper ribbon window + grey round columns + sky-blue projecting corner canopy!
    _add_wall_box(p_shell, v26, v23, -0.45, 0.95, 0.0, 2.55, 'white_wall', t0=0.65, t1=1.00)
    # Outer white skin (0.34m deep) leaving 9 PERFECT 0.44m x 0.44m recessed square shadow pockets at u = 0.780..0.816, z = 0.55..2.25 (ref_14!)
    _add_wall_box(p_shell, v26, v23, 0.18, 0.34, 0.0, 2.55, 'white_wall', t0=0.65, t1=0.780)
    _add_wall_box(p_shell, v26, v23, 0.18, 0.34, 0.0, 2.55, 'white_wall', t0=0.816, t1=1.00)
    _add_wall_box(p_shell, v26, v23, 0.18, 0.34, 0.0, 0.55, 'white_wall', t0=0.780, t1=0.816)
    _add_wall_box(p_shell, v26, v23, 0.18, 0.34, 2.25, 2.55, 'white_wall', t0=0.780, t1=0.816)
    _add_wall_box(p_shell, v26, v23, -0.02, 0.10, 0.55, 2.25, 'reveal', t0=0.780, t1=0.816)
    for r_i in range(1, 3):
        zr = 0.55 + r_i * (1.70 / 3.0)
        _add_wall_box(p_shell, v26, v23, 0.18, 0.34, zr - 0.10, zr + 0.10, 'white_wall', t0=0.780, t1=0.816)
    for c_i in range(1, 3):
        uc = 0.780 + c_i * (0.036 / 3.0)
        _add_wall_box(p_shell, v26, v23, 0.18, 0.34, 0.55, 2.25, 'white_wall', t0=uc - 0.0020, t1=uc + 0.0020)
    # Recessed podium upper windows & grey columns (Z = 2.55..4.35m) + horizontal louvered transom bar (ref_14!)
    _add_curtain_wall(p_glz, (v26[0] + tx_se * L_se * 0.65, v26[1] + ty_se * L_se * 0.65), v23,
                      -0.45, 2.55, 4.18, 8, 2, normal_sign=1.0, frame_mat='silver', add_core=False)
    for uc in (0.68, 0.76, 0.86, 0.98):
        _cyl(p_shell, v26[0] + tx_se * L_se * uc + nx_se * 0.12, v26[1] + ty_se * L_se * uc + ny_se * 0.12, 0.32, 0.0, 4.35, 12, 'silver')
    # Sky-blue projecting corner canopy above East podium (ref_14!)
    _add_wall_box(p_louver, v26, v23, 0.35, 1.80, 4.15, 4.55, 'blue_tile', t0=0.84, t1=1.00)

    #   - Central & West Podium (u = 0.00..0.65): Open double-height colonnade (thick grey round columns + recessed ground glass!)
    #     Notice Zigzag Bridge connects seamlessly at u = 0.23..0.30!
    for uc in (0.04, 0.12, 0.21, 0.32, 0.42, 0.52, 0.61):
        _cyl(p_shell, v26[0] + tx_se * L_se * uc - nx_se * 0.15, v26[1] + ty_se * L_se * uc - ny_se * 0.15, 0.40, 0.0, 4.35, 14, 'silver')
    _add_curtain_wall(p_glz, v26, (v26[0] + tx_se * L_se * 0.65, v26[1] + ty_se * L_se * 0.65),
                      -1.15, 0.05, 4.35, 14, 2, normal_sign=1.0, frame_mat='silver', add_core=False)

    # The bridge lands at V25..V24. Continue its full mouth to the setback
    # glazing rather than allowing a continuous guest balcony across the opening.
    p_balc.prism([v25, v24, (v24[0] - nx_se * 1.29, v24[1] - ny_se * 1.29),
                  (v25[0] - nx_se * 1.29, v25[1] - ny_se * 1.29)],
                 BRIDGE_DECK_Z - 0.27, BRIDGE_DECK_Z + 0.05, 'granite_curb')
    for a in (v25, v24):
        p_balc.rod((*a, 4.50), (*a, 5.55), 0.10, 'steel', 8)
        p_balc.wall(a, (a[0]-nx_se*1.16, a[1]-ny_se*1.16), 5.49, 5.55, 0.06, 'steel')

    # Floors 2–7 Balconies (Z = 4.35..24.85m, 6 balcony levels = 7 floors total!)
    # Bays 0..9 (u = 0.00..0.64): 10 rhythmic balcony bays
    # Glass Atrium / Stair Bay (u = 0.64..0.74): Protruding full-height sloped-top glass bay (sat_esri_z19 & ref_14!)
    # Bays 10..13 (u = 0.74..0.99): 4 rhythmic balcony bays
    bay_ranges = []
    for i in range(10):
        bay_ranges.append((0.005 + i * 0.063, 0.005 + (i + 1) * 0.063))
    for i in range(4):
        bay_ranges.append((0.742 + i * 0.062, 0.742 + (i + 1) * 0.062))

    # Continuous projecting white horizontal floor slab ledges across all floors 2..7
    for fl_z in HOTEL_FL[1:]:
        _add_wall_box(p_balc, v26, v23, -0.35, 2.05, fl_z - 0.14, fl_z + 0.14, 'white_wall', t0=0.0, t1=1.0)

    # Recessed guestroom balcony sliding doors (all floors 2..7)
    for fi in range(1, 7):
        z0, z1 = HOTEL_FL[fi] + 0.14, HOTEL_FL[fi + 1] - 0.14
        _add_curtain_wall(p_glz, v26, v23, -1.15, z0, z1, 28, 1, normal_sign=1.0,
                          frame_mat='silver', glass_mat='glazing', add_core=False)

    # Sky-blue vertical fin piers + split solid-white / clear-glass balcony balustrades (signature detail from ref_14!)
    pier_us = sorted({u for pair in bay_ranges for u in pair})
    for pu in pier_us:
        px = v26[0] + tx_se * L_se * pu - nx_se * 0.25
        py = v26[1] + ty_se * L_se * pu - ny_se * 0.25
        p_louver.box((px, py, 0.5 * (HOTEL_FL[1] + HOTEL_FL[-1])), (0.42, 1.85, HOTEL_FL[-1] - HOTEL_FL[1]), 'blue_tile', a=ang_se)

    for b0, b1 in bay_ranges:
        bm = 0.5 * (b0 + b1)
        for fi in range(1, 7):
            if fi == 1 and 0.22 <= bm <= 0.31:
                continue
            zb = HOTEL_FL[fi] + 0.14
            # Left half: crisp solid white balcony parapet panel (0.98m high)
            _add_wall_box(p_balc, v26, v23, 0.58, 0.16, zb, zb + 0.98, 'white_wall', t0=b0 + 0.004, t1=bm - 0.002)
            # Right half: recessed transparent glass railing + stainless handrail
            _add_wall_box(p_glz, v26, v23, 0.56, 0.04, zb + 0.08, zb + 0.96, 'glazing', t0=bm + 0.002, t1=b1 - 0.004)
            _add_wall_box(p_balc, v26, v23, 0.58, 0.07, zb + 0.96, zb + 1.04, 'silver', t0=bm, t1=b1 - 0.003)

    # Protruding 2-Bay Glass Atrium / Staircase Tower at u = 0.64..0.74 (Z = 4.35..28.4m, gabled skylight crown matching sat_esri_z19 & ref_14!)
    pa_at = (v26[0] + tx_se * L_se * 0.64, v26[1] + ty_se * L_se * 0.64)
    pb_at = (v26[0] + tx_se * L_se * 0.74, v26[1] + ty_se * L_se * 0.74)
    _add_wall_box(p_shell, v26, v23, 0.10, 2.55, 4.35, 26.55, 'white_wall', t0=0.635, t1=0.650)
    _add_wall_box(p_shell, v26, v23, 0.10, 2.55, 4.35, 26.55, 'white_wall', t0=0.730, t1=0.745)
    _add_wall_box(p_shell, v26, v23, 0.10, 2.65, 26.15, 26.65, 'white_wall', t0=0.635, t1=0.745)
    _add_curtain_wall(p_glz, pa_at, pb_at, 1.32, 4.35, 26.15, 4, 14, normal_sign=1.0,
                      frame_mat='silver', glass_mat='glazing', core_mat='core', spider=True)
    # Sculptural pitched/sloped skylight roof over the protruding central atrium (sat_esri_z19!)
    atr_p0 = (v26[0] + tx_se * L_se * 0.635 + nx_se * 1.40, v26[1] + ty_se * L_se * 0.635 + ny_se * 1.40)
    atr_p1 = (v26[0] + tx_se * L_se * 0.745 + nx_se * 1.40, v26[1] + ty_se * L_se * 0.745 + ny_se * 1.40)
    atr_p2 = (v26[0] + tx_se * L_se * 0.745 - nx_se * 9.50, v26[1] + ty_se * L_se * 0.745 - ny_se * 9.50)
    atr_p3 = (v26[0] + tx_se * L_se * 0.635 - nx_se * 9.50, v26[1] + ty_se * L_se * 0.635 - ny_se * 9.50)
    atr_ring = _ensure_ccw([atr_p0, atr_p1, atr_p2, atr_p3])
    # Slopes upward toward the north ridge (+2.2m)
    def atr_z(pt):
        d = (pt[0] - atr_p0[0]) * (-nx_se) + (pt[1] - atr_p0[1]) * (-ny_se)
        return 26.65 + min(2.05, max(0.0, d * 0.21))
    # Sloping glazing with a folded dark perimeter, split ridge and cross-bracing.
    p_roof.prism(atr_ring, 25.40, [atr_z(pt) - 0.10 for pt in atr_ring], 'roof_slate')
    def skylight(u, v):
        point = (atr_p0[0] + u * (atr_p1[0] - atr_p0[0]) + v * (atr_p3[0] - atr_p0[0]),
                 atr_p0[1] + u * (atr_p1[1] - atr_p0[1]) + v * (atr_p3[1] - atr_p0[1]))
        return (*point, 26.65 + v * 2.05)
    for j in range(3):
        v0, v1 = j / 3, (j + 1) / 3
        pts = [skylight(u, v) for u, v in ((0, v0), (1, v0), (1, v1), (0, v1))]
        p_roof.prism([p[:2] for p in pts], [p[2] - 0.10 for p in pts],
                     [p[2] for p in pts], 'neck')
        p_roof.rod(skylight(j % 2, v0), skylight(1 - j % 2, v1), 0.21, 'metal')
    for v in (0, 1/3, 2/3, 1):
        p_roof.rod(skylight(0, v), skylight(1, v), 0.20, 'silver')
    for u in (0, 1):
        p_roof.rod(skylight(u, 0), skylight(u, 1), 0.33, 'white_wall')

    # --- B. SW ANGLED TERRACOTTA-LOUVER WING (v27 -> v26, 25.89m, ref_10_ssw_hotel_and_pavilion.png!) ---
    L_sw, ang_sw, (tx_sw, ty_sw), (nx_sw, ny_sw) = _seg_frame(v27, v26)  # outward normal points SE (+1.0)!
    # 1F Podium: white base + ribbon glass + round grey columns (Z = 0.0..4.35m)
    _add_wall_box(p_shell, v27, v26, -0.35, 1.25, 0.0, 1.85, 'white_wall', t0=0.0, t1=0.98)
    _add_curtain_wall(p_glz, v27, v26, -0.45, 1.85, 4.25, 12, 2, normal_sign=1.0, frame_mat='silver', add_core=False)
    for uc in (0.04, 0.22, 0.42, 0.62, 0.82, 0.96):
        _cyl(p_shell, v27[0] + tx_sw * L_sw * uc + nx_sw * 0.10, v27[1] + ty_sw * L_sw * uc + ny_sw * 0.10, 0.34, 0.0, 4.35, 12, 'silver')
    # Sky-blue horizontal trim band & SW vertical corner blue trim (ref_10!)
    _add_wall_box(p_louver, v27, v26, 0.25, 0.45, 4.18, 4.55, 'blue_tile', t0=0.0, t1=0.99)
    _add_wall_box(p_louver, v27, v26, 0.15, 0.65, 4.35, HOTEL_FL[-1], 'blue_tile', t0=0.00, t1=0.032)

    # Floors 2–7 (5 bays of 4-pane recessed windows alternating with TERRACOTTA-RED horizontal wood-slat louver columns!)
    for fl_z in HOTEL_FL[1:]:
        _add_wall_box(p_balc, v27, v26, -0.05, 1.35, fl_z - 0.15, fl_z + 0.15, 'white_wall', t0=0.0, t1=1.0)
    n_sw_bays = 5
    for bi in range(n_sw_bays):
        u0 = 0.035 + bi * 0.190
        u_louver_end = u0 + 0.068
        u1 = u0 + 0.190
        # Recessed window in u_louver_end..u1 across floors 2..7
        pw0 = (v27[0] + tx_sw * L_sw * u_louver_end, v27[1] + ty_sw * L_sw * u_louver_end)
        pw1 = (v27[0] + tx_sw * L_sw * (u1 - 0.008), v27[1] + ty_sw * L_sw * (u1 - 0.008))
        for fi in range(1, 7):
            _add_curtain_wall(p_glz, pw0, pw1, -0.35, HOTEL_FL[fi] + 0.15, HOTEL_FL[fi + 1] - 0.15, 3, 2,
                              normal_sign=1.0, frame_mat='silver', add_core=False)
        # Terracotta-red horizontal slatted louver shutter stack (u0..u_louver_end)
        _add_wall_box(p_louver, v27, v26, -0.15, 0.55, 4.35, HOTEL_FL[-1], 'core', t0=u0, t1=u_louver_end)
        for fi in range(1, 7):
            z0, z1 = HOTEL_FL[fi] + 0.22, HOTEL_FL[fi + 1] - 0.22
            for si in range(7):
                zs = z0 + (z1 - z0) * (si + 0.5) / 7.0
                _add_wall_box(p_louver, v27, v26, 0.22, 0.34, zs - 0.075, zs + 0.075, 'terra_louver', t0=u0 + 0.003, t1=u_louver_end - 0.003)
        # Crisp white framing mullions around louver bay
        _add_wall_box(p_balc, v27, v26, 0.12, 0.55, 4.35, HOTEL_FL[-1], 'white_wall', t0=u0 - 0.006, t1=u0 + 0.004)
        _add_wall_box(p_balc, v27, v26, 0.12, 0.55, 4.35, HOTEL_FL[-1], 'white_wall', t0=u_louver_end - 0.004, t1=u_louver_end + 0.006)

    # --- C. SW BLANK CURVED WHITE GABLE END (v00 -> v27, S58 & ref_10!) ---
    # Note: v00->v27 goes SE (-45.6 deg), so right-hand normal (+ty, -tx) points SW (OUTWARD)!
    L_gb, ang_gb, (tx_gb, ty_gb), (nx_gb, ny_gb) = _seg_frame(v00, v27)
    _add_wall_box(p_shell, v00, v27, -0.45, 1.35, 0.0, HOTEL_PARAPET_Z, 'white_wall', t0=0.0, t1=1.0)
    # Full-height vertical terracotta-red horizontal louver stairwell column near west edge (u = 0.72..0.88, S58 & ref_10!)
    _add_wall_box(p_louver, v00, v27, 0.18, 0.25, 0.25, HOTEL_FL[-1] - 0.4, 'core', t0=0.72, t1=0.88)
    for fi in range(7):
        z0 = HOTEL_FL[fi] + 0.30
        z1 = HOTEL_FL[fi + 1] - 0.35
        for si in range(7):
            zs = z0 + (z1 - z0) * (si + 0.5) / 7.0
            _add_wall_box(p_louver, v00, v27, 0.28, 0.22, zs - 0.075, zs + 0.075, 'terra_louver', t0=0.73, t1=0.87)
    # 4 tiny square attic vents near top of SW gable (S58!)
    for vi in range(4):
        uu = 0.28 + vi * 0.085
        px = v00[0] + tx_gb * L_gb * uu + nx_gb * 0.24
        py = v00[1] + ty_gb * L_gb * uu + ny_gb * 0.24
        p_shell.box((px, py, 23.60), (0.34, 0.12, 0.34), 'reveal', a=ang_gb)

    # --- D. NE EAST HOTEL FACADE (v21 -> v22, behind Maroon Stele, ref_04 & ref_stele_8k_S21!) ---
    # v21->v22 goes ENE (+10.6 deg), so LEFT-hand normal (-ty, tx) points NNW (OUTWARD)! -> normal_sign = -1.0
    L_ne, ang_ne, (tx_ne, ty_ne), _ = _seg_frame(v21, v22)
    ns_ne = -1.0
    # 1F Ground Wall (Z = 0.0..4.35m): Sky-blue mosaic tile wall with 6 projecting white horizontal stripe bands!
    _add_wall_box(p_louver, v21, v22, -0.35, 1.35, 0.0, 4.35, 'blue_tile', t0=0.0, t1=1.0, normal_sign=ns_ne)
    for stripe_i in range(6):
        zs = 0.55 + stripe_i * 0.65
        _add_wall_box(p_shell, v21, v22, 0.36, 0.16, zs - 0.07, zs + 0.07, 'white_wall', t0=0.0, t1=1.0, normal_sign=ns_ne)
    # Floors 2–7: Continuous projecting white floor slab ledges
    for fl_z in HOTEL_FL[1:]:
        _add_wall_box(p_balc, v21, v22, -0.05, 1.45, fl_z - 0.15, fl_z + 0.15, 'white_wall', t0=0.0, t1=1.0, normal_sign=ns_ne)
    # Sky-blue mosaic tile bay adjacent to Glass Elevator Tower (u = 0.00..0.16, ref_04!)
    _add_wall_box(p_louver, v21, v22, -0.25, 1.25, 4.35, HOTEL_FL[-1], 'blue_tile', t0=0.00, t1=0.16, normal_sign=ns_ne)
    # 3 bays of wide windows + terracotta-red horizontal wood-slat louver columns (u = 0.16..1.00, ref_04!)
    for bi in range(3):
        u0 = 0.16 + bi * 0.28
        u_lv = u0 + 0.075
        u1 = u0 + 0.28
        # Terracotta louver stack
        _add_wall_box(p_louver, v21, v22, -0.20, 0.55, 4.35, HOTEL_FL[-1], 'core', t0=u0, t1=u_lv, normal_sign=ns_ne)
        for fi in range(1, 7):
            z0, z1 = HOTEL_FL[fi] + 0.22, HOTEL_FL[fi + 1] - 0.22
            for si in range(7):
                zs = z0 + (z1 - z0) * (si + 0.5) / 7.0
                _add_wall_box(p_louver, v21, v22, 0.18, 0.34, zs - 0.075, zs + 0.075, 'terra_louver',
                              t0=u0 + 0.004, t1=u_lv - 0.004, normal_sign=ns_ne)
        # Wide multi-pane window
        pw0 = (v21[0] + tx_ne * L_ne * u_lv, v21[1] + ty_ne * L_ne * u_lv)
        pw1 = (v21[0] + tx_ne * L_ne * (u1 - 0.008), v21[1] + ty_ne * L_ne * (u1 - 0.008))
        for fi in range(1, 7):
            _add_curtain_wall(p_glz, pw0, pw1, -0.35, HOTEL_FL[fi] + 0.15, HOTEL_FL[fi + 1] - 0.15, 4, 2,
                              normal_sign=ns_ne, frame_mat='silver', add_core=False)

    # --- E. EAST SCULPTURAL CURVED WHITE & SKY-BLUE GABLE FIN (v22 -> v23, ref_15_east_gable_fin.png / S32!) ---
    # v22->v23 goes SE (-47.4 deg), so LEFT-hand normal (-ty, tx) points NE-ENE (OUTWARD)! -> normal_sign = -1.0
    _add_wall_box(p_shell, v22, v23, -0.45, 1.40, 0.0, HOTEL_PARAPET_Z + 0.35, 'white_wall', t0=0.0, t1=1.0, normal_sign=-1.0)
    # Recessed sky-blue mosaic vertical panel + stepped sculptural white fin piers & curved top blade (S32!)
    _add_wall_box(p_louver, v22, v23, 0.28, 0.24, 0.25, HOTEL_FL[-1] - 0.2, 'blue_tile', t0=0.14, t1=0.68, normal_sign=-1.0)
    _add_wall_box(p_shell, v22, v23, 0.45, 0.62, 0.0, HOTEL_PARAPET_Z + 0.65, 'white_wall', t0=0.00, t1=0.14, normal_sign=-1.0)
    _add_wall_box(p_shell, v22, v23, 0.45, 0.62, 0.0, HOTEL_PARAPET_Z + 0.65, 'white_wall', t0=0.68, t1=0.82, normal_sign=-1.0)
    _add_wall_box(p_shell, v22, v23, 0.48, 0.72, HOTEL_PARAPET_Z - 0.15, HOTEL_PARAPET_Z + 0.65, 'white_wall', t0=0.00, t1=0.82, normal_sign=-1.0)

    # --- F. NORTHWEST-FACING UPPER HOTEL FACADE (above 2F podium, p_mid_n -> p_bend_nw -> v00, visible in ref_01 & S87!) ---
    # p_mid_n->p_bend_nw goes WSW, so right-hand normal (+ty, -tx) points NNW (OUTWARD)! -> normal_sign = +1.0
    for pa_u, pb_u, nb in ((p_mid_n, p_bend_nw, 7), (p_bend_nw, v00, 5)):
        Lu, angu, (txu, tyu), _ = _seg_frame(pa_u, pb_u)
        for fl_z in HOTEL_FL[3:]:
            _add_wall_box(p_balc, pa_u, pb_u, -0.15, 1.30, fl_z - 0.14, fl_z + 0.14, 'white_wall', t0=0.0, t1=1.0)
        for bi in range(nb):
            u0 = bi / nb
            u_lv = u0 + 0.28 / nb
            u1 = (bi + 1) / nb
            for fi in range(3, 7):
                z0, z1 = HOTEL_FL[fi] + 0.15, HOTEL_FL[fi + 1] - 0.15
                pw0 = (pa_u[0] + txu * Lu * u_lv, pa_u[1] + tyu * Lu * u_lv)
                pw1 = (pa_u[0] + txu * Lu * (u1 - 0.01), pa_u[1] + tyu * Lu * (u1 - 0.01))
                _add_curtain_wall(p_glz, pw0, pw1, -0.45, z0, z1, 3, 2, normal_sign=1.0, frame_mat='silver', add_core=False)
                for si in range(6):
                    zs = z0 + (z1 - z0) * (si + 0.5) / 6.0
                    _add_wall_box(p_louver, pa_u, pb_u, 0.05, 0.30, zs - 0.07, zs + 0.07, 'terra_louver', t0=u0 + 0.005, t1=u_lv - 0.005)

    # --- G. ICONIC 8-STORY TWIN-BAY CURVED GLASS ELEVATOR TOWER (V18..V19..V20..V21, Z = 0..29.2m, ref_04 & ref_01!) ---
    # Front face v19 -> v20 (8.29m wide, facing NE +45 deg -> left-hand normal (-ty, tx) points NE!)
    L_el, ang_el, (tx_el, ty_el), (rnx_el, rny_el) = _seg_frame(v19, v20)
    enx, eny = -ty_el, tx_el  # outward NE!
    # Main white architectural shaft behind the curved glass shafts (v18-v19-v20-v21)
    elev_box = _ensure_ccw([v18, v19, v20, v21])
    p_elev.prism(elev_box, 0.0, ELEV_TOP_Z - 0.65, 'white_wall')
    # Sweeping curved crown cap projecting slightly over the twin curved glass shafts (Z = 28.55..29.20m)
    _add_wall_box(p_elev, v19, v20, 0.65, 3.20, ELEV_TOP_Z - 0.65, ELEV_TOP_Z, 'white_wall', t0=-0.02, t1=1.02, normal_sign=-1.0)
    p_elev.prism(_offset_in(elev_box, 0.34), 28.55, 28.62, 'roof_slate')
    _ring_solid(p_elev, elev_box, _offset_in(elev_box, 0.34), 28.55, 28.95, 'white_wall')
    for i in range(5):
        _add_wall_box(p_elev, v19, v20, 2.27, 0.09, 28.58 + i * 0.12, 28.63 + i * 0.12,
                      'silver', normal_sign=-1.0)
    # Z-braced service roof visible behind the projecting elevator cap in #163.
    def cap_pt(t, d):
        return (v19[0] + tx_el * L_el * t - enx * d,
                v19[1] + ty_el * L_el * t - eny * d, 28.89)
    for j in range(3):
        p_elev.rod(cap_pt(0.08, 1.1 + j * 2.0), cap_pt(0.92, 1.1 + j * 2.0), 0.20, 'metal')
        if j < 2:
            p_elev.rod(cap_pt(0.08, 1.1 + j * 2.0), cap_pt(0.92, 3.1 + j * 2.0), 0.18, 'metal')
    # Flanking sculptural white side fins framing the twin curved glass elevator shafts
    for t0, t1 in ((0.00, 0.14), (0.86, 1.00)):
        _add_wall_box(p_elev, v19, v20, 0.35, 2.20, 0.0, ELEV_TOP_Z, 'white_wall', t0=t0, t1=t1, normal_sign=-1.0)

    # TWO protruding semicircular/curved spider-glass elevator shafts (left shaft u=0.31, right shaft u=0.69)!
    shaft_r = 1.48
    for u_sh in (0.31, 0.69):
        scx = v19[0] + tx_el * L_el * u_sh + enx * 0.15
        scy = v19[1] + ty_el * L_el * u_sh + eny * 0.15
        a_center = math.degrees(math.atan2(eny, enx))
        # Dark elevator hoistway core + metallic elevator drum car inside
        _arc_band(p_elev, scx, scy, 0.15, shaft_r - 0.55, a_center - 82, a_center + 82, 0.0, ELEV_TOP_Z - 0.85, 12, 'core')
        _arc_band(p_elev, scx, scy, shaft_r - 0.52, shaft_r - 0.32, a_center - 75, a_center + 75, 0.35, 5.20, 12, 'silver')
        # Outer curved glass shell
        _arc_band(p_glz, scx, scy, shaft_r - 0.05, shaft_r, a_center - 85, a_center + 85, 0.20, ELEV_TOP_Z - 0.68, 16, 'glazing')
        # Vertical stainless structural mullions & horizontal spider rings every 2.2m
        for da in (-72, -36, 0, 36, 72):
            aa = math.radians(a_center + da)
            p_elev.box((scx + (shaft_r + 0.04) * math.cos(aa), scy + (shaft_r + 0.04) * math.sin(aa), 0.5 * (ELEV_TOP_Z - 0.65)),
                       (0.08, 0.06, ELEV_TOP_Z - 0.85), 'steel', a=aa)
        for rz in range(1, 13):
            zz = rz * 2.25
            if zz < ELEV_TOP_Z - 0.9:
                _arc_band(p_elev, scx, scy, shaft_r + 0.01, shaft_r + 0.09, a_center - 82, a_center + 82, zz - 0.035, zz + 0.035, 14, 'steel')
                # Stainless 4-arm spider-fitting nodes on front of curved glass shafts (ref_04!)
                for da in (-48, 0, 48):
                    aa = math.radians(a_center + da)
                    p_elev.box((scx + (shaft_r + 0.10) * math.cos(aa), scy + (shaft_r + 0.10) * math.sin(aa), zz),
                               (0.08, 0.24, 0.24), 'steel', a=aa)
        # Ground-level horizontal stainless safety rail cage around elevator base (Z = 0.35..2.45m, ref_04!)
        for gz in (0.45, 0.95, 1.45, 1.95, 2.45):
            _arc_band(p_elev, scx, scy, shaft_r + 0.18, shaft_r + 0.24, a_center - 86, a_center + 86, gz - 0.025, gz + 0.025, 14, 'steel')

    # V112: solid shaft has no cutout. Keep glass +20..60 mm outside finish.
    # Stacked stairwell windows on the NW side of the elevator tower (v18 -> v19, visible in ref_01!)
    L_es, ang_es, (tx_es, ty_es), _ = _seg_frame(v18, v19)
    # v18->v19 goes NE (+44.5 deg), so LEFT-hand normal (-ty, tx) points NW (OUTWARD toward lobby)!
    for fi in range(3, 8):
        z0 = HOTEL_FL[min(fi, 7)] - 2.60 if fi < 7 else 25.10
        z1 = z0 + 2.15
        pw0 = (v18[0] + tx_es * L_es * 0.42, v18[1] + ty_es * L_es * 0.42)
        pw1 = (v18[0] + tx_es * L_es * 0.82, v18[1] + ty_es * L_es * 0.82)
        _add_curtain_wall(p_glz, pw0, pw1, 0.10, z0, z1, 3, 2, normal_sign=-1.0, frame_mat='silver', add_core=False)

    _tag(p_shell.finish(bevel=0.018), SURVEY_OSM)
    _tag(p_balc.finish(bevel=0.014), SURVEY_SV)
    _tag(p_louver.finish(bevel=0.010), SURVEY_SV)
    _tag(p_glz.finish(bevel=0.0), SURVEY_SV)
    _tag(p_elev.finish(bevel=0.014), SURVEY_SV)
    _tag(p_roof.finish(bevel=0.015), SURVEY_ROOF)


# ==============================================================================
# 5. SOUTH POND ELEVATED STILT PAVILION (way_412580216, Z = 7.95m)
# ==============================================================================
def build_south_pavilion(model):
    p_pav = model.part('LP4_South_Pavilion_Shell')
    p_glz = model.part('LP4_South_Pavilion_Glazing')
    p_pond = model.part('LP4_South_Reflecting_Pond')

    osm_loc = _ensure_ccw([loc(*p) for p in OSM_216_B])
    # Smooth 88-vertex Catmull-Rom loop passing right through all 22 OSM vertices!
    smooth = _catmull_rom_closed(osm_loc, subdiv=4)

    # --- Reflecting Lotus Pond surrounding & passing beneath Pavilion + Zigzag Bridge (ref_12 & ref_13!) ---
    # Naturalistic curved pond polygon wrapping the East/North/SE/South sides of Pavilion and under the Zigzag Bridge
    pond_pts_b = [
        (-224.0, 125.0), (-218.0, 134.0), (-210.5, 139.0), (-198.0, 141.0),
        (-193.0, 133.5), (-193.5, 123.0), (-197.5, 117.5), (-205.5, 113.5),
        (-213.5, 105.0), (-223.5, 106.0), (-227.5, 114.5), (-226.5, 121.0),
    ]
    pond_smooth = _catmull_rom_closed(_ensure_ccw([loc(*p) for p in pond_pts_b]), subdiv=4)
    pond_outer = _offset_out(pond_smooth, 0.52)
    # Pond basin floor + dark reflective water + cobblestone curb rim
    p_pond.prism(pond_smooth, -0.55, -0.35, 'basin')
    p_pond.prism(pond_smooth, -0.35, POND_WATER_Z, 'pond_water')
    _ring_solid(p_pond, pond_outer, pond_smooth, -0.45, 0.16, 'cobble')

    # --- Ground Waterfront Open-Air Deck & Low White Stone Benches (Z = -0.30..1.12m, ref_12 & ref_13!) ---
    deck_loop = _offset_in(smooth, 0.42)
    p_pav.prism(deck_loop, -0.35, PAV_BASE_Z, 'granite_curb')
    # Low white stone waterfront parapet/benches along deck perimeter (bench seat + top rail with open gap underneath!)
    bench_out = _offset_in(deck_loop, 0.05)
    bench_in = _offset_in(deck_loop, 0.52)
    _ring_solid(p_pav, bench_out, bench_in, PAV_BASE_Z, PAV_BASE_Z + 0.12, 'white_wall')
    _ring_solid(p_pav, bench_out, bench_in, PAV_BASE_Z + 0.42, PAV_BASE_Z + 0.56, 'white_wall')
    # Bench support blocks around perimeter
    for i in range(0, len(bench_out), 4):
        p_out = bench_out[i]
        p_in = bench_in[i]
        mx, my = 0.5 * (p_out[0] + p_in[0]), 0.5 * (p_out[1] + p_in[1])
        p_pav.box((mx, my, PAV_BASE_Z + 0.27), (0.35, 0.35, 0.30), 'white_wall')

    # --- 10 Thick White Cylindrical Stilt Columns (r = 0.44m, Z = -0.30..3.75m, ref_11, ref_12, ref_13!) ---
    # Placed cleanly along the perimeter of both lobes (West Large Lobe: 6 cols, East Small Lobe: 4 cols)
    col_indices = [0, 7, 14, 21, 28, 36, 44, 53, 63, 76]
    col_ring = _offset_in(smooth, 0.95)
    for idx in col_indices:
        cx_c, cy_c = col_ring[idx % len(col_ring)]
        _cyl(p_pav, cx_c, cy_c, 0.44, -0.30, PAV_SOFFIT_Z + 0.08, 16, 'white_wall')

    # --- Floating 2F Twin-Lobe White-Fascia & 360-Deg Curved Glass Pavilion (Z = 3.75..7.95m) ---
    # Dark waffle-grid underside soffit (Z = 3.64..3.85m, ref_12_sse_pavilion_bridge_hotel.png!)
    soffit_in = _offset_in(smooth, 0.18)
    p_pav.prism(soffit_in, PAV_SOFFIT_Z - 0.05, PAV_SOFFIT_Z + 0.10, 'dark_soffit')
    # Waffle ceiling grid ribs under the Pavilion overhangs (strictly inside both lobes)
    for k_rib in range(-8, 9):
        # X-ribs clipped cleanly to West Lobe (center (-6.64, -48.94), R=7.6m) & East Lobe (center (+8.63, -39.70), R=3.8m)
        for lcx, lcy, lr in [(-6.64, -48.94, 7.6), (8.63, -39.70, 3.8)]:
            off = k_rib * 1.10
            if abs(off) < lr - 0.45:
                half_c = math.sqrt(lr * lr - off * off)
                p_pav.box((lcx + off, lcy, PAV_SOFFIT_Z - 0.07), (0.09, 2 * half_c, 0.10), 'dark_soffit')
                p_pav.box((lcx, lcy + off, PAV_SOFFIT_Z - 0.07), (2 * half_c, 0.09, 0.10), 'dark_soffit')
    # Crisp thick white curved lower belly fascia (Z = 3.75..4.65m)
    p_pav.prism(smooth, PAV_SOFFIT_Z, PAV_SILL_Z, 'white_wall')

    # 360-deg Curved Greenish-Grey Glass Curtain Wall (Z = 4.65..7.05m)
    glass_out = _offset_in(smooth, 0.16)
    glass_in = _offset_in(smooth, 0.24)
    core_in = _offset_in(smooth, 1.05)
    p_pav.prism(core_in, PAV_SILL_Z, PAV_HEAD_Z, 'core')
    _ring_solid(p_glz, glass_out, glass_in, PAV_SILL_Z, PAV_HEAD_Z, 'pav_glass')
    # Green-grey vertical aluminum mullions, casement sub-frames & mid transom around entire twin-lobe perimeter (ref_10 & ref_11!)
    n_sm = len(glass_out)
    for i in range(0, n_sm, 2):
        p0 = glass_out[i]
        p1 = glass_out[(i + 1) % n_sm]
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        p_glz.box((p0[0], p0[1], 0.5 * (PAV_SILL_Z + PAV_HEAD_Z)), (0.10, 0.15, PAV_HEAD_Z - PAV_SILL_Z), 'mullion_green', a=a)
        # Operable casement sub-frame every 4th bay (ref_10 & ref_11!)
        if i % 4 == 0:
            pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
            p_glz.box((pm[0], pm[1], 5.65), (0.85, 0.16, 0.08), 'mullion_green', a=a)
            p_glz.box((pm[0], pm[1], 6.45), (0.85, 0.16, 0.08), 'mullion_green', a=a)
    _ring_solid(p_glz, _offset_in(smooth, 0.10), _offset_in(smooth, 0.22), 5.82, 5.91, 'mullion_green')
    _ring_solid(p_glz, _offset_in(smooth, 0.10), _offset_in(smooth, 0.22), PAV_HEAD_Z - 0.09, PAV_HEAD_Z, 'mullion_green')

    # Crisp white curved upper roof fascia & parapet (Z = 7.05..7.95m) + recessed roof deck + stainless safety rail!
    p_pav.prism(smooth, PAV_HEAD_Z, PAV_TOP_Z - 0.25, 'white_wall')
    _ring_solid(p_pav, smooth, _offset_in(smooth, 0.45), PAV_TOP_Z - 0.25, PAV_TOP_Z, 'white_wall')
    p_pav.prism(_offset_in(smooth, 0.45), PAV_TOP_Z - 0.32, PAV_TOP_Z - 0.18, 'roof_slate')
    for j in range(3):
        xx, yy = loc(-215.4 + j * 1.14, 121.70)
        p_pav.box((xx, yy, 8.10), (0.96, 0.94, 0.66), 'white_wall')
        _cyl(p_pav, xx, yy, 0.33, 8.43, 8.49, 16, 'reveal')
    p_pav.box((*loc(-220.0, 114.10), 7.86), (0.86, 0.84, 0.18), 'limestone')
    # Slim stainless rooftop handrail ring (visible on top of Pavilion in ref_10!)
    rail_out = _offset_in(smooth, 0.18)
    rail_in = _offset_in(smooth, 0.24)
    _ring_solid(p_pav, rail_out, rail_in, PAV_TOP_Z + 0.55, PAV_TOP_Z + 0.61, 'steel')
    _ring_solid(p_pav, rail_out, rail_in, PAV_TOP_Z + 0.28, PAV_TOP_Z + 0.33, 'steel')
    for i in range(0, len(rail_out), 4):
        rx, ry = rail_out[i]
        p_pav.box((rx, ry, PAV_TOP_Z + 0.30), (0.05, 0.05, 0.62), 'steel')

    _tag(p_pav.finish(bevel=0.015), SURVEY_OSM)
    _tag(p_glz.finish(bevel=0.0), SURVEY_SV)
    _tag(p_pond.finish(bevel=0.012), SURVEY_SV)


# ==============================================================================
# 6. ELEVATED ZIGZAG SKYBRIDGE (way_412580217, Z = 4.45m deck / 5.55m rail)
# ==============================================================================
def build_zigzag_bridge(model):
    p_br = model.part('LP4_Zigzag_Bridge')
    p_rl = model.part('LP4_Zigzag_Bridge_Rails')

    pts = _ensure_ccw([loc(*p) for p in OSM_217_B])
    # Main elevated concrete walkway slab + thick white fascia beams (Z = 3.75..4.45m, exact OSM footprint!)
    p_br.prism(pts, BRIDGE_SOFFIT_Z + 0.08, BRIDGE_DECK_Z, 'white_wall')
    # Dark underside soffit slightly inset
    p_br.prism(_offset_in(pts, 0.12), BRIDGE_SOFFIT_Z, BRIDGE_SOFFIT_Z + 0.10, 'dark_soffit')
    # Paved granite top walkway deck
    p_br.prism(_offset_in(pts, 0.22), BRIDGE_DECK_Z, BRIDGE_DECK_Z + 0.05, 'granite_curb')

    # Crisp white square stilt columns supporting the zigzag skybridge at every bend (Z = -0.35..3.78m, ref_13!)
    # Pairs of columns placed inset 0.35m from outer vertices of the zigzag bends
    col_pts = _offset_in(pts, 0.40)
    for i, (cx_b, cy_b) in enumerate(col_pts):
        # Place columns at structural bend nodes (skip ultra-short end splice vertices)
        p_prev = col_pts[(i - 1) % len(col_pts)]
        if math.hypot(cx_b - p_prev[0], cy_b - p_prev[1]) > 1.35:
            p_br.box((cx_b, cy_b, 0.5 * (-0.35 + BRIDGE_SOFFIT_Z + 0.08)), (0.44, 0.44, BRIDGE_SOFFIT_Z + 0.43), 'white_wall', a=math.radians(43.0))

    # Seamless 2F bridge-to-hotel transition apron (ties Zigzag Bridge deck cleanly into Hotel 2F slab at V24..V25!)
    v24_l = loc(*OSM_215_B[24])
    v25_l = loc(*OSM_215_B[25])
    _add_wall_box(p_br, v25_l, v24_l, -0.65, 1.85, BRIDGE_SOFFIT_Z + 0.08, BRIDGE_DECK_Z, 'white_wall', t0=-0.12, t1=1.12, normal_sign=1.0)

    # Flush expansion plates join the dark bridge paving at both thresholds.
    for a, b in ((OSM_217_B[15], OSM_217_B[0]), (OSM_217_B[7], OSM_217_B[8])):
        p_br.wall(loc(*a), loc(*b), BRIDGE_DECK_Z, BRIDGE_DECK_Z + 0.06, 0.48, 'zinc')

    # 3-Bar Horizontal Stainless Steel Railings along BOTH zigzag sides (skipping the 2 open ends connecting to Pavilion & Hotel!)
    # Open end 1: V07->V08 (Hotel connection); Open end 2: V15->V00 (Pavilion connection)
    # Build railings along side edges! Identify the two open end edges by checking endpoint proximity to Pavilion & Hotel
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        L_e = math.hypot(b[0] - a[0], b[1] - a[1])
        if L_e < 0.5:
            continue
        # Skip the two connection mouths (south mouth near by~125, north mouth near by~143)
        mid_by = 0.5 * (a[1] + b[1]) + OY
        if (mid_by > 142.5 and abs(a[0] - b[0]) > 2.5) or (mid_by < 125.6 and abs(a[0] - b[0]) > 2.0):
            continue
        # Compute inward normal (left of CCW edge a->b)
        tx, ty = (b[0] - a[0]) / L_e, (b[1] - a[1]) / L_e
        inx, iny = -ty, tx
        p0 = (a[0] + inx * 0.14, a[1] + iny * 0.14)
        p1 = (b[0] + inx * 0.14, b[1] + iny * 0.14)
        # 3 horizontal stainless bars (Z = 4.82, 5.16, 5.52m)
        for rz in (4.82, 5.16, 5.52):
            p_rl.rod((p0[0], p0[1], rz), (p1[0], p1[1], rz), 0.048, 'steel', sides=8)
        # Vertical stainless stanchion posts every ~1.5m
        n_posts = max(1, int(round(L_e / 1.45)))
        for k in range(n_posts + 1):
            u = k / n_posts
            px = p0[0] + (p1[0] - p0[0]) * u
            py = p0[1] + (p1[1] - p0[1]) * u
            p_rl.rod((px, py, BRIDGE_DECK_Z), (px, py, 5.54), 0.055, 'steel', sides=8)

    _tag(p_br.finish(bevel=0.014), SURVEY_OSM)
    _tag(p_rl.finish(bevel=0.0), SURVEY_SV)


# ==============================================================================
# 7. EAST PLAZA MAROON GRANITE MONUMENT STELE 「林廣場學術交流中心」 & 2 SLOPED PLAQUES
# ==============================================================================
def build_monument_stele(model):
    p_st = model.part('LP4_Stele_Monument')
    p_tx = model.part('LP4_Stele_Calligraphy')

    sx, sy = STELE_C
    ang = STELE_ANG  # +10.6 deg: stele runs ENE-WSW parallel to V21->V22, front face faces NNW (+100.6 deg)!
    tx, ty = math.cos(ang), math.sin(ang)
    nx, ny = -ty, tx  # outward NNW facing the NE entrance plaza!

    # Note on left-to-right reading when standing in front of the stele looking SSW (-nx, -ny):
    # Viewer's RIGHT is (-tx, -ty) (West, toward Glass Elevator Tower); Viewer's LEFT is (+tx, +ty) (East)!
    # Let's double check ref_04_ene_hotel_rotunda_full.png & ref_stele_8k_S21_exact.png!
    # YES!! In ref_04, the Glass Elevator Tower is to the RIGHT of the stele, and '心' (last character) is RIGHT next to the Glass Elevator Tower,
    # while '林' (first character) is on the FAR LEFT (East side)!!
    # So Left-to-Right reading vector along the stele face is (-tx, -ty)!!
    rx, ry = -tx, -ty  # Reading direction (from '林' on East-left to '心' on West-right!)

    W = 7.20
    H = 1.56
    D = 0.54
    Z0 = 0.20

    # Recessed dark granite plinth base + planted curb border
    p_st.box((sx, sy, 0.11), (W + 0.30, D + 0.24, 0.22), 'granite_black', a=ang)
    # 4-panel polished deep maroon granite monolith (subtle 8mm vertical stone joints matching ref_stele_8k_S25!)
    p_st.box((sx, sy, Z0 + 0.5 * H), (W - 0.04, D - 0.06, H - 0.02), 'joint', a=ang)
    panel_ws = [0.65, 2.00, 2.05, 1.95, 0.55]
    # Center the 5 segments across [-W/2, +W/2]
    cur = -0.5 * W
    for pw in panel_ws:
        pm = cur + 0.5 * pw
        px = sx + rx * pm
        py = sy + ry * pm
        p_st.box((px, py, Z0 + 0.5 * H), (pw - 0.012, D, H), 'maroon_stele', a=ang)
        cur += pw

    # Recessed brushed-bronze lower strip along the bottom front face for the English subtitle (Z = 0.28..0.52m)
    p_st.box((sx + nx * (0.5 * D - 0.005), sy + ny * (0.5 * D - 0.005), Z0 + 0.16), (W - 0.04, 0.03, 0.22), 'bronze_strip', a=ang)

    # Load 8K-vectorized true calligraphy & English subtitle JSON
    mark = json.loads((Path(__file__).with_name('lin_plaza_inscription_v4.json')).read_text(encoding='utf-8'))

    def place_relief(data, center_u, center_z, height_m, depth_m, mat):
        # Local point (u, d, v) where u in [-aspect/2, aspect/2], d in [0, 1], v in [-0.5, 0.5]
        pts = []
        front_off = 0.5 * D
        for u, d, v in data['points']:
            lu = center_u + u * height_m
            ld = front_off + d * depth_m
            lz = center_z + v * height_m
            wx = sx + rx * lu + nx * ld
            wy = sy + ry * lu + ny * ld
            pts.append((wx, wy, lz))
        p_tx.solid(pts, data['faces'], mat)

    # Chinese calligraphy 「林廣場學術交流中心」 (aspect 6.57 -> height 0.86m -> width 5.65m across 7.20m slab!)
    place_relief(mark['calligraphy'], 0.0, Z0 + 0.94, 0.86, 0.038, 'gold_callig')
    # English subtitle 'LIN GUANGCHANG ACADEMIC COMMUNICATION CENTER' (aspect 41.49 -> height 0.115m -> width 4.77m)
    place_relief(mark['english'], 0.0, Z0 + 0.16, 0.115, 0.024, 'gold_sub')

    # --- Two Small Sloped Maroon Granite Commemorative Plaques (100% clear between Stele & Glass Elevator Tower, ref_04!) ---
    for p_off in (4.05, 4.92):
        px = sx + rx * p_off + nx * 0.65
        py = sy + ry * p_off + ny * 0.65
        # Grey granite pedestal
        p_st.box((px, py, 0.24), (0.74, 0.54, 0.48), 'granite_curb', a=ang)
        # Sloped maroon granite tablet wedge (lofted 4-point tilted prism facing NNW)
        w2, d2 = 0.39, 0.31
        bot_pts = [
            (px - rx*w2 - nx*d2, py - ry*w2 - ny*d2, 0.48),
            (px + rx*w2 - nx*d2, py + ry*w2 - ny*d2, 0.48),
            (px + rx*w2 + nx*d2, py + ry*w2 + ny*d2, 0.48),
            (px - rx*w2 + nx*d2, py - ry*w2 + ny*d2, 0.48),
        ]
        top_pts = [
            (px - rx*w2 - nx*d2, py - ry*w2 - ny*d2, 0.92),
            (px + rx*w2 - nx*d2, py + ry*w2 - ny*d2, 0.92),
            (px + rx*w2 + nx*d2, py + ry*w2 + ny*d2, 0.58),
            (px - rx*w2 + nx*d2, py - ry*w2 + ny*d2, 0.58),
        ]
        p_st.loft([bot_pts, top_pts], 'maroon_stele')

    # Curved planter bed & low granite curb wrapping behind/under Stele & plaques (ref_04!)
    p_st.box((sx + rx * 0.9, sy + ry * 0.9, 0.12), (10.6, 2.4, 0.24), 'hedge', a=ang)

    _tag(p_st.finish(bevel=0.008), SURVEY_SIGN)
    _tag(p_tx.finish(bevel=0.0), SURVEY_SIGN)


# ==============================================================================
# 8. SITE PLAZA PAVING & RADIAL GRANITE CONTEXT (trees omitted per V4 spec)
# ==============================================================================
def build_site_plaza(model):
    p_site = model.part('LP4_Site_Plaza')

    # Main NE/N/NW granite entrance plaza slab (Z = -0.14..-0.02m, staying clear NORTH of the reflecting pond!)
    plaza_b = [
        (-268.0, 144.0), (-232.0, 204.0), (-208.0, 212.0), (-174.0, 214.0),
        (-150.0, 187.0), (-148.0, 152.0), (-170.0, 138.0), (-190.0, 142.0),
        (-228.0, 140.0), (-248.0, 120.0),
    ]
    p_site.prism(_ensure_ccw([loc(*p) for p in plaza_b]), -0.14, -0.02, 'paving')

    # Orthogonal granite grid and two rows of three box hedges in #163 / #183.
    angle = math.pi / 4
    def forecourt(u, v):
        return (ROT_C[0] + (u + v) / math.sqrt(2), ROT_C[1] + (u - v) / math.sqrt(2))
    for i in range(37):
        u = 9.2 + i * 0.8
        p_site.wall(forecourt(u, -6), forecourt(u, 30), -0.02, -0.012,
                    0.30 if i % 6 == 0 else 0.016, 'cobble' if i % 6 == 0 else 'granite_curb')
    for i in range(46):
        v = -6 + i * 0.8
        p_site.wall(forecourt(9.2, v), forecourt(38, v), -0.02, -0.008,
                    0.30 if i % 6 == 0 else 0.016, 'cobble' if i % 6 == 0 else 'granite_curb')
    for v in (18.0, 25.2):
        for u in (22.4, 26.6, 30.8):
            xy = forecourt(u, v)
            p_site.box((*xy, 0.10), (3.04, 3.04, 0.24), 'granite_curb', a=angle)
            p_site.box((*xy, 0.48), (2.92, 2.92, 0.52), 'hedge', a=angle)
            p_site.box((*xy, 0.765), (0.96, 0.96, 0.05), 'limestone', a=angle)

    for u in (12.4, 17.2, 22.0, 26.8, 31.6):
        for v in (11.6, 16.4, 21.2, 26.0):
            _cyl(p_site, *forecourt(u, v), 0.24, -0.009, 0.012, 16, 'metal')
    # SSW cobblestone pedestrian courtyard apron strictly WEST of the reflecting pond (zero intersection with pond water!)
    court_b = [
        (-246.0, 121.0), (-228.5, 134.0), (-228.5, 114.0), (-236.0, 105.0), (-248.0, 112.0),
    ]
    p_site.prism(_ensure_ccw([loc(*p) for p in court_b]), -0.14, -0.01, 'cobble')

    # Surrounding curved ring-road perimeter ribbon (South / SE / SW loop road, clear of pond basin!)
    road_b = [
        (-258.0, 126.0), (-240.0, 99.0), (-212.0, 93.0), (-186.0, 106.0),
        (-166.0, 126.0), (-148.0, 144.0), (-154.0, 148.0), (-172.0, 130.0),
        (-190.0, 112.0), (-212.0, 99.5), (-235.0, 106.0), (-252.0, 130.0),
    ]
    p_site.prism(_ensure_ccw([loc(*p) for p in road_b]), -0.14, -0.01, 'paving')

    _tag(p_site.finish(bevel=0.0), SURVEY_SITE)


def build(palette):
    model = Model('LinPlaza_V4', ORIGIN, YAW, palette)
    build_rotunda(model)
    build_main_lobby(model)
    build_nw_wing(model)
    build_hotel_wing(model)
    build_south_pavilion(model)
    build_zigzag_bridge(model)
    build_monument_stele(model)
    build_site_plaza(model)
    return model.col
