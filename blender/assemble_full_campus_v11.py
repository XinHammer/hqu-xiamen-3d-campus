"""HQU V11 | Cycles 5.2 director assembly. Executable only by companion Colab."""
import os,sys,math,re,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
if not (sys.platform=="linux" and Path("/content") in HERE.parents
        and os.getenv("HQU_V11_RUNTIME")=="google.colab"
        and (os.getenv("COLAB_RELEASE_TAG") or os.getenv("COLAB_BACKEND_VERSION") or os.getenv("COLAB_GPU"))
        and Path("/dev/nvidia0").exists()):
    raise SystemExit("Cloud-only safety lock. Use HQU_Xiamen_V11_Cinematic_Colab.ipynb")
import bpy
from mathutils import Vector
if tuple(bpy.app.version[:3])!=(5,2,0):
    raise RuntimeError("Native Blender 5.2.0 required")
sys.path.insert(0,str(HERE))
from v11_layout import (data,plazas,sports,terrain,pads,lift,woodland_height,FOCUS,FSTOP,
                        FPS,frames,still_jobs,ORDER,west,street_point,STREET_TREES,selected_shots,WEST_CUT,camera_at,cos,sin,pi,np,sh,
                        Point,Polygon,LineString,unary_union)
MODE=os.environ["HQU_MODE"]
if MODE in ("STILLS_LOOKDEV","LOOKDEV_8"): MODE="LOOKDEV_9"
ONLY=selected_shots(os.getenv('HQU_ONLY_SHOTS',''))
assert MODE in ("LOOKDEV_9","STILLS_4K","CINEMA_90S")
OUT=Path(os.environ["HQU_OUT"])/"raw"
LIBS=sorted((HERE/"scenes").glob("*_v4.blend"))
assert len(LIBS)==13 and sum(b['inCampus'] for b in data['buildings'])==69
LIB_BRIDGE="bridge_290127045"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
PLACEMENT=np.load(HERE/"v11_sites.npz",allow_pickle=False)

def load_group(path):
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if not n.startswith(("Review datum", "_RenderEnv"))
                       and (not n.startswith("L4_Context_") or n.startswith("L4_Context_"+LIB_BRIDGE))]
    objects = [ob for ob in dst.objects if ob and ob.type == "MESH"]
    if not objects:
        raise RuntimeError("Empty V4 asset: "+path.name)
    for ob in objects:
        bpy.context.scene.collection.objects.link(ob)
    if path.name=='west_gate_v4.blend':
        # Inspect all native object slots and shader types after append.
        audit={ob.name:[dict(material=m.name,nodes=[n.bl_idname for n in m.node_tree.nodes] if m.node_tree else [])
                        for m in ob.data.materials if m] for ob in objects}
        for name in ('WG4_Motto_Gold','WG4_Inscription_Gold','WG4_Motto_Seal','WG4_Monument_Wall',
                     'WG4_Site_Plaza','WG4_ne_Guard_Windows','WG4_sw_Guard_Windows','WG4_Forecourt_Bollards'):
            assert audit.get(name),name
        OUT.parent.mkdir(parents=True,exist_ok=True)
        (OUT.parent/'west_native_nodes.json').write_text(json.dumps(audit,indent=2))
        print('West native',len(audit),'meshes',flush=True)
    bpy.context.view_layer.update()
    return objects


def make_mesh(name, xyz, faces, mats=(), indices=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz, [], faces)
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    if indices is not None:
        mesh.polygons.foreach_set('material_index',np.asarray(indices,dtype=np.int32))
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    return obj


def wall(name, geom, top, bottom, mat):
    """Closed rings: each section has top and bottom elevations per vertex."""
    verts,faces = [],[]
    for poly in sh.get_parts(geom):
        if not isinstance(poly,Polygon):
            continue
        for ring in [poly.exterior,*poly.interiors]:
            xy = np.array(sh.segmentize(ring,1.5).coords)
            for p,a,b in zip(xy,top(xy),bottom(xy)):
                i = len(verts)
                verts.extend([(p[0],-p[1],a),(p[0],-p[1],b)])
                if i and not np.array_equal(p,xy[0]):
                    faces.append((i-2,i-1,i+1,i))
            i=len(verts)-2
            faces.append((i-2,i-1,i+1,i))
    if faces:
        return make_mesh(name,verts,faces,[mat])


def expose_lin_glass(xyz):
    """V18 → V19 in world XY. Move complete window assemblies, never the shaft.
    Also accepts regenerated V4 assets without applying the correction twice."""
    edge=np.array([10.83,10.66])
    normal=np.array([-10.66,10.83])/np.linalg.norm(edge)
    d=xyz[:,:2]-[-192.09,161.44]
    u=d@edge/(edge@edge)
    depth=d@normal
    levels=np.array([8.55,11.95,15.35,18.75,25.10])
    select=(u>.415)&(u<.825)&(depth>-.065)&(depth<.195)
    select &= (abs(xyz[:,2,None]-levels-1.075)<1.12).any(axis=1)
    if not select.any():return 0
    if depth[select].min()>-.01:return 0
    xyz[select,:2]+=.08*normal
    return int(select.sum())


def strip_legacy_west_zebra(xyz):
    """Recess the legacy 33-bar horizontal zebra strip at ly<-7.68 m in WG4_Site_Plaza.
    Idempotent so re-running returns 0."""
    dx=xyz[:,0]+200.0
    dz=-xyz[:,1]+228.0
    ly=sin(.785)*dx+cos(.785)*dz
    select=(ly<-7.68)&(xyz[:,2]>-.5)&(xyz[:,2]<.25)
    if not select.any():return 0
    xyz[select,2]-=2.5
    return int(select.sum())


def append_campus(registry):
    for library in LIBS:
        group=load_group(library)
        print("Append",library.name,len(group),flush=True)
        for obj in group:
            if obj.name.startswith("LP4_South_Reflecting_Pond"):
                obj.location.z += .23
            mesh=obj.data
            if mesh.users>1:
                obj.data=mesh=mesh.copy()
            n=len(mesh.vertices)
            if not n:
                continue
            local=np.empty(n*3,dtype=np.float32)
            mesh.vertices.foreach_get('co',local)
            local=local.reshape(-1,3)
            mat=np.array(obj.matrix_world)
            xyz=local@mat[:3,:3].T+mat[:3,3]
            if obj.name.startswith("LP4_Hotel_Glazing"):
                count=expose_lin_glass(xyz)
                local[:]=(xyz-mat[:3,3])@np.linalg.inv(mat[:3,:3]).T
                print("Lin Plaza stairwell frame + pane vertices corrected",count,flush=True)
            elif obj.name.startswith("WG4_Site_Plaza"):
                count=strip_legacy_west_zebra(xyz)
                local[:]=(xyz-mat[:3,3])@np.linalg.inv(mat[:3,:3]).T
                print("West gate legacy zebra vertices recessed",count,flush=True)
            xy=xyz[:,:2]*[1,-1]
            drape=re.match(r'CG4_PerimeterWall_|(ND4|PHX4|SM4)_Site_Context',obj.name)
            dz=terrain(xy) if drape else lift(xy,registry)
            local+=dz[:,None]*np.linalg.inv(mat[:3,:3])[:,2]
            mesh.vertices.foreach_set('co',local.ravel())
            mesh.update()
    for _,y,key,rings in registry:
        for i,poly in enumerate(rings):
            if y-terrain(np.array(sh.segmentize(poly,1).exterior.coords)).min() > .005:
                # A solid granite plinth extends through the lowest point.
                slab=surface("Skirt "+key+str(i),poly,stone,y+.012,flat=True)
                if slab:
                    mod=slab.modifiers.new("Continuous foundation","SOLIDIFY")
                    mod.thickness=float(y-terrain(np.array(sh.segmentize(poly,1).exterior.coords)).min()+1.4)


def material(name,color,rough=.6,scan=None,scale=3.):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Roughness"].default_value=rough
    if scan:
        pos=tree.nodes.new("ShaderNodeNewGeometry")
        coords=tree.nodes.new("ShaderNodeVectorMath")
        coords.operation="SCALE"
        coords.inputs["Scale"].default_value=1/scale
        tree.links.new(pos.outputs["Position"],coords.inputs[0])
        for suffix,socket in [("diff","Base Color"),("rough","Roughness"),("nor","Normal")]:
            tex=tree.nodes.new("ShaderNodeTexImage")
            tex.image=bpy.data.images.load(str(HERE/"assets"/f"{scan}_{suffix}.jpg"),check_existing=True)
            if suffix!="diff":
                tex.image.colorspace_settings.name='Non-Color'
            tex.projection='BOX'
            tex.projection_blend=.16
            tree.links.new(coords.outputs[0],tex.inputs[0])
            value=tex.outputs[0]
            if suffix=="nor":
                # Box-projected surfaces have no UV tangent layer.
                normal=tree.nodes.new("ShaderNodeNormalMap")
                normal.space="WORLD"
                normal.inputs["Strength"].default_value=.24
                tree.links.new(value,normal.inputs["Color"])
                value=normal.outputs[0]
            elif suffix=="diff":
                tint=tree.nodes.new("ShaderNodeMixRGB")
                tint.blend_type="MULTIPLY"
                tint.inputs[0].default_value=.68
                tint.inputs[2].default_value=(*color,1)
                tree.links.new(value,tint.inputs[1])
                value=tint.outputs[0]
            tree.links.new(value,shader.inputs[socket])
    return mat


def surface(name,geom,mat,offset,flat=False,step=3.):
    """Clip the grid at exact GIS boundaries. Constrained triangles preserve holes."""
    if geom.is_empty or geom.area<1e-6:
        return None
    x0,z0,x1,z1=geom.bounds
    # Intersect only cells cut by the boundary, retain full interior quads.
    x,z=np.mgrid[x0:x1:step,z0:z1:step].reshape(2,-1)
    cells=sh.box(x,z,x+step,z+step)
    sh.prepare(geom)
    inside=sh.contains_properly(geom,cells)
    cut=sh.intersects(geom,cells)&~inside
    pieces=sh.get_parts(sh.intersection(cells[cut],geom))
    pieces=pieces[sh.area(pieces)>1e-8]
    tris=sh.get_parts(sh.constrained_delaunay_triangles(pieces))
    if not inside.any() and not len(tris):
        return None
    quad=sh.get_coordinates(cells[inside]).reshape(-1,5,2)[:,:4,:]
    tri=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3,:]
    parts=[]
    for pts in (quad,tri):
        u=pts[:,1]-pts[:,0]
        v=pts[:,2]-pts[:,0]
        flip=u[:,0]*v[:,1]-u[:,1]*v[:,0]>0
        pts[flip]=pts[flip,::-1]
        parts.append(pts.reshape(-1,2))
    xy,ii=np.unique(np.concatenate(parts),axis=0,return_inverse=True)
    ii=ii.ravel()
    heights=np.full(len(xy),offset) if flat else terrain(xy)+offset
    verts=np.column_stack((xy[:,0],-xy[:,1],heights))
    faces=ii[:quad.size//2].reshape(-1,4).tolist()+ii[quad.size//2:].reshape(-1,3).tolist()
    ob=make_mesh(name,verts.tolist(),faces,[mat])
    if mat==mirror:
        ob.modifiers.new('Water depth','SOLIDIFY').thickness=1.6
    return ob

def beam(name,a,b,width,depth,mat):
    """Endpoints are Blender xyz."""
    a,b=Vector(a),Vector(b)
    v=b-a
    obj=make_mesh(name,[(x*width/2,y*depth/2,z*v.length/2)
                        for x in (-1,1) for y in (-1,1) for z in (-1,1)],
                  [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],[mat])
    obj.location=(a+b)*.5
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=v.to_track_quat('Z','Y')
    return obj


def bridge(br):
    a,b=map(np.array,(br['p0'],br['p1']))
    length=np.linalg.norm(b-a)
    u=(b-a)/length
    v=np.array([-u[1],u[0]])
    main=br['id']=='bridge_412581716'
    w=(8.42 if main else br['width'])/2
    lane=2.7 if main else w-(.275 if w<2 else .95)
    def at(t,q,h):
        p=a+t*(b-a)+v*q
        return (p[0],-p[1],terrain([p])[0]+.06+br['archH']*sin(pi*t)**2+h)
    def strip(left,right,y,thickness,mat):
        count=math.ceil(length/.28)
        verts=[]
        faces=[]
        for i in range(count+1):
            for q,h in [(left,y),(right,y),(right,y-thickness),(left,y-thickness)]:
                verts.append(at(i/count,q,h))
            if i:
                j=4*i
                for k in range(4):
                    m=(k+1)%4
                    faces.append((j-4+k,j-4+m,j+m,j+k))
        faces += [(3,2,1,0),tuple(range(count*4,count*4+4))]
        make_mesh(br["id"],verts,faces,[mat])
    if br['id']==LIB_BRIDGE:
        # The hero model has a fixed 165 mm datum. Ease down onto GIS roads.
        for abut,axis in [(a,-u),(b,u)]:
            for q0,q1,dy,finish in [(-w+.81,w-.81,.102,asphalt),
                                    (-w,-w+.81,.163,stone),(w-.81,w,.163,stone)]:
                verts,faces=[],[]
                for i in range(19):
                    t=1-i/18
                    for q in (q0,q1):
                        p=abut+axis*(i/6)+v*q
                        verts.append((p[0],-p[1],.063+dy*t*t*(3-2*t)))
                    if i:
                        j=i*2
                        f=(j-2,j-1,j+1,j)
                        faces.append(f if axis@u>0 else f[::-1])
                obj=make_mesh("Library ramp",verts,faces,[finish])
                obj.modifiers.new("Apron","SOLIDIFY").thickness=.12
    else:
        strip(-w,w,0,.36,asphalt if w>2 else stone)
        for side in [-1,1]:
            strip(*sorted([side*lane,side*w]),.065,.08,stone)
            if w>2:
                strip(*sorted([side*(lane+.04),side*(lane+.26)]),.071,.012,brick)
            q=side*(w-.15)
            ts=np.linspace(.08,.92,max(5,round(.84*length/2)+1))
            for i,t in enumerate(ts):
                beam("Post",at(t,q,.03),at(t,q,1.15),.23,.23,stone)
                beam("Cap",at(t,q,1.14),at(t,q,1.24),.30,.30,stone)
                if i:
                    for y in [.16,.49,.91]:
                        beam("Rail",at(ts[i-1],q,y),at(t,q,y),.14,.14,stone)
    for t in ([.05,.3,.7,.95] if length>24 else [.05,.95]):
        x,y,h=at(t,0,-.20 if br['id']!=LIB_BRIDGE else -.1)
        pier=beam("Granite pier",(x,y,-2.2),(x,y,h),1.45,2*w-.16,stone)
        pier.rotation_mode='XYZ'
        pier.rotation_euler.z=math.atan2(-u[1],u[0])


def site():
    island=unary_union([Polygon(i['outer']) for i in data['islands']])
    lake=Polygon(data['waters'][0]['outer']).difference(island)
    canal=unary_union([Polygon(data['waters'][1]['outer']),
                       *(LineString(s['points']).buffer(2.4) for s in data['streams'])])
    pond=Polygon(plazas['pond']).buffer(0)
    water=unary_union([lake,pond,canal])
    west_apron=Polygon([west(x,y)[:2] for x,y in [(-105,-145),(92,-145),(92,6),(-105,6)]])
    ground=unary_union([Polygon(data['campusBoundary']).buffer(15),west_apron,water.buffer(2),
                        *(Polygon(sp['outer']).buffer(7) for sp in sports),
                        *(LineString(r['points']).buffer(r['width']/2+3) for r in data['roads'])]).difference(water)
    surface("HQU • living lawn",ground,grass,0)
    surface("Bailu • mirror",lake,mirror,-.68,True,9)
    surface("Courtyard pool",pond,mirror,-.275,True)
    surface("Canal",canal,mirror,-.56)
    wall("Banks",water,lambda p:terrain(p)+.01,lambda p:terrain(p)-1.1,stone)
    beam("Pool footbridge",*[(x,-z,.06) for x,z in plazas['crossing']],2.8,.20,stone)
    for zone in plazas['zones']:
        for kind,mat,y in [('polygons',stone,.025),('lines',paint,.038)]:
            shapes=[Polygon(p[0],p[1:]).buffer(0) for p in zone[kind] if p]
            surface(zone['zone']+kind,unary_union(shapes),mat,y)
    paths=unary_union([Polygon(p[0],p[1:]).buffer(0) for p in plazas['paths']])
    surface("Garden walks",paths,stone,.032)

    strips,walks,axes=[],[],[]
    for r in data["roads"]:
        if r['bridge']:
            continue
        line=LineString(r["points"])
        width=r["width"]
        if r["tier"]=="walkway":
            walks.append(line.buffer(width/2))
        else:
            if r['tier']=='campus_main':
                width=max(width,5.4)
                axes.append((line,width))
            strips.append(line.buffer(width/2,cap_style="flat"))
    # Morphological closing rounds concave corners at junctions. Derive the
    # paving, curb and brick shoulders from one continuous exterior contour.
    roads=unary_union(strips).buffer(4,quad_segs=10).buffer(-4,quad_segs=10)
    spans=unary_union([LineString([b["p0"],b["p1"]]).buffer(b["width"]/2+1.1)
                       for b in data["bridges"]])
    roads=roads.difference(water)
    foot=unary_union(walks).difference(roads).difference(water)
    edge=roads.buffer(.17).difference(roads).difference(spans.union(foot))
    red=roads.buffer(.52).difference(roads.buffer(.17)).difference(spans.union(foot))
    walk=roads.buffer(1.52).difference(roads.buffer(.52)).union(foot).difference(spans).difference(water)
    # Subtract the replacement cross-section after forming the GIS curbs.
    # On the uphill end, even the old +145 mm coping would show through.
    cut=Polygon([street_point(x,y)[:2] for x,y in [(-84.99,-24),(84.99,-24),(84.99,-7.73),(-84.99,-7.73)]])
    edge,red,walk=(shape.difference(cut) for shape in (edge,red,walk))
    surface("Xiamen asphalt",roads.difference(cut),asphalt,.06,step=2.)
    # The street builder joins the other side of the threshold at -7.65 m.
    for name,sections in [
        ("West gate return",[(11.2,29.2,.17),(14.5,24.,.143),(19.,10.,.101),(23.,3.,.0602)])]:
        verts=[]
        faces=[]
        for j,(v,half,h) in enumerate(sections):
            for x in (-half,half):
                wx,wz,_=west(x,v)
                verts.append((wx,-wz,h))
            if j:faces.append((2*j-2,2*j-1,2*j+1,2*j))
        make_mesh(name,verts,faces,[asphalt]).modifiers.new("Flush transition","SOLIDIFY").thickness=.18
    surface("Granite sidewalk",walk,stone,.045)
    surface("Terracotta cycle trim",red,brick,.053)
    surface("Radiused coping",edge,stone,.145)
    wall("Vertical curb",edge,lambda p:terrain(p)+.145,lambda p:terrain(p)-.03,stone)
    stripes=[]
    for j in data['junctions']:
        p=Point(j['pos'])
        if j['tier']!='campus_main' or spans.distance(p)<6:
            continue
        for line,width in axes:
            if line.distance(p)>1.5:
                continue
            s=line.project(p)
            if min(s,line.length-s)<10:
                continue
            center=np.array(line.interpolate(s+7.5).coords[0])
            u=center-line.interpolate(s).coords[0]
            u/=np.linalg.norm(u)
            v=np.array([-u[1],u[0]])
            for k in range(-3,4):
                mid=center+v*k*.69
                stripes.append(Polygon([mid+v*q+u*d for q,d in
                    [(-.19,-1.35),(.19,-1.35),(.19,1.35),(-.19,1.35)]]))
            break
        if len(stripes)>=18*7:
            break
    surface("Zebra crossings",unary_union(stripes).intersection(roads),paint,.078,step=1.)
    for br in data['bridges']:
        bridge(br)
    print("Bridge count",len(data['bridges']),"crossings",len(stripes)//7)

    for z in [56.4,66.6]:
        beam("East gate granite",(518,-z,5.68),(518,-z,9.85),.88,.82,stone)
        beam("East gate cap",(518,-z,9.85),(518,-z,10.12),1.15,1.1,stone)
    return roads.union(walk).union(paths),water


def prototype(kind,materials):
    """Tapered branch tubes, paired feather leaflets, pendant willow sprays."""
    rng=np.random.default_rng(920+kind)
    U=rng.uniform
    verts,faces,slots=[],[],[]
    def emit(points,material_index):
        i=len(verts)
        verts.extend(points)
        faces.append(tuple(range(i,len(verts))))
        slots.append(material_index)
    def tube(a,b,r0,r1,n=6):
        a,b=np.array(a),np.array(b)
        d=b-a
        d=d/np.linalg.norm(d)
        u=np.cross(d,[1,0,0] if abs(d[0])<.9 else [0,1,0])
        u/=np.linalg.norm(u)
        v=np.cross(d,u)
        ring=[u*cos(t)+v*sin(t) for t in np.linspace(0,2*pi,n,endpoint=False)]
        for p,q in zip(ring,ring[1:]+ring[:1]):
            emit([a+p*r0,a+q*r0,b+q*r1,b+p*r1],0)
    def leaf(p,d,w,k):
        h=p+.52*d+np.array([0,0,.12*np.linalg.norm(d)])
        emit([p,h+w,p+d,h-w],k)
    def radial(t):
        return np.array([cos(t),sin(t),0.])
    up=np.array([0.,0.,1.])
    if kind==0:
        for i in range(12):
            tube(up*(i*.95-.2),up*((i+1)*.95-.2),.245-.009*i,.235-.009*i,12)
        for i in range(20):
            u,v=radial(i*2.4),radial(i*2.4+pi/2)
            curve=lambda t: up*(11.2+3.7*t-(5.9-i*.248)*t*t)+u*(4.3-.075*i)*t
            for j in range(1,32):
                t=j/31
                p=curve(t)
                tube(curve((j-1)/31),p,.065*(1-t)+.012,.06*(1-t)+.01,4)
                for side in (-1,1):
                    leaf(p,(side*v*.88+u*.4-up*.35)*(.18+.77*sin(pi*t)**.55),
                         u*.075,1+(i+j)%3)
    else:
        bush=kind==4
        h=.42 if bush else [0,5.8,4.25,4.85][kind]
        tube(-up*.18,up*h,.09 if bush else .34,.035 if bush else .14,10)
        for i in range(7 if bush else 16):
            az=i*2.4
            a=up*h*U(.47,.98)
            b=a+radial(az)*U(.95,2.9)*(.22 if bush else 1)+up*U(.23,.82)*h
            tube(a,b,.036 if bush else .135,.014 if bush else .056)
            for j in range(4 if bush else 8):
                angle=az+U(-1.6,1.6)
                c=b+radial(angle)*U(.65,1.86)*(.27 if bush else 1)+up*U(-.08,.34)*h
                tube(b,c,.012 if bush else .05,.004 if bush else .009,4)
                if kind==3:
                    end=c
                    for k in range(16):
                        p=c+radial(angle)*.28*sin(k*.26)-up*k*.202
                        if k:
                            tube(end,p,.012,.008,3)
                        end=p
                        for side in (-1,1):
                            leaf(p,radial(angle+side)*.2-up*.31,radial(angle)*.055,1+k%3)
                else:
                    for k in range(20 if bush else 82):
                        angle=U(0,2*pi)
                        size=.28 if bush else 1.
                        p=c+size*rng.normal(0,[.52,.52,.27 if kind==2 else .48])
                        tint=4 if kind in (2,4) and U(0,1)<(.24 if kind==2 else .07) else int(U(1,4))
                        leaf(p,(radial(angle)+up*U(-.6,.7))*U(.21,.48)*(.45 if bush else 1),
                             radial(angle+pi/2)*(.067 if bush else .134),tint)
    names=["Royal palm","Camphor banyan","Flame tree","Willow","Flower border"]
    return make_mesh(names[kind],verts,faces,materials,slots)


def plant(groups):
    bark=material("Bark",(.32,.23,.16),.8,"bark_brown_02",2)
    leaves=[]
    for i,rgb in enumerate([(.035,.126,.032),(.09,.225,.042),(.19,.32,.055),(.89,.054,.009)]):
        mat=material("Leaves "+str(i),rgb,.67)
        tree=mat.node_tree
        trans=tree.nodes.new('ShaderNodeBsdfTranslucent')
        trans.inputs[0].default_value=(*rgb,1)
        mix=tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=.24
        tree.links.new(tree.nodes.get("Principled BSDF").outputs[0],mix.inputs[1])
        tree.links.new(trans.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],tree.nodes.get("Material Output").inputs[0])
        leaves.append(mat)
    for kind,xy in enumerate(groups):
        tree=prototype(kind,[bark,*leaves]) if kind<5 else distant_tree(bark,leaves)
        tree.location.z=-4500   # original local space feeds Object Info below
        xyz=xy*[1,-1,1]
        host=make_mesh("Grove • "+tree.name,xyz.tolist(),[])
        group=bpy.data.node_groups.new("HQU • "+tree.name,'GeometryNodeTree')
        group.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        group.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        mod=host.modifiers.new("Natural variation",'NODES')
        mod.node_group=group
        n,L=group.nodes.new,group.links.new
        info=n('GeometryNodeObjectInfo')
        info.transform_space='ORIGINAL'
        info.inputs["Object"].default_value=tree
        inst=n('GeometryNodeInstanceOnPoints')
        L(n('NodeGroupInput').outputs[0],inst.inputs["Points"])
        L(info.outputs['Geometry'],inst.inputs["Instance"])
        def random_float(low,high,seed):
            node=n("FunctionNodeRandomValue")
            node.data_type='FLOAT'
            for pin in node.inputs:
                if pin.enabled and pin.name in ('Min','Max','Seed'):
                    pin.default_value={'Min':low,'Max':high,'Seed':seed}[pin.name]
            return next(o for o in node.outputs if o.enabled and o.type=='VALUE')
        xyz=n("ShaderNodeCombineXYZ")
        L(random_float(0,2*pi,627+kind),xyz.inputs[2])
        L(xyz.outputs[0],inst.inputs["Rotation"])
        L(random_float(.72,1.21,104+kind),inst.inputs["Scale"])
        L(inst.outputs["Instances"],n('NodeGroupOutput').inputs[0])


def key(socket,start,end):
    # Consecutive frames at the cut guarantee no twilight drift in shot 07.
    for frame,value in [(1,start),(79*FPS,start),(79*FPS+1,end),(90*FPS,end)]:
        socket.default_value=value
        socket.keyframe_insert(data_path="default_value",frame=frame)


def signs():
    signage_count=0
    signage_cache={}
    def wire_signage(ob,slot_idx,kind):
        nonlocal signage_count
        orig=ob.data.materials[slot_idx]
        if not orig or not orig.node_tree:
            return
        cache_key=(orig.name,kind)
        mat=signage_cache.get(cache_key)
        if mat is None:
            mat=orig.copy()
            mat.name=f"{orig.name}_{kind}"
            nt=mat.node_tree
            shader=next((node for node in nt.nodes if node.type=='BSDF_PRINCIPLED'),None)
            if shader is None:
                return
            n,L=nt.nodes.new,nt.links.new
            if kind=="admin_red":
                shader.inputs["Emission Color"].default_value=(1.0,0.022,0.009,1.0)
                shader.inputs["Base Color"].default_value=(.46,.006,.003,1)
                shader.inputs["Roughness"].default_value=.27
                shader.inputs["Metallic"].default_value=.32
                key(shader.inputs["Emission Strength"],.115,5.35)
            elif kind=="mortarboard_soffit":
                geo=n("ShaderNodeNewGeometry")
                sep=n("ShaderNodeSeparateXYZ")
                L(geo.outputs["Normal"],sep.inputs["Vector"])
                mr=n("ShaderNodeMapRange")
                mr.clamp=True
                mr.inputs["From Min"].default_value=-0.22
                mr.inputs["From Max"].default_value=-0.78
                mr.inputs["To Min"].default_value=0.0
                mr.inputs["To Max"].default_value=1.0
                L(sep.outputs["Z"],mr.inputs["Value"])
                mul=n("ShaderNodeMath")
                mul.operation='MULTIPLY'
                L(mr.outputs["Result"],mul.inputs[0])
                key(mul.inputs[1],0.03,0.22)
                shader.inputs["Emission Color"].default_value=(0.95,0.54,0.18,1.0)
                L(mul.outputs["Value"],shader.inputs["Emission Strength"])
            elif kind=="west_gold":
                gate_gold(Graph(nt),shader)
                shader.inputs["Emission Color"].default_value=(1.,.60,.18,1)
                key(shader.inputs["Emission Strength"],.032,1.48)
            elif kind=="landmark_gold":
                shader.inputs["Emission Color"].default_value=(1.0,0.72,0.28,1.0)
                key(shader.inputs["Emission Strength"],0.56,2.65)
            elif kind=="motto_seal_red":
                shader.inputs["Emission Color"].default_value=(0.94,0.14,0.07,1.0)
                shader.inputs["Base Color"].default_value=(.38,.019,.009,1)
                key(shader.inputs["Emission Strength"],.014,.53)
            elif kind=="fixture_warm":
                shader.inputs["Emission Color"].default_value=(1.0,0.78,0.42,1.0)
                key(shader.inputs["Emission Strength"],0.55,1.95)
            elif kind=="arch_soffit":
                geo=n("ShaderNodeNewGeometry")
                sep=n("ShaderNodeSeparateXYZ")
                L(geo.outputs["Normal"],sep.inputs["Vector"])
                mr=n("ShaderNodeMapRange")
                mr.clamp=True
                mr.inputs["From Min"].default_value=-0.22
                mr.inputs["From Max"].default_value=-0.82
                mr.inputs["To Min"].default_value=0.0
                mr.inputs["To Max"].default_value=1.0
                L(sep.outputs["Z"],mr.inputs["Value"])
                mul=n("ShaderNodeMath")
                mul.operation='MULTIPLY'
                L(mr.outputs["Result"],mul.inputs[0])
                key(mul.inputs[1],0.04,0.34)
                shader.inputs["Emission Color"].default_value=(1.0,0.70,0.34,1.0)
                L(mul.outputs["Value"],shader.inputs["Emission Strength"])
            signage_cache[cache_key]=mat
            signage_count+=1
        ob.data.materials[slot_idx]=mat

    for ob in bpy.data.objects:
        if ob.type!='MESH' or not ob.data or not ob.data.materials:
            continue
        oname=ob.name
        for idx,mat in enumerate(list(ob.data.materials)):
            if not mat:
                continue
            mbase=re.sub(r'\.\d+$','',mat.name).lower()
            if re.match(r'^A4_Title_(SSE|NNW)(\.\d+)?$',oname) and mbase=='v4_red':
                wire_signage(ob,idx,'admin_red')
            elif re.match(r'^A4_Mortarboard(\.\d+)?$',oname) and mbase=='v4_soffit':
                wire_signage(ob,idx,'mortarboard_soffit')
            elif re.match(r'^SG4_Bronze_Front(\.\d+)?$',oname) and mbase=='v4_gold':
                wire_signage(ob,idx,'landmark_gold')
            elif re.match(r'^SG4_Monument_Grazers(\.\d+)?$',oname) and mbase=='v4_light':
                wire_signage(ob,idx,'fixture_warm')
            elif re.match(r'^SG4_Arch_([123]_Ashlar|Reveal_Ties)(\.\d+)?$',oname) and re.match(r'^v4_(ashlar[012]|stone)$',mbase):
                wire_signage(ob,idx,'arch_soffit')
            elif re.match(r'^WG4_Inscription_Gold(\.\d+)?$',oname) and mbase=='v4_gold':
                wire_signage(ob,idx,'west_gold')
            elif re.match(r'^WG4_Motto_(Gold|Signature|Seal)(\.\d+)?$',oname) and mbase=='v4_motto_gold':
                wire_signage(ob,idx,'west_gold')
            elif re.match(r'^WG4_Motto_Seal(\.\d+)?$',oname) and mbase=='v4_motto_red':
                wire_signage(ob,idx,'motto_seal_red')
            elif re.match(r'^WG4_(Monument_Uplights|Monument_Wall|(ne|sw)_Slot_Lights)(\.\d+)?$',oname) and mbase=='v4_light':
                wire_signage(ob,idx,'fixture_warm')
            elif re.match(r'^L4_Inscription_name(\.\d+)?$',oname) and mbase=='v4_lib_brass':
                wire_signage(ob,idx,'landmark_gold')
            elif re.match(r'^L4_(Burnished_Entrance|Context_bridge_290127045)',oname) and mbase=='v4_light':
                wire_signage(ob,idx,'fixture_warm')
    assert {kind for _,kind in signage_cache}>={'admin_red','landmark_gold','mortarboard_soffit','arch_soffit'}
    assert 'west_gold' in {kind for _,kind in signage_cache}
    print("Lit signage materials",signage_count)


class Graph:
    """Keep original linked finishes and add world-space detailing in series."""
    def __init__(self,tree):
        self.tree=tree
        self.new=tree.nodes.new
        self.link=tree.links.new

    def put(self,socket,value):
        if isinstance(value,bpy.types.NodeSocket):
            self.link(value,socket)
        else:
            for wire in list(socket.links):
                self.tree.links.remove(wire)
            socket.default_value=value

    def op(self,operation,a,b=None):
        n=self.new('ShaderNodeMath')
        n.operation=operation
        self.put(n.inputs[0],a)
        if b is not None:self.put(n.inputs[1],b)
        return n.outputs[0]

    def mix(self,a,b,fac=1.,mode='MIX'):
        n=self.new('ShaderNodeMixRGB')
        n.blend_type=mode
        for s,v in zip(n.inputs,[fac,a,b]): self.put(s,v)
        return n.outputs[0]

    def scale(self,value,lo,hi,a=0.,b=1.):
        n=self.new("ShaderNodeMapRange")
        n.clamp=True
        for s,v in zip(n.inputs,[value,a,b,lo,hi]):self.put(s,v)
        return n.outputs[0]

    def noise(self,p,scale,detail=3):
        n=self.new('ShaderNodeTexNoise')
        n.noise_dimensions='3D'
        self.put(n.inputs['Vector'],p)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail
        return n.outputs['Fac']

    def split(self,p):
        n=self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0],p)
        return n.outputs

    def bump(self,bs,height,strength,distance):
        n=self.new('ShaderNodeBump')
        self.put(n.inputs['Height'],height)
        normal=bs.inputs['Normal']
        if normal.is_linked:self.put(n.inputs['Normal'],normal.links[0].from_socket)
        n.inputs['Strength'].default_value=strength
        n.inputs['Distance'].default_value=distance
        self.put(normal,n.outputs[0])

    def blend_height(self,a,b,k):
        return self.op('ADD',self.op('MULTIPLY',a,1-k),self.op('MULTIPLY',b,k))

    def timed(self,day,dusk):
        value=self.new('ShaderNodeValue').outputs[0]
        key(value,day,dusk)
        return value


def stone_finish(g,bs,geo,deck=False):
    p=geo.outputs['Position']
    ao=g.new('ShaderNodeAmbientOcclusion')
    ao.samples=16
    ao.inputs['Distance'].default_value=2.2
    ramp=g.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.42,.42,.42,1)
    ramp.color_ramp.elements[1].color=(1,1,1,1)
    g.link(ao.outputs['AO'],ramp.inputs[0])
    base=bs.inputs['Base Color']
    source=base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    grain=g.noise(p,64,3.5)
    patina=g.noise(p,.56,5)
    mineral=g.new('ShaderNodeTexVoronoi')
    mineral.voronoi_dimensions='3D'
    mineral.inputs['Scale'].default_value=115
    g.link(p,mineral.inputs['Vector'])
    h=g.blend_height(grain,mineral.outputs['Distance'],.35)
    if deck:
        # Warm membrane, metre-wide lap joints and dark parapet contacts.
        seams=g.op('LESS_THAN',g.op('FRACT',g.split(p)[0]),.023)
        h=g.blend_height(h,seams,.19)
        source=g.mix(source,(.155,.134,.116,1),.85)
        source=g.mix(source,(.064,.054,.046,1),g.op('MULTIPLY',seams,.36))
    base_tint=g.mix(source,g.scale(patina,.78,1.04,.16,.84),1,'MULTIPLY')
    g.put(base,g.mix(base_tint,ramp.outputs[0],1,'MULTIPLY'))
    g.put(bs.inputs['Roughness'],g.scale(g.blend_height(h,patina,.55),.40,.78,.18,.79))
    g.bump(bs,h,.25 if deck else .21,.015)


def vector(g,mode,a,b=None):
    n=g.new("ShaderNodeVectorMath")
    n.operation=mode
    g.put(n.inputs[0],a)
    if b is not None:g.put(n.inputs['Scale'] if mode=='SCALE' else n.inputs[1],b)
    return n.outputs['Value' if mode=='DOT_PRODUCT' else 'Vector']


def coords(g,*values):
    n=g.new("ShaderNodeCombineXYZ")
    for socket,value in zip(n.inputs,values):g.put(socket,value)
    return n.outputs[0]


def glazing(g,bs,geo,library=False):
    # World-metric tangent frame. A planar pane has one stable normal offset,
    # even where the underlying polygon was triangulated during construction.
    op=g.op
    def mul(*values):
        acc=values[0]
        for x in values[1:]:acc=op('MULTIPLY',acc,x)
        return acc
    p=geo.outputs['Position']
    normal=geo.outputs['True Normal']
    up=(0.,0.,1.)
    tangent=vector(g,'NORMALIZE',vector(g,'CROSS_PRODUCT',normal,up))
    rise=vector(g,'CROSS_PRODUCT',tangent,normal)
    depth=op('FLOOR',op('ADD',vector(g,'DOT_PRODUCT',normal,p),.341))
    u=mul(vector(g,'DOT_PRODUCT',p,tangent),1/1.5)
    z=g.split(p)[2]
    v=mul(z,1/3.2)
    vertical=g.scale(op('ABSOLUTE',g.split(normal)[2]),1,0,.1,.5)
    def cell(address,salt):
        rng=g.new('ShaderNodeTexWhiteNoise')
        rng.noise_dimensions='3D'
        g.put(rng.inputs['Vector'],coords(g,op('FLOOR',address),op('FLOOR',v),op('ADD',depth,salt)))
        return rng.outputs['Value'],g.split(rng.outputs['Color'])
    pane,scatter=cell(u,213.)
    angle=mul(2*pi,pane)
    slope=g.scale(scatter[1],math.tan(math.radians(.30)),math.tan(math.radians(.60)))
    def bend(axis,wave):
        pillow=mul(.0017,op('SINE',mul(2*pi,axis)))
        return mul(vertical,op('ADD',mul(slope,op(wave,angle)),pillow))
    def skew(base,direction,weight):
        return vector(g,'ADD',base,vector(g,'SCALE',direction,weight))
    perturbed=skew(skew(normal,tangent,bend(u,'COSINE')),rise,bend(v,'SINE'))
    g.put(bs.inputs['Normal'],vector(g,'NORMALIZE',perturbed))
    g.bump(bs,g.noise(p,1.14,2),.010,.006)
    glass_normal=bs.inputs['Normal'].links[0].from_socket
    g.put(bs.inputs['Coat Normal'],glass_normal)
    for name,value in [('IOR',1.52),('Transmission Weight',.26),('Coat Weight',.80),
                       ('Coat IOR',1.52),('Coat Roughness',.015),('Metallic',.075),('Alpha',1.)]:
        g.put(bs.inputs[name],value)
    g.put(bs.inputs['Roughness'],op('ADD',g.scale(scatter[2],.018,.045),mul(.21,op('SUBTRACT',1,vertical))))

    room=mul(.5,u)
    chance,variation=cell(room,619.)
    # Keep the outer mullions in the glass plane. Project the blinds and the
    # warm back wall deeper into the room using the incoming ray.
    incoming=geo.outputs['Incoming']
    cosine=op('MAXIMUM',.28,op('ABSOLUTE',vector(g,'DOT_PRODUCT',normal,incoming)))
    parallax=op('DIVIDE',vector(g,'DOT_PRODUCT',tangent,incoming),cosine)
    interior=op('FRACT',op('SUBTRACT',room,mul(.24,parallax)))
    y=op('FRACT',v)
    curtain=g.scale(op('SUBTRACT',interior,mul(.33,variation[2])),.15,1,-.02,.06)
    blinds=g.scale(op('SINE',op('ADD',mul(z,2*pi/.107),mul(interior,1.4))),.42,1,-1,1)
    def open_area(axis,gap):
        return g.scale(op('ABSOLUTE',op('SUBTRACT',op('FRACT',axis),.5)),1,0,.5-gap-.012,.5-gap)
    opening=mul(open_area(u,.021),open_area(v,.028),open_area(room,.023))
    soft_shade=mul(curtain,blinds,opening)
    tint=(.009,.046,.083,1) if library else (.014,.033,.047,1)
    g.put(bs.inputs['Base Color'],g.mix((.003,.007,.012,1),tint,mul(soft_shade,g.scale(variation[0],.52,1.))))
    # Only the narrow tube and a very short spill survive in daylight.
    dist=op('ABSOLUTE',op('SUBTRACT',y,.881))
    tube=g.scale(dist,1.,0.,.012,.046)
    spill=op('POWER',g.scale(y,0.,1.,.17,.9),5.)
    wall=op('POWER',y,1.85)
    lighting=op('ADD',mul(tube,g.timed(.23,4.2)),op('ADD',mul(spill,g.timed(.026,.5)),mul(wall,g.timed(0.,1.35))))
    facing=g.new('ShaderNodeLayerWeight')
    facing.inputs['Blend'].default_value=.5
    g.put(facing.inputs['Normal'],glass_normal)
    view=op('POWER',op('SUBTRACT',1,facing.outputs['Facing']),g.timed(4.5,2.15))
    on=op('LESS_THAN',chance,g.timed(.145,.53))
    warmth=g.mix((1,.39,.114,1),(1,.73,.47,1),variation[0])
    g.put(bs.inputs['Emission Color'],g.mix(warmth,(.78,.865,1.,1),op('LESS_THAN',variation[1],.098)))
    g.put(bs.inputs['Emission Strength'],mul(lighting,on,soft_shade,view,vertical,g.scale(variation[2],.68,1.16)))


def panel_detail(g,bs,geo,kind):
    # Aligned running joints, no stagger. Gate tablet and motto retain their
    # actual cut geometry; avoid overlaying false seams through the writing.
    op=g.op
    p=geo.outputs['Position']
    normal=geo.outputs['True Normal']
    x,y,z=g.split(p)
    paving=kind=='paving'
    polished=kind=='polished'
    base=bs.inputs['Base Color']
    source=base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    if not polished:
        if paving:
            a=vector(g,'DOT_PRODUCT',p,(-cos(.785),-sin(.785),0))
            b=vector(g,'DOT_PRODUCT',p,(sin(.785),-cos(.785),0))
        else:
            tangent=vector(g,'NORMALIZE',vector(g,'CROSS_PRODUCT',normal,(0,0,1)))
            a=vector(g,'DOT_PRODUCT',p,tangent)
            b=z
        brick=g.new('ShaderNodeTexBrick')
        brick.offset=0.
        brick.offset_frequency=1
        for k,val in [('Vector',coords(g,a,b,0.)),('Scale',1.),('Brick Width',.78 if paving else 1.2),
                      ('Row Height',.39 if paving else .8),('Mortar Size',.004 if paving else .006),
                      ('Mortar Smooth',.38),('Color1',(.84,.857,.89,1)),('Color2',(1.,.975,.926,1)),
                      ('Mortar',(.21,.192,.166,1))]:
            pin=brick.inputs[k]
            g.put(pin,val)
        strength=1. if paving else g.scale(op('ABSOLUTE',g.split(normal)[2]),1.,0.,.15,.65)
        source=g.mix(source,brick.outputs['Color'],strength,'MULTIPLY')
        g.bump(bs,op('MULTIPLY',strength,op('SUBTRACT',1.,brick.outputs[1])),.27,.013)
    if kind!='tower':
        drying=g.scale(z,.61,1.,.16,.61)
        source=g.mix(source,drying,.81,'MULTIPLY')
    g.put(base,source)
    if polished:
        g.put(bs.inputs['Roughness'],g.scale(g.noise(p,26),.21,.34))
        g.put(bs.inputs['Coat Weight'],.19)
    g.bump(bs,g.noise(p,138,2),.065 if polished else .19,.003 if polished else .008)


def gate_gold(g,bs):
    p=g.new("ShaderNodeNewGeometry").outputs['Position']
    brushed=vector(g,'MULTIPLY',p,(1.1,1.1,72.))
    grain=g.noise(brushed,4.3,2.)
    g.put(bs.inputs['Base Color'],(.62,.339,.093,1))
    g.put(bs.inputs['Metallic'],.92)
    g.put(bs.inputs['Roughness'],g.scale(grain,.22,.32))
    g.bump(bs,grain,.08,.00067)


def water_finish(g,bs,geo,open_water):
    p=geo.outputs['Position']
    wave=g.blend_height(g.noise(p,.18,3),g.noise(p,1.6,2.5),.29)
    g.bump(bs,wave,.045,.115)
    for name,value in [('IOR',1.333),('Coat Weight',.42),('Coat Roughness',.045),
                       ('Metallic',0.),('Roughness',.058),('Transmission Weight',.38 if open_water else .23)]:
        g.put(bs.inputs[name],value)
    if open_water:
        # Closed shells only: never put absorption on a single open sea plane.
        absorber=g.new('ShaderNodeVolumeAbsorption')
        absorber.inputs['Color'].default_value=(.015,.32,.28,1)
        absorber.inputs['Density'].default_value=.53
        g.link(absorber.outputs[0],g.tree.nodes.get('Material Output').inputs['Volume'])


def architecture():
    counts=dict(glass=0,masonry=0,membrane=0,water=0)
    membranes={}
    panels={}
    cache={}
    for ob in list(scene.objects):
        if ob.type!='MESH':continue
        for slot,mat in enumerate(list(ob.data.materials)):
            if mat is None:continue
            name=mat.name.lower()
            kind=None
            if ob.name.startswith("A4_Pier_Cladding") and re.search('limestone|stone',name):
                kind='tower'
            elif ob.name.startswith("LP4_Glass_Elevator_Tower") and 'white_wall' in name:
                kind='tower'
            elif ob.name.startswith('WG4_'):
                if re.search('tablet|motto_stone',name):kind='polished'
                elif 'paving' in name:kind='paving'
                elif re.search('granite|limestone|plinth',name):kind='bush_hammered'
            if kind:
                if (mat,kind) not in cache:
                    clone=mat.copy()
                    clone.name='V111_'+kind+'_'+mat.name
                    cache[mat,kind]=clone
                    panels[clone]=kind
                ob.data.materials[slot]=cache[mat,kind]
                continue
            if ob.name.startswith("A4_Crown_Sign_Frame"):
                dark=mat.copy()
                dark.name='A4 graphite sign lattice'
                shader=dark.node_tree.nodes.get("Principled BSDF")
                shader.inputs['Base Color'].default_value=(.046,.055,.069,1)
                shader.inputs['Metallic'].default_value=.75
                shader.inputs['Roughness'].default_value=.39
                ob.data.materials[slot]=dark
                continue
            if re.match(r'^(AL4|ND4|PHX4).*Roof',ob.name,re.I) and re.search('concrete_slab|paving|roof_deck|bitumen|white_frame',name):
                if mat not in membranes:
                    membranes[mat]=mat.copy()
                    membranes[mat].name='V4_Membrane_'+mat.name
                ob.data.materials[slot]=membranes[mat]
    for mat in list(bpy.data.materials):
        name=mat.name.lower()
        if not mat.node_tree or not mat.users:continue
        bs=mat.node_tree.nodes.get("Principled BSDF")
        if bs is None:continue
        g=Graph(mat.node_tree)
        geo=g.new("ShaderNodeNewGeometry")
        if mat in panels:
            stone_finish(g,bs,geo)
            panel_detail(g,bs,geo,panels[mat])
            counts['masonry']+=1
        elif mat==mirror or mat==sea or re.search(r'water|lib_mirror',name):
            water_finish(g,bs,geo,mat==mirror)
            counts['water']+=1
        elif re.search(r'glazing|glass|window|curtain|lib_(blue|ocean)|clerestory|skylight|_igu|hall_frosted',name) and not re.search('backboard|block|frame|grille',name):
            glazing(g,bs,geo,library="lib_" in name)
            counts['glass']+=1
        elif re.search(r'granite|limestone|stone|slab|tile|concrete|ashlar|joint|roof|membrane|bitumen|plinth|soffit|stucco|plaster|paving|dorm_(white|band|base)|canteen_white|white_frame|lib_(ivory|panel|flint|cap)|wall|zinc|brick|facade|render|parapet|cream|cladding|terracotta|ceramic|sandstone|plaza|masonry|gfrc',name):
            deck=bool(re.search('membrane|roof_deck|roof_terrace|roof_well|bitumen|pool_roof_dark',name))
            stone_finish(g,bs,geo,deck)
            counts['membrane' if deck else 'masonry']+=1
    assert set(panels.values())=={"tower","paving","polished","bush_hammered"}
    print("Finishes",counts,flush=True)
    assert min(counts.values())>0

class StreetMesh:
    """Metric quads shared with the offline visibility audit. No bpy here."""
    def __init__(self):
        self.parts={}
        self.instances=[]
        self.boards={}
    def poly(self,mat,points,faces):
        v,f=self.parts.setdefault(mat,([],[]))
        start=len(v)
        v.extend(points)
        f.extend(tuple(start+i for i in face) for face in faces)
    def quad(self,mat,*points):
        self.poly(mat,points,[(0,1,2,3)])
    def box(self,mat,x,y,z,w,d,h):
        self.poly(mat,[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1)
                       for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def tube(self,mat,a,b,r,n=8):
        a,b=np.array(a),np.array(b)
        t=b-a
        t=t/np.linalg.norm(t)
        u=np.cross(t,[0,0,1] if abs(t[2])<.9 else [0,1,0])
        u*=r/np.linalg.norm(u)
        v=np.cross(t,u)
        ring=[cos(i*2*pi/n)*u+sin(i*2*pi/n)*v for i in range(n)]
        side=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.poly(mat,[tuple(c+p) for c in (a,b) for p in ring],
                  side+[tuple(reversed(range(n))),tuple(range(n,2*n))])


def street_vehicle(kind):
    m=StreetMesh()
    box,tube=m.box,m.tube
    k=int(kind[-1])
    if kind.startswith('ride'):
        bike=k==0
        color=('yellow','jade','cream','red')[k]
        r=.322 if bike else .245
        for y in (-.555,.555):
            for j in range(14):
                a,b=j*pi/7,(j+1)*pi/7
                rr=r-(.026 if bike else .056)
                p=(0,y+rr*cos(a),r+rr*sin(a))
                q=(0,y+rr*cos(b),r+rr*sin(b))
                tube('tire',p,q,r-rr,6)
                if j%2==0:tube('rail',(0,y,r),p,.009,5)
            tube('rail',(-.078,y,r),(.078,y,r),.049 if bike else .119)
        for a,b in [((0,-.56,r),(0,-.18,.74)),((0,-.18,.74),(0,-.1,.29)),
                    ((0,-.1,.29),(0,-.555,r)),((0,-.1,.29),(0,.38,.57)),
                    ((0,.555,r),(0,.31,1.09))]:
            tube(color,a,b,.034 if bike else .05)
        tube('rail',(-.32,.31,1.09),(.32,.31,1.09),.026)
        if not bike:box('tire',0,-.208,.785,.39,.61,.091)
        if not bike:
            box(color,0,-.30,.573,.376,.611,.321)
            box('frame',0,.09,.275,.40,.57,.085)
            box(color,0,.398,.739,.387,.15,.49)
            box('cream',0,.423,.956,.29,.08,.16)
            for s in [-1,1]:
                tube('rail',(s*.19,.31,1.09),(s*.31,.37,1.29),.014)
                box('frame',s*.31,.37,1.3,.119,.036,.078)
        else:
            box('yellow',0,.54,.86,.34,.29,.21)
            tube('rail',(0,-.1,.35),(0,-.22,.93),.019)
            box('tire',0,-.22,.94,.19,.23,.055)
        tube('rail',(0,0,.30),(.17,.06,0),.016)
    else:
        color=('china','blue','warmgray')[k]
        # Sloped windshields, inset side glass and raised wheel hubs.
        box(color,0,0,.60,4.41,1.77,.68)
        box('frame',0,0,.305,4.43,1.78,.16)
        ring=[(-1.58,-.823), (1.51,-.823), (1.51,.823),(-1.58,.823)]
        m.poly('window',[(x,y,.934) for x,y in ring]+[(x*.619-.12,y*.85,1.437) for x,y in ring],
               [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        box(color,-.14,0,1.46,2.02,1.44,.082)
        for a,b in ring:
            tube(color,(a,b,.94),(a*.619-.12,b*.85,1.445),.046)
        for s in (-1,1):
            tube('frame',(-.21,s*.836,.94),(-.21,s*.718,1.45),.051)
            box('cream',2.216,s*.59,.768,.04,.43,.146)
            box('red',-2.216,s*.59,.768,.04,.43,.146)
            box(color,.97,s*.94,1.015,.247,.23,.11)
            for x in (-1.41,1.41):
                tube('tire',(x,s*.736,.317),(x,s*.931,.317),.317,18)
                tube('rail',(x,s*.934,.317),(x,s*.945,.317),.194,12)
        box('blue',2.218,0,.524,.04,.47,.17)
    return m


def smooth(ob):
    ob.data.polygons.foreach_set('use_smooth',np.ones(len(ob.data.polygons),dtype=bool))
    ob.data.update()
    return ob


def distant_tree(bark,leaves):
    # Lush leafy subtropical woodland canopy (shared OptiX BLAS, no smooth blob spheres).
    rng=np.random.default_rng(7701)
    U=rng.uniform
    verts,faces,indices=[],[],[]
    def emit(points,slot):
        k=len(verts)
        verts.extend(points)
        faces.append(tuple(range(k,len(verts))))
        indices.append(slot)
    def tube(a,b,r0,r1,n=5):
        a,b=np.array(a,float),np.array(b,float)
        d=b-a
        d/=max(np.linalg.norm(d),1e-6)
        u=np.cross(d,[1,0,0] if abs(d[0])<.9 else [0,1,0])
        u/=np.linalg.norm(u)
        v=np.cross(d,u)
        ring=[u*cos(t)+v*sin(t) for t in np.linspace(0,2*pi,n,endpoint=False)]
        for p,q in zip(ring,ring[1:]+ring[:1]):
            emit([a+p*r0,a+q*r0,b+q*r1,b+p*r1],0)
    def leaf(p,d,w,slot):
        h=p+.52*d+np.array([0,0,.14*np.linalg.norm(d)])
        emit([p,h+w,p+d,h-w],slot)
    def radial(t):
        return np.array([cos(t),sin(t),0.])
    up=np.array([0.,0.,1.])
    tube(-up*.25,up*5.4,.36,.16,6)
    tips=[]
    for i in range(12):
        az=i*2.4+U(-.22,.22)
        a=up*U(3.2,5.3)
        b=a+radial(az)*U(1.3,2.55)+up*U(1.8,3.8)
        tube(a,b,.14,.06,5)
        tips.append((b,1))
        for j in range(4):
            ang=az+U(-1.45,1.45)
            c=b+radial(ang)*U(.65,1.65)+up*U(-.35,2.2)
            tube(b,c,.055,.018,4)
            tips.append((c,2))
    for i in range(12):
        ang=i*2.4+U(-.3,.3)
        r=U(.2,1.9)
        tips.append((radial(ang)*r+up*U(9.2,11.6),3))
    for center,tier in tips:
        count=42 if tier<3 else 52
        for _ in range(count):
            ang=U(0,2*pi)
            p=center+rng.normal(0,[.85,.85,.62])
            if p[2]<4.1:p[2]=4.1+U(0,.6)
            d=(radial(ang)+up*U(-.55,.68))*U(.44,.84)
            w=radial(ang+pi/2)*U(.19,.29)
            if tier==1:
                slot=1 if U(0,1)<.68 else 2
            elif tier==2:
                slot=1 if U(0,1)<.32 else (2 if U(0,1)<.75 else 3)
            else:
                slot=2 if U(0,1)<.45 else 3
            leaf(p,d,w,slot)
    return make_mesh('Outer evergreen',verts,faces,[bark,*leaves],indices)


def landscape():
    mat=material('Maritime woodland',(.037,.101,.061),.88)
    g=Graph(mat.node_tree)
    p=g.new('ShaderNodeNewGeometry').outputs['Position']
    bs=mat.node_tree.nodes.get('Principled BSDF')
    dirt=g.blend_height(g.noise(p,.085,6),g.noise(p,5.3,4),.26)
    g.put(bs.inputs['Base Color'],g.mix((.016,.043,.029,1),(.086,.164,.085,1),dirt))
    g.bump(bs,dirt,.32,.16)
    # The woodland extends well beyond 1400 m and dips under the tidal bay.
    x,z=np.mgrid[-2060:2061:8.,-2060:2061:8.]
    height=woodland_height(x,z)
    # Keep the shared water volume clear of the low relief ground.
    wet=unary_union([Polygon(w['outer']).buffer(13) for w in data['waters']]+[Polygon(plazas['pond']).buffer(13)]+[LineString(s['points']).buffer(14) for s in data['streams']])
    height[sh.contains_xy(wet,x,z)]-=3.5
    shore=z-.626*x-535+14*np.sin(.018*x)+5*np.cos(.074*x)
    height-=np.clip(shore/14,0,1)*5
    m=x.shape[1]
    idx=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    smooth(make_mesh("Dark evergreen shore",np.c_[x.ravel(),-z.ravel(),height.ravel()].tolist(),
            np.c_[idx,idx+1,idx+m+1,idx+m].tolist(),[mat]))
    make_mesh("Xinglin Bay",[(-4600,-4600,-2.53),(4600,-4600,-2.53),
             (4600,4600,-2.53),(-4600,4600,-2.53)],[(0,1,2,3)],[sea])
    ridge=material("Tianma • eucalyptus",(.099,.178,.168),.91)
    verts,faces=[],[]
    angles,bands=768,64
    for i in range(angles):
        a=i*2*pi/angles
        fade=np.clip((sin(a)+.626*cos(a)+.27)/.76,0,1)
        for j in range(bands+1):
            t=j/bands
            r=1800+1100*t
            u=a+.084*sin(pi*t+.6)
            summit=(177+49*sin(5*u+1.7)+30*cos(13*u)+17*sin(27*u+.7)
                    +9*cos(51*u)+4*sin(97*u)+16*sin(3*pi*t+7*u))
            h=-8+fade*fade*(3-2*fade)*sin(pi*t)**2*summit
            verts.append((r*cos(a),r*sin(a),h))
            if j:
                k=i*(bands+1)+j
                b=((i+1)%angles)*(bands+1)+j
                faces.append((k-1,k,b,b-1))
    smooth(make_mesh("Tianma • C1 ridge",verts,faces,[ridge]))


def lanterns():
    pole=material("Powder-coated bronze",(.069,.074,.071),.38)
    pole.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.56
    led=material("Honey glass",(.98,.67,.27),.2)
    bs=led.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(1,.48,.125,1)
    key(bs.inputs['Emission Strength'],.075,28.)
    vertices,faces,slots=[],[],[]
    def loop(x,z,a,w,r,idx):
        start=len(vertices)
        for j in range(12):
            q=j*pi/6
            vertices.append((x+w*cos(q)*cos(a),w*sin(q),z-r*cos(q)*sin(a)))
            if idx is not None:
                k=start+j
                b=start+(j+1)%12
                faces.append((k-12,b-12,b,k))
                slots.append(idx)
    loop(0,-.18,0,.154,.154,None)
    loop(0,.42,0,.135,.135,0)
    loop(0,.48,0,.085,.085,0)
    loop(0,5.85,0,.052,.052,0)
    for j in range(1,13):
        a=pi*j/24
        loop(.98*(1-cos(a)),5.85+.98*sin(a),a,.052,.052,0)
    for x,r,idx in [(1.21,.046,0),(1.32,.17,0),(1.79,.215,1),(1.97,.01,1)]:
        loop(x,6.83,pi/2,r,r,idx)
    base=make_mesh("Bronze • arc 001",vertices,faces,[pole,led],slots)
    source=bpy.data.lights.new("Warm kerb pool",'POINT')
    source.color=(1,.52,.21)
    source.shadow_soft_size=.55
    source.use_shadow=True
    for f,energy in [(1,0),(79*FPS,0),(79*FPS+1,108)]:
        source.energy=energy
        source.keyframe_insert('energy',frame=f)
    for i,(x,z,h,a) in enumerate(PLACEMENT['lamps']):
        ob=bpy.data.objects.new(f'Arc {i+1:03d}',base.data) if i else base
        if i:scene.collection.objects.link(ob)
        ob.rotation_euler.z=a
        ob.location=(x,-z,h)
        glow=bpy.data.objects.new(f'Verge {i+1:03d}',source)
        glow.location=(x+1.55*cos(a),-z+1.55*sin(a),h+6.49)
        scene.collection.objects.link(glow)
    print("Lamps",len(PLACEMENT['lamps']),flush=True)


def lighting():
    world=bpy.data.worlds.new("Xiamen • twilight")
    scene.world=world
    world.use_nodes=True
    g=Graph(world.node_tree)
    photo=g.new('ShaderNodeTexEnvironment')
    photo.image=bpy.data.images.load(str(HERE/'assets/golden.exr'))
    sky=g.new('ShaderNodeTexSky')
    sky.sky_type='MULTIPLE_SCATTERING'
    sky.sun_disc=False
    for frame,el in [(1,13.5),(79*FPS,13.5),(79*FPS+1,-2.5)]:
        sky.sun_elevation=math.radians(el)
        sky.keyframe_insert('sun_elevation',frame=frame)
    sky.sun_rotation=math.radians(259)
    day=g.mix(photo.outputs[0],sky.outputs[0],.16)
    # Keep the cloud field and reflections continuous across the whole sky.
    normal=g.new('ShaderNodeTexCoord').outputs['Generated']
    z=g.split(normal)[2]
    horizon=g.scale(g.op('ABSOLUTE',z),1,0,.014,.2)
    day=g.mix(day,(1.24,.845,.57,1),g.op('MULTIPLY',horizon,.55),'MULTIPLY')
    twilight=g.mix((.026,.072,.285,1),(.94,.305,.086,1),g.op('POWER',horizon,2.5))
    blue=g.mix(twilight,photo.outputs[0],.42,'MULTIPLY')
    bg=world.node_tree.nodes.get("Background")
    g.put(bg.inputs[0],g.mix(day,blue,g.timed(0,1)))
    key(bg.inputs[1],.52,.57)
    sun=bpy.data.lights.new("Late amber","SUN")
    sun.angle=math.radians(1.06)
    sun.color=(1.,.674,.382)
    ob=bpy.data.objects.new("West sun",sun)
    scene.collection.objects.link(ob)
    for f,el,power in [(1,13.5,3.55),(79*FPS,13.5,3.55),(79*FPS+1,-2.5,0)]:
        # Azimuth 259 degrees clockwise from north.
        az=math.radians(259)
        direction=Vector((sin(az),cos(az),math.tan(math.radians(el))))
        ob.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
        ob.keyframe_insert('rotation_euler',frame=f)
        sun.energy=power
        sun.keyframe_insert('energy',frame=f)
    return world


def cinema_grade(world):
    view_layer=bpy.context.view_layer
    view_layer.use_pass_mist=True
    world.mist_settings.start=140.0
    world.mist_settings.depth=1550.0
    world.mist_settings.falloff='QUADRATIC'
    view_layer.update()
    if hasattr(scene,"use_nodes"):scene.use_nodes=True
    scene.render.use_compositing=True
    tree=bpy.data.node_groups.new('HQU • director grade','CompositorNodeTree')
    scene.compositing_node_group=tree
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    g=Graph(tree)
    render=g.new('CompositorNodeRLayers')
    render.scene=scene
    render.layer=view_layer.name
    view_layer.update()
    mist=g.op('MULTIPLY',render.outputs['Mist'],.31)
    haze=g.mix(render.outputs['Image'],(.9,.681,.48,1),mist)
    key(haze.node.inputs[2],(.9,.681,.48,1),(.064,.112,.276,1))
    glare=g.new('CompositorNodeGlare')
    g.put(glare.inputs['Image'],haze)
    # 5.2 menu sockets replace the old glare_type/quality RNA. Size is
    # normalized in 5.2, old size=7, mix=-0.35 translated to a gentle halo.
    def menu(pin,identifier,title):
        for option in (identifier,title):
            try:
                pin.default_value=option
                return
            except (TypeError,ValueError):
                continue
        raise RuntimeError("Unrecognized 5.2 menu "+pin.name+" / "+identifier)
    menu(glare.inputs['Type'],'FOG_GLOW','Fog Glow')
    menu(glare.inputs['Quality'],'HIGH','High')
    glare.inputs['Threshold'].default_value=1.25
    glare.inputs['Size'].default_value=.25
    glare.inputs['Strength'].default_value=.65
    width,height=scene.render.resolution_x,scene.render.resolution_y
    ramp=bpy.data.images.new('Lens shading • 10%',width=width,height=height,float_buffer=True,alpha=True)
    ramp.colorspace_settings.name='Non-Color'
    r2=np.linspace(-1,1,width,dtype='f')[None,:]**2+np.linspace(-1,1,height,dtype='f')[:,None]**2
    value=np.clip((r2-.17)/1.83,0,1)
    rgba=np.ones((height,width,4),dtype='f')
    rgba[:,:,:3]=(1-.1*value*value*(3-2*value))[:,:,None]
    ramp.pixels.foreach_set(rgba.ravel())
    ramp.update()
    vignette=g.new('CompositorNodeImage')
    vignette.image=ramp
    shaded=g.mix(glare.outputs['Image'],vignette.outputs['Image'],1,'MULTIPLY')
    grade=g.new('CompositorNodeColorBalance')
    g.put(grade.inputs['Image'],shaded)
    for pin in grade.inputs:
        if pin.identifier=='Color Lift':pin.default_value=(.995,.999,1.006,1)
        if pin.identifier=='Color Gain':pin.default_value=(1.022,1.006,.985,1)
    output=g.new('NodeGroupOutput')
    output.is_active_output=True
    g.link(grade.outputs['Image'],output.inputs[0])
    view_layer.update()
    assert all(link.is_valid for link in tree.links), 'Invalid compositor connection'
    print("Compositor",len(tree.nodes),"nodes",flush=True)


def setup_cycles():
    scene.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons["cycles"].preferences
    for backend in ["OPTIX","CUDA"]:
        try:
            prefs.compute_device_type=backend
            prefs.refresh_devices() if hasattr(prefs,'refresh_devices') else prefs.get_devices()
        except (TypeError,RuntimeError):
            continue
        if any(d.type==backend for d in prefs.devices):
            for d in prefs.devices:
                d.use=d.type==backend
            print("GPU",backend,[d.name for d in prefs.devices if d.use])
            break
    else:
        raise RuntimeError("No compatible GPU. Select a Colab NVIDIA GPU runtime.")
    scene.cycles.device='GPU'
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.02 if MODE=="CINEMA_90S" else .012
    scene.cycles.samples=48 if MODE=="CINEMA_90S" else (96 if MODE=="LOOKDEV_9" else 128)
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPENIMAGEDENOISE"
    scene.cycles.max_bounces=6
    scene.cycles.volume_bounces=0
    scene.render.use_persistent_data=True
    scene.render.resolution_x,scene.render.resolution_y=(1920,1080) if MODE!="STILLS_4K" else (3840,2160)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.fps=FPS
    scene.frame_end=FPS*90
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure=.15
    for look in ["AgX - Medium High Contrast","AgX - Punchy"]:
        try:
            scene.view_settings.look=look
            break
        except TypeError:
            continue


def complete(path):
    if not path.exists() or path.stat().st_size<1024:
        return False
    with path.open("rb") as f:
        f.seek(-8,2)
        return f.read()==b'IEND\xaeB\x60\x82'


def world_xyz(xzh):
    x,z,h=xzh
    return Vector((x,-z,h))


