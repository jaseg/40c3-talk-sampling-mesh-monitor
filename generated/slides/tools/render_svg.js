// Render an SVG with Chromium (Playwright) at a given pixel width, with smooth image scaling.
// usage: node render_svg.js in.svg out.png width [background]
// usage: node r.js file.svg out.png width [bg]
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [f,out,w,bg]=process.argv.slice(2);
let s=fs.readFileSync(f,'utf8').replace(/image-rendering:optimizeSpeed/g,'image-rendering:auto');
const m=s.match(/viewBox="([\d.\s-]+)"/);const vb=m[1].trim().split(/\s+/).map(Number);const W=+w,H=Math.round(W*vb[3]/vb[2]);
fs.writeFileSync('/tmp/r.svg',s);
fs.writeFileSync('/tmp/r.html',`<body style="margin:0;background:${bg||'transparent'}"><img src="file:///tmp/r.svg" style="width:${W}px;height:${H}px;display:block">`);
const b=await chromium.launch();const p=await b.newPage({viewport:{width:W,height:H}});await p.goto('file:///tmp/r.html');await p.waitForTimeout(1500);
await p.screenshot({path:out,omitBackground:!bg});await b.close();})();
