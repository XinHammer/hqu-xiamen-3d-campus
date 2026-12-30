"""V11 metric layout. Coordinates are east, south, elevation (metres)."""
import base64,json,math
from pathlib import Path
from math import cos,sin,pi
import numpy as np
import shapely as sh
from shapely.geometry import Point,Polygon,LineString,box
from shapely.ops import unary_union
from shapely import affinity

HERE=Path(__file__).resolve().parent
DATA=next((p for p in (HERE,HERE/'data',HERE.parent/'web/public/data',HERE.parent/'public/data') if (p/'campus.json').exists()),HERE)
GRID=next((p for p in (HERE,HERE.parent/'web/src/world',HERE.parent/'src/world') if (p/'terrainGrid.ts').exists()),HERE)
data = json.loads((DATA/"campus.json").read_text("utf8"))
plazas = json.loads((DATA/"plazas.json").read_text("utf8"))
grid = (GRID/"terrainGrid.ts").read_text("utf8")
sports = json.loads(grid.split("export const sportsPads = ")[1].split(";")[0])
mm = np.zeros((532,606))
for z,x,s in json.loads(grid.split(" = ",1)[1].split(";")[0]):
    row = np.frombuffer(base64.b64decode(s),dtype="<u2")
    i = (x+810)//3
    mm[(z+990)//3,i:i+len(row)] = row


def terrain(xz):
    """Exact uniform cubic B-spline used in terrainElevation.ts, with zero padding."""
    pts = np.reshape(xz,(-1,2))
    x,z = pts.T
    valid = (x>-807)&(x<999)&(z>-987)&(z<597)
    uv = (pts[valid]+[810,990])/3
    i,j = np.floor(uv).astype(int).T
    def weights(t):
        return [(1-t)**3,4-6*t*t+3*t**3,1+3*t+3*t*t-3*t**3,t**3]
    wx,wz = map(weights,(uv%1).T)
    out = np.zeros(len(pts))
    out[valid] = sum(mm[j+b-1,i+a-1]*u*v for a,u in enumerate(wx)
                     for b,v in enumerate(wz))/36000
    return out


def pads():
    records = []
    def add(rec, extra=(), skirts=(), height=None):
        p = Polygon(rec["outer"]).buffer(0)
        y = terrain([rec["center"]])[0] if height is None else height
        records.append((unary_union([p,*extra]),y,rec["id"],skirts or [p]))
        return y
    for sp in sports:
        if sp["id"].startswith("track"):
            oval = LineString([(.5,-42.2),(.5,42.2)]).buffer(49.2,quad_segs=8)
            oval = affinity.rotate(oval,-5.671,origin=(0,0))
            oval = affinity.translate(affinity.scale(oval,1,-1,origin=(0,0)),431.29,-432.45)
            track = add(sp,[box(398,-533,460,-510)],[oval])
        else:
            add(sp)
    for b in data["buildings"]:
        if not b["inCampus"] or b["category"]=="corridor_spine":
            continue
        key=b["id"]
        if key=="rel_6140107":
            add(b,[Polygon([(56,-90),(129,-153),(147,-134),(84,-74)])])
        elif key=="rel_6140047":
            stairs = [Polygon(r) for r in (
                [(408.63,68.72),(430.8,60.08),(431.89,62.87),(429.42,67.27),(423.98,71.76),(412.33,76.3),(410.81,74.31)],
                [(405.54,77.87),(411.69,75.47),(409.51,69.88),(403.36,72.28)],
                [(426.75,60.16),(429.17,59.21),(426.34,51.94),(423.92,52.89)])]
            add(b,[box(348,-126,435,80)],[Polygon(b['outer']),*stairs])
        else:
            add(b,height=track if key=="way_410478467" else None)
    add(dict(id="east_gate",outer=list(box(513.5,56,520.5,67).exterior.coords),center=[518,61.5]))
    return records


def lift(xy,registry):
    # Same ordered, closest polygon within 12 m as the web PadRegistry.
    result = terrain(xy)
    dist = np.full(len(xy),12.)
    x,z=xy.T
    for poly,y,_,_ in registry:
        a,b,c,d=poly.bounds
        ids=np.flatnonzero((x>a-12)&(x<c+12)&(z>b-12)&(z<d+12)&(dist>0))
        if not len(ids):
            continue
        inside=sh.intersects_xy(poly,x[ids],z[ids])
        result[ids[inside]]=y
        dist[ids[inside]]=0
        ids=ids[~inside]
        if len(ids):
            ds=sh.distance(poly,sh.points(xy[ids]))
            take=ds<dist[ids]
            result[ids[take]]=y
            dist[ids[take]]=ds[take]
    return result


def tree_sites(roads,water):
    # Match the original hero corridors with the larger tall-tree margins
    # for ALL instances. Distances here use web XZ, before Blender conversion.
    def disk(x,z,r):
        return Point(x,z).buffer(r)
    def frame(x,z,u,v,lo,hi,a,b):
        return Polygon([np.array([x,z])+np.array(u)*i+np.array(v)*j
                        for i,j in [(lo,a),(hi,a),(hi,b),(lo,b)]])
    c,s=cos(.568848),sin(.568848)
    u,v=(c,s),(s,-c)
    reserve=[
        disk(248.1,510.9,49),frame(248.1,510.9,u,v,-36,36,-70,36),
        frame(248.1,510.9,u,v,-22,22,22,236),disk(200.8,289.2,62),
        disk(150,6,38),disk(138,46,28),box(134,-24,188,34),
        disk(-200,-228,35),disk(-190,-218,19),disk(-234,-262,26),
        disk(-22,-138,26),frame(102,-118,(.742,-.670),(.670,.742),-32.2,32.2,-16.2,24.2),
        LineString([(412,34),(448,70)]).buffer(22),box(436,-14,463,38),
        disk(-40.16,20.32,25.5),disk(-307,-24,36),box(-207,-212,-161,-162),
        box(-118,-326,-26,-220),disk(56.6,-131.5,40),box(246,-104,282,-70),disk(518,61.5,16)]
    u=(cos(.560384056),sin(.560384056))
    v=(sin(.560384056),-cos(.560384056))
    reserve.append(frame(-347.09,37.83,u,v,270.5,301.5,88.5,133.5))
    for a,b in [(84.5,104.5),(190,211.5),(296.5,318.5),(403.5,418)]:
        reserve.append(frame(-347.09,37.83,u,v,a,b,115.5,142.5))
    reserve.extend(Polygon(b['outer']).buffer(1.65) for b in data['buildings'] if b['inCampus'])
    reserve.extend(Polygon(sp['outer']).buffer(2.6) for sp in sports)
    reserve.extend(LineString([br['p0'],br['p1']]).buffer(br['width']/2+7) for br in data['bridges'])
    reserve.extend(Polygon(w['outer']).buffer(3.6) for w in data['waters'][1:])
    reserve.extend(Polygon(f[0],f[1:]).buffer(.6) for z in plazas['zones'] for f in z['polygons'])
    reserve.extend([water.buffer(3.6),roads.buffer(1.3)])
    boundary=Polygon(data["campusBoundary"]).buffer(-2.3)
    free=boundary.difference(unary_union(reserve))
    sh.prepare(free)
    rng=np.random.default_rng(61026)
    def grid(pitch):
        x,z=np.mgrid[-560:620:pitch,-586:583:pitch].reshape(2,-1)
        pts=np.column_stack([x,z])+rng.uniform(-.27,.27,(len(x),2))*pitch
        pts=pts[sh.contains_xy(free,*pts.T)]
        rng.shuffle(pts)
        return pts
    pts=grid(6.65)
    shrubs=grid(2.35)
    if len(pts)<3000 or len(shrubs)<18000:
        raise RuntimeError(f"Planting area under budget: {len(pts)}, {len(shrubs)}")
    willow=sh.contains_xy(water.buffer(15),*pts.T)
    palm=~willow & (pts[:,1]>145) & sh.contains_xy(roads.buffer(9),*pts.T)
    bloom=~willow & ~palm & (rng.random(len(pts)) < np.where(pts[:,0]>330,.55,.18))
    groups=[pts[palm][:550],pts[~(willow|palm|bloom)][:2400],pts[bloom][:850],pts[willow][:380],shrubs[:18000]]
    if sum(map(len,groups))<20000 or any(not len(g) for g in groups):
        raise RuntimeError("Not enough clear planting locations")
    print("Planting",list(map(len,groups)))
    return groups

FPS=24
# Shot IDs are permanent. Keep west gate between Lin Plaza and the library.
ORDER=(0,1,2,3,8,4,5,6,7)
TIMES=[0,10,20,31,41,50,61,71,79,90]
WEST_CUT=46*FPS+1
def west(x,y,h=0.):
    return (-200-cos(.785)*x+sin(.785)*y,-228+sin(.785)*x+cos(.785)*y,h)

# Gate-local SW chainage, centreline from way_289975915. Heights in metres.
def street_point(x,y,h=0.):
    return west(x,y-.029*x,h)

STREET_TREES=(-62,-51,-41,-35,-29.2,24.8,33,43,53,64,75)

def selected_shots(value):
    if not value.strip():return list(range(9))
    ids=list(dict.fromkeys(int(n.strip())-1 for n in value.split(',')))
    if any(n not in range(9) for n in ids):raise ValueError("HQU_ONLY_SHOTS expects IDs 1 through 9")
    return ids

def still_name(i,reverse=False):
    if i==8:return "detail/shot_09_motto.png" if reverse else "shot_09_west_gate.png"
    return f"shot_{i+1:02}.png"

def still_jobs(ids):
    for i in ids:yield i,still_frame(i),still_name(i)
    if 8 in ids:yield 8,WEST_CUT+48,still_name(8,True)

STILL_T=[.44,.46,.53,.50,.52,.63,.52,.47,.30]
FSTOP=[5.6,8,5.6,11,8,5.6,11,11,4.5]
# All changes of lens and direction are made between shots. The final
# illumination switch is made at the cut, with no exposure interpolation.
SHOTS=[
 ((258.1,544.84,1.19),(257.0,543.25,1.36),(253.3,514.2,8.73),(253.3,514.25,8.72),28),
 ((143,518,12),(154,499,9.5),(191,289,46.8),(194,289,48.1),37),
 ((-7,359,8),(-102,302,10.5),(-138,153,10),(-233,94,12),32),
 ((-533,148,137),(-499,131,121),(-270,-84,1),(-258,-91,0),45),
 ((27,129,20),(40,124,16),(163,-21,9),(163,-22,9),35),
 ((432,102,10.5),(429,94,10.3),(413,41,14),(411,40,14),32),
 ((648,-718,196),(579,-698,166),(433,-373,6),(426,-376,6),35),
 ((353,952,270),(427,1345,643),(140,184,31),(35,35,17),29),
 (west(-1.7,-30.6,4.0),west(-1.1,-28.95,3.4),west(-.35,0,4.75),west(-.21,0,4.5),15.45)
]
FOCUS=[(248,511,7),(204,303,75),(-170,152,9),(-276,-66,10),
       (196,-6,10),(411,46,9),(430,-431,6),(204,303,66),west(0,-.495,1.46)]
def reverse_west(i,t):
    return i==8 and t>=120/215

def pose(i,t):
    a,b,c,d,f=SHOTS[i]
    if i==8:
        if reverse_west(i,t):
            a,b,c,d,f=west(1.8,16.2,3.45),west(1.25,13.5,3.05),west(0,.76,2.56),west(0,.76,2.34),35
            t=(t*215-120)/95
        else:t=t*215/119
    u=t*(.66+1.02*t-.68*t*t)
    return np.r_[np.array(a)*(1-u)+np.array(b)*u,np.array(c)*(1-u)+np.array(d)*u,f]

def frames(i):
    j=ORDER.index(i)
    return range(TIMES[j]*FPS+1,TIMES[j+1]*FPS+1)

def still_frame(i):
    r=frames(i)
    return r[round((len(r)-1)*STILL_T[i])]

def camera_at(i,frame):
    r=frames(i)
    return pose(i,(frame-r.start)/(len(r)-1))

def project(pose7,points):
    a,b,f=pose7[:3],pose7[3:6],pose7[-1]
    n=b-a
    n=n/np.linalg.norm(n)
    right=np.cross([0,0,1],n)
    right/=np.linalg.norm(right)
    down=np.cross(right,n)
    rel=np.array(points)-a
    depth=rel@n
    return .5+(rel@np.array([right,down]).T)*[f/36,f/20.25]/depth[...,None]

def gate(x,y,z):
    a=math.atan2(27.3,42.7)
    return (248.1+x*cos(a)+y*sin(a),510.9+x*sin(a)-y*cos(a),z)

STAIR_GRADE=terrain([[397.17,-30.54]])[0]
def stairs(x,y,z):
    a=math.radians(21.3)
    return (364.23+x*cos(a)-y*sin(a),-16.79-x*sin(a)-y*cos(a),z+STAIR_GRADE)

def track():
    q=np.linspace(0,2*pi,144,endpoint=False)
    a=math.radians(5.671)
    x=.5+46.26*np.cos(q)
    y=42.2*np.sign(np.sin(q))+46.26*np.sin(q)
    return np.c_[431.29+x*cos(a)+y*sin(a),-432.45+x*sin(a)-y*cos(a),np.full(len(q),.19+terrain([[431.29,-432.45]])[0])]

def targets(i,t):
    if i==8:
        y=.786 if reverse_west(i,t) else -.535
        return [west(x,y,h) for x in (-3.,-1.5,0.,1.5,3.) for h in (.91,1.55,2.25)]
    # Protected lines of sight. Bounds of distant context are checked separately.
    return [
        [gate(0,5.02,1.8),(203.9,303,92.35),(200.8,289.2,97.7)],
        [(204,303.2,92.35),(200.8,289.2,97.7),(204,304,20)],
        [(-138-95*t,153-59*t,12)],
        [(-307,-24,14),(-211,-119,6),(-285,-128,.4)],
        [(196.9,-5.9,10),(174,6,6),(119,65,1.2)],
        [stairs(21.5,-95,.5),stairs(21.5,-76,3.5),stairs(21.5,-56.2,6.25)],
        [(432,-432,7),(374,-434,15),(554,-75,10.82)],
        [(204,303,92.35),gate(0,0,19)]
    ][i]

def corridors():
    lines=[]
    for i in ORDER:
        for t in np.linspace(0,1,17):
            eye=pose(i,t)[:3]
            for p in targets(i,t):
                # Project only the part below maximum tree height onto the plan.
                ray=np.linspace(eye,p,201)
                low=ray[ray[:,2]<29]
                if len(low)>1:
                    lines.append(LineString(low[[0,-1],:2]))
    return unary_union([line.buffer(9.2,quad_segs=4) for line in lines])

def woodland_height(x,z):
    x,z=np.broadcast_arrays(x,z)
    ground=terrain(np.c_[x.ravel(),z.ravel()]).reshape(x.shape)
    noise=.63*np.sin(x*.029+np.cos(z*.035))+.31*np.sin(z*.087-x*.045)+.16*np.cos(x*.12+z*.13)
    return ground-1.25+noise

def placements():
    roads=unary_union([LineString(r['points']).buffer(max(r['width'],5.4)/2+1.62) for r in data['roads']])
    paths=unary_union([Polygon(p[0],p[1:]).buffer(0) for p in plazas['paths']])
    water=unary_union([Polygon(w['outer']).buffer(0) for w in data['waters']]+
                      [LineString(s['points']).buffer(2.4) for s in data['streams']]+[Polygon(plazas['pond']).buffer(0)])
    boundary=Polygon(data['campusBoundary'])
    throat=Polygon([west(x,y)[:2] for x,y in [(-28,-19),(28,-19),(28,12),(-28,12)]])
    framing=Polygon([street_point(x,y)[:2] for x,y in [(-105,-142),(92,-142),(92,-6),(-105,-6)]])
    keep=unary_union([corridors(),throat.buffer(3),framing.buffer(9)])
    sh.prepare(keep)
    groups=tree_sites(roads.union(paths),water)
    groups[0]=np.vstack((groups[0],[gate(x,y,0)[:2] for x in (-33,33) for y in (-6,9,23,39)]))
    rng=np.random.default_rng(11077)
    band=boundary.buffer(260).difference(boundary.buffer(20)).difference(roads.buffer(4)).difference(water.buffer(6))
    band=band.difference(unary_union([Polygon(sp['outer']).buffer(7) for sp in sports]))
    sh.prepare(band)
    xz=np.mgrid[-820:820:7.35,-870:870:7.35].reshape(2,-1).T
    xz+=rng.uniform(-2.7,2.7,xz.shape)
    x,z=xz.T
    forest=xz[sh.contains_xy(band,x,z)&(z<.626*x+405)&(rng.random(len(x))>.09)]
    groups.append(forest)
    result={}
    for idx,pts in enumerate(groups):
        pts=pts[~sh.contains_xy(keep,*pts.T)]
        # Two lateral groves behind the portals, outside both inscription sight cones.
        if idx in (0,1):
            offsets=[(-29,13),(29,13),(-24,17),(23,18)] if idx==0 else [(-35,11),(34,12),(-29,21),(29,22),(-21,25),(21,25)]
            pts=np.vstack((pts,[west(x,y)[:2] for x,y in offsets]))
        h=terrain(pts) if idx<5 else woodland_height(*pts.T)
        result['grove'+str(idx)]=np.c_[pts,h]
        if idx==1:
            result['grove1']=np.vstack((result['grove1'],[street_point(x,-23.05,.29) for x in STREET_TREES]))
    # Alternating verges along main roads. Face the arm inward across the curb.
    buildings=unary_union([Polygon(b['outer']).buffer(.8) for b in data['buildings'] if b['inCampus']])
    excluded=unary_union([buildings,water.buffer(1),keep,*(Polygon(s['outer']) for s in sports)])
    sh.prepare(excluded)
    lights=[]
    for r in data['roads']:
        if r['tier']!='campus_main' or r['bridge']:continue
        line=LineString(r['points'])
        for j,d in enumerate(np.arange(5,line.length-2,10.5)):
            m=np.array(line.interpolate(d).coords[0])
            u=np.array(line.interpolate(d+1).coords[0])-m
            if np.linalg.norm(u)<.01:continue
            v=np.array([-u[1],u[0]])/np.linalg.norm(u)*(-1)**j
            for sign in [1,-1]:
                p=m+sign*v*(max(5.4,r['width'])/2+.92)
                if sh.contains_xy(excluded,*p) or not boundary.contains(Point(p)):continue
                if lights and np.min(np.linalg.norm(np.array(lights)[:,:2]-p,axis=1))<8:continue
                lights.append((*p,math.atan2(sign*v[1],-sign*v[0])))
                break
    assert len(lights)>=320,len(lights)
    lamps=np.asarray(lights)[np.linspace(0,len(lights)-1,320).round().astype(int)]
    result['lamps']=np.c_[lamps[:,:2],terrain(lamps[:,:2])+.05,lamps[:,2]]
    return result

