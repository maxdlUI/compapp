const { chromium } = require('playwright');
(async()=>{const FPS=30,N=Math.round(13.73*FPS);
const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:1080,height:1920}})).newPage();
await p.goto('file://'+__dirname+'/ov.html');await p.waitForTimeout(500);
for(let i=0;i<N;i++){await p.evaluate(t=>render(t),i/FPS);await p.screenshot({path:`fr/${String(i).padStart(4,'0')}.png`,omitBackground:true});}
await b.close();console.log('done',N);})();
