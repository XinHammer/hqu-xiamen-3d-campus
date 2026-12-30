"""Directional reveal. The same float compositor runs in review and delivery."""
from functools import lru_cache
import numpy as np
from PIL import Image

SIZE = (1920, 1080)


def progress(f):
    assert 1 <= f <= 1800
    if f <= 30 or f == 1800:
        return 0.
    if f <= 55:
        return .5 * (f - 30) / 25
    if f < 84:
        return .5 + .5 * (f - 55) / 29
    if f <= 1776:
        return 1.
    return (1800 - f) / 24


@lru_cache(None)
def grid():
    y, x = np.ogrid[:1080, :1920]
    return (x - 959.5 + .335 * (y - 539.5)).astype('f'), np.random.default_rng(124).random((1080, 1920), dtype='f') - .5


def composite(beauty, clay, f):
    assert clay.size == beauty.size == SIZE
    p = progress(f)
    if p == 1.:
        return beauty.convert('RGB')
    gray = clay.convert('L')
    if p == 0.:
        return gray.convert('RGB')
    coord, noise = grid()
    d = coord - (p - .5) * 2500
    a = np.clip(.5 - d / 3, 0, 1)
    a = a * a * (3 - 2 * a)
    core = np.exp(-.5 * (d / 1.65) ** 2)
    halo = .46 * np.exp(-np.abs(d) / 11) + .12 * np.exp(-np.abs(d) / 34)
    halo *= np.clip((145 - abs(d)) / 60, 0, 1)
    src = np.asarray(beauty.convert('RGB'), dtype='f') / 255
    white = np.asarray(gray, dtype='f') / 255
    dst = np.empty_like(src, dtype='uint8')
    for i in range(3):
        val = a * src[:, :, i] ** 2.2 + (1 - a) * white ** 2.2
        val = val + (1 - val) * halo * (1, .53, .11)[i]
        val = val * (1 - core) + core * (1, .747, .274)[i]
        dst[:, :, i] = np.clip(np.rint(255 * val ** (1 / 2.2) + noise * np.clip((145 - abs(d)) / 60, 0, 1)), 0, 255)
    return Image.fromarray(dst)


def diagnostic(input_path=None, out_dir=None):
    import json
    from pathlib import Path
    from PIL import ImageFilter

    here = Path(__file__).resolve().parent
    src = Path(input_path) if input_path else here.parent / 'assets' / 'showcase' / '02_F0092_south_gate.jpg'
    out = Path(out_dir) if out_dir else here / 'out'
    out.mkdir(exist_ok=True, parents=True)
    with Image.open(src) as im:
        beauty = im.convert('RGB').resize(SIZE)
    base = beauty.convert('L')
    v = np.asarray(base, dtype='f')
    detail = abs(v - np.asarray(base.filter(ImageFilter.GaussianBlur(1.45)), dtype='f'))
    clay = Image.fromarray(np.clip(157 + .35 * v - 1.27 * detail, 44, 255).astype('uint8')).convert('RGB')
    for f in [1, 30, 1800]:
        assert composite(beauty, clay, f).tobytes() == clay.tobytes()
    for f in [84, 1776]:
        assert composite(beauty, clay, f).tobytes() == beauty.tobytes()
    frame = composite(beauty, clay, 55)
    assert frame.tobytes() == composite(beauty, clay, 1788).tobytes()
    frame.save(out / 'scan_F55_proxy.png')
    coords, _ = grid()
    assert (coords < 0).mean() == .5
    sample = np.asarray(frame, dtype='i2')
    err = [int(abs(sample[m] - np.asarray(x, dtype='i2')[m]).max()) for m, x in [(coords < -145, beauty), (coords > 145, clay)]]
    assert max(err) == 0
    profile = Image.new('RGB', SIZE, (95, 95, 95))
    mid = np.asarray(composite(profile, profile, 55), dtype='i2')
    peak = np.abs(coords[np.arange(1080), mid[:, :, 0].argmax(axis=1)])
    assert peak.max() < 1.0
    meta = dict(
        input=src.name,
        proxy_only=True,
        far_field_error=err,
        peak_alignment_error_px=float(peak.max()),
        half_reveal=float((coords < 0).mean()),
        slope=-.335,
        reverse_matches=True,
        endpoint_matches=True,
        clay_frames=sum(progress(i) < 1 for i in range(1, 1801)),
    )
    (out / 'scan_check.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False), 'utf8')
    print(meta)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=None, help='Optional 1920x1080 image path')
    ap.add_argument('--out-dir', default=None, help='Output directory for diagnostic preview')
    args = ap.parse_args()
    diagnostic(args.input, args.out_dir)
