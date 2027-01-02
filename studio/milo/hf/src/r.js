// the town's height chart: the mayor goes off the top, then the camera drops to Milo
const rays=el('rays',$('#bg')),w=$('#w');w.style.transformOrigin='830px 1430px';
const grid=el('abs',w);for(let i=0;i<26;i++){const y=1430-i*150;const l=el('abs',grid);l.style.cssText=`left:0;top:${y}px;width:1080px;height:${i%2?3:6}px;background:rgba(255,255,255,${i%2?.10:.2})`}
const floor=el('abs',w);floor.style.cssText='left:-600px;top:1430px;width:2300px;height:900px;background:#2C1858;border-top:12px solid #8C6BE0';
function man(x,k,h,c){ // blocky figure whose legs are as long as the lies
  const e=el('abs',w),b=(l,t,W,H,bg,r=12)=>{const d=el('abs',e);d.style.cssText=`left:${l*k}px;top:${t*k}px;width:${W*k}px;height:${H*k}px;background:${bg};border-radius:${r*k}px;box-shadow:inset ${-8*k}px ${-8*k}px 0 rgba(0,0,0,.14)`;return d};
  const leg=h/k-250;e.style.left=x-90*k+'px';e.style.top=1430-h+'px';e.style.width=180*k+'px';e.style.height=h+'px';e.style.transformOrigin='50% 100%';
  b(38,248,48,leg,c.legs,8);b(94,248,48,leg,c.legs,8);b(0,126,34,112,c.top);b(146,126,34,112,c.top);b(30,118,120,140,c.top);b(34,4,112,112,c.skin,30);
  b(32,-8,116,44,c.hair,22);if(c.brim)b(14,24,152,14,c.brim,7);for(const q of [62,104])b(q,52,14,22,'#26161C',8);b(66,90,48,9,'#26161C',5);return e}
const A=man(210,1.35,2900,{top:'#2D3358',legs:'#3A4170',skin:'#F0B48A',hair:'#14161F',brim:'#14161F'}),B=man(545,1.1,1010,{top:'#8E6CC0',legs:'#51407A',skin:'#C98A5E',hair:'#2A1C16'}),M=man(850,.62,270,{top:'#FF8A3D',legs:'#3E5C8A',skin:'#F2B98E',hair:'#1AA6A0',brim:'#148780'});
const tag=(x,y,t,bg,d,fs,W)=>{const e=el('abs slab',w,t);e.style.cssText=`left:${x-W/2}px;top:${y}px;width:${W}px;height:${fs*1.45}px;line-height:${fs*1.4}px;text-align:center;font-size:${fs}px;background:${bg};--d:${d}`;return e};
const ta=tag(210,1490,'1,500 FT','#E5322D','#8E1414',78,350),tb=tag(545,1490,'60 FT','#8E6CC0','#51407A',78,270),tm=tag(850,1490,'5 FT','#FFD23F','#C98A12',78,230);tm.style.color='#3A1F0A';
start(t=>{tf(rays,{r:t*9});const z=E.io(U(t,MA-.08,.42)),s=lerp(1,1.75,z)+.03*Math.max(0,t-MA);tf(w,{x:lerp(0,-270,z),y:lerp(-130,-330,z)+lerp(1300,0,E.io(U(t,0,.6))),s});
  [[A,0],[B,.07],[M,.14]].forEach(([e,a],i)=>tf(e,{sy:.25+.75*pop(t,a-.06,.3),sx:1,r:i<2?1.2*Math.sin(t*5+i):0}));[[ta,.16],[tb,.24],[tm,.32]].forEach(([e,a])=>tf(e,{s:pop(t,a)*(e===tm?1+.12*spr(t,MA,16,5):1)}))});
