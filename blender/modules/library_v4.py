"""Zheng Nian Jin Library, Xiamen. Frontage +u runs SE; +v points inland to NE.
Architectural proportions and rectified metric grid derived from campus facade survey.
All heights, bay sizes, wall sections and boundaries between phases are provisional.
"""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model, lerp
from hero_materials_v4 import microfinish

KEY='rel_6139932'
ORIGIN=(96.42,54.29,0)
YAW=math.atan2(-66.24,60.61)
CS,SN=math.cos(YAW),math.sin(YAW)
AX=103.55
DECK=.235
STEP=4.225
FACE=41.45
W=24.0
H=23.10


def local(p):
    x,y=p[0]-ORIGIN[0],-p[1]-ORIGIN[1]
    return CS*x+SN*y,-SN*x+CS*y


def materials(pal,make):
    for name,rgb,r,m in [
        ('ivory',(.795,.772,.708),.56,.02),('panel',(.564,.568,.545),.49,.08),
        ('screen',(.53,.566,.58),.34,.46),('recess',(.063,.082,.089),.55,.18),
        ('blue',(.019,.123,.247),.093,.32),('ocean',(.038,.193,.278),.14,.22),
        ('window',(.081,.155,.19),.187,.32),('flint',(.33,.357,.363),.56,.04),
        ('cap',(.487,.473,.422),.4,.08),('garnet',(.136,.041,.037),.26,.11),
        ('inlay',(.198,.088,.064),.59,0),('leaf',(.084,.187,.031),.83,0),
        ('buxus',(.255,.325,.044),.79,0),('rubra',(.106,.035,.044),.84,0),
        ('enamel',(.49,.054,.029),.35,.34),('brass',(.886,.543,.141),.29,.61),
        ('skylight',(.29,.465,.54),.24,.12),('mirror',(.027,.127,.126),.11,.31)]:
        mat=make('V4_Lib_'+name,rgb,r,m)
        if name in ('panel','ivory','flint','cap','garnet','inlay'):
            microfinish(mat,84,.079,.00085)
        if name in ('leaf','buxus','rubra'):microfinish(mat,27,.38,.058)
        if name in ('blue','ocean','skylight','mirror','window'):
            bs=mat.node_tree.nodes['Principled BSDF']
            bs.inputs['Transmission Weight'].default_value={'blue':.55,'ocean':.4,'skylight':.35,'window':.12,'mirror':.34}[name]
            bs.inputs['IOR'].default_value=1.333 if name=='mirror' else 1.5
            bs.inputs['Coat Weight'].default_value=.31
            bs.inputs['Coat Roughness'].default_value=.085
        pal[name]=mat
    return pal


def box(p,x0,x1,y0,y1,z0,z1,mat):
    assert min(x1-x0,y1-y0,z1-z0)>.0001,(p.name,x0,x1,y0,y1,z0,z1)
    p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),mat)


def post(p,x,y,lo,hi,width=.57,mat='ivory',sides=4):
    p.rod((x,y,lo),(x,y,hi),width,mat,sides)


def guard(p,a,b,h,bars=4):
    n=max(1,round(math.dist(a,b)/1.55))
    for i in range(n+1):
        x,y=lerp(a,b,i/n)
        post(p,x,y,h,h+1.05,.052,'steel')
    for k in range(bars):
        z=h+.235+.81*k/(bars-1)
        p.rod((*a,z),(*b,z),.065 if k==bars-1 else .038,'silver')


def foundation(m,b):
    outer=[local(p) for p in b['outer'][:-1]]
    inner=[local(p) for p in b['holes'][0][:-1]]
    assert len(outer)==36 and len(inner)==4 and math.dist(outer[26],(0,0))<.001
    p=m.part('L4_OSM_Footprint')
    # Two watertight slabs share the cuts. The courtyard remains completely open.
    p.prism(outer[:27]+[inner[i] for i in (3,2,1,0)],-.08,DECK,'stone')
    p.prism(outer[26:]+[outer[0],inner[0],inner[3]],-.08,DECK,'stone')
    p.finish()
    return outer,inner


def fenestration(m,name,a,b,n,floors,screen=True,base=DECK,walk=False,open_end=False):
    """The front elevation has paired vertical framing AND banks of horizontal blades (plates A/F/I)."""
    wall=m.part('L4_'+name+'_Frames')
    glass=m.part('L4_'+name+'_WindowPanes')
    grille=m.part('L4_'+name+'_Fins')
    L=math.dist(a,b)
    theta=math.atan2(b[1]-a[1],b[0]-a[0])
    c,s=math.cos(theta),math.sin(theta)
    def place(p,u,v,z,w,d,h,mat):
        p.box((a[0]+c*u-s*v,a[1]+s*u+c*v,z),(w,d,h),mat,theta)
    pitch=L/n
    for j in range(floors):
        z=base+j*STEP
        shade=screen and (j>0 or base>1)
        place(wall,L/2,.15,z+STEP-.235,L,.76,.47,'panel' if shade else 'ivory')
        if walk and j==0 and floors==1:continue
        count=n-int(open_end and (j==floors-1 or walk and j==0))
        run=count*pitch
        place(glass,run/2,.39,z+1.93,run,.068,3.87,'window')
        place(wall,run/2,.24,z+.14,run,.41,.28,'panel')
        for t in (1.05,3.09):
            place(grille,run/2,.28,z+t,run,.105,.061,'metal')
        for k in range(count):
            mid=(k+.5)*pitch
            for u in (mid-pitch*.162,mid+pitch*.162):
                place(grille,u,.285,z+1.97,.071,.123,3.60,'silver')
            if shade:
                for t in range(8):
                    place(grille,mid,-.117,z+.46+.436*t,pitch-.235,.36,.08,'screen')
                place(grille,mid,.043,z+1.87,.061,.115,3.79,'silver')
    for k in range(n+1):
        x=k*pitch; top=base+floors*STEP
        place(wall,x,.034,(top+base)/2,.28 if k%2 else .39,.56,top-base,'panel' if screen else 'ivory')
        if screen and floors>1:
            place(grille,x,-.349,(top+base+STEP)/2,.126,.286,top-base-STEP,'silver')
    wall.finish(.014)
    grille.finish()
    glass.finish()


def roof(m,name,x0,x1,y0,y1,z,parapet=.42,mat='zinc'):
    p=m.part('L4_'+name+'_Roof')
    box(p,x0,x1,y0,y1,z-.334,z,'ivory')
    box(p,x0+.06,x1-.06,y0+.06,y1-.06,z,z+.076,mat)
    if parapet:
        for a,b in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
            p.wall(a,b,z,z+parapet,.192,'ivory')
            p.wall(a,b,z+parapet,z+parapet+.071,.248,'silver')
    p.finish(.013)


def west(m,xy,hole):
    z4,z5=DECK+4*STEP,DECK+5*STEP
    # Far west rounded, glazed reading room, with horizontal bands returning to the flat stair bay.
    drum=m.part('L4_West_Rounded_End')
    arc=[(-5.44+5.52*math.cos(a),2.05+5.52*math.sin(a)) for a in [math.radians(157+i*205/24) for i in range(25)]]
    for j in range(4):
        z=DECK+j*STEP
        for a,b in zip(arc,arc[1:]):
            drum.wall(a,b,z,z+STEP-.312,.098,'window')
            drum.wall(a,b,z+STEP-.329,z+STEP,.426,'panel')
            post(drum,*a,z,z+STEP,.095,'silver')
            drum.wall(a,b,z+1.04,z+1.113,.155,'metal')
    drum.prism(arc,z4-.03,z4+.16,'stone')
    # 8K drone #26/#35: open white radial-spoke wheel pergola capping the far-west glass rotunda.
    cx_d,cy_d,r_d=-5.44,2.05,5.38
    ring_out=[(cx_d+r_d*math.cos(i*math.pi/16),cy_d+r_d*math.sin(i*math.pi/16)) for i in range(32)]
    ring_hub=[(cx_d+1.05*math.cos(i*math.pi/12),cy_d+1.05*math.sin(i*math.pi/12)) for i in range(24)]
    for a,b in zip(ring_out,ring_out[1:]+ring_out[:1]):
        drum.wall(a,b,z4+.16,z4+.78,.34,'ivory')
    for a,b in zip(ring_hub,ring_hub[1:]+ring_hub[:1]):
        drum.wall(a,b,z4+.28,z4+.72,.26,'ivory')
    for k in range(8):
        ang=k*math.pi/4
        p0=(cx_d+1.05*math.cos(ang),cy_d+1.05*math.sin(ang),z4+.52)
        p1=(cx_d+r_d*math.cos(ang),cy_d+r_d*math.sin(ang),z4+.52)
        drum.rod(p0,p1,.28,'ivory',depth=.42)
    drum.finish()
    core=m.part('L4_West_Masonry')
    # West mass steps from a four-level glazed rotunda to a recessed fifth level.
    box(core,-9.00,21.43,1.27,61,.235,z4-.20,'recess')
    box(core,-8.88,20.81,3.96,59.61,z4,z5-.27,'panel')
    fenestration(m,'WestTopSide',(-9.47,59.96),(-9.47,3.71),16,1,False,z4)
    for x0,x1 in [(0,3.75),(11.47,16.1)]:
        for k in range(3):
            box(core,x0,x1,.05,1.42,DECK+(k+1)*STEP,DECK+(k+2)*STEP-.029,'limestone')
    box(core,-9,0,.28,5.8,DECK,z4,'ivory')
    box(core,-10.04,20.76,63.5,74.19,DECK,z4,'ivory')
    # 8K drone #35 (rear blind-spot refinement): NW rear elevation fenestration, stepped 4F pale roof
    # terrace, recessed open-frame concrete bays along NW rear flank, and NW corner cooling-tower tower.
    fenestration(m,'WestRearNorth',(58.0,74.19),(0.5,74.19),16,4,False)
    roof(m,'West_Rear',-9.8,58.5,59.98,74.10,z4+.28,.34,'stone')
    # Open concrete frame bays stepped along the NW rear flank (x=22..56, y=60..73, visible in #35).
    for x in (22.4,28.8,35.2,41.6,48.0,54.4):
        box(core,x,x+.38,60.2,73.5,z4+.30,z4+1.65,'ivory')
    box(core,22.4,54.8,60.2,60.65,z4+1.35,z4+1.72,'ivory')
    box(core,22.4,54.8,73.1,73.55,z4+1.35,z4+1.72,'ivory')
    # NW corner white mechanical penthouse containing 3 cylindrical cooling towers (#35 bottom-left).
    for a,b in [((-10.0,63.5),(-1.4,63.5)),((-1.4,63.5),(-1.4,74.0)),((-1.4,74.0),(-10.0,74.0)),((-10.0,74.0),(-10.0,63.5))]:
        core.wall(a,b,z4+.28,z4+3.75,.36,'ivory')
    box(core,-9.8,-1.6,63.7,73.8,z4+.28,z4+.52,'flint')
    for cy_ct in (65.8,68.8,71.8):
        core.rod((-5.7,cy_ct,z4+.52),(-5.7,cy_ct,z4+3.25),2.25,'silver',16)
        core.rod((-5.7,cy_ct,z4+3.25),(-5.7,cy_ct,z4+3.45),1.75,'metal',16)
    core.finish(.017)
    fenestration(m,'West_Base',(0,0),(24.8,0),8,1,False)
    fenestration(m,'West_Window',(3.75,.12),(11.47,.12),3,3,False,DECK+STEP)
    fenestration(m,'West_Upper',(-5,3.36),(28,3.36),10,1,False,z4)
    fenestration(m,'West_Return',(-9.36,63.55),(-9.36,6.38),16,4,True)
    roof(m,'West_Lower',-9.4,24.7,.12,64,z4,.32,'stone')
    roof(m,'West_High',-9.45,21.28,3.23,60,z5,.40,'road')
    cap=m.part('L4_West_Sunroof')
    for x in (-8.4,21.6):
        box(cap,x,x+6.15,-1.87,5.25,z5-.09,z5+.77,'ivory')
    for k in range(12):
        x=-2.24+k*1.997
        box(cap,x,x+.265,-1.77,4.44,z5+.12,z5+.58,'ivory')
    box(cap,-8.4,27.75,-2.08,-1.64,z5-.09,z5+.77,'ivory')
    # 8K drone #26/#35: white perimeter concrete louver pergola strips along west & inner edges of West_High roof.
    for x0,x1 in ((-9.35,-6.25),(18.25,21.15)):
        box(cap,x0,x0+.32,4.8,58.6,z5+.12,z5+.66,'ivory')
        box(cap,x1-.32,x1,4.8,58.6,z5+.12,z5+.66,'ivory')
        for k in range(22):
            yy=5.4+k*2.48
            box(cap,x0+.25,x1-.25,yy-.15,yy+.15,z5+.18,z5+.60,'ivory')
    cap.finish(.016)
    # The visible front is split into successively shorter banks on F.
    for j,(a,b,n,floors) in enumerate([(16.1,52.62,10,4),(52.62,63.55,3,3),(63.55,74.49,3,2),(74.49,89.79,4,1)]):
        h=DECK+floors*STEP
        fenestration(m,'Step%d'%j,(a,0),(b,0),n,floors,True,walk=j>=2,open_end=j<3)
        if j<3:
            # Plate F has a sky-lit open bay at the end of each stepped bank.
            # Behind the outer line of piers the upper glazing turns the corner.
            q=b-(b-a)/n
            block=m.part(f'L4_Step{j}_Section')
            low=DECK+(STEP if j>=2 else 0)
            box(block,a,q-.54,1.01,18.89,low,h-.24,'core')
            if j!=2:box(block,q-.54,b-.05,1.01,18.89,low,h-STEP-.26,'core')
            else:
                box(block,a,q-.54,1.01,18.89,DECK,low-.261,'core')
                fenestration(m,'GalleryEnd',(q,.33),(q,18.85),5,1,False)
            box(block,q-.55,b,.06,19.54,h-STEP-.31,h-STEP+.066,'ivory')
            for k in range(1,6):
                y=.1+k*3.84
                box(block,b-.374,b,y-.175,y+.175,h-STEP,h-.223,'ivory')
                box(block,q-.11,b,y-.175,y+.175,h-.587,h-.245,'ivory')
            box(block,b-.405,b+.07,0,19.55,h-.491,h+.116,'ivory')
            # C shows the pale open frame over the outside walk. Keep the slot open.
            box(block,q-.19,q+.045,0,19.53,h-.272,h+.098,'ivory')
            guard(block,(q+.09,.18),(b-.19,.18),h-STEP+.07)
            block.finish(.012)
            fenestration(m,'StepReturn%d'%j,(q,.34),(q,19.1),5,1,False,h-STEP)
        # An actual opening over both flights, not a stair behind a continuous fascia.
        if j==3:
            roof(m,'Step3',a,b,.075,13.87,h,0,'stone')
            roof(m,'Landing',a,80.82,13.87,14.64,h,0,'stone')
        else:
            roof(m,'Step%d'%j,a,q,.075,19.54,h,0,'stone')
            # Narrow solid strips surround the regularly spaced openings visible on z18.
            ribs=m.part('L4_Step%d_Roof_Lattice'%j)
            for xx in (q+.04,b-.97):
                box(ribs,xx,xx+.65,.075,19.54,h-.28,h+.084,'ivory')
            for k in range(6):
                y=.18+k*3.84
                box(ribs,q,b,max(y-.6,.05),min(y+.61,19.54),h-.26,h+.091,'ivory')
            ribs.finish(.013)
        rail=m.part('L4_Step%d_Balustrade'%j)
        guard(rail,(a,.25),(b,.25),h+.07)
        if j<3:
            guard(rail,(q-.091,.31),(q-.091,19.34),h+.074)
            guard(rail,(q,19.25),(b-.082,19.25),h+.083)
        guard(rail,(b-.09,.32),(b-.09,13.65 if j==3 else 19.14),h+.07)
        if j==3:guard(rail,(80.75,13.7),(b-.08,13.7),h+.07)
        for k in range(4):
            if j>=2 and not (j==3 and k==3):post(rail,b-.24,1.6+k*5.67,DECK,h-STEP+.14 if floors>1 else h)
        rail.finish()
    # Shallow courtyard-facing strip and internal walk; avoid filling the OSM void.
    gap=m.part('L4_Court_Base')
    box(gap,21.56,74.44,19.54,24.20,DECK,DECK+STEP-.4,'panel')
    box(gap,74.39,78.95,26.82,45.81,.229,DECK+2*STEP,'ivory')
    box(gap,59.22,73.89,24.96,50.9,DECK,DECK+4*STEP-.22,'ivory')
    gap.finish(.016)
    fenestration(m,'CourtFront',(59,24.39),(74.51,24.39),4,2,True,DECK+2*STEP)
    fenestration(m,'CourtEast',(74.49,24.38),(74.49,50.6),7,2,True,DECK+2*STEP)
    roof(m,'Court_Return',58.71,74.48,24.34,51.12,z4,.42,'stone')
    fenestration(m,'Court_Inner',(58.53,50.8),(58.53,24.66),7,4,False)
    roof(m,'Court_Walk',21.62,74.43,19.58,24.19,DECK+STEP,.42,'stone')
    fenestration(m,'CourtWest',(21.35,24.64),(21.35,50.63),7,4,False)
    fenestration(m,'CourtSouth',(58.3,24.17),(21.51,24.17),10,1,False)
    court=m.part('L4_Courtyard_Paving')
    court.prism(hole,.023,.178,'paving')
    for y in (27.16,48.01):
        box(court,24.08,54.26,y-1.21,y+1.21,.17,.44,'stone')
        box(court,24.3,54.04,y-1.08,y+1.08,.44,.518,'leaf')
    court.finish(.014)
    # East end of the stepped wing: upper reading room on columns.
    boxframe=m.part('L4_Raised_Reading_Room')
    box(boxframe,70.65,89.42,18.84,39.6,DECK+STEP-.39,DECK+STEP,'ivory')
    for x in (71.0,77.1,83.1,89.0):
        for y in (19.3,25.8,32.1,38.8):post(boxframe,x,y,DECK,DECK+STEP-.36,.593)
    # B / H: inset glazed strip and a thick, three-sided frame around the landing.
    z=DECK+STEP
    for x in (70.66,88.55):box(boxframe,x,x+.72,18.78,21.87,z,z+STEP,'ivory')
    box(boxframe,70.61,89.34,18.74,19.56,z+STEP-.73,z+STEP+.023,'ivory')
    box(boxframe,70.67,89.30,18.74,18.93,z-.49,z,'ivory')
    boxframe.finish(.019)
    bay=m.part('L4_Landing_Glazing')
    box(bay,71.37,88.59,21.45,21.53,z+.05,z+STEP-.313,'window')
    box(bay,71.37,88.59,21.42,21.55,z+STEP-.65,z+STEP-.31,'recess')
    for k in range(11):
        x=71.38+1.718*k
        post(bay,x,21.374,z,z+STEP-.505,.095,'silver')
    for hh in (.143,1.37,2.36,3.39):
        box(bay,71.36,88.58,21.32,21.47,z+hh,z+hh+.08,'silver')
    for x in (76.54,78.26,79.98):
        box(bay,x-.076,x+.076,21.28,21.43,z,z+2.43,'ivory')
    guard(bay,(81.1,18.96),(88.53,18.96),z)
    bay.finish(.006)
    fenestration(m,'ReadingSide',(89.26,21.64),(89.26,40),5,1,False,DECK+STEP)
    roof(m,'Reading',70.57,89.46,18.93,39.63,DECK+2*STEP,.18,'stone')

def steps(m):
    # Side flight is documented by G/H, not a monumental staircase across the glazed threshold.
    p=m.part('L4_Stair_Landings')
    rail=m.part('L4_Stair_Rails')
    z=DECK+STEP
    y=16.45
    box(p,71.0,81.1,y-1.81,y+1.81,z-.39,z,'stone')
    for x in (71.51,76.33,80.48):
        for yy in (y-1.27,y+1.27):post(p,x,yy,DECK,z-.37,.46,'ivory',16)
    # Connect rather than railing off the stair head. The slot is visible in G.
    box(p,71.0,81.1,18.26,18.87,z-.39,z,'stone')
    guard(rail,(71.24,y-1.77),(74.43,y-1.77),z)
    guard(rail,(78.36,y-1.77),(81.05,y-1.77),z)
    guard(rail,(71.24,y-1.71),(71.24,18.84),z)
    guard(rail,(81.05,18.25),(81.05,18.87),z)
    for x in (71.36,76.28,80.67):
        box(p,x-.168,x+.168,14.58,18.95,z-.597,z-.368,'ivory')
    for flight in range(2):
        x=81.08+flight*5.48
        z0=z-flight*STEP/2
        for j in range(13):
            h=z0-(j+1)*STEP/26
            box(p,x+.312*j,x+.312*(j+1),y-1.8,y+1.8,h-.39,h,'stone')
        if flight==0:
            box(p,x+4.056,x+5.48,y-1.8,y+1.8,z0-STEP/2-.39,z0-STEP/2,'stone')
            for dy in (-1.74,1.74):guard(rail,(x+4.055,y+dy),(x+5.48,y+dy),z0-STEP/2)
        for dy in (-1.75,1.75):
            for j in range(4):
                t=j/3
                post(rail,x+4.056*t,y+dy,z0-STEP*t/2-.12,z0-STEP*t/2+1.06,.058,'steel')
            for h in (.25,.515,.78,1.05):
                rail.rod((x,y+dy,z0+h),(x+4.056,y+dy,z0-STEP/2+h),.057,'silver')
            p.rod((x,y+dy,z0-.225),(x+4.056,y+dy,z0-STEP/2-.225),.172,'ivory',depth=.41)
    p.finish(.009)
    rail.finish()


def main_hall(m,xy):
    # Envelope returns from the atrium to the north-west corner and around the arc.
    # 8K drone #23/#26/#35/#44 refinement: split dark NW curved roof behind atrium + curved outer skylight
    # gallery strip from warm tan/beige ribbed curved East Wing roof + rear NE white roof pergola.
    z4,z5=DECK+4*STEP,DECK+5*STEP
    rear=m.part('L4_Arc_Rear')
    poly_w=xy[:6]+[(109.78,83.16),(115.6,64.44),(91.1,64.44),(91.10,50.97),(58.37,51.16),(21.52,50.9),(-9.54,60.09),xy[34],xy[35]]
    poly_e=[(109.78,83.16)]+xy[7:12]+[(146.87,51.02),(116.02,51.02),(115.6,64.44)]
    rear.prism(poly_w,DECK,z4-.04,'ivory')
    rear.prism(poly_w,z4-.04,z4+.12,'road')
    rear.prism(poly_e,DECK,z4-.04,'ivory')
    rear.prism(poly_e,z4-.04,z4+.16,'stone')
    # Curved pale-blue glass rim skylight band wrapping the NW rear arc (xy[3..6], visible in #35).
    for a,b in zip(xy[3:6],xy[4:7]):
        rear.wall(a,b,z4+.10,z4+.62,2.40,'skylight')
        rear.wall(a,b,z4+.60,z4+.72,.28,'silver')
    # East curved roof warm-beige tile seam ribs + 5-slat roof vent louver bank (#23/#44).
    for k in range(1,16):
        t=k/16
        p_out=lerp(xy[7],xy[10],t) if t<.5 else lerp(xy[8],xy[11],(t-.5)*2)
        p_in=(116.2+t*28.5,51.2)
        rear.rod((*p_in,z4+.20),(*p_out,z4+.20),.12,'cap',depth=.08)
    for k in range(5):
        lx=125.0+k*1.15
        box(rear,lx,lx+.42,49.5,54.8,z4+.18,z4+.58,'metal')
    # Rectangular white slatted roof pergola behind NE corner of blue atrium cube (#35/#44).
    for x in (110.5,120.2):
        box(rear,x,x+.36,64.6,76.8,z4+.20,z4+1.65,'ivory')
    for k in range(11):
        yy=65.2+k*1.12
        box(rear,110.5,120.5,yy-.16,yy+.16,z4+1.22,z4+1.65,'ivory')
    for a,b in zip(xy[:11],xy[1:12]):
        rear.wall(a,b,z4,z4+.57,.24,'ivory')
        rear.wall(a,b,z4+.57,z4+.65,.32,'silver')
        for j in range(4):
            v=DECK+j*STEP
            rear.wall(a,b,v+.76,v+3.46,.132,'window')
            rear.wall(a,b,v+3.47,v+3.72,.26,'panel')
            n=max(1,round(math.dist(a,b)/2.62))
            for i in range(n):post(rear,*lerp(a,b,i/n),v+.68,v+3.64,.105,'silver')
    rear.finish()
    # The high court-facing rooms, louvres and pale roof lattice behind the cube.
    for idx,(a,b,ny,n) in enumerate([(58.66,91.47,45.69,9),(115.66,128.08,45.6,4)]):
        fenestration(m,'High%d'%idx,(a,ny),(b,ny),n,4)
        fenestration(m,'Attic%d'%idx,(a,ny+3.41),(b,ny+3.41),n,1,False,z4)
        p=m.part('L4_High%d_Pergola'%idx)
        box(p,a,b,ny+.94,51.72,DECK,z4,'core')
        box(p,a,b,ny+4.23,58.8,z4,z5-.19,'panel')
        box(p,a,b,ny-.4,ny+.02,z5-.24,z5+.25,'ivory')
        for k in range(n+1):
            x=a+(b-a)*k/n
            if k%2==0:post(p,x,ny,z4,z5,.242)
            for dx in (0,1.20,2.40) if k<n else (0,):
                box(p,x+dx-.12,x+dx+.12,ny-.46,ny+3.68,z5-.24,z5+.16,'ivory')
        guard(p,(a,ny-.12),(b,ny-.12),z4+.03)
        p.finish(.012)
        roof(m,'High%d'%idx,a,b,ny+3.56,60.04,z5,.23,'stone')
    fenestration(m,'CourtNorth',(21.55,50.82),(58.35,51.22),10,4,False)
    # 8K drone #35/#44: open-top white walled mechanical tower containing 3 large cylindrical cooling towers!
    turret=m.part('L4_Roof_Screen')
    box(turret,63.62,79.68,53.62,66.76,z4,z4+2.10,'ivory')
    box(turret,64.15,79.15,54.15,66.20,z4+2.10,z4+2.35,'flint')
    # Perimeter walls rising to z=24.99 around the open-top cooling tower court.
    for x in (63.62,70.44,77.3):
        box(turret,x,x+.48,51.94,54.76,z4+2.10,24.97,'ivory')
    for xl,xr in ((64.1,70.44),(70.92,77.3)):
        for i in range(9):box(turret,xl,xr,52.03,52.33,21.65+i*.32,21.733+i*.32,'screen')
    box(turret,63.62,79.68,51.9,54.6,24.54,24.99,'ivory')
    box(turret,63.62,64.28,54.2,66.76,z4+2.10,24.99,'ivory')
    box(turret,77.77,79.68,51.9,66.76,z4+2.10,24.99,'ivory')
    box(turret,63.62,77.8,66.10,66.76,z4+2.10,24.99,'ivory')
    # 3 large cylindrical cooling towers visible inside the open-top mechanical enclosure (#44 bottom-left).
    for cy_t in (56.6,60.1,63.6):
        turret.rod((70.8,cy_t,z4+2.35),(70.8,cy_t,24.25),2.85,'silver',18)
        turret.rod((70.8,cy_t,24.25),(70.8,cy_t,24.48),2.20,'metal',18)
    turret.finish(.019)
    # Four levels of real, inset perimeter galleries leave the central atrium void.
    court=m.part('L4_Atrium_Walks')
    for j in range(1,5):
        z=DECK+STEP*j
        box(court,91.11,115.93,61.9,65.65,z-.55,z,'ivory')
        guard(court,(91.64,61.97),(115.47,61.97),z)
        for x in (91.2,113.28):
            box(court,x,x+2.62,46.52,61.94,z-.55,z,'ivory')
            u=x+(2.52 if x<100 else .08)
            guard(court,(u,46.59),(u,61.91),z)
    for x in (91.11,115.95):
        box(court,x-.25,x+.25,46.36,61.98,DECK,22.14,'ivory')
        for y in (47,54,61.58):post(court,x,y,.24,22.45,.74)
    box(court,91.02,116.04,64.42,65.44,.24,22.02,'ivory')
    for j in range(5):
        z=DECK+STEP*j
        box(court,91.55,115.54,64.24,64.49,z+.46,z+3.74,'window')
        for k in range(13):post(court,91.56+1.998*k,64.14,z+.42,z+3.85,.13,'silver')
    court.finish(.014)


def curtain(m):
    # Ten vertical bays and eleven horizontal bands. Three recessed nested portals on B/D/E.
    x0=AX-W/2
    z0=DECK
    sx,sz=W/10,H/11
    frame=m.part('L4_Curtain_Mullions')
    glass=m.part('L4_Curtain_Panes')
    clamps=m.part('L4_Curtain_Point_Supports')
    def depth(i,j):return min(i,9-i,10-j,3)*.34
    for i in range(10):
        for j in range(11):
            x=x0+sx*i
            z=z0+j*sz
            y=FACE+depth(i,j)
            if not (i in (4,5) and j<=2):
                box(glass,x+.017,x+sx-.017,y,y+.045,z+.012,z+sz-.012,'blue')
                box(frame,x,x+sx,y-.073,y+.171,z-.033,z+.04,'metal')
                if j>0:
                    for u in (x+.102,x+sx-.102):
                        for zz in (z-.107,z+.107):
                            clamps.rod((u,y-.062,zz),(u,y+.18,zz),.082,'silver',8)
            if i==0 or i==9:box(frame,x,x+sx,y+.04,y+.184,z+sz-.054,z+sz+.01,'metal')
            if i and depth(i-1,j)!=depth(i,j):
                a,b=sorted((FACE+depth(i-1,j),y))
                box(glass,x-.032,x+.032,a,b,z,z+sz,'ocean')
            if j<10 and depth(i,j+1)!=depth(i,j):
                a,b=sorted((FACE+depth(i,j+1),y))
                box(glass,x,x+sx,a,b,z+sz-.04,z+sz+.025,'ocean')
                box(frame,x,x+sx,a-.051,b+.09,z+sz-.101,z+sz+.009,'recess')
            if i!=5 or j>2:box(frame,x-.038,x+.038,y-.085,y+.193,z,z+sz,'metal')
    for i in range(1,4):
        for x in (x0+i*sx,x0+W-i*sx):
            y=FACE+(i-1)*.34
            box(frame,x-.041,x+.041,y-.104,y+.37,z0,z0+(11-i)*sz,'metal')
    for x in (x0,x0+W):
        post(frame,x,FACE,z0,H+.22,.172,'metal')
        box(glass,x-.04,x+.04,FACE,46.67,z0,z0+H,'ocean')
        for k in range(12):
            z=z0+sz*k
            box(frame,x-.08,x+.08,FACE,46.68,z-.032,z+.04,'metal')
        for y in [44.4,46.64]:post(frame,x,y,z0,z0+H,.156,'metal')
    glass.finish()
    frame.finish()
    clamps.finish()
    door=m.part('L4_Burnished_Entrance')
    for s in (-1,1):
        x=AX+s*2.577
        box(door,x-.175,x+.175,41.45,43.32,DECK,6.8,'stone')
        box(door,x-.12,x+.12,41.386,41.455,DECK,6.65,'silver')
        box(door,x-.18,x+.18,41.32,43.4,DECK,DECK+.297,'plinth')
    box(door,AX-2.76,AX+2.76,41.43,43.32,6.54,6.886,'ivory')
    box(door,AX-2.73,AX+2.73,41.378,41.46,6.585,6.822,'silver')
    for x in (AX-2.39,AX+2.39):
        box(door,x-.052,x+.052,41.372,43.12,DECK+.27,6.531,'silver')
        box(door,x-.021,x+.021,41.349,41.404,DECK+.27,6.508,'brass')
    box(door,AX-2.4,AX+2.4,41.349,41.401,6.472,6.522,'brass')
    for i in range(4):
        x=AX-2.4+i*1.2
        box(door,x+.018,x+1.182,43.03,43.12,DECK+.08,3.18,'ocean')
        post(door,x,43.015,DECK,3.28,.074,'silver')
        post(door,x+(.13 if i%2 else 1.07),42.907,1.01,1.94,.04,'steel',8)
    box(door,AX-2.4,AX+2.4,42.92,43.17,3.18,3.35,'steel')
    box(door,AX-2.4,AX+2.4,43.03,43.124,3.35,6.54,'blue')
    post(door,AX,43.011,3.35,6.55,.07,'metal')
    for x in (AX-2.34,AX-1.19,AX,AX+1.19,AX+2.34):
        post(door,x,42.957,DECK+.069,3.22,.053,'silver')
    for s in (-1,1):
        for x in (.13,2.27):
            for z in (1.08,1.88):
                door.rod((AX+x*s,42.895,z),(AX+x*s,43.063,z),.034,'steel')
    for k in range(3):
        box(door,AX-2.86,AX+2.86,40.71+k*.388,41.098+k*.388,.204,.226+.036*k,'cap')
    door.finish(.002)
    roofglass=m.part('L4_Square_Skylight')
    steel=m.part('L4_Skylight_Trusses')
    # 8K drone #26/#35/#44 refinement: dense horizontal silver metal louver sunshade deck surrounding
    # a flush circular ring collar with an ORTHOGONAL square-grid cyan glass skylight inside!
    z=H+.26
    cy_sky=53.46
    rad_sky=6.35
    for i in range(10):
        for j in range(9):
            x=x0+i*sx
            y=FACE+j*2.51
            box(roofglass,x+.016,x+sx-.016,y+.012,y+2.498,z,z+.09,'skylight')
    # Dense silver metal louver blades spanning the square roof outside the circular opening (#44).
    for j in range(36):
        yy=FACE+.35+j*(22.4/35)
        dy=abs(yy-cy_sky)
        if dy>=rad_sky+.18:
            box(steel,x0+.08,x0+W-.08,yy-.10,yy+.10,z+.14,z+.28,'screen')
        else:
            dx=math.sqrt(max(0.0,(rad_sky+.18)**2-dy*dy))
            if AX-dx>x0+.30:
                box(steel,x0+.08,AX-dx,yy-.10,yy+.10,z+.14,z+.28,'screen')
            if AX+dx<x0+W-.30:
                box(steel,AX+dx,x0+W-.08,yy-.10,yy+.10,z+.14,z+.28,'screen')
    for i in range(11):
        x=x0+i*sx
        box(steel,x-.06,x+.06,FACE,64.78,z-.23,z+.16,'metal')
        box(steel,x-.043,x+.043,FACE,64.78,z-1.021,z-.925,'steel')
        for k in range(18):
            y=FACE+1.255*k
            steel.rod((x,y,z-(.977 if k%2 else .14)),(x,y+1.255,z-(.14 if k%2 else .977)),.053,'steel')
    for i in range(10):
        y=FACE+i*2.51
        box(steel,x0,x0+W,y-.06,y+.06,z-.15,z+.14,'metal')
    for x in (x0,x0+7.2,x0+16.8,x0+24):
        post(steel,x,43.59,.23,z-.17,.219,'metal')
    def ring(rad,h):return [(AX+rad*math.cos(i*math.pi/24),cy_sky+rad*math.sin(i*math.pi/24),h) for i in range(48)]
    roofglass.loft([ring(rad_sky,z+.10),ring(rad_sky,z+.28),ring(2.2,z+.36)],'skylight')
    r_ring=ring(rad_sky+.04,z+.32)
    for i,q in enumerate(r_ring):
        steel.rod(r_ring[i-1],q,.24,'silver',depth=.28)
    # Orthogonal square mullion grid inside the circular skylight (verified by 8K #35 & #44).
    for k in range(-4,5):
        off=k*1.38
        span=math.sqrt(max(0.0,(rad_sky-.12)**2-off*off))
        if span>.40:
            steel.rod((AX-span,cy_sky+off,z+.33),(AX+span,cy_sky+off,z+.33),.075,'metal',depth=.10)
            steel.rod((AX+off,cy_sky-span,z+.33),(AX+off,cy_sky+span,z+.33),.075,'metal',depth=.10)
    # Front triangulated header and vertical wind trusses in the interior photograph E.
    for y in (FACE+.26,64.03):
        for zz in (z-.19,z-1.28):
            box(steel,x0,x0+W,y-.073,y+.073,zz-.064,zz+.064,'metal')
        for i in range(20):
            x=x0+1.2*i
            steel.rod((x,y,z-(1.28 if i%2 else .19)),(x+1.2,y,z-(.19 if i%2 else 1.28)),.131,'metal')
    for x in (x0+.09,x0+7.2,x0+16.8,x0+W-.09):
        y=43.59
        post(steel,x,y+.755,DECK,z-.37,.112,'metal')
        for k in range(10):
            base=DECK+sz*k
            steel.rod((x,y+(.755 if k%2 else 0),base),(x,y+(0 if k%2 else .755),base+sz),.086,'metal')
    for x in (x0,x0+W):
        box(roofglass,x-.061,x+.061,46.66,64.1,22.11,z,'skylight')
    box(roofglass,x0,x0+W,64.06,64.20,21.96,z,'skylight')
    box(steel,x0-.09,x0+W+.09,FACE-.04,FACE+.23,z-.13,z+.124,'silver')
    steel.finish()
    roofglass.finish()

def east(m,xy):
    pier=m.part('L4_East_Pierced_Blade')
    h=DECK+4*STEP
    # Thin blade edge and the glazed vertical stair slot beside it, not a solid tower.
    box(pier,122.26,122.97,-2,22.5,DECK,h,'ivory')
    box(pier,122.26,122.97,3.72,22.5,h,22.42,'ivory')
    for y in (-2.00,3.18):box(pier,122.26,122.97,y,y+.55,h,22.42,'ivory')
    for z in (h+1.97,21.86):box(pier,122.26,122.97,-1.47,3.2,z,z+.56,'ivory')
    for i in range(5):
        box(pier,122.20,122.26,-1.94,22.4,DECK+i*3.357,DECK+(i+1)*3.357-.027,'ivory')
    box(pier,123.05,130.38,-1.02,21.5,DECK,21.45,'ivory')
    box(pier,123,126.08,-1.92,-1.77,DECK,h-.113,'window')
    for i in range(4):post(pier,123+i*1.02,-1.97,DECK,h,.066,'silver')
    for i in range(17):
        z=DECK+1.018*i
        box(pier,123.0,126.09,-2,-1.82,z,z+.064,'silver')
    box(pier,126.06,130.76,-1.86,-1.02,DECK,21.45,'ivory')
    box(pier,126.54,130.28,-1.99,-1.875,18.95,20.95,'window')
    post(pier,128.39,-2.01,18.95,20.95,.086,'silver')
    box(pier,126.45,130.38,-2.04,-1.86,19.90,20.00,'silver')
    pier.finish(.011)
    roof(m,'StairTower',122.94,131.09,-2.06,22.56,21.65,.22,'road')
    # 8K drone #23/#26/#44: 4 tall round columns along west edge, bow-front curved cantilever decks,
    # BOTH the inland white 6-skylight roof canopy AND the front L-shaped red steel cantilever beam!
    pavilion=m.part('L4_East_Cantilevers')
    rail=m.part('L4_East_Guards')
    col_ys=(0.13,7.16,14.19,21.21)
    # Graceful curved bow-front slab perimeter curving from (111.83,-1.74) around to (122.47,-1.74).
    bow_pts=[(111.83+10.64*k/12,-1.74-1.35*math.sin(math.pi*k/12)) for k in range(13)]
    slab_poly=[(111.83,22.50)]+bow_pts+[(122.47,22.50)]
    for j in (2,3):
        z=DECK+j*STEP
        pavilion.prism(slab_poly,z-.64,z,'ivory')
        for y in col_ys:
            box(pavilion,111.89,122.36,y-.18,y+.18,z-.99,z-.62,'stone')
        for x in (112.48,117.2,121.58):
            box(pavilion,x-.18,x+.18,-1.71,22.39,z-.99,z-.62,'stone')
        for a,b in zip(bow_pts,bow_pts[1:]):
            guard(rail,a,b,z,5)
        guard(rail,(111.97,-1.52),(111.97,22.38),z,5)
    for y in col_ys:
        post(pavilion,112.48,y,DECK,DECK+STEP*2-.66,.844,'ivory',24)
        post(pavilion,112.48,y,DECK,DECK+.221,.928,'stone',24)
    box(pavilion,112.51,122.29,.19,22.06,DECK+STEP*2+.03,DECK+STEP*3-.85,'window')
    for x in range(113,123):post(pavilion,x,.12,DECK+STEP*2,DECK+STEP*3-.64,.081,'silver')
    for y in range(1,23):post(pavilion,112.45,y,DECK+STEP*2,DECK+STEP*3-.64,.082,'silver')
    for z in (9.54,10.74,11.68):
        box(pavilion,112.45,122.4,.04,.22,z,z+.07,'silver')
        box(pavilion,112.37,112.55,.13,22.12,z,z+.07,'silver')
    for i in range(5):
        box(pavilion,112.06,122.13,-2.01-i*.387,-1.624-i*.387,.206,.767-i*.108,'stone')
    box(pavilion,112.06,122.18,-1.63,20.4,.20,.775,'stone')
    guard(rail,(112.02,-1.68),(112.02,21.25),.773)
    box(pavilion,119.15,122.35,9.0,21.62,4.58,4.99,'ivory')
    box(pavilion,122.046,122.16,11.1,21.44,.26,4.52,'window')
    for j in range(9):post(pavilion,122.01,11.16+j*1.28,.772,4.52,.084,'silver')
    pavilion.finish(.016)
    for y in col_ys:
        for x in (112.12,122.08):
            rail.box((x,y,8.335),(.3,.08,.474),'panel')
    rail.finish()
    # 8K drone #44 (H=39.3m) & #26 (H=67.7m) definitively resolve the East Terrace roof:
    # 1) Inland 2/3 (y=7.2..22.5): cantilevered white flat canopy with 6 rectangular recessed skylight bands,
    #    supported by 3 white round columns along x=112.48.
    # 2) Front 1/3 (y=-1.5..7.2): open terrace with 1 white round corner column at (114.6, 1.8) supporting
    #    the iconic L-shaped red steel I-beam tying the pierced blade wall (x=122.26) to the white canopy!
    p=m.part('L4_East_Red_Span')
    z_deck=DECK+STEP*3
    z_can=16.85
    # Inland white canopy supported by 3 round columns on the west edge.
    for cy_c in (7.45,14.19,21.21):
        post(p,112.48,cy_c,z_deck,z_can,.72,'ivory',20)
    # Thick white cantilevered canopy slab with 6 crisp recessed skylight strips (#44 zoom).
    box(p,111.75,122.50,7.15,22.45,z_can,z_can+.58,'ivory')
    box(p,112.15,122.15,7.55,22.05,z_can+.58,z_can+.64,'stone')
    for k in range(6):
        sy0=8.65+k*2.18
        box(p,113.4,120.8,sy0,sy0+1.12,z_can+.56,z_can+.72,'skylight')
        box(p,113.3,120.9,sy0-.08,sy0+.06,z_can+.60,z_can+.74,'silver')
        box(p,113.3,120.9,sy0+1.06,sy0+1.20,z_can+.60,z_can+.74,'silver')
    # Single white round column on the open front terrace supporting the red steel L-beam.
    rx,ry=114.65,1.85
    post(p,rx,ry,z_deck,z_can+.08,.74,'ivory',20)
    box(p,rx-.36,rx+.36,ry-.36,ry+.36,z_can+.04,z_can+.16,'steel')
    # Red steel L-beam Arm 1 (running North from column to white canopy fascia).
    box(p,rx-.055,rx+.055,ry-.16,7.25,z_can+.16,z_can+.52,'enamel')
    for h0 in (z_can+.14,z_can+.50):
        box(p,rx-.17,rx+.17,ry-.18,7.25,h0,h0+.055,'enamel')
    # Red steel L-beam Arm 2 (running East from column straight into the tall white pierced blade wall).
    box(p,rx-.16,122.35,ry-.055,ry+.055,z_can+.16,z_can+.52,'enamel')
    for h0 in (z_can+.14,z_can+.50):
        box(p,rx-.18,122.35,ry-.17,ry+.17,h0,h0+.055,'enamel')
    # Small red-brown vent hood on the stair tower roof cap (#23 zoom).
    box(p,125.6,127.0,2.2,3.4,21.84,22.98,'garnet')
    p.finish(.013)
    z2=DECK+STEP*2
    wing=m.part('L4_East_Return')
    poly=[(130.8,-1.36),(145.60,-1.41),(146.67,62.44),(120.76,62.29),(120.76,22.49),(130.8,22.49)]
    wing.prism(poly,DECK,z2-.11,'ivory')
    wing.prism(poly,z2-.11,z2+.121,'flint')
    for a,b in zip(poly,poly[1:]+poly[:1]):
        wing.wall(a,b,z2+.11,z2+.56,.22,'ivory')
        guard(wing,a,b,z2+.54)
    wing.finish()
    fenestration(m,'EastLow',(130.73,-2.06),(146.11,-2.07),4,2)
    fenestration(m,'EastOutside',(146.21,-1.78),(147.31,62.24),18,2,False)
    fenestration(m,'EastInside',(120.07,45.65),(120.04,22.66),6,2)
    # Upper portion set back behind the lower wing, matching the change in roof colour on z18.
    higher=m.part('L4_East_Terrace')
    box(higher,130.45,141.53,12.64,55.5,z2,z2+STEP-.11,'ivory')
    higher.finish(.018)
    fenestration(m,'EastUpper',(129.87,11.89),(142.13,11.89),4,1,False,z2)
    fenestration(m,'UpperReturn',(142.16,12.02),(142.16,55.49),12,1,False,z2)
    fenestration(m,'UpperIn',(129.88,55.49),(129.88,12.02),12,1,False,z2)
    roof(m,'EastUpper',129.75,142.22,11.82,55.67,z2+STEP,.42,'stone')
    arc=m.part('L4_East_Curved_Parapet')
    points=[(140.9+5.78*math.sin(math.pi*i/26),3.4+i*2.16) for i in range(27)]
    for a,b in zip(points,points[1:]):
        arc.wall(a,b,z2+.12,z2+.84,.305,'ivory')
        arc.wall(a,b,z2+.84,z2+.91,.333,'silver')
    arc.finish()


def tablet(m):
    x,y=125.27,-9.18
    p=m.part('L4_Garnet_Nameplate')
    box(p,x-4.7,x+4.7,y-1.35,y+1.41,.157,.293,'flint')
    box(p,x-3.48,x+3.48,y-.325,y+.37,.293,.484,'plinth')
    box(p,x-3.97,x+3.97,y-.367,y+.416,.484,1.938,'garnet')
    for k in range(5):
        a=x-3.965+1.586*k
        box(p,a,a+1.574,y-.41,y-.365,.50,1.927,'garnet')
    box(p,x-3.967,x+3.967,y-.427,y-.405,.593,.813,'inlay')
    p.finish(.009)
    data=json.loads(Path(__file__).with_name('library_inscription_v4.json').read_text(encoding='utf8'))
    for name,z,dist,mat in [('name',1.352,.458,'brass'),('latin',.702,.438,'tablet')]:
        label=m.part('L4_Inscription_'+name)
        label.solid([(x+i,y-dist+j,z+k) for i,j,k in data[name]['points']],data[name]['faces'],mat)
        label.finish()


def plaza(m):
    p=m.part('L4_Plaza')
    p.prism([(-11.3,1.29),(-10.05,-31.01),(32.4,-30.88),(43.4,-26.3),(86.17,-26.3),
             (88.27,-36.55),(116.63,-36.55),(121.47,-30.7),(124.34,-20),(137,-10.7),
             (140.4,-1.39),(120.08,1.63),(120.13,45.62),(79.23,45.65),(74.27,19.45),
             (89.68,19.41),(89.67,-.01),(-.1,-.01)],-.073,.204,'paving')
    # The water feature stops inside the plaza. A level apron reaches the near edge of way_166403407.
    p.prism([(97.18,-37.91),(103.57,-37.7),(110.12,-36.36),(110.12,-35.92),(97.18,-35.92)],.033,.201,'paving')
    p.finish()
    details=m.part('L4_Granite_Inlays')
    for k in range(7):
        x=AX-12.3+4.10*k
        box(details,x-.144,x+.144,-34.33,41.82,.204,.214,'flint')
    for j in range(18):
        y=-32.09+4.1*j
        box(details,90.94,116.18,y-.131,y+.131,.204,.215,'flint')
        for i in range(7):
            x=AX-12.3+4.1*i
            box(details,x-.246,x+.246,y-.246,y+.246,.215,.226,'inlay')
    # Recessed beds below a field of large individual flags; coloured bands stay on top.
    for i in range(6):
        for j in range(17):
            x,y=AX-12.30+i*4.1,-32.09+j*4.1
            for u in range(4):
                for v in range(4):
                    a=x+.158+u*.946
                    b=y+.149+v*.95
                    box(details,a,a+.936,b,b+.939,.204,.213,'paving')
    details.finish()
    curb=m.part('L4_Pool_Coping')
    water=m.part('L4_Pool_Water')
    ay,by=-20.7,32.08
    box(curb,AX-1.12,AX+1.12,ay,by,.206,.379,'basin')
    box(water,AX-.90,AX+.90,ay+.14,by-.14,.381,.644,'mirror')
    for s in (-1,1):
        x=AX+s*1.13
        box(curb,x-.248,x+.248,ay,by,.196,.729,'stone')
        for j in range(34):
            a=ay+j*(by-ay)/34
            box(curb,x-.29,x+.29,a+.009,a+(by-ay)/34-.009,.729,.818,'cap')
    box(curb,AX-1.448,AX+1.448,by-.285,by+.152,.197,.83,'stone')
    box(curb,AX-1.51,AX+1.51,by-.316,by+.161,.83,.893,'cap')
    # No transverse dam across the water in C.
    for s in (-1,1):
        x=AX+s*1.458
        box(curb,x-.576,x+.576,ay-.29,ay+.144,.197,.748,'stone')
        box(curb,x-.618,x+.618,ay-.319,ay+.18,.748,.824,'cap')
    # Wider end reservoir visible in C and F with a return around the stone rim.
    box(curb,AX-1.965,AX+1.965,ay-1.57,ay-.29,.199,.503,'stone')
    box(water,AX-1.67,AX+1.67,ay-1.31,ay-.29,.504,.644,'mirror')
    box(water,AX-.90,AX+.90,ay-.29,ay+.14,.504,.644,'mirror')
    box(curb,AX-2.01,AX+2.01,ay-1.682,ay-1.307,.197,.749,'stone')
    box(curb,AX-2.064,AX+2.064,ay-1.732,ay-1.236,.749,.854,'cap')
    for s in (-1,1):
        x=AX+s*1.835
        box(curb,x-.185,x+.185,ay-1.35,ay+.018,.204,.749,'stone')
        box(curb,x-.218,x+.218,ay-1.28,ay+.023,.749,.851,'cap')
    curb.finish(.012)
    water.finish()
    garden=m.part('L4_Planter_Edges')
    hedges=m.part('L4_Clipped_Hedges')
    def bed(x,y,w,d,h,mat):
        # C: low clipped hedges of differing colours, kept clear of the stone rim.
        # Uneven perimeter with a shoulder rather than an unbroken flat extrusion.
        ring=[]
        for a,b in zip([(-1,-1),(1,-1),(1,1),(-1,1)],[(1,-1),(1,1),(-1,1),(-1,-1)]):
            n=round((w if a[0]!=b[0] else d)/.28)
            for k in range(n):
                u,v=lerp(a,b,k/n)
                ring.append((u,v))
        def shape(amt,z,ruffle):
            points=[]
            for i,(u,v) in enumerate(ring):
                t=x*5+y*2.06+i*4.55
                dr=ruffle*math.sin(t)
                points.append((x+u*(w/2-amt+dr),y+v*(d/2-amt+dr),z+.58*ruffle*math.cos(t*2.735)))
            return points
        hedges.loft([shape(.062,.43,0),shape(.008,h-.11,.042),shape(.113,h,.047),
                     shape(.264,h+.022,0)],mat)
    # 8K drone #23/#26/#44 refinement: signature yellow-green L-shaped clipped boxwood hedges (buxus)
    # alternating with maroon loropetalum squares (rubra) flanking the pool, plus long angled-end green
    # strips and far-west triangular hedge island in front of the West Wing!
    for s in (-1,1):
        for y in (-26.1,-17.5,-8.9,-.3,8.3,16.9,25.5,34.1):
            x=AX+s*(8.51 if y<0 else 7.21)
            w=5.15 if y<0 else 3.25
            if s<0 and y==16.9:continue
            if y in (-26.1,-8.9):
                # Iconic L-shaped bright yellow-green clipped boxwood hedge (buxus) seen in #23/#26/#44.
                arm_w=2.45
                arm_d=2.45
                # Horizontal & vertical arms of the L facing outward from the central pool.
                for cx_l,cy_l,wl,dl in [(x,y+1.65,w,arm_d),(x+s*(w/2-arm_w/2),y-.85,arm_w,5.81-arm_d+.6)]:
                    garden.box((cx_l,cy_l,.319),(wl,dl,.245),'stone')
                    bed(cx_l,cy_l,wl-.44,dl-.44,.94,'buxus')
            else:
                garden.box((x,y,.319),(w,5.81,.245),'stone')
                for t in (-1,1):
                    for k in range(5):
                        garden.box((x+t*(w/2-.129),y+(k-2)*1.064,.472),(.369,1.059,.106),'limestone')
                        garden.box((x+(k-2)*(w+.114)/5,y+t*2.816,.472),((w+.114)/5-.006,.31,.106),'limestone')
                bed(x,y,w-.522,5.293,.957+.036*math.cos(y*4.1),
                    'rubra' if y==-17.5 else 'leaf')
    # Far-west plaza long green hedge strips + distinctive triangular green island (#26).
    for y_row,x_start,x_end in ((-7.77,32.5,82.0),(-20.33,24.5,80.0)):
        cx_s=(x_start+x_end)/2
        w_s=x_end-x_start
        garden.box((cx_s,y_row,.34),(w_s,5.60,.28),'stone')
        bed(cx_s,y_row,w_s-.45,5.15,.68,'buxus')
        bed(cx_s,y_row,w_s-1.8,3.60,.76,'leaf')
    # Triangular clipped hedge island west of the front green strip (#26 bottom-left).
    tri=[(18.8,-10.2),(28.6,-10.2),(24.8,-4.9)]
    garden.prism(tri,.20,.48,'stone')
    hedges.prism([(19.5,-9.8),(27.9,-9.8),(24.7,-5.4)],.48,.86,'leaf')
    garden.finish(.025)
    hedges.finish()


def bridge_context(m,d):
    """Survey context is shown only for isolated reviews. Full campus already has these bridges."""
    water=m.part('L4_Context_River')
    lake=next(w for w in d['waters'] if w['id']=='way_173710757')['outer']
    shore=[local(lake[i]) for i in [14,15,16,17,18,19,20,138,139,140,141,142,143]]
    water.prism(shore,-.12,.048,'mirror')
    # Clip the segmented stone edge at the actual south bridge, on both banks.
    bank=m.part('L4_Context_Banks')
    for chain in (shore[:7],shore[7:]):
        for a,b in zip(chain,chain[1:]):
            n=max(1,round(math.dist(a,b)/1.79))
            for k in range(n):
                u,v=lerp(a,b,(k+.005)/n),lerp(a,b,(k+.995)/n)
                if min(u[0],v[0])<106.98 and max(u[0],v[0])>99.4:continue
                bank.wall(u,v,-.10,.137,.656,'plinth')
                bank.wall(u,v,.137,.241,.774,'stone')
    bank.finish(.013)
    stream=next(w for w in d['streams'] if w['id']=='way_391525134')
    pts=[local(p) for p in stream['points'][1:]]
    for a,b in zip(pts,pts[1:]):water.wall(a,b,-.12,.046,stream['width'],'mirror')
    water.finish()
    roads=m.part('L4_Context_Roads')
    for road in d['roads']:
        if road['id'] not in ('way_166403407','way_290127046'):continue
        points=[local(p) for p in road['points']]
        if road['id']=='way_166403407':points=points[-7:-2]
        for a,b in zip(points,points[1:]):roads.wall(a,b,-.07,.165,road['width'],'road')
    roads.finish()
    for br in d['bridges']:
        if br['id'] not in ('bridge_290127045','bridge_412581722'):continue
        p=m.part('L4_Context_'+br['id'])
        a,b=local(br['p0']),local(br['p1'])
        L=math.dist(a,b)
        dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
        def pt(t,offset=0):return (a[0]+L*t*dx-dy*offset,a[1]+L*t*dy+dx*offset)
        def height(t):return .165+br['archH']*math.sin(math.pi*t)**2
        width=br['width']/2
        for i in range(24):
            lo,hi=i/24,(i+1)/24
            t0,t1=height(lo),height(hi)
            for u,v,z,k in [(-width,width,0,'paving'),(-width,-width+.81,.061,'stone'),(width-.81,width,.061,'stone')]:
                top=[t0+z,t1+z,t1+z,t0+z]
                p.prism([pt(lo,u),pt(hi,u),pt(hi,v),pt(lo,v)],[h-.37 for h in top],top,k)
        if br['id']=='bridge_290127045':
            # Profile through the road / bridge transition is a reversible estimate.
            for s in (-1,1):
                off=s*(width-.39)
                for j in range(12):
                    t0=.116+j*.064
                    t1=t0+.063
                    p.rod((*pt(t0,off),height(t0)+.094),(*pt(t1,off),height(t1)+.094),.723,'cap',depth=.069)
        for s in (-1,1):
            off=s*(width-.20)
            n=max(4,round(.8*L/2.49))
            for i in range(n+1):
                t=.10+.8*i/n
                x,y=pt(t,off);z=height(t)
                post(p,x,y,z,z+1.23,.36,'stone')
                post(p,x,y,z+.055,z+.273,.457,'plinth')
                post(p,x,y,z+1.12,z+1.23,.405,'panel')
                post(p,x,y,z+1.23,z+1.315,.481,'plinth')
                post(p,x,y,z+1.305,z+1.386,.388,'stone')
                if br['id']=='bridge_290127045' and i%3==0:
                    post(p,x,y,z+1.386,z+1.82,.34,'ivory')
                    post(p,x,y,z+1.82,z+2.24,.30,'light')
                    post(p,x,y,z+2.24,z+2.34,.38,'stone')
                if i==n:continue
                t2=t+.8/n
                for h,dz in ((.41,.54),(.96,.142)):
                    p.rod((x,y,z+h),(*pt(t2,off),height(t2)+h),.195,'stone',depth=dz)
        p.finish(.012)


def build(palette,d):
    b=next(b for b in d['buildings'] if b['id']==KEY)
    m=Model('V4_Zheng_Nian_Jin_Library',ORIGIN,YAW,palette)
    loop,hole=foundation(m,b)
    west(m,loop,hole)
    steps(m)
    main_hall(m,loop)
    curtain(m)
    east(m,loop)
    plaza(m)
    tablet(m)
    bridge_context(m,d)
    for ob in m.col.objects:
        ob['survey_status']=('OSM rel_6139932 outer + hole' if ob.name=='L4_OSM_Footprint' else
            'Campus axes and estimated bridge profile' if ob.name.startswith('L4_Context') else
            'Simplified unseen returns' if 'Rear' in ob.name else 'Photo-based estimate, not field measured')
    return m.col
