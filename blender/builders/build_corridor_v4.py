"""683m Corridor V4 geometry and material export ONLY. No render operator; Colab drives a separate renderer.

blender -b --factory-startup --python-exit-code 1 -P blender/build_corridor_v4.py -- --variant both
"""
from pathlib import Path
from mathutils import Vector
import argparse, hashlib, json, math, sys
import bpy

HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(BLENDER_DIR / 'modules'))
import corridor_v4 as corr

# Corridor-specific Fujian sesame-grey granite, Minnan red brick, crimson stair towers & silver aluminum finishes
# (All direct Base Color, zero ShaderNodeMix!)
CORRIDOR_EXTRA_FINISHES = {
    'granite0':      ((0.505, 0.502, 0.492), 0.66, 0.0),
    'granite1':      ((0.468, 0.466, 0.458), 0.69, 0.0),
    'granite2':      ((0.432, 0.430, 0.424), 0.72, 0.0),
    'granite_rough': ((0.410, 0.404, 0.392), 0.85, 0.0),
    'concrete_grey': ((0.525, 0.522, 0.508), 0.74, 0.0),
    'silver_canopy': ((0.545, 0.568, 0.592), 0.34, 0.58),
    'truss_steel':   ((0.455, 0.482, 0.508), 0.36, 0.62),
    'tower_crimson': ((0.563, 0.142, 0.135), 0.67, 0.0),
    'tower_fired':   ((0.514, 0.124, 0.118), 0.71, 0.0),
    'tower_base':    ((0.354, 0.077, 0.065), 0.75, 0.0),
    'roof_well':     ((0.077, 0.068, 0.063), 0.90, 0.0),
    'roof_cream':    ((0.715, 0.638, 0.532), 0.77, 0.0),
    'terra_tile':    ((0.526, 0.166, 0.131), 0.68, 0.0),
    'coping':        ((0.798, 0.774, 0.715), 0.65, 0.0),
    'bridge_white':  ((0.811, 0.817, 0.802), 0.43, 0.23),
    'frame_grey':    ((0.237, 0.220, 0.209), 0.81, 0.0),
    'brick_wall':    ((0.285, 0.088, 0.068), 0.78, 0.0),
    'brick_paving':  ((0.395, 0.155, 0.118), 0.76, 0.0),
}


def _data_path(rel):
    cand = ROOT / ('web/' + rel if rel.startswith('public/') else rel)
    return cand if cand.is_file() else ROOT / rel


def read(rel):
    return json.loads(_data_path(rel).read_text(encoding='utf8'))


def digest(path):
    return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def material(name, rgb, rough=0.65, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    return m


def palette(clay):
    if clay:
        from collections import defaultdict
        mat = material('V4_White_Clay', (0.753, 0.753, 0.753), 0.89)
        return defaultdict(lambda: mat)
    from hero_materials_v4 import architecture, microfinish
    mats = architecture(material)
    for key, (color, rough, metal) in CORRIDOR_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        if key.startswith(('granite', 'tower_')) or key in ('concrete_grey', 'brick_wall', 'brick_paving', 'terra_tile', 'roof_cream'):
            freq = 85 if key == 'granite_rough' else 155
            amp = 0.15 if key == 'granite_rough' else 0.105
            depth = 0.0032 if key == 'granite_rough' else 0.00085
            microfinish(m, freq, amp, depth)
        mats[key] = m
    return mats


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0


def build(clay):
    mats = palette(clay)
    col = corr.build(mats)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | Corridor camera', bpy.data.cameras.new('V4 corridor lens'))
        scene.collection.objects.link(cam)
        scene.camera = cam

    def bp(p):
        return Vector((p[0], -p[2], p[1]))

    cam.location = bp(view['pos'])
    cam.rotation_euler = (bp(view['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.shift_y = view.get('shiftY', 0)
    cam.data.lens = cam.data.sensor_height / (2 * math.tan(math.radians(view['vfov']) / 2))
    cam.data.clip_end = 4500
    cam.data.clip_start = 0.25
    scene.render.resolution_x, scene.render.resolution_y = view['size']
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'


def daylight():
    # Xiamen 24.606319 N, declination -12 deg, apparent solar time 14:50 (hour angle +42.5) — shared V4 benchmark
    lat, dec, h = map(math.radians, (24.606319, -12, 42.5))
    v = Vector((
        -math.cos(dec) * math.sin(h),
        math.cos(lat) * math.sin(dec) - math.sin(lat) * math.cos(dec) * math.cos(h),
        math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(h),
    ))
    light = bpy.data.lights.new('Xiamen | 14h50 solar', 'SUN')
    light.energy = 3.15
    light.angle = math.radians(1.15)
    light.color = (1.0, 0.876, 0.718)
    sun = bpy.data.objects.new('Xiamen | south-west', light)
    sun.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(sun)
    world = bpy.data.worlds.new('Coastal daylight')
    world.use_nodes = True
    bpy.context.scene.world = world
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.57, 0.709, 0.93, 1.0)
    bg.inputs['Strength'].default_value = 0.79


def export_glb(col, path):
    from hero_materials_v4 import PortableMaterials
    with PortableMaterials(col):
        return write_glb(col, path)


def write_glb(col, path):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = col.objects[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(path), export_format='GLB', use_selection=True,
        export_apply=True, export_extras=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,
        export_draco_position_quantization=18,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
        export_cameras=False, export_lights=False,
    )
    assert 'FINISHED' in result
    blob = path.read_bytes()
    assert blob[:4] == b'glTF' and int.from_bytes(blob[8:12], 'little') == len(blob)
    info = json.loads(blob[20:20 + int.from_bytes(blob[12:16], 'little')])
    faces = sum(info['accessors'][p['indices']]['count'] // 3 for m in info['meshes'] for p in m['primitives'])
    assert faces > 20000 and 'KHR_draco_mesh_compression' in info.get('extensionsUsed', [])
    return dict(**digest(path), triangles=faces, meshes=len(info['meshes']), materials=len(info['materials']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', choices=['clay', 'finish', 'both'], default='both')
    ap.add_argument('--out', type=Path, default=ROOT / 'build_out')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = args.out.resolve()
    manifest = out / 'calibration/corridor/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_corridor_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(read('calibration/corridor/v4_cameras.json')['P_lakeside_depth'] if (ROOT / 'calibration/corridor/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/corridor_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/corridor_v4.py',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
        _data_path('public/data/campus.json'),
        ROOT / 'calibration/corridor/v4_cameras.json',
    ]
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(corr.ORIGIN),
        yaw_deg=round(math.degrees(corr.YAW), 5),
        lakeside_length_m=round(corr.LAKESIDE_LEN, 4),
        lakeside_tower_count=len(corr.LAKESIDE_TOWER_US),
        spine_red_tower_pairs=len(corr.SPINE_TOWER_US),
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
