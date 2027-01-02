"""Brick. python film.py --plate day|gold | --still 0.1,1.5 | (render)  [--cpu] [--scale 100] [--spp 16]"""
import sys;arg=lambda n,d:sys.argv[sys.argv.index('--'+n)+1] if '--'+n in sys.argv else d
import os;H_=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H_)
exec(open(H_+'/kit.py').read());exec(open(H_+'/base.py').read())
PLATE=arg('plate','');CLASS,HALL,SKY=100,200,300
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
    if wn!='night':clouds(((-10,60,31,2.2),(9,62,37,2.8),(20,60,28,2.0)))
    else:
        o=lathe([(.001,0),(3.0,0),(3.0,.1),(.001,.1)],mat('#FFF3CF',1,emit=3.2),None,(8.5,70,33),(math.pi/2,0,0),n=64);[lathe([(.001,0),(r,0),(r,.05),(.001,.05)],mat('#EBD9A6',1,emit=2.4),None,(8.5+a,69.8,33+b),(math.pi/2,0,0),n=24) for a,b,r in((-.9,.8,.6),(.9,-.5,.8),(.3,1.5,.35),(-.7,-1.3,.4))]
        for i in range(120):blob(Q.uniform(.05,.14),mat('#DCE7FF',1,emit=5),None,(Q.uniform(-34,34),72,Q.uniform(20,60)),amp=0,sub=1)
ROOTS=[];SETS={};_b=[set()]
def endset(n):now=set(o.name for o in col.objects);SETS[n]=[bpy.data.objects[q] for q in now-_b[0]];_b[0]=now
if not PLATE:
    # ---- people ----
    def folk(face,skin,a,b_,c_,hair,style,sh='#5A3A22'):r=person_rig(face,skin,a,b_,c_,hair,style,shoes=sh);ROOTS.append(r['man']);return r
    CAST=dict(brick=folk('brick','#F2B98E','#E5322D','#B51E1E','#33415E','#6B3F24','swept','#3A3F55'),sis=folk('sis','#F6C7A2','#F26D85','#FFF1D6','#7D5BA6','#B5652B','beanie'),mom=folk('mom','#F0B690','#3FA78C','#2F8570','#3E4A78','#6B3A22','bun','#FFF1D6'),clown=folk('clown','#FFF7F0','#FFD23F','#2F6FE0','#8E4FD0','#FF5A3C','buzz','#E5322D'),fire=folk('fire','#C98A5E','#2A3152','#FFD23F','#FFFDF5','#2A1C16','buzz','#23273A'),princ=folk('princ','#F0B48A','#7A5A3C','#5F4329','#4E3A28','#8C8C94','buzz','#23273A'),gramps=folk('gramps','#F4C3A0','#1AA6A0','#FFF1D6','#D9B98A','#F4F4F2','buzz','#8A5A35'),teach=folk('teach','#8F5B3C','#8E6CC0','#6F4FA0','#3B2E5E','#1F1512','bun','#F26D85'),cow=folk('cow','#E8AE84','#6FA36B','#4C7A55','#7A5A3C','#3A251A','cowboy'))
    BOOT=mat('#4A5068',.5,coat=.3);SOLE=mat('#1E2130',.6) # the heavy shoes, with the heart Mom tied on
    for n_ in'lr':g=CAST['brick']['leg'][n_];box(.84,1.12,.44,BOOT,g,(0,-.14,-.78),.12);box(.9,1.2,.14,SOLE,g,(0,-.14,-.99),.05);suit('h',.34,RED,g,(0,-.71,-.76),.04)
    h_=CAST['clown']['head'];blob(.17,RED,h_,(0,-.68,.54),amp=0);HC=[mat(c,.9,bump=.8,scale=8) for c in('#FF5A3C','#3BC4F2','#3BE07A')]
    for s in(-1,1):[blob(.34,HC[i],h_,(s*(.78+.06*i),.05,.55+.32*i),amp=.35,seed=i,sub=3) for i in range(3)]
    tube([(.62*math.cos(a)*(1+.10*math.cos(9*a)),.5*math.sin(a)*(1+.10*math.cos(9*a)),1.6) for a in[2*math.pi*k/54 for k in range(54)]],.13,WHITE,CAST['clown']['tor'],cyc=True);[blob(.11,RED,CAST['clown']['tor'],(0,-.42,1.15-.38*i),amp=0,sub=2) for i in range(3)]
    h_=CAST['fire']['head'];e=empty(h_,(0,.02,1.08));e.scale=(1.12,1.12,1);lathe([(.001,0),(.98,0),(1.02,.06),(.98,.11),(.74,.13),(.70,.45),(.5,.68),(.001,.74)],RED,e);box(.14,1.1,.16,RED2,e,(0,0,.68),.05);box(.36,.1,.4,GOLD,e,(0,-.74,.34),.06);[suit('h',.24,RED,CAST['fire']['leg'][n_],(x,-.353,zq),.03) for n_ in'lr' for x,zq in((.1,-.18),(-.12,-.42),(.1,-.62))]
    h_=CAST['princ']['head'];[tube([(s*.29+.2*math.cos(a),-.7,.69+.2*math.sin(a)) for a in[2*math.pi*k/18 for k in range(18)]],.035,DARK,h_,cyc=True) for s in(-1,1)];tube([(-.09,-.7,.7),(.09,-.7,.7)],.03,DARK,h_);box(.24,.06,.9,RED,CAST['princ']['tor'],(0,-.42,1.05),.04,taper=1);[box(.3,.08,.5,WHITE,CAST['princ']['tor'],(s*.16,-.39,1.42),.04,rot=(0,rad(s*24),0)) for s in(-1,1)]
    h_=CAST['gramps']['head'];BE=mat('#F4F4F2',.7,bump=.9,scale=7);[blob(.3,BE,h_,(x,-.56,zq),amp=.4,seed=i,sub=3,sq=(1,.6,.9)) for i,(x,zq) in enumerate(((-.42,.16),(.42,.16),(-.16,.04),(.16,.04)))];[blob(.1,WHITE,CAST['gramps']['tor'],(x,-.4,zq),amp=.5,seed=i,sub=2,sq=(1,.3,1)) for i,(x,zq) in enumerate(((-.45,1.2),(.4,.95),(-.3,.55),(.5,.4),(.1,1.25)))]
    # ---- the rest of the town, light enough to have many ----
    EXM=[]
    for i,(sk,a,b_,c_,hr,sy) in enumerate((('#F2B98E','#3BC4F2','#FFF1D6','#33415E','#6B3F24','cap'),('#8F5B3C','#FFD23F','#E8A92B','#3E5C8A','#1F1512','bun'),('#F6C7A2','#8E6CC0','#FFF1D6','#51407A','#D9A860','beanie'),('#C98A5E','#FF8A3D','#B9501A','#4E3A28','#2A1C16','mohawk'),('#F0B48A','#3BAF6A','#2B8550','#2D3358','#E0B04A','swept'),('#F4C3A0','#F26D85','#A8324C','#5A3A22','#8A4B2A','buzz'))):
        r=person_rig('ext',sk,a,b_,c_,hr,sy,lite=True)
        for n_,k in(('l',1),('r',-1)):r['arm'][n_].rotation_euler=(rad(-150+18*(i%3)*k),k*rad(28),0);r['leg'][n_].rotation_euler=(rad(k*(16+5*(i%2))),0,0)
        EXM.append(bake(r,sk,HERE+'/faces/ext/f0001.png'))
    def root(o):ROOTS.append(o);return o
    ex=[]
    for i in range(18):o=bpy.data.objects.new('x',EXM[i%6]);col.objects.link(o);o.location=FAR;ex.append(root(o))
    # ---- props that travel between sets ----
    STR=mat('#FFF6E0',.8,emit=.25);strs=[root(lathe([(.001,0),(.03,0),(.03,1),(.001,1)],STR,None,FAR,n=8)) for _ in range(22)]
    cone=root(empty(loc=FAR));lathe([(.001,-.5),(.03,-.5),(.24,.05),(.001,.05)],mat('#D9974A',.8,bump=.6,scale=14),cone,n=20);blob(.27,mat('#FF9EC0',.5,coat=.3),cone,(0,0,.2),amp=.15);blob(.22,mat('#FFF1D6',.5,coat=.3),cone,(0,0,.52),amp=.15)
    pie=root(empty(loc=FAR));lathe([(.001,0),(.46,0),(.62,.16),(.001,.16)],mat('#D9974A',.8),pie,rot=(math.pi/2,0,0),n=28);CRM=mat('#FFFDF7',.5,coat=.4);blob(.52,CRM,pie,(0,-.2,0),amp=.35,sub=4,sq=(1.05,.42,1));[blob(.15,CRM,pie,(.5*math.cos(a),-.22,.5*math.sin(a)),amp=.4,seed=j,sub=2) for j,a in enumerate((.3,1.5,2.8,4.1,5.2))]
    pants=root(empty(loc=FAR));PM=mat('#2A3152',.85,bump=.3,scale=10);[box(.74,.88,.9,PM,pants,(s*.43,0,.56),.07,rot=(0,rad(-9*s),0)) for s in(-1,1)];box(1.52,.9,.26,PM,pants,(0,0,1.06),.07);[box(.79,.93,.18,mat('#FFD23F',.7),pants,(s*.48,0,.2),.04,rot=(0,rad(-9*s),0)) for s in(-1,1)];box(.2,.94,.2,GOLD,pants,(0,0,1.06),.04)
    brk=root(empty(loc=FAR));box(1.25,.62,.5,mat('#C4512F',.9,bump=.8,scale=14,c2='#A8401F'),brk,r=.05)
    ladder=root(empty(loc=FAR));LM=mat('#D9DEE8',.35,metal=.4);[box(.14,.14,26,LM,ladder,(s*.62,0,-13),.03) for s in(-1,1)];[box(1.24,.12,.12,RED,ladder,(0,0,-.5-i*.75),.03) for i in range(30)]
    FLF=mat('#FFFFFF',1,emit=.25);fluff=[root(blob(.3,FLF,None,FAR,amp=.4,seed=i,sub=3)) for i in range(38)]
    BILL=mat('#5FBF6A',.8);bills=[root(box(.5,.02,.26,BILL,None,FAR,.01,1)) for _ in range(12)]
    papers=[root(box(.5,.02,.66,WHITE,None,FAR,.01,1)) for _ in range(6)]
    ST=[mat('#CDBFA8',.9,bump=.6,scale=6,c2='#B8A98F'),mat('#D9CDB8',.9,bump=.6,scale=6,c2='#C4B69C')];Q=random.Random(8)
    puffs=[root(blob(.3,DUST,None,FAR,amp=.75,seed=i,sub=3)) for i in range(44)];bits=[root(box(Q.uniform(.3,.7),Q.uniform(.3,.5),Q.uniform(.2,.35),ST[i%2],None,FAR,.06,2)) for i in range(26)]
    _b[0]=set(o.name for o in col.objects)
    # ---- street ----
    box(60,60,.3,WALK,None,(0,-22.1,-.15),0);[box(.03,40,.02,KERB,None,(-14+i*2.3,-12,.005),0) for i in range(13)];[box(40,.03,.02,KERB,None,(0,-20+i*2.3,.005),0) for i in range(12)]
    for a in(-5.2,5.6):tube([(a,5.6,0),(a,5.6,4.4),(a+(.7 if a<0 else -.7),5.6,4.8)],.1,DARK);blob(.34,LITW,None,(a+(.8 if a<0 else -.8),5.6,4.55),amp=0);lathe([(.001,0),(.3,0),(.24,.3),(.001,.3)],DARK,None,(a,5.6,0),n=20)
    endset('street');plate('day',0);endset('day');plate('gold',0);endset('gold')
    for i in range(20):box(.42,.14,1.5,WHITE,None,(-7+i*.72,2.2,.75),.06,2)
    [box(14.4,.1,.18,WHITE,None,(0,2.32,zq),.03,2) for zq in(.45,1.1)];box(.3,.3,2.0,WOOD,None,(1.35,1.6,1.0),.06,3);endset('fence')
    # ---- the birthday ----
    BC=[mat(c,.3,coat=.6) for c in('#E5322D','#FFD23F','#2F6FE0','#3BE07A','#FF8A3D','#B98CF2')]
    for s in(-1,1):tube([(s*3.5,2.6,0),(s*3.5,2.6,5.3)],.08,WHITE)
    for i in range(13):
        u=i/12;x=-3.5+7*u;zq=5.2-1.1*math.sin(math.pi*u)
        if i<12:poly([(-.24,0),(.24,0),(0,-.5)],.03,BC[i%6],None,(x+.29,2.6,5.2-1.1*math.sin(math.pi*(u+.04))))
    tube([(-3.5+7*k/12,2.6,5.2-1.1*math.sin(math.pi*k/12)) for k in range(13)],.03,WHITE)
    for s in(-1,1):
        for i,(a,b_,q) in enumerate(((0,0,3.5),(.55,.1,3.1),(-.45,.1,2.9))):blob(.46,BC[(i*2+(s>0))%6],None,(s*3.1+a,2.4+b_,q),amp=0,sq=(.9,.9,1.1));tube([(s*3.1+a,2.4+b_,q-.5),(s*3.1,2.4,0)],.015,WHITE)
    box(1.7,1.1,.14,WOOD,None,(2.15,1.2,1.15),.04);[box(.14,.14,1.1,WOOD2,None,(2.15+x,1.2+y,.55),.03) for x in(-.7,.7) for y in(-.4,.4)];lathe([(.001,0),(.5,0),(.5,.42),(.001,.42)],mat('#FF9EC0',.6),None,(2.15,1.2,1.22));lathe([(.001,0),(.34,0),(.34,.36),(.001,.36)],CREAM,None,(2.15,1.2,1.64));[(tube([(2.15+x,1.2,2.0),(2.15+x,1.2,2.28)],.035,BC[i]),blob(.07,LITW,None,(2.15+x,1.2,2.36),amp=0,sub=2,sq=(.7,.7,1.4))) for i,x in enumerate((-.18,0,.18))]
    for i,(x,y,k) in enumerate(((-2.5,1.5,.9),(-3.0,.7,.6),(3.1,.5,.7))):box(k,k,k,BC[i+2],None,(x,y,k/2),.04);box(k*.18,k*1.02,k*1.02,BC[(i+1)%6],None,(x,y,k/2),.02)
    for i in range(46):Q=random.Random(i);box(.13,.09,.02,BC[i%6],None,(Q.uniform(-4,4),Q.uniform(-4.5,2),.02),0,1,rot=(0,0,Q.uniform(0,3)))
    endset('party')
    # ---- home, and the classroom ----
    WP=mat('#F7D9A8',.9);WP2=mat('#F2C98C',.9);FL=mat('#B9783F',.5,scale=2,kind='wood',c2='#8E5427')
    box(14,9,.3,FL,None,(HALL,-1.5,-.15),0);box(14,.3,9,WP,None,(HALL,2.9,4.5),0);[box(.32,.04,9,WP2,None,(HALL-4.8+i*.96,2.74,4.5),0) for i in range(11)];box(14,.14,.5,WHITE,None,(HALL,2.72,.25),.03)
    box(1.9,.16,4.5,WOOD2,None,(HALL+2.0,2.7,2.25),.06);blob(.1,GOLD,None,(HALL+1.3,2.56,2.1),amp=0);box(1.7,.12,1.3,WHITE,None,(HALL-1.5,2.7,4.3),.05);box(1.46,.14,1.06,mat('#9ADCFF',.5),None,(HALL-1.5,2.67,4.3),.02);suit('h',.9,RED,None,(HALL-1.5,2.58,4.3),.04);lathe([(.001,0),(2.5,0),(2.5,.05),(.001,.05)],mat('#3FA78C',.95,bump=.6,scale=20),None,(HALL,-.6,0));endset('hall')
    box(14,9,.3,FL,None,(CLASS,-1.5,-.15),0);box(14,.3,7,mat('#BFE3D8',.9),None,(CLASS,2.9,3.2),0);box(14,9,.3,mat('#FFF8EA',.9),None,(CLASS,-1.5,6.35),0);box(4.6,.16,2.3,WOOD2,None,(CLASS-.3,2.7,2.9),.05);box(4.3,.18,2.0,mat('#2F5D4C',.9,bump=.2,scale=8),None,(CLASS-.3,2.66,2.9),.02);text('2+2=5?',.8,WHITE,None,(CLASS-.9,2.54,3.1),ext=.005,bev=.002)
    box(2.3,1.0,.14,WOOD,None,(CLASS+.75,-.15,4.95),.04);[box(.14,.14,1.2,WOOD2,None,(CLASS+.75+x,-.15+y,5.6),.03) for x in(-.95,.95) for y in(-.36,.36)];lathe([(.001,0),(.17,0),(.17,-.3),(.001,-.3)],RED,None,(CLASS+1.5,-.3,4.88))
    for x,y in((-1.15,-1.9),(1.5,-2.0)):box(1.5,.9,.12,WOOD,None,(CLASS+x,y,1.35),.04);[box(.1,.1,1.3,DARK,None,(CLASS+x+a,y+b_,.65),.02) for a in(-.62,.62) for b_ in(-.34,.34)]
    endset('class')
    # ---- above the clouds ----
    CL=mat('#FFFFFF',1,emit=.22);Q=random.Random(5);P_=[]
    for i in range(44):
        y=Q.uniform(-2,46);x=Q.uniform(-1,1)*(5+y*.55);s=Q.uniform(1.5,2.6)*(1+y*.025)
        for j,(a,q,r) in enumerate(((0,0,1),(-1,-.15,.7),(1.05,-.2,.75),(.45,.4,.7))):P_.append(blob(r*s,CL,None,(SKY+x+a*s,y,-4.6+q*s+Q.uniform(-.5,.5)),amp=.14,seed=j+i,sq=(1.15,.9,.72)))
    me=join(P_);o=bpy.data.objects.new('cl',me);col.objects.link(o);[setattr(p,'use_smooth',True) for p in me.polygons]
    for i,(x,y,zq,s) in enumerate(((-5,7,5,1),(5.5,9,9,1.2),(-6,10,15,1.2),(6,8,20,1))):[blob(r*s,CL,None,(SKY+x+a*s,y,zq+q*s),amp=.14,seed=j,sq=(1.1,.8,.8)) for j,(a,q,r) in enumerate(((0,0,1),(-1,-.15,.7),(1.05,-.2,.75),(.45,.45,.7)))]
    endset('sky')
    Q=random.Random(2);[blob(Q.uniform(.06,.15),mat('#DCE7FF',1,emit=5),None,(SKY+Q.uniform(-30,30),66,Q.uniform(4,62)),amp=0,sub=1) for i in range(130)];MN=mat('#FFF3CF',1,emit=2.2);lathe([(.001,0),(5,0),(5,.1),(.001,.1)],MN,None,(SKY+7,64,32),(math.pi/2,0,0),n=64);[lathe([(.001,0),(r,0),(r,.05),(.001,.05)],mat('#EBD9A6',1,emit=1.7),None,(SKY+7+a,63.8,32+b),(math.pi/2,0,0),n=24) for a,b,r in((-1.5,1.3,1),(1.5,-.8,1.3),(.5,2.5,.6),(-1.2,-2.2,.7))];endset('stars')
exec(open(H_+'/light.py').read());SUN=[q for q in col.objects if q.type=='LIGHT' and q.data.type=='SUN'][0];bgn=sc.world.node_tree.nodes['Background']
K_=(3.4,2.6,4.6)
MOOD=dict(day=('#FFEFD2','#3FA4F0',.85,'#FFE9C4',3.7,'#FFF2DC',120,'#9ADCFF',260,K_),gold=('#FFE6BC','#86B4E6',.95,'#FFD2A0',3.6,'#FFF0DC',140,'#FFB98A',300,K_),sky=('#BDE4FF','#2F86E0',.9,'#FFF0D8',3.3,'#FFF2DC',130,'#9ADCFF',260,K_),space=('#4F7FE0','#0A1036',.6,'#C9D6FF',1.5,'#FFE6C8',260,'#8FB0FF',380,K_),hall=('#FFE8C8','#FFD9A8',.55,'#FFE0B0',1.1,'#FFEBCF',210,'#FFC88A',90,(2.6,1.4,4.4)),room=('#F4F0E0','#E8F0F0',.9,'#FFFFFF',0,'#FFF4E0',330,'#BFE3FF',60,(3,1,1.5)))
def mood(a,k=1,b=None,u=0): # u blends from mood a to mood b
    A_,B_2=MOOD[a],MOOD[b or a];c=lambda i:[p+(q-p)*u for p,q in zip(lin(A_[i]),lin(B_2[i]))];n=lambda i:A_[i]+(B_2[i]-A_[i])*u
    rp.color_ramp.elements[0].color=c(0);rp.color_ramp.elements[1].color=c(1);bgn.inputs[1].default_value=n(2);SUN.data.color=c(3)[:3];SUN.data.energy=n(4);key_l.data.color=c(5)[:3];key_l.data.energy=n(6)*k;rim_l.data.color=c(7)[:3];rim_l.data.energy=n(8)*k;rim_l.location=A_[9]
sc.render.engine='CYCLES';c=sc.cycles;c.samples=int(arg('spp',16));c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='FAST';c.denoising_quality='BALANCED';c.max_bounces=3;c.diffuse_bounces=2;c.glossy_bounces=2;c.sample_clamp_indirect=3;c.caustics_reflective=c.caustics_refractive=False;c.seed=3;sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=int(arg('scale',100));sc.view_settings.view_transform='Khronos PBR Neutral';sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=15;sc.frame_start,sc.frame_end=1,N
if PLATE:
    mood(PLATE);key_l.hide_render=rim_l.hide_render=True;cam.location=(0,-10,3);cam.rotation_euler=(math.pi/2,0,0);cd.sensor_fit='AUTO';cd.angle=2*math.atan(17/18);cd.shift_y=(17-6)/34;sc.render.resolution_x=sc.render.resolution_y=2600;sc.render.resolution_percentage=100;c.samples=24;sc.render.filepath=HERE+f'/plate_{PLATE}.png';bpy.ops.render.render(write_still=True);sys.exit()
exec(open(H_+'/act.py').read())
