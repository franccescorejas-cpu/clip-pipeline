// usage: node render.js sims/sim001.html out.mp4 [fps] [start end] [--preview t1,t2,...]
const {chromium}=require('playwright'); const {spawn}=require('child_process'); const http=require('http'); const fs=require('fs'); const path=require('path');
const [,,page_, out, fpsArg]=process.argv; const fps=+(fpsArg||30);
const prev=process.argv.find(a=>a.startsWith('--preview='));
const root=__dirname; const types={'.html':'text/html','.js':'text/javascript','.woff2':'font/woff2','.json':'application/json'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'Content-Type':types[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(0);
(async()=>{
 const port=srv.address().port;
 // Real GPU: headless Chromium on Windows renders WebGL through ANGLE/D3D11 on the discrete card.
 // RENDER_GL=swiftshader falls back to the old CPU path (e.g. on a Linux box with no GPU).
 const gl=process.env.RENDER_GL||'d3d11';
 const args=gl==='swiftshader'?['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']
   :[`--use-angle=${gl}`,'--enable-gpu','--ignore-gpu-blocklist','--force_high_performance_gpu',
     // WebGL stays on the GPU, but the page (canvas + HTML labels) is composited and rasterized on the CPU.
     // GPU compositing on the 4 GB card dropped tiles in heavy frames: solid black blocks at the same
     // timestamps every run, seen as dark rectangles after motion blur. RENDER_COMPOSITE=gpu restores the old path.
     ...(process.env.RENDER_COMPOSITE==='gpu'?[]:['--disable-gpu-compositing','--disable-gpu-rasterization'])];
 const b=await chromium.launch({args});
 const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 p.on('pageerror',e=>console.error('PAGEERR',e.message)); p.on('console',m=>{if(m.type()==='error')console.error('CONSOLE',m.text())});
 await p.goto(`http://127.0.0.1:${port}/${page_}`); await p.waitForFunction('window.READY===true',null,{timeout:60000});
 const glInfo=await p.evaluate(()=>{const g=document.createElement('canvas').getContext('webgl2')||document.createElement('canvas').getContext('webgl'); if(!g)return 'no WebGL';
   const e=g.getExtension('WEBGL_debug_renderer_info'); return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER);});
 console.error('WebGL renderer:',glInfo);
 if(prev){ const ts=prev.split('=')[1].split(',').map(Number);
   for(const t of ts){ await p.evaluate(t=>window.renderAt(t),t); await p.screenshot({path:`${out}-${t}.jpg`,type:'jpeg',quality:85}); console.log('shot',t);} }
 else { const dur=await p.evaluate('window.DURATION'); const n=Math.round(dur*fps);
   const ff=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
   const t0=Date.now();
   for(let i=0;i<n;i++){ await p.evaluate(t=>window.renderAt(t),i/fps); const buf=await p.screenshot({type:'jpeg',quality:94});
     if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r));
     if(i%60===0) console.log(`frame ${i}/${n} ${((Date.now()-t0)/1000).toFixed(0)}s`); }
   ff.stdin.end(); await new Promise(r=>ff.on('close',r)); }
 await b.close(); srv.close();
})();
