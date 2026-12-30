"""South gate. Metres in the arch plane (+X east along the facade, -Y towards Jimei).
Only the outer diameter is a published section dimension. Other profiles are photo estimates.
"""
import math
from hero_geometry_v4 import Model,V,lerp,offset_loop,unit_normal

ORIGIN=(248.1,-510.9,0)
YAW=math.atan2(-27.3,42.7)
# intrados, extrados, front face, back face, stone courses
RIBS=((17.62,20.,-2.50,-1.27,64),(16.64,19.08,-.98,.35,60),(15.65,18.07,.67,1.96,56))
DECK=.41
SIGN_Y=5.68
TABLET_W=6.50


def arch(model):
    for n,(ri,ro,ya,yb,count) in enumerate(RIBS):
        skin = model.part('SG4_Arch_%d_Ashlar'%(n+1))
        core = model.part('SG4_Arch_%d_Recesses'%(n+1))
        mid=(ri+ro)/2
        def sweep(part,profile,start,end,steps,material,edge=0):
            rows=[]
            for j in range(steps+1):
                t=start+(end-start)*j/steps
                row=[]
                for r,y in profile:
                    height=r*math.sin(t)
                    if (edge==-1 and j==0) or (edge==1 and j==steps):
                        height=.645+.369*(r-ri)/(ro-ri)-.132*(y-ya)/(yb-ya)
                    row.append((math.copysign(math.sqrt(max(0,r*r-height*height)),math.cos(t)),y,height))
                rows.append(row)
            part.loft(rows,material)
        # Panel-to-panel channels go down to a continuous recessed carrier. No lines drawn over faces.
        sweep(core,[(ri+.050,ya+.046),(ro-.050,ya+.046),(ro-.050,yb-.046),(ri+.050,yb-.046)],
              .017,math.pi-.017,3*count,'joint')
        d=.013
        start=math.asin(.78/mid)
        gap=.031/mid
        step=(math.pi-2*start)/count
        for i in range(count):
            t0,t1=start+i*step+gap*.5,start+(i+1)*step-gap*.5
            for j,(r,s) in enumerate(((ri,mid-.012),(mid+.012,ro))):
                # Chamfered edges at each course and two individually set radial rows.
                profile=[(r+d,ya),(s-d,ya),(s,ya+d),(s,yb-d),(s-d,yb),(r+d,yb),(r,yb-d),(r,ya+d)]
                sweep(skin,profile,t0,t1,3,'ashlar%d'%((i*7+j*19+n)%3),-1 if i==0 else 1 if i==count-1 else 0)
        skin.finish()
        core.finish()
    ties=model.part('SG4_Arch_Reveal_Ties')
    for idx,((ri,ro,ya,yb,_),(_,_,ny,_,_)) in enumerate(zip(RIBS,RIBS[1:])):
        for i in range(1,22):
            a=i*math.pi/22
            r=ri+.14
            ties.rod((r*math.cos(a),yb-.04,r*math.sin(a)),
                     (r*math.cos(a),ny+.04,r*math.sin(a)),.24,'stone')
            # Upper radial reveal cross-blocks visible in 8K -88 deg ortho #01 between the arch ribs.
            if 3<=i<=18:
                ru=ro-.58
                ties.rod((ru*math.cos(a),yb-.02,ru*math.sin(a)),
                         (ru*math.cos(a),ny+.02,ru*math.sin(a)),.30,'ashlar1',depth=.26)
        # Light curved inner reveal soffit liner in the slot between middle & inner arches (#01).
        if idx==1:
            rows=[]
            steps=48
            ym=(yb+ny)/2
            hw=(ny-yb)/2-.06
            for j in range(steps+1):
                t=.14+(math.pi-.28)*j/steps
                rows.append([((ri+.18)*math.cos(t),ym-hw,(ri+.18)*math.sin(t)),
                             ((ri+.32)*math.cos(t),ym-hw,(ri+.32)*math.sin(t)),
                             ((ri+.32)*math.cos(t),ym+hw,(ri+.32)*math.sin(t)),
                             ((ri+.18)*math.cos(t),ym+hw,(ri+.18)*math.sin(t))])
            ties.loft(rows,'limestone')
    ties.finish(.009)
    # Independent skewed waterline shoes. Ends follow each vault instead of one rectangular raft.
    for s in (-1,1):
        feet=model.part('SG4_Water_Shoes_'+str(s))
        for i,(ri,ro,ya,yb,_) in enumerate(RIBS):
            xy=[(s*(ri-.17),ya-.13),(s*(ro+.21),ya-.13),(s*(ro+.10),yb+.12),(s*(ri-.26),yb+.12)]
            feet.prism(xy,.01,.325,'plinth')
            feet.prism(offset_loop(xy,-s*.022),.325,.367,'plinth')
            feet.prism(offset_loop(xy,-s*.054),.367,.405,'stone')
            feet.prism([(s*(ri-.044),ya-.046),(s*(ro+.032),ya-.046),(s*(ro+.032),yb+.046),(s*(ri-.044),yb+.046)],
                       .405,[.644,1.015,.884,.512],'ashlar1')
        feet.finish(.012)


def site(model,osm):
    ground=model.part('SG4_Approach')
    # The approaches below the booths end inside the splayed perimeter walls.
    west,east=osm['guard_west_local'],osm['guard_east_local']
    ground.prism([(-36,-46),(35,-46),east[-2],east[1],(35,32),(-35,32),west[1],west[-2]],-.08,.191,'road')
    ground.prism(osm['walkway_local'],.18,DECK,'paving')
    ground.finish(.012)
    lamps=model.part('SG4_Bridge_Lanterns')
    for name in ('west','east'):
        pool=osm[name+'_basin_local']
        curb=model.part('SG4_'+name+'_Cut_Coping')
        curb.prism(pool,-.13,.199,'basin')
        # Mitred coping spans even the two concave shoulders of the keyhole walkway.
        lo,hi=offset_loop(pool,-.24),offset_loop(pool,.24)
        lo2,hi2=offset_loop(pool,-.284),offset_loop(pool,.284)
        for i,b in enumerate(pool):
            a=pool[i-1]
            length=math.dist(a,b)
            curb.prism([lo[i-1],lo[i],hi[i],hi[i-1]],.19,.405,'plinth')
            num=round(length/1.38)
            for j in range(num):
                l=(j+.004)/num
                r=(j+.996)/num
                curb.prism([lerp(lo2[i-1],lo2[i],t) for t in (l,r)]+
                           [lerp(hi2[i-1],hi2[i],t) for t in (r,l)],.405,.493,'stone')
            # Keep lamps entirely on the paved side of the common boundary.
            if (name=='west' and i>=7) or (name=='east' and i in [0,10,11,12,13,14]):
                normal=V(unit_normal(a,b))
                for k in range(max(1,round(length/4.7))):
                    p=V(lerp(a,b,(k+.5)/max(1,round(length/4.7))))-normal*.69
                    rot=math.atan2(b[1]-a[1],b[0]-a[0])
                    lamps.box((*p,.489),(.47,.36,.158),'stone',rot)
                    lamps.box((*p,.59),(.45,.375,.068),'reveal',rot)
                    for ex in (-.19,0,.19):
                        pt=p+V((math.cos(rot),math.sin(rot)))*ex
                        lamps.box((*pt,.595),(.059,.388,.075),'stone',rot)
                    lamps.box((*p,.652),(.53,.419,.075),'stone',rot)
        curb.finish(.009)
        # The web runtime replaces only this flat surface with its planar reflector.
        water=model.part('SG4_'+name+'_Water')
        water.prism(pool,.202,.22,'water')
        water.finish()
    lamps.finish()
    # Flush paving joints on the 10.4 m bridge.
    tiles=model.part('SG4_Bridge_Deck')
    for i in range(16):
        for j in range(9):
            tiles.box((-3.73+j*1.065,-28.59+i*1.026,DECK+.006),(1.057,1.018,.012),'paving')
    tiles.finish()
    # 8K -88 deg ortho #01/#06/#49: 6 signature square planter boxes along NW/NE north plaza shoulders
    # (3 per side) plus continuous narrow red flower border hugging the outer south circular pool rim.
    planters=model.part('SG4_Plaza_Planters')
    wb,eb=osm['west_basin_local'],osm['east_basin_local']
    for a,b,sign in ((wb[0],wb[-1],1),(eb[8],eb[9],-1)):
        ang=math.atan2(b[1]-a[1],b[0]-a[0])
        n=V(unit_normal(a,b))*sign
        for t in (.17,.50,.83):
            c=V(lerp(a,b,t))+n*1.36
            planters.box((*c,DECK+.14),(2.22,2.22,.28),'red',ang)
            planters.box((*c,DECK+.34),(1.98,1.98,.30),'stone',ang)
            planters.box((*c,DECK+.62),(1.70,1.70,.36),'basin',ang)
    # Narrow red flower border strictly along the outer curved SOUTH semicircular coping of both basins (#01/#49).
    for pool,idxs in ((wb,(3,4,5,6)),(eb,(1,2,3,4,5))):
        lo_out=offset_loop(pool,-.32)
        hi_out=offset_loop(pool,-.68)
        for i in idxs:
            planters.prism([lo_out[i-1],lo_out[i],hi_out[i],hi_out[i-1]],.19,.34,'plinth')
            planters.prism([lo_out[i-1],lo_out[i],hi_out[i],hi_out[i-1]],.34,.45,'red')
    planters.finish(.008)


def signage(model):
    y=SIGN_Y
    wall=model.part('SG4_Monument_Plinth')
    for w,d,a,b,mat in [(10.20,1.32,DECK,.52,'stone'),(9.86,1.12,.52,.64,'plinth'),
                        (9.56,.86,.64,2.40,'ashlar1'),(9.67,.94,2.40,2.46,'stone')]:
        wall.box((0,y,(a+b)/2),(w,d,b-a),mat)
    for s in (-1,1):
        wall.box((s*4.60,y,1.54),(.37,1.,1.90),'ashlar0')
        wall.box((s*3.85,y-.435,1.50),(1.02,.039,1.67),'ashlar0')
    wall.finish(.015)
    slab=model.part('SG4_Inset_Lettering_Bed')
    slab.box((0,y-.48,1.759),(TABLET_W+.107,.15,1.707),'reveal')
    slab.box((0,y-.561,1.759),(TABLET_W,.116,1.642),'tablet')
    model.letters('SG4_Bronze_Front',(-0.018,y-.651,1.759),1.055,1.065,.074,'gold')
    slab.finish(.013)
    spots=model.part('SG4_Monument_Grazers')
    for i in range(6):
        x=-2.63+i*1.052
        spots.box((x,y-.63,.615),(.25,.20,.13),'metal')
        spots.rod((x,y-.726,.644),(x,y-.69,.728),.135,'light',12)
    # Low red flower strip along monument plinth base (#01/#49) + concertina ground guide tracks.
    spots.box((0,y+.88,DECK+.15),(8.80,.52,.30),'red')
    spots.box((0,y-.92,DECK+.09),(8.60,.36,.18),'red')
    for s in (-1,1):
        for dy in (-.167,.167):
            spots.box((s*7.45,y+dy,DECK+.014),(5.40,.055,.028),'steel')
    spots.finish()
    for s in (-1,1):
        rails=model.part('SG4_Concertina_'+str(s))
        links=model.part('SG4_Cross_Links_'+str(s))
        start=4.807
        # Outside of motor cabinet stays clear of the mitred coping at the narrowest wheel track.
        steps=14
        pitch=((9.82 if s<0 else 9.79)-start)/steps
        for k in range(steps+1):
            x=s*(start+k*pitch)
            for dy in (-.167,.167):
                t=y+dy
                rails.box((x,t,1.306),(.049,.049,1.54),'steel')
                rails.box((x,t,2.06),(.077,.077,.11),'metal')
                if k<steps:
                    for q in (0,1):
                        for j in range(2):
                            h0=.603+j*.656
                            h1=h0+.677
                            links.rod((x,t+.037*(2*q-1),h0 if q else h1),
                                      (x+s*pitch,t+.037*(2*q-1),h1 if q else h0),.028,'steel')
                        links.rod((x,t-.06,.931+q*.656),(x,t+.06,.931+q*.656),.069,'metal',8)
                if k%2==0:
                    rails.rod((x,t-.04,.504),(x,t+.04,.504),.175,'rubber',12)
            rails.box((x,y,1.997),(.05,.38,.058),'steel')
            rails.box((x,y,2.115),(.087,.423,.055),'steel')
            rails.box((x,y,.615),(.07,.38,.087),'metal')
        x=s*(start+steps*pitch+.185)
        rails.box((x,y,1.297),(.37,.546,1.74),'metal')
        rails.box((x,y-.28,1.85),(.29,.045,.43),'reveal')
        rails.box((x,y,2.187),(.397,.56,.072),'steel')
        rails.finish()
        links.finish()


def wing(model,s,osm):
    side='west' if s<0 else 'east'
    outline=osm['guard_'+side+'_local']
    outer,outer_back,_,lane_back,lane_front,_,outer_front,tip=outline
    lo=abs(lane_front[0])
    hi=abs(outer_front[0])
    mid=(lo+hi)/2
    front=lane_front[1]-.44
    back=lane_back[1]+.44
    eave=4.80
    ridge=7.25  # 8K drone #01/#61/#62 refined four-slope diagrid skylight hip roof
    a=lo+1.05   # inner eave beam aligns with pool curb; hip ribs cantilever out to water columns
    b=hi+.39
    mid=(a+b)/2
    # 8K ortho #01 confirms short ridge runs NORTH-SOUTH (along Y), offset 62% toward outer splayed wall!
    ridge_x=a+.62*(b-a)
    ridge_half_y=1.10
    cy=(front+back)/2
    roof=model.part('SG4_'+side+'_Double_Hip')
    rafters=model.part('SG4_'+side+'_Eaves')

    # Four eave corners and two N-S ridge apex points.
    c_in_f=(s*a,front,eave)
    c_out_f=(s*b,front,eave)
    c_out_b=(s*b,back,eave)
    c_in_b=(s*a,back,eave)
    r_f=(s*ridge_x,cy-ridge_half_y,ridge)
    r_b=(s*ridge_x,cy+ridge_half_y,ridge)

    def diagrid_slope(part,p0,p1,q1,q0,n_base,n_rows,pane_mat,bar_mat):
        # Recessed translucent skylight / soffit pane underneath the 3D diamond lattice.
        off=V((0,0,-.14))
        th=V((0,0,-.07))
        quad=[tuple(V(pt)+off) for pt in (p0,p1,q1,q0)]
        roof.loft([[tuple(V(pt)+th) for pt in quad],quad],pane_mat)
        # 3D diagonal diamond-grid (diagrid) mullions in UV parametric space (u+v=const and u-v=const).
        def uv(u,v):
            bot=lerp(p0,p1,u)
            top=lerp(q0,q1,u)
            return lerp(bot,top,v)
        # Intersect lines u + v*r = c and u - v*r = c with [0,1]x[0,1].
        ratio=n_rows/n_base
        for sign in (1,-1):
            for k in range(-n_rows-1,n_base+n_rows+2):
                c_val=k/n_base
                pts=[]
                # Check intersections with v=0, v=1, u=0, u=1
                for v_fix in (0.0,1.0):
                    u_hit=c_val-sign*v_fix*ratio
                    if -1e-6<=u_hit<=1+1e-6:
                        pts.append((max(0.0,min(1.0,u_hit)),v_fix))
                for u_fix in (0.0,1.0):
                    v_hit=sign*(c_val-u_fix)/ratio
                    if -1e-6<=v_hit<=1+1e-6:
                        pts.append((u_fix,max(0.0,min(1.0,v_hit))))
                # Deduplicate endpoints.
                uniq=[]
                for pt in pts:
                    if not any(math.hypot(pt[0]-q[0],pt[1]-q[1])<1e-4 for q in uniq):
                        uniq.append(pt)
                if len(uniq)>=2:
                    a3,b3=uv(*uniq[0]),uv(*uniq[1])
                    if math.dist(a3,b3)>.28:
                        part.rod(a3,b3,.145,bar_mat,depth=.17)

    # South (front) & North (back) slopes: cyan glazing skylight + white diamond lattice (#01/#61/#62).
    # Use a tiny non-zero top edge hidden inside the stone ridge beam so every lofted quad is non-degenerate.
    r_f_in=(s*(ridge_x-.14),cy-ridge_half_y,ridge)
    r_f_out=(s*(ridge_x+.14),cy-ridge_half_y,ridge)
    r_b_in=(s*(ridge_x-.14),cy+ridge_half_y,ridge)
    r_b_out=(s*(ridge_x+.14),cy+ridge_half_y,ridge)
    diagrid_slope(rafters,c_in_f,c_out_f,r_f_out,r_f_in,6,3,'glazing','limestone')
    diagrid_slope(rafters,c_out_b,c_in_b,r_b_in,r_b_out,6,3,'glazing','limestone')
    # Inner (water-side) wide slope & Outer (booth-side) narrow slope: pale clerestory/soffit + bold white diagrid.
    diagrid_slope(rafters,c_in_b,c_in_f,r_f_in,r_b_in,6,4,'clerestory','limestone')
    diagrid_slope(rafters,c_out_f,c_out_b,r_b_out,r_f_out,5,3,'clerestory','limestone')

    # Four bold structural stone hip beams + short N-S ridge beam.
    # Extend the two inner water-side hip beams past the inner eave onto the two water columns (#01)!
    def extend_ray(apex,corner,extra):
        d=V(corner)-V(apex)
        return tuple(V(corner)+d.normalized()*extra)
    tip_in_f=extend_ray(r_f,c_in_f,1.65)
    tip_in_b=extend_ray(r_b,c_in_b,1.65)
    for p,q in ((r_f,tip_in_f),(r_b,tip_in_b),(r_f,c_out_f),(r_b,c_out_b),(r_f,r_b)):
        roof.rod(p,q,.52,'stone',depth=.42)
        rafters.rod((p[0],p[1],p[2]+.21),(q[0],q[1],q[2]+.21),.44,'limestone',depth=.08)
    # Perimeter stone eave beams framing the four-sided roof base.
    eave_ring=(c_in_f,c_out_f,c_out_b,c_in_b)
    for k in range(4):
        p,q=eave_ring[k-1],eave_ring[k]
        roof.rod((p[0],p[1],eave-.04),(q[0],q[1],eave-.04),.42,'stone',depth=.34)
        rafters.rod((p[0],p[1],eave-.26),(q[0],q[1],eave-.26),.15,'metal',depth=.09)
    for y in (front,back):
        roof.box((s*mid,y,4.638),(b-a-.08,.161,.248),'reveal')
        for j in range(16):
            x=a+(j+.5)*(b-a)/16
            rafters.box((s*x,y,4.638),(.069,.179,.241),'steel')
    for ty in (front,back):
        roof.box((s*mid,ty,4.253),(b-a,.34,.595),'stone')
        roof.box((s*mid,ty,3.977),(b-a+.02,.413,.061),'metal')
        for i in range(16):
            x=a+(i+.5)*(b-a)/16
            roof.box((s*x,ty,4.276),((b-a)/16-.027,.416,.492),'ashlar1')
    for x in (a,b):
        roof.box((s*x,(back+front)/2,4.249),(.26,back-front+.34,.605),'stone')
        roof.box((s*x,(back+front)/2,4.64),(.164,back-front+.38,.24),'reveal')
        for i in range(10):
            ty=front+(back-front)*(i+.5)/10
            roof.box((s*x,ty,4.278),(.287,(back-front)/10-.018,.484),'ashlar1')
            rafters.box((s*x,ty,4.637),(.203,.074,.252),'steel')
    roof.finish(.009)
    rafters.finish()
    # Clear drive aisle between the rim piers and a recessed, actually hollow guard booth.
    # Plus two prominent round stone columns standing in the water directly under the projecting hip tips (#01).
    c=model.part('SG4_'+side+'_Portico')
    pier=(27.76 if s<0 else 29.17)
    booth=hi-6.34
    for tip_pt in (tip_in_f,tip_in_b):
        tx,ty,tz=tip_pt
        for z0,z1,width,mat in [(.05,.45,.96,'stone'),(.45,.68,.84,'plinth'),(.68,tz-.15,.68,'stone'),
                                (tz-.25,tz-.05,.82,'limestone')]:
            c.rod((tx,ty,z0),(tx,ty,z1),width,mat,20)
    for x in (pier,booth-.51,hi-1.05):
        for y in (front+1.64,back-1.64):
            for z0,z1,width,mat in [(.191,.39,.65,'plinth'),(.39,.55,.56,'stone'),(.55,3.922,.436,'stone'),
                                    (3.922,4.057,.55,'metal'),(4.057,4.222,.69,'stone')]:
                c.rod((s*x,y,z0),(s*x,y,z1),width,mat,20)
        c.box((s*x,(front+back)/2,4.079),(.34,back-front-.55,.217),'stone')
    c.finish(.01)
    shell=model.part('SG4_'+side+'_Guard_Station')
    windows=model.part('SG4_'+side+'_Doors_Windows')
    near,far=front+2.63,back-2.38
    # Trim the outside edge to the two OSM returns, including the skew on the east booth.
    def outer_x(y):
        return lerp(outer_front,outer_back,(y-outer_front[1])/(outer_back[1]-outer_front[1]))[0]
    shell.wall(outer_front,outer_back,-.011,4.222,.282,'stone')
    for j in range(3):
        y0=near-1.07+j*.285
        y1=far+1.07-j*.285
        x=s*(booth-.825+j*.21)
        shell.prism([(x,y0),(outer_x(y0),y0),(outer_x(y1),y1),(x,y1)],.19+j*.087,.286+j*.087,'paving')
    shell.prism([(s*booth,near),(outer_x(near),near),(outer_x(far),far),(s*booth,far)],3.272,4.182,'stone')
    # Each bay has a sill, a transom and a recessed glass leaf. One operable door on lane side.
    for p,q,num in [((s*booth,near),(outer_x(near),near),5),((s*booth,far),(outer_x(far),far),1),((s*booth,near),(s*booth,far),5)]:
        for j in range(num):
            start,end=lerp(p,q,j/num),lerp(p,q,(j+1)/num)
            door=(p[0]==q[0] and j==1)
            if not door:
                shell.wall(start,end,.447,1.125,.192,'ashlar1')
                shell.wall(start,end,1.125,1.199,.266,'plinth')
            bottom=.464 if door else 1.176
            inward=(V((0,1)) if p[1]==near and q[1]==near else V((0,-1)) if p[1]==far and q[1]==far else V((s,0)))
            windows.wall(tuple(V(start)+inward*.102),tuple(V(end)+inward*.102),bottom,3.293,.036,'glazing')
            for level in (bottom,2.807,3.267):
                windows.wall(start,end,level-.043,level+.043,.217,'metal')
            for pt in (start,end) if j==num-1 else (start,):
                windows.rod((*pt,bottom),(*pt,3.324),.116,'metal')
                windows.rod((*(V(pt)+inward*.09),bottom),(*(V(pt)+inward*.09),3.324),.116,'steel')
    shell.finish(.008)
    windows.finish()
    # Flared plan taken from the asymmetrical OSM wings. Tapered stone fins and side coping.
    fan=model.part('SG4_'+side+'_Splayed_Walls')
    # Amap overhead shows landscape between two stone walls. Do not fill the wedge.
    for p,q in ((outer_front,tip),(outer_back,outer)):
        side=V(unit_normal(p,q))*(s*(.34 if p==outer_front else -.34))
        poly=[p,q,tuple(V(q)+side),tuple(V(p)+side)]
        heights=[4.88,.62,.62,4.88]
        fan.prism(poly,-.015,heights,'stone')
        fan.prism(poly,heights,[h+.085 for h in heights],'zinc')
        n=round(math.dist(p,q)/1.19)
        for k in range(n):
            l,r=(k+.008)/n,(k+.992)/n
            edge=[lerp(p,q,t) for t in (l,r)]
            off=V(unit_normal(p,q))*(s*(-.067 if p==outer_front else .067))
            z=[4.836-4.26*t for t in (l,r)]
            fan.prism(edge+[tuple(V(pt)+off) for pt in edge[::-1]],.025,z+z[::-1],'ashlar%d'%(k%3))
    fan.finish(.009)


def build(palette,osm):
    m=Model('V4_South_Gate',ORIGIN,YAW,palette)
    site(m,osm)
    arch(m)
    signage(m)
    for s in (-1,1): wing(m,s,osm)
    return m.col
