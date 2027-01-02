import json,os
os.environ.setdefault('ORT_THREADS','1')
from fractions import Fraction
from multiprocessing import get_context
from lib import *
HZ=190;FPS=30;TAIL=1.9;TAKES=14;MORE={17:24,22:24};D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../3d/') # Trevor, lifted to 190 Hz by plain resampling
L=[l.rstrip('\n').split('|') for l in open(D+'../script.txt') if l.strip() and l[0]!='#'];IDS=[int(l[0]) for l in L];L=[l[1:] for l in L] # pause after the line | text, *word* = coloured
def times(a,want):
    q=R.create_stream();q.accept_waveform(16000,np.concatenate([np.zeros(4800,'f'),sg.resample_poly(a,2,3).astype('f'),np.zeros(4800,'f')]));R.decode_stream(q);W=[]
    for t,s in zip(q.result.tokens,q.result.timestamps):
        if t[0] in ' \u2581' or not W:W.append([norm(t.strip(' \u2581')),s-.3+.089])
        else:W[-1][0]+=norm(t)
    t=[None]*len(want)
    for b in difflib.SequenceMatcher(None,want,[w for w,_ in W],autojunk=False).get_matching_blocks():
        for i in range(b.size):t[b.a+i]=W[b.b+i][1]
    t[0]=.013;kn=[i for i in range(len(t)) if t[i] is not None];return np.maximum.accumulate(np.interp(range(len(t)+1),kn+[len(t)],[t[i] for i in kn]+[len(a)/SR-.04]))
def job(x):li,k=x;return take(L[li][1].replace('*',''),'Trevor',500*IDS[li]+k+7)
if __name__=='__main__':
    with get_context("spawn").Pool(os.cpu_count()) as p:A=p.map(job,J:=[(l,k) for l in range(len(L)) for k in range(MORE.get(IDS[l],TAKES))],chunksize=2)
    best=[]
    for li in range(len(L)):
        c=[a for a,(l,_) in zip(A,J) if l==li];med=np.median([x[2] for x in A]);best.append(max(c,key=lambda x:x[1]*10+min(x[3],5.5)*.8-abs(np.log(x[2]/med))*14))
    F=HZ/np.median([x[2] for x in best for _ in range(len(x[0])//2400)]);q=Fraction(2/F).limit_denominator(300);F=2*q.denominator/q.numerator;print('pitch',round(F*np.median([x[2] for x in best])),'Hz, faster by',round(F,3))
    out=[];pos=0;words=[]
    for li,(gap,t) in enumerate(L):
        gap=float(gap);ws=t.split();a,acc,m,s=best[li];T=times(a,[norm(w) for w in ws])/F
        y=sg.resample_poly(a*.1/np.sqrt((a[np.abs(a)>.03*np.abs(a).max()]**2).mean()),q.numerator,q.denominator);y[:240]*=np.linspace(0,1,240);y[-900:]*=np.linspace(1,0,900)
        for i,w in enumerate(ws):words.append(dict(w=w.replace('*',''),say=w.replace('*',''),s=round(pos+float(T[i]),3),e=round(pos+float(T[i+1]),3),line=IDS[li],hot='*' in w))
        print('LOW ' if acc<.93 else 'ok  ',round(acc,2),'tune',round(float(s),1),round(float(m*F)),'Hz',t,'| heard:',' '.join(hear(a)));out+=[y,np.zeros(int(gap*48000))];pos+=(len(y)+int(gap*48000))/48000
    N=int(np.ceil((pos+TAIL)*FPS));y=np.concatenate(out);y=np.pad(y,(0,N*1600-len(y)));sf.write(D+'voice.wav',y/np.abs(y).max()*.85,48000);e=np.array([np.sqrt((y[i*1600:i*1600+1600]**2).mean()) for i in range(N)]);json.dump(dict(fps=FPS,N=N,dur=N/FPS,words=words,env=[float(min(1,v/np.percentile(e[e>1e-4],92))) for v in e]),open(D+'timing.json','w'))
    print(N,'frames',N/FPS,'s')
