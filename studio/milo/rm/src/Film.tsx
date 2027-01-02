import React from 'react';
import {AbsoluteFill,Audio,Img,Sequence,spring,staticFile,useCurrentFrame,delayRender,continueRender} from 'remotion';
import edit from './edit.json';import {Captions} from './Captions';import {Flash} from './Wipes';
const FPS=edit.fps,C=edit.cuts as Record<string,number>,names=Object.keys(C).sort((a,b)=>C[a]-C[b]);
export const f0=(t:number)=>Math.ceil(t*FPS-1e-6);
const on=(l:number,w:string)=>edit.words.find(q=>q.line===l&&q.w.toLowerCase().replace(/[^a-z0-9']/g,'')===w)!.s;
const h=delayRender('font');new FontFace('Lilita',`url(${staticFile('Lilita.ttf')})`).load().then(f=>{(document as any).fonts.add(f);continueRender(h)});
const p4=(n:number)=>String(n).padStart(4,'0');
const GR=edit.grow as number[],PUNCH:[number,number][]=[...GR.map(t=>[t,.035] as [number,number]),[on(5,'snaps'),.04],[on(13,'burst')-.1,.06]];
const Shot:React.FC<{name:string,from:number}>=({name,from})=>{const f=useCurrentFrame(),g=f+from,t=g/FPS;let s=1.012,x=0,y=0;
  for(const [a,k] of PUNCH){const u=t-a;if(u>=0&&u<.6){s+=k*Math.exp(-u*7);x+=k*150*Math.exp(-u*9)*Math.sin(u*75);y+=k*190*Math.exp(-u*9)*Math.cos(u*62)}}
  if(name==='r'){s=1;x=y=0}
  return <AbsoluteFill><Img src={staticFile(name==='r'?`hf/r/${p4(f+1)}.jpg`:`f3/${p4(g+1)}.jpg`)} style={{width:1080,height:1920,transform:`translate(${x}px,${y}px) scale(${s})`}}/></AbsoluteFill>};
const pop=(t:number,a:number,d=.2)=>{if(t<a)return 0;const u=Math.min(1,(t-a)/d);return 1+2.7*(u-1)**3+1.7*(u-1)**2};
// what the liars say: one speech bubble per lie
const Bubble:React.FC<{a:number,b:number,x:number,y:number,tail:number,text:string,fs?:number,r?:number}>=({a,b,x,y,tail,text,fs=78,r=-2})=>{const t=useCurrentFrame()/FPS;if(t<a||t>=b)return null;const s=pop(t,a)*Math.min(1,(b-t)/.08);
  return <div style={{position:'absolute',left:x,top:y,transform:`translate(-50%,-50%) scale(${s}) rotate(${r}deg)`,fontFamily:'Lilita',fontSize:fs,lineHeight:1.02,color:'#23152F',background:'#FFFDF7',padding:'26px 40px 30px',borderRadius:46,border:'9px solid #140c28',textAlign:'center',whiteSpace:'pre',boxShadow:'0 14px 0 rgba(20,12,40,.55)'}}>{text}<svg width={70} height={62} style={{position:'absolute',left:`calc(50% + ${tail-35}px)`,bottom:-56}}><path d="M8 0L30 52L62 0" fill="#FFFDF7" stroke="#140c28" strokeWidth={9} strokeLinejoin="round"/><path d="M10 -6H60V3H10Z" fill="#FFFDF7"/></svg></div>};
const Inch:React.FC<{at:number,x:number,y:number,text?:string,hold?:number,fs?:number}>=({at,x,y,text='+1 INCH',hold=.75,fs=104})=>{const t=useCurrentFrame()/FPS,u=t-at;if(u<0||u>hold)return null;return <div style={{position:'absolute',left:x,top:y-70*(1-Math.exp(-u*5)),transform:`translate(-50%,-50%) scale(${pop(t,at,.16)}) rotate(-4deg)`,opacity:Math.min(1,(hold-u)/.15),fontFamily:'Lilita',fontSize:fs,color:'#3BE07A',whiteSpace:'nowrap',WebkitTextStroke:`${fs*.2}px #140c28`,paintOrder:'stroke fill' as any,textShadow:'0 9px 0 rgba(20,12,40,.95)'}}>{text}</div>};
const LIES:[string,number,number,number][]=[["I'M A NINJA!",290,420,-5],["I WRESTLED\nA BEAR!",770,430,4],["MY DOG\nCAN DRIVE!",280,520,-3],["I NEVER\nSNORE!",790,400,5],["I SPEAK\nDOLPHIN!",290,420,-4],["I INVENTED\nMONDAYS!",770,450,3],["I'M 9 FEET\nTALL!",290,520,-4],["I'VE BEEN\nTO THE SUN!",760,400,4]];
const Climb:React.FC=()=>{const t=useCurrentFrame()/FPS,a=C.n,b=C.o;if(t<a||t>=b)return null;const u=(t-a)/(b-a),n=Math.round(3+197*Math.min(1,u*1.06)**1.9),step=(b-a-.1)/LIES.length;
  return <AbsoluteFill>{LIES.map(([s,x,y,r],i)=><Bubble key={i} a={a+.08+i*step} b={Math.min(b,a+.08+(i+1.7)*step)} x={x} y={y} tail={x<540?60:-60} text={s} fs={60} r={r}/>)}
    <div style={{position:'absolute',left:0,width:1080,top:150,textAlign:'center'}}><span style={{display:'inline-block',fontFamily:'Lilita',fontSize:96,color:'#3A1F0A',background:'#FFD23F',borderRadius:34,padding:'4px 44px 12px',boxShadow:'inset 0 7px 0 rgba(255,255,255,.35),0 14px 0 #C98A12',transform:`scale(${1+.05*Math.abs(Math.sin(t*16))})`}}>LIES: {n}</span></div></AbsoluteFill>};
export const Film:React.FC=()=><AbsoluteFill style={{background:'#221046'}}>
    {names.map((n,i)=>{const a=f0(C[n]),b=i+1<names.length?f0(C[names[i+1]]):edit.N;return <Sequence key={n} from={a} durationInFrames={b-a} name={n}><Shot name={n} from={a}/></Sequence>})}
    <AbsoluteFill style={{background:'radial-gradient(ellipse 75% 62% at 50% 46%,transparent 62%,rgba(12,0,36,.17) 100%)'}}/>
    <Bubble a={0} b={GR[1]-.12} x={560} y={300} tail={10} text={'I LOVE MONDAYS!'}/><Bubble a={GR[1]-.1} b={GR[2]-.14} x={560} y={260} tail={10} text={'I NEVER SNORE!'}/><Bubble a={GR[2]-.12} b={C.b} x={560} y={190} tail={10} text={'I READ THE TERMS\nAND CONDITIONS!'} fs={72}/>
    <Bubble a={C.c+.1} b={C.d} x={540} y={330} tail={0} text={"IT'S JUST\nTHE SHOES!"} fs={96}/>
    <Climb/>
    <Inch at={GR[0]} x={850} y={1060} hold={.6}/><Inch at={GR[1]} x={850} y={1080} hold={.7}/><Inch at={GR[2]} x={850} y={1120}/>
    <Inch at={GR[3]} x={400} y={230} hold={1}/><Inch at={GR[4]} x={330} y={330} hold={.7}/><Inch at={GR[5]} x={330} y={300} hold={.7}/><Inch at={GR[6]} x={420} y={330} hold={1.3} fs={120}/>
    <Captions/>
    <Flash at={on(13,'burst')-.1} hold={0} out={.16} peak={.55}/>
    <Audio src={staticFile('mix.wav')}/>
  </AbsoluteFill>;
