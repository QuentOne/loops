"""The Honest Man. python film.py --plate day|night | --still 0.1,1.5 | (render)  [--cpu] [--scale 100] [--spp 16]"""
import sys;arg=lambda n,d:sys.argv[sys.argv.index('--'+n)+1] if '--'+n in sys.argv else d
import os;H_=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H_)
exec(open(H_+'/kit.py').read());exec(open(H_+'/base.py').read())
PLATE=arg('plate','');WELL,UP,CITY=100,200,300
ST=[mat('#8C97A8',.9,bump=.7,scale=5,c2='#76819A'),mat('#727D92',.9,bump=.7,scale=5,c2='#606B82'),mat('#9DA6B2',.9,bump=.7,scale=5,c2='#868FA0')];ROAD=mat('#6E7486',.95,bump=.4,scale=12,c2='#636A7C');WALK=mat('#D9CDB8',.9,bump=.35,scale=8,c2='#CBBEA6');KERB=mat('#EFE6D4',.8);GLASS=mat('#8FC9EA',.18,coat=.8);LITW=mat('#FFD777',.5,emit=2.4);DARKW=mat('#2A3A63',.25,coat=.6);DUST=mat('#CDBFA8',1,emit=.05);BLACK=mat('#04050A',1);ROPE=mat('#D9A860',.9,bump=.9,scale=18,kind='knit',c2='#A9783C');WATER=mat('#1F7FB0',.07,bump=.5,scale=2.2,coat=1,c2='#15608F');MOSS=mat('#5F9A4A',.95,bump=.9,scale=12,c2='#467A38')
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

def house(x,y,w,d,h,c,roof,win,rows,cols,seed=0,flat=True):
    Q=random.Random(seed);B=[box(w,d,h,mat(c,.85,bump=.25,scale=9),None,(x,y,h/2),.12,3)];f=y-d/2;rw=h-1.9
    for r in range(rows):
        for k in range(cols):
            X_0=x-w/2+w*(k+.5)/cols;Z0=1.9+rw*(r+.5)/rows;ww,hh=min(.95,w/cols*.56),min(1.15,rw/rows*.6);B+=[box(ww+.2,.12,hh+.2,KERB,None,(X_0,f-.02,Z0),.04,2),box(ww,.14,hh,(LITW if Q.random()<.45 else DARKW) if win=='night' else GLASS,None,(X_0,f-.05,Z0),.03,2),box(ww+.34,.3,.12,KERB,None,(X_0,f-.12,Z0-hh/2-.12),.03,2)]
    B.append(box(w+.3,d+.3,.32,mat(roof,.8),None,(x,y,h+.12),.08,3))
    if not flat:B.append(box(w*.5,d*.5,.9,mat(roof,.8),None,(x+w*.1,y,h+.6),.1,3))
    return B
def shop(x,f,w,c,win): # door, awning and a shop window at street level
    B=[box(.95,.14,1.6,WOOD2,None,(x-w*.28,f-.05,.8),.06,3),box(w*.46,.14,1.1,LITW if win=='night' else GLASS,None,(x+w*.16,f-.05,.95),.05,3)]
    n=6
    for i in range(n):B.append(box(w*.9/n,1.0,.1,mat(c,.8) if i%2 else WHITE,None,(x-w*.45+w*.9*(i+.5)/n,f-.5,1.75),.03,2,rot=(rad(20),0,0)))
    return B
if PLATE:
    wn=PLATE;PAL=['#F2A65A','#7FB7BE','#E77C6B','#F4D58D','#9BC1A0','#C79BC4','#8FA6D9'];Q=random.Random(6)
    box(200,90,.3,WALK,None,(0,52,-.15),0);box(200,7,.1,ROAD,None,(0,14.5,.03),0);[box(1.6,.3,.03,WHITE,None,(-30+i*4,14.5,.09),.01,1) for i in range(16)]
    x=-27
    for i in range(10):w_=Q.uniform(4.4,6.2);h_=Q.uniform(7,13);house(x+w_/2,25,w_,6,h_,PAL[i%7],['#7A4B3A','#4E5B78','#8C4A4A'][i%3],wn,max(2,int((h_-1.9)/2.1)),3 if w_>5.2 else 2,i,i%2);shop(x+w_/2,22,w_,['#E5322D','#1AA6A0','#2F6FE0','#FF8A3D'][i%4],wn);x+=w_+.25
    for i in range(9):h_=Q.uniform(15,25);house(-34+i*8.5+Q.uniform(-1,1),46,6.5,6,h_,['#8EA3C8','#A7B4D1','#9AAED0'][i%3],'#6E80A6',wn,int(h_/2.4),4,i+40)
    for i,(a,s) in enumerate(((-13,1.5),(-6.2,1.3),(5.4,1.4),(12.6,1.6))):tree(a,18.6,s,i)
    for a in(-9.5,0.6,9.2):tube([(a,18.2,0),(a,18.2,3.9),(a+.5,18.2,4.2)],.08,DARK);blob(.3,LITW if wn=='night' else CREAM,None,(a+.6,18.2,4.0),amp=0)
    if wn=='day':clouds(((-10,60,31,2.2),(9,62,37,2.8),(20,60,28,2.0)))
    else:
        o=lathe([(.001,0),(3.0,0),(3.0,.1),(.001,.1)],mat('#FFF3CF',1,emit=3.2),None,(8.5,70,33),(math.pi/2,0,0),n=64);[lathe([(.001,0),(r,0),(r,.05),(.001,.05)],mat('#EBD9A6',1,emit=2.4),None,(8.5+a,69.8,33+b),(math.pi/2,0,0),n=24) for a,b,r in((-.9,.8,.6),(.9,-.5,.8),(.3,1.5,.35),(-.7,-1.3,.4))]
        for i in range(120):blob(Q.uniform(.05,.14),mat('#DCE7FF',1,emit=5),None,(Q.uniform(-34,34),72,Q.uniform(20,60)),amp=0,sub=1)
ROOTS=[];SETS={};_b=[set()]
def endset(n):now=set(o.name for o in col.objects);SETS[n]=[bpy.data.objects[q] for q in now-_b[0]];_b[0]=now
if not PLATE:
    # ---- people ----
    def folk(face,skin,a,b_,c_,hair,style,sh='#5A3A22'):r=person_rig(face,skin,a,b_,c_,hair,style,shoes=sh);ROOTS.append(r['man']);return r
    CAST=dict(milo=folk('milo','#F2B98E','#FF8A3D','#1AA6A0','#3E5C8A','#6B3F24','cap','#FFF1D6'),girl=folk('girl','#F6C7A2','#F26D85','#FFF1D6','#7D5BA6','#8A4B2A','beanie'),cow=folk('cow','#E8AE84','#6FA36B','#4C7A55','#7A5A3C','#3A251A','cowboy'),lady=folk('lady','#C98A5E','#8E6CC0','#6F4FA0','#51407A','#2A1C16','bun'),mayor=folk('mayor','#F0B48A','#2D3358','#1F2442','#2D3358','#8C8C94','buzz','#E5322D'))
    mr=CAST['mayor'];e=empty(mr['head'],(0,.02,1.12));HT=mat('#1B1D2C',.45,coat=.4);lathe([(.001,0),(1.08,0),(1.1,.05),(1.08,.1),(.74,.12),(.70,1.05),(.76,1.12),(.001,1.12)],HT,e);lathe([(.75,.13),(.765,.13),(.74,.42),(.72,.42)],RED,e)
    box(.24,.06,1.62,RED,mr['tor'],(.02,-.43,.84),.03,rot=(0,rad(30),0));tube([(.5*math.cos(a),.36*math.sin(a)-.08,1.36-.36*max(0,-math.sin(a))) for a in[2*math.pi*k/20 for k in range(20)]],.07,GOLD,mr['tor'],cyc=True);lathe([(.001,0),(.22,0),(.22,.07),(.001,.07)],GOLD,mr['tor'],(0,-.44,.92),(math.pi/2,0,0),n=24)
    for s in(-1,1):o=blob(.2,mat('#8C8C94',.6,bump=.9,scale=8),mr['head'],(s*.2,-.64,.33),amp=.3,sub=2,sq=(1.25,.5,.5));o.rotation_euler=(0,rad(s*18),0)
    # ---- props that travel between sets ----
    def root(o):ROOTS.append(o);return o
    mug=root(empty(loc=FAR));lathe([(.001,0),(.34,0),(.38,.06),(.38,.78),(.33,.78),(.32,.12),(.001,.12)],WHITE,mug,n=36);lathe([(.001,.66),(.325,.66),(.001,.67)],mat('#5A3018',.2,coat=1),mug,n=30);tube([(.36,0,.62),(.66,0,.6),(.66,0,.22),(.36,0,.18)],.055,WHITE,mug);suit('h',.34,RED,mug,(0,-.37,.38),.03)
    steam=[root(blob(.13,mat('#FFFFFF',1,emit=.3),None,FAR,amp=.5,seed=i,sub=2)) for i in range(4)]
    rope=root(empty(loc=FAR));o=lathe([(.001,0),(.075,0),(.075,1),(.001,1)],ROPE,rope,n=12);loop=root(empty(loc=FAR));[tube([(.86*math.cos(a),.56*math.sin(a),q*.13) for a in[2*math.pi*k/20 for k in range(20)]],.085,ROPE,loop,cyc=True) for q in(0,1)]
    coil=root(empty(loc=FAR));[tube([((.5+.05*(q%2))*math.cos(a+q),(.5-.04*(q%3))*math.sin(a+q),q*.11+.05*math.sin(3*a)) for a in[2*math.pi*k/18 for k in range(18)]],.075,ROPE,coil,cyc=True) for q in range(5)]
    puffs=[root(blob(.3,DUST,None,FAR,amp=.75,seed=i,sub=3)) for i in range(44)];bits=[root(box(Q_.uniform(.4,.95),Q_.uniform(.35,.55),Q_.uniform(.3,.5),ST[i%3],None,FAR,.08,3)) for Q_ in[random.Random(8)] for i in range(40)];drops=[root(blob(.09,WATER,None,FAR,amp=.2,seed=i,sub=2)) for i in range(26)]
    _b[0]=set(o.name for o in col.objects)
    # ---- street, by day and by night ----
    box(60,60,.3,WALK,None,(0,-22.1,-.15),0);[box(.03,40,.02,KERB,None,(-14+i*2.3,-12,.005),0) for i in range(13)];[box(40,.03,.02,KERB,None,(0,-20+i*2.3,.005),0) for i in range(12)]
    for a in(-5.2,5.6):tube([(a,5.6,0),(a,5.6,4.4),(a+(.7 if a<0 else -.7),5.6,4.8)],.1,DARK);blob(.34,LITW,None,(a+(.8 if a<0 else -.8),5.6,4.55),amp=0);lathe([(.001,0),(.3,0),(.24,.3),(.001,.3)],DARK,None,(a,5.6,0),n=20)
    endset('street');plate('day',0);endset('day');plate('night',0);endset('night')
    # ---- the well ----
    def stones(r,a0,a1,rows,hh=.5,sd=0,w0=.95,dd=.5):
        Q=random.Random(sd);B=[];n=max(3,round(math.radians(a1-a0)*r/w0))
        for j in range(rows):
            for i in range(n):a=math.radians(a0+(a1-a0)*(i+.5+.5*(j%2))/n);k=r+dd/2+Q.uniform(-.06,.05);B.append(box((math.radians(a1-a0)*(r+dd*.3)/n)-.05,dd,hh-.05,ST[Q.randrange(3)],None,(k*math.cos(a),k*math.sin(a),hh*(j+.5)),.09,2,rot=(rad(Q.uniform(-3,3)),0,a+math.pi/2)))
        return join(B)
    def inst(me,loc,rz=0):o=bpy.data.objects.new('i',me);col.objects.link(o);o.location=loc;o.rotation_euler=(0,0,rz);return o
    inst(stones(1.75,0,360,3,.42,1),(0,0,0));o=lathe([(.001,.5),(1.85,.5),(1.85,.52),(.001,.52)],BLACK,None,(0,0,0));rim=stones(1.72,0,360,1,.24,3,1.05,.62);inst(rim,(0,0,1.22))
    for i in range(12):a=i*.53;blob(.16+.05*(i%3),MOSS,None,(2.32*math.cos(a),2.32*math.sin(a),.12+.3*(i%4)),amp=.5,seed=i,sub=2,sq=(1,1,.6))
    endset('well')
    H2=[stones(2.55,-12,192,4,.5,11),stones(2.55,-12,192,4,.5,12)];[inst(H2[i%2],(WELL,0,2*i-2)) for i in range(15)];box(12,12,.4,ST[1],None,(WELL,0,-.2),.05)
    for i in range(26):Q=random.Random(i);a=math.radians(Q.uniform(10,170));blob(Q.uniform(.14,.3),MOSS,None,(WELL+2.55*math.cos(a),2.55*math.sin(a),Q.uniform(1,26)),amp=.6,seed=i,sub=2,sq=(1.2,.6,.9))
    blob(.72,ST[0],None,(WELL+1.0,.55,.35),amp=.35,seed=3,sq=(1.15,.9,.9));water=lathe([(.001,-8),(2.56,-8),(2.56,0),(.001,0)],WATER,None,FAR,n=64);ROOTS.append(water);endset('in');SETS['in'].remove(water)
    F3=[stones(2.2,0,360,4,.5,21),stones(2.2,0,360,4,.5,22)];[inst(F3[i%2],(UP,0,2*i-2)) for i in range(8)];poly([(UP+14*math.cos(a),14*math.sin(a)) for a in[6.2832*k/24 for k in range(24)]],.05,mat('#24408F',1,emit=1.1),None,(0,0,27),(0,0,0));[blob(.1,mat('#FFFFFF',1,emit=6),None,(UP+random.Random(i).uniform(-5,5),random.Random(i+50).uniform(-5,5),26),amp=0,sub=1) for i in range(30)]
    l_=bpy.data.lights.new('u','AREA');l_.color=lin('#FFD9A8')[:3];l_.energy=330;l_.size=2.5;o=bpy.data.objects.new('u',l_);col.objects.link(o);o.location=(UP,0,7.5);o.rotation_euler=(math.pi,0,0);endset('up')
    # ---- the big city the mayor stands in ----
    box(90,90,.3,ROAD,None,(CITY,20,-.15),0);[box(.2,1.3,.03,WHITE,None,(CITY,-14+i*2.6,.02),0) for i in range(16)];PAL=['#8EA3C8','#F2A65A','#7FB7BE','#E77C6B','#B9C4DA','#F4D58D','#9BC1A0','#A7B4D1']
    for i,(x,y,w,h) in enumerate(((-4.1,0,3,6.4),(4.3,-.6,3.1,5.2),(-4.6,-4.2,2.8,3.9),(4.8,-4.6,2.8,3.4),(-4.4,5,3.4,8.2),(4.6,4.6,3.4,7.4),(-8.5,7,4,9),(8.6,8,4,8.6),(0,13,4,6),(-4.5,13,4,7.5),(4.5,13,4,7))):
        me=join(house(0,0,w,3,h,PAL[i%8],'#56617F','day',int((h-1.5)/.85),4,i,i%2));inst(me,(CITY+x,y,0))
    CL=mat('#FFFFFF',1,emit=.3)
    for i,(x,y,z_,s) in enumerate(((-4.2,1.2,10.6,.8),(4.6,2.0,12.4,.9),(-5.5,8,16,1.2),(5.5,9,17.5,1.1))):[blob(r*s,CL,None,(CITY+x+a*s,y,z_+b*s),amp=.14,seed=j,sq=(1.1,.8,.8)) for j,(a,b,r) in enumerate(((0,0,1),(-1,-.15,.7),(1.05,-.2,.75),(.45,.45,.7),(-1.7,-.3,.45),(1.8,-.35,.45)))]
    endset('city')
exec(open(H_+'/light.py').read());SUN=[q for q in col.objects if q.type=='LIGHT' and q.data.type=='SUN'][0];bgn=sc.world.node_tree.nodes['Background']
MOOD=dict(day=('#FFEFD2','#3FA4F0',.85,'#FFE9C4',3.7,'#FFF2DC',120,'#9ADCFF',260,(3.4,2.6,4.6)),night=('#3A4FA0','#111B4A',.55,'#A9C2FF',1.5,'#FFDDB0',190,'#7FA8FF',230,(3.4,2.6,4.6)),well=('#1B2A58','#0B1230',.35,'#9DB8FF',0,'#FFE4C4',330,'#8FB8FF',320,(1.1,.9,5.2)),up=('#1B2A58','#0B1230',.4,'#9DB8FF',0,'#FFD9A8',0,'#8FB8FF',0,(0,0,5)))
def mood(n,k=1):
    a,b,bs,sc_,se,kc,ke,rc,re_,rl=MOOD[n];rp.color_ramp.elements[0].color=lin(a);rp.color_ramp.elements[1].color=lin(b);bgn.inputs[1].default_value=bs;SUN.data.color=lin(sc_)[:3];SUN.data.energy=se;key_l.data.color=lin(kc)[:3];key_l.data.energy=ke*k;rim_l.data.color=lin(rc)[:3];rim_l.data.energy=re_*k;rim_l.location=rl
sc.render.engine='CYCLES';c=sc.cycles;c.samples=int(arg('spp',16));c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='FAST';c.denoising_quality='BALANCED';c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.sample_clamp_indirect=3;c.caustics_reflective=c.caustics_refractive=False;c.seed=3;sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=int(arg('scale',100));sc.view_settings.view_transform='Khronos PBR Neutral';sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=15;sc.frame_start,sc.frame_end=1,N
if PLATE:
    mood(PLATE);key_l.hide_render=rim_l.hide_render=True;cam.location=(0,-10,3);cam.rotation_euler=(math.pi/2,0,0);cd.sensor_fit='AUTO';cd.angle=2*math.atan(17/18);cd.shift_y=(17-6)/34;sc.render.resolution_x=sc.render.resolution_y=2600;sc.render.resolution_percentage=100;c.samples=24;sc.render.filepath=HERE+f'/plate_{PLATE}.png';bpy.ops.render.render(write_still=True);sys.exit()
exec(open(H_+'/act.py').read())
