import React from 'react';
import {AbsoluteFill,Audio,Img,Sequence,spring,staticFile,useCurrentFrame,delayRender,continueRender} from 'remotion';
import edit from './edit.json';import {Captions} from './Captions';import {Flash} from './Wipes';
const FPS=edit.fps,C=edit.cuts as Record<string,number>,names=Object.keys(C).sort((a,b)=>C[a]-C[b]);
export const f0=(t:number)=>Math.ceil(t*FPS-1e-6);
const on=(l:number,w:string)=>edit.words.find(q=>q.line===l&&q.w.toLowerCase().replace(/[^a-z0-9']/g,'')===w)!.s;
const h=delayRender('font');new FontFace('Lilita',`url(${staticFile('Lilita.ttf')})`).load().then(f=>{(document as any).fonts.add(f);continueRender(h)});
const p4=(n:number)=>String(n).padStart(4,'0');
const M=edit.marks as Record<string,number>,PUNCH:[number,number][]=[[M.gone,.03],[M.pie,.04],[M.bonk,.04],[M.pants,.035],[M.pop,.03],[M.boom,.05],[M.land,.07]];
const Shot:React.FC<{name:string,from:number}>=({name,from})=>{const f=useCurrentFrame(),g=f+from,t=g/FPS;let s=1.012,x=0,y=0;
  for(const [a,k] of PUNCH){const u=t-a;if(u>=0&&u<.6){s+=k*Math.exp(-u*7);x+=k*150*Math.exp(-u*9)*Math.sin(u*75);y+=k*190*Math.exp(-u*9)*Math.cos(u*62)}}
  if(name==='q'){s=1;x=y=0}
  return <AbsoluteFill><Img src={staticFile(name==='q'?`hf/q/${p4(f+1)}.jpg`:`f3/${p4(g+1)}.jpg`)} style={{width:1080,height:1920,transform:`translate(${x}px,${y}px) scale(${s})`}}/></AbsoluteFill>};
const pop=(t:number,a:number,d=.2)=>{if(t<a)return 0;const u=Math.min(1,(t-a)/d);return 1+2.7*(u-1)**3+1.7*(u-1)**2};
// what the liars say: one speech bubble per lie
const Bubble:React.FC<{a:number,b:number,x:number,y:number,tail:number,text:string,fs?:number,r?:number}>=({a,b,x,y,tail,text,fs=78,r=-2})=>{const t=useCurrentFrame()/FPS;if(t<a||t>=b)return null;const s=pop(t,a)*Math.min(1,(b-t)/.08);
  return <div style={{position:'absolute',left:x,top:y,transform:`translate(-50%,-50%) scale(${s}) rotate(${r}deg)`,fontFamily:'Lilita',fontSize:fs,lineHeight:1.02,color:'#23152F',background:'#FFFDF7',padding:'26px 40px 30px',borderRadius:46,border:'9px solid #140c28',textAlign:'center',whiteSpace:'pre',boxShadow:'0 14px 0 rgba(20,12,40,.55)'}}>{text}<svg width={70} height={62} style={{position:'absolute',left:`calc(50% + ${tail-35}px)`,bottom:-56}}><path d="M8 0L30 52L62 0" fill="#FFFDF7" stroke="#140c28" strokeWidth={9} strokeLinejoin="round"/><path d="M10 -6H60V3H10Z" fill="#FFFDF7"/></svg></div>};
// Mom's words come back to him: a warm frame around the memory
const Memory:React.FC=()=>{const t=useCurrentFrame()/FPS,a=C.A,b=C.B;if(t<a||t>=b)return null;const u=Math.max(0,1-(t-a)/.3);return <AbsoluteFill><AbsoluteFill style={{background:'radial-gradient(ellipse 62% 56% at 50% 46%,transparent 55%,rgba(255,236,196,.9) 100%)'}}/><AbsoluteFill style={{background:'#FFF6E0',opacity:u}}/></AbsoluteFill>};
export const Film:React.FC=()=><AbsoluteFill style={{background:'#221046'}}>
    {names.map((n,i)=>{const a=f0(C[n]),b=i+1<names.length?f0(C[names[i+1]]):edit.N;return <Sequence key={n} from={a} durationInFrames={b-a} name={n}><Shot name={n} from={a}/></Sequence>})}
    <AbsoluteFill style={{background:'radial-gradient(ellipse 75% 62% at 50% 46%,transparent 62%,rgba(12,0,36,.17) 100%)'}}/>
    <Bubble a={on(1,'laugh')-.05} b={M.gone} x={690} y={300} tail={-60} text={'HA HA HA!'} fs={92}/>
    <Bubble a={C.p+.25} b={on(12,'until')-.04} x={560} y={300} tail={20} text={"I DON'T DO\nFUNNY."} fs={88}/>
    <Bubble a={on(27,'pee')+.05} b={C.F} x={560} y={215} tail={0} text={'I SHOULD HAVE\nGONE BEFORE!'} fs={78}/>
    <Memory/>
    <Captions/>
    <Flash at={M.land} hold={0} out={.16} peak={.55}/>
    <Audio src={staticFile('mix.wav')}/>
  </AbsoluteFill>;
