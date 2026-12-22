const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); 
 async function mk(w,h,m,signed){ const c = await b.newContext({ viewport:{width:w,height:h}, deviceScaleFactor:m?3:1.5, isMobile:m, hasTouch:m, serviceWorkers:'block' });
 await c.route(/supabase|googleapis|generativelanguage|discord\.com/, r=>r.abort());
 await c.addInitScript((s)=>{localStorage.setItem('rl.tour151','1');localStorage.setItem('rl.twTip','1');localStorage.setItem('rl.xhSeen','1'); if(s) localStorage.setItem('rl.account', JSON.stringify({ name: 'You', plan: 'pro', real: true }));},signed);
 const p=await c.newPage(); p.on('pageerror',e=>console.log('ERR',e.message)); return p; }
 await Promise.all([(async()=>{ const p=await mk(390,844,true,true); await p.goto('http://localhost:8765/#quick'); await p.waitForTimeout(1500); await p.screenshot({path:'ui/p1.png'}); await p.click('#plan-start'); await p.waitForTimeout(1200); await p.screenshot({path:'ui/p2.png'}); await p.keyboard.press('Space'); await p.waitForTimeout(3500); await p.screenshot({path:'ui/p3.png'}); })(),
 (async()=>{ const p=await mk(1280,800,false,true); await p.goto('http://localhost:8765/#quick'); await p.waitForTimeout(1500); await p.click('#plan-start'); await p.waitForTimeout(900); await p.keyboard.press('Space'); await p.waitForTimeout(3500); await p.screenshot({path:'ui/d3.png'}); })()]);
 await b.close(); })();
