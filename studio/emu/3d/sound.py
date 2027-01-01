"""voice.wav + word times -> ../rm/public/mix.wav"""
import json,subprocess,sys,re,os,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt
from acting import *
W=WD;SR=48000;EVT=[];ev=lambda t,k,g=1,p=1:EVT.append((t,k,g,p));many=lambda t0,dt,n,k,g,f:[ev(t0+dt*q,k,g,f(q)) for q in range(n)];L=lambda l,w,n=1:on(l,w,n)
ev(.0,'slam',1.1,.8);many(.12,.13,10,'tap',.7,lambda q:.55+.1*(q%2));ev(L(0,'birds')-.02,'honk',1);ev(L(0,'go'),'honk',.6,1.2)
ev(C['b'],'whoosh',1);many(C['b']+.04,.066,12,'gun',1,lambda q:.92+.05*(q%4));many(C['b']+.14,.13,5,'rico',.7,lambda q:.9+.12*q);ev(C['b']+.12,'pop',.7,.8);ev(C['b']+.5,'boing',.5)
ev(C['c'],'whoosh',1,.8);ev(C['c'],'boom',.8);many(C['c']+.02,.045,15,'tap',1,lambda q:.5+.12*(q%3));ev(L(0,'win'),'ding',1.1);ev(L(0,'win'),'slam',1);ev(L(0,'win')+.02,'cheer',.8);many(C['c']+.1,.17,4,'honk',.7,lambda q:.9+.13*q)
ev(C['d'],'scratch',1.3);ev(L(1,'wait')+.02,'whoosh',.8);ev(L(1,'wait')+.16,'boing',.8,.8);ev(L(1,'wait')+.3,'honk',.8,.7)
ev(C['g'],'whoosh',1);ev(C['g']+.02,'riser',.6,1);ev(L(2,'our'),'slam',.8,1.1);ev(L(2,'world')+.02,'slam',1.4,.9);ev(L(2,'world')+.03,'ding',1);ev(L(2,'world')+.34,'slam',1.1,1.2);ev(L(2,'world')+.5,'honk',1.1,1.0)
SEC=((0,C['d']-.06,'b'),(C['g']+.05,DUR-.75,'b'))
E=dict(events=sorted(EVT))
M=int(DUR*SR);rng=np.random.default_rng(3);v=sf.read('voice.wav')[0][:M];v=np.pad(v,(0,M-len(v)));T=lambda d:np.arange(int(d*SR))/SR;bp=lambda x,a,b:sosfilt(butter(2,[a,b],'bp',fs=SR,output='sos'),x);nz=lambda t:rng.normal(size=len(t));fx=np.zeros(M+SR*2);S=np.sin;P2=2*np.pi
def coin(p):t=T(.5);return sum(a*S(P2*h*p*t)*np.exp(-t*q) for h,a,q in((2093,.5,9),(3136,.6,8),(5230,.3,14),(7400,.15,22)))
def slam(p):t=T(.55);return S(P2*p*(48*t+30*(1-np.exp(-t*28))/3))*np.exp(-t*9)+.7*bp(nz(t),180,1400)*np.exp(-t*30)
def boom(p):t=T(1.3);return S(P2*(38*t+24*(1-np.exp(-t*9))/3))*np.exp(-t*3.2)+.25*bp(nz(t),60,300)*np.exp(-t*4)
def whoosh(p):t=T(.3);return bp(nz(t),400,3800)*S(np.pi*t/.3)**2
def popq(p):t=T(.13);return S(P2*p*(330*t+2300*t*t))*np.exp(-t*26)
def boing(p):t=T(.45);return S(P2*p*(190*t+16*(1-np.cos(P2*10*t))/10))*np.exp(-t*7)+.3*S(P2*p*2*(190*t+16*(1-np.cos(P2*10*t))/10))*np.exp(-t*10)
def ding(p):t=T(1.1);return sum(a*S(P2*h*p*t)*np.exp(-t*4.5) for h,a in((1318.5,.6),(1976,.4),(2637,.25)))
def tap(p):t=T(.1);return S(P2*170*p*t)*np.exp(-t*50)+.5*bp(nz(t),500,2500)*np.exp(-t*90)
def buzz(p):t=T(.42);q=((t*118)%1-.5)+((t*124)%1-.5);return bp(q,90,2600)*np.minimum(1,(.42-t)/.06)*np.minimum(1,t/.005)
def chalk(p):t=T(.16);return bp(nz(t),2200,7000)*(np.abs(S(P2*24*t))**2)*np.exp(-t*8)
def fall(p):d=.75;t=T(d);return S(P2*p*(1250*t-560*t*t))*S(np.pi*t/d)*(1+.15*S(P2*9*t))
def flap(p):t=T(.14);return bp(nz(t),200,1400)*S(np.pi*t/.14)**2
def slap(p):t=T(.09);return bp(nz(t),900*p,6500)*np.exp(-t*60)+.6*S(P2*230*p*t)*np.exp(-t*45)
def chip(p):t=T(.07);return S(P2*2600*p*t)*np.exp(-t*85)+.6*S(P2*4100*p*t)*np.exp(-t*110)+.25*bp(nz(t),3000,9000)*np.exp(-t*130)
def domino(p):t=T(.07);return S(P2*420*p*t)*np.exp(-t*60)+.5*bp(nz(t),700,3500)*np.exp(-t*80)
def cheer(p):t=T(2.0);q=bp(nz(t),500,2600)*(1+.35*S(P2*5.3*t)+.25*S(P2*8.1*t+1))*np.minimum(1,t/.18)*np.exp(-np.maximum(0,t-.7)*2.2);return q+.0
def riser(p):t=T(.9);return bp(nz(t),600,6000)*(t/.9)**2.5+.25*S(P2*(300*t+500*t*t))*(t/.9)**2
def gun(p):t=T(.11);return bp(nz(t),160*p,5200)*np.exp(-t*42)+.9*S(P2*(95*p*t))*np.exp(-t*38)
def rico(p):t=T(.3);return S(P2*p*(2600*t-2600*t*t))*np.exp(-t*13)+.15*bp(nz(t),2500,8000)*np.exp(-t*60)
def honk(p):t=T(.26);q=sum(S(P2*p*h*(118*t-50*t*t))*a for h,a in((1,1),(2,.7),(3,.5),(4,.3)));return q*np.minimum(1,t/.02)*np.exp(-t*8)
def scratch(p):t=T(.34);return bp(nz(t),500,6000)*np.abs(S(P2*(5*t+14*t*t)))*np.minimum(1,(.34-t)/.08)+.4*S(P2*(900*t-1100*t*t))*np.exp(-t*8)
kit=dict(gun=gun,rico=rico,honk=honk,scratch=scratch,slap=slap,chip=chip,domino=domino,cheer=cheer,riser=riser,coin=coin,slam=slam,boom=boom,whoosh=whoosh,pop=popq,boing=boing,ding=ding,tap=tap,buzz=buzz,chalk=chalk,fall=fall,flap=flap);lv=dict(gun=.17,rico=.06,honk=.15,scratch=.17,slap=.18,chip=.10,domino=.07,cheer=.12,riser=.09,coin=.13,slam=.34,boom=.34,whoosh=.10,pop=.14,boing=.13,ding=.10,tap=.10,buzz=.14,chalk=.08,fall=.07,flap=.10)
for t,k,g,p in E['events']:
    s=kit[k](p);s=s/np.abs(s).max()*lv[k]*g;i=max(0,int((t-(.12 if k=='whoosh' else 0))*SR));s=s[:len(fx)-i];fx[i:i+len(s)]+=s
fx=fx[:M]
# music: sneaky swing, stop on Blind!, tense while they fall, bright on the win
m=np.zeros(M+SR*3);bt=60/150;bright=[(261.6,329.6,392,65.4),(220,261.6,329.6,55),(174.6,220,261.6,43.65),(196,246.9,293.7,49)];sly=[(220,261.6,329.6,55),(174.6,220,261.6,43.65),(146.8,174.6,220,36.7),(164.8,207.7,246.9,41.2)]
def note(t0,h,g,d=.3,b=14):
    t=T(d);n=(S(P2*h*t)+.35*S(P2*2*h*t)*np.exp(-t*20)+.12*S(P2*4*h*t)*np.exp(-t*40))*np.exp(-t*b)*np.minimum(1,t/.003);i=int(t0*SR);m[i:i+len(n)]+=n*g
def noise(t0,a,b,q,g):t=T(.08);i=int(t0*SR);m[i:i+len(t)]+=bp(nz(t),a,b)*np.exp(-t*q)*g
for a,z,mode in(*SEC,):
    n=0
    while a+n*bt/2<z-.05:
        t0=a+n*bt/2+(bt*.09 if n%2 and mode=='s' else 0);ch=(bright if mode=='b' else sly)[(n//8)%4]
        if mode=='s': # sneaky swing: walking bass, finger snaps, off-beat pluck
            if n%2==0:note(t0,ch[3]*(1,1.5,2,1.335)[(n//2)%4]*2,1.1,.34,8)
            if n%4==2:noise(t0,1800,5200,75,.6)
            if n%2:note(t0,ch[(n//2)%3]*2,.4,.22,18)
            noise(t0,7000,12000,110,.10)
        elif mode=='t': # tension: quick pulse that climbs
            note(t0,ch[3]*2,.9,.22,12);note(t0+bt/4,ch[3]*2,.5,.2,14);note(t0,ch[n%3]*2,.35,.2,16);noise(t0,6000,12000,90,.22)
            if n%4==0:noise(t0,120,500,28,.8)
        else:
            note(t0,ch[[0,2,1,2,0,1,2,1][n%8]]*(1 if n%4==0 else 2),.9 if n%4==0 else .5)
            if n%4==0:note(t0,ch[3],1.0,.5,6)
            noise(t0,6000,12000,70 if n%2 else 120,.22 if n%2 else .1)
            if n%8==4:noise(t0,900,3000,45,.35)
        n+=1
for h in(110,220,261.6,329.6,440):note(DUR-1.35,h,.7,1.6,3)
m=m[:M];m[-int(.3*SR):]*=np.linspace(1,0,int(.3*SR));talk=np.abs(v)>.05;rms=lambda x:np.sqrt((x**2).mean()+1e-12);m*=rms(v[talk])*10**(-21.5/20)/rms(m[talk]);env=np.convolve(np.abs(v),np.ones(2400)/2400,'same');du=np.clip(env/.12,0,1);fx*=1-.4*du;bed=m*(1.35-.5*du)+fx
sf.write('v.wav',v,SR);sd=bp(m,500,9000);sd=.45*np.concatenate([np.zeros(620),sd[:-620]])*(1.35-.5*du);sf.write('b.wav',np.stack([bed+sd,bed-sd],1),SR);print('voice over rest dB',round(20*np.log10(rms(v[talk])/rms(bed[talk])),1))
fc="[0:a]highpass=f=110,equalizer=f=280:t=q:w=1:g=1,equalizer=f=3300:t=q:w=1.2:g=1,equalizer=f=7500:t=q:w=1:g=-1.5,deesser=i=0.35,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=110:makeup=3dB[v];[v]pan=stereo|c0=c0|c1=c0[vs];[vs][1:a]amix=inputs=2:normalize=0"
base=['ffmpeg','-y','-hide_banner','-i','v.wav','-i','b.wav'];r=subprocess.run(base+['-filter_complex',fc+',loudnorm=I=-14:TP=-1.5:print_format=json','-f','null','-'],capture_output=True,text=True).stderr;j=json.loads(r[r.rindex('{'):r.rindex('}')+1]);g=-14-float(j['input_i'])
for lim in(.8,.72,.64):
    subprocess.run(base+['-v','error','-filter_complex',fc+f',volume={g:.2f}dB,aresample=192000,alimiter=limit={lim}:attack=2:release=60:level=0,aresample=48000[o]','-map','[o]','-c:a','pcm_s16le','mix.wav'],check=True);subprocess.run(['ffmpeg','-y','-v','error','-i','mix.wav','-c:a','aac','-b:a','256k','pk.m4a'],check=True)
    r=subprocess.run(['ffmpeg','-hide_banner','-i','pk.m4a','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;I=re.findall(r'I:\s+(-?[\d.]+) LUFS',r)[-1];pk=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',r)[-1])
    if pk<=-1.1:break
print('LUFS',I,'peak',pk)
import shutil;shutil.copy('mix.wav',HERE+'/../rm/public/mix.wav')
