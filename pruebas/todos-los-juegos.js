const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const modes=process.argv.slice(2).length?process.argv.slice(2):['tesoro','fiesta','saboteador','bandera','vikingos','ciclope','navidad','oca','escaleras','mercaderes','flota','tag','conecta','damas','bingo','domino','plataformas'];
for(const m of modes){const ctx=await b.newContext({viewport:{width:1200,height:800}});const errs=[];await ctx.route(/fonts\.googleapis|unpkg/,r=>r.fulfill({contentType:'text/css',body:''}));
 const h=await ctx.newPage();h.on('pageerror',e=>errs.push('H '+e.message));await h.goto('http://localhost:8765/index.html');await h.waitForTimeout(400);
 const popP=ctx.waitForEvent('page',{timeout:15000}).catch(()=>null);
 await h.evaluate(()=>openGames());await h.click(`.tryBtn[data-try="${m}"]`);
 const st=await popP;if(st){st.on('pageerror',e=>errs.push('S '+e.message));}
 await h.waitForTimeout(6000);
 const hs=await h.evaluate(()=>[H&&H.state,Object.keys(H.players).length,document.querySelector('.screen.on').id,($('setupErr')||{}).textContent]);
 const ss=st?await st.evaluate(()=>document.querySelector('.screen.on').id):'-';
 console.log(m.padEnd(11),hs.join(' '),'| alumno:',ss,errs.length?errs.slice(0,2):'');await ctx.close();}
await b.close();})();
