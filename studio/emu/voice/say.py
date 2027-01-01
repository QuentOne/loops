import json; from lib import *
F=1.415;FPS=30;TAIL=1.05;D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../3d/')
L=[("In this world, birds go to war with humans... and win!",[("In",0),("this",1),("world,",0),("birds",1),("go",0),("to",0),("war",1),("with",0),("humans...",0),("and",0),("win!",1)],.34),("Oh, wait.",[("Oh",0),("wait...",0)],.2),("That's our world!",[("That's",0),("our",1),("world!",1)],0)]
def times(a,want):
    q=R.create_stream();q.accept_waveform(16000,np.concatenate([np.zeros(4800,'f'),sg.resample_poly(a,2,3).astype('f'),np.zeros(4800,'f')]));R.decode_stream(q);W=[]
    for t,s in zip(q.result.tokens,q.result.timestamps):
        if t[0] in ' \u2581' or not W:W.append([norm(t.strip(' \u2581')),s-.3+.089])
        else:W[-1][0]+=norm(t)
    t=[None]*len(want)
    for b in difflib.SequenceMatcher(None,want,[w for w,_ in W],autojunk=False).get_matching_blocks():
        for i in range(b.size):t[b.a+i]=W[b.b+i][1]
    t[0]=.013;kn=[i for i in range(len(t)) if t[i] is not None];return np.maximum.accumulate(np.interp(range(len(t)+1),kn+[len(t)],[t[i] for i in kn]+[len(a)/SR-.04]))
out=[];pos=0;words=[]
for li,(t,ws,gap) in enumerate(L):
    c=[take(t,'Trevor',500*li+k+7) for k in range(24)];med=np.median([x[2] for x in c]);a,acc,m,s=max(c,key=lambda x:x[1]*10+min(x[3],5.5)*.8-abs(np.log(x[2]/med))*2)
    T=times(a,[norm(w) for w,_ in ws])/F
    y=sg.resample_poly(a*.1/np.sqrt((a[np.abs(a)>.03*np.abs(a).max()]**2).mean()),400,283);y[:240]*=np.linspace(0,1,240);y[-900:]*=np.linspace(1,0,900)
    for i,(w,h) in enumerate(ws):words.append(dict(w=w,say=w,s=round(pos+float(T[i]),3),e=round(pos+float(T[i+1]),3),line=li,hot=bool(h)))
    print(t,round(acc,2),'melody',round(float(s),2),round(len(y)/48000,2),'s');out+=[y,np.zeros(int(gap*48000))];pos+=(len(y)+int(gap*48000))/48000
N=int(np.ceil((pos+TAIL)*FPS));y=np.concatenate(out);y=np.pad(y,(0,N*1600-len(y)));sf.write(D+'voice.wav',y/np.abs(y).max()*.85,48000);e=np.array([np.sqrt((y[i*1600:i*1600+1600]**2).mean()) for i in range(N)]);json.dump(dict(fps=FPS,N=N,dur=N/FPS,words=words,env=[float(min(1,v/np.percentile(e[e>1e-4],92))) for v in e]),open(D+'timing.json','w'))
print(N,'frames',N/FPS,'s',[(w['w'],w['s']) for w in words]);print('heard',hear(sg.resample_poly(y,1,2)))
