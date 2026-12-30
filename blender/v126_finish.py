"""Colab host finishing. Supports silent output or optional user-supplied royalty-free audio."""
import json, struct, subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image
from v126_hud import label
from v126_metrics import measure, decode

SIZE = (1920, 1080)
FPS = 30
N = 1800


def gate(rows, tiles, base):
    assert len(rows) == len(tiles) == N
    means = [float(rows[k::3, 2].mean()) for k in range(3)]
    info = dict(
        frames=N,
        mod3_means=means,
        mod3_spread=max(means) - min(means),
        loop_mean=abs(float(rows[0, 2] - rows[-1, 2])),
        loop_tile=float(np.max(abs(tiles[0] - tiles[-1]))),
    )
    info['review_step_frames'] = (1 + np.flatnonzero(abs(rows[:, 3]) > 10)).tolist()
    info['review_impulse_frames'] = (1 + np.flatnonzero(abs(rows[:, 5]) > 5)).tolist()
    info['duplicate_frames'] = (2 + np.flatnonzero(rows[1:, 4] == 0)).tolist()
    residual = tiles[1:-1] - .5 * (tiles[2:] + tiles[:-2])
    for period in (2, 3):
        local = glob = 0.
        for i in range(len(residual) - 23):
            window = residual[i:i + 24]
            phase = window.reshape(24 // period, period, *window.shape[1:])
            med = np.median(phase, axis=0)
            seq = tiles[i + 1:i + 25]
            adj = np.median(abs(np.diff(seq, axis=0)), axis=0)
            same = np.median(abs(seq[period:] - seq[:-period]), axis=0)
            stable = (np.sign(phase) == np.sign(med)).mean(axis=0) >= .875
            score = np.where(stable & (adj > 2 * same), abs(med), 0)
            local = max(local, float(score.max()))
            y = rows[i + 1:i + 25, 5].reshape(-1, period)
            global_med = np.median(y, axis=0)
            locked = (np.sign(y) == np.sign(global_med)).mean(axis=0) >= .875
            glob = max(glob, float(np.where(locked, abs(global_med), 0).max()))
        info[f'mod{period}_local'] = local
        info[f'mod{period}_global'] = glob
    info['mod2_spread'] = float(abs(rows[::2, 2].mean() - rows[1::2, 2].mean()))
    info['passed'] = bool(
        max(info['mod2_spread'], info['mod3_spread']) <= .5
        and info['loop_mean'] <= .65
        and info['loop_tile'] <= 4
        and max(info['mod2_global'], info['mod3_global']) <= .5
        and max(info['mod2_local'], info['mod3_local']) <= 2
        and not info['duplicate_frames']
        and rows[:, 2].min() > 5
        and rows[:, 2].max() < 248
    )
    Path(str(base) + '.json').write_text(json.dumps(info, indent=2))
    print(base, info, flush=True)
    if not info['passed']:
        raise RuntimeError(f'Temporal gate blocked publication. Inspect {base}.json')
    return info


def exact_timeline(path):
    def boxes(f, lo, hi):
        while lo < hi:
            f.seek(lo)
            size, kind = struct.unpack('>I4s', f.read(8))
            assert size >= 8 and lo + size <= hi
            yield kind, lo + 8, lo + size
            lo += size

    def u32(f, offset):
        f.seek(offset)
        return struct.unpack('>I', f.read(4))[0]

    with Path(path).open('r+b') as f:
        root = list(boxes(f, 0, Path(path).stat().st_size))
        _, a, b = next(v for v in root if v[0] == b'moov')
        assert a < next(v[1] for v in root if v[0] == b'mdat')
        children = list(boxes(f, a, b))
        mv = next(v[1] for v in children if v[0] == b'mvhd')
        assert u32(f, mv) >> 24 == 0
        scale = u32(f, mv + 12)
        duration = 60 * scale
        fields = [mv + 16]
        for kind, lo, hi in children:
            if kind != b'trak':
                continue
            track = list(boxes(f, lo, hi))
            tk = next(v[1] for v in track if v[0] == b'tkhd')
            assert u32(f, tk) >> 24 == 0
            fields.append(tk + 20)
            edts = next((v for v in track if v[0] == b'edts'), None)
            if edts is not None:
                _, x, y = edts
                el = next((v[1] for v in boxes(f, x, y) if v[0] == b'elst'), None)
                if el is not None and (u32(f, el) >> 24) == 0 and u32(f, el + 4) == 1:
                    fields.append(el + 8)
        if all(duration <= u32(f, o) <= duration + .06 * scale for o in fields):
            for o in fields:
                f.seek(o)
                f.write(struct.pack('>I', duration))


def audio_hash(path):
    return sp.check_output(
        ['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-']
    ).strip()


def verify_movie(path, bgm=None, copy_audio=False):
    report = json.loads(
        sp.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)])
    )
    video_streams = [s for s in report['streams'] if s['codec_type'] == 'video']
    audio_streams = [s for s in report['streams'] if s['codec_type'] == 'audio']
    assert len(video_streams) == 1
    video = video_streams[0]
    assert (video['width'], video['height']) == SIZE and video['avg_frame_rate'] == '30/1'
    assert int(video['nb_frames']) == N and video['codec_name'] == 'h264' and video['profile'] == 'High'
    assert 16e6 <= int(video['bit_rate']) <= 20e6
    assert abs(float(video['duration']) - 60) < 1e-3, report
    if bgm is None:
        assert len(audio_streams) == 0, report
    else:
        assert len(audio_streams) == 1, report
        audio = audio_streams[0]
        assert audio['codec_name'] == 'aac'
        if copy_audio:
            assert audio_hash(bgm) == audio_hash(path)
        assert abs(float(audio['duration']) - 60) < 0.05, report
    return report


def originals(raw):
    for f in range(1, N + 1):
        with Image.open(raw / f'{f:05}.png') as frame:
            assert frame.size == SIZE
            yield np.asarray(frame.convert('L'))


def encode(raw, bgm, tmp, labeled, copy_audio=False):
    cmd = [
        'ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24',
        '-video_size', '1920x1080', '-framerate', '30', '-i', 'pipe:0',
    ]
    if bgm is not None:
        cmd.extend(['-i', str(bgm), '-map', '0:v:0', '-map', '1:a:0'])
    else:
        cmd.extend(['-map', '0:v:0', '-an'])
    cmd.extend([
        '-c:v', 'libx264', '-preset', 'fast', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
        '-b:v', '18M', '-minrate', '18M', '-maxrate', '18M', '-bufsize', '36M',
        '-x264-params', 'nal-hrd=cbr',
    ])
    if bgm is not None:
        if copy_audio and Path(bgm).suffix.lower() in ('.m4a', '.aac'):
            cmd.extend(['-c:a', 'copy'])
        else:
            cmd.extend(['-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2', '-t', '60'])
    cmd.extend(['-movflags', '+faststart', '-use_editlist', '1', '-movie_timescale', '44100', str(tmp)])
    with sp.Popen(cmd, stdin=sp.PIPE) as process:
        for f in range(1, N + 1):
            with Image.open(raw / f'{f:05}.png') as src:
                image = label(src, f) if labeled else src.convert('RGB')
                process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError('FFmpeg failed')
    exact_timeline(tmp)
    return verify_movie(tmp, bgm, copy_audio=copy_audio and bgm is not None and Path(bgm).suffix.lower() in ('.m4a', '.aac'))


def finish(folder, bgm=None, copy_audio=False):
    bgm_path = Path(bgm) if bgm else None
    if bgm_path is not None and not bgm_path.is_file():
        raise FileNotFoundError(f'Optional BGM file not found: {bgm_path}')
    raw = folder / 'raw'
    base = folder / 'original'
    gate(*measure(originals(raw), FPS, base), base)
    targets = []
    for labeled, suffix in [(True, ''), (False, '_clean')]:
        dest = folder / f'HQU_V12_6_16x9{suffix}.mp4'
        tmp = dest.with_suffix('.partial.mp4')
        report = encode(raw, bgm_path, tmp, labeled, copy_audio=copy_audio)
        base = folder / ('encoded' + suffix)
        base.with_suffix('.ffprobe.json').write_text(json.dumps(report, indent=2))
        gate(*measure(decode(tmp), FPS, base), base)
        targets.append((tmp, dest))
    for tmp, dest in targets:
        tmp.replace(dest)
    return [dest for tmp, dest in targets]
