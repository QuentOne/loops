const $=s=>document.querySelector(s),cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,u)=>a+(b-a)*u,U=(t,a,d)=>cl((t-a)/d);
const E={o:x=>1-(1-x)**3,i:x=>x*x*x,io:x=>x<.5?4*x*x*x:1-(2-2*x)**3/2,b:x=>1+2.7*(x-1)**3+1.7*(x-1)**2,l:x=>x};
const pop=(t,a,d=.24)=>t<a?0:E.b(U(t,a,d)),spr=(t,a,f=20,d=7)=>t>a?Math.exp(-(t-a)*d)*Math.sin((t-a)*f):0;
const rnd=i=>{let x=Math.sin(i*127.1+3.7)*43758.5453;return x-Math.floor(x)};
const tf=(e,o)=>{e.style.transform=`translate(${o.x||0}px,${o.y||0}px) rotate(${o.r||0}deg) scale(${Math.max(1e-4,(o.s??1)*(o.sx??1))},${Math.max(1e-4,(o.s??1)*(o.sy??1))})`+(o.ry!==undefined?` rotateY(${o.ry}deg)`:'');if(o.a!==undefined)e.style.opacity=o.a};
function el(cls,par,html=''){const e=document.createElement('div');e.className=cls;e.innerHTML=html;(par||$('#root')).appendChild(e);return e}
// slam: drops in big, squashes, settles
const slam=(t,a)=>{const u=U(t,a-.16,.16),q=spr(t,a,24,9);return{a:t<a-.16?0:1,s:t<a?lerp(2.6,1,u*u):1,sx:1+.16*q,sy:1-.2*q}};
function start(draw){window.addEventListener('hf-seek',e=>draw(e.detail.time));draw(0);window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});tl.to({x:0},{x:1,duration:DUR},0);window.__timelines.root=tl;window.__draw=draw}
