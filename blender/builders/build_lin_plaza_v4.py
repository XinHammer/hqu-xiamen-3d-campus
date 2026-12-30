"""Lin Plaza Academic Exchange Center V4 geometry and material export ONLY.
No render operator; Colab drives a separate Cycles renderer.

blender -b --factory-startup --python-exit-code 1 -P blender/build_lin_plaza_v4.py -- --variant both
"""
from pathlib import Path
from mathutils import Vector
import argparse
import hashlib
import json
import math
import sys
import bpy

HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(BLENDER_DIR / 'modules'))
import lin_plaza_v4 as lp

# Lin Plaza architectural finishes — ALL direct linear RGB Base Color (ZERO ShaderNodeMix!)
LP_EXTRA_FINISHES = {
    'white_wall':   ((0.765, 0.762, 0.748), 0.62, 0.0),
    'blue_tile':    ((0.185, 0.365, 0.565), 0.46, 0.04),
    'terra_louver': ((0.355, 0.132, 0.092), 0.70, 0.0),
    'roof_slate':   ((0.135, 0.145, 0.160), 0.66, 0.12),
    'roof_terrace': ((0.565, 0.548, 0.512), 0.80, 0.0),
    'granite_curb': ((0.445, 0.448, 0.442), 0.72, 0.0),
    'granite_black':((0.036, 0.039, 0.042), 0.24, 0.08),
    'cobble':       ((0.285, 0.292, 0.285), 0.86, 0.0),
    'hedge':        ((0.072, 0.155, 0.058), 0.88, 0.0),
    'dark_fascia':  ((0.075, 0.078, 0.084), 0.42, 0.30),
    'dark_soffit':  ((0.068, 0.072, 0.078), 0.74, 0.10),
    'lantern_red':  ((0.640, 0.048, 0.038), 0.42, 0.05),
    'maroon_stele': ((0.145, 0.042, 0.035), 0.22, 0.08),
    'bronze_strip': ((0.165, 0.148, 0.108), 0.42, 0.45),
    'gold_callig':  ((0.885, 0.635, 0.215), 0.28, 0.85),
    'gold_sub':     ((0.465, 0.395, 0.265), 0.44, 0.55),
    'mullion_green':((0.088, 0.185, 0.165), 0.38, 0.52),
    'pav_glass':    ((0.265, 0.395, 0.385), 0.12, 0.18),
    'pond_water':   ((0.055, 0.148, 0.095), 0.08, 0.18),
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
    for key, (color, rough, metal) in LP_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        bs = m.node_tree.nodes['Principled BSDF']
        if key in ('white_wall', 'granite_curb', 'roof_terrace', 'cobble'):
            microfinish(m, 140 if key != 'cobble' else 55, 0.11, 0.0008 if key != 'cobble' else 0.004)
        elif key in ('blue_tile', 'terra_louver', 'roof_slate'):
            microfinish(m, 190, 0.08, 0.0009)
        elif key in ('maroon_stele', 'granite_black'):
            microfinish(m, 220, 0.04, 0.0002)
        elif key == 'pav_glass':
            bs.inputs['Transmission Weight'].default_value = 0.42
            bs.inputs['IOR'].default_value = 1.5
            bs.inputs['Coat Weight'].default_value = 0.30
            bs.inputs['Coat Roughness'].default_value = 0.08
        elif key == 'pond_water':
            bs.inputs['Transmission Weight'].default_value = 0.58
            bs.inputs['IOR'].default_value = 1.333
            bs.inputs['Coat Weight'].default_value = 0.35
            bs.inputs['Coat Roughness'].default_value = 0.06
            microfinish(m, 4.2, 0.05, 0.012)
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
    col = lp.build(mats)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | LinPlaza camera', bpy.data.cameras.new('V4 lp lens'))
        scene.collection.objects.link(cam)
        scene.camera = cam

    def bp(p):
        return Vector((p[0], -p[2], p[1]))

    cam.location = bp(view['pos'])
    cam.rotation_euler = (bp(view['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.shift_y = view.get('shiftY', 0)
    cam.data.lens = cam.data.sensor_height / (2 * math.tan(math.radians(view['vfov']) / 2))
    cam.data.clip_end = 3000
    cam.data.clip_start = 0.20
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
    # Also make V4_pav_glass blended alpha during GLB export and restore after
    pav_m = bpy.data.materials.get('V4_pav_glass')
    saved_alpha = None
    with PortableMaterials(col):
        if pav_m:
            bs = pav_m.node_tree.nodes['Principled BSDF']
            saved_alpha = bs.inputs['Alpha'].default_value
            bs.inputs['Alpha'].default_value = 0.66
            pav_m.surface_render_method = 'BLENDED'
        try:
            return write_glb(col, path)
        finally:
            if pav_m and saved_alpha is not None:
                pav_m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = saved_alpha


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
    assert faces > 10000 and 'KHR_draco_mesh_compression' in info.get('extensionsUsed', [])
    return dict(**digest(path), triangles=faces, meshes=len(info['meshes']), materials=len(info['materials']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', choices=['clay', 'finish', 'both'], default='both')
    ap.add_argument('--out', type=Path, default=ROOT / 'build_out')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = args.out.resolve()
    manifest = out / 'calibration/lin_plaza/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_lin_plaza_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(read('calibration/lin_plaza/v4_cameras.json')['F_ne_front'] if (ROOT / 'calibration/lin_plaza/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/lin_plaza_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/lin_plaza_v4.py',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
        HERE / 'modules/lin_plaza_inscription_v4.json',
        ROOT / 'calibration/lin_plaza/v4_cameras.json',
    ]
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(lp.ORIGIN),
        yaw_deg=round(math.degrees(lp.YAW), 5),
        rotunda_center_blender=list(lp.ROT_C_B),
        rotunda_drum_radius_m=lp.ROT_R_DRUM,
        rotunda_height_m=lp.ROT_ROOF_Z,
        hotel_parapet_height_m=lp.HOTEL_PARAPET_Z,
        elevator_tower_height_m=lp.ELEV_TOP_Z,
        pavilion_height_m=lp.PAV_TOP_Z,
        bridge_deck_height_m=lp.BRIDGE_DECK_Z,
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
