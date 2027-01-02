"""In this world, birds go to war. python emu.py --plate | --still 0.1,1.5 | (render)  [--scale 100] [--spp 16] [--mod n --off k]"""
import sys;arg=lambda n,d:sys.argv[sys.argv.index('--'+n)+1] if '--'+n in sys.argv else d
import os;H_=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H_)
exec(open(H_+'/kit.py').read());exec(open(H_+'/base.py').read())
SAND=mat('#E08A4A',.95,bump=.5,scale=7,c2='#CF7438');KH=('#B79B62','#8C7443','#9C8450');FE=mat('#5A4230',.95,scale=4,c2='#463223');FE2=mat('#7A5C40',.95);FE3=mat('#3A2A22',.95);SKIN=mat('#6FA8C9',.6);BEAK=mat('#3B3B46',.4,coat=.3);LEG=mat('#77757C',.7,bump=.4,scale=9);EYE=mat('#FFFFFF',.2,coat=.6);PUP=mat('#15121A',.15,coat=.8);ORG=mat('#FF9A2E',.3,coat=.5);LID=mat('#4E86A8',.6);SHADE=mat('#0B0B12',.08,coat=1);GUN=mat('#3D4350',.35,metal=.7);GUN2=mat('#23273A',.4,metal=.5);BAG=mat('#CDB07A',.95,bump=.5,scale=16,c2='#B99A62');FLASH=mat('#FFE46B',.4,emit=9);TRC=mat('#FFD04A',.4,emit=6);MOUTH=mat('#B3324A',.6);DUST=mat('#FFD9B0',1,emit=.12);SPIN=mat('#D9B64E',.9);SPIN2=mat('#A9A04A',.9)
def join(parts):
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();bm=bmesh.new();ms=[]
    for o in parts:
        ev_=o.evaluated_get(dg);me=ev_.to_mesh();me.transform(o.matrix_world);m=o.data.materials[0];
        if m not in ms:ms.append(m)
        n0=len(bm.faces);bm.from_mesh(me);bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:f.material_index=ms.index(m)
        ev_.to_mesh_clear()
    me=bpy.data.meshes.new('j');bm.to_mesh(me);bm.free();[me.materials.append(m) for m in ms];[bpy.data.objects.remove(o) for o in parts];return me
def feather(p0,d,L_,w,m,droop=.5):
    p0=V(p0);d=V(d).normalized();bm=bmesh.new();R_=[];n=4
    side=d.cross(V((0,0,1)));side=side.normalized() if side.length>.05 else V((1,0,0));up=side.cross(d).normalized()
    for i in range(n+1):
        t=i/n;c=p0+d*L_*t+V((0,0,-droop*L_*t*t));k=w*(.55+1.1*t-1.55*t*t) if i<n else 0
        R_.append([bm.verts.new(c+side*k*math.cos(a)+up*k*.35*math.sin(a)) for a in[2*math.pi*j/6 for j in range(6)]] if i<n else [bm.verts.new(c)])
    for a,b in zip(R_,R_[1:]):
        for j in range(6):bm.faces.new((a[j],a[(j+1)%6],b[(j+1)%6],b[j]) if len(b)>1 else (a[j],a[(j+1)%6],b[0]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new('f');bm.to_mesh(me);bm.free();return obj(me,m)
def emu_parts():
    Q=random.Random(9);B=[blob(1,FE,None,(0,.15,2.05),amp=.06,sq=(.86,1.2,.78))]
    for i in range(190): # shaggy coat swept backwards and down
        th=Q.uniform(-2.3,2.3);y=Q.uniform(-1.0,1.25);r=math.sqrt(max(.05,1-(y/1.25)**2));p=(.84*r*math.sin(th),.15+y,2.05+.76*r*math.cos(th));B.append(feather(p,(.55*math.sin(th),.75,.25*math.cos(th)-.15),Q.uniform(.5,.85),Q.uniform(.09,.15),[FE,FE2,FE3][Q.randrange(3)]))
    for i in range(70): # shaggy chest
        x=Q.uniform(-.75,.75);z_=Q.uniform(-.62,.45);B.append(feather((x,.15-1.17*math.sqrt(max(.05,1-(x/.9)**2-(z_/.82)**2)),2.05+z_),(x*.5,-.22,-1),Q.uniform(.35,.55),Q.uniform(.08,.13),[FE,FE2,FE3][Q.randrange(3)],.05))
    for i in range(16):B.append(feather((Q.uniform(-.4,.4),1.2,2.1+Q.uniform(-.3,.35)),(Q.uniform(-.3,.3),1,-.2),Q.uniform(.7,1.05),.15,[FE,FE2,FE3][i%3],.7))
    BODY=join(B)
    def head(kind): # pivot = base of neck, faces -Y
        q=[tube([(0,.1,-.25),(0,-.22,.25),(0,-.18,.85),(0,-.22,1.45)],.215,SKIN)]
        for i in range(46):a=Q.uniform(0,6.28);z_=Q.uniform(-.2,.62);q.append(feather((.2*math.cos(a),-.1*(z_>0)+.2*math.sin(a),z_),(math.cos(a)*.5,math.sin(a)*.5+.1,-.8),Q.uniform(.3,.45),.085,[FE,FE3][i%2],.1))
        q.append(box(.78,.82,.66,SKIN,None,(0,-.32,1.68),.24,7))
        for i in range(20):a=Q.uniform(-1,1);q.append(feather((a*.28,-.35+Q.uniform(-.1,.4),1.96),(a*.8,Q.uniform(-.1,.5),1),Q.uniform(.3,.55),.06,FE3,.15))
        op=kind=='scream'
        q.append(box(.44,.62,.15,BEAK,None,(0,-.93,1.68),.07,4,rot=(rad(-16 if op else 4),0,0)));q.append(box(.38,.52,.10,BEAK,None,(0,-.86,1.50-(.13 if op else 0)),.05,4,rot=(rad(24 if op else 3),0,0)))
        if op:q.append(box(.26,.40,.09,MOUTH,None,(0,-.84,1.50),.04,3,rot=(rad(14),0,0)))
        for s in(-1,1):
            q.append(box(.05,.12,.06,PUP,None,(s*.09,-1.05,1.765),.02))
            if kind!='shades':
                q.append(blob(.215,EYE,None,(s*.27,-.66,1.86),amp=0));q.append(blob(.115,ORG,None,(s*.285,-.82,1.86),amp=0,sub=2));q.append(blob(.07,PUP,None,(s*.285,-.90,1.86),amp=0,sub=2))
                q.append(box(.42,.3,.10,FE3,None,(s*.27,-.74,2.05),.04,rot=(rad(8),rad(s*(26 if op else 16)),0)))
        if kind=='shades':
            for s in(-1,1):q.append(box(.43,.09,.30,SHADE,None,(s*.235,-.79,1.84),.07,5));q.append(box(.05,.5,.07,SHADE,None,(s*.42,-.55,1.89),.02));q.append(box(.13,.02,.04,EYE,None,(s*.235-.07,-.84,1.91),.01,rot=(0,rad(-35),0)))
            q.append(box(.2,.08,.07,SHADE,None,(0,-.79,1.92),.02))
        return join(q)
    TH=join([blob(.42,FE,None,(0,0,-.25),amp=.12,sq=(.8,1,1.25))]+[feather((.2*math.cos(a),.25*math.sin(a),-.3),(.3*math.cos(a),.3*math.sin(a)+.2,-1),.5,.1,[FE,FE2][int(a*3)%2],.1) for a in[6.28*k/14 for k in range(14)]])
    SH=join([box(.2,.22,1.05,LEG,None,(0,0,-.5),.08,4),box(.27,.27,.24,LEG,None,(0,0,0),.1,4)]+[box(.15,.52,.13,LEG,None,(.17*k,-.24+.05*abs(k),-.99),.05,3,rot=(0,0,rad(20*k))) for k in(-1,0,1)])
    return BODY,{k:head(k) for k in('cool','scream','shades')},TH,SH
ROOTS=[];EM=[]
if '--plate' not in sys.argv:
    BODY,HEADS,TH_,SH_=emu_parts()
    def ob(me,par,loc=(0,0,0)):o=bpy.data.objects.new('m',me);col.objects.link(o);o.parent=par;o.location=loc;return o
    def emu(kind):
        r=empty(loc=FAR);b=empty(r,(0,0,0));ob(BODY,b);n=ob(HEADS[kind],b,(0,-.85,2.35));L_=[]
        for s in(-1,1):h=ob(TH_,r,(s*.36,.1,1.55));k=ob(SH_,h,(0,.06,-.62));L_.append((h,k))
        e=dict(r=r,b=b,n=n,l=L_,kind=kind);ROOTS.append(r);EM.append(e);return e
    BOSS=emu('shades');COOL=[emu('cool') for _ in range(16)];MAD=[emu('scream') for _ in range(16)]
    def soldier(face,skin,hair,mo=False):
        r=person_rig(face,skin,KH[0],KH[1],KH[2],hair,'buzz',shoes='#5A3A22');t_=r['tor'];h=r['head'];HT=mat('#A58A55',.9,bump=.3,scale=14);BT_=mat('#5A3A22',.5,coat=.3)
        box(1.5,.86,.16,BT_,t_,(0,0,.28),.05);box(.26,.08,.22,GOLD,t_,(0,-.44,.28),.04);box(.16,.06,1.5,BT_,t_,(-.02,-.42,.9),.03,rot=(0,rad(32),0));[box(.42,.09,.36,mat(KH[1],.9),t_,(s*.38,-.41,1.02),.05) for s in(-1,1)]
        e=empty(h,(0,.02,1.12));box(HW+.16,HD+.16,.62,HT,e,(0,0,.32),.24,7);box(HW+.19,HD+.19,.15,BT_,e,(0,0,.12),.07,5);o=lathe([(.001,-.02),(1.2,-.02),(1.24,.02),(1.2,.06),(.001,.06)],HT,e,(0,-.02,.02));o.scale=(1,.97,1);box(.1,.62,.62,HT,e,(.86,0,.36),.05,4,rot=(0,rad(-8),0));lathe([(.001,0),(.16,0),(.16,.04),(.001,.04)],GOLD,e,(.93,0,.40),(0,rad(82),0),n=7)
        if mo:[feather((s*.03,-.64,.40),(s*1,-.1,.1),.5,.1,mat(hair,.6),.35).__setattr__('parent',h) for s in(-1,1)]
        ROOTS.append(r['man']);return r
    CAST=dict(host=soldier('host','#F0B48A','#7A4826'),mate=soldier('mate','#C98A5E','#2A1C16',True))
    gun=empty(loc=FAR);ROOTS.append(gun);brl=empty(gun,(0,0,1.62)) # fires along -Y
    o=lathe([(.001,0),(.19,0),(.19,1.55),(.13,1.62),(.13,1.9),(.17,1.95),(.17,2.1),(.001,2.1)],GUN,brl,(0,.1,0),(math.pi/2,0,0));[tube([(.195*math.cos(a),-1.4,.195*math.sin(a)),(.195*math.cos(a),0,.195*math.sin(a))],.018,GUN2,brl) for a in[6.28*k/12 for k in range(12)]]
    box(.34,.95,.36,GUN2,brl,(0,.5,-.02),.05);pan=lathe([(.001,0),(.50,0),(.52,.05),(.52,.15),(.46,.2),(.001,.2)],GUN2,brl,(0,.36,.18));[box(.05,.85,.03,GUN,pan,(0,0,.205),.01,rot=(0,0,rad(a))) for a in(0,45,90,135)];box(.2,.6,.3,WOOD2,brl,(0,1.2,-.1),.08)
    for a in(0,120,240):tube([(0,0,1.5),(.75*math.sin(rad(a)),.75*math.cos(rad(a)),0)],.055,GUN2,gun)
    fl=empty(brl,(0,-2.1,0));FS=empty(fl);[poly([(x*math.cos(a)*1,x*math.sin(a)) for a,x in[(6.283*k/16,(.62 if k%2 else .2)*sc_) for k in range(16)]],.02,FLASH,FS,(0,-.05*q,0)) for q,sc_ in((0,1),)];blob(.2,FLASH,FS,amp=0,sub=2)
    wall=empty(loc=FAR);ROOTS.append(wall);Q=random.Random(2)
    for row in range(3):
        for k in range(6-row%2):box(.92,.5,.36,BAG,wall,(-2.3+k*.92+.46*(row%2)+Q.uniform(-.04,.04),Q.uniform(-.05,.05),.18+.33*row),.16,5,rot=(0,rad(Q.uniform(-3,3)),rad(Q.uniform(-5,5))))
    tr=[box(.07,1.5,.07,TRC,None,FAR,.03,2) for _ in range(10)];puffs=[blob(.3,DUST,None,FAR,amp=.75,seed=i,sub=3) for i in range(70)];fth=[feather((0,-.2,0),(0,1,0),.5,.1,[FE2,FE,CREAM][i%3],.15) for i in range(16)];ROOTS+=tr+puffs+fth
# ---------- outback ----------
def tuft(x,y,s,sd=0):
    Q=random.Random(sd)
    for i in range(16):a=Q.uniform(0,6.28);o=feather((0,0,0),(math.cos(a)*.6,math.sin(a)*.6,1),Q.uniform(.6,1.1)*s,.05*s,[SPIN,SPIN2][i%2],.35);o.location=(x,y,0)
if '--plate' in sys.argv:
    box(200,90,.3,SAND,None,(0,52,-.15),0);RK=mat('#C4572F',.95,bump=1,scale=.8,c2='#A3431F');RK2=mat('#B14A28',.95,bump=1,scale=.9,c2='#943A1B')
    from mathutils import noise
    def mesa(x,y,r,h,m,sd):
        bm=bmesh.new();Z=[];n=60
        for v,k in((0,1.35),(.3,1.12),(.45,1.0),(.9,.94),(1,.9),(1.0,.6),(1.02,.01)):
            Z.append([bm.verts.new((r*k*(1+.22*noise.noise(V((math.cos(a)*1.5+sd*4,math.sin(a)*1.5,v*.6))))*math.cos(a)*1.5,r*k*math.sin(a),h*v)) for a in[6.2832*i/n for i in range(n)]])
        for p,q in zip(Z,Z[1:]):
            for i in range(n):bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]))
        me=bpy.data.meshes.new('ms');bm.to_mesh(me);bm.free();obj(me,m,None,(x,y,-.2))
    for i,q in enumerate(((-15,62,8,10,RK),(4,74,10,13,RK2),(21,60,7,8,RK),(-32,70,9,9,RK2),(34,76,9,12,RK))):mesa(*q,i+1)
    def gum(x,y,s,sd):
        e=empty(loc=(x,y,0));e.scale=(s,)*3;W_=mat('#E9DCC8',.8);tube([(0,0,0),(.1,0,1.2),(-.1,0,2.4)],.16,W_,e);tube([(-.05,0,1.9),(.5,0,2.6),(.9,0,3.0)],.09,W_,e);tube([(-.1,0,2.3),(-.6,0,2.8),(-.8,0,3.3)],.09,W_,e);a,b=mat('#7FA05A',.9,bump=.9,scale=10,c2='#688A48'),mat('#93B36A',.9,bump=.9,scale=10,c2='#7FA05A')
        for i,(p,q,r) in enumerate(((-.9,3.4,.8),(0,3.7,.9),(1.0,3.2,.75),(.4,4.1,.6))):blob(r,a if i%2 else b,e,(p,-.1*i,q),amp=.35,seed=i+sd,sq=(1.2,.9,.65))
    for i,(x,y,s) in enumerate(((-9.5,16,1.3),(7.5,20,1.4),(13.5,15,1.1),(-15,24,1.5),(1.5,32,1.3))):gum(x,y,s,i)
    for i in range(46):Q=random.Random(i);tuft(Q.uniform(-17,17),Q.uniform(9.5,30),Q.uniform(.8,1.3),i)
    clouds(((-9,60,26,2.0),(7,62,32,2.6),(17,60,23,1.8)))
else:
    box(60,60,.3,SAND,None,(0,-22.1,-.15),0);plate('outback',0);Q=random.Random(5)
    for i in range(34):
        x=Q.choice((-1,1))*Q.uniform(3.4,11);tuft(x,Q.uniform(-16,6.5),Q.uniform(.7,1.2),i)
    for i in range(40):blob(Q.uniform(.06,.16),mat('#B65A30',.95),None,(Q.uniform(-8,8),Q.uniform(-16,7),.02),amp=.3,seed=i,sub=2)
exec(open(H_+'/light.py').read())
rp.color_ramp.elements[0].color=lin('#FFE3BE');rp.color_ramp.elements[1].color=lin('#3F9CF0')
sc.render.engine='CYCLES';c=sc.cycles;c.samples=int(arg('spp',16));c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='FAST';c.denoising_quality='BALANCED';c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.sample_clamp_indirect=3;c.caustics_reflective=c.caustics_refractive=False;c.seed=3;sc.render.use_persistent_data=True
if '--cpu' not in sys.argv:
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
    for d in p.devices:d.use=d.type=='METAL'
    c.device='GPU'
sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=int(arg('scale',100));sc.view_settings.view_transform='Khronos PBR Neutral';sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=15;sc.frame_start,sc.frame_end=1,N
if '--plate' in sys.argv:
    cam.location=(0,-10,3);cam.rotation_euler=(math.pi/2,0,0);cd.sensor_fit='AUTO';cd.angle=2*math.atan(17/18);cd.shift_y=(17-6)/34;key_l.hide_render=rim_l.hide_render=True;sc.render.resolution_x=sc.render.resolution_y=2600;sc.render.resolution_percentage=100;c.samples=24;sc.render.filepath=HERE+'/plate_outback.png';bpy.ops.render.render(write_still=True);sys.exit()
exec(open(H_+'/act.py').read())
