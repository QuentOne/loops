"""src/*.js + word times -> one HyperFrames project per scene in p/"""
import json,os,shutil,sys
HF=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HF+'/../3d')
from acting import *
import acting
nx={k:(SHOTS[i+1][1] if i+1<len(SHOTS) else DUR) for i,(k,_) in enumerate(SHOTS)};HA=.2
import math
fr=lambda t:math.ceil(t*FPS-1e-6)/FPS # first frame on or after t
S={}
def sc(n,a,b,V,css='',body='',js=(),bg='<div class="fill room" id="bg"></div>'):
    a=fr(a);d=fr(b)-a;S[n]=dict(start=a,dur=d);V=dict({'DUR':d},**{k:([x-a for x in v] if isinstance(v,list) else v-a) for k,v in V.items()});p=f'{HF}/p/{n}';os.makedirs(p,exist_ok=True)
    if os.path.islink(p+'/assets') or os.path.exists(p+'/assets'):shutil.rmtree(p+'/assets')
    shutil.copytree(HF+'/common/assets',p+'/assets')
    open(p+'/index.html','w').write(f'''<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="assets/kit.css"><style>{css}</style><script src="assets/gsap.min.js"></script>{''.join(f'<script src="assets/{j}"></script>' for j in js)}</head><body><div id="root" data-composition-id="root" data-width="1080" data-height="1920" data-fps="30" data-duration="{d:.4f}" data-start="0">{bg}{body}<div id="fl" class="fill" style="background:#fff;opacity:0;z-index:99;pointer-events:none"></div></div><script src="assets/kit.js"></script><script>const {','.join(f'{k}={json.dumps([round(x,4) for x in v] if isinstance(v,list) else round(v,4))}' for k,v in V.items())};
{EX.get(n,'')}
{open(f'{HF}/src/{n}.js').read()}</script></body></html>''')
GEO=('d3-array.min.js','d3-geo.min.js','topojson-client.min.js','world.js');EX={}
sc('q',C['q'],C['g'],dict(EV=on(5,'everything')),body='<div id="w" class="fill"></div>')
json.dump(dict(scenes=S,cuts={k:round(v,4) for k,v in SHOTS},words=WD,dur=DUR,N=N,fps=FPS,marks=dict(gone=GONE,pie=PIE,bonk=BONK,pants=PANTS,pop=POP,boom=BOOM,land=LAND,end=END)),open(HF+'/edit.json','w'));shutil.copy(HF+'/edit.json',HF+'/../rm/src/edit.json');print(S)
