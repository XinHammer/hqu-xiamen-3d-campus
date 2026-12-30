"""A tower and B podium. Survey footprint, modelled articulation and storeys are distinct inputs."""
import json
import math
from pathlib import Path
from hero_geometry_v4 import Model,lerp,offset_loop

ORIGIN=(200.8,-289.2,0)
YAW=math.radians(12.585)
ROOF_W,ROOF_D,ROOF_Z=33.4,34.6,97.6
SILL,CORNICE=8.2,89.1
FLOORS=24
STEP=(CORNICE-SILL)/FLOORS


def shaft(model,base):
    pod=model.part('A4_OSM_Foundation',0)
    pod.prism(base,.05,.91,'paving')
    pod.finish(.035)
    lobby=model.part('A4_Lobby')
    # A shows an open recess and the horizontal lobby wall. The entrance canopy,
    # steps and door positions cannot be resolved in the available photographs.
    for x in (-13.18,-8.93,-4.75,4.75,8.93,13.18):
        for y in (-13.65,13.65):
            lobby.box((x,y,4.511),(.946,.945,7.24),'limestone')
    for i in range(4):
        a=i*math.pi/2
        def at(x,y,z):
            return x*math.cos(a)-y*math.sin(a), y*math.cos(a)+x*math.sin(a),z
        lobby.box(at(0,-12.7,4.45),(25.45,.047,7.08),'glazing',a)
        if i: continue  # No entrance or pane schedule for the other elevations.
        for j in range(-8,9):
            lobby.box(at(j*1.59,-12.79,4.45),(.083,.208,7.12),'metal',a)
        for z in (1.05,3.82,5.43,7.44):
            lobby.box(at(0,-12.775,z),(25.45,.13,.119),'steel',a)
    lobby.finish(.012)
    slab=model.part('A4_Floor_Plates')
    # Recessed shading plane behind the public elevation. No inferred internal room plan.
    slab.box((0,-7.2,(SILL+CORNICE)/2),(17.15,.07,CORNICE-SILL),'core')
    for i in range(FLOORS+1):
        z=SILL+i*STEP
        slab.box((0,0,z-.202),(26.68,27.74,.398),'soffit')
    slab.finish(.018)
    # Independent paired jambs with an inset full-height glazed slot, returning into solid corners.
    wings=model.part('A4_Pier_Cladding')
    glazing=model.part('A4_IGU')
    fins=model.part('A4_Mullions_And_Fins')
    for i in range(4):
        a=i*math.pi/2
        xlim,ylim=(14.28,14.85) if i%2==0 else (14.85,14.28)
        half=(8.46 if i%2==0 else 8.95)
        glassline=ylim-1.03
        mid=(SILL+CORNICE)/2
        h=CORNICE-SILL
        def place(part,x,y,z,w,d,t,mat):
            part.box((x*math.cos(a)+y*math.sin(a),x*math.sin(a)-y*math.cos(a),z),(w,d,t),mat,a)
        if i in (1,3):
            # Side elevations: limestone corner piers, recessed glazing and inter-storey spandrel bands.
            for s in (-1,1):
                place(wings,s*(xlim+half)/2,ylim-1.06,mid,xlim-half,1.66,h,'limestone')
            place(glazing,0,glassline,mid,half*2,.055,h,'glazing')
            for j in range(FLOORS):
                place(fins,0,glassline+.056,SILL+j*STEP+.139,half*2,.142,.28,'spandrel')
            continue
        # Both SSE (i==0) and NNW (i==2) elevations verified by 8K drone #05 and #44:
        # paired limestone corner jambs with glazed reveal slot, 12-bay mullion & fin curtain wall.
        for s in (-1,1):
            left=half+.12
            cut=xlim-2.95
            for x0,x1,depth,offset in [(left,cut,2.35,0),(cut+.69,xlim-.152,1.995,.337)]:
                place(wings,s*(x0+x1)/2,ylim-depth*.5-offset-.048,mid,x1-x0,depth-.13,h,'limestone')
                for j in range(FLOORS):
                    place(wings,s*(x0+x1)/2,ylim-offset-.065,SILL+STEP*(j+.5),x1-x0,.13,STEP-.019,'limestone')
                place(wings,s*x0,ylim-offset,mid,.119,.19,h,'stone')
            place(glazing,s*(cut+.345),ylim-.746,mid,.76,.076,h,'neck')
            place(fins,s*(cut+.345),ylim-.602,mid,.053,.212,h,'metal')
        bays=12
        for j in range(FLOORS):
            z=SILL+STEP*j
            place(glazing,0,glassline,z+STEP*.50,half*2+.255,.055,STEP-.034,'glazing')
            place(fins,0,glassline+.056,z+.139,half*2+.27,.142,.28,'spandrel')
            for dh in (.32,STEP-.56):
                place(fins,0,glassline+.118,z+dh,half*2+.21,.173,.062,'steel')
        for j in range(bays+1):
            x=half*(2*j/bays-1)
            place(fins,x,glassline+.094,mid,.094,.22,h,'metal')
            place(fins,x,glassline+.352,mid,.101,.36 if j%2 else .554,h,'silver')
        for z in (SILL-.226,CORNICE-.12):
            place(fins,0,ylim-.872,z,2*xlim-.34,1.525,.429,'limestone')
    wings.finish(.012)
    fins.finish()
    glazing.finish()


def cap(model):
    crown=model.part('A4_Recessed_Crown')
    crown.box((0,0,89.334),(26.35,27.33,.443),'limestone')
    crown.box((0,0,92.88),(19.7,20.5,6.74),'core')
    for i in range(4):
        a=i*math.pi/2
        def plate(x,y,z,w,d,h,k):
            crown.box((x*math.cos(a)+y*math.sin(a),x*math.sin(a)-y*math.cos(a),z),(w,d,h),k,a)
        plate(0,10.51,92.983,21.12,.119,6.866,'neck')
        if i in (0,2):
            for x in (-10.97,10.97):
                plate(x,11.726,92.75,.548,.685,7.46,'limestone')
                plate(x,11.726,95.782,.768,.842,.261,'silver')
        if i in (1,3): continue
        for j in range(-6,7):
            plate(j*1.735,10.64,93.0,.119,.277,6.93,'metal')
        for z in (90.27,93.02,95.45):
            plate(0,10.67,z,21.24,.126,.117,'steel')
    crown.finish(.016)
    # 8K -90 deg ortho drone #12 (H=178m) & #13 (H=206m) mortarboard roof refinement:
    # 4-sided sloped white standing-seam metal apron, 4 diagonal corner hip ribs, perimeter coping
    # with 4 midpoint twin brackets, ring of 9x4=36 square skylight/ventilation coffers, and a
    # deep central dark equipment well spanned by an X-diagonal + orthogonal 井-grid steel frame.
    roof=model.part('A4_Mortarboard')
    roof.box((0,0,95.62),(27.3,28.5,.58),'soffit')
    def ring(w,d,z): return [(p*w/2,q*d/2,z) for p,q in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    # Hollow flared outer skirt surrounding the recessed central equipment well (w_well x d_well).
    w_out,d_out=ROOF_W-1.50,ROOF_D-1.50
    w_mid,d_mid=18.4,19.1
    w_well,d_well=14.0,14.6
    # Outer flared mortarboard underside collar (4 trapezoidal wings around the open well).
    r_bot=ring(26.84,28.04,95.92)
    r_top=ring(ROOF_W-.34,ROOF_D-.34,96.84)
    r_wb=ring(w_well+.4,d_well+.4,95.92)
    r_wt=ring(w_well+.4,d_well+.4,96.84)
    for k in range(4):
        k2=(k+1)%4
        roof.loft([[r_bot[k],r_bot[k2],r_wb[k2],r_wb[k]],
                   [r_top[k],r_top[k2],r_wt[k2],r_wt[k]]],'soffit')
    # Outer fascia rim & segmented perimeter stone coping parapet.
    for s in (-1,1):
        roof.box((s*(ROOF_W/2-.42),0,97.04),(.84,ROOF_D,.42),'limestone')
        roof.box((0,s*(ROOF_D/2-.42),97.04),(ROOF_W-1.68,.84,.42),'limestone')
        for z,h,d,mat in [(97.38,.28,.78,'stone'),(97.59,.14,.84,'limestone')]:
            roof.box((s*(ROOF_W/2-.42),0,z),(d,ROOF_D-.08,h),mat)
            roof.box((0,s*(ROOF_D/2-.42),z),(ROOF_W-1.64,d,h),mat)
        # Midpoint twin protruding roof coping brackets on all 4 sides (visible in #12).
        for off in (-.24,.24):
            roof.box((s*(ROOF_W/2+.16),off,97.50),(.52,.18,.26),'limestone')
            roof.box((off,s*(ROOF_D/2+.16),97.50),(.18,.52,.26),'limestone')
    # Four gently sloped white standing-seam metal roof aprons sloping up to the coffer ring.
    ap_o_lo=ring(w_out,d_out,97.12)
    ap_o_hi=ring(w_out,d_out,97.26)
    ap_i_lo=ring(w_mid,d_mid,97.56)
    ap_i_hi=ring(w_mid,d_mid,97.70)
    for k in range(4):
        k2=(k+1)%4
        roof.loft([[ap_o_lo[k],ap_o_lo[k2],ap_i_lo[k2],ap_i_lo[k]],
                   [ap_o_hi[k],ap_o_hi[k2],ap_i_hi[k2],ap_i_hi[k]]],'limestone')
    # Central recessed dark equipment well floor & inner parapet walls.
    roof.box((0,0,95.42),(w_well+.6,d_well+.6,.36),'road')
    for s in (-1,1):
        roof.box((s*(w_well/2+.18),0,96.56),(.36,d_well+.72,2.14),'plinth')
        roof.box((0,s*(d_well/2+.18),96.56),(w_well,.36,2.14),'plinth')
    # 4 chamfered inner corners of the equipment well (visible in #12).
    for sx in (-1,1):
        for sy in (-1,1):
            roof.box((sx*(w_well/2-.32),sy*(d_well/2-.32),96.52),(.95,.95,2.08),'plinth',math.pi/4)
    roof.finish(.018)

    # Detailed roof standing-seam ribs, 4 diagonal corner hip ribs, 36 square skylight coffers,
    # and the central X-diagonal + 井-grid white steel space-frame truss over the equipment well.
    truss=model.part('A4_Roof_Well_Truss')
    # Standing-seam ribs on all 4 sloped white metal aprons + 4 diagonal corner hip ribs.
    for k in range(4):
        k2=(k+1)%4
        # Diagonal hip ridge from outer corner to coffer ring corner and down to well corner.
        co_o=(ap_o_hi[k][0],ap_o_hi[k][1],97.32)
        co_m=(ap_i_hi[k][0],ap_i_hi[k][1],97.76)
        co_w=(math.copysign(w_well/2,ap_i_hi[k][0]),math.copysign(d_well/2,ap_i_hi[k][1]),97.68)
        truss.rod(co_o,co_m,.19,'silver',depth=.14)
        truss.rod(co_m,co_w,.20,'limestone',depth=.18)
        # Standing-seam ribs along the trapezoidal apron.
        for j in range(1,16):
            t=j/16
            p0=lerp(ap_o_hi[k],ap_o_hi[k2],t)
            p1=lerp(ap_i_hi[k],ap_i_hi[k2],t)
            truss.rod((p0[0],p0[1],p0[2]+.03),(p1[0],p1[1],p1[2]+.03),.055,'silver',depth=.05)
    # Coffer ring floor tray, outer/inner curbs, and 9 square dark recesses per side (36 total).
    for s in (-1,1):
        # Coffer recessed dark tray (underneath the 9 openings on each side).
        truss.box((0,s*(d_mid+d_well)/4,96.82),(w_mid-.4,(d_mid-d_well)/2-.1,.24),'core')
        truss.box((s*(w_mid+w_well)/4,0,96.82),((w_mid-w_well)/2-.1,d_well+.2,.24),'core')
        # Continuous outer & inner white ring curb beams framing the coffer band.
        truss.box((0,s*(d_mid/2-.16),97.36),(w_mid,.32,.78),'limestone')
        truss.box((s*(w_mid/2-.16),0,97.36),(.32,d_mid-.64,.78),'limestone')
        truss.box((0,s*(d_well/2+.16),97.34),(w_well+.64,.32,.74),'limestone')
        truss.box((s*(w_well/2+.16),0,97.34),(.32,d_well,.74),'limestone')
        # 10 transverse ribs creating 9 square dark skylight/vent coffers per side.
        for j in range(10):
            x=-w_well/2+j*(w_well/9)
            truss.box((x,s*(d_mid+d_well)/4,97.36),(.34,(d_mid-d_well)/2,.74),'limestone')
            if j<9:
                cx=x+w_well/18
                truss.box((cx,s*(d_mid+d_well)/4,97.02),(w_well/9-.42,(d_mid-d_well)/2-.56,.08),'neck')
            y=-d_well/2+j*(d_well/9)
            truss.box((s*(w_mid+w_well)/4,y,97.36),((w_mid-w_well)/2,.34,.74),'limestone')
            if j<9:
                cy=y+d_well/18
                truss.box((s*(w_mid+w_well)/4,cy,97.02),((w_mid-w_well)/2-.56,d_well/9-.42,.08),'neck')
    # Central equipment well floor features (raised central block, red fire-main piping, corner drums).
    truss.box((0,0,95.82),(4.8,5.0,.52),'stone')
    truss.box((-1.3,-1.2,96.16),(1.2,1.2,.24),'limestone')
    for s in (-1,1):
        truss.rod((-5.6,s*5.2,95.78),(5.6,s*5.2,95.78),.19,'red',8)
        truss.rod((s*5.6,-5.2,95.78),(s*5.6,5.2,95.78),.19,'red',8)
        truss.rod((-1.2,s*2.6,95.78),(-1.2,s*5.2,95.78),.16,'red',8)
        truss.rod((1.1,s*2.6,95.78),(1.1,s*5.2,95.78),.16,'red',8)
        truss.rod((-5.9,s*5.9,95.60),(-5.9,s*5.9,96.32),1.32,'zinc',16)
    # Iconic overhead white steel X-diagonal + 井-grid space-frame spanning the central well.
    tz=97.48
    truss.rod((-w_well/2+.15,-d_well/2+.15,tz),(w_well/2-.15,d_well/2-.15,tz),.34,'limestone',depth=.38)
    truss.rod((-w_well/2+.15,d_well/2-.15,tz),(w_well/2-.15,-d_well/2+.15,tz),.34,'limestone',depth=.38)
    gx,gy=3.15,3.28
    for s in (-1,1):
        truss.box((0,s*gy,tz),(w_well-.1,.24,.34),'limestone')
        truss.box((s*gx,0,tz),(.24,d_well-.1,.34),'limestone')
    # Octagonal/diamond gusset node plates at the 4 grid intersections and center crossing.
    for sx in (-1,1):
        for sy in (-1,1):
            truss.box((sx*gx,sy*gy,tz+.02),(1.08,1.08,.18),'limestone',math.pi/4)
    truss.box((0,0,tz+.03),(.92,.92,.20),'limestone',math.pi/4)
    truss.finish()
    # Multi-angle 8K BSV & official ZSC photo audit confirms bright China-red Liao Chengzhi
    # calligraphy "華僑大学" on a silver galvanized steel lattice truss standing directly atop
    # the main shaft front parapet cornice on BOTH SSE (south) and NNW (north) facades; E/W blank.
    frame=model.part('A4_Crown_Sign_Frame')
    mark=json.loads(Path(__file__).with_name('hqu_inscription_v4.json').read_text(encoding='utf8'))
    sign_size,sign_spacing,sign_depth=3.60,3.38,.36
    sign_cx,sign_cz=-.06,92.35
    truss_z0,truss_z1=89.18,95.08
    truss_h=truss_z1-truss_z0
    truss_zc=(truss_z0+truss_z1)/2
    truss_step=13.0/14
    for side,sign_name,yaw in ((-1,'A4_Title_SSE',model.yaw),(1,'A4_Title_NNW',model.yaw+math.pi)):
        fy=side*13.95
        for j in range(-7,8):
            x=j*truss_step
            frame.box((x,fy,truss_zc),(.095,.12,truss_h),'silver')
            if j<7:
                nx=(j+1)*truss_step
                for za,zb in ((90.05,92.55),(92.55,94.95)):
                    frame.rod((x,fy,za),(nx,fy,zb),.046,'silver')
                    frame.rod((x,fy,zb),(nx,fy,za),.046,'silver')
        for z in (90.05,91.68,93.32,94.95):
            frame.box((0,fy,z),(13.10,.115,.095),'silver')
        # Rear bracing struts anchoring the front-parapet sign rack back to the crown plinth.
        for j in (-6,-2,2,6):
            x=j*truss_step
            frame.rod((x,fy,90.15),(x,side*13.25,89.45),.075,'silver')
            frame.rod((x,fy,94.85),(x,side*13.10,95.80),.075,'silver')
        letters=model.part(sign_name,yaw)
        # In each sign's own rotated local frame, front outward normal is -Y and left-to-right is +X.
        ly=-14.18
        verts=[(sign_cx+j*sign_spacing+u*sign_size,ly+d*sign_depth,sign_cz+v*sign_size)
               for j,u,d,v in mark['points']]
        letters.solid(verts,mark['faces'],'red')
        letters.finish()
    frame.finish()


def _sample_polyline(pts,t):
    segs=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
    total=sum(segs)
    target=max(0.0,min(total,t*total))
    acc=0.0
    for a,b,l in zip(pts,pts[1:],segs):
        if acc+l>=target or l<1e-6:
            u=0.0 if l<1e-6 else (target-acc)/l
            return lerp(a,b,u),math.atan2(b[1]-a[1],b[0]-a[0])
        acc+=l
    return pts[-1],math.atan2(pts[-1][1]-pts[-2][1],pts[-1][0]-pts[-2][0])


def b_zone(model,xy):
    """Split way_530134088 along vertices 3–31. The two halves use identical slab edges at each level."""
    if len(xy)!=34: raise ValueError('Recheck OSM B footprint split before re-indexing')
    inner=offset_loop(xy,1.12)
    outer=offset_loop(xy,-.263)
    cornice=offset_loop(xy,-.576)
    # Construct each miter once for the whole footprint. A square-ended wall on
    # each individual segment leaves a wedge between its returns at vertices 3 and 31.
    bands={}
    def strip(part,a,b,offset,width,low,high,mat):
        key=(offset,width)
        if key not in bands:
            bands[key]=offset_loop(xy,offset-width/2),offset_loop(xy,offset+width/2)
        front,back=bands[key]
        part.prism([front[a],front[b],back[b],back[a]],low,high,mat)
    assert abs(xy[3][0]+13.95)<.02 and abs(xy[31][1]-67.18)<.02
    for stem,ids in (('B4_Crescent',list(range(3,32))),('B4_West_Gallery',[31,32,33,0,1,2,3])):
        plates=model.part(stem+'_Slabs',0)
        frame=model.part(stem+'_Colonnade',0)
        glass=model.part(stem+'_Setback',0)
        roof=model.part(stem+'_Roof',0)
        def slab(part,points,z,d,material):
            part.prism([points[k] for k in ids],z,z+d,material)
        for z,h in ((.085,.435),(4.354,.39),(8.535,.407),(12.71,.467)):
            slab(plates,outer,z,h,'limestone')
        slab(roof,cornice,13.18,.171,'paving')
        for a,b in zip(ids,ids[1:]):
            p,q=xy[a],xy[b]
            count=max(1,round(math.dist(p,q)/5.96))
            ia,ib=inner[a],inner[b]
            # All end walls have a glazed return. Only the internal common section is left open.
            strip(glass,a,b,1.12,.095,.52,12.845,'glazing')
            for k in range(count):
                pt=lerp(p,q,k/count)
                t=math.atan2(q[1]-p[1],q[0]-p[0])
                frame.box((*pt,6.612),(.636,.684,12.733),'limestone',t)
                for j in range(4):
                    post=lerp(ia,ib,(k+j/4)/count)
                    frame.box((*post,6.568),(.104,.196,12.297),'metal',t)
            for z in (4.14,8.323,12.46):
                strip(frame,a,b,1.12,.233,z-.223,z+.249,'spandrel')
            for z in (3.41,7.58,11.78):
                strip(frame,a,b,1.12,.169,z-.044,z+.044,'steel')
            strip(roof,a,b,0,.235,13.33,13.757,'limestone')
            strip(roof,a,b,0,.284,13.753,13.84,'silver')
        plates.finish()
        frame.finish()
        glass.finish()
        roof.finish()

    # 8K -90 deg ortho drone #09–#14 refinement of B-zone roof:
    # Full-length paired inner (courtyard) & outer (convex) arcs running from west corridor end
    # (1..0) all the way around to east crescent tip (14..15).
    in_arc=[xy[i] for i in range(1,15)]
    out_arc=[xy[0]]+[xy[i] for i in range(33,14,-1)]
    perg=model.part('B4_Roof_Pergola',0)
    pents=model.part('B4_Roof_Penthouses',0)
    n_bays=78
    # Build paired inner/outer sample stations for seamless continuous roof framing & arc seams.
    stations=[]
    for i in range(n_bays+1):
        t=i/n_bays
        pi,ti=_sample_polyline(in_arc,t)
        po,to=_sample_polyline(out_arc,t)
        stations.append((pi,po,(ti+to)/2))
    # Continuous longitudinal white pergola beams (outer overhang, outer rail, deck rail, inner terraced rails).
    # Plus terracotta-red inner corridor roof strip (#09-#13) and transverse roof expansion joints.
    beam_fracs=(0.04,0.16,0.34,0.78,0.92,1.02)
    z_perg=15.18
    for i in range(n_bays):
        pi0,po0,_=stations[i]
        pi1,po1,_=stations[i+1]
        # Terracotta/red-brown inner stepped corridor deck strip (inner 26% of B-zone roof).
        q0a,q0b=lerp(pi0,po0,.06),lerp(pi0,po0,.28)
        q1a,q1b=lerp(pi1,po1,.06),lerp(pi1,po1,.28)
        pents.prism([q0a,q1a,q1b,q0b],13.35,13.46,'tablet')
        # Longitudinal white pergola beams running continuously from west gallery around the crescent.
        for f in beam_fracs:
            a=lerp(pi0,po0,f)
            b=lerp(pi1,po1,f)
            perg.rod((*a,z_perg),(*b,z_perg),.26,'limestone',depth=.34)
            if f in (0.04,0.92):
                perg.rod((*a,14.28),(*b,14.28),.18,'silver',depth=.18)
        # Transverse white pergola cross-beams & vertical posts at every bay station.
        if i%2==0:
            perg.rod((*lerp(pi0,po0,.04),z_perg),(*lerp(pi0,po0,1.02),z_perg),.24,'limestone',depth=.32)
            for f in (0.04,0.34,0.78,0.92):
                pt=lerp(pi0,po0,f)
                perg.box((*pt,14.26),(.28,.28,1.82),'limestone')
            # Transverse dark waterproof expansion seam on the concrete roof deck (#12/#14).
            perg.rod((*lerp(pi0,po0,.30),13.38),(*lerp(pi0,po0,.82),13.38),.14,'joint',depth=.07)
        else:
            # Denser sunshade louver ribs along both outer rim (0.78..1.02) and inner gallery (0.04..0.34).
            perg.rod((*lerp(pi0,po0,.04),z_perg),(*lerp(pi0,po0,.34),z_perg),.18,'limestone',depth=.24)
            perg.rod((*lerp(pi0,po0,.78),z_perg),(*lerp(pi0,po0,1.02),z_perg),.18,'limestone',depth=.24)
    # East tip closing pergola frame (vertices 14-15, visible in #04/#05/#12).
    pi_e,po_e,_=stations[-1]
    perg.rod((*pi_e,z_perg),(*po_e,z_perg),.34,'limestone',depth=.38)
    for f in (0.04,0.34,0.68,0.96):
        perg.box((*lerp(pi_e,po_e,f),14.26),(.32,.32,1.82),'limestone')
    # West end stepped transition bulkhead meeting the 683m academic corridor (#14 left).
    pi_w,po_w,ang_w=stations[0]
    pw_mid=lerp(pi_w,po_w,.52)
    pents.box((*pw_mid,14.08),(4.8,11.6,1.45),'paving',ang_w)
    pents.box((*pw_mid,14.84),(5.0,11.8,.18),'stone',ang_w)

    # 6 real staircase/elevator roof penthouses + West Gallery HVAC cooling fan bays (#09-#14).
    # t values along the west->east spine: 2 on West Gallery (0.13, 0.36) + 4 on Crescent (0.55, 0.67, 0.80, 0.93).
    for idx,t in enumerate((0.13,0.36,0.55,0.67,0.80,0.93)):
        pi,po,ang=_sample_polyline(in_arc,t)[0],_sample_polyline(out_arc,t)[0],_sample_polyline(out_arc,t)[1]
        c=lerp(pi,po,.60)
        w_p,d_p=(7.4,5.2) if idx<2 else (5.8,8.4)
        pents.box((*c,14.95),(w_p,d_p,3.10),'spandrel',ang)
        pents.box((*c,16.58),(w_p+.28,d_p+.28,.22),'limestone',ang)
        pents.box((*c,16.46),(w_p-.55,d_p-.55,.16),'core',ang)
    # West Gallery twin HVAC cooling-fan bays between the two west penthouses (#09, #11, #14).
    for t_fan in (0.185,0.225):
        pi,po,ang=_sample_polyline(in_arc,t_fan)[0],_sample_polyline(out_arc,t_fan)[0],_sample_polyline(out_arc,t_fan)[1]
        c=lerp(pi,po,.58)
        pents.box((*c,13.62),(5.8,4.6,.52),'plinth',ang)
        ca,sa=math.cos(ang),math.sin(ang)
        for dx in (-1.35,1.35):
            for dy in (-1.05,1.05):
                fx,fy=c[0]+dx*ca-dy*sa,c[1]+dx*sa+dy*ca
                pents.box((fx,fy,14.12),(1.85,1.75,.95),'silver',ang)
                pents.rod((fx,fy,14.55),(fx,fy,14.72),1.42,'metal',16)
    perg.finish()
    pents.finish(.012)

    # Verified by 8K drone #04, #05, #09, #10, #12, #13, #14:
    # Two white open-truss A-B skybridges and the 3-story beige oval auditorium drum tucked
    # inside the concave court between the Admin Tower and B-zone crescent.
    links=model.part('B4_Skybridges_And_Drum',0)
    def skybridge(p0,p1,w,z_fl,z_top,n_seg):
        L=math.dist(p0,p1)
        ang=math.atan2(p1[1]-p0[1],p1[0]-p0[0])
        ca,sa=math.cos(ang),math.sin(ang)
        nx,ny=-sa,ca
        mid=((p0[0]+p1[0])/2,(p0[1]+p1[1])/2)
        links.box((*mid,z_fl-.18),(L,w,.36),'limestone',ang)
        for s in (-1,1):
            a=(p0[0]+nx*s*w/2,p0[1]+ny*s*w/2)
            b=(p1[0]+nx*s*w/2,p1[1]+ny*s*w/2)
            links.rod((*a,z_fl),(*b,z_fl),.20,'limestone',depth=.24)
            links.rod((*a,z_top),(*b,z_top),.20,'limestone',depth=.24)
            links.wall(a,b,z_fl+.12,z_top-.12,.06,'glazing')
        for k in range(n_seg+1):
            t=k/n_seg
            c0=lerp(p0,p1,t)
            for s in (-1,1):
                q=(c0[0]+nx*s*w/2,c0[1]+ny*s*w/2)
                links.rod((*q,z_fl),(*q,z_top),.14,'limestone')
            links.rod((c0[0]-nx*w/2,c0[1]-ny*w/2,z_top),(c0[0]+nx*w/2,c0[1]+ny*w/2,z_top),.14,'limestone')
            if k<n_seg:
                c1=lerp(p0,p1,(k+1)/n_seg)
                for s in (-1,1):
                    qa=(c0[0]+nx*s*w/2,c0[1]+ny*s*w/2)
                    qb=(c1[0]+nx*s*w/2,c1[1]+ny*s*w/2)
                    links.rod((*qa,z_fl if k%2==0 else z_top),(*qb,z_top if k%2==0 else z_fl),.11,'silver')
                links.rod((c0[0]-nx*w/2,c0[1]-ny*w/2,z_top),(c1[0]+nx*w/2,c1[1]+ny*w/2,z_top),.10,'silver')
                links.rod((c0[0]+nx*w/2,c0[1]+ny*w/2,z_top),(c1[0]-nx*w/2,c1[1]-ny*w/2,z_top),.10,'silver')
    # 1) NW diagonal skybridge from Admin Tower NW podium corner to B-zone West Gallery inner edge (#04/#10/#13/#14).
    skybridge((-11.2,12.6),(-28.0,39.2),4.0,9.0,12.5,10)
    # 2) East narrow truss skybridge connecting Admin Tower East flank to B-zone inner crescent (#04/#12/#13).
    skybridge((14.0,-6.2),(38.2,-10.5),3.0,8.8,12.1,7)
    # 3) East concave-courtyard beige 3-story oval/capsule auditorium drum with terracotta roof (#04/#05/#12/#13).
    dc=(28.2,3.8)
    da=math.radians(14)
    dca,dsa=math.cos(da),math.sin(da)
    oval=[]
    for k in range(28):
        th=k*2*math.pi/28
        ux,uy=5.6*math.cos(th),8.0*math.sin(th)
        oval.append((dc[0]+ux*dca-uy*dsa,dc[1]+ux*dsa+uy*dca))
    links.prism(oval,.10,12.85,'ashlar1')
    links.prism(offset_loop(oval,.30),12.85,13.06,'tablet')
    for a,b in zip(oval,oval[1:]+oval[:1]):
        links.wall(a,b,12.85,13.52,.36,'ashlar0')
    links.finish()


def build(palette,buildings):
    model=Model('V4_Admin_Tower',ORIGIN,YAW,palette)
    def local(key):
        pts=buildings[key]['outer']
        assert pts[0]==pts[-1]
        return [(x-ORIGIN[0],-z-ORIGIN[1]) for x,z in pts[:-1]]
    shaft(model,local('way_164124015'))
    cap(model)
    b_zone(model,local('way_530134088'))
    return model.col
