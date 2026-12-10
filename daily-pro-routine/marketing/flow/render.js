const { chromium } = require('playwright'); const { spawn } = require('child_process');
(async()=>{const FPS=60,T=10.8,N=Math.round(FPS*T);
const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-r',String(FPS),'build/video.mp4'],{stdio:['pipe','inherit','inherit']});
const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:1080,height:1920},deviceScaleFactor:1})).newPage();
await p.goto('file://'+__dirname+'/flow.html#render');await p.waitForTimeout(800);
for(let i=0;i<N;i++){await p.evaluate(t=>render(t),i/FPS);const buf=await p.screenshot({type:'jpeg',quality:95});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%120==0)console.log(i);}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done');})();
