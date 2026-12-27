// Static PDF export with a "Non-Public Mockup" watermark: renders every slide (all steps
// shown, animations captured as a still frame) to out/NN.jpg; then join them, e.g.
//   node tools/export_pdf.js /tmp/out && python3 -c "from PIL import Image; ..."  (see README)
const path=require('path'); const out=process.argv[2]||'/tmp/slides-export';
require('fs').mkdirSync(out,{recursive:true});
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+path.resolve(__dirname,'../index.html'));
await p.waitForFunction(()=>window.Reveal&&Reveal.isReady());await p.waitForTimeout(1500);
await p.addStyleTag({content:`
 .deck-footer .prev,.deck-footer .next,.deck-footer .steps,.anim-controls,.reveal .progress{display:none!important}
 #wm{position:fixed;inset:0;z-index:999;pointer-events:none;display:grid;place-items:center;overflow:hidden}
 #wm span{transform:rotate(-24deg);font:700 150px 'Space Grotesk',sans-serif;letter-spacing:.04em;white-space:nowrap;
   color:rgba(241,236,248,.13);-webkit-text-stroke:2px rgba(241,236,248,.22)}`});
await p.evaluate(()=>{const d=document.createElement('div');d.id='wm';d.innerHTML='<span>Non-Public Mockup</span>';document.body.append(d);});
const n=await p.evaluate(()=>Reveal.getTotalSlides());
for(let i=0;i<n;i++){
  await p.evaluate(i=>{Reveal.slide(i,0,99);},i);
  const anim=await p.evaluate(()=>Reveal.getCurrentSlide().classList.contains('anim-slide'));
  await p.waitForTimeout(anim?12000:900);
  await p.screenshot({path:`${out}/${String(i+1).padStart(2,'0')}.jpg`,type:'jpeg',quality:90});
}
console.log('slides',n,errs.join('\n'));await b.close();})();
