"""Phoenix Dorms 1#-5# & Phoenix Student Canteen V4 geometry and material export ONLY.
No render operator; Colab drives a separate Cycles renderer.

blender -b --factory-startup --python-exit-code 1 -P blender/build_phoenix_dorms_v4.py -- --variant both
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
import phoenix_dorms_v4 as phx

# Phoenix Zone V4 architectural finishes — ALL direct linear RGB Base Color (ZERO ShaderNodeMix!)
PHX_EXTRA_FINISHES = {
    'dorm_white':      ((0.765, 0.780, 0.798), 0.56, 0.0),   # Cool off-white exterior ceramic mosaic tile
    'dorm_white_alt':  ((0.720, 0.736, 0.755), 0.60, 0.0),   # Subtle shaded tile variation
    'dorm_band_grey':  ((0.410, 0.458, 0.505), 0.58, 0.0),   # Cool blue-grey ceramic tile floor belt stripes
    'dorm_base_grey':  ((0.325, 0.355, 0.382), 0.66, 0.0),   # Ground-floor dark cool-grey ceramic tile base
    'dorm_red':        ((0.465, 0.095, 0.088), 0.58, 0.05),  # Crimson roof-trellis corner corbel & donor relief
    'canteen_white':   ((0.805, 0.802, 0.785), 0.62, 0.0),   # Pure architectural white stucco/concrete
    'canteen_stone':   ((0.425, 0.432, 0.428), 0.74, 0.0),   # Horizontal fluted grey Fujian granite cladding
    'canteen_stone_dk':((0.265, 0.272, 0.270), 0.78, 0.0),   # Dark grey granite colonnade plinth bases
    'rubble_stone':    ((0.335, 0.305, 0.268), 0.86, 0.0),   # Rustic split-stone hillside retaining wall
    'terracotta_pave': ((0.445, 0.165, 0.125), 0.76, 0.0),   # Brick-red courtyard & arcade tile paving
    'mullion_green':   ((0.082, 0.215, 0.185), 0.36, 0.52),  # Signature HQU jade-green aluminum frames & doors
    'bronze_rail':     ((0.115, 0.082, 0.064), 0.38, 0.62),  # Dark espresso-bronze steel railings & skybridge truss
    'sign_silver':     ((0.680, 0.700, 0.715), 0.30, 0.62),  # Brushed aluminum plaque field (1#-5# signs)
    'sign_ochre':      ((0.675, 0.365, 0.055), 0.46, 0.12),  # Warm golden-ochre horizontal stripe ("凤凰苑")
    'sign_dark':       ((0.110, 0.072, 0.058), 0.34, 0.48),  # Dark bronze-charcoal 3D numerals & plaque text
    'sign_blue':       ((0.078, 0.215, 0.495), 0.42, 0.15),  # Royal-blue dining hall fascia signboards
    'sign_white':      ((0.840, 0.840, 0.835), 0.45, 0.05),  # White clinic skybridge signboard & white lettering
    'roof_deck':       ((0.652, 0.548, 0.442), 0.82, 0.0),   # Waterproof light concrete roof terrace
    'lawn_green':      ((0.145, 0.265, 0.115), 0.88, 0.0),   # Sloped green-roof ramp & embankment grass
    'ac_white':        ((0.710, 0.715, 0.720), 0.48, 0.18),  # AC condenser unit housing
    'grille_silver':   ((0.580, 0.600, 0.618), 0.32, 0.72),  # Stainless/galvanized security bars & handrails
    # Dorm 1# Student Affairs Hall ground micro-landmark (2026-12-26 photo 06)
    'hall_granite_dk': ((0.145, 0.148, 0.152), 0.72, 0.04),  # Dark charcoal-grey Fujian granite 4-step terrace & planters
    'hall_alu_grey':   ((0.235, 0.248, 0.262), 0.34, 0.58),  # Modern brushed dark pewter-grey aluminum portal frame
    'hall_alu_dark':   ((0.105, 0.112, 0.120), 0.38, 0.52),  # Deep dark graphite inner portal reveal & window mullions
    'hall_sign_red':   ((0.565, 0.068, 0.072), 0.30, 0.28),  # Raised 3D crimson-red fascia lettering (学生事务办事大厅)
    'hall_wood':       ((0.245, 0.145, 0.088), 0.68, 0.0),   # Horizontal slatted wood-tone front planter bench
    'hall_interior':   ((0.785, 0.768, 0.715), 0.72, 0.0),   # Bright warm cream-white interior hall wall & ceiling
    'hall_desk_green': ((0.295, 0.445, 0.185), 0.56, 0.0),   # Bright olive-green interior service counter panels
    'hall_light_warm': ((0.955, 0.910, 0.785), 0.22, 0.0),   # Warm illuminated interior ceiling downlights & fascia glow
    'hall_frosted':    ((0.765, 0.795, 0.805), 0.24, 0.12),  # Frosted horizontal privacy glass band across entrance doors
    'hall_hedge':      ((0.062, 0.175, 0.048), 0.84, 0.0),   # Trimmed bright-green boxwood shrubs in terrace planters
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
    for key, (color, rough, metal) in PHX_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        if key in ('dorm_white', 'dorm_white_alt', 'dorm_band_grey', 'dorm_base_grey'):
            microfinish(m, 185, 0.08, 0.00055)
        elif key in ('canteen_stone', 'canteen_stone_dk', 'rubble_stone'):
            microfinish(m, 92 if key == 'rubble_stone' else 135, 0.14, 0.0024 if key == 'rubble_stone' else 0.0011)
        elif key in ('canteen_white', 'terracotta_pave', 'roof_deck', 'lawn_green', 'hall_hedge'):
            microfinish(m, 110, 0.10, 0.0010)
        elif key == 'hall_granite_dk':
            microfinish(m, 160, 0.12, 0.0011)
        elif key == 'hall_light_warm':
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value = (*color, 1)
            bs.inputs['Emission Strength'].default_value = 1.15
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
    col = phx.build(mats)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | Phoenix camera', bpy.data.cameras.new('V4 phx lens'))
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
    manifest = out / 'calibration/phoenix_dorms/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_phoenix_dorms_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(read('calibration/phoenix_dorms/v4_cameras.json')['A_aerial_overview'] if (ROOT / 'calibration/phoenix_dorms/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/phoenix_dorms_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/phoenix_dorms_v4.py',
        HERE / 'modules/phoenix_dorms_ground_v4.json',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
        HERE / 'modules/phoenix_signs_v4.json',
        ROOT / 'calibration/phoenix_dorms/v4_cameras.json',
    ]
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(phx.ORIGIN),
        buildings=['way_410463935', 'way_410463938', 'way_410463940', 'way_410463942', 'way_410470976', 'rel_6140047'],
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
