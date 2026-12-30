"""North Student Apartments & Zijing Twin Canteens V4 (12 Buildings) geometry and material export ONLY.
No render operator; Colab drives a separate Cycles renderer.

blender -b --factory-startup --python-exit-code 1 -P blender/build_north_dorms_v4.py -- --variant both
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
import north_dorms_v4 as nd

# North Dorms & Zijing Canteens V4 architectural finishes — ALL direct linear RGB Base Color (ZERO ShaderNodeMix!)
ND_EXTRA_FINISHES = {
    'roof_buff':       ((.706, .592, .472), .82, 0.0),
    'roof_peach':      ((.722, .435, .308), .80, 0.0),
    'bitumen':         ((.083, .081, .087), .89, 0.0),
    'bitumen_light':   ((.151, .143, .146), .86, 0.0),
    'palm_green':      ((.039, .128, .055), .82, 0.0),
    'ct_white':        ((0.790, 0.786, 0.768), 0.58, 0.0),   # Cool off-white exterior stucco (CT1, CT2, ZJ3)
    'ct_cream':        ((0.775, 0.742, 0.665), 0.62, 0.0),   # Warm ivory-cream exterior stucco (CT3, CT4, ZJ2)
    'ly_white':        ((0.835, 0.828, 0.805), 0.56, 0.0),   # Crisp pure warm-white precast/stucco (莲苑, 梅苑)
    'tile_grey':       ((0.355, 0.362, 0.368), 0.68, 0.0),   # Recessed dark-grey ceramic brick spandrel tiles
    'terracotta_trim': ((0.525, 0.215, 0.145), 0.68, 0.0),   # Warm terracotta roof coping trim (CT3/CT4)
    'canteen_ochre':   ((0.685, 0.415, 0.185), 0.62, 0.0),   # Signature warm golden-ochre terracotta cladding (ZC1/ZC2)
    'canteen_white':   ((0.815, 0.810, 0.795), 0.60, 0.0),   # Pure architectural white canteen fascia & rear mass
    'terracotta_pave': ((0.465, 0.175, 0.125), 0.76, 0.0),   # Brick-red dining terrace & outdoor stair tiles
    'granite_grey':    ((0.415, 0.422, 0.418), 0.74, 0.0),   # Fujian grey granite entrance steps & pond curb
    'mullion_green':   ((0.082, 0.225, 0.188), 0.36, 0.52),  # Signature HQU jade-green aluminum frames & doors
    'mullion_dark':    ((0.105, 0.115, 0.122), 0.34, 0.58),  # Dark charcoal-bronze aluminum mullions & doors
    'louver_dark':     ((0.185, 0.198, 0.210), 0.42, 0.52),  # Dark charcoal aluminum sunshade & AC louvers
    'recess_dark':     ((0.075, 0.082, 0.090), 0.86, 0.0),   # Deep shadow backing for pierced vents & sky-pockets
    'glazing_purple':  ((0.185, 0.155, 0.275), 0.12, 0.22),  # Lianyuan 2F purple-tinted ribbon window glass
    'grille_silver':   ((0.610, 0.630, 0.648), 0.30, 0.74),  # Stainless steel railings, ramps & security bars
    'ac_white':        ((0.720, 0.725, 0.730), 0.48, 0.16),  # White AC condenser outdoor housing
    'roof_deck':       ((0.555, 0.550, 0.532), 0.82, 0.0),   # Waterproof light concrete roof terrace
    'solar_blue':      ((0.068, 0.118, 0.225), 0.22, 0.38),  # Rooftop solar collector panels (ZC1 & dorm roofs)
    'lawn_green':      ((0.155, 0.275, 0.118), 0.88, 0.0),   # Campus lawn triangles
    'sign_silver':     ((0.695, 0.715, 0.730), 0.28, 0.64),  # Brushed-aluminum estate plaque plate
    'sign_ochre':      ((0.695, 0.395, 0.065), 0.44, 0.12),  # Warm golden-ochre plaque stripe
    'sign_dark':       ((0.105, 0.075, 0.062), 0.34, 0.48),  # Dark charcoal-bronze plaque numerals & lettering
    'sign_maroon':     ((0.385, 0.068, 0.078), 0.40, 0.18),  # Deep maroon-crimson 3D canteen lettering (紫荆一/二/三餐厅)
    'screen_maroon':   ((0.265, 0.055, 0.052), 0.54, 0.05),  # Burgundy courtyard entrance screen wall (CT1 毓秀侨苑)
    'sign_gold':       ((0.785, 0.545, 0.145), 0.30, 0.78),  # Metallic gold calligraphy lettering (毓秀侨苑)
    # Ground-level micro-landmarks (2026-12-26 survey: 04 刺桐苑立石碑 + 05 毓秀侨苑大门与文化墙)
    'weathered_granite': ((0.148, 0.112, 0.082), 0.86, 0.0),  # Natural brownish-grey weathered Fujian granite boulder
    'vermillion':        ((0.585, 0.058, 0.042), 0.38, 0.06), # Vermilion incised calligraphy lacquer (刺桐苑)
    'bark':              ((0.095, 0.068, 0.048), 0.88, 0.0),  # Shrub stems & dark planting soil
    'tea_leaf':          ((0.055, 0.148, 0.044), 0.82, 0.0),  # Warm olive-green ornamental shrub canopy
    'hedge':             ((0.028, 0.098, 0.036), 0.84, 0.0),  # Deep shaded shrub foliage
    'bin_housing':       ((0.068, 0.305, 0.455), 0.38, 0.34), # Sky-blue steel 4-bay waste sorting kiosk housing & lids
    'bin_blue':          ((0.062, 0.195, 0.355), 0.42, 0.24), # Recyclables bin front door (blue)
    'bin_teal':          ((0.026, 0.195, 0.115), 0.42, 0.24), # Food waste bin front door (emerald-teal)
    'bin_red':           ((0.415, 0.058, 0.078), 0.42, 0.24), # Hazardous waste bin front door (crimson-red)
    'bin_amber':         ((0.585, 0.285, 0.032), 0.42, 0.24), # Other waste bin front door (amber-ochre)
    'ink_black':         ((0.032, 0.034, 0.038), 0.85, 0.05), # Deep matte black granite core & bin apertures
    'polished_black':    ((0.058, 0.060, 0.064), 0.22, 0.08), # Polished charcoal-black granite wall slabs (毓秀侨苑)
    'lacquer_red':       ((0.365, 0.045, 0.042), 0.28, 0.42), # 3D dark-red lacquered metal calligraphy (毓秀侨苑)
    'pot_terra':         ((0.265, 0.092, 0.048), 0.76, 0.0),  # Reddish terracotta ceramic planter pots
    'brick_ash':         ((0.175, 0.178, 0.182), 0.80, 0.0),  # Cool ash-grey split face brick on gate pillars
    'lamp_warm':         ((0.920, 0.725, 0.340), 0.24, 0.0),  # Warm yellow frosted glass globe pillar lamps
    'gate_red':          ((0.540, 0.065, 0.055), 0.36, 0.48), # Vermilion-red steel lattice community gate
    'bronze_dark':       ((0.085, 0.062, 0.050), 0.34, 0.62), # Dark bronze gate stiles & spear finials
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
    for key, (color, rough, metal) in ND_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        if key == 'weathered_granite':
            microfinish(m, 285, .27, .0022)
        if key == 'lamp_warm':
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value = (*color, 1)
            bs.inputs['Emission Strength'].default_value = .38
        if key in ('ct_white', 'ct_cream', 'ly_white', 'canteen_white', 'canteen_ochre'):
            microfinish(m, 175, 0.08, 0.00055)
        elif key in ('tile_grey', 'granite_grey', 'terracotta_pave', 'roof_deck', 'lawn_green'):
            microfinish(m, 125, 0.11, 0.0010)
        elif key == 'glazing_purple':
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Transmission Weight'].default_value = 0.35
            bs.inputs['IOR'].default_value = 1.5
            bs.inputs['Coat Weight'].default_value = 0.30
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
    col = nd.build(mats)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | NorthDorms camera', bpy.data.cameras.new('V4 nd lens'))
        scene.collection.objects.link(cam)
        scene.camera = cam

    def bp(p):
        return Vector((p[0], -p[2], p[1]))

    cam.location = bp(view['pos'])
    cam.rotation_euler = (bp(view['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.shift_y = view.get('shiftY', 0)
    cam.data.lens = cam.data.sensor_height / (2 * math.tan(math.radians(view['vfov']) / 2))
    cam.data.clip_end = 3500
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
    assert faces > 30000 and 'KHR_draco_mesh_compression' in info.get('extensionsUsed', [])
    return dict(**digest(path), triangles=faces, meshes=len(info['meshes']), materials=len(info['materials']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', choices=['clay', 'finish', 'both'], default='both')
    ap.add_argument('--out', type=Path, default=ROOT / 'build_out')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = args.out.resolve()
    manifest = out / 'calibration/north_dorms/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_north_dorms_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(read('calibration/north_dorms/v4_cameras.json')['A_aerial_overview'] if (ROOT / 'calibration/north_dorms/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/north_dorms_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/north_dorms_v4.py',
        HERE / 'modules/north_dorms_ground_v4.json',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
        HERE / 'modules/north_dorms_signs_v4.json',
        ROOT / 'calibration/north_dorms/v4_cameras.json',
    ]
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(nd.ORIGIN),
        buildings=[
            'rel_6140059', 'rel_6140060', 'rel_6140061', 'rel_6140086',
            'rel_6140087', 'zijing_dorm_3', 'zijing_dorm_1', 'lianyuan_dorm_b',
            'lianyuan_dorm_c', 'rel_6140125', 'zijing_canteen_1', 'zijing_canteen_2',
        ],
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
