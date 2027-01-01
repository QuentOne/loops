FAR=V((0,0,-400));rad=math.radians;cl=lambda x,a=0,b=1:max(a,min(b,x));io=lambda x:4*x**3 if x<.5 else 1-(2-2*x)**3/2;back=lambda x:1+2.7*(x-1)**3+1.7*(x-1)**2;lerp=lambda a,b,u:a+(b-a)*u
def key(t,K):
    if t<=K[0][0]:return K[0][1]
    for a,b in zip(K,K[1:]):
        if t<b[0]:
            u=cl((t-a[0])/max(1e-6,b[0]-a[0]));e=b[2] if len(b)>2 else 'io';u={'b':back,'io':io,'in':lambda x:x*x,'o':lambda x:1-(1-x)**3,'l':lambda x:x}[e](u);return [p+(q-p)*u for p,q in zip(a[1],b[1])] if hasattr(a[1],'__len__') else a[1]+(b[1]-a[1])*u
    return K[-1][1]
spring=lambda t,t0,f=17,d=7:math.exp(-(t-t0)*d)*math.sin((t-t0)*f) if t>t0 else 0
pop=lambda t,t0,d=.2:0 if t<t0 else back(cl((t-t0)/d))
# ================= materials shared by sets =================
WOOD=mat('#C98A4B',.55,scale=3,kind='wood',c2='#8E5427');WOOD2=mat('#8F552B',.6,scale=3,kind='wood',c2='#5F3518');GOLD=mat('#FFC02E',.24,metal=.85);GOLD2=mat('#E89A12',.3,metal=.8);WHITE=mat('#FFFDF5',.55);RED=mat('#E5322D',.35,coat=.5);RED2=mat('#B51E1E',.4);GREEN=mat('#1FB865',.35,coat=.5);GREEN2=mat('#12904B',.4);LET=mat('#FFFFFF',.35,emit=.25);PINK=mat('#FF2E74',.4,emit=.9);PUFF=mat('#FFF6E6',.9);GRASS=mat('#7CCB4E',.9,scale=26,c2='#57A83A');STEEL=mat('#5B6478',.35,metal=.6);DARKR=mat('#3A1F1A',.9)
X=dict(table=0,bed=60,fjord=120,pod=180,arena=280,london=400)
FELT=mat('#1E8A55',.95,scale=30,c2='#1A7C4C');PAPER=mat('#FFE066',.8);INK_=mat('#3A2A20',.8);CARD=mat('#FFFDF7',.45,coat=.2);SRED=mat('#E5322D',.5);SBLK=mat('#23273A',.5);LEATHER=mat('#6B3A22',.4,coat=.3);PLUM=mat('#4B2A63',.9);PLUM2=mat('#5D3879',.85);BLUE=mat('#2F6FE0',.35,coat=.5);BLUE2=mat('#2356B5',.4);SNOW=mat('#FFFFFF',.8)
# ================= outdoor background pictures =================
def plate(name,at,flip=1,y=8):
    m=bpy.data.materials.get('pl_'+name)
    if not m:
        m=bpy.data.materials.new('pl_'+name);m.use_nodes=True;n=m.node_tree;n.nodes.clear();e=n.nodes.new('ShaderNodeEmission');im=n.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(HERE+f'/plate_{name}.png');n.links.new(im.outputs[0],e.inputs[0]);n.links.new(e.outputs[0],n.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    W=34;bm=bmesh.new();z0,z1=3-6,3-6+W;f=bm.faces.new([bm.verts.new(p) for p in((-W/2*flip,y,z0),(W/2*flip,y,z0),(W/2*flip,y,z1),(-W/2*flip,y,z1))]);uv=bm.loops.layers.uv.new()
    for l,u in zip(f.loops,((0,0),(1,0),(1,1),(0,1))):l[uv].uv=u
    me=bpy.data.meshes.new('p');bm.to_mesh(me);bm.free();o=obj(me,m,None,(at,0,0),smooth=False);o.visible_diffuse=False;o.visible_shadow=False;return o
def tree(x,y,s,seed=0,z=0,c='#5DBB48'):
    e=empty(loc=(x,y,z));e.scale=(s,)*3;lathe([(.22,0),(.16,.3),(.13,1.6),(.1,1.9)],mat('#8A5A35',.8),e,n=14);m1,m2=mat(c,.85,bump=.9,scale=14,c2='#4AA53C'),mat('#7BD25C',.85,bump=.9,scale=14,c2='#5DBB48')
    for i,(a,b,q,r) in enumerate(((0,0,2.5,.95),(-.6,.1,2.2,.68),(.62,-.1,2.25,.7),(.1,-.35,3.05,.66),(-.25,-.5,2.1,.55))):blob(r,m2 if i in(3,1) else m1,e,(a,b,q),amp=.3,seed=i+seed)
def clouds(L):
    CL=mat('#FFFFFF',1,emit=.25)
    for x,y,z,s in L:
        for i,(a,q,r) in enumerate(((0,0,1),(-1,-.15,.7),(1.05,-.2,.75),(.45,.45,.7),(-1.7,-.3,.45),(1.8,-.35,.45))):blob(r*s,CL,None,(x+a*s,y,z+q*s),amp=.12,seed=i,sq=(1.1,.8,.8))

def poly(P,h,m,parent=None,loc=(0,0,0),rot=(math.pi/2,0,0)):
    bm=bmesh.new();f=bm.faces.new([bm.verts.new((x,y,0)) for x,y in P]);e=bmesh.ops.extrude_face_region(bm,geom=[f]);bmesh.ops.translate(bm,verts=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,0,h));bmesh.ops.triangulate(bm,faces=[g for g in bm.faces if len(g.verts)>4]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new('q');bm.to_mesh(me);bm.free();return obj(me,m,parent,loc,rot,smooth=False)
HEART=[(.0625*16*math.sin(a)**3/2,.0625*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))/2) for a in[2*math.pi*k/40 for k in range(40)]]
def suit(s,z_,m,parent=None,loc=(0,0,0),h=.03):
    e=empty(parent,loc);S_=lambda P:[(x*z_,y*z_) for x,y in P]
    if s=='h':poly(S_(HEART),h,m,e)
    if s=='d':poly(S_([(0,.58),(.4,0),(0,-.58),(-.4,0)]),h,m,e)
    if s=='s':poly(S_([(x,-y+.02) for x,y in HEART])[::-1],h,m,e);poly(S_([(0,-.05),(.2,-.56),(-.2,-.56)]),h,m,e)
    if s=='c':
        for x,y in((0,.24),(.27,-.1),(-.27,-.1)):poly(S_([(x+.25*math.cos(a),y+.25*math.sin(a)) for a in[2*math.pi*k/20 for k in range(20)]]),h*(1+.01*x),m,e)
        poly(S_([(0,.1),(.2,-.56),(-.2,-.56)]),h*.98,m,e)
    return e
def card(rank,s,w_=.95): # face towards the camera, red patterned back
    e=empty(loc=FAR);h=w_*1.4;box(w_,.03,h,CARD,e,r=.012,seg=2);m=SRED if s in'hd' else SBLK
    text(rank,w_*.5,m,e,(-w_*.0,-.02,h*.24),ext=.004,bev=.002);suit(s,w_*.52,m,e,(0,-.014,-h*.18),.006)
    box(w_*.86,.012,h*.88,RED,e,(0,.018,0),0);box(w_*.72,.012,h*.76,RED2,e,(0,.024,0),0);poly([(0,h*.26),(w_*.24,0),(0,-h*.26),(-w_*.24,0)],.012,CARD,e,(0,.032,0),(-math.pi/2,0,0));return e
