"""Blocky toy kit for Blender: materials, mesh helpers and the presenter."""
import bpy,bmesh,math,random,json,sys,os,time
from mathutils import Vector as V,Euler,Matrix
from acting import *
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;col=sc.collection
# ---------------- materials ----------------
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)];return [x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(c,rough=.5,metal=0,bump=0,scale=60,emit=0,coat=0,kind='noise',c2=None,sss=0):
    m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF'];L=n.links.new
    b.inputs['Base Color'].default_value=lin(c);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.15
    if emit:b.inputs['Emission Color'].default_value=lin(c);b.inputs['Emission Strength'].default_value=emit
    if bump or c2:
        tc=n.nodes.new('ShaderNodeTexCoord');co=tc.outputs['Object']
        if kind=='noise':
            t=n.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=4;L(co,t.inputs['Vector']);h=t.outputs[0]
        elif kind=='knit':
            t=n.nodes.new('ShaderNodeTexWave');t.wave_type='BANDS';t.bands_direction='Z';t.inputs['Scale'].default_value=scale;t.inputs['Distortion'].default_value=.6;t.inputs['Detail Scale'].default_value=3;L(co,t.inputs['Vector']);h=t.outputs[1]
        elif kind=='rib':
            t=n.nodes.new('ShaderNodeTexWave');t.wave_type='BANDS';t.bands_direction='X';t.inputs['Scale'].default_value=scale;L(co,t.inputs['Vector']);h=t.outputs[1]
        elif kind=='wood':
            mp=n.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.35,4,4);L(co,mp.inputs['Vector']);t=n.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=2;t.inputs['Distortion'].default_value=1.2;L(mp.outputs[0],t.inputs['Vector']);h=t.outputs[0]
        if c2:
            r=n.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[1].position=.64;r.color_ramp.elements[0].color=lin(c2);r.color_ramp.elements[1].color=lin(c);L(h,r.inputs[0]);L(r.outputs[0],b.inputs['Base Color'])
        if bump:
            u=n.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.02;L(h,u.inputs['Height']);L(u.outputs[0],b.inputs['Normal'])
    return m
def brickmat(a,b_,mortar,sx=.5,sy=.22,axis='XZ',bump=.6,rough=.85,off=.5):
    m=bpy.data.materials.new('brick');m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF'];L=n.links.new;b.inputs['Roughness'].default_value=rough
    tc=n.nodes.new('ShaderNodeTexCoord');s=n.nodes.new('ShaderNodeSeparateXYZ');c=n.nodes.new('ShaderNodeCombineXYZ');L(tc.outputs['Object'],s.inputs[0]);L(s.outputs[axis[0]],c.inputs[0]);L(s.outputs[axis[1]],c.inputs[1])
    t=n.nodes.new('ShaderNodeTexBrick');L(c.outputs[0],t.inputs['Vector']);t.offset=off
    for k,v in(('Color1',lin(a)),('Color2',lin(b_)),('Mortar',lin(mortar)),('Scale',1),('Mortar Size',.018),('Mortar Smooth',.25),('Brick Width',sx),('Row Height',sy)):t.inputs[k].default_value=v
    no=n.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=9;no.inputs['Detail'].default_value=5;L(tc.outputs['Object'],no.inputs['Vector'])
    mx=n.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.35;L(t.outputs['Color'],mx.inputs[6]);L(no.outputs[0],mx.inputs[7]);L(mx.outputs[2],b.inputs['Base Color'])
    u=n.nodes.new('ShaderNodeBump');u.invert=True;u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.03;L(t.outputs['Fac'],u.inputs['Height']);L(u.outputs[0],b.inputs['Normal']);return m
# ---------------- mesh helpers ----------------
def obj(me,m,parent=None,loc=(0,0,0),rot=(0,0,0),smooth=True):
    o=bpy.data.objects.new('o',me);col.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=parent
    if m:o.data.materials.append(m)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return o
def box(w,d,h,m,parent=None,loc=(0,0,0),r=.05,seg=4,rot=(0,0,0),taper=1):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        k=taper if v.co.z<0 else 1;v.co=V((v.co.x*w*k,v.co.y*d*k,v.co.z*h))
    r=min(r,w/2.02,d/2.02,h/2.02)
    if r>0:bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=r,segments=seg,profile=.5,affect='EDGES')
    me=bpy.data.meshes.new('b');bm.to_mesh(me);bm.free();o=obj(me,m,parent,loc,rot);md=o.modifiers.new('wn','WEIGHTED_NORMAL');md.keep_sharp=False;return o
def lathe(P,m,parent=None,loc=(0,0,0),rot=(0,0,0),n=48,reed=0):
    bm=bmesh.new();R=[]
    for r,z in P:
        R.append([bm.verts.new((r*(1-(reed if r>.98*max(p[0] for p in P) and i%2 else 0))*math.cos(2*math.pi*i/n),r*(1-(reed if r>.98*max(p[0] for p in P) and i%2 else 0))*math.sin(2*math.pi*i/n),z)) for i in range(n)])
    for a,b in zip(R,R[1:]):
        for i in range(n):bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bm.faces.new(R[0][::-1]);bm.faces.new(R[-1]);me=bpy.data.meshes.new('l');bm.to_mesh(me);bm.free();o=obj(me,m,parent,loc,rot)
    md=o.modifiers.new('e','EDGE_SPLIT');md.split_angle=math.radians(38);return o
def tube(P,r,m,parent=None,loc=(0,0,0),cyc=False):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=5;c.use_fill_caps=True;s=c.splines.new('NURBS');s.points.add(len(P)-1);s.use_endpoint_u=True;s.order_u=3;s.use_cyclic_u=cyc
    for q,p in zip(s.points,P):q.co=(*p,1)
    o=bpy.data.objects.new('t',c);col.objects.link(o);o.parent=parent;o.location=loc;c.materials.append(m);return o
def blob(r,m,parent=None,loc=(0,0,0),amp=.12,seed=0,sub=3,sq=(1,1,1)):
    from mathutils import noise
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    for v in bm.verts:
        k=1+amp*noise.noise(v.co*2.2+V((seed*3.1,0,0)));v.co=V((v.co.x*sq[0],v.co.y*sq[1],v.co.z*sq[2]))*k*r
    me=bpy.data.meshes.new('bl');bm.to_mesh(me);bm.free();return obj(me,m,parent,loc)
def empty(parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new('e',None);col.objects.link(o);o.parent=parent;o.location=loc;return o
FONT=bpy.data.fonts.load(HERE+'/Lilita.ttf')
def text(s,size,m,parent=None,loc=(0,0,0),rot=(math.pi/2,0,0),ext=.05,bev=.02):
    c=bpy.data.curves.new('x','FONT');c.body=s;c.font=FONT;c.size=size;c.extrude=ext;c.bevel_depth=bev;c.bevel_resolution=3;c.align_x='CENTER';c.align_y='CENTER';o=bpy.data.objects.new('x',c);col.objects.link(o);c.materials.append(m);o.parent=parent;o.location=loc;o.rotation_euler=rot;return o
R=random.Random(4)
# ---------------- people ----------------
CREAM=mat('#FFF1D6',.7);DARK=mat('#23273A',.45);TEAL=mat('#19C3B2',.28,coat=.6);GLOW=mat('#8CFFF0',.3,emit=2.2)
def headmat(skin,img,off=(0,0,0),seq=True):
    hm=bpy.data.materials.new('head');hm.use_nodes=True;nt=hm.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.45;b.inputs['Coat Weight'].default_value=.1;L=nt.links.new;FS=1.68
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');cb=nt.nodes.new('ShaderNodeCombineXYZ');L(tc.outputs['Object'],sp.inputs[0])
    def ma(op,a,b2):
        q=nt.nodes.new('ShaderNodeMath');q.operation=op;L(a,q.inputs[0])
        if isinstance(b2,(int,float)):q.inputs[1].default_value=b2
        else:L(b2,q.inputs[1])
        return q.outputs[0]
    L(ma('ADD',ma('MULTIPLY',ma('SUBTRACT',sp.outputs[0],off[0]),1/FS),.5),cb.inputs[0]);L(ma('ADD',ma('MULTIPLY',ma('SUBTRACT',sp.outputs[2],off[2]),1/FS),.53),cb.inputs[1])
    im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(img);im.extension='CLIP';L(cb.outputs[0],im.inputs[0])
    if seq:im.image.source='SEQUENCE';im.image_user.frame_duration=N;im.image_user.frame_start=1;im.image_user.use_auto_refresh=True
    ge=nt.nodes.new('ShaderNodeSeparateXYZ');L(tc.outputs['Normal'],ge.inputs[0]);mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=lin(skin);L(ma('MULTIPLY',im.outputs[1],ma('LESS_THAN',ge.outputs[1],-.15)),mx.inputs[0]);L(im.outputs[0],mx.inputs[7]);L(mx.outputs[2],b.inputs['Base Color']);return hm
HW,HD,HH=1.36,1.2,1.24;X_,Y_=HW/2+.05,HD/2+.05
def person_rig(face,skin,top,top2,legs,hair,style,shoes='#FFF1D6',lite=False):
    Rr=random.Random(4);SK=mat(skin,.48);H1=mat(top,.86,bump=0 if lite else .35,scale=11,kind='knit');H2=mat(top2,.86);NV=mat(legs,.85);HR=mat(hair,.42,bump=0 if lite else .35,scale=5,kind='rib',coat=.25);SH=mat(shoes,.6);sg=2 if lite else 5
    r={};man=r['man']=empty();bod=r['bod']=empty(man,(0,0,1.05));tor=r['tor']=empty(bod);head=r['head']=empty(tor,(0,0,1.62))
    box(1.42,.78,1.5,H1,tor,(0,0,.86),.13,sg);box(1.46,.82,.2,H2,tor,(0,0,.12),.08,sg)
    if style in('swept','cap'): # hoodie details
        box(.86,.1,.42,H1,tor,(0,-.41,.42),.05,sg)
        if not lite:
            for s in(-1,1):tube([(s*.13,-.36,1.5),(s*.15,-.44,1.35),(s*.14,-.44,1.12),(s*.15,-.43,.98)],.025,CREAM,tor);box(.07,.07,.12,CREAM,tor,(s*.15,-.44,.93),.02)
        tube([(.56*math.cos(a),.42*math.sin(a)+.02,1.6+.05*math.sin(a)) for a in[2*math.pi*k/18 for k in range(18)]],.15,H1,tor,cyc=True)
    if style=='swept' and not lite:
        P=[(.02,.2),(-.13,-.02),(-.02,-.02),(-.05,-.2),(.13,.05),(.02,.05),(.09,.2)];bm=bmesh.new();f=bm.faces.new([bm.verts.new((x*1.05,0,z*1.05)) for x,z in P]);e=bmesh.ops.extrude_face_region(bm,geom=[f]);bmesh.ops.translate(bm,verts=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,.05,0));bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new('z');bm.to_mesh(me);bm.free();obj(me,mat('#FFD23F',.35,coat=.4),tor,(.42,-.42,1.16),smooth=False)
    if style=='beanie': # chunky roll-neck and a stripe
        tube([(.5*math.cos(a),.36*math.sin(a)+.02,1.62) for a in[2*math.pi*k/18 for k in range(18)]],.15,H2,tor,cyc=True);box(1.44,.8,.24,H2,tor,(0,0,.98),.06,sg)
    if style=='cowboy': # waistcoat, bandana
        for s in(-1,1):box(.5,.1,1.2,H2,tor,(s*.44,-.4,.85),.05,sg)
        tube([(.5*math.cos(a),.36*math.sin(a),1.6) for a in[2*math.pi*k/14 for k in range(14)]],.12,mat('#E5322D',.7),tor,cyc=True);box(.3,.1,.3,mat('#E5322D',.7),tor,(0,-.46,1.42),.03,rot=(0,rad_(45),0));lathe([(.001,0),(.13,0),(.13,.04),(.001,.04)],mat('#FFC02E',.25,metal=.85),tor,(-.44,-.46,1.12),(math.pi/2,0,0),n=16)
    if style=='bun': # pearls
        for k in range(9):a=math.pi*(1.08+.84*k/8);blob(.075,mat('#FFFDF5',.2,coat=1),tor,(.52*math.cos(a),.42*math.sin(a)-.03,1.5-.12*math.sin(math.pi*k/8)),amp=0,sub=2)
    r['arm']={};r['leg']={}
    for s,n in((-1,'r'),(1,'l')):
        a=empty(tor,(s*1.04,0,1.42));r['arm'][n]=a;box(.6,.62,1.12,H1,a,(0,0,-.42),.12,sg);box(.64,.66,.17,H2,a,(0,0,-1.0),.07,sg);box(.53,.55,.34,SK,a,(0,0,-1.22),.12,sg)
        a=empty(man,(s*.36,0,1.05));r['leg'][n]=a;box(.66,.7,1.0,NV,a,(0,0,-.5),.09,sg);box(.7,.86,.3,SH,a,(0,-.06,-.9),.1,sg)
    r['hd']=box(HW,HD,HH,headmat(skin,HERE+f'/faces/{face}/f0001.png') if not lite else None,head,(0,0,HH/2+.02),.34,4 if lite else 10)
    he=empty(head,(0,0,.02));tuft=r['tuft']=empty(he,(0,.05,1.5));hp=r['hp']=empty(head,(0,.05,.02))
    def lock(p0,p1,p2,w,th,par=he,mm=None):
        p0,p1,p2=V(p0),V(p1),V(p2);bm=bmesh.new();rings=[];n=5 if lite else 9;m_=6 if lite else 10
        for i in range(n+1):
            t=i/n;p=p0*(1-t)**2+p1*2*t*(1-t)+p2*t*t;d=((p1-p0)*(1-t)+(p2-p1)*t).normalized();out=(p-V((0,0,.6))).normalized();sd=d.cross(out).normalized();nr=sd.cross(d).normalized();k=(math.sin(math.pi*min(1,(t*.72+.22)))**.8 if t<1 else 0)*(1-t**5)
            rings.append([bm.verts.new(p+sd*math.cos(a)*w*k+nr*math.sin(a)*th*k*(1 if math.sin(a)>0 else .4)) for a in[2*math.pi*j/m_ for j in range(m_)]] if i<n else [bm.verts.new(p)])
        for a,b2 in zip(rings,rings[1:]):
            for j in range(m_):bm.faces.new((a[j],a[(j+1)%m_],b2[(j+1)%m_],b2[j]) if len(b2)>1 else (a[j],a[(j+1)%m_],b2[0]))
        bm.faces.new(rings[0][::-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);me=bpy.data.meshes.new('h');bm.to_mesh(me);bm.free();o=obj(me,mm or HR,par)
        if not lite:o.modifiers.new('s','SUBSURF').render_levels=1
        return o
    X,Y=X_,Y_
    if style=='swept':
        box(HW+.1,HD+.1,.62,HR,he,(0,.03,1.06),.3,8);box(HW+.08,.62,1.0,HR,he,(0,.36,.72),.28,8)
        for i in range(9):u=i/8;x=-X*.92+u*X*1.84;j=Rr.uniform(-.04,.04);lock((x*.55+.14,-.12,1.40),(x*.95+.1,-Y-.16,1.36+j),(x-.16+j,-Y-.05,.90+.10*abs(u-.35)+j*1.2),.17,.085)
        for i in range(7):u=i/6;x=-X*.8+u*X*1.6;lock((x*.4-.05,.05,1.46),(x*.85,-.5,1.62+Rr.uniform(0,.08)),(x*1.05-.1,-Y-.13,1.16+Rr.uniform(-.03,.05)),.16,.09)
        for s in(-1,1):
            for i in range(5):y=-.5+i*.27;lock((s*.3,y*.5,1.42),(s*(X+.14),y,1.42),(s*(X+.05),y-.06,.78-.05*i+Rr.uniform(-.05,.05)),.17,.085)
        for i in range(7):a=i/7*2*math.pi;lock((.12*math.cos(a),.1+.1*math.sin(a),1.44),(.4*math.cos(a),.1+.35*math.sin(a),1.72),(.72*math.cos(a+.5),.1+.55*math.sin(a+.5),1.5+Rr.uniform(0,.1)),.17,.1)
        for x,z_,w in((-.02,.46,.1),(.16,.36,.08),(-.16,.3,.08)):lock((0,0,-.08),(x*.3,.02,z_*.8),(x*1.9,-.12,z_),w,.07,tuft)
        tube([((X+.13)*math.cos(a),0,.72+(1.09)*math.sin(a)) for a in[math.pi*k/16 for k in range(17)]],.075,DARK,hp)
        for s in(-1,1):q=(0,s*math.pi/2,0);lathe([(.001,0),(.27,0),(.31,.04),(.31,.17),(.26,.22),(.001,.22)],TEAL,hp,(s*X,-.02,.62),q);lathe([(.17,.205),(.215,.205),(.215,.235),(.17,.235)],GLOW,hp,(s*X,-.02,.62),q);lathe([(.001,-.05),(.25,-.05),(.29,0),(.29,.04),(.001,.04)],DARK,hp,(s*X,-.02,.62),q)
    if style=='beanie': # knitted hat with pompom, long hair swinging behind the shoulders
        K1=mat('#F7C948',.9,bump=.5,scale=14,kind='rib');K2=mat('#E8A92B',.9,bump=.5,scale=16,kind='rib');box(HW+.16,HD+.16,.74,K1,he,(0,.02,1.2),.42,8);box(HW+.24,HD+.24,.27,K2,he,(0,.01,.98),.11,5);blob(.26,CREAM,tuft,(0,.0,.18),amp=.5,sub=3)
        box(HW+.08,.5,1.0,HR,he,(0,.42,.6),.24,8)
        for s in(-1,1):
            for i in range(4):y=-.42+i*.26;lock((s*(X-.08),y,1.0),(s*(X+.16),y,.55),(s*(X+.02+.05*i),y-.02,-.42-.12*(i%3)),.17,.1)
        for i in range(7):u=i/6;x=-X*.86+u*X*1.72;lock((x*.9,-Y+.12,.98),(x*1.0,-Y-.10,.92),(x+(.10 if x>0 else -.10),-Y-.03,.70+.12*(1-abs(u-.5)*2)),.15,.07)
        for i in range(5):x=-.5+i*.25;lock((x,.55,1.0),(x*1.1,.86,.4),(x*1.1,.72,-.6),.18,.1)
    if style=='cap':
        CM=mat(top2,.6);box(HW+.1,.6,.8,HR,he,(0,.34,.8),.26,6);box(HW+.14,HD+.14,.62,CM,he,(0,.02,1.16),.36,8);box(1.15,.72,.1,CM,he,(0,-.86,.98),.05,4,rot=(rad_(8),0,0))
        for s in(-1,1):
            for i in range(3):lock((s*X*.96,-.35+i*.3,.98),(s*(X+.1),-.35+i*.3,.75),(s*(X+.0),-.38+i*.3,.5),.13,.07)
    if style=='cowboy':
        HT=mat('#8A5530',.75,scale=6,c2='#7A4826');box(HW+.06,.6,.8,HR,he,(0,.34,.72),.26,6);lathe([(.001,1.02),(.6,1.02),(1.14,1.08),(1.2,1.16),(1.12,1.13),(.72,1.1),(.66,1.5),(.5,1.72),(.25,1.66),(.001,1.62)],HT,he,(0,.04,0),n=36);lathe([(.69,1.12),(.715,1.12),(.7,1.26),(.67,1.26)],mat('#3A1F1A',.6),he,(0,.04,0),n=36)
        for s in(-1,1):lock((s*.02,-Y+.02,.40),(s*.3,-Y-.16,.46),(s*.56,-Y-.02,.30),.12,.1) # moustache
    if style=='bun':
        box(HW+.1,HD+.08,.6,HR,he,(0,.05,1.05),.3,8);box(HW+.08,.62,.9,HR,he,(0,.36,.74),.28,8);blob(.4,HR,tuft,(0,.08,.32),amp=.06);tube([(.3*math.cos(a),.08+.3*math.sin(a),.02) for a in[2*math.pi*k/14 for k in range(14)]],.05,mat('#FFC02E',.25,metal=.85),tuft,cyc=True)
        for i in range(8):u=i/7;x=-X*.9+u*X*1.8;lock((0,-.1,1.4),(x*.8,-Y-.12,1.3),(x*1.05,-Y+.0,.86+.12*(1-abs(u-.5)*2)),.17,.08)
        for s in(-1,1):blob(.09,mat('#7FE3F0',.15,coat=1),he,(s*(X+.05),-.1,.36),amp=0,sub=2)
    if style=='buzz':box(HW+.07,HD+.07,.5,HR,he,(0,.03,1.08),.3,4)
    if style=='mohawk':
        for i in range(7):lock((0,-.5+i*.18,1.2),(0,-.55+i*.2,1.6),(0,-.45+i*.22,1.95),.14,.12)
    return r
rad_=math.radians
def bake(r,skin,face_img): # one light mesh, for crowds
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();kids=[];stack=[r['man']]
    while stack:
        o=stack.pop();stack+=list(o.children)
        if o.type in('MESH','CURVE'):kids.append(o)
    off=r['hd'].matrix_world.translation.copy();hm=headmat(skin,face_img,off,False);bm=bmesh.new();mats=[]
    for o in kids:
        ev_=o.evaluated_get(dg);me=ev_.to_mesh();m=hm if o is r['hd'] else (o.data.materials[0] if o.data.materials else hm)
        if m not in mats:mats.append(m)
        n0=len(bm.faces);me.transform(o.matrix_world);bm.from_mesh(me);bm.faces.ensure_lookup_table();k=mats.index(m)
        for f in bm.faces[n0:]:f.material_index=k;f.smooth=True
        ev_.to_mesh_clear()
    me=bpy.data.meshes.new('extra');bm.to_mesh(me);bm.free()
    for m in mats:me.materials.append(m)
    for o in kids:bpy.data.objects.remove(o)
    return me
