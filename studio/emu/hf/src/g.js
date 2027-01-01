// the globe whips round and dives on Australia; TRUE STORY + 1932 slam in
const rays=el('rays',$('#bg')),W=topojson.feature(WORLD,WORLD.objects.countries),AU=W.features.find(f=>f.properties.name==='Australia'),land=topojson.merge(WORLD,WORLD.objects.countries.geometries),bord=topojson.mesh(WORLD,WORLD.objects.countries,(a,b)=>a!==b),cv=$('#c'),g=cv.getContext('2d');
const stars=[...Array(70)].map((_,i)=>[rnd(i)*1080,rnd(i+90)*1920,2+rnd(i+200)*4]);
const st=el('abs slab',0,'TRUE STORY!');st.style.cssText='left:110px;top:250px;width:860px;height:220px;line-height:214px;text-align:center;font-size:146px;color:#3A1F0A;background:#FFD23F;--d:#C98A12';
const yr=el('abs ink',0,'1932');yr.style.cssText='left:0;top:1180px;width:1080px;text-align:center;font-size:300px;line-height:300px;color:#FFD23F;letter-spacing:6px';
function globe(t){
  const sp=E.o(U(t,0,OU+.16)),zo=E.io(U(t,OU-.10,.42)),R=lerp(430,1180,zo)*(1+.03*Math.max(0,t-WO)),rot=[lerp(150,-133.5,sp),lerp(-20,26,sp),lerp(20,0,sp)],cx=540,cy=lerp(960,870,zo);
  const P=d3.geoOrthographic().scale(R).translate([cx,cy]).rotate(rot).clipAngle(90),pa=d3.geoPath(P,g);g.clearRect(0,0,1080,1920);
  stars.forEach(([x,y,r],i)=>{g.globalAlpha=.35+.3*Math.sin(t*5+i);g.fillStyle='#fff';g.beginPath();g.arc(x,y,r,0,7);g.fill()});g.globalAlpha=1;
  for(const [k,a] of [[46,.18],[22,.25]]){g.fillStyle=`rgba(120,200,255,${a})`;g.beginPath();g.arc(cx,cy,R+k,0,7);g.fill()}
  const s=g.createRadialGradient(cx-R*.35,cy-R*.4,R*.1,cx,cy,R);s.addColorStop(0,'#5CC6FF');s.addColorStop(.7,'#2F8DE8');s.addColorStop(1,'#1D5FBE');g.fillStyle=s;g.beginPath();pa({type:'Sphere'});g.fill();
  const ex=R*.022;g.save();g.beginPath();pa({type:'Sphere'});g.clip();
  const low=d3.geoPath(d3.geoOrthographic().scale(R).translate([cx,cy+ex]).rotate(rot).clipAngle(90),g);g.fillStyle='#2D7A3B';g.beginPath();low(land);g.fill();g.fillStyle='#86D65B';g.beginPath();pa(land);g.fill();g.strokeStyle='rgba(45,122,59,.55)';g.lineWidth=Math.max(1.5,R*.0035);g.beginPath();pa(bord);g.stroke();
  if(t>OU-.05){const k=E.b(U(t,OU-.05,.25));g.fillStyle='#9C4517';g.beginPath();low(AU);g.fill();g.fillStyle='#F2853D';g.beginPath();pa(AU);g.fill();g.strokeStyle='#fff';g.lineWidth=10*k;g.lineJoin='round';g.beginPath();pa(AU);g.stroke()}
  const sh=g.createRadialGradient(cx-R*.3,cy-R*.35,R*.5,cx,cy,R*1.02);sh.addColorStop(0,'rgba(10,0,50,0)');sh.addColorStop(1,'rgba(10,0,50,.45)');g.fillStyle=sh;g.fillRect(0,0,1080,1920);g.restore()}
start(t=>{tf(rays,{r:t*14});globe(t);const a=slam(t,WO+.02),b=slam(t,WO+.34);tf(st,{...a,r:-5+3*spr(t,WO+.02,18,6)});tf(yr,{...b,r:3})});
