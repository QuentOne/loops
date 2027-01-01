import sys,re,difflib,numpy as np,soundfile as sf,sherpa_onnx as so,scipy.signal as sg
from phonon import Phonon
import os;S=os.environ['MODELS'].rstrip('/')+'/'; z=S+'sherpa-onnx-zipformer-small-en-2023-06-26/'; SR=24000
R=so.OfflineRecognizer.from_transducer(encoder=z+'encoder-epoch-99-avg-1.onnx',decoder=z+'decoder-epoch-99-avg-1.onnx',joiner=z+'joiner-epoch-99-avg-1.onnx',tokens=z+'tokens.txt',num_threads=1); P=Phonon(S+'phonon-31m-en')
norm=lambda w:re.sub(r"[^a-z']",'',w.lower())
def pitch(a):
    n,h=960,240;F=[];pk=np.abs(a).max()
    for i in range(0,len(a)-n,h):
        w=a[i:i+n]*np.hanning(n)
        if np.sqrt((w**2).mean())<.03*pk:continue
        r=np.fft.irfft(np.abs(np.fft.rfft(w,4*n))**2)[:n];k=48+np.argmax(r[48:343])
        if r[k]>.5*r[0]:F.append(SR/k)
    F=np.array(F or [140]);st=12*np.log2(F/np.median(F));st=st[np.abs(st)<11];return np.median(F),st.std()
def hear(a):
    q=R.create_stream();q.accept_waveform(16000,np.concatenate([np.zeros(4800,'f'),sg.resample_poly(a,2,3).astype('f'),np.zeros(4800,'f')]));R.decode_stream(q);return [norm(w) for w in q.result.text.split()]
def take(t,v,k):
    a=P.say(t,v,seed=k);on=np.where(np.abs(a)>.02*np.abs(a).max())[0];a=a[max(0,on[0]-300):on[-1]+900];acc=difflib.SequenceMatcher(None,[norm(w) for w in t.split()],hear(a),autojunk=False).ratio();m,s=pitch(a);return a,acc,m,s
