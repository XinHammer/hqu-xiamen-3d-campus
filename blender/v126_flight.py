"""V12.6 self-contained camera trajectory design. East / south / elevation, in metres."""
import argparse, math
from pathlib import Path
import numpy as np
import shapely as sh
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Rotation
from v11_layout import gate as G, west as W, data, Polygon, unary_union

HERE = Path(__file__).resolve().parent
OUT = HERE / 'data'
N = 1800
T = np.linspace(0, 60, N)
WATER = Polygon(data['waters'][0]['outer']).difference(unary_union([Polygon(i['outer']) for i in data['islands']]))


def library(u, d, h):
    a = math.atan2(66.24, 60.61)
    return (96.42 + math.cos(a) * u + math.sin(a) * d, -54.29 + math.sin(a) * u - math.cos(a) * d, h)


def me(u, d, h):
    return (72.85 + .7416 * u + .6709 * d, -96.23 - .6709 * u + .7416 * d, h)


L = library

# Separate the time spent studying each facade from the climbing turns.
# Spans 0..7 (F1-F1148) and 10..12 (F1368-F1800) preserve V12.4/V12.5 exact framing & timing.
# Spans 8..9 (F1190-F1340) showcase campus sports courts:
#   Span 8 (F1220): Central Sports Courts Strip (4 Pickleball + 2 Tennis + 5 Red/Teal Basketball + 3 Volleyball)
#   Span 9 (F1316): Phoenix East (6 Blue/Green Basketball + Mini Pitch) & Phoenix South (8 Red/Teal Basketball)
SPANS = [
    (0, 5.48), (6.66, 8.49), (9.75, 13.6), (15.09, 19.3), (20.99, 25.76),
    (27.4, 32.39), (34.12, 35.86), (36.6, 38.28),
    (39.60, 41.20), (42.98, 44.72),
    (45.55, 47.67), (48.68, 50.89), (53.49, 58.22),
]
FOCI = [
    G(0, 0, 8), (201, 289, 55), (-31, 207, 14), (107.92, -122.60, 4), W(0, 0, 4), L(103, 42, 11),
    (82, -326, 9), (114.6, -343, 9.7),
    (53.5, 63.0, 4.5), (480.0, 26.0, 12.5),
    (505, -87, 20), (431, -432, 4), (200.8, 289.2, 64),
]
MARKS = [92, 227, 352, 514, 648, 929, 1052, 1125, 1220, 1316, 1403, 1496, 1668]


def smooth(u):
    x = np.clip(u, 0, 1)
    return x ** 3 * (10 + x * (-15 + 6 * x))


def aim(p, point, lens):
    e, d, h = np.subtract(point, p)
    return np.r_[p, math.degrees(math.atan2(e, -d)), math.degrees(math.atan2(h, math.hypot(e, d))), lens]


def _v123_glide(i, s):
    if i == 0:
        return G(-3.6 + 1.15 * s - .105 * s * s, -40 + 7.0 * s, 3.25 + 2.6 * smooth((s - 2.8) / 3.5))
    if i == 1:
        return (15 - 5.4 * s, 306 - 7.45 * s, 27 + 1.75 * s)
    if i == 2:
        return me(28 + 4.65 * s, 17.9 - 4.45 * math.sin(.48 * s), 7.9 - 2.25 * math.sin(.48 * s))
    if i == 3:
        return W(-1.2 - 6.0 * smooth(s / 4.8), -35 + 6.15 * s, 5.7 - .94 * math.sin(.75 * s))
    if i == 4:
        return L(90 + 2.92 * s, -83 + 7.1 * s, 14.7 - .84 * s)
    if i == 5:
        return (597 - 3.4 * s, -28 - 7.6 * s, 77 - 3.3 * s)
    if i == 6:
        return (527 - 6.7 * s, -317 - 3.4 * s, 119 - 4.8 * s)
    a = .65 - .127 * s
    return (200.8 + 75 * math.sin(a), 289.2 + 75 * math.cos(a), 60 + 1.65 * s)


def _v123_shot(i, s):
    p = np.array(_v123_glide(i, s))
    if i == 0:
        point = G(0, 4 + 95 * smooth((s - 3.85) / 2.45), 7 - 4.7 * smooth((s - .8) / 3.4) + 12 * smooth((s - 4.4) / 2.2))
        lens = 23 - 6 * smooth((s - .4) / 3.4) + 5 * smooth((s - 4.2) / 2.3)
    elif i == 1:
        point = (-23 - 3.3 * s, 223 - 6.4 * s, 11.5 + 1.2 * s)
        lens = 36 - 8 * smooth(s / 6.5)
    elif i == 2:
        point = me(42.2 + .64 * s, 2, 6.4 - 3.8 * math.sin(.47 * s))
        lens = 22 - 6.5 * math.sin(.47 * s)
    elif i == 3:
        point = W(-.1 - 7 * smooth((s - 2.5) / 3), -.4 + 58 * smooth((s - 3.85) / 2.6), 4.5 - 1.75 * smooth(s / 3.4) + 8 * smooth((s - 4.35) / 2.15))
        lens = 17.7 - 1.7 * smooth(s / 3) + 7 * smooth((s - 4.) / 2.4)
    elif i == 4:
        point = L(112 + 2 * math.sin(.43 * s), 23, 6.5 + 1.3 * math.sin(.6 * s))
        lens = 38 - 16 * smooth((s - .6) / 6.4)
    elif i == 5:
        point = (498 + 7.4 * s, -59 - 12 * s, 19)
        lens = 18.5
    elif i == 6:
        point = (427, -425, 5)
        lens = 25
    else:
        point = (204, 303, 68 + 10 * smooth(s / 5.8))
        lens = 19 + 11 * smooth((s - 1.25) / 5.5)
    e, d, h = np.subtract(point, p)
    return np.r_[p, math.degrees(math.atan2(e, -d)), math.degrees(math.atan2(h, math.hypot(e, d))), lens]


def shot(i, s):
    if i == 0:
        k = smooth((s - 2.85) / 2.5)
        p = G(-3.6 + 1.05 * s - .085 * s * s, -40 + 7 * s + 12 * k, 3.25 + 2.75 * smooth((s - 2.4) / 2.4))
        target = (1 - k) * np.array(G(0, 4, 7 - 4 * smooth((s - .8) / 2.6))) + k * np.array((201, 289, 52))
        return aim(p, target, 23 - 6 * smooth((s - .55) / 2.48) + 14 * k)
    if i == 1:
        return aim((251 - 6.4 * s, 423 - 6.1 * s, 29 + 2 * s), (201, 289, 55), 24.7)
    if i == 2:
        return _v123_shot(1, 1.17 + s)
    if i == 3:
        return _v123_shot(2, 1.1 + s)
    if i == 4:
        return _v123_shot(3, 1.40 * s)
    if i == 5:
        return _v123_shot(4, .85 + s)
    if i == 6:
        return aim((99.5 + 7.5 * s, -301 - 3.5 * s, 11.9 - .8 * s), (82.5, -328, 9.25), 26)
    if i == 7:
        return aim((111 + 5.3 * s, -316 - 3.7 * s, 12.4 - .95 * s), (118, -345, 9.0), 24)
    if i == 8:
        # Central Sports Courts Strip (4 Blue/Pink Pickleball + 2 Green/Slate Tennis +
        # 5 Red/Teal Basketball + Blue Shelter + 3 Red/Green Volleyball) in afternoon light.
        return aim((46.0 + 7.5 * s, -34.0 + 3.5 * s, 42.5 + 1.5 * s), (52.5 + 1.0 * s, 62.0 + 1.0 * s, 4.5), 20.5)
    if i == 9:
        # Pure-campus East-to-West inward glide over Phoenix East (6 blue/green basketball courts +
        # 9 slim white stone benches) & Phoenix South (8 deep emerald/brick-red courts), looking due
        # west toward Phoenix Dorms, Libicong Music College, 683m Corridor & uncropped Admin Tower.
        return aim((628.6 - 3.0 * s, 27.5 - 4.0 * s, 54.6 + 1.6 * s),
                   (480.0, 27.7 - 2.0 * s, 12.5), 20.0)
    if i == 10:
        return _v123_shot(5, .56 + s)
    if i == 11:
        return _v123_shot(6, .6 + s)
    return _v123_shot(7, .94 + s)


def ramp(x, r=.20):
    if x > .5:
        return 1 - ramp(1 - x, r)
    if x > r:
        return (x - r / 2) / (1 - r)
    q = x / r
    return r * q ** 3 * (1 - q * .5) / (1 - r)


def route(t):
    for i, (a, b) in enumerate(SPANS):
        if a <= t <= b:
            return shot(i, t - a)
        j = (i + 1) % len(SPANS)
        c = SPANS[j][0] or 60
        if b < t <= c:
            u = (t - b) / (c - b)
            left = shot(i, b - a + .13 * math.tanh((t - b) / .13))
            right = shot(j, -.13 * math.tanh((c - t) / .13))
            right[3] = left[3] + (right[3] - left[3] + 180) % 360 - 180
            k = ramp(u)
            q = left + (right - left) * k
            bow = math.sin(math.pi * u) ** 2
            q[:2] += bow * np.array([(6, 1), (-15, 7), (12, 4), (0, -64), (-12, 18), (-24, 1), (0, 5),
                                     (-14, 10), (16, -24), (4, -3),
                                     (24, 0), (85, 13), (-78, 12)][i])
            q[2] = left[2] + (right[2] - left[2]) * smooth(u) + [5, 38, 64, 78, 65, 78, 8,
                                                                  36, 28, 6,
                                                                  36, 80, 53][i] * bow
            if i in (2, 3, 4, 5, 7, 8):
                q[2] += {2: 24, 3: 28, 4: 15, 5: 24, 7: 18, 8: 12}[i] * bow / ((.05 if i == 7 else .1) + bow)
            if i == 12:
                q[2] = left[2] + (right[2] - left[2]) * smooth(min(1, u * 1.43)) + 21 * bow + 19 * smooth((u - .51) / .21) * (1 - smooth((u - .76) / .22))
            if i == 3:
                q[3] = left[3] + (right[3] - left[3]) * ramp(min(1., u * 1.39))
            q[4] -= [6, 18, 24, 36, 30, 27, 6, 14, 16, 5, 16, 49, 19][i] * bow
            q[5] -= [4, 5, 5, 3, 6, 9, 3, 4, 4, 2, 2, 2, 14][i] * bow
            if i == 11:
                q[4] -= 16 * math.exp(-((u - .705) / .11) ** 2) * bow
            return q
    raise ValueError(t)


def flight():
    a = np.array([route(t) for t in T])
    # Preserve exact Music-Hall reveal yaw curve for T >= 45.55 (F1368-F1800) without disturbing Span 9.
    a[:, 3] -= 22 * smooth((T - 44.72) / .83) * (1 - smooth((T - 45.55) / 1.25))
    a[:, 3] = np.unwrap(np.deg2rad(a[:, 3]))
    a[:, 4] = np.deg2rad(a[:, 4])

    def blur(x, sigma):
        y = gaussian_filter1d(x[:-1], sigma, mode='wrap')
        return np.r_[y, y[0]]

    drift = (a[-1, 3] - a[0, 3]) * T / 60
    yaw = blur(a[:, 3] - drift, 5) + drift
    pitch = blur(a[:, 4], 4)
    roll = blur(np.deg2rad(13) * np.tanh(.53 * np.gradient(yaw) * 30), 5)
    plan = np.c_[a[:, :3], yaw, pitch, roll, blur(a[:, 5], 4)]
    plan[-1] = plan[0]
    return plan


def spline(plan):
    xyz = plan[:, :3].astype('f').astype(float)
    v = (np.roll(xyz[:-1], -1, axis=0) - np.roll(xyz[:-1], 1, axis=0)) / 2
    return CubicHermiteSpline(np.arange(N), xyz, np.vstack([v, v[0]]))


def project(plan, pts):
    m = Rotation.from_euler('ZXZ', np.c_[-plan[:, 3], np.pi / 2 + plan[:, 4], -plan[:, 5]]).as_matrix()
    rel = (np.asarray(pts)[None, :, :] - plan[:, None, :3]) * [1, -1, 1]
    q = np.einsum('ijk,ikl->ijl', rel, m)
    uv = .5 + q[:, :, :2] * [1 / 36, -1 / 20.25] * plan[:, None, 6:7] / -q[:, :, 2:]
    return np.where(q[:, :, 2:] < 0, uv, -100)


def describe(plan):
    curve = spline(plan)
    speeds = np.linalg.norm(curve(np.arange(N), 1), axis=1) * 30
    print('peak', speeds.max(), T[speeds.argmax()], 'angle rates', np.max(abs(np.rad2deg(np.diff(np.unwrap(plan[:, 3:6], axis=0), axis=0))) * 30, axis=0))
    total = []
    for i, (a, b) in enumerate(SPANS):
        ix = np.flatnonzero((T >= a) & (T <= b))
        ix = ix[1:-1]
        u = project(plan[ix], [FOCI[i]])[:, 0]
        vis = ((u > 0) & (u < 1)).all(1)
        d = np.linalg.norm(plan[ix, :3] - FOCI[i], axis=1)
        speed = speeds[ix]
        x = dict(start=int(ix[0] + 1), end=int(ix[-1] + 1), seconds=len(ix) / 30, speed=np.percentile(speed, [0, 50, 100]).tolist(), distance=np.median(d), frustum=vis.mean())
        total.append(x)
        print(i, x)
    lake = sh.contains_xy(WATER, *plan[:, :2].T) & (T < 15.5)
    print('lake', lake.sum() / 30)
    return total


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--save', type=Path, default=None, help='Optional output .npy path for flight trajectory')
    args = ap.parse_args()
    plan = flight()
    describe(plan)
    if args.save is not None:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        np.save(args.save, plan)
        print('Saved trajectory to', args.save)
