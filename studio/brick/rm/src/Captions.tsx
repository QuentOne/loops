import React from 'react';import {AbsoluteFill,useCurrentFrame} from 'remotion';import edit from './edit.json';
const FPS=edit.fps,C=edit.cuts as Record<string,number>,names=Object.keys(C).sort((a,b)=>C[a]-C[b]);
type W={w:string,s:number,e:number,line:number,hot:boolean};const clean=(w:string)=>w.replace(/(?<!\.)[.,]$/,'');
// one word at a time, 70% down the frame
const shotAt=(t:number)=>names.filter(n=>C[n]<=t+.1).pop()!;
const G:W[][]=[];for(const w of edit.words as W[]){const g=G[G.length-1],p=g&&g[g.length-1];const len=g?g.reduce((a,q)=>a+clean(q.w).length+1,0):0;
  if(!g||p.line!==w.line||/[.,!?]$/.test(p.w)||g.length>=1||len+clean(w.w).length>15||shotAt(p.s)!==shotAt(w.s))G.push([w]);else g.push(w)}
const RED=new Set(['1:gone','9:space','10:worried','13:nobody','22:worried','23:boom']),GREEN=new Set(['0:float','18:happy','19:left']);
const col=(w:W)=>{const k=w.line+':'+w.w.toLowerCase().replace(/[^a-z0-9]/g,'');return RED.has(k)?'#FF5A4D':GREEN.has(k)?'#3BE07A':'#FFD23F'};
const Y:Record<string,number>={q:1665,e:1560,v:1600,z:1600,F:1600,H:1620};
export const Captions:React.FC=()=>{const t=useCurrentFrame()/FPS;let gi=-1;G.forEach((g,i)=>{if(g[0].s-.03<=t)gi=i});if(gi<0)return null;const g=G[gi],end=Math.min(Math.min(g[g.length-1].e,g[g.length-1].s+.8)+.32,G[gi+1]?G[gi+1][0].s-.03:1e9),sh=names.filter(n=>C[n]<=t+1e-6).pop()!;if(t>end||names.indexOf(sh)>names.indexOf(shotAt(g[0].s)))return null;
  const u=gi===0?1:Math.min(1,(t-g[0].s+.03)/.13),z=1+2.7*(u-1)**3+1.7*(u-1)**2;const y=Y[shotAt(g[0].s)]??1345,n=g.reduce((a,q)=>a+clean(q.w).length+1,0),fs=Math.min(150,1720/Math.max(8,n));
  return <AbsoluteFill><div style={{position:'absolute',left:0,width:1080,top:y-100,height:200,display:'flex',alignItems:'center',justifyContent:'center',gap:fs*.42,fontFamily:'Lilita',fontSize:fs,transform:`scale(${.6+.4*z})`}}>
    {g.map((w,i)=>{const on=t>=w.s-.03,act=on&&(i+1>=g.length||t<g[i+1].s-.03),q=Math.max(0,t-w.s+.03),b=act?1+.17*Math.sin(Math.min(1,q/.16)*Math.PI*.62)+(w.hot?.08:0):1,c=w.hot&&on?col(w):'#fff';const tx=w.hot?clean(w.w).toUpperCase():clean(w.w);
      return <span key={i} style={{display:'inline-block',margin:w.hot?'0 .10em':0,color:c,transform:`translateY(${act?-7:0}px) scale(${b})`,WebkitTextStroke:`${fs*.2}px #140c28`,paintOrder:'stroke fill' as any,textShadow:'0 9px 0 rgba(20,12,40,.95)'}}>{tx}</span>})}</div></AbsoluteFill>};
