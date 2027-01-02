KEYF=[None];TOUCH={};OUT={}
def put(o,loc=None,rot=None,s=None):
    if loc is not None:o.location=loc
    if rot is not None:o.rotation_euler=rot
    if s is not None:o.scale=[max(.0001,x) for x in s] if hasattr(s,'__len__') else [max(.0001,s)]*3
    TOUCH[o.name]=o
    if KEYF[0] is not None:
        for q in('location','rotation_euler','scale'):o.keyframe_insert(q,frame=KEYF[0])
exec(open(H_+'/poses.py').read())
P['stand']=dict(l=(10,8),r=(10,8),b=(1,0,0),h=(0,0,0));P['look']=dict(l=(34,20),r=(34,20),b=(24,0,0),h=(26,0,0));P['tremble']=dict(l=(76,-24),r=(76,-24),b=(3,0,0),h=(-9,0,-4));P['kneel']=dict(l=(58,-14),r=(58,-14),b=(10,0,0),h=(6,0,0),g=(84,84));P['heart']=dict(l=(74,-34),r=(20,10),b=(0,0,0),h=(-4,0,6),g=(84,84));P['cone']=dict(l=(12,10),r=(86,-8),b=(0,0,0),h=(2,0,3));P['laugh']=dict(l=(70,-28),r=(70,-28),b=(14,0,0),h=(-14,0,5));P['laugh2']=dict(l=(70,-28),r=(70,-28),b=(-8,0,0),h=(-18,0,-5));P['soar']=dict(l=(128,40),r=(136,44),b=(-6,0,0),h=(-10,0,-4));P['catch']=dict(l=(86,14),r=(86,14),b=(2,0,0),h=(0,0,0));P['hold1']=dict(l=(12,8),r=(92,2),b=(0,0,0),h=(0,0,0));P['holdL']=dict(r=(12,8),l=(92,2),b=(0,0,0),h=(0,0,0));P['write']=dict(l=(66,-10),r=(74,-16),b=(6,0,0),h=(10,0,0));P['desk']=dict(l=(52,-8),r=(52,-8),b=(4,0,0),h=(-14,0,0));P['proudH']=dict(l=(38,42),r=(38,42),b=(-8,0,0),h=(-10,0,0))
LG=lambda a,b=99:[(a+.24*j,'laugh' if j%2 else 'laugh2') for j in range(int((min(b,a+6)-a)/.24)+1)]
view=lambda c_,l_,fov=43,ro=0,focus=None,fs=1.8,k=1,mood=None:OUT.update(c=V(c_),l=V(l_),fov=fov,ro=ro,focus=focus or l_,fs=fs,k=k,mood=mood)
jolt=lambda t,T,k=.02:sum(k*spring(t,q,60,10) for q in T)
def legs(who,t,rate,amp,ph=0):
    w=(t*rate+ph)*2*math.pi;r=CAST[who]
    for n_,s in(('l',0),('r',math.pi)):put(r['leg'][n_],None,(rad(-amp*math.sin(w+s)),0,0))
def poofs(i0,n,t,t0,at,r=.8,d=.5,sz=1,up=.8,src=None):
    u=(t-t0)/d
    if 0<=u<1:
        for i in range(n):a=i*2.4+i0;put((src or puffs)[(i0+i)%len(src or puffs)],(at[0]+math.cos(a)*r*u**.5,at[1]+math.sin(a)*r*.6*u**.5,at[2]+up*u*(.5+.3*(i%3))),(u,a,0),sz*math.sin(math.pi*u**.5)*(.6+.22*(i%3)))
def line(i,p,q,w=1):p,q=V(p),V(q);d=q-p;put(strs[i],p,d.to_track_quat('Z','Y').to_euler(),(w,w,max(.01,d.length)))
def fly(t,who,at,K,i=0,s=1,yaw=0,kick=12,sway=7,tl=(0,0)):
    b_=cl(at[2]*2) if at[0]<SKY-50 and at[2]<.5 else 1
    person(t,who,(at[0],at[1],at[2]+.13*b_*math.sin(t*1.9+i*2.1)),K,yaw=yaw+8*math.sin(t*.8+i),tilt=(tl[0]+sway*.6*math.sin(t*1.3+i),tl[1]+sway*math.sin(t*1.05+i*1.7)),size=s)
    if kick:legs(who,t,.8,kick,i*.3)
def extra(i,t,at,s=.85,yaw=0,sway=14):put(ex[i],(at[0],at[1],at[2]+.16*math.sin(t*1.7+i*2.3)),(rad(8*math.sin(t*1.2+i)),rad(sway*math.sin(t*.9+i*1.9)),rad(yaw+18*math.sin(t*.6+i))),s)
def arms(who,a,b=0):
    for n_,k in(('l',1),('r',-1)):put(CAST[who]['arm'][n_],None,(rad(-a),-k*rad(b),0))
def burstbits(t,t0,at,v=1):
    e=t-t0
    if e>0:
        for i,o in enumerate(bits):Q=random.Random(i+3);a=Q.uniform(0,6.28);vr=Q.uniform(3,7)*v;vz=Q.uniform(4,10)*v;T_=vz/9.5;zq=.1+vz*e-9.5*e*e;r=1.0+vr*min(e,T_);put(o,(at[0]+math.cos(a)*r,at[1]+math.sin(a)*r*.7,at[2]+max(.1,zq)),(e*Q.uniform(-9,9)*(zq>.1),e*Q.uniform(-9,9)*(zq>.1),a),1)
KS=.8 # Brick's size
TOWN=[(-3.3,3.0,4.6),(3.1,3.4,6.4),(-1.5,4.6,8.2),(3.9,2.6,3.6),(.9,5.0,5.6),(-4.4,5.0,7.0),(2.0,5.6,9.6),(-3.0,5.6,10.6),(4.9,5.0,8.4),(-.2,5.8,11.6),(-5.2,4.0,4.2),(5.4,5.8,5.2)]
def town(t,n=12,dz=0,skip=()):
    for i,(x,y,zq) in enumerate(TOWN[:n]):
        if i not in skip:extra(i,t,(x,y,zq+dz),.9,(-12 if x>0 else 12))
def sa(t,l,d): # happy people float, one boy does not
    f=on(0,'makes');u=io(cl((t-f)/1.1));town(t);person(t,'brick',(-1.15,-1.2,0),[(0,'stand')],yaw=14,size=KS)
    fly(t,'sis',(1.0,-.5,3.3*u),[(0,'stand'),(on(0,'happy')-.1,'cheer'),(f,'soar')],1,.72,-10,16*u,7*u);poofs(0,8,t,f,(1.0,-.6,.1),.6,.5,.8)
    q=l/d;view((.25-.3*q,-10.4,1.7+.3*q),(0,0,3.05+.5*q),47,0,(0,-.8,2.5),2.6)
def sb(t,l,d): # one smile lifts your feet
    s1=on(1,'smile');lf=on(1,'lifts');g=GONE;up=.55*back(cl((t-lf)/.35))+(.25*cl((t-on(1,'laugh'))/.5));zq=up+(15*cl((t-g)/.42)**2)
    fly(t,'cow',(.25,0,zq),[(0,'cone'),(lf,'cone'),*[(a,b) for a,b in LG(on(1,'laugh')-.05,g-.1)],(g,'soar')],2,1,-6,14*cl((t-lf)/.3),5);e=max(0,t-on(1,'laugh')+.05)
    if t<on(1,'laugh')-.05:put(cone,(-.68,-1.28,2.62+zq),(0,0,0),.95)
    else:zc=max(.18,2.62+up-7*e*e);put(cone,(-.9-.5*e,-1.4,zc),(0,rad(-min(180,500*e)),0),.95)
    poofs(0,14,t,g,(.25,-.2,.4),1.1,.55,1.2,1.5);person(t,'brick',(-2.1,2.2,0),[(0,'stand'),(g,'up')],yaw=22,size=KS);q=l/d;v=io(cl((t-g+.1)/.45));view((.3-.5*q,-9.6,2.0-.5*v),(-.1,0,2.3+1.1*v),44+4*v,jolt(t,(g,)),(0,-.4,2.5),2)
def sd(t,l,d): # the teacher on the ceiling
    x=CLASS;person(t,'teach',(x+.75,1.0,6.15),[(0,'write'),(on(2,'ceiling'),'wave')],size=.92,tilt=(0,180+2*math.sin(t*2)));[put(o,(x-2.1+.75*i+(1.1 if i>2 else 0),.6+.5*(i%2),6.12-.03*i),(rad(90),0,i*.7),1) for i,o in enumerate(papers)]
    person(t,'brick',(x-1.15,-.9,0),[(0,'desk')],yaw=20,size=KS*.95);q=l/d;view((x-.5+.6*q,-10.2+.7*q,3.0),(x+.05,0,3.2),41,rad(-2+2*q),(x,.4,3.5),2.4)
def se(t,l,d): # Grandpa on a string
    sw=math.sin(t*1.5);gx,gz=.75+.5*sw,5.3+.25*math.sin(t*2.1);person(t,'gramps',(gx,.2,gz),[(0,'soar'),(on(3,'fly'),'cheer')],tilt=(-8,10*sw+6),yaw=8*sw,size=.95);legs('gramps',t,.9,16)
    person(t,'brick',(-1.25,-.8,0),[(0,'holdL')],yaw=10,size=KS);h=(-1.25+.83+.17,-.8-1.0,2.0);line(0,h,(gx,-.1,gz+1.0));line(1,h,(1.35,1.5,1.9))
    for i in range(5):a=lambda j:(gx+.25*math.sin(t*4-j*.9)*j*.5-.1*j,.3,gz-.1-.5*j);line(2+i,a(i),a(i+1),1.6)
    for i,o in enumerate(bills):q=(l*.35+i/12)%1;put(o,(-3+((i*1.37)%6)+.4*math.sin(t*3+i),1.2+.25*(i%4),9.6-9.5*q),(t*2+i,i,t+i),1)
    q=l/d;view((.5-.5*q,-11.6,1.2),(.0,0,4.35),48,rad(2*sw*.4),(0,-.3,4),3)
def sf(t,l,d): # never left the ground
    a=on(4,'never');b=on(4,'ground');u=cl((t-a)/max(.2,b-a-.1));zj=.0 if u in(0,1) else .55*math.sin(math.pi*min(1,u*1.25)) if u<.8 else 0;w_=a+.8*max(.2,b-a-.1)
    town(t,12,-1.5);person(t,'brick',(0,-.6,zj),[(0,'drop'),(a,'soar'),(w_,'sink')],size=KS,sq=-.14*spring(t,w_,22,8));poofs(0,12,t,w_,(0,-.8,.05),1.1,.5,1.0,.4);view((0,-8.6+.6*l/d,1.25),(0,0,1.95),41,jolt(t,(w_,),.03),(0,-.6,2),1.9)
def sg(t,l,d): # Brick
    b=BONK;u=cl((t-b+.16)/.16);zt=(1.05+1.62+1.42)*KS+.16-.1*spring(t,b,24,8);person(t,'brick',(0,-.9,0),[(0,'flat'),(b,'sink'),(b+.35,'flat')],size=KS,sq=-.16*spring(t,b,24,8));put(brk,(0,-.9,lerp(8,zt,u*u)),(0,rad(5*spring(t,b,20,6)),rad(8)),.9)
    for i,(x,y,zq) in enumerate(((-1.85,.6,2.3),(1.9,.5,2.7),(-1.5,1.9,4.6),(1.45,2.1,4.9),(-2.6,2.6,3.6),(2.8,2.9,4.0))):extra(i,t,(x,y,zq),.62,(38 if x<0 else -38))
    view((.25-.3*l/d,-8.8+.5*l/d,2.5),(0,0,2.55),42,jolt(t,(b,),.02),(0,-1.2,2.6),1.8)
def hall(t,a):
    person(t,'brick',(HALL-.98,-.3,0),[(0,'flat'),(a+1.2,'up')],yaw=30,size=KS);person(t,'mom',(HALL+.95,-.2,-.62),[(0,'kneel'),(a+.45,'heart')],yaw=-34,size=.95)
def si(t,l,d): # Mom ties his shoes
    hall(t,st(7)-.5);h=on(7,'heavy')-.06;v=io(cl((t-h)/.35));q=l/d;view((HALL+.15*(1-v)-.75*v,lerp(-8.3+.5*q,-5.8,v),lerp(2.3,1.0,v)),(HALL-.05*(1-v)-.85*v,0,lerp(2.05,.6,v)),lerp(38,33,v),0,(HALL-.2,-.6,lerp(2.4,.5,v)),1.8)
def clownK():return [(0,'tada'),(C['j']+.45,'cheer'),(C['j']+.9,'swipe'),(C['j']+1.35,'tada'),(PIE-.3,'proudH'),(PIE,'shock2'),(PIE+.5,'drop')]
def face_pie(t,at,s,t0,yaw=0): # the pie, stuck on a face and sliding
    put(pie,(at[0],at[1]-.74*s,at[2]+(3.42-.30*cl((t-t0)/1.5))*s),(0,rad(8),0),.95*s)
def sj(t,l,d): # a clown at the party
    sp_=12*spring(t,PIE,16,6);hop=.25*abs(math.sin((t-C['j'])*6))*(t<PIE-.1);person(t,'clown',(.1,.3,hop),clownK(),size=1.05,yaw=10*math.sin(t*3)*(t<PIE-.1),tilt=(-sp_,0));u=cl((t-PIE+.24)/.24)
    if u<1:put(pie,(lerp(4,.1,u),lerp(-5,-.5,u),lerp(2.4,3.6,u)+1.0*math.sin(math.pi*u)),(0,0,t*9),1)
    else:face_pie(t,(.1,.3+.55*math.sin(rad(sp_)),0),1.05,PIE)
    person(t,'sis',(1.5,-1.5,0),[(0,'clap'),(PIE,'up'),*LG(PIE+.25)],yaw=-24,size=.64);person(t,'brick',(-1.5,-1.3,0),[(0,'tremble')],yaw=24,size=KS*.92,wob=2);person(t,'mom',(-2.3,1.6,0),[(0,'clap'),*LG(PIE+.2)],yaw=16,size=.95)
    poofs(0,8,t,PIE,(.1,-.7,3.5),.7,.4,.55,.2);q=l/d;view((.4-.5*q,-11.0+.8*q,2.5),(0,0,2.6),43,jolt(t,(PIE,)),(0,-.4,2.8),2.2)
PARTY=(('sis',1.55,-1.2,.64),('mom',-2.2,1.5,.95),('clown',.1,.4,1.05),('cow',2.4,1.9,1),('teach',-.9,2.1,.92))
def sk(t,l,d): # up they go
    a=on(9,'so')-.05
    for i,(w,x,y,s) in enumerate(PARTY):t0=a+.10*i;u=cl((t-t0)/1.0);zq=.3*u+6.5*u*u+9*max(0,t-t0-1);fly(t,w,(x,y,zq),[*LG(0+C['k'],t0),(t0,'soar')],i,s,-8 if x>0 else 8,18*cl(u*4),8*cl(u*3))
    u=cl((t-a-.2)/1);face_pie(t,(.1,.4,.3*u+6.5*u*u+9*max(0,t-a-1.2)),1.05,PIE)
    for i in range(12):x,y,_=TOWN[i];t0=a+.07*i;u=max(0,t-t0);put(ex[i],(x*.85,y*.45+1.4,5.5*u*u+.06*abs(math.sin(t*11+i))),(0,rad(12*math.sin(t*2+i)),rad(20*math.sin(i*2+t))),.85)
    person(t,'brick',(-1.35,-2.4,0),[(0,'tremble'),(a+.25,'up')],yaw=16,size=KS*.95);poofs(0,24,t,a+.1,(0,.4,.1),2.8,.7,1.3,.8);v=io(cl((t-a)/1.3));view((.3,-12.6,2.0),(0,0,3.0+1.8*v),49,jolt(t,(a,)),(0,0,3),2.8)
def sl(t,l,d): # past the clouds, straight toward space
    u=l/d;b=-9.5+15.5*(1-(1-u)**1.6);S=SKY
    for i,(w,x,y,zq,s) in enumerate((('sis',.3,-1,1.4,.7),('mom',-1.8,.6,.2,.95),('clown',1.75,.5,-.6,1),('cow',-1.2,2.6,4.6,1),('teach',1.5,2.8,4.4,.92))):fly(t,w,(S+x,y,b+zq),[(0,'soar')],i,s,0,16,12)
    face_pie(t,(S+1.75,.5,b-.6+.13*math.sin(t*1.9+4.2)),1,PIE)
    for i,(x,y,zq) in enumerate(TOWN):extra(i,t,(S+x*.95,y+2,b+zq-1.5),.9)
    v=io(cl(u*1.1));view((S+.2,-13,1.2+2.4*v),(S,0,1.0+6.2*v),49,rad(-3*u),(S,0,3+3*v),3,1+1.3*v,('sky','space',.85*v))
def sm(t,l,d): # the only one too worried to laugh
    person(t,'brick',(0,-.8,0),[(0,'up'),(on(10,'worried')-.1,'tremble')],size=KS,wob=3*(t>on(10,'worried')));q=l/d
    for i in range(8):x,y,zq=TOWN[i];extra(i,t,(x*.9,y+1,zq+5+7*q),.5)
    view((.9-1.2*q,-7.4+.7*q,4.3-.5*q),(0,0,2.35),40,rad(3-3*q),(0,-1.2,2.7),1.6)
def sn_(t,l,d): # the fireman, for a moment
    S=SKY;ct=on(11,'caught');fl=on(11,'floated')-.05;he=on(11,'hero')-.1;u=cl((t-ct+.2)/.3);g=max(0,t-fl);rz=.25*back(cl(g/.3))*(g>0)+5.5*g*g*.9;fz=.1;yw=18*(t<he)
    person(t,'fire',(S-.55,0,fz+rz),[(0,'catch'),(he,'proudH'),(fl,'soar')],yaw=yw,size=1,tilt=(0,4*math.sin(t*3)*(g>0)));put(ladder,(S-.55,.75,.9),(rad(-3),0,0),1)
    pz=fz+rz if g<.3 else fz+.25+5.5*.09*.9-max(0,g-.3)**2*7;put(pants,(S-.55+.15*max(0,g-.3),0,pz),(0,rad(40*max(0,g-.3)),rad(yw)),1)
    if t<he:sx,sz=lerp(4,1.0,1-(1-u)**2),lerp(3.2,1.1,u);tx=(lerp(-40,0,u))
    else:k=cl((t-he)/.3);sx,sz,tx=1.0+.25*k,1.1+.5*k+rz*1.05,8*k
    person(t,'sis',(S+sx,-.55,sz),[(0,'flail'),(ct,'soar')],yaw=-16,size=.64,tilt=(0,tx));legs('sis',t,1,16);q=l/d
    for i in range(4):x,y,zq=TOWN[i+2];extra(i,t,(S+x*1.2,y+6,zq-2),.7)
    view((S+.5-.7*q,-10.2+.6*q,2.6),(S+.1,0,2.75+.5*cl(g)),42,jolt(t,(ct,),.012),(S,-.3,3),2,1,('sky','space',.35))
def sp(t,l,d): # the principal and the pants
    b=PANTS;u=cl((t-b+.34)/.34);g=max(0,t-POP);rz=.2*back(cl(g/.16))*(g>0)+30*g*g;s=1.05;hz=(1.05+1.62+1.30)*s-.05*spring(t,b,22,7);hold=(t>C['p']+.3);wb=3*hold*(t<b)
    person(t,'princ',(.35,-.2,.10*hold*(t<b)*abs(math.sin(t*9))+rz),[(0,'hold1'),(b,'sink'),(b+.3,'hold1'),(POP,'soar')],size=s,wob=wb,sq=-.10*spring(t,b,22,8),tilt=(0,2*math.sin(t*5)*(t<b)))
    put(pants,(.35+(1-u)*.5,-.2,lerp(9.5,hz+1.02,u*u)+rz),(rad(-4),rad(180+lerp(-140,0,u)+6*spring(t,b,18,6)),0),1);tube_x=.35-1.04*s;line(20,(tube_x,-1.42,0),(tube_x,-1.42,6.5),3.2)
    for i in range(6):x,y,zq=TOWN[i];extra(i,t,(x,y+1,zq+1+3*l/d),.75)
    poofs(0,12,t,POP,(.35,-.4,.3),1.1,.5,1.2,1.2);q=l/d;view((.5-.5*q,-10.4+1.7*q,2.7),(.05,0,2.75+.5*q),43,jolt(t,(b,POP)),(0,-.6,3),2)
def sr(t,l,d): # nobody left
    person(t,'brick',(0,-1.0,0),[(0,'stand'),(C['r']+.5,'up')],size=KS,yaw=-16*math.sin(l*2.2));put(pants,(1.5,-2.4,.45),(rad(90),0,rad(30)),.9);put(cone,(-1.8,-2.6,.2),(0,rad(100),.4),.8);q=l/d;view((1.5-1.2*q,-17.5+1.0*q,7.6),(0,0,2.1),42,0,(0,-1,2),4)
def ss(t,l,d):person(t,'brick',(0,-.6,0),[(0,'stand'),(on(13,'me')+.1,'shiver')],size=KS,wob=3);q=l/d;view((.1,-6.4+.9*q,2.7),(0,0,2.38),36,0,(0,-1.1,2.8),1.4)
def hang(t,at,s=KS,yaw=0,a=172,both=0): # one fist up beside his head, so his face stays clear; returns where the string starts
    put(CAST['brick']['arm']['r'],None,(rad(-a),rad(-5),0))
    if both:put(CAST['brick']['arm']['l'],None,(rad(-a),rad(5),0))
    x,y=-1.14*s,-1.3*s*math.sin(rad(a));q=rad(yaw);return (at[0]+x*math.cos(q)-y*math.sin(q),at[1]+x*math.sin(q)+y*math.cos(q),at[2]+s*(2.59-1.3*math.cos(rad(a))))
def st_(t,l,d): # Grandpa's string
    g=on(15,'grabbed');u=io(cl((t-C['t'])/max(.2,g-C['t'])));x=lerp(-1.6,.15,u);person(t,'brick',(x,-.5,0),[(0,'step'),(g,'grab')],yaw=26*(1-u),size=KS,sq=-.08*spring(t,g,22,8));legs('brick',t,2.6,30*(u<1))
    px=lerp(.55,.15,u) if t>g-.08 else .55
    if t>g-.08:h=hang(t,(x,-.5,0),KS,26*(1-u));line(0,h,(.9,0,16));line(1,h,(1.35,1.5,1.9))
    else:line(0,(1.35,1.5,1.9),(.9,0,16))
    q=l/d;view((.9-.9*q,-10.0+.8*q,1.9),(.1,0,2.95),43,jolt(t,(g,),.012),(0,-.5,2.6),2)
CH=(('gramps',.9),('sis',.68),('mom',.88),('clown',.95),('fire',.95),('princ',.95),('teach',.88),('cow',.95));HT_={};q_=0
for w_,s_ in CH:HT_[w_]=q_;q_+=4.08*s_
def chain(t,x,y,z0,amp=.22,lock=None,n=8,pt=0):
    for i,(w,s) in enumerate(CH[:n]):
        u=1 if not lock else back(cl((t-lock[i]+.22)/.22)) if lock[i] is not None else 1;sd_=1 if i%2 else -1;xi=x+amp*math.sin(t*1.5+i*.8)*min(1,.3+i*.3)+sd_*2.3*(1-u);zi=z0+HT_[w]+.9*(1-u)
        person(t,w,(xi,y+.06*(i%2),zi),[(0,'soar')] if u<.5 else [(0,'armsup')],size=s,tilt=(0,5*math.sin(t*1.5+i*.8)+sd_*26*(1-u)),yaw=6*math.sin(t+i))
        if u>.5:arms(w,174,7)
        legs(w,t,.9,9,i*.3)
        if w=='clown':put(pie,(xi,y-.72*s,zi+3.2*s),(0,rad(8),0),.9*s)
        if w=='princ':put(pants,(xi,y,zi+(3.97+1.02)*s),(0,rad(180),0),.95)
    return z0+q_
def crown(t,x,y,z0): # the rest of the town, holding on to the top
    for i in range(12):a=i*2.4;r=.9+.32*i**.9;extra(i,t,(x+math.cos(a)*r,y+1+math.sin(a)*r*.5,z0+.3+.55*i),.85)
def su(t,l,d): # one grabs the next
    S=SKY;g=on(15,'grabbed',2);e=on(15,'everybody');T=[None,g]+[on(15,'she')+.1+k*(.12+.10*(e-on(15,'she'))) for k in range(6)];tp=chain(t,S,0,0,.2,T);crown(t,S,0,tp);line(0,(S,-.5,-16),(S,-.45,1.2));v=io(cl((t-on(15,'she')+.15)/max(.5,C['v']-on(15,'she')-.1)));view((S+.5-.5*v,-10.8-1.6*v,3.2+12.9*v),(S,0,3.0+15.1*v),45,rad(-3+3*v),(S,0,3+14.6*v),2.6,1,('sky','space',.3+.3*v))
def pull(t):return .5+.5*math.sin((t-C['v'])*7.5)
def sv(t,l,d): # he pulls
    u=l/d;zc=lerp(13,4.7,u)+.35*pull(t);p=pull(t);person(t,'brick',(.3,-.7,0),[(0,'armsup')],size=KS,sq=-.05*p,wob=2);h=hang(t,(.3,-.7,0),KS,0,172-48*p,1);chain(t,.1,0,zc,.16,n=4);line(0,h,(.1,-.45,zc+1.3));line(1,h,(h[0]-.25,-1.5,.05));poofs(int(l*2.4)*6%40,6,t,C['v']+int(l*2.4)/2.4,(0,-.9,.05),.9,.4,.6,.3);view((.5-.5*u,-12.0,1.5),(0,0,4.15),51,.004*math.sin(t*31),(0,-.5,4),3)
def sw(t,l,d): # you're doing it!
    chain(t,0,0,4.5,.14,n=3);zs=4.5+HT_['sis'];arms('sis',174,7);view((.5,-7.2+.5*l/d,zs+.7),(.05,0,zs+1.35),38,rad(-5),(0,-.5,zs+2),1.5)
def sx_(t,l,d): # happy, for the first time
    person(t,'brick',(0,-.7,0),[(0,'stand'),(on(18,'happy')-.1,'proudH')],size=KS);line(0,hang(t,(0,-.7,0)),(-.2,-.2,12));q=io(l/d);view((.35-.35*q,-7.4+1.9*q,2.55),(0,0,2.42),37,0,(0,-1.2,2.8),1.4,lerp(1,1.35,q))
def sy(t,l,d): # and up
    a=on(19,'left')-.05;u=max(0,t-a);zq=.5*back(cl(u/.3))*(u>0)+1.3*max(0,u-.25);person(t,'brick',(0,-.7,zq),[(0,'stand'),(a,'soar')],size=KS);legs('brick',t,1.3,15*(u>0));poofs(0,12,t,a,(0,-.9,.05),.9,.55,.8,.5);view((.25,-5.6,.75),(0,0,.95+.35*cl(u)),38,0,(0,-.9,.6+.5*cl(u)),1.5)
def brickhang(t,x,y,zq,K,s=KS,gap=1.25,**k):
    person(t,'brick',(x,y,zq),K,size=s,**k);h=hang(t,(x,y,zq),s,k.get('yaw',0));legs('brick',t,1.0,14);line(0,h,(x,y-.05,zq+4.2+gap))
def sz_(t,l,d): # floating away
    S=SKY;u=l/d;b=-1.5+4.2*u;brickhang(t,S,-.3,b,[(0,'soar'),(on(20,'away'),'shock2')],yaw=10*math.sin(t));chain(t,S,0,b+4.15,.2,n=4);rm=on(20,'remembered')-.1;v=io(cl((t-rm)/.45));view((S+.4,lerp(-13.5,-7.4,v),b+lerp(3.6,2.5,v)),(S,0,b+lerp(4.6,2.45,v)),lerp(50,38,v),0,(S,-.6,b+3),1.9,1,('sky','space',.25+.6*u))
    for i in range(5):x,y,zq=TOWN[i];extra(i,t,(S+x*1.3,y+4,b+zq+1),.7)
def sA(t,l,d):hall(t,C['A']-.6);q=l/d;view((HALL+.5-.4*q,-8.3+.9*q,2.5),(HALL+.02,0,2.38),38,0,(HALL,-.6,2.4),1.5,1.2)
def worry(t,T,u0): # he gets heavier with every worry
    return -sum(.75*back(cl((t-q)/.22)) for q in T)
def sB(t,l,d):
    S=SKY;z0=6+worry(t,(on(22,'worried'),on(25,'sister')),0);brickhang(t,S,-.3,z0,[(0,'tremble')],wob=2);chain(t,S,0,z0+4.15+.25*spring(t,on(22,'worried'),14,5),.12,n=2);q=l/d;view((S+.4-.5*q,-8.6+.5*q,7.6),(S,0,7.75),44,jolt(t,(on(22,'worried'),on(25,'sister'))),(S,-.9,8),1.8,1,('sky','space',.8))
def sD(t,l,d):
    S=SKY;z0=5+worry(t,(on(26,'mom'),),0);brickhang(t,S+.1,-.3,z0,[(0,'tremble')],wob=4,yaw=14);chain(t,S+.1,0,z0+4.15,.12,n=2);view((S-1.4,-7.4+.5*l/d,5.6),(S+.05,0,6.9),43,rad(5)+jolt(t,(on(26,'mom'),)),(S,-.9,7),1.7,1,('sky','space',.7))
def sE(t,l,d): # the clown does need to
    S=SKY;p=on(27,'pee')-.1;person(t,'clown',(S,0,5-.5*back(cl((t-p)/.22))),[(0,'wave'),(p,'laugh')],size=1,wob=4*(t>p),yaw=6*math.sin(t*2));k=8 if t<p else 0;legs('clown',t,1,k);[put(CAST['clown']['leg'][n_],None,(0,rad(s*9+3*math.sin(t*30)),0)) for n_,s in(('l',1),('r',-1)) if t>p]
    for i in range(6):x,y,zq=TOWN[i];extra(i,t,(S+x*1.15,y+1,3+zq*.8),.8)
    view((S+.3,-9.2+.6*l/d,7.2),(S,0,7.2),41,rad(-4)+jolt(t,(p,)),(S,-.5,8),1.8,1,('sky','space',.7))
def sF(t,l,d): # boom
    S=SKY;e=max(0,t-BOOM);f=9*max(0,e-.12)+20*max(0,e-.12)**2;ba=7.0-.35*back(cl(e/.12))*(e>0);z0=ba-f;cz=lerp(0,1,cl(e/.5))*-min(f*.93,60)
    brickhang(t,S,-.3,z0,[(0,'tremble'),(BOOM+.12,'flail')],gap=1.1+.5*cl(e*2),tilt=(0,4*math.sin(t*20)*cl(e)));chain(t,S,0,z0+4.15+.4*cl(e*2),.10+.15*cl(e),n=3);poofs(0,20,t,BOOM+.02,(S,-.4,7.3),2.2,.6,1.4,1.2,fluff)
    for i,o in enumerate(fluff[20:38]):
        if e>.25:Q=random.Random(i);q=((t*3.2+Q.random())%1);put(o,(S+Q.uniform(-3.4,3.4),Q.uniform(-1,3),ba+cz-3+14*q),(q,i,0),(2.2*Q.uniform(.5,1),2.2*Q.uniform(.5,1),3.2))
    view((S+.5,-10.6-1.6*cl(e),8.6+cz),(S,0,9.1+cz),46,.01*math.sin(t*53)*cl(e*3)+jolt(t,(BOOM,),.03),(S,-.8,9+cz),2.4,1,('sky','space',.7*(1-cl(e/1.2))))
def sG(t,l,d): # the whole town comes down
    L_=LAND;u=cl((t-C['G'])/max(.05,L_-C['G']));person(t,'brick',(0,-1.0,9*(1-u)),[(0,'flail'),(L_,'land'),(L_+.55,'proudH')],size=KS,sq=-.22*spring(t,L_,18,6));burstbits(t,L_,(0,-1,0),.8);poofs(0,20,t,L_,(0,-1.2,.1),2.6,.8,1.6,.9)
    for i,(w,x,y,s,yw) in enumerate((('sis',1.55,-1.5,.64,-12),('clown',2.1,.9,1,-14),('mom',-1.95,.5,.95,14),('gramps',-.7,1.8,.95,6),('fire',.75,2.3,1,-6),('cow',-3.0,2.0,1,14),('teach',3.0,2.6,.92,-14))):
        t0=L_+.22+.11*i;u=cl((t-t0+.3)/.3);e=max(0,t-t0);hop=.5*abs(math.sin(min(e,.42)/.42*math.pi))*(e>0)*(e<.42);person(t,w,(x,y,10*(1-u*u)+hop),[(0,'flail'),(t0,'land'),(t0+.45,'cheer')],yaw=yw,size=s,sq=-.18*spring(t,t0,20,8));poofs(20+i*3,3,t,t0,(x,y-.3,.1),.7,.45,.8,.4)
        if w=='clown':face_pie(t,(x,y,10*(1-u*u)+hop),s,PIE)
    for i in range(10):x,y,_=TOWN[i];t0=L_+.5+.05*i;u=cl((t-t0+.35)/.35);put(ex[i],(x*1.05,y*.5+3.0,11*(1-u*u)+.35*abs(math.sin(cl((t-t0)/.4)*math.pi))),(0,rad(40*(1-u)),rad(-10 if x>0 else 10)),.9)
    view((.3,-13.4+.9*l/d,3.0),(0,0,3.0),44,jolt(t,(L_,),.05),(0,-.6,2.6),2.8)
BAL=(('sis',1.05,-.4,4.5,.7),('mom',-1.7,.2,5.1,.92),('clown',1.95,1.2,7.3,.95),('gramps',-.3,.9,8.2,.9),('fire',-2.3,2.2,9.2,.92),('princ',2.9,2.6,10.6,.92),('teach',.5,2.6,12.0,.88),('cow',-1.4,3.0,13.0,.95))
def bunch(t,hx,hy,hz,dz=0): # the town on strings, like balloons
    for i,(w,x,y,zq,s) in enumerate(BAL):
        zq+=dz;fly(t,w,(x,y,zq),[(0,'soar'),(2+i,'wave')] if i%2 else [(0,'cheer')],i,s,-10 if x>0 else 10,13,8);line(i,(hx,hy,hz),(x,y-.1,zq+1.0*s),.9)
        if w=='princ':put(pants,(x+.02,y,zq+.13*math.sin(t*1.9+i*2.1)+(3.97+1.02)*s),(0,rad(180+8*math.sin(t*1.05+i*1.7)),0),.93)
    for i,(x,y,zq) in enumerate(TOWN):q=(x*1.0,y+1.2,zq+5.2+dz);extra(i,t,q,.85);line(8+i,(hx,hy,hz),(q[0],q[1],q[2]+.9),.8)
def sH(t,l,d):
    person(t,'brick',(0,-.9,0),[(0,'stand')],size=KS);h=hang(t,(0,-.9,0));bunch(t,*h);v=io(cl(l/d));view((.9-.7*v,-15.2+1.2*v,2.2+.6*(1-v)),(0,0,lerp(9.2,5.2,v)),52,rad(3*(1-v)),(0,0,6),4)
def sI(t,l,d): # one inch, then back to work
    a=END;up=.34*back(cl((t-a)/.3)) if t>a else 0;dn=cl((t-a-.58)/.12);zq=up*(1-dn*dn);b=a+.70;person(t,'brick',(0,-.9,zq),[(0,'stand'),(on(24,'tied'),'proudH'),(b,'drop'),(b+.35,'stand')],size=KS,sq=-.13*spring(t,b,22,8));h=hang(t,(0,-.9,zq));bunch(t,*h,dz=-.55);poofs(0,12,t,b,(0,-1.1,.05),1.1,.5,.9,.35);q=io(cl(l/max(.3,d-1.0)));view((.3-.3*q,-11.4+1.5*q,1.9),(0,0,3.55-.35*q),45,jolt(t,(b,),.03),(0,-1.2,2.8),2)
FN=dict(a=sa,b=sb,d=sd,e=se,f=sf,g=sg,i=si,j=sj,k=sk,l=sl,m=sm,n=sn_,p=sp,r=sr,s=ss,t=st_,u=su,v=sv,w=sw,x=sx_,y=sy,z=sz_,A=sA,B=sB,D=sD,E=sE,F=sF,G=sG,H=sH,I=sI)
WHERE={**{k:(('street','day'),'day') for k in'abfgpw'},**{k:(('street','day','fence'),'day') for k in'etvxy'},**{k:(('street','day','party'),'day') for k in'jkmrsG'},**{k:(('hall',),'hall') for k in'iA'},'d':(('class',),'room'),**{k:(('sky','stars'),'sky') for k in'lnuzBDEF'},**{k:(('street','gold'),'gold') for k in'HI'}}
def scene(k,t): # show only the set in use
    on_,m=WHERE[k];M_=OUT.get('mood')
    if M_ and M_[2]<.2:on_=tuple(x for x in on_ if x!='stars')
    for n_,L_ in SETS.items():
        for o in L_:
            if o.hide_render!=(n_ not in on_):o.hide_render=n_ not in on_
    mood(*((M_[0],OUT.get('k',1),M_[1],M_[2]) if M_ else (m,OUT.get('k',1))));cd.dof.aperture_fstop=OUT.get('fs',2)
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
