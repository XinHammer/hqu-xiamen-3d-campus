"""Single-use Colab builder. No handlers, rendering, Python drivers or worker-time assembly."""
import os, sys, math, re, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
if not (sys.platform == 'linux' and Path('/content') in HERE.parents and
        os.environ.get('HQU_V12_RUNTIME') == 'google.colab' and Path('/dev/nvidia0').exists()):
    raise SystemExit('Cloud build only. Open colab/HQU_Xiamen_V12_6_Colab.ipynb')
sys.path.insert(0, str(HERE))
os.environ.update(HQU_V11_RUNTIME='google.colab', HQU_MODE='CINEMA_90S', HQU_ONLY_SHOTS='')
import assemble_full_campus_v11 as v
from assemble_full_campus_v11 import bpy, scene, Graph, np, Vector, world_xyz
from mathutils import Quaternion
from bpy_extras.anim_utils import action_get_channelbag_for_slot
N = 1800
MASTER = HERE / 'hqu_v126_master.blend'
assert not MASTER.exists()
plan = np.load(HERE / 'flight.npy', allow_pickle=False)
assert plan.shape == (N, 7) and np.isfinite(plan).all()
assert np.linalg.norm(plan[0] - plan[-1]) < 1e-6

def ease(t, a, b):
    x = min(1, max(0, (t - a) / (b - a)))
    return x ** 3 * (10 - 15 * x + 6 * x * x)
def band(t, a, b, c, d): return ease(t, a, b) * (1 - ease(t, c, d))
def rain(t): return band(t, 18.7, 21., 31.8, 34.6)
def cloud(t): return band(t, 13.8, 18.3, 19, 21)
def wet(t): return .9 * band(t, 19., 21., 32.4, 43.)
def amber(t): return band(t, 41.8, 45.6, 47.6, 50.65)
def dusk(t): return band(t, 47., 51.35, 58.55, 59.5)
def lamps(t): return .22 * rain(t) + band(t, 44., 49., 58.4, 59.15)
def dawn(t): return band(t, 58.8, 59.05, 59.1, 59.45)
def sunny(t): return 1 - band(t, 18.7, 21., 58.55, 59.5)
def sky_strength(t): return .75 - .23 * sunny(t) - .24 * rain(t) - .19 * dusk(t)
def solar_power(t): return (4.1 - 1.2 * sunny(t)) * (1 - .96 * rain(t)) * (1 - dusk(t)) * (1 - .30 * amber(t)) * (1 - .16 * cloud(t))
def track_fill(t): return 2 ** (.65 * band(t, 47.8, 48.5, 51.1, 52.6)) - 1

def animate(owner, prop, fn, steps=120):
    """Periodic uniform cubic B-spline as exact Bezier spans. C2 at every knot."""
    data = owner.id_data
    path = owner.path_from_id(prop)
    stride = (N - 1) / steps
    x = 1 + np.arange(steps + 1) * stride
    raw = np.array([fn((i % steps) * 60 / steps) for i in range(-1, steps + 2)], float).reshape(steps + 3, -1)
    vals = (raw[:-2] + 4 * raw[1:-1] + raw[2:]) / 6
    slopes = (raw[2:] - raw[:-2]) / 6
    setattr(owner, prop, float(vals[0, 0]) if vals.shape[1] == 1 else tuple(vals[0]))
    owner.keyframe_insert(data_path=prop, frame=1)
    ad = data.animation_data
    bag = action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for j in range(vals.shape[1]):
        fc = bag.fcurves.find(path, index=j)
        assert fc is not None and len(fc.keyframe_points) == 1, (path, j)
        points = fc.keyframe_points
        points.add(steps)
        points.foreach_set('co', np.c_[x, vals[:, j]].astype('f').ravel())
        for k, kp in enumerate(points):
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'FREE'
            kp.handle_left = (x[k] - stride / 3, vals[k, j] - slopes[k, j])
            kp.handle_right = (x[k] + stride / 3, vals[k, j] + slopes[k, j])
        fc.update()

def keyed(pin, day, night):
    low, high = np.asarray(day), np.asarray(night)
    animate(pin, 'default_value', lambda t: low + (high - low) * lamps(t))

def signal(g, name, fn):
    node = g.new('ShaderNodeValue')
    node.label = node.name = name
    animate(node.outputs[0], 'default_value', fn)
    return node.outputs[0]

def configure():
    v.setup_cycles()
    c, r = scene.cycles, scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.fps = 30
    r.fps_base = 1
    scene.frame_start, scene.frame_end = 1, N
    r.use_motion_blur = True
    r.motion_blur_shutter = .28
    r.motion_blur_position = 'CENTER'
    r.use_persistent_data = False
    c.samples = 48
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .020
    c.sample_clamp_indirect = 6.
    c.sample_clamp_direct = 14.
    c.seed = 120520
    c.use_animated_seed = False
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_prefilter = 'ACCURATE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_use_gpu = True
    layer = bpy.context.view_layer
    layer.use_pass_normal = layer.use_pass_diffuse_color = True
    layer.cycles.denoising_store_passes = True
    scene.view_settings.exposure = .1

def camera():
    lens = bpy.data.cameras.new('Showcase • 36 mm sensor')
    lens.clip_start = .085
    lens.clip_end = 6500
    lens.sensor_fit = 'HORIZONTAL'
    lens.sensor_width = 36.
    lens.lens = 18.
    lens.dof.use_dof = False
    cam = bpy.data.objects.new('V12.6 • continuous', lens)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.rotation_mode = 'QUATERNION'
    last = None
    for frame in range(-1, N + 3):
        x, y, z, yaw, pitch, bank, mm = plan[(frame - 1) % (N - 1)]
        q = Quaternion((0, 0, 1), -yaw) @ Quaternion((1, 0, 0), math.pi / 2 + pitch) @ Quaternion((0, 0, 1), -bank)
        if last is not None and q.dot(last) < 0: q.negate()
        last = q.copy()
        lens.lens = float(mm)
        lens.keyframe_insert("lens", frame=frame)
        cam.location = (x, -y, z)
        cam.rotation_quaternion = q
        for prop in ('location', 'rotation_quaternion'): cam.keyframe_insert(prop, frame=frame)
    curves = []
    for owner in (cam, lens):
        ad = owner.animation_data
        curves.extend(action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves)
    for fc in curves:
        pts = fc.keyframe_points
        values = np.array([k.co[1] for k in pts])
        deriv = np.gradient(values)
        for i, k in enumerate(pts):
            k.interpolation = 'BEZIER'
            k.handle_left_type = k.handle_right_type = 'FREE'
            k.handle_left = (k.co[0] - 1 / 3, values[i] - deriv[i] / 3)
            k.handle_right = (k.co[0] + 1 / 3, values[i] + deriv[i] / 3)
        fc.update()
    return cam

def sky():
    world = bpy.data.worlds.new('Xiamen • passing squall')
    scene.world = world
    world.use_nodes = True
    g = Graph(world.node_tree)
    bg = world.node_tree.nodes.get('Background')
    env = g.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(str(HERE / 'assets/golden.exr'))
    physical = g.new('ShaderNodeTexSky')
    physical.sky_type = 'MULTIPLE_SCATTERING'
    physical.sun_disc = True
    physical.sun_size = math.radians(1.25)
    def elevation(t): return math.radians(32 - 17 * rain(t) - 26 * amber(t) - 35 * dusk(t) - 22 * dawn(t) + 12 * amber(t) * dusk(t) + 20 * dawn(t) * dusk(t))
    def az(t): return math.radians(251 - 11 * amber(t) - 132 * dawn(t))
    animate(physical, 'sun_elevation', elevation)
    animate(physical, 'sun_rotation', az)
    normal = g.new('ShaderNodeTexCoord').outputs['Generated']
    z = g.split(normal)[2]
    horizon = g.scale(g.op('ABSOLUTE', z), 1, 0, .01, .26)
    clear = g.mix((.05, .38, 1.45, 1), (.42, .85, 1.55, 1), horizon)
    n = g.blend_height(g.noise(normal, 4.8, 5), g.noise(normal, 13.5, 4), .23)
    cumulus = g.scale(n, 0., 1., .535, .675)
    clouds = g.mix(clear, (3.2, 3.35, 3.55, 1), cumulus)
    daylight = g.mix(physical.outputs[0], (.08, .08, .08, 1), 1., 'MULTIPLY')
    day = g.mix(g.mix(clouds, env.outputs[0], .06), daylight, .08)
    overcast = g.mix((.20, .31, .44, 1), (.93, 1.04, 1.14, 1), g.scale(n, 0, 1, .26, .76))
    sunset = g.mix((.20, .095, .42, 1), (2.6, .51, .15, 1), g.op('POWER', horizon, 1.65))
    sunset = g.mix(sunset, (1.35, .39, .55, 1), g.op('MULTIPLY', cumulus, .46))
    sunset = g.mix(sunset, physical.outputs[0], .29)
    night = g.mix((.018, .045, .18, 1), (.61, .14, .23, 1), g.op('POWER', horizon, 3.8))
    night = g.mix(night, env.outputs[0], .32, 'MULTIPLY')
    color = g.mix(day, overcast, signal(g, 'Showers', lambda t: min(1, rain(t) + .13 * cloud(t))))
    color = g.mix(color, sunset, signal(g, 'Violet hour', amber))
    color = g.mix(color, night, signal(g, 'Last light', dusk))
    g.put(bg.inputs[0], color)
    diffuse = g.new('ShaderNodeLightPath').outputs['Is Diffuse Ray']
    fill = g.new('ShaderNodeValue')
    fill.label = 'Track • diffuse +0.65 EV'
    animate(fill.outputs[0], 'default_value', track_fill, steps=600)
    gain = g.op('ADD', 1., g.op('MULTIPLY', diffuse, fill.outputs[0]))
    g.put(bg.inputs[1], g.op('MULTIPLY', signal(g, 'Sky strength', sky_strength), gain))
    sun = bpy.data.lights.new('Sun • over Bailu Lake', 'SUN')
    ob = bpy.data.objects.new('Sun • west to southeast', sun)
    scene.collection.objects.link(ob)
    animate(ob, 'rotation_euler', lambda t: (math.pi / 2 - elevation(t), 0, math.pi - az(t)))
    animate(sun, 'energy', solar_power)
    animate(sun, 'angle', lambda t: math.radians(.95 + 5 * rain(t)))
    animate(sun, 'color', lambda t: (1, .945 - .44 * amber(t) - .19 * dawn(t), .87 - .66 * amber(t) - .43 * dawn(t)))
    return world

def wet_paving():
    count = 0
    for m in list(bpy.data.materials):
        if not m.users or not m.node_tree: continue
        g = Graph(m.node_tree)
        bs = m.node_tree.nodes.get('Principled BSDF')
        if bs is None: continue
        for node in list(m.node_tree.nodes):
            if node.bl_idname != 'ShaderNodeMath' or node.operation != 'LESS_THAN': continue
            a, b = node.inputs[:2]
            if not (a.is_linked and b.is_linked and b.links[0].from_node.bl_idname == 'ShaderNodeValue'): continue
            fade = g.scale(g.op('SUBTRACT', b.links[0].from_socket, a.links[0].from_socket), 0, 1, -.075, .075)
            fade.node.interpolation_type = 'SMOOTHERSTEP'
            for link in list(node.outputs[0].links): g.put(link.to_socket, fade)
        if not re.search('asphalt|paving|granite|paver|plaza|sidewalk|pavement|roof_deck|membrane|bitumen|road|tarmac|pav[e_]|floor_tile', m.name, re.I): continue
        wetness = signal(g, 'Wetness', wet)
        geo = g.new('ShaderNodeNewGeometry')
        up = g.scale(g.split(geo.outputs['True Normal'])[2], 0, 1, .55, .96)
        p = geo.outputs['Position']
        noise = g.blend_height(g.noise(p, .42, 5), g.noise(p, 2.9, 3), .16)
        puddle = g.scale(noise, 0, 1, .32, .56)
        puddle.node.interpolation_type = 'SMOOTHERSTEP'
        coverage = g.op('MULTIPLY', up, g.scale(wetness, 0, 1, 0, .9))
        def previous(s):
            return s.links[0].from_socket if s.is_linked else s.default_value
        rough = bs.inputs['Roughness']
        dry = previous(rough)
        wet_rough = g.scale(puddle, .14, .06)
        g.put(rough, g.op('ADD', g.op('MULTIPLY', dry, g.op('SUBTRACT', 1, coverage)), g.op('MULTIPLY', wet_rough, coverage)))
        base = bs.inputs['Base Color']
        g.put(base, g.mix(previous(base), (.45, .52, .59, 1), coverage, 'MULTIPLY'))
        g.put(bs.inputs['Coat Weight'], g.op('MULTIPLY', coverage, g.scale(puddle, .22, .82)))
        g.put(bs.inputs['Coat Roughness'], wet_rough)
        count += 1
    print('Wetness • horizontal surfaces', count, flush=True)
    assert count >= 3

def shower(cam):
    rng = np.random.default_rng(1216)
    mat = v.material('Rain • specular streak', (.6, .78, .9))
    g = Graph(mat.node_tree)
    out = mat.node_tree.nodes.get('Material Output')
    trans = g.new('ShaderNodeBsdfTransparent')
    light = g.new('ShaderNodeEmission')
    g.put(light.inputs[0], (.77, .9, 1, 1))
    g.put(light.inputs[1], signal(g, 'Rain opacity', lambda t: .18 * rain(t)))
    add = g.new('ShaderNodeAddShader')
    g.put(add.inputs[0], trans.outputs[0]); g.put(add.inputs[1], light.outputs[0])
    g.put(out.inputs['Surface'], add.outputs[0])
    verts = []; faces = []
    for i in range(390):
        x, y = rng.uniform(-1.55, 1.55), rng.uniform(-1, 1)
        length, width = rng.uniform(.013, .06), rng.uniform(.00032, .00106)
        j = len(verts)
        verts.extend([(x, y, -1), (x + width, y, -1), (x + width + .22 * length, y - length, -1), (x + .22 * length, y - length, -1)])
        faces.append((j, j + 1, j + 2, j + 3))
    base = v.make_mesh('Rain • local streaks', verts, faces, [mat])
    for j in range(3):
        for i in range(-3, 18):
            ob = base if j == 0 and i == -2 else bpy.data.objects.new('Rain • linked', base.data)
            if ob != base: scene.collection.objects.link(ob)
            ob.parent = cam
            depth = 1.55 + 1.05 * j
            ob.scale = (depth, depth, depth)
            ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = ob.visible_transmission = False
            for t in (17, 37):
                shift = (t - 18) * (.95 + .21 * j)
                ob.location = (depth * (.22 * (shift - 2 * i) + j * .077), depth * (2 * i - shift + .312 * j), 0)
                ob.keyframe_insert('location', frame=1 + t * (N - 1) / 60)
            ad = ob.animation_data
            for fc in action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves:
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
            for t, hide in [(0, True), (17, False), (37, True)]:
                ob.hide_render = hide
                ob.keyframe_insert('hide_render', frame=1 + t * (N - 1) / 60)

def cars():
    roads = [((-340, 212.6), (-20, 412.0), 0, 20), ((49, -42), (127, 38), 12, 26),
             (v.street_point(-68, -16.45)[:2], v.street_point(68, -16.45)[:2], 18, 34)]
    for i, (start, end, t0, t1) in enumerate(roads):
        source = next(o for o in scene.objects if o.name.startswith('V122 • car' + str(i)))
        ob = source.copy()
        scene.collection.objects.link(ob)
        ob.name = 'V12 traffic ' + str(i)
        delta = np.subtract(end, start)
        ob.rotation_euler.z = math.atan2(-delta[1], delta[0]) - math.atan2(-.707, -.707)
        def path(t):
            u = (t - t0) % 60
            duration = t1 - t0
            q = min(u / duration, (60 - u) / (60 - duration))
            w = .12
            if q < w: q = (q * q / (2 * w)) / (1 - w)
            elif q > 1 - w: q = 1 - ((1 - q) ** 2 / (2 * w)) / (1 - w)
            else: q = (q - w / 2) / (1 - w)
            x, y = np.array(start) + delta * q
            return (x, -y, .17 if i == 2 else .065 + v.terrain([[x, y]])[0])
        animate(ob, 'location', path)

def build():
    configure()
    v.key = keyed
    v.stone = v.material('Granite', (.79, .75, .67), .64, 'concrete_tiles_02', 4)
    v.brick = v.material('Brick', (.84, .32, .2), .76, 'red_brick_03', 2.5)
    v.grass = v.material('Deep lawn', (.135, .31, .095), .86, 'leafy_grass', 3.5)
    v.asphalt = v.material('Asphalt', (.27, .31, .36), .87, 'asphalt_02', 4.)
    v.paint = v.material('Thermoplastic', (.85, .84, .77), .51)
    v.mirror = v.material('Bailu mirror', (.012, .115, .092), .062)
    v.sea = v.material('Bay', (.014, .067, .098), .091)
    v.append_campus(v.pads())
    import v12_west, v126_site, v126_central_courts
    v.site(); v.landscape(); v.architecture(); v12_west.build(v); v.signs()
    v126_central_courts.build(v)
    v.plant(v126_site.groves(v.PLACEMENT))
    v.lanterns()
    point = bpy.data.lights['Warm kerb pool']
    point.animation_data_clear()
    animate(point, 'energy', lambda t: 108 * lamps(t))
    for bank in range(1, 4):
        src = point.copy()
        src.animation_data_clear()
        animate(src, 'energy', lambda t: 108 * lamps((t - .28 * bank) % 60))
        for j in range(bank, 320, 4):
            bpy.data.objects[f'Verge {j + 1:03d}'].data = src
    wet_paving()
    cam = camera()
    shower(cam); cars()
    world = sky()
    scene.frame_set(1)
    v.cinema_grade(world)
    tree = scene.compositing_node_group
    for node in list(tree.nodes):
        if node.bl_idname == 'CompositorNodeGlare':
            node.inputs['Threshold'].default_value = 1.15
            if node.inputs.get('Smoothness') is not None: node.inputs['Smoothness'].default_value = .45
        elif node.bl_idname == 'CompositorNodeImage' and node.image:
            node.image.pack()
            scale = tree.nodes.new('CompositorNodeScale')
            for mode in ('RENDER_SIZE', 'Render Size'):
                try:
                    scale.inputs['Type'].default_value = mode
                    break
                except (TypeError, ValueError): continue
            else: raise RuntimeError('5.2 scale menu')
            for wire in list(node.outputs['Image'].links):
                tree.links.new(scale.outputs[0], wire.to_socket)
            tree.links.new(node.outputs['Image'], scale.inputs[0])
    scene.frame_set(1)
    bpy.context.view_layer.update()
    assert not any('west_signs' in img.filepath.lower() for img in bpy.data.images)
    assert not any(o.name.startswith('SF4_') for o in scene.objects)
    assert not any(o.name.startswith(('East gate granite', 'East gate cap')) for o in scene.objects)
    assert any(o.name.startswith('PB6_') for o in scene.objects)
    assert any(o.name.startswith('PB6_PhoenixBenches') for o in scene.objects)
    assert not any(o.name.startswith('V113 •') or any(tag in o.name.lower() for tag in
                   ('west_retail', 'snack street', '蜜雪冰城', '华大西街', '沙县', '见福')) for o in scene.objects)
    assert 'V122 • Duishan road and crossings' in scene.objects
    bpy.ops.file.pack_all()
    missing = [img.name for img in bpy.data.images if img.users and img.source == 'FILE' and not img.packed_file]
    if missing: raise RuntimeError(('Unpacked images', missing))
    assert len(v.PLACEMENT['lamps']) == 320
    assert all(w.is_valid for w in tree.links)
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER), compress=True, relative_remap=False)
    assert MASTER.stat().st_size > 1_000_000
    MASTER.chmod(0o444)
    print('V12.6 MASTER READY', MASTER, flush=True)

if __name__ == '__main__': build()
