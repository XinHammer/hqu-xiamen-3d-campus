"""Run inside the Colab host Python. Workers only load a sealed master and render."""
import os, sys, hashlib, json, time, shutil, subprocess as sp, concurrent.futures as cf
from pathlib import Path
import numpy as np
from PIL import Image
from v126_hud import STILLS, verify, label
from v126_finish import finish, SIZE
HERE = Path(__file__).resolve().parent
MASTER = HERE / 'hqu_v126_master.blend'

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for buf in iter(lambda: f.read(2 ** 20), b''): h.update(buf)
    return h.hexdigest()

def publish(src, dst):
    partial = dst.with_suffix(dst.suffix + '.partial')
    shutil.copyfile(src, partial)
    if digest(src) != digest(partial): raise IOError(dst)
    partial.replace(dst)

def build(binary, store, env):
    archive = store / MASTER.name
    seal = store / 'master.sha256'
    if seal.exists():
        expected = seal.read_text().strip()
        assert digest(archive) == expected, 'Master archive does not match its seal'
        if not MASTER.exists() or digest(MASTER) != expected: publish(archive, MASTER)
        assert digest(MASTER) == expected
    else:
        if MASTER.exists(): MASTER.rename(HERE / f'unsealed-{time.time_ns()}.blend')
        with (store / 'build.log').open('w') as log:
            sp.run([binary, '-b', '--factory-startup', '--python-exit-code', '12', '-P', HERE / 'assemble_full_campus_v126_showcase.py'],
                   stdout=log, stderr=sp.STDOUT, env=env, check=True)
        expected = digest(MASTER)
        publish(MASTER, archive)
        seal.write_text(expected + '\n')
    MASTER.chmod(0o444)
    if archive.stat().st_dev == MASTER.stat().st_dev: archive.chmod(0o444)
    return expected

SETUP = """
import bpy, os
assert bpy.app.version[:3]==(5,2,0)
s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices() if hasattr(p,'refresh_devices') else p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
assert any(d.use and d.type=='OPTIX' for d in p.devices)
assert s.cycles.device=='GPU' and s.cycles.samples==48 and not s.cycles.use_animated_seed
assert s.render.use_motion_blur and s.frame_end==1800
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
assert os.stat(bpy.data.filepath).st_mode & 0o777 == 0o444
print('SEALED',bpy.data.filepath,s.camera.name,s.render.resolution_x,s.render.resolution_y,flush=True)
if os.environ.get('HQU_CLAY')=='1':
    mat=bpy.data.materials.new('Porcelain • diffuse and CAD')
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    wire=nt.nodes.new('ShaderNodeWireframe')
    wire.use_pixel_size=True
    wire.inputs['Size'].default_value=.58
    line=nt.nodes.new('ShaderNodeMixRGB')
    line.inputs[1].default_value=(.91,.91,.91,1)
    line.inputs[2].default_value=(.125,.135,.15,1)
    diffuse=nt.nodes.new('ShaderNodeBsdfDiffuse')
    out=nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(wire.outputs[0],line.inputs[0])
    nt.links.new(line.outputs[0],diffuse.inputs[0])
    nt.links.new(diffuse.outputs[0],out.inputs['Surface'])
    bpy.context.view_layer.material_override=mat
    s.world=bpy.data.worlds.new('Studio • paper')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(1.,1.,1.,1.)
    bg.inputs['Strength'].default_value=1.22
    s.compositing_node_group=None
    s.cycles.samples=12
    s.cycles.max_bounces=2
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=False
    s.render.use_motion_blur=False
    s.view_settings.exposure=.27
    print('WHITE DIFFUSE + PIXEL WIRES',flush=True)
"""

def valid(path, size):
    if not path.is_file() or path.stat().st_size < 1024: return False
    try:
        with path.open('rb') as f:
            f.seek(-8, 2)
            if f.read() != b'IEND\xaeB\x60\x82': return False
        with Image.open(path) as im:
            if im.size != size: return False
            im.verify()
        with Image.open(path) as im: im.load()
        return True
    except (OSError, ValueError, SyntaxError, EOFError): return False

def probe_gate(folder, seal, n):
    from itertools import combinations
    views = []
    for w in range(n):
        with Image.open(folder / f'probe_W{w}.png') as im:
            views.append(np.asarray(im.convert('RGB'), dtype='i2'))
    pairs = []
    for a, b in combinations(range(n), 2):
        delta = np.abs(views[a] - views[b]).mean(2)
        peak = delta.reshape(18, 60, 32, 60).mean((1, 3)).max()
        pairs.append(dict(workers=[a, b], mean=float(delta.mean()), peak_tile=float(peak)))
    info = dict(master=seal, frame=605, workers=n, pairs=pairs, passed=all(v['mean'] <= .22 and v['peak_tile'] <= 1.5 for v in pairs))
    (folder / 'probe.json').write_text(json.dumps(info, indent=2))
    if not info['passed']: raise RuntimeError(info)

def worker_count(gib):
    return 3 if gib > 20 else 2

def ram_gib():
    mem = Path('/proc/meminfo').read_text().split('MemTotal:')[1].split()[0]
    limits = [int(mem) * 1024]
    for p in ('/sys/fs/cgroup/memory.max', '/sys/fs/cgroup/memory/memory.limit_in_bytes'):
        try:
            n = int(Path(p).read_text().strip())
            if n > 0: limits.append(n)
        except (OSError, ValueError): pass
    return min(limits) / 2 ** 30

PROBE = 605
def schedule(ids, w, n, probe=True):
    return ([PROBE] if probe else []) + [i for i in ids if (not probe or i != PROBE) and (i - 1) % n == w]

def execute(binary, folder, env, seal, tag, jobs, w, clay, probe, destination):
    if not jobs: return
    work = HERE / f'{tag}_{w}_{time.time_ns()}'
    work.mkdir()
    args = [binary, '--background', MASTER, '--python-exit-code', '13', '--python-expr', SETUP,
            '-o', work / '#####', '-F', 'PNG', '--render-frame', ','.join(map(str, jobs))]
    assert digest(MASTER) == seal
    log = folder / f'{tag}_w{w}.log'
    with log.open('w') as fd:
        proc = sp.Popen(args, stdout=fd, stderr=sp.STDOUT, env=dict(env, HQU_CLAY=str(int(clay))))
        pending = set(jobs)
        try:
            while True:
                rc = proc.poll()
                for p in work.glob('*.png'):
                    f = int(p.stem)
                    if f not in pending or not valid(p, SIZE): continue
                    if probe and f == PROBE: publish(p, folder / f'probe_W{w}.png')
                    else: publish(p, destination(f))
                    p.unlink()
                    pending.remove(f)
                    if len(pending) % 12 == 0: print(tag, 'W', w, 'remaining', len(pending), flush=True)
                if rc is not None: break
                time.sleep(2)
            if rc or pending: raise RuntimeError((log, rc, sorted(pending)[:8]))
        finally:
            if proc.poll() is None: proc.terminate(); proc.wait()
    assert digest(MASTER) == seal
    if not any(work.iterdir()): work.rmdir()

def selection(value):
    if not value.strip(): return []
    try: frames = [int(x.strip()) for x in value.split(',')]
    except ValueError: raise ValueError('ONLY_FRAMES 应为用英文逗号分隔的审片帧号') from None
    if not set(frames) <= STILLS.keys(): raise ValueError(f'可选审片帧 {sorted(STILLS)}')
    return sorted(set(frames))

def render(binary, folder, trial, env, seal, start, end, only=''):
    from v126_scan import progress, composite
    raw = folder / 'raw'
    beauty = folder / 'beauty'
    clay = folder / 'white'
    for d in [raw, beauty, clay]: d.mkdir(exist_ok=True, parents=True)
    stamp = folder / 'raw_master.sha256'
    if stamp.exists(): assert stamp.read_text().strip() == seal, 'Cached frames belong to a different master'
    else:
        assert not any(any(d.glob('*.png')) for d in (raw, beauty, clay))
        stamp.write_text(seal)
    subset = selection(only) if trial else []
    ids = (subset or sorted(STILLS)) if trial else list(range(start, end + 1))
    dest = lambda f: raw / f'{f:05}.png'
    color = lambda f: (beauty if progress(f) < 1 else raw) / f'{f:05}.png'
    white = lambda f: clay / f'{f:05}.png'
    ram = ram_gib()
    if subset:
        n = 1
        todo = ids
        colors = [f for f in ids if progress(f) > 0]
        whites = [f for f in ids if progress(f) < 1]
        print('Targeted QC only', ids, flush=True)
        if colors: execute(binary, folder, env, seal, 'qc_beauty', colors, 0, False, False, color)
        if whites: execute(binary, folder, env, seal, 'qc_white', whites, 0, True, False, white)
    else:
        todo = [f for f in ids if not valid(dest(f), SIZE)]
        warm = HERE / ('warm_' + seal[:16] + '.png')
        if not valid(warm, SIZE):
            execute(binary, folder, env, seal, 'warm', [1], 0, False, False, lambda f: warm)
        assert valid(warm, SIZE)
        n = worker_count(ram)
        print('RAM GiB', round(ram, 2), 'OptiX workers', n, 'remaining', len(todo), flush=True)
        colors = [f for f in todo if progress(f) > 0 and not valid(color(f), SIZE)]
        whites = [f for f in todo if progress(f) < 1 and not valid(white(f), SIZE)]
        if whites: execute(binary, folder, env, seal, 'white_init', [whites.pop(0)], 0, True, False, white)
        def wave(tag, frames, override, probe, target):
            def run(w):
                execute(binary, folder, env, seal, tag, schedule(frames, w, n, probe), w, override, probe, target)
            with cf.ThreadPoolExecutor(n) as pool: list(pool.map(run, range(n)))
        if whites: wave('white', whites, True, False, white)
        wave('beauty', colors, False, True, color)
        probe_gate(folder, seal, n)
        if PROBE in colors: publish(folder / f'probe_W{(PROBE - 1) % n}.png', dest(PROBE))
    for f in todo:
        if progress(f) == 1: continue
        with Image.open(white(f)) as layer:
            if progress(f) == 0: result = composite(layer, layer, f)
            else:
                with Image.open(color(f)) as image: result = composite(image, layer, f)
        tmp = dest(f).with_suffix('.partial')
        result.save(tmp, format='PNG')
        assert valid(tmp, SIZE)
        tmp.replace(dest(f))
    assert all(valid(dest(i), SIZE) for i in ids)
    info = dict(ram_gib=ram, workers=n, range=[start, end], requested=len(ids), resumed=len(ids) - len(todo), master=seal, only_frames=subset, probe_run=not bool(subset))
    if trial:
        (folder / 'labeled').mkdir(exist_ok=True)
        pairs = {}
        for f in ids:
            name = STILLS[f]
            src = dest(f)
            target = folder / 'labeled' / src.name
            with Image.open(src) as im: label(im, f).save(target)
            assert valid(target, SIZE)
            pairs[f] = dict(name=name, raw=digest(src), labeled=digest(target))
        if 1 in ids and 1800 in ids:
            with Image.open(dest(1)) as a, Image.open(dest(1800)) as b:
                delta = abs(np.asarray(a, dtype='i2') - np.asarray(b, dtype='i2')).mean(2)
                info.update(loop_mean=float(delta.mean()), loop_peak=float(delta.reshape(18, 60, 32, 60).mean((1, 3)).max()))
                assert info['loop_mean'] <= .65 and info['loop_peak'] <= 4, info
        (folder / 'stills.json').write_text(json.dumps(dict(info, frames=pairs), indent=2))
    else:
        missing = [f for f in range(1, 1801) if not valid(dest(f), SIZE)]
        info.update(missing=missing, complete=not missing)
    (folder / 'progress.json').write_text(json.dumps(info, indent=2))
    return info

def main():
    assert sys.platform == 'linux' and Path('/content') in HERE.parents and Path('/dev/nvidia0').exists()
    binary, store, mode, first, last = sys.argv[1:]
    start, end = int(first), int(last)
    assert 1 <= start <= end <= 1800
    assert mode in ('LOOKDEV_V126', 'CINEMA_60S_16X9')
    store = Path(store)
    folder = store / mode
    trial = mode == 'LOOKDEV_V126'
    only = os.environ.get('ONLY_FRAMES', '') if trial else ''
    selection(only)
    print('HUD glyphs', verify(), flush=True)
    env = dict(os.environ, HQU_V12_RUNTIME='google.colab', HQU_OUT=str(store), PYTHONHASHSEED='120')
    seal = build(binary, store, env)
    state = render(binary, folder, trial, env, seal, start, end, only)
    assert digest(MASTER) == seal and (MASTER.stat().st_mode & 0o777) == 0o444
    if not trial:
        if not state['complete']:
            print('Segment saved. Frames remaining:', len(state['missing']), flush=True)
            return
        bgm_env = os.environ.get('HQU_BGM_PATH', '').strip()
        bgm_path = Path(bgm_env) if bgm_env else None
        if bgm_path is not None and not bgm_path.is_file():
            raise FileNotFoundError(f'HQU_BGM_PATH does not exist: {bgm_path}')
        copy_audio = os.environ.get('HQU_BGM_COPY', '0').strip() == '1'
        paths = finish(folder, bgm_path, copy_audio=copy_audio)
        info = dict(master=seal, files={p.name: digest(p) for p in paths}, bgm=digest(bgm_path) if bgm_path else None)
        (folder / 'delivery.json').write_text(json.dumps(info, indent=2))
    print('PASS', mode, folder, flush=True)

if __name__ == '__main__': main()
