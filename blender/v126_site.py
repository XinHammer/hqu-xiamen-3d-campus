"""Clean campus vegetation filter for V12.6:
  1. Retains Zijing 1 & 2 canteen facade sight corridor (unchanged from V12.5).
  2. Clears only tall trees directly intruding into Central Sports Courts apron (u in [25,204], v in [-2.5,41.5]).
  3. Clears only tall trees directly intruding across Phoenix South court fence (e.g. grove1[759] in F1316).
"""
from shapely import contains_xy
from shapely.geometry import Polygon
from v12_west import groves as baseline_groves
from v126_central_courts import es_to_uv

def groves(groups):
    sight = Polygon([(79, -329), (111, -347), (119, -340), (122, -320), (113, -306), (99, -300)]).convex_hull.buffer(9.)
    phx_south = Polygon([(431.98, 77.16), (502.51, 67.95), (510.13, 125.45), (439.60, 134.66)]).buffer(5.0)
    result = []
    for j, g in enumerate(baseline_groves(groups)):
        if j != 4:
            u, v = es_to_uv(g[:, 0], g[:, 1])
            in_central = (u >= 25.0) & (u <= 204.0) & (v >= -2.5) & (v <= 41.5)
            clear = contains_xy(sight, g[:, 0], g[:, 1]) | contains_xy(phx_south, g[:, 0], g[:, 1]) | in_central
            result.append(g[~clear])
        else:
            result.append(g)
    return result
