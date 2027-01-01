import React from 'react';
import {AbsoluteFill,Audio,Img,Sequence,spring,staticFile,useCurrentFrame,delayRender,continueRender} from 'remotion';
import edit from './edit.json';import {Captions} from './Captions';import {Flash} from './Wipes';
const FPS=edit.fps,C=edit.cuts as Record<string,number>,names=Object.keys(C).sort((a,b)=>C[a]-C[b]);
export const f0=(t:number)=>Math.ceil(t*FPS-1e-6);
const on=(l:number,w:string)=>edit.words.find(q=>q.line===l&&q.w.toLowerCase().replace(/[^a-z0-9']/g,'')===w)!.s;
const h=delayRender('font');new FontFace('Lilita',`url(${staticFile('Lilita.ttf')})`).load().then(f=>{(document as any).fonts.add(f);continueRender(h)});
const p4=(n:number)=>String(n).padStart(4,'0');
const PUNCH:[number,number][]=[[on(0,'birds'),.04],[on(0,'war'),.06],[on(0,'win'),.07],[on(1,'wait')+.05,.05]];
const Shot:React.FC<{name:string,from:number}>=({name,from})=>{const f=useCurrentFrame(),g=f+from,t=g/FPS;let s=1.012,x=0,y=0;
  for(const [a,k] of PUNCH){const u=t-a;if(u>=0&&u<.6){s+=k*Math.exp(-u*7);x+=k*150*Math.exp(-u*9)*Math.sin(u*75);y+=k*190*Math.exp(-u*9)*Math.cos(u*62)}}
  if(name==='g'){s=1;x=y=0}
  return <AbsoluteFill><Img src={staticFile(name==='g'?`hf/g/${p4(f+1)}.jpg`:`f3/${p4(g+1)}.jpg`)} style={{width:1080,height:1920,transform:`translate(${x}px,${y}px) scale(${s})`}}/></AbsoluteFill>};
const Side:React.FC<{n:string,v:number,bg:string,d:string,x:number,hit:number}>=({n,v,bg,d,x,hit})=><div style={{position:'absolute',left:x,top:0,width:400,height:270,background:bg,borderRadius:34,boxShadow:`inset 0 7px 0 rgba(255,255,255,.35),inset 0 -12px 0 rgba(0,0,0,.18),0 18px 0 ${d},0 34px 40px rgba(10,0,30,.45)`,color:'#fff',textAlign:'center',transform:`scale(${1+.16*hit},${1-.18*hit})`}}><div style={{fontSize:66,lineHeight:'70px',paddingTop:16}}>{n}</div><div style={{fontSize:190,lineHeight:'165px',WebkitTextStroke:'14px #1b1030',paintOrder:'stroke fill' as any}}>{v}</div></div>;
const Score:React.FC=()=>{const f=useCurrentFrame(),t=f/FPS,a=C.c+.02,b=on(0,'win');if(t<a||t>=C.d)return null;const s=spring({frame:f-f0(a),fps:FPS,config:{damping:12,stiffness:240}}),hit=t>b?Math.exp(-(t-b)*7)*Math.sin((t-b)*24):0;
  return <div style={{position:'absolute',left:110,top:1310,width:860,height:270,fontFamily:'Lilita',transform:`scale(${.74*s})`}}><Side n="ARMY" v={0} bg="#8C7A3E" d="#544719" x={0} hit={0}/><Side n="EMUS" v={t>=b?1:0} bg="#E5322D" d="#8E1414" x={460} hit={hit}/></div>};
export const Film:React.FC=()=><AbsoluteFill style={{background:'#221046'}}>
    {names.map((n,i)=>{const a=f0(C[n]),b=i+1<names.length?f0(C[names[i+1]]):edit.N;return <Sequence key={n} from={a} durationInFrames={b-a} name={n}><Shot name={n} from={a}/></Sequence>})}
    <AbsoluteFill style={{background:'radial-gradient(ellipse 75% 62% at 50% 46%,transparent 62%,rgba(12,0,36,.17) 100%)'}}/>
    <Score/><Captions/>
    <Flash at={C.b} hold={0} out={.16} peak={.8}/><Flash at={C.c} hold={0} out={.16} peak={.6}/><Flash at={C.g} hold={.03} out={.22}/>
    <Audio src={staticFile('mix.wav')}/>
  </AbsoluteFill>;
