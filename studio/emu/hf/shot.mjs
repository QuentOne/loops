// quick look: node shot.mjs scene t1,t2,.. -> q/scene_t.png
import {chromium} from 'playwright-core';
const b=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--allow-file-access-from-files']});const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()=='error'&&console.log(m.text()));
import fs from 'fs';fs.mkdirSync('q',{recursive:true});
for(let i=2;i<process.argv.length;i+=2){const s=process.argv[i];await p.goto('file://'+process.cwd()+'/p/'+s+'/index.html');await p.waitForTimeout(400);if(s=='hud')await p.addStyleTag({content:'body{background:#456!important}'});for(const t of process.argv[i+1].split(',').map(x=>(+x).toFixed(2))){await p.evaluate(t=>window.__draw(+t),t);await p.waitForTimeout(60);await p.screenshot({path:`q/${s}_${t.padStart(6,'0')}.png`})}}
await b.close()
