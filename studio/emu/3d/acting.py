"""Cut list and faces, hung on words."""
import json,os,re
HERE=os.path.dirname(os.path.abspath(__file__));D=json.load(open(HERE+'/timing.json'));WD=D['words'];ENV=D['env'];FPS=D['fps'];N=D['N'];DUR=N/FPS
_n=lambda w:re.sub(r"[^a-z0-9%$']",'',w.lower())
def on(line,word,nth=1,end=False):
    m=[w for w in WD if w['line']==line and _n(w['w'])==_n(word)];assert len(m)>=nth,f'line {line} has no {word} #{nth}';return m[nth-1]['e' if end else 's']
st=lambda l:min(w['s'] for w in WD if w['line']==l)
en=lambda l:max(w['e'] for w in WD if w['line']==l)
C=dict(a=0,b=on(0,'war')-.10,c=on(0,'and')-.06,d=st(1)-.10,g=st(2)-.10)
FLAT=('g',)
SHOTS=sorted(C.items(),key=lambda k:k[1]);z=(0,0);W8=on(1,'wait')
F=dict(host=[(0,'angry',z),(C['b']+.45,'shock',(-.6,0)),(C['c'],'shock',z),(C['d'],'flat',z),(W8+.16,'puzzled',(.9,.1)),(W8+.40,'scared',(1,.25))],
 mate=[(0,'firm',z),(C['b']+.3,'shock',(-.8,0)),(C['c'],'scared',z),(C['d'],'flat',z)])
