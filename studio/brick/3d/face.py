"""Draws the sticker face for every frame from acting.py -> faces/f0001.png"""
import os,math,re,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw
from acting import *
import shutil
S=640;K=2;Q=S*K/1024;INK=(38,22,28,255)
#          eye height, white eyes, brow lift, brow tilt (+sad -angry), one-brow, mouth, blush
EX=dict(scared=(1.05,1,.9,.7,0,'wobble',0),wink=(1,4,.3,-.2,1,'side',1),grin=(1,0,.2,0,0,'grin',1),shock=(1.1,1,1,.25,0,'shock',0),sad=(.92,0,.2,.8,0,'sad',0),wow=(1.15,1,1.05,-.05,0,'wow',0),firm=(1,0,.05,-.45,0,'firm',0),flat=(.8,0,0,.2,0,'flat',0),bored=(.5,0,-.1,.05,0,'flat',0),puzzled=(1,0,.35,.1,1,'side',0),smirk=(.8,0,.3,0,1,'smirk',1),angry=(.9,0,-.25,-.85,0,'grit',0),happy=(1,2,.55,0,0,'grin',1),dizzy=(1,3,.3,.4,0,'wobble',0))
VOW={'ager':'e','teenager':'e','won':'o','poker':'o','without':'o','cards':'a','story':'o','annette':'e','norway':'e','eighteen':'e','impossible':'o','right':'a','time':'a','probably':'e','looked':'o','not':'a','just':'a','hold':'o','holding':'o','what':'a','think':'e','lose':'o','looze':'o','half':'a','your':'o','money':'e','you':'o','have':'a','to':'o','double':'a','out':'a','up':'a','down':'a','nope':'o','watch':'o','start':'a','now':'a','pile':'a','bounce':'a','worse':'o','climb':'a','so':'o',"don't":'o','chase':'e','big':'e','wins':'e','dodge':'o','losses':'o','smaller':'o','hole':'o','easier':'e','even':'e','break':'e','gain':'e','ninety':'a','fifty':'e','eleven':'e','stuck':'a','hundred':'a','ten':'e','nine':'a'}
talk=lambda who,t:[q for q in WD if q['line'] in TALK.get(who,()) and q['s']-.03<=t<q['e']+.05]
def state(who,i):
    FACE=F[who];t=i/FPS;k=max(j for j in range(len(FACE)) if FACE[j][0]<=t+1e-6);return (k,min(8,int((t-FACE[k][0])*FPS)),any(0<=t-(1.9+3.1*q+.8*math.sin(q*2.3+len(who)))<.11 for q in range(20)))
def draw(a_):
    who,i=a_;FACE=F[who];lash=who in('sis','mom','teach');t=i/FPS;k=max(j for j in range(len(FACE)) if FACE[j][0]<=t+1e-6);a=EX[FACE[k][1]];b=EX[FACE[max(0,k-1)][1]];u=min(1,(t-FACE[k][0])/.1) if k else 1;u=1-(1-u)**3;L=lambda j:b[j]+(a[j]-b[j])*u
    h,by,bt=L(0),L(2),L(3);white,one,mouth,blush=a[1],a[4],a[5],a[6];lk=[p+(q-p)*u for p,q in zip(FACE[max(0,k-1)][2],FACE[k][2])]
    im=Image.new('RGBA',(S*K,S*K),(0,0,0,0));d=ImageDraw.Draw(im);X=lambda v:v*Q
    def ell(x,y,rx,ry,c):d.ellipse([X(x-rx),X(y-ry),X(x+rx),X(y+ry)],fill=c)
    def stroke(P,w,c=INK):
        P=[(X(p),X(q)) for p,q in P];d.line(P,fill=c,width=int(w*Q),joint='curve')
        for p,q in(P[0],P[-1]):r=w*Q/2;d.ellipse([p-r,q-r,p+r,q+r],fill=c)
    bl=state(who,i)[2] and white<2;fx=lk[0]*16
    for s in(-1,1):
        x=512+s*165+fx;y=455-lk[1]*10
        if bl:stroke([(x-48,y+6),(x,y+20),(x+48,y+6)],19)
        elif white==1:ell(x,y,82,98*h,INK);ell(x,y,66,82*h,(255,)*4);px,py=x+lk[0]*26,y-lk[1]*30+4;ell(px,py,25,31,INK);ell(px-8,py-11,8,10,(255,)*4)
        elif white==2 or (white==4 and s<0):stroke([(x+58*math.cos(q),y+22-46*math.sin(q)) for q in[math.pi*j/14 for j in range(15)]],24)
        elif white==3:
            for q in(-1,1):stroke([(x-42,y-42*q),(x+42,y+42*q)],24)
        else:
            ell(x,y,46,68*h,INK)
            if h>.6:ell(x-13+lk[0]*10,y-24*h-lk[1]*8,15,18*h,(255,)*4);ell(x+14,y+26*h,7,8,(255,255,255,200))
            else:d.rectangle([X(x-60),X(y-80),X(x+60),X(y-12)],fill=(0,0,0,0));stroke([(x-56,y-14),(x+56,y-14)],17)
        lift=by+(.95 if one and s>0 else -.15 if one else 0);yb=y-(118 if white==1 else 92)-lift*34;tl=bt*34;stroke([(x-s*56,yb-tl),(x-s*5,yb-13),(x+s*54,yb+tl)],23)
        if lash and white in(0,1):
            for q in(0,1):stroke([(x+s*(40+q*8+(30 if white==1 else 0)),y-34+q*26),(x+s*(66+q*10+(30 if white==1 else 0)),y-54+q*30)],13)
        if who=='ann':
            for q in range(3):ell(x+s*(44+q*22),y+104+(q%2)*16,6,6,(196,110,70,190))
        if blush:ell(x+s*66,y+118,50,26,(240,96,92,110))
    w=talk(who,t);o=max(ENV[i],ENV[max(0,i-1)]*.75) if w else 0;vw=re.sub(r"[^a-z' ]",'',w[-1]['say'].lower()).split() if w else [];v=VOW.get(vw[-1] if vw else '', 'a' if vw and 'a' in vw[-1] else 'e');my=655;mx=512+fx*.6;R=(60,14,26,255);TG=(238,104,112,255)
    def hole(rx,ry,cy=my,tongue=1,teeth=1,smile=0):
        box=Image.new('L',im.size,0);g=ImageDraw.Draw(box);bb=[X(mx-rx),X(cy-ry),X(mx+rx),X(cy+ry)];g.pieslice(bb,0,180,fill=255) if smile else g.ellipse(bb,fill=255);inn=Image.new('RGBA',im.size,R);g=ImageDraw.Draw(inn)
        if tongue:g.ellipse([X(mx-rx*.7),X(cy+ry*.35),X(mx+rx*.7),X(cy+ry*1.7)],fill=TG)
        if teeth:g.rectangle([X(mx-rx),X(cy-ry),X(mx+rx),X(cy-ry*(0 if smile else .55)+(ry*.28 if smile else 0))],fill=(255,)*4)
        im.paste(inn,(0,0),box)
    if o>.22:
        big=1.25 if mouth in('shock','wow','wobble') else .88
        hole(44+10*o,(30+38*o)*big,teeth=0) if v=='o' else hole(78,(28+62*o)*big) if v=='a' else hole(100,(20+34*o)*big)
    elif mouth=='grin':hole(118,96,my-34,smile=1)
    elif mouth in('shock','wow'):hole(58,64,teeth=0)
    elif mouth=='sad':stroke([(mx+77*math.cos(q),my+34-46*math.sin(q)) for q in[math.pi*j/16 for j in range(17)]],21)
    elif mouth=='smirk':stroke([(mx-82,my+6),(mx-12,my+16),(mx+48,my+4),(mx+90,my-24)],21)
    elif mouth=='side':stroke([(mx-30,my+14),(mx+30,my-4),(mx+76,my+2)],21)
    elif mouth=='wobble':stroke([(mx-90+q*15,my+14*math.sin(q*1.3)) for q in range(13)],19)
    elif mouth=='grit':
        d.rounded_rectangle([X(mx-88),X(my-34),X(mx+88),X(my+34)],X(26),fill=(255,)*4,outline=INK,width=int(16*Q));stroke([(mx-76,my),(mx+76,my)],11)
        for q in(-38,0,38):stroke([(mx+q,my-24),(mx+q,my+24)],11)
    elif mouth=='firm':stroke([(mx-64,my),(mx+64,my)],21)
    else:stroke([(mx-72,my+4),(mx,my-2),(mx+72,my+4)],21)
    if FACE[k][1]=='scared' or who=='kid' and FACE[k][1]=='flat':y0=372+70*((t*.9)%1 if FACE[k][1]=='scared' else 0);d.polygon([(X(806),X(y0-46)),(X(780),X(y0+6)),(X(832),X(y0+6))],fill=(140,214,255,255));ell(806,y0+12,27,27,(140,214,255,255))
    im.resize((S,S),Image.LANCZOS).save(f'faces/{who}/f{i+1:04d}.png',compress_level=1)
def job(who):
    os.makedirs('faces/'+who,exist_ok=True);seen={}
    for i in range(N):
        if talk(who,i/FPS):draw((who,i));continue
        k=state(who,i)+((round(i*.9/FPS%1,1),) if who=='kid' else ())
        if k in seen:shutil.copyfile(f'faces/{who}/f{seen[k]+1:04d}.png',f'faces/{who}/f{i+1:04d}.png')
        else:draw((who,i));seen[k]=i
if __name__=='__main__':
    with Pool(os.cpu_count()) as p:p.map(job,list(F),chunksize=1)
