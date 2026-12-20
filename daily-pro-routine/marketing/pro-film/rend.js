const {chromium}=require('playwright');(async()=>{const FPS=60,N=Math.round(14.4*FPS),[a,b]=process.argv.slice(2).map(Number);
const br=await chromium.launch();const p=await (await br.newContext({viewport:{width:1080,height:1920}})).newPage();
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+__dirname+'/ov.html');await p.evaluate(()=>document.fonts.ready);
for(let i=a;i<Math.min(b,N);i++){await p.evaluate(t=>render(t),i/FPS);await p.screenshot({path:`${__dirname}/out/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:92});}
await br.close();console.log('done',a,b)})();
