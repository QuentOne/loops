import React from 'react';import {AbsoluteFill,useCurrentFrame} from 'remotion';import edit from './edit.json';
const FPS=edit.fps,C=edit.cuts as Record<string,number>,names=Object.keys(C).sort((a,b)=>C[a]-C[b]);
type W={w:string,s:number,e:number,line:number,hot:boolean};const clean=(w:string)=>w.replace(/(?<!\.)[.,]$/,'');
// phrases of up to three words that break at punctuation and never straddle a cut
const shotAt=(t:number)=>names.filter(n=>C[n]<=t+.1).pop()!;
const G:W[][]=[];for(const w of edit.words as W[]){const g=G[G.length-1],p=g&&g[g.length-1];const len=g?g.reduce((a,q)=>a+clean(q.w).length+1,0):0;
  if(!g||p.line!==w.line||/[.,!?]$/.test(p.w)||g.length>=3||len+clean(w.w).length>15||shotAt(p.s)!==shotAt(w.s))G.push([w]);else g.push(w)}
const RED=new Set(['3:falls','5:snaps','5:rising','8:terrified','15:scared']),GREEN=new Set(['0:taller','10:inch','13:burst','18:inch']);
const col=(w:W)=>{const k=w.line+':'+w.w.toLowerCase().replace(/[^a-z0-9]/g,'');return RED.has(k)?'#FF5A4D':GREEN.has(k)?'#3BE07A':'#FFD23F'};
const Y:Record<string,number>={a:1560,b:1500,c:1500,d:1500,t:1500,u:1500,v:1560,r:1640,e:1500,f:1500,g:1500,h:1520,i:1500,j:1570,k:1570,l:1500,m:1520,n:1500,o:1560,p:1500,q:1540,s:1480};
export const Captions:React.FC=()=>{const t=useCurrentFrame()/FPS;let gi=-1;G.forEach((g,i)=>{if(g[0].s-.03<=t)gi=i});if(gi<0)return null;const g=G[gi],end=Math.min(Math.min(g[g.length-1].e,g[g.length-1].s+.8)+.32,G[gi+1]?G[gi+1][0].s-.03:1e9),sh=names.filter(n=>C[n]<=t+1e-6).pop()!;if(t>end||names.indexOf(sh)>names.indexOf(shotAt(g[0].s)))return null;
  const u=gi===0?1:Math.min(1,(t-g[0].s+.03)/.13),z=1+2.7*(u-1)**3+1.7*(u-1)**2;const y=Y[shotAt(g[0].s)]??1420,n=g.reduce((a,q)=>a+clean(q.w).length+1,0),fs=Math.min(gi===0?150:124,1720/Math.max(8,n));
  return <AbsoluteFill><div style={{position:'absolute',left:0,width:1080,top:y-100,height:200,display:'flex',alignItems:'center',justifyContent:'center',gap:fs*.42,fontFamily:'Lilita',fontSize:fs,transform:`scale(${.6+.4*z})`}}>
    {g.map((w,i)=>{const on=t>=w.s-.03,act=on&&(i+1>=g.length||t<g[i+1].s-.03),q=Math.max(0,t-w.s+.03),b=act?1+.17*Math.sin(Math.min(1,q/.16)*Math.PI*.62)+(w.hot?.08:0):1,c=w.hot&&on?col(w):act?'#FFD23F':'#fff';const tx=w.hot?clean(w.w).toUpperCase():clean(w.w);
      return <span key={i} style={{display:'inline-block',margin:w.hot?'0 .10em':0,color:c,transform:`translateY(${act?-7:0}px) scale(${b})`,WebkitTextStroke:`${fs*.2}px #140c28`,paintOrder:'stroke fill' as any,textShadow:'0 9px 0 rgba(20,12,40,.95)'}}>{tx}</span>})}</div></AbsoluteFill>};
