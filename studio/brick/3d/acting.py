"""Cut list and faces, all hung on words."""
import json,os,re
HERE=os.path.dirname(os.path.abspath(__file__));D=json.load(open(HERE+'/timing.json'));WD=D['words'];ENV=D['env'];FPS=D['fps'];N=D['N'];DUR=N/FPS
_n=lambda w:re.sub(r"[^a-z0-9%$]",'',w.lower())
def on(line,word,nth=1,end=False):
    m=[w for w in WD if w['line']==line and _n(w['w'])==_n(word)];assert len(m)>=nth,f'line {line} has no {word} #{nth}';return m[nth-1]['e' if end else 's']
st=lambda l:min(w['s'] for w in WD if w['line']==l)
en=lambda l:max(w['e'] for w in WD if w['line']==l)
C=dict(a=0,b=st(1)-.08,d=st(2)-.08,e=st(3)-.08,f=st(4)-.08,q=st(5)-.06,g=on(5,'kids')-.05,i=st(6)-.08,j=st(8)-.08,k=st(9)-.08,l=on(9,'past')-.06,m=st(10)-.08,n=st(11)-.08,p=st(12)-.08,r=st(13)-.08,s=on(13,'except')-.05,t=st(15)-.08,u=on(15,'grandpa')-.05,v=st(16)-.08,w=st(17)-.06,x=st(18)-.08,y=st(19)-.06,z=st(20)-.08,A=st(21)-.08,B=st(22)-.06,D=st(26)-.05,E=st(27)-.05,F=st(23)-.08,G=on(23,'pulled')-.05,H=st(24)-.08,I=on(24,'but')-.05)
FLAT=('q',)
SHOTS=sorted(C.items(),key=lambda k:k[1]);z=(0,0);o=on
# moments shared by picture, sound and edit
GONE=o(1,'gone')-.08;PIE=o(8,'funny')-.02;BONK=o(5,'brick');LAUGH=o(9,'laughed');PANTS=o(12,'on',2)+.05;POP=en(12)+.12;BOOM=o(23,'boom');LAND=C['G']+.16;END=en(24)+.12
TALK=dict(mom=(7,),sis=(17,),brick=(22,25,26,27))
F=dict(
 brick=[(0,'flat',(.7,.3)),(C['b'],'puzzled',(.6,.5)),(C['d'],'puzzled',(.3,1)),(C['e'],'flat',(.5,1)),(C['f'],'firm',(0,.4)),(o(4,'left'),'flat',z),(C['g'],'flat',(0,.5)),(BONK,'shock',(0,1)),(BONK+.35,'bored',(0,.6)),(C['i'],'sad',(.8,-.1)),(o(7,'love'),'puzzled',(.8,0)),(C['j'],'scared',(.7,.3)),(C['k'],'shock',(0,1)),(C['n'],'scared',z),(C['r'],'shock',(0,.8)),(C['s'],'scared',z),(en(13)-.1,'shock',z),(C['t'],'firm',(.2,1)),(C['v'],'angry',(0,1)),(C['x'],'scared',(0,.8)),(o(18,'life'),'puzzled',(0,.5)),(o(18,'happy')-.08,'grin',z),(C['y'],'happy',z),(C['z'],'happy',z),(o(20,'away'),'shock',(0,-.9)),(o(20,'remembered')-.05,'wow',(0,.6)),(C['A'],'sad',(.8,0)),(C['B'],'scared',(0,.2)),(C['D'],'scared',(.8,.6)),(C['F'],'shock',(0,-.9)),(C['G'],'firm',z),(C['H'],'flat',(0,.8)),(C['I'],'flat',(0,.9)),(o(24,'tied'),'smirk',(.5,.2)),(o(24,'brick'),'happy',z),(END+.55,'shock',(0,-.9)),(END+.95,'flat',z)],
 sis=[(0,'flat',(0,-.3)),(o(0,'happy')-.1,'happy',z),(C['j'],'grin',(-.8,.3)),(PIE,'wow',(-.8,.4)),(PIE+.3,'happy',z),(C['n'],'shock',(0,.5)),(o(11,'caught')+.1,'wow',(-.8,.2)),(C['p'],'happy',z),(C['u'],'scared',(0,-.8)),(o(15,'grabbed',2),'wow',(0,-.5)),(C['w'],'grin',(0,-.9)),(C['x'],'happy',z)],
 mom=[(0,'happy',z),(C['i'],'smirk',(-.8,.1)),(st(7)-.05,'grin',(-.8,.1)),(C['j'],'grin',(-.5,0)),(C['k'],'happy',z),(C['A'],'grin',(-.7,.1)),(C['B'],'happy',z)],
 clown=[(0,'grin',z),(PIE,'shock',z),(PIE+.4,'happy',z),(C['E'],'grin',z),(C['E']+.6,'scared',z),(C['F'],'shock',z),(C['H'],'happy',z)],
 fire=[(0,'firm',z),(C['n'],'firm',(.7,0)),(o(11,'felt'),'smirk',z),(o(11,'hero')-.05,'grin',z),(o(11,'floated'),'wow',(0,-.8)),(C['r'],'happy',z)],
 princ=[(0,'angry',z),(C['p'],'angry',z),(PANTS,'shock',(0,1)),(PANTS+.3,'bored',(0,.7)),(POP-.14,'smirk',(0,.6)),(POP,'happy',z)],
 gramps=[(0,'grin',z),(C['e'],'happy',z),(o(3,'so'),'grin',z),(C['u'],'firm',(0,1)),(o(15,'grabbed',2),'wow',(0,1)),(C['x'],'happy',z)],
 teach=[(0,'happy',z),(C['d'],'smirk',(-.4,-.4)),(o(2,'ceiling'),'grin',(0,.3)),(C['j'],'happy',z)],
 cow=[(0,'flat',(0,-.3)),(o(1,'smile')-.05,'grin',z),(o(1,'laugh'),'happy',z),(GONE,'wow',(0,-.8)),(C['j'],'happy',z)],
 ext=[(0,'happy',z)])
