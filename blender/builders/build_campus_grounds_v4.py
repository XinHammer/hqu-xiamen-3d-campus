"""Campus Core Grounds & Landscape V4 (Sports Courts, Roundabout, South Gate–Admin Tower Plaza, Cross-River Intersections)
geometry and material export ONLY. Zero Blender rendering!

blender -b --factory-startup --python-exit-code 1 -P blender/build_campus_grounds_v4.py -- --variant both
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
import campus_grounds_v4 as cg

# Campus Grounds V4 landscape & sports finishes — ALL direct linear RGB Base Color (ZERO ShaderNodeMix!)
CG_EXTRA_FINISHES = {
    'granite_light':   ((0.620, 0.618, 0.605), 0.74, 0.0),   # Fujian light warm-grey plaza granite
    'granite_dark':    ((0.345, 0.352, 0.358), 0.76, 0.0),   # Charcoal granite concentric/radial inlay bands
    'granite_curb':    ((0.705, 0.698, 0.680), 0.70, 0.0),   # Beveled light granite curbs & pedestal steps
    'curb_red_trim':   ((0.485, 0.215, 0.165), 0.76, 0.0),   # Red-granite roadside curb trim (#19/#33)
    'concrete_warm':   ((0.535, 0.525, 0.505), 0.84, 0.0),   # Stepped retaining wall & concrete aprons
    'court_blue':      ((0.175, 0.305, 0.565), 0.72, 0.0),   # Volleyball cobalt-blue acrylic surround (#19/#27)
    'court_pink':      ((0.695, 0.415, 0.455), 0.74, 0.0),   # Volleyball coral-pink acrylic playing box (#19/#27)
    'court_green':     ((0.145, 0.375, 0.225), 0.74, 0.0),   # Tennis emerald-green surround & Group B green courts
    'court_slate':     ((0.215, 0.310, 0.395), 0.72, 0.0),   # Tennis slate-blue playing interior (#19/#27)
    'court_red':       ((0.525, 0.175, 0.155), 0.74, 0.0),   # Basketball terracotta-red surround & keys (#22/#28)
    'court_teal':      ((0.175, 0.390, 0.325), 0.74, 0.0),   # Basketball sage/teal-green playing floor (#22/#28)
    'line_white':      ((0.865, 0.870, 0.875), 0.62, 0.0),   # Crisp white court lines & zebra crossings
    'line_yellow':     ((0.810, 0.635, 0.145), 0.64, 0.0),   # Tennis yellow outer markings & road centerlines
    'fence_green':     ((0.055, 0.165, 0.088), 0.42, 0.58),  # Dark-green powder-coated steel court fences
    'hoop_white':      ((0.820, 0.835, 0.848), 0.34, 0.45),  # White tubular basketball stanchions & backboard frame
    'backboard_glass': ((0.720, 0.785, 0.825), 0.18, 0.15),  # Frosted tempered-glass basketball backboard
    'hoop_orange':     ((0.790, 0.235, 0.045), 0.36, 0.40),  # Orange steel rim & shooter's square
    'net_dark':        ((0.065, 0.070, 0.075), 0.85, 0.0),   # Tensioned dark tennis/volleyball net mesh
    'lamp_pole':       ((0.215, 0.245, 0.258), 0.38, 0.72),  # Stadium floodlight tapered pole
    'lamp_head':       ((0.880, 0.895, 0.910), 0.22, 0.25),  # LED floodlight luminaire face
    'shelter_blue':    ((0.365, 0.585, 0.745), 0.42, 0.35),  # Sky-blue divider canopy roof & fitness benches
    'turf_emerald':    ((0.135, 0.295, 0.105), 0.90, 0.0),   # Manicured emerald campus lawn
    'hedge_dark':      ((0.055, 0.165, 0.052), 0.88, 0.0),   # Sculpted dark-green boxwood hedge labyrinth
    'hedge_lime':      ((0.265, 0.425, 0.088), 0.86, 0.0),   # Bright golden-lime privet border hedge
    'mulch_soil':      ((0.115, 0.085, 0.062), 0.95, 0.0),   # Dark mulch soil inside palm/tree planting beds
    'flower_red':      ((0.585, 0.068, 0.075), 0.82, 0.0),   # South Gate southern crimson floral crescent
    'flower_gold':     ((0.745, 0.515, 0.065), 0.82, 0.0),   # Golden floral border accents
    'steel_chrome':    ((0.740, 0.760, 0.780), 0.24, 0.85),  # Brushed stainless flagpole shaft & bollard caps
    'flag_red':        ((0.680, 0.045, 0.045), 0.68, 0.0),   # National flag crimson red
    'flag_gold':       ((0.860, 0.640, 0.080), 0.32, 0.78),  # Flagpole finial gold
    'welcome_stone':   ((0.655, 0.575, 0.485), 0.72, 0.0),   # Warm beige Fujian stone welcome wall plinth
    # Phoenix East Outdoor Swimming Pool & Blue/Green Courts Complex (Batch 2 8K drone #009/#010/#012/#013)
    'pool_water':      ((0.105, 0.565, 0.535), 0.14, 0.05),  # Clear aquamarine-turquoise 50m Olympic pool water (#013)
    'pool_lane_line':  ((0.845, 0.875, 0.735), 0.52, 0.0),   # White/pale-yellow floating lane dividers & T-markers (#013)
    'pool_gutter':     ((0.105, 0.255, 0.385), 0.42, 0.0),   # Dark-blue pool rim overflow gutter & tile coping
    'pool_deck':       ((0.755, 0.742, 0.710), 0.72, 0.0),   # Cream-light warm granite non-slip pool deck pavers (#013)
    'pool_wall_white': ((0.825, 0.832, 0.838), 0.54, 0.0),   # Crisp white pool changing/shower pavilion walls & pergola
    'pool_roof_dark':  ((0.195, 0.205, 0.215), 0.78, 0.0),   # Dark flat membrane roof of pool service building (#013)
    'court_sky_blue':  ((0.085, 0.455, 0.765), 0.70, 0.0),   # Vivid cerulean sky-blue basketball floor east of Phoenix (#013)
    'turf_stripe_lt':  ((0.195, 0.435, 0.150), 0.88, 0.0),   # Light artificial-turf stripe for football pitches (#013/#034)
    'turf_stripe_dk':  ((0.095, 0.275, 0.095), 0.88, 0.0),   # Dark artificial-turf stripe for football pitches (#013/#034)
    'track_red':       ((0.555, 0.172, 0.135), 0.78, 0.0),   # 400m EPDM terracotta-red synthetic running track (#034)
    'sand_pit':        ((0.685, 0.595, 0.445), 0.92, 0.0),   # Long-jump sand pit (#034)
    'wall_granite':    ((0.665, 0.658, 0.642), 0.72, 0.0),   # Light warm-grey Fujian granite campus perimeter wall & piers
    'fence_iron_dark': ((0.085, 0.095, 0.102), 0.38, 0.75),  # Dark charcoal wrought-iron campus perimeter fence bars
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
    for key, (color, rough, metal) in CG_EXTRA_FINISHES.items():
        m = material('V4_' + key, color, rough, metal)
        bs = m.node_tree.nodes['Principled BSDF']
        if key in ('granite_light', 'granite_dark', 'granite_curb', 'curb_red_trim', 'concrete_warm', 'welcome_stone', 'pool_deck', 'pool_wall_white', 'wall_granite'):
            microfinish(m, 130, 0.10, 0.0011)
        elif key.startswith('court_') or key in ('turf_emerald', 'turf_stripe_lt', 'turf_stripe_dk', 'hedge_dark', 'hedge_lime', 'mulch_soil', 'track_red', 'sand_pit'):
            microfinish(m, 92, 0.09, 0.0009)
        elif key == 'pool_water':
            bs.inputs['Coat Weight'].default_value = 0.65
            bs.inputs['Coat Roughness'].default_value = 0.05
        elif key == 'backboard_glass':
            bs.inputs['Coat Weight'].default_value = 0.35
            bs.inputs['Coat Roughness'].default_value = 0.08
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
    campus = read('public/data/campus.json')
    col = cg.build(mats, campus)
    bpy.context.view_layer.update()
    return col


def camera(view):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new('V4 | CampusGrounds camera', bpy.data.cameras.new('V4 cg lens'))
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
    assert faces > 30000 and 'KHR_draco_mesh_compression' in info.get('extensionsUsed', [])
    return dict(**digest(path), triangles=faces, meshes=len(info['meshes']), materials=len(info['materials']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', choices=['clay', 'finish', 'both'], default='both')
    ap.add_argument('--out', type=Path, default=ROOT / 'build_out')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    out = args.out.resolve()
    manifest = out / 'calibration/campus_grounds/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    files = json.loads(manifest.read_text(encoding='utf8'))['artifacts'] if manifest.exists() else {}

    default_cam = {'pos': [15.0, 145.0, 95.0], 'target': [62.0, 2.0, 48.0], 'vfov': 45, 'size': [1280, 720]}
    cams_file = ROOT / 'calibration/campus_grounds/v4_cameras.json'
    cam_spec = json.loads(cams_file.read_text(encoding='utf8')).get('A_courts_aerial', default_cam) if cams_file.exists() else default_cam

    for variant in (['clay', 'finish'] if args.variant == 'both' else [args.variant]):
        clay = (variant == 'clay')
        scene_setup()
        col = build(clay)
        rel = 'public/models/hero_campus_grounds_v4' + ('_clay' if clay else '') + '.glb'
        files[rel] = export_glb(col, out / rel)
        print('V4_GEOMETRY', rel, files[rel], flush=True)
        if not clay:
            daylight()
            camera(cam_spec)
            bpy.ops.object.select_all(action='DESELECT')
            rel_b = 'blender/scenes/campus_grounds_v4.blend'
            path_b = out / rel_b
            path_b.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(path_b), compress=True)
            files[rel_b] = digest(path_b)

    sources = [
        Path(__file__),
        HERE / 'modules/campus_grounds_v4.py',
        HERE / 'modules/hero_geometry_v4.py',
        HERE / 'modules/hero_materials_v4.py',
    ]
    if cams_file.exists():
        sources.append(cams_file)
    doc = dict(
        blender=bpy.app.version_string,
        units='metres',
        artifacts=files,
        sources={str(f.relative_to(ROOT).as_posix()): digest(f) for f in sources if f.is_file()},
        origin_blender=list(cg.ORIGIN),
        modules=[
            'CG4_Courts', 'CG4_Roundabout', 'CG4_Crescent', 'CG4_Axis', 'CG4_Crossings',
            'CG4_PhoenixEast', 'CG4_PhoenixSouth', 'CG4_LinPlazaTennis',
            'CG4_PerimeterWall',
        ],
    )
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
