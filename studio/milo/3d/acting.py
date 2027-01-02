"""Cut list, growth moments and faces, all hung on words."""
import json,os,re
HERE=os.path.dirname(os.path.abspath(__file__));D=json.load(open(HERE+'/timing.json'));WD=D['words'];ENV=D['env'];FPS=D['fps'];N=D['N'];DUR=N/FPS
_n=lambda w:re.sub(r"[^a-z0-9%$]",'',w.lower())
def on(line,word,nth=1,end=False):
    m=[w for w in WD if w['line']==line and _n(w['w'])==_n(word)];assert len(m)>=nth,f'line {line} has no {word} #{nth}';return m[nth-1]['e' if end else 's']
st=lambda l:min(w['s'] for w in WD if w['line']==l)
en=lambda l:max(w['e'] for w in WD if w['line']==l)
C=dict(a=0,b=st(1)-.08,c=on(1,'and')-.05,d=st(2)-.08,r=on(2,'so')-.05,t=st(20)-.08,e=st(3)-.1,f=on(3,'and')-.05,g=st(4)-.08,h=on(4,'and')-.05,i=st(5)-.08,u=st(21)-.08,j=st(6)-.08,k=st(8)-.08,l=st(10)-.08,m=st(11)-.08,n=st(23)-.08,o=on(13,'they')-.05,v=st(24)-.08,p=st(14)-.08,q=st(16)-.08,s=st(18)-.1)
FLAT=('r',)
SHOTS=sorted(C.items(),key=lambda k:k[1]);z=(0,0)
# every growth spurt: the picture, the +1 INCH sticker and the sound all use these times
GA=[.3,on(0,'lie')+.05,on(0,'taller')];GL=on(10,'inch');GM=[on(12,'astronaut')+.1,on(12,'soup')+.05];GS=on(18,'inch')+.05;GROW=[*GA,GL,*GM,GS]
MUG=on(20,'cup')-.06
TALK=dict(milo=(9,12,17),girl=(7,15))
F=dict(
 cow=[(0,'grin',z),(C['d'],'flat',z),(C['e'],'shock',z),(C['g'],'sad',(0,-.8)),(C['o'],'shock',(0,.3))],
 lady=[(0,'bored',z),(C['d'],'smirk',z),(C['f'],'shock',z),(C['g'],'scared',(0,-.6)),(C['o'],'wow',(0,.3))],
 mayor=[(0,'smirk',(0,-.4)),(C['f'],'scared',z),(C['o'],'shock',z)],
 milo=[(0,'wow',(.7,.6)),(C['d'],'flat',z),(C['t'],'flat',z),(MUG,'shock',(0,1)),(MUG+.35,'bored',(0,.9)),(C['g'],'scared',(0,-.8)),(C['h'],'scared',(.3,-.9)),(C['i'],'happy',z),(on(5,'snaps'),'shock',(0,1)),(on(5,'water'),'scared',(.3,-.8)),(C['k'],'scared',(.8,0)),(on(8,'lies')-.05,'puzzled',(.9,.2)),(st(9)-.05,'grin',(.5,.1)),(C['l'],'grin',(.6,0)),(GL,'wow',(0,-.5)),(st(22)+.1,'puzzled',(.3,.9)),(on(22,'idea')-.05,'grin',(.6,.1)),(C['m'],'smirk',(.7,.5)),(st(12)-.05,'grin',z),(C['n'],'happy',z),(C['o'],'wow',(0,.5)),(C['v'],'grin',z),(C['v']+1.2,'puzzled',(-.9,0)),(C['p'],'grin',z),(st(15),'flat',(.9,.3)),(C['q'],'smirk',(.8,.2)),(st(17),'grin',(.3,0)),(C['s'],'smirk',z),(GS,'shock',(0,-.4)),(GS+.6,'puzzled',(.9,.2))],
 girl=[(0,'happy',z),(on(3,'falls')-.05,'shock',z),(C['i'],'sad',z),(on(5,'finds'),'wow',(-.7,.4)),(on(5,'snaps'),'shock',(0,1)),(on(5,'water'),'scared',(0,-.8)),(C['j'],'sad',(-.5,.3)),(C['l'],'sad',(-.8,.4)),(GL,'wow',(-.8,.7)),(C['m'],'wow',(-.5,0)),(st(12),'happy',z),(C['o'],'happy',z),(C['p'],'grin',(-.8,0)),(C['s'],'grin',(-.8,0)),(GS,'wow',(-.9,-.3)),(GS+.55,'flat',(-.9,0)),(GS+.95,'smirk',(0,0))])
