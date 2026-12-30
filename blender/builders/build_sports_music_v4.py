"""Sports Complex (Track Grandstand + Badminton/Tennis Hall) & Libicong Music & Dance College V4
geometry and material export ONLY. No render operator; Colab drives a separate Cycles renderer.

blender -b --factory-startup --python-exit-code 1 -P blender/build_sports_music_v4.py -- --variant both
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
import sports_music_v4 as sm

# Sports & Music V4 architectural finishes — ALL direct linear RGB Base Color (ZERO ShaderNodeMix!)
SM_EXTRA_FINISHES = {
    # Gym (羽网多功能球馆) finishes
    'gym_white_tile':   ((0.775, 0.782, 0.790), 0.56, 0.0),   # Crisp cool-white vertical ceramic mosaic tile
    'gym_dark_tile':    ((0.148, 0.155, 0.162), 0.62, 0.0),   # Deep charcoal mosaic recessed NE bays & plinth
    'gym_roof_metal':   ((0.635, 0.655, 0.675), 0.36, 0.58),  # Standing-seam silver-grey metal roof skin
    'gym_skylight':     ((0.560, 0.640, 0.700), 0.24, 0.16),  # Longitudinal roof skylight polycarbonate bands
    'gym_door_grey':    ((0.285, 0.305, 0.325), 0.44, 0.45),  # Matte steel exit doors & dark awnings
    # Stadium Grandstand (田径场看台) finishes
    'stand_concrete':   ((0.695, 0.662, 0.625), 0.74, 0.0),   # Warm off-white architectural curved concrete drum & fascia
    'stand_tier':       ((0.545, 0.538, 0.525), 0.80, 0.0),   # Weathered light-grey stepped concrete bleachers
    'stand_seat_pink':  ((0.685, 0.535, 0.515), 0.76, 0.0),   # Pale weathered dusty-rose concrete/seat rows (#029/#031)
    'stand_seat_mint':  ((0.535, 0.625, 0.590), 0.76, 0.0),   # Pale weathered mint-sage outer bleacher seat rows (#029/#031)
    'stand_canopy_blue':((0.205, 0.545, 0.765), 0.32, 0.42),  # Vivid sky-blue central canopy skylight panels (#029/#031/#032)
    'stand_canopy_rust':((0.255, 0.145, 0.115), 0.58, 0.46),  # Weathered dark terracotta-brown ribbed steel canopy wings (#029/#031/#032)
    'stand_truss_dark': ((0.165, 0.185, 0.205), 0.38, 0.72),  # Exposed dark grey steel space-frame truss & mullions
    'stand_beam_silver':((0.465, 0.490, 0.515), 0.36, 0.64),  # Elevated perimeter steel box-girder wing beams
    'track_red':        ((0.435, 0.135, 0.105), 0.82, 0.0),   # EPDM athletic running track datum border
    'turf_green':       ((0.135, 0.275, 0.118), 0.88, 0.0),   # Football pitch surround & landscaped hillside lawn
    'turf_pitch_light': ((0.155, 0.345, 0.125), 0.86, 0.0),   # Bright mowed artificial turf stripe (#034)
    'turf_pitch_dark':  ((0.088, 0.215, 0.082), 0.88, 0.0),   # Dark mowed artificial turf stripe (#034)
    'turf_sector':      ((0.105, 0.175, 0.088), 0.90, 0.0),   # Throwing sector landing grass wedge (#034)
    'line_white':       ((0.895, 0.905, 0.910), 0.52, 0.0),   # Crisp white athletic track lanes & FIFA pitch markings
    'sand_pit':         ((0.640, 0.560, 0.420), 0.92, 0.0),   # Long-jump / triple-jump sand landing pits
    'mat_blue':         ((0.140, 0.440, 0.740), 0.62, 0.0),   # Sky-blue high-jump protective landing mats (#034)
    'fence_green':      ((0.085, 0.205, 0.125), 0.48, 0.42),  # Dark-green stadium perimeter steel fence
    # Libicong Music & Dance College + Concert Hall finishes
    'fujian_granite':   ((0.648, 0.635, 0.610), 0.68, 0.0),   # Smooth horizontally coursed light beige-grey Fujian granite
    'fujian_granite_dk':((0.465, 0.455, 0.438), 0.74, 0.0),   # Darker alternating granite banding & coping
    'rustic_granite':   ((0.420, 0.412, 0.398), 0.84, 0.0),   # Split-face rusticated lower granite plinth
    'piano_ribbon':     ((0.805, 0.812, 0.818), 0.42, 0.18),  # Bright white aluminum louver-band piano ribbons
    'piano_glass':      ((0.205, 0.355, 0.485), 0.14, 0.28),  # Blue-tinted reflective curtain-wall glazing
    'frosted_glass':    ((0.580, 0.675, 0.680), 0.28, 0.12),  # 3F translucent sea-green U-channel glass gallery
    'skylight_glass':   ((0.440, 0.565, 0.625), 0.18, 0.20),  # S-wave arched entrance skylight glass
    'terracotta_roof':  ((0.485, 0.235, 0.170), 0.76, 0.0),   # Warm terracotta-red piano roof decks (Esri z19 verified)
    'sign_chrome':      ((0.780, 0.795, 0.810), 0.22, 0.86),  # Brushed stainless 3D raised 「李碧葱音乐舞蹈大楼」 lettering
    'plaza_granite':    ((0.590, 0.592, 0.585), 0.76, 0.0),   # Light grey granite entrance steps & plaza paving
    'curb_dark':        ((0.290, 0.298, 0.305), 0.78, 0.0),   # Dark granite retaining planter walls & curbs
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
    for key, (color, rough, metal) in SM_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        bs = m.node_tree.nodes['Principled BSDF']
        if key in ('gym_white_tile', 'gym_dark_tile'):
            microfinish(m, 195, 0.08, 0.00055)
        elif key in ('fujian_granite', 'fujian_granite_dk', 'rustic_granite', 'stand_concrete', 'stand_tier', 'stand_seat_pink', 'stand_seat_mint', 'plaza_granite', 'curb_dark'):
            microfinish(m, 120 if key != 'rustic_granite' else 82, 0.12, 0.0022 if key == 'rustic_granite' else 0.0010)
        elif key in ('terracotta_roof', 'stand_canopy_rust', 'track_red', 'turf_green', 'turf_pitch_light', 'turf_pitch_dark', 'turf_sector', 'sand_pit'):
            microfinish(m, 95, 0.10, 0.0011)
        elif key in ('piano_glass', 'frosted_glass', 'skylight_glass'):
            bs.inputs['Transmission Weight'].default_value = {'piano_glass': 0.35, 'frosted_glass': 0.25, 'skylight_glass': 0.42}[key]
            bs.inputs['IOR'].default_value = 1.5
            bs.inputs['Coat Weight'].default_value = 0.35
            bs.inputs['Coat Roughness'].default_value = 0.07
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
    col = sm.build(mats)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | SportsMusic camera', bpy.data.cameras.new('V4 sm lens'))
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
    manifest = out / 'calibration/sports_music/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_sports_music_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(read('calibration/sports_music/v4_cameras.json')['A_sports_aerial'] if (ROOT / 'calibration/sports_music/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/sports_music_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/sports_music_v4.py',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
        HERE / 'modules/sports_music_signs_v4.json',
        ROOT / 'calibration/sports_music/v4_cameras.json',
    ]
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(sm.ORIGIN),
        buildings=['way_410478467', 'gym_yuwang_hall', 'libicong_music_wing', 'libicong_concert_hall'],
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
