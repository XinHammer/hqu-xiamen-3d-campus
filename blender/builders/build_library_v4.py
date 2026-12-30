"""Library V4 metric export. This entry point never renders."""
from pathlib import Path
from mathutils import Vector
import argparse,hashlib,json,math,sys
import bpy
HERE = Path(__file__).resolve().parent
BLENDER_DIR = HERE.parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(BLENDER_DIR / 'modules'))
sys.dont_write_bytecode=True
import library_v4 as library

def read(rel): return json.loads((ROOT/rel).read_text(encoding='utf8'))


def digest(path):
    return {'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def material(name,rgb,rough=.65,metal=.0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*rgb,1)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    return m


def palette(clay):
    if clay:
        from collections import defaultdict
        mat=material('V4_White_Clay',(.753,.753,.753),.89)
        return defaultdict(lambda:mat)
    from hero_materials_v4 import architecture
    return library.materials(architecture(material),material)


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1.



def build(clay):
    return library.build(palette(clay),read('public/data/campus.json'))


def camera(view):
    scene=bpy.context.scene
    cam=scene.camera
    if not cam:
        cam=bpy.data.objects.new('V4 | Survey camera',bpy.data.cameras.new('V4 survey lens'))
        scene.collection.objects.link(cam)
        scene.camera=cam
    def bp(p): return Vector((p[0],-p[2],p[1]))
    cam.location=bp(view['pos'])
    cam.rotation_euler=(bp(view['target'])-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.sensor_fit='VERTICAL'
    cam.data.shift_y=view.get('shiftY',0)
    cam.data.lens=cam.data.sensor_height/(2*math.tan(math.radians(view['vfov'])/2))
    cam.data.clip_end=3000
    cam.data.clip_start=.25
    scene.render.resolution_x,scene.render.resolution_y=view['size']
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'


def daylight():
    # Xiamen 24.606319 N, declination -12 deg, apparent solar time 14:50 (hour angle +42.5).
    lat,dec,h=map(math.radians,(24.606319,-12,42.5))
    v=Vector((-math.cos(dec)*math.sin(h),
              math.cos(lat)*math.sin(dec)-math.sin(lat)*math.cos(dec)*math.cos(h),
              math.sin(lat)*math.sin(dec)+math.cos(lat)*math.cos(dec)*math.cos(h)))
    light=bpy.data.lights.new('Xiamen | 14h50 solar','SUN')
    light.energy=3.15
    light.angle=math.radians(1.15)
    light.color=(1.,.876,.718)
    sun=bpy.data.objects.new('Xiamen | south-west',light)
    sun.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.collection.objects.link(sun)
    world=bpy.data.worlds.new('Coastal daylight')
    world.use_nodes=True
    bpy.context.scene.world=world
    bg=world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=(.57,.709,.93,1)
    bg.inputs['Strength'].default_value=.79


def export_glb(col,path):
    from hero_materials_v4 import PortableMaterials
    with PortableMaterials(col):
        return write_glb(col,path)


def write_glb(col,path):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in col.objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=col.objects[0]
    path.parent.mkdir(parents=True,exist_ok=True)
    result=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
        export_apply=True,export_extras=True,export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,export_draco_position_quantization=18,
        export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,
        export_cameras=False,export_lights=False)
    assert 'FINISHED' in result
    blob=path.read_bytes()
    assert blob[:4]==b'glTF' and int.from_bytes(blob[8:12],'little')==len(blob)
    info=json.loads(blob[20:20+int.from_bytes(blob[12:16],'little')])
    faces=sum(info['accessors'][p['indices']]['count']//3 for m in info['meshes'] for p in m['primitives'])
    assert faces>5000 and 'KHR_draco_mesh_compression' in info.get('extensionsUsed',[])
    return dict(**digest(path),triangles=faces,meshes=len(info['meshes']),materials=len(info['materials']))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--variant',choices=('both','clay','finish'),default='both')
    ap.add_argument('--out',type=Path,default=ROOT / 'build_out')
    opts=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=opts.out.resolve()
    manifest=out/'calibration/library/v4_build_manifest.json'
    manifest.parent.mkdir(parents=True,exist_ok=True)
    files={}
    for variant in (['clay','finish'] if opts.variant=='both' else [opts.variant]):
        scene_setup()
        clay=variant=='clay'
        col=build(clay)
        bpy.context.view_layer.update()
        rel='public/models/hero_library_v4'+('_clay' if clay else '')+'.glb'
        files[rel]=export_glb(col,out/rel)
        print('V4_GEOMETRY',rel,files[rel],flush=True)
        if clay:continue
        daylight()
        camera(read('calibration/library/v4_cameras.json')['B_plaza'] if (ROOT / 'calibration/library/v4_cameras.json').is_file() else {'pos': [-220, 125, -40], 'target': [20, 14, 0], 'vfov': 40, 'size': [1280, 800]})
        bpy.ops.object.select_all(action='DESELECT')
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                region=area.spaces.active.region_3d
                region.view_location=(166,24,10)
                region.view_distance=158
                area.spaces.active.clip_end=3800
        rel='blender/scenes/library_v4.blend'
        path=out/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
        files[rel]=digest(path)
    sources=[Path(__file__).resolve(),*[BLENDER_DIR/'modules'/f for f in
             ['hero_geometry_v4.py','hero_materials_v4.py','library_v4.py','library_inscription_v4.json']],
             _data_path('public/data/campus.json'),ROOT/'calibration/library/v4_cameras.json']
    doc=dict(blender=bpy.app.version_string,units='metres',artifacts=files,
             sources={f.relative_to(ROOT).as_posix():digest(f) for f in sources if f.is_file()},
             reference=library.KEY,origin=library.ORIGIN,yaw_deg=math.degrees(library.YAW),
             site='OSM plan and bridge axes. Heights, openings and sections are photo estimates.')
    manifest.write_text(json.dumps(doc,indent=2)+chr(10),encoding='utf8')


if __name__=='__main__': main()
