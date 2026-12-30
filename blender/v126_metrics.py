"""Native 8-bit Y plane temporal diagnostics. No Blender or OpenCV required."""
import csv, json, subprocess as sp
from pathlib import Path
import numpy as np

def decode(path):
    meta = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-of', 'json', str(path)]))['streams'][0]
    w, h = meta['width'], meta['height']
    with sp.Popen(['ffmpeg', '-v', 'error', '-xerror', '-i', str(path), '-map', '0:v:0', '-vf', 'extractplanes=y', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], stdout=sp.PIPE) as proc:
        while True:
            buf = proc.stdout.read(w * h)
            if not buf: break
            yield np.frombuffer(buf, np.uint8).reshape(h, w)
        if proc.wait(): raise RuntimeError(path)

def measure(frames, fps, base):
    rows = []; blocks = []; a = b = None
    for i, raw in enumerate(frames):
        h, w = raw.shape
        c = raw.astype(np.int16)
        def tiles(x):
            return x.reshape(h // 60, 60, w // 60, 60).mean((1, 3), dtype=np.float32)
        m = tiles(c)
        blocks.append(m)
        y = float(c.mean())
        row = [i + 1, i / fps, y, 0, 0, 0, 0, 0, 0, 0, 0]
        if b is not None:
            row[3:5] = [y - rows[-1][2], float(np.abs(c - b).mean())]
        if a is not None:
            d = np.abs((b + b) - a - c)
            local = tiles(d) * .5
            v, u = np.unravel_index(local.argmax(), local.shape)
            rows[-1][5:] = [rows[-1][2] - (rows[-2][2] + y) * .5, float(d.mean() * .5), float(local.max()), u * 60, v * 60, float(np.abs(c - a).mean())]
        a, b = b, c
        rows.append(row)
    with open(str(base) + '.csv', 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow('frame,seconds,meanY,dY,adjMAD,signedR,pixelR,peakTileR,left,top,twoStepMAD'.split(','))
        wr.writerows(rows)
    blocks = np.array(blocks)
    np.save(str(base) + '.npy', blocks)
    return np.array(rows), blocks
