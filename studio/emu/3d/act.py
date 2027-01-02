KEYF=[None];TOUCH={};OUT={}
def put(o,loc=None,rot=None,s=None):
    if loc is not None:o.location=loc
    if rot is not None:o.rotation_euler=rot
    if s is not None:o.scale=[max(.0001,x) for x in s] if hasattr(s,'__len__') else [max(.0001,s)]*3
    TOUCH[o.name]=o
    if KEYF[0] is not None:
        for q in('location','rotation_euler','scale'):o.keyframe_insert(q,frame=KEYF[0])
exec(open(H_+'/poses.py').read())
P['aim']=dict(l=(80,-20),r=(80,-20),b=(10,0,0),h=(0,0,0));P['run']=dict(l=(160,26),r=(160,26),b=(12,0,0),h=(-10,0,0));P['stand']=dict(l=(10,8),r=(10,8),b=(2,0,0),h=(2,0,0));P['eek']=dict(l=(66,-30),r=(66,-30),b=(-6,0,-6),h=(-4,-14,-6));P['pointy']=dict(l=(20,10),r=(84,6),b=(6,0,0),h=(0,0,0))
sh=lambda t,t0,k:k*spring(t,t0,70,9);view=lambda c_,l_,fov=43,ro=0,focus=None:OUT.update(c=V(c_),l=V(l_),fov=fov,ro=ro,focus=focus)
def bird(e,at,t,yaw=0,rate=2.6,amp=34,lean=0,neck=0,nod=6,size=1,ph=0,nyaw=0,nroll=0):
    w=(t*rate+ph)*2*math.pi;b=abs(math.sin(w))*.10*amp/34;put(e['r'],at,(0,0,rad(yaw)),size);put(e['b'],(0,0,b),(rad(lean),rad(3.5*math.sin(w)),rad(4*math.sin(w))))
    put(e['n'],(0,-.85,2.35),(rad(neck-lean*.8+nod*math.sin(2*w+.6)),rad(nroll),rad(nyaw-4*math.sin(w))))
    for s,(h,k) in zip((0,math.pi),e['l']):put(h,None,(rad(-amp*math.sin(w+s)-4),0,0));put(k,None,(rad(8+amp*1.3*max(0,math.cos(w+s))),0,0))
def poofs(i0,n,t,t0,at,r=.8,d=.5,sz=1,up=.8):
    u=(t-t0)/d
    if 0<=u<1:
        for i in range(n):a=i*2.4+i0;put(puffs[(i0+i)%70],(at[0]+math.cos(a)*r*u**.5,at[1]+math.sin(a)*r*.6*u**.5,at[2]+up*u*(.5+.3*(i%3))),(u,a,0),sz*math.sin(math.pi*u**.5)*(.6+.22*(i%3)))
def trail(i0,n,t,t0,path,every=.05,d=.45,sz=.9): # dust kicked up along a moving path
    for j in range(n):
        m=int((t-t0)/every)-j
        if m<0:continue
        b=t0+m*every;u=(t-b)/d
        if 0<=u<1:p=path(b);put(puffs[i0+m%n],(p[0]+.5*math.sin(m*2.7),p[1]+.4,.15+.9*u),(m,u,0),sz*math.sin(math.pi*min(1,u+.12))*(.8+.3*(m%3)))
FL=[(x,y) for y,r in((1.9,(-1.5,1.5)),(3.4,(-2.7,0,2.7)),(5.0,(-3.9,-1.3,1.3,3.9)),(6.5,(-5.2,-2.6,0,2.6,5.2))) for x in r]
def sa(t,l,d): # the army arrives
    v=2.1;y=-v*t
    bird(BOSS,(0,-1.2+y,0),t,rate=1.9,amp=30,neck=3,nod=5,size=1.06)
    for i,(x,q) in enumerate(FL):bird(COOL[i],(x+.15*math.sin(i*5),q-1.2+y,0),t,rate=1.9,amp=30,ph=(i*.37)%1,neck=3*math.sin(i),yaw=4*math.sin(i*3),size=.95+.07*math.sin(i*7))
    trail(0,24,t,-.6,lambda b:(2.6*math.sin(b*40),.6-v*b,0),.04,.7,1.0)
    u=l/d;view((.55-.5*u,-8.6+y*.92,1.25),(0,-1.0+y,2.75),45,rad(-2+2*u),(0,-2.4+y,3))
def sb(t,l,d): # full auto; the boss keeps walking
    by=-.5-2.0*l;k=int(t*30);fire=l>.03;on_=fire and k%3!=2
    bird(BOSS,(-1.25,by,0),t,rate=2.0,amp=30,neck=2,nod=6,yaw=6,size=1.02,nyaw=-4+34*cl((l-.42)/.12))
    put(wall,(1.0,2.0,0),(0,0,0),1);rc=.10*(k%2)*fire;put(gun,(.72,3.0,0),(0,0,rad(4*math.sin(l*16))),1);put(brl,(0,rc,1.62),(rad(1.5*(k%2)),0,0));put(pan,None,(0,0,-l*9))
    fs=(1.0+.45*(k%3))*on_;put(FS,(0,-.1,0),(0,k*1.3,0),fs)
    person(t,'host',(.72,4.55+rc*.5,0),[(0,'aim'),(C['b']+.46,'shock2')],wob=3*fire,d=.1);person(t,'mate',(2.42,4.5,0),[(0,'pointy'),(C['b']+.32,'shock')],yaw=-6,d=.1)
    for i in range(7): # tracers fly past the camera and past the boss
        q=(l*3.4+i/7)%1
        if fire:put(tr[i],(.72+(-.2+[-2.5,.9,-1.2,1.4,-3.0,.3,1.9][i])*q,.9-11*q,1.66+[.5,-.9,1.6,-.4,.9,-1.2,1.1][i]*q),(rad([3,-5,8,-2,5,-6,6][i]),0,rad(-[-13,5,-6,7,-15,2,10][i])),1)
    for i in range(6):t0=C['b']+.08+i*.13;poofs(i*9,8,t,t0,([-2.2,.3,-2.0,.9,-2.3,.4][i],[-.5,-1.2,-2.0,-2.4,-3.0,-3.4][i],.05),.55,.4,.62,1.5)
    view((.45,-11.4+1.0*l,2.35),(.12,0,2.62),43,sh(t,C['b'],.02)+.004*((k%2)*2-1)*fire,(-1,by-1,3))
def sc_(t,l,d): # and the birds win
    v=8.5;y=3.2-v*l;g=9*l
    for who,x,o,ph in(('host',-1.12,0,0),('mate',1.16,.6,.5)):
        w=(t*3.6+ph)*2*math.pi;person(t,who,(x+.12*math.sin(w),y+o,.28*abs(math.sin(w))),[(0,'run')],wob=16,yaw=5*math.sin(w),size=.84);r=CAST[who]
        for n_,s in(('l',0),('r',math.pi)):put(r['leg'][n_],None,(rad(-58*math.sin(w+s)),0,0))
    for i in range(15):x,q=FL[i%14] if i<14 else (0,8);bird(MAD[i],(x*1.15+.2*math.sin(i*5),y+q*1.25+1.3,.1*abs(math.sin(t*20+i))),t,rate=3.9,amp=52,lean=14,neck=6,nod=4.5,ph=(i*.37)%1,size=1.5)
    bird(BOSS,(.02,y+2.7,0),t,rate=3.9,amp=52,lean=10,neck=4,nod=4,size=1.62)
    trail(0,60,t,C['c']-.5,lambda b:(3.4*math.sin(b*57),y*0+3.2-v*(b-C['c'])+1.2,0),.012,.5,1.15)
    for i,o in enumerate(fth):q=random.Random(i);u=(l*1.5+q.random())%1;put(o,(q.uniform(-2.6,2.6)+.3*math.sin(u*9+i),y-1+6*u,1.2+3.4*q.random()+.6*u),(u*9+i,u*7,i),.9)
    view((.1+.1*math.sin(t*33),y-10.2,3.4+.08*math.sin(t*41)),(.03,y+.8,3.05),46,.02*math.sin(t*29),(0,y,2.6))
def sd(t,l,d): # oh wait
    e=C['d'];person(t,'host',(-.72,0,0),[(0,'stand'),(W8+.34,'eek')],d=.12);u=back(cl((t-W8-.02)/.26))
    bird(BOSS,(1.55+2.9*(1-u),.1,0),t,rate=.01,amp=0,yaw=-34*u,neck=10*u,nod=0,nroll=-5*u,size=1.0,nyaw=-22*cl((t-W8-.3)/.12))
    for i,x in enumerate((-2.9,-1.5,3.0)):bird(COOL[i],(x,4.4,0),t,rate=.3,amp=0,ph=i*.3,neck=3,nod=3)
    view((.1,-10.6+1.1*l,3.1),(.16,0,2.95),36,0,(-.3,-.6,3))
FN=dict(a=sa,b=sb,c=sc_,d=sd);SUN=[q for q in col.objects if q.type=='LIGHT' and q.data.type=='SUN'][0];SUN.data.color=lin('#FFDDAE')[:3];SUN.data.energy=3.9
def anim(t,k,t0,t1):
    TOUCH0=dict(TOUCH);TOUCH.clear();FN[k](t,t-t0,t1-t0)
    for o in ROOTS:
        if o.name not in TOUCH:put(o,FAR)
    c_,l_=OUT['c'],OUT['l'];q=(l_-c_).to_track_quat('-Z','Y');cam.rotation_mode='XYZ';put(cam,c_,(q.to_matrix()@Matrix.Rotation(OUT['ro'],3,'Z')).to_euler());cd.angle=rad(OUT['fov']);f=V(OUT['focus']);cd.dof.focus_distance=max(2,(c_-f).length);put(rig,(l_.x,l_.y,min(0,l_.z-2.6)))
cd.dof.use_dof=True;cd.dof.aperture_fstop=1.5;sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.38
B_=[(k,t0,(SHOTS[i+1][1] if i+1<len(SHOTS) else DUR)) for i,(k,t0) in enumerate(SHOTS)]
def shot(f):t=(f-1)/FPS;return t,max((b for b in B_ if b[1]<=t+1e-6),key=lambda b:b[1])
LAST=[]
def setf(f):
    t,(k,t0,t1)=shot(f);cd.dof.aperture_fstop=3.2 if k=='c' else 1.5;sc.render.motion_blur_shutter=.26 if k=='c' else .38
    for o in LAST:o.animation_data_clear()
    for q in(-.2,.2):KEYF[0]=f+q;anim(min(t1-1e-4,max(t0,t+q/FPS)),k,t0,t1)
    KEYF[0]=None;LAST[:]=list(TOUCH.values());sc.frame_set(f)
Fs=[int(float(x)*FPS+.001)+1 for x in arg('still','').split(',')] if '--still' in sys.argv else list(range(1,N+1))
Fs=[f for f in Fs if shot(f)[1][0] not in FLAT][int(arg('off',0))::int(arg('mod',1))];out=arg('out',HERE+'/frames');os.makedirs(out,exist_ok=True);T0=time.time();n_=0
import subprocess
def todo(): # with QUEUE set, several machines share the frames: each takes the next 8 when it is free
    q=os.environ.get('QUEUE')
    if not q or '--still' in sys.argv:yield from Fs;return
    while True:
        k=int(subprocess.run(['bash',HERE+'/../next.sh',q],capture_output=True,text=True,check=True).stdout)
        if k*8>=len(Fs):return
        yield from Fs[k*8:k*8+8]
for f in todo():
    p=f'{out}/{f:04d}.png'
    if os.path.exists(p) and '--still' not in sys.argv:continue
    setf(f);sc.render.filepath=f'{out}/tmp_{f}.png';bpy.ops.render.render(write_still=True);os.replace(f'{out}/tmp_{f}.png',p);n_+=1;print('FRAME',f,'avg',round((time.time()-T0)/n_,2),flush=True)
