KEYF=[None];TOUCH={};OUT={}
def put(o,loc=None,rot=None,s=None):
    if loc is not None:o.location=loc
    if rot is not None:o.rotation_euler=rot
    if s is not None:o.scale=[max(.0001,x) for x in s] if hasattr(s,'__len__') else [max(.0001,s)]*3
    TOUCH[o.name]=o
    if KEYF[0] is not None:
        for q in('location','rotation_euler','scale'):o.keyframe_insert(q,frame=KEYF[0])
exec(open(H_+'/poses.py').read())
P['aaah']=dict(l=(158,24),r=(150,30),b=(-6,0,0),h=(-10,0,0),g=(22,-22));P['tremble']=dict(l=(76,-24),r=(76,-24),b=(3,0,0),h=(-9,0,-4));P['glance']=dict(l=(10,4),r=(30,20),b=(0,4,0),h=(-4,15,4));P['rideW']=dict(l=(150,26),r=(6,0),b=(-3,0,0),h=(-6,0,0),g=(82,82));P['sit']=dict(l=(30,10),r=(6,0),b=(6,0,0),h=(0,0,0),g=(82,82));P['sitW']=dict(l=(150,26),r=(150,26),b=(-4,0,0),h=(-8,0,0),g=(82,82));P['hug']=dict(l=(74,-28),r=(74,-28),b=(6,0,0),h=(-9,0,0),g=(82,82));P['rideA']=dict(l=(10,4),r=(150,34),b=(-3,0,0),h=(-5,0,0));P['rideB']=dict(l=(10,4),r=(30,20),b=(0,0,0),h=(0,0,0));P['boast']=dict(l=(12,8),r=(96,-16),b=(-6,0,0),h=(-8,0,4));P['stroll']=dict(l=(10,8),r=(10,8),b=(3,0,0),h=(0,0,0));P['balance']=dict(l=(70,60),r=(70,60),b=(0,0,4),h=(0,0,-4));P['stand']=dict(l=(10,8),r=(10,8),b=(1,0,0),h=(0,0,0));P['look']=dict(l=(34,20),r=(34,20),b=(24,0,0),h=(26,0,0))
view=lambda c_,l_,fov=43,ro=0,focus=None,fs=1.8,k=1:OUT.update(c=V(c_),l=V(l_),fov=fov,ro=ro,focus=focus or l_,fs=fs,k=k)
def grow(t,s,K): # one springy spurt per time in K
    for t0,s1 in K:s=lerp(s,s1,back(cl((t-t0)/.2))) if t>t0 else s
    return s
jolt=lambda t,T,k=.02:sum(k*spring(t,q,60,10) for q in T)
def legs(who,t,rate,amp,ph=0):
    w=(t*rate+ph)*2*math.pi;r=CAST[who]
    for n_,s in(('l',0),('r',math.pi)):put(r['leg'][n_],None,(rad(-amp*math.sin(w+s)),0,0))
    return abs(math.sin(w))
def poofs(i0,n,t,t0,at,r=.8,d=.5,sz=1,up=.8):
    u=(t-t0)/d
    if 0<=u<1:
        for i in range(n):a=i*2.4+i0;put(puffs[(i0+i)%44],(at[0]+math.cos(a)*r*u**.5,at[1]+math.sin(a)*r*.6*u**.5,at[2]+up*u*(.5+.3*(i%3))),(u,a,0),sz*math.sin(math.pi*u**.5)*(.6+.22*(i%3)))
def ride(t,at,s,K,gs=.62):person(t,'girl',(at[0]+1.16*s,at[1]+.02*s,at[2]+2.70*s-1.05*gs),K,size=gs,d=.12) # sits on Milo's left shoulder
def cable(x,y,z0,z1):put(rope,(x,y,z0),(0,0,0),(1,1,max(.01,z1-z0)))
def splash(t,t0,at,n=26,v=5):
    u=t-t0
    if 0<u<.8:
        for i in range(n):Q=random.Random(i);a=Q.uniform(0,6.28);q=Q.uniform(.3,1)*v*.35;put(drops[i],(at[0]+math.cos(a)*q*u,at[1]+math.sin(a)*q*u*.6,at[2]+Q.uniform(.6,1)*v*u-7*u*u),None,1-u)
def sa(t,l,d): # every lie makes you taller
    s=grow(t,.62,((GA[0],.95),(GA[1],1.45),(GA[2],2.35)));person(t,'cow',(.5-.3*cl((t-GA[1])/.3),0,0),[(0,'proud'),(GA[0],'boast'),(GA[1],'shrug'),(GA[2],'cheer')],size=s,tilt=(0,2*math.sin(t*3)))
    person(t,'milo',(-1.2-1.25*cl((t-GA[2]+.05)/.3),-1.2-1.6*cl((t-GA[2]+.05)/.3),0),[(0,'stand'),(GA[1],'up'),(GA[2],'shock2')],yaw=-32,size=.64);[poofs(i*12,8,t,g,(.25,-.3,.05),1.0*q,.45,1.0*q) for i,(g,q) in enumerate(zip(GA,(.8,1.2,2.0)))]
    u=io(cl((t-GA[1]+.02)/.35))*.35+io(cl((t-GA[2]+.02)/.4))*.65;view((0,-8.8-8.6*u,1.9+.5*u),(.02,0,2.0+3.5*u),43,jolt(t,GA),(0,0,2),2)
def sb(t,l,d): # the mayor over the rooftops
    person(t,'mayor',(CITY,4.2,0),[(0,'proud'),(on(1,'skyscraper')-.1,'tada')],size=3.35);u=io(cl(l/d));view((CITY+1.2-1.6*u,-19,1.6+1.5*u),(CITY,3,8.4+1.5*u),48,rad(-2+2*u),(CITY,3,9),6,6)
def sc_(t,l,d): # the shoes
    person(t,'mayor',(CITY,4.2,0),[(0,'stand')],size=3.35);k=max(0,math.sin(l*11))*cl(l/.1);put(CAST['mayor']['leg']['r'],None,(rad(-9*k),0,0));person(t,'lady',(CITY-.98,-2.2,0),[(0,'look'),(on(1,'shoes'),'shrug')],yaw=24,size=.36);person(t,'cow',(CITY+.98,-2.0,0),[(0,'think')],yaw=-28,size=.36)
    view((CITY+.6-.5*l,-9.6,1.3),(CITY,2,1.75),38,.006*k,(CITY,2.4,1),3,2.2)
def passers(t,y=0):
    for who,x,yy,ph,s in(('cow',-2.75,1.6,0,2.5),('lady',2.75,2.3,.4,2.45)):person(t,who,(x,yy+y,0),[(0,'stroll')],yaw=(12 if x<0 else -12),size=s);legs(who,t,.9,13,ph)
def sd(t,l,d): # the smallest man in town
    passers(t);person(t,'milo',(0,-1.1,0),[(0,'stand'),(on(2,'lied'),'shrug')],size=.78);view((.25-.4*l/d,-9.4+.9*l/d,1.8),(0,0,2.35),40,0,(0,-1.4,2.4),1.8)
def st_(t,l,d): # and their cup holder
    b=MUG;u=cl((t-b+.16)/.16);zt=3.92*.78+.1-.08*spring(t,b,24,8);passers(t,.8);person(t,'milo',(0,-1.1,0),[(0,'stand'),(b,'sink'),(b+.35,'flat')],size=.78,sq=-.14*spring(t,b,24,8));put(mug,(0,-1.1,lerp(7.5,zt,u*u)),(0,rad(4*spring(t,b,20,6)),0),.8)
    for i,o in enumerate(steam):q=(l*.9+i/4)%1;put(o,(.1*math.sin(q*6+i),-1.1,zt+.65+q*.8),None,(.5+q)*math.sin(math.pi*q)*(u>=1))
    view((-.2+.3*l/d,-7.6+.6*l/d,2.5),(0,0,2.45),37,jolt(t,(b,),.012),(0,-1.5,2.5),1.5)
def se(t,l,d): # a little girl, a rim, a slip
    f=on(3,'falls')-.02;u=cl((t-f)/.5);w=cl(l/(f-C['e']));a=lerp(42,100,w);x,y=1.95*math.cos(rad(a)),1.95*math.sin(rad(a))
    if u<1:x,y=lerp(x,0,min(1,u*1.7)),lerp(y,-.1,min(1,u*1.7));zz=1.46+1.1*math.sin(min(1,u*1.8)*math.pi)*.55-6.5*max(0,u-.28)**1.5;person(t,'girl',(x,y,zz),[(0,'balance'),(f,'aaah')],yaw=lerp(-58,-20,w),size=.62,tilt=(0,5*math.sin(t*9)*(1-u)+70*u),wob=14*(u>0));(legs('girl',t,2.1,26) if u<=0 else None)
    poofs(0,8,t,f+.34,(0,0,1.5),.9,.5,.7,1.2);q=io(cl(l/d));view((.9-1.2*q,-10.2+1.2*q,4.4),(0,0,2.25),39,0,(0,-.5,2.2),2)
def sf(t,l,d): # from the bottom: the giants cannot fit
    b=on(3,'fit');S=1.34
    for who,yw,t0,r_ in(('lady',0,C['f']-.3,1.75),('cow',104,C['f']+.18,1.95),('mayor',-104,C['f']+.42,1.95)):
        u=back(cl((t-t0)/.26));rr=lerp(6,r_,u)+.10*math.sin(t*23+yw)*(t>b);L_=rr+3.2*S;y=rad(yw);person(t,who,(UP-math.sin(y)*L_,math.cos(y)*L_,14.35-.35*(t>b)*abs(math.sin(t*9+yw))),[(0,'stand')],tilt=(90,0),yaw=yw,size=S)
    view((UP,0,.9+1.1*l/d),(UP+.02,.05,14),36,rad(8-10*l/d)+.006*math.sin(t*31)*(t>b),(UP,0,13.5),4)
def su(t,l,d): # far too deep for anyone up there
    S=1.34
    for who,yw,r_ in(('lady',0,1.45),('cow',150,1.5)):L_=r_+3.2*S;y=rad(yw);person(t,who,(UP-math.sin(y)*L_,math.cos(y)*L_,14.35),[(0,'shiver')],tilt=(90,0),yaw=yw+2*math.sin(t*2+yw),size=S)
    view((UP,0,1.6-1.3*l/d),(UP+.02,.05,14),46,rad(6*l/d),(UP,0,13.5),4)
def dangle(t,x,y,z_,s=.78,K=((0,'tremble'),)):
    sw=math.sin(t*3.1);person(t,'milo',(x+.12*sw,y,z_),list(K),tilt=(0,4*sw),yaw=10*math.sin(t*1.7),size=s,wob=2);legs('milo',t,1.5,16);put(loop,(x+.12*sw,y,z_+1.72*s),(0,rad(4*sw),0),s);cable(x+.06*sw,y+.1,z_+3.3*s,z_+22)
def sg(t,l,d): # the rope
    for who,x,y,s,yw in(('cow',-2.3,3.4,1.85,-14),('lady',2.35,3.7,1.8,14)):person(t,who,(x,y,0),[(0,'grab')],yaw=yw,size=s,wob=3)
    dangle(t,0,0,4.3-2.5*io(cl(l/d)));view((.5-.8*l/d,-13.2,3.9),(0,0,4.0),42,0,(0,-.5,4),2.6,1.8)
def sh(t,l,d):z_=lerp(17,11.5,l/max(d,.1));dangle(t,WELL,.3,z_);view((WELL+.3,-9.6,z_+3.6),(WELL,0,z_+1.55),38,rad(2*math.sin(t*2)),(WELL,0,z_+2),1.8)
SEAT=(WELL+1.0,.25,.98-1.05*.62)
def sea(t):return lerp(.12,1.0,io(cl((t-on(5,'water'))/1.3)))+.03*math.sin(t*4)
def pool(z_,t):put(water,(WELL,0,z_),(0,0,.05*math.sin(t*1.3)),1)
def si(t,l,d): # found her, the rope snaps, the water rises
    u=cl(l/.42);zz=lerp(5,0,1-(1-u)**2);sn=on(5,'snaps');person(t,'milo',(WELL-.78,.1,zz),[(0,'tremble'),(C['i']+.42,'begU'),(C['i']+.8,'boast'),(sn,'shock2'),(on(5,'water'),'tremble')],yaw=18*u*(t<sn),size=.9,wob=2*(t>sn),sq=-.12*spring(t,C['i']+.42,22,8));person(t,'girl',SEAT,[(0,'hug'),(on(5,'finds'),'sitW'),(sn,'hug')],yaw=-14,size=.62)
    if t<sn:put(loop,(WELL-.78,.1,zz+1.72*.9),(0,0,0),.9);cable(WELL-.78,.2,zz+3.2,zz+24)
    else:
        q=cl((t-sn)/.30);cable(WELL-.78,.2,3.6,3.6+max(.02,9*(1-q)));put(coil,(WELL-.78,.1,lerp(11,3.92*.9+.05,q*q)),(0,rad(6*spring(t,sn+.3,18,6)),0),.95);put(loop,(WELL-.78,.1,1.72*.9),(0,0,0),.9)
    pool(sea(t),t);view((WELL+.25-.3*l/d,-10.4+.8*l/d,3.5),(WELL+.05,0,2.25),37,jolt(t,(C['i']+.42,sn+.3),.012),(WELL,-.2,2.3),2)
def sj(t,l,d):person(t,'girl',SEAT,[(0,'hug'),(st(7)+.3,'hug')],yaw=-22,size=.62,wob=2);person(t,'milo',(WELL-.95,.5,0),[(0,'tremble')],yaw=24,size=.9);pool(sea(t),t);q=l/d;view((WELL+.45,-6.2+.7*q,2.75),(WELL+.74,0,2.42),34,rad(-2),(WELL+1,-.2,2.8),1.3,.85)
def sk(t,l,d): # terrified, then the first lie
    b=st(9)-.04;q=l/d;person(t,'milo',(WELL-.4,.1,0),[(0,'tremble'),(on(8,'lies')-.05,'up'),(b,'boast'),(on(9,'every')-.04,'cool')],yaw=10,size=.9,wob=7*(t<b));pool(sea(t),t);view((WELL-.1,-7.3+1.3*q,3.1),(WELL-.35,0,2.72),35,.004*math.sin(t*43)*(t<b),(WELL-.4,-.5,3),1.3,.85)
def sl(t,l,d):
    s=grow(t,.9,((GL,1.12),));person(t,'milo',(WELL-.92,.1,0),[(0,'cool'),(GL,'shock2'),(GL+.45,'up'),(st(22)+.1,'think'),(on(22,'idea')-.05,'boast')],size=s,yaw=8);person(t,'girl',SEAT,[(0,'hug'),(GL+.08,'sitW')],yaw=-16,size=.62);pool(sea(t),t);splash(t,GL,(WELL-.7,-.5,1),14,3);view((WELL+.1,-10.0+.9*l/d,3.4),(WELL+.05,0,2.95),38,jolt(t,(GL,)),(WELL,-.2,2.6),2)
def sm(t,l,d):
    a=on(11,'lifts');b=on(11,'shoulders');u=io(cl((t-a)/max(.2,b-a)));s=grow(t,1.12,((GM[0],1.27),(GM[1],1.42)));x=WELL-.62
    K=[(0,'rideB'),(a,'grab'),(b,'rideB'),(st(12),'boast'),(GM[1],'rideA')];person(t,'milo',(x,.1,0),K,size=s);SH_=(x+1.16*s,.1+.02*s,2.70*s-1.05*.62);P0=V(SEAT);p_=P0.lerp(V(SH_),u)+V((0,-.5,.9))*math.sin(math.pi*u);person(t,'girl',p_,[(0,'sitW'),(b,'sit'),(st(12),'rideW')],size=.62,yaw=-10*(1-u));pool(sea(t)+.25*cl(l/2),t);[splash(t,g,(x,-.5,1.2),14,3) for g in GM]
    w=io(cl((t-GM[0]+.05)/.4))*.5+io(cl((t-GM[1]+.05)/.4))*.5;view((WELL+.1,-9.9-1.2*w,3.5+.5*w),(WELL+.02,0,2.95+.75*w),38,jolt(t,GM),(WELL,-.2,3.2),2,1.1)
def sn_(t,l,d): # two hundred lies of height
    u=l/d;zz=-1+15*(.35*u+.65*u**2.2)+.22*abs(math.sin(t*9));person(t,'milo',(WELL-.62,.1,zz),[(0,'rideA')],size=1.42,wob=7);ride(t,(WELL-.62,.1,zz),1.42,[(0,'rideW')]);pool(zz+1.0-2.2*u,t);view((WELL+.1+.06*math.sin(t*23),-10.2,zz+4.6),(WELL+.02,0,zz+4.85),39,.008*math.sin(t*19),(WELL,-.2,zz+4),2,1.1)
def crowd(t,b,x=3.1,y=3.6,s=1.9,K='shock2'):
    for who,q,yy,yw in(('cow',-x,y,-14),('lady',x,y+.4,14)):person(t,who,(q,yy,0),[(0,'look'),(b,K)],yaw=yw,size=s)
MS=2.05
def so(t,l,d): # out they come
    b=on(13,'burst')-.1;u=back(cl((t-b)/.34));zz=lerp(-12.5,-1.5,u) if t>b else -12.5;crowd(t,b,3.3,3.4,1.9)
    person(t,'milo',(-.7,.4,zz),[(0,'rideA')],size=MS,wob=4);ride(t,(-.7,.4,zz),MS,[(0,'rideW')],.72);e=t-b
    if e>0:
        for i,o in enumerate(bits):
            Q=random.Random(i+3);a=Q.uniform(0,6.28);v=Q.uniform(3,8.5);vz=Q.uniform(7,15);zq=.9+vz*e-9.5*e*e;h_=.2;put(o,(2*math.cos(a)+math.cos(a)*v*min(e,vz/9.5),2*math.sin(a)-.3+math.sin(a)*v*.8*min(e,vz/9.5),max(h_,zq)),(e*Q.uniform(-9,9)*(zq>h_),e*Q.uniform(-9,9)*(zq>h_),a),1)
    poofs(0,20,t,b,(0,-.6,.4),3.2,.8,2.3,2.6);poofs(20,20,t,b+.12,(0,-.8,.2),3.8,.9,2.0,1.6);view((.3,-16.8,3.2),(.05,0,4.6),44,jolt(t,(b,),.04)+.004*math.sin(t*47)*(t<b),(0,-.5,4.5),3,2.6)
def sv(t,l,d): # silence
    x=-.35;person(t,'milo',(x,1.2,0),[(0,'rideA'),(C['v']+.7,'rideB')],size=MS);ride(t,(x,1.2,0),MS,[(0,'rideW'),(C['v']+.9,'sit')],.72)
    for who,q,y,yw,s in(('cow',-3.0,-1.6,-128,1.15),('lady',3.0,-1.4,128,1.1),('mayor',-3.9,3.4,-40,1.9)):person(t,who,(q,y,0),[(0,'up')],yaw=yw,size=s)
    for i,o in enumerate(bits[:16]):Q=random.Random(i+3);a=Q.uniform(3.3,6.1);r=Q.uniform(2.6,4.6);put(o,(r*math.cos(a),r*math.sin(a)+.6,.2),(0,0,a),.8)
    q=l/d;view((.2,-19.5+1.0*q,4.4),(.0,0,4.75),43,0,(0,0,5),3,2.4)
def sp(t,l,d,s=MS,K=None,G=None):
    x=-1.0;person(t,'milo',(x,1,0),K or [(0,'rideB'),(st(15),'glance')],size=s);ride(t,(x,1,0),s,G or [(0,'sit')],.78);crowd(t,0,4.6,5.2,1.8,'up');q=l/d;view((.25-.2*q,-12.6+.6*q,6.9),(-.02,1,6.75),39,jolt(t,(GS,),.03),(0,0,7),1.8,1.5)
def sq_(t,l,d):x=-1.0;person(t,'milo',(x,1,0),[(0,'rideB'),(st(17),'cool')],size=MS);ride(t,(x,1,0),MS,[(0,'sit')],.78);q=l/d;view((-.5,-10.8+.9*q,6.9),(-.62,1,6.5),33,rad(1.5),(-1,0,7.3),1.3,1.1)
def ss(t,l,d):sp(t,l,d,grow(t,MS,((GS,MS*1.14),)),[(0,'cool'),(GS,'drop'),(GS+.55,'glance')],[(0,'sit'),(GS,'rideW'),(GS+.5,'sit')])
FN=dict(t=st_,u=su,v=sv,a=sa,b=sb,c=sc_,d=sd,e=se,f=sf,g=sg,h=sh,i=si,j=sj,k=sk,l=sl,m=sm,n=sn_,o=so,p=sp,q=sq_,s=ss)
WHERE={**{k:(('street','day'),'day') for k in'adt'},**{k:(('city',),'day') for k in'bc'},**{k:(('street','night','well'),'night') for k in'eg'},**{k:(('up',),'up') for k in'fu'},**{k:(('in',),'well') for k in'hijklmn'},**{k:(('street','night'),'night') for k in'opqsv'}}
def scene(k,t): # show only the set in use
    on_,m=WHERE[k];on_=set(on_)
    if k=='o' and t<on(13,'burst')-.1:on_.add('well')
    for n_,L_ in SETS.items():
        for o in L_:
            if o.hide_render!=(n_ not in on_):o.hide_render=n_ not in on_
    mood(m,OUT.get('k',1));cd.dof.aperture_fstop=OUT.get('fs',2)
def anim(t,k,t0,t1):
    TOUCH.clear();FN[k](t,t-t0,t1-t0)
    for o in ROOTS:
        if o.name not in TOUCH:put(o,FAR)
    c_,l_=OUT['c'],OUT['l'];q=(l_-c_).to_track_quat('-Z','Y');cam.rotation_mode='XYZ';put(cam,c_,(q.to_matrix()@Matrix.Rotation(OUT['ro'],3,'Z')).to_euler());cd.angle=rad(OUT['fov']);f=V(OUT['focus']);cd.dof.focus_distance=max(2,(c_-f).length);put(rig,(l_.x,l_.y,l_.z-2.6))
cd.dof.use_dof=True;sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.34
B_=[(k,t0,(SHOTS[i+1][1] if i+1<len(SHOTS) else DUR)) for i,(k,t0) in enumerate(SHOTS)]
def shot(f):t=(f-1)/FPS;return t,max((b for b in B_ if b[1]<=t+1e-6),key=lambda b:b[1])
LAST=[]
def setf(f):
    t,(k,t0,t1)=shot(f)
    for o in LAST:o.animation_data_clear()
    for q in(-.2,.2):KEYF[0]=f+q;anim(min(t1-1e-4,max(t0,t+q/FPS)),k,t0,t1)
    KEYF[0]=None;LAST[:]=list(TOUCH.values());scene(k,t);sc.frame_set(f)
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
