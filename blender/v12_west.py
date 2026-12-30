"""V12.2 road and planting. Both cloud and offline audits call this exact geometry."""
import numpy as np
from v11_layout import street_point, STREET_TREES, terrain

def roadway(StreetMesh):
    m=StreetMesh()
    box=m.box
    tube=m.tube
    # Deck slightly under 170 mm native threshold. Legacy WG4 33-bar horizontal zebra
    # is recessed by strip_legacy_west_zebra(); replaced here by textbook perpendicular crossings.
    box('tarmac',0,-14.72,.014,170,14.0,.31)
    # Standard municipal perpendicular zebra crossings (stripes ALONG traffic direction x,
    # spanning full 14 m carriageway curb-to-curb across broken double-yellow line).
    crosswalks=[(-66.0,5.0),(-9.0,5.0),(58.0,5.0)]
    for cx,cw in crosswalks:
        for k in range(14):
            y_bar=-20.57+k*.90
            box('white',cx,y_bar,.1725,cw-.20,.45,.005)
        # Upstream white stop lines on both approaching half-carriageways (GB 5768.3).
        box('white',cx-cw/2-2.4,-11.20,.1725,.40,6.0,.005)
        box('white',cx+cw/2+2.4,-18.24,.1725,.40,6.0,.005)
        # Flush flat thermoplastic pedestrian advance warning diamonds (◇) on approaching lanes.
        for dx,yls in [(-cw/2-8.2,(-9.6,-12.9)),(cw/2+9.5,(-16.5,-19.8))]:
            for yl in yls:
                ox,oy,oz=cx+dx,yl,.174
                L,W,T=1.45,.62,.16
                # Four flush painted quads forming a crisp hollow diamond on the asphalt.
                outer=[(ox-L,oy,oz),(ox,oy+W,oz),(ox+L,oy,oz),(ox,oy-W,oz)]
                inner=[(ox-(L-T*1.6),oy,oz),(ox,oy+(W-T),oz),(ox+(L-T*1.6),oy,oz),(ox,oy-(W-T),oz)]
                for k in range(4):
                    nk=(k+1)%4
                    m.quad('white',outer[k],outer[nk],inner[nk],inner[k])
    # Double-yellow center line: solid outside crossings/gate mouth, broken at crosswalks,
    # and clean dashed double-yellow across the West Gate vehicle turning mouth (-5.8..+11.8).
    for sign in (-1,1):
        yy=-14.72+.155*sign
        for xa,xb in [(-85.0,-69.2),(-62.8,-12.2),(11.8,54.8),(61.2,85.0)]:
            box('yellow',(xa+xb)/2,yy,.171,xb-xa,.122,.004)
        for j in range(4):
            box('yellow',-4.2+j*4.4,yy,.171,2.2,.122,.004)
        # Edge solid white lines: continuous on opposite curb, open across West Gate mouth on campus side.
        if sign<0:
            box('white',0,-14.72-6.65,.172,170,.106,.005)
        else:
            for xa,xb in [(-85.0,-26.5),(26.5,85.0)]:
                box('white',(xa+xb)/2,-14.72+6.65,.172,xb-xa,.106,.005)
        # Dashed white lane dividers cleanly omitted inside all crosswalk + stop-line zones.
        for j in range(-10,11):
            lx=8.0*j
            if any(abs(lx-cx)<cw/2+4.8 for cx,cw in crosswalks):continue
            box('white',lx,-14.72+3.47*sign,.172,3.85,.142,.005)
        for j in range(20):
            x=sign*(30.65+2.75*j)
            box('curb',x,-7.65,.147,2.74,.21,.31)
        box('paver',sign*57.15,-5.2,.085,55.7,4.78,.42)
    # Feather the replacement surface into the existing road at each end.
    for side in (-1,1):
        edge=[]
        for x,width in ((side*85,7.),(side*92,5.56)):
            for y in (-14.72-width,-14.72+width):
                h=.169 if abs(x)==85 else float(terrain([street_point(x,y)[:2]])[0])+.0605
                edge.append((x,y,h))
        m.quad('tarmac',*(edge[k] for k in ((0,2,3,1) if side>0 else (0,1,3,2))))
    # Join to the straight throat while the road follows the GIS bearing.
    xy=[(x,y) for x,y in [(-29.2,-8.75),(29.2,-8.75),(29.2,-7.65+.029*29.2),(-29.2,-7.65-.029*29.2)]]
    m.quad('tarmac',*((x,y,.1695) for x,y in xy))
    # Walk, curb and tactile strip end at the new planting bed.
    box('paver',0,-24.85,.08,170,6.20,.43)
    for j in range(100):
        box('curb',-84.15+1.7*j,-21.8,.144,1.69,.18,.32)
    # Tactile strip, sidewalk joints, and central guardrail segments clear of crosswalks & gate mouth.
    box('ochre',0,-25.15,.299,170,.38,.006)
    for j in range(-84,85):
        box('joint',j,-24.85,.296,.012,6.1,.002)
    for j in range(10):
        box('joint',0,-22.1-.6*j,.2964,169.98,.012,.002)
    for xa,xb in [(-83.0,-71.0),(-61.0,-24.0),(24.0,53.0),(63.0,83.0)]:
        for z in (.40,.95):
            tube('rail',(xa,-14.72,z),(xb,-14.72,z),.043)
        n_posts=int(round((xb-xa)/.5))+1
        for j in range(n_posts):
            px=xa+j*.5
            tube('rail',(px,-14.72,.17 if j%4==0 else .4),(px,-14.72,.95),.042 if j%4==0 else .019,6)
    for x in STREET_TREES:
        box('soil',x,-23.05,.304,1.65,1.6,.018)
        for side in (-1,1):
            box('curb',x+side*.86,-23.05,.335,.08,1.78,.08)
            box('curb',x,-23.05+side*.84,.335,1.64,.08,.08)
    for x in (-82,-45,-25,25,46,81):
        y=-22.3
        tube('rail',(x,y,.3),(x,y,8.7),.091,12)
        tube('rail',(x,y,.3),(x,y,1.1),.16,12)
        tube('rail',(x,y,8.44),(x,y+1.22,9.05),.075)
        tube('rail',(x,y+1.22,9.05),(x,y+2,9.08),.069)
        box('rail',x,y+2.35,9.05,.38,.98,.14)
        box('lamp',x,y+2.35,8.967,.325,.85,.035)

    for j,(x,y) in enumerate([(-51,-19.89),(-32,-12.92),(-21,-19.89),(16,-19.89),(38,-9.6),(47,-19.89)]):
        m.instances.append(('car'+str(j%3),x,y,.169))
    assert not m.boards and set(m.parts)=={'tarmac','white','yellow','curb','paver','ochre','joint','rail','soil','lamp'}
    return m

def groves(placement):
    # Keep original point order for the seeded geometry-node instancers.
    groups=[placement[f'grove{i}'].copy() for i in range(6)]
    # Transplant only the sites in the F756–836 sight cones to the rear tree belt.
    # Indices are fixed by the checked v11_sites.npz. Preserve all other instances.
    for kind,ids,depth in [
        (1,[83,225,658,1109,1409,1835,2113,2303],-141.4),
        (4,[1059,1258,3393,6732,6910,10775,11647,12317,15611,16049,17321,17325],-140.)]:
        xy=np.array([street_point(x,depth)[:2] for x in np.linspace(-90,78,len(ids))])
        groups[kind][ids]=np.c_[xy,terrain(xy)]
    rng=np.random.default_rng(122228)
    extra=[[] for _ in groups]
    for pitch,first in ((6.5,-33.),(2.35,-29.6)):
        for y in np.arange(first,-139.,-pitch):
            for x in np.arange(-99.,89.,pitch):
                a,b=np.array([x,y])+rng.uniform(-.28,.28,2)*pitch
                if pitch>3 and abs(a)<21 and b>-51:continue
                pt=street_point(a,b)[:2]
                kind=int(rng.choice([0,1,2],p=[.19,.59,.22])) if pitch>3 else 4
                extra[kind].append(pt)
    for i,xy in enumerate(extra):
        if xy:groups[i]=np.vstack([groups[i],np.c_[xy,terrain(xy)]])
    return groups

def build(v):
    m=roadway(v.StreetMesh)
    mats={'curb':v.stone,'paver':v.material('West • paving',(.57,.52,.45),.69,'concrete_tiles_02',3.6),
          'tarmac':v.material('Duishan • asphalt',(.21,.23,.25),.58,'asphalt_02',4.65)}
    colours={'warmgray':(.38,.35,.31),'china':(.71,.72,.7),'rail':(.29,.32,.34),
             'frame':(.043,.052,.058),'window':(.024,.058,.079),'cream':(.85,.8,.645),
             'yellow':(.94,.53,.023),'red':(.63,.024,.021),'white':(.78,.77,.70),
             'ochre':(.61,.339,.09),'soil':(.077,.055,.032),'tire':(.019,.02,.022),
             'blue':(.044,.091,.16),'joint':(.098,.102,.103),'lamp':(1,.84,.60)}
    mats.update({k:v.material('West • '+k,col) for k,col in colours.items()})
    for key in ('tarmac','lamp','white','yellow','rail','frame','window','china','warmgray'):
        tree=mats[key].node_tree
        g=v.Graph(tree)
        bs=tree.nodes.get('Principled BSDF')
        geo=g.new('ShaderNodeNewGeometry')
        pos=geo.outputs['Position']
        if key=='tarmac':
            g.put(bs.inputs['Roughness'],g.scale(g.noise(pos,.52),.26,.67,.19,.81))
            g.bump(bs,g.noise(pos,64),.21,.008)
        elif key=='lamp':
            g.put(bs.inputs['Emission Color'],(*colours[key],1))
            v.key(bs.inputs['Emission Strength'],1.35,5.2)
        elif key in ('white','yellow'):
            g.bump(bs,g.noise(pos,86),.19,.005)
            g.put(bs.inputs['Roughness'],.47)
        elif key in ('china','warmgray'):v.stone_finish(g,bs,geo)
        else:
            g.put(bs.inputs['Metallic'],.23 if key=='window' else .51)
            g.put(bs.inputs['Roughness'],.045 if key=='window' else .31)
            if key=='window':g.put(bs.inputs['Coat Weight'],.75)
    def place(name,part,anchor):
        verts,faces,indices=[],[],[]
        for j,(points,polys) in enumerate(part.parts.values()):
            shift=len(verts)
            for x,y,h in points:
                east,south,_=street_point(x,y)
                verts.append((east+200,-south-228,h))
            faces.extend(tuple(i+shift for i in face) for face in polys)
            indices.extend([j]*len(polys))
        ob=v.make_mesh(name,verts,faces,[mats[k] for k in part.parts],indices)
        ob.location=v.world_xyz(street_point(*anchor))
        return ob
    place('V122 • Duishan road and crossings',m,(0,0,0))
    for kind,x,y,h in m.instances:
        ob=place('V122 • '+kind,v.street_vehicle(kind),(x,y,h))
        bevel=ob.modifiers.new('Soft edges','BEVEL')
        bevel.width=.072
        bevel.segments=2
    print('West road only',len(m.instances),'cars',len(m.boards),'boards')
