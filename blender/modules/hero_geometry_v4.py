"""Small, metre-based closed solid builder. Mesh batches correspond to editable trades."""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

TAU = 2*math.pi
V = Vector


def batch_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def lerp(a,b,t):
    return tuple(p+(q-p)*t for p,q in zip(a,b))


def unit_normal(a,b):
    x,y = b[0]-a[0], b[1]-a[1]
    d = math.hypot(x,y)
    return -y/d, x/d


def offset_loop(points, shift):
    """Intersection of parallel lines. Signed offset to the left, regardless of winding."""
    ns = [V(unit_normal(a,b)) for a,b in zip(points, points[1:]+points[:1])]
    return [tuple(V(p)+(ns[i-1]+ns[i])*(shift/(1+ns[i-1].dot(ns[i]))))
            for i,p in enumerate(points)]


class Model:
    def __init__(self, name, origin, yaw, palette):
        self.col = batch_collection(name)
        self.origin, self.yaw, self.palette = V(origin),yaw,palette

    def part(self, name, yaw=None):
        return Part(self, name, self.yaw if yaw is None else yaw)

    def letters(self, name, center, size, spacing, depth, mat):
        # A portable, fixed four-character mesh, not an official calligraphy tracing.
        import json
        mark=json.loads(Path(__file__).with_name('hqu_inscription_v4.json').read_text(encoding='utf8'))
        part=self.part(name)
        vertices=[(center[0]+j*spacing+u*size,center[1]+d*depth,center[2]+v*size)
                  for j,u,d,v in mark['points']]
        part.solid(vertices,mark['faces'],mat)
        part.finish()


class Part:
    """Independent watertight modules, grouped into a small number of draw calls."""
    def __init__(self, model, name, yaw):
        self.model, self.name, self.yaw = model,name,yaw
        self.v,self.f,self.mi,self.mats = [],[],[],[]

    def solid(self, points, faces, mat):
        material = self.model.palette[mat]
        if material not in self.mats:
            self.mats.append(material)
        base = len(self.v)
        self.v.extend(points)
        self.f.extend(tuple(base+i for i in face) for face in faces)
        self.mi.extend([self.mats.index(material)]*len(faces))

    def loft(self, sections, mat, caps=True):
        n = len(sections[0])
        last = (len(sections)-1)*n
        faces = [tuple(reversed(range(n))),tuple(range(last,last+n))] if caps else []
        for b in range(0,last,n):
            for i in range(n):
                j=(i+1)%n
                faces.append((b+i,b+j,b+j+n,b+i+n))
        self.solid([p for sec in sections for p in sec],faces,mat)

    def prism(self, xy, bottom, top, mat):
        def ring(h):
            return [(x,y,h if isinstance(h,(float,int)) else h[i]) for i,(x,y) in enumerate(xy)]
        self.loft([ring(bottom),ring(top)],mat)

    def box(self, center, dims, mat, a=0.0):
        x,y,z = center
        u,v,h = [d/2 for d in dims]
        c,s = math.cos(a),math.sin(a)
        self.prism([(x+i*c-j*s,y+i*s+j*c) for i,j in [(-u,-v),(u,-v),(u,v),(-u,v)]],z-h,z+h,mat)

    def rod(self, p,q, width, mat, sides=4, depth=None):
        axis = V(q)-V(p)
        if axis.length < 1.e-6: return
        axis.normalize()
        right = axis.cross(V((0,0,1)) if abs(axis.z)<.9999 else V((0,1,0))).normalized()
        up = axis.cross(right)
        if sides == 4:
            ring = [right*(x*width/2)+up*(y*(depth or width)/2) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        else:
            ring = [(right*math.cos(i*TAU/sides)+up*math.sin(i*TAU/sides))*width/2 for i in range(sides)]
        self.loft([[tuple(V(end)+d) for d in ring] for end in (p,q)],mat)

    def wall(self,a,b,z0,z1,w,mat):
        self.rod((*a,(z0+z1)/2),(*b,(z0+z1)/2),w,mat,depth=z1-z0)

    def finish(self, bevel=0, merge=False):
        if not self.v: return
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.v,[],self.f)
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',self.mi)
        bm=bmesh.new()
        bm.from_mesh(me)
        if merge: bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.00003)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        ob=bpy.data.objects.new(self.name,me)
        self.model.col.objects.link(ob)
        ob.location=self.model.origin
        ob.rotation_euler.z=self.yaw
        ob['survey_status']=('OSM plan; profiles unmeasured' if self.name.startswith(('B4_','A4_OSM','SG4_west_Water','SG4_east_Water')) else
            'Published 40m diameter; panel layout estimated' if self.name.startswith('SG4_Arch') else
            'Front photo estimate; unobserved elevations simplified')
        if bevel:
            edge=ob.modifiers.new('磨边 · arris','BEVEL')
            edge.width,edge.segments,edge.limit_method=bevel,1,'ANGLE'
            edge.angle_limit=math.radians(28)
            edge.harden_normals=True
        return ob
