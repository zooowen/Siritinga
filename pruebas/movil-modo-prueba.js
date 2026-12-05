const {chromium,devices}=require('playwright');
(async()=>{const b=await chromium.launch();const modes=process.argv.slice(2).length?process.argv.slice(2):['tesoro','mercaderes','tag'];
for(const m of modes){const ctx=await b.newContext({...devices['iPhone 13']});const errs=[];await ctx.route(/fonts\.googleapis|unpkg/,r=>r.fulfill({contentType:'text/css',body:''}));
 let pops=0;ctx.on('page',()=>pops++);
 const h=await ctx.newPage();h.on('pageerror',e=>errs.push(e.message));await h.goto('http://localhost:8765/index.html');await h.waitForTimeout(400);
 await h.evaluate(()=>openGames());await h.click(`.tryBtn[data-try="${m}"]`);await h.waitForTimeout(5000);
 const a=await h.evaluate(()=>[H.state,Object.keys(H.players).length,document.querySelector('.screen.on').id,($('testSwitch')||{}).textContent]);
 if(m!=='tag'){const btn=await h.$('#answers button');if(btn){await btn.click();await h.waitForTimeout(1500);}}
 await h.screenshot({path:'t/solo_'+m+'.png'});
 await h.evaluate(()=>$('testSwitch').click());await h.waitForTimeout(800);const b2=await h.evaluate(()=>[document.querySelector('.screen.on').id,$('testSwitch').textContent]);
 await h.screenshot({path:'t/solo_host_'+m+'.png'});await h.evaluate(()=>$('testSwitch').click());await h.waitForTimeout(500);
 const c=await h.evaluate(()=>[document.querySelector('.screen.on').id,Object.values(H.players).find(p=>p.name.startsWith('Prueba')).answered]);
 console.log(m,a.join(' '),'| clase:',b2.join(' '),'| vuelta:',c.join(' '),'popups',pops-1,errs.slice(0,2));await ctx.close();}
await b.close();})();
