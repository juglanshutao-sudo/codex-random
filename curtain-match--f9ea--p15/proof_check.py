"""Render both schematic prints with Chromium and measure continuity at stitch lines."""
import os
from shutil import which
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
JS=r"""async ([key,change])=>{
 const job=Curtain.examples[key],plan=Curtain.solve(job);
 const starts=[...plan.cuts].sort((a,b)=>a.panel-b.panel).map(c=>c.start);
 starts[1]+=change;
 const audited=Chalk.check(job,starts,Curtain);
 const doc=new DOMParser().parseFromString(ClothProof.svg(job,audited),"image/svg+xml");
 const root=doc.documentElement, g=root.querySelector("g[font-family]");
 const scaledWidth=parseFloat(root.getAttribute("width")), scaledHeight=parseFloat(root.getAttribute("height"));
 const view=root.getAttribute("viewBox").split(/\s+/).map(Number);
 if (Math.abs(view[2]/scaledWidth-40)>1e-5 || Math.abs(view[3]/scaledHeight-40)>1e-5)throw Error("physical dimensions");
 // Hide only the overlay and margins to compare raw fabric at its actual edge.
 g.querySelectorAll(":scope > path, :scope > rect, :scope > text").forEach(n=>n.remove());
 const total=job.width*job.panels,h=job.height;
 const transform=g.getAttribute("transform").match(/translate\(([^ ]+) ([^)]+)\)/);
 const w=job.panels*240,ht=Math.round(w*h/total);
 root.setAttribute("viewBox",[transform[1],transform[2],total,h].join(" "));
 root.setAttribute("width",w);root.setAttribute("height",ht);
 const img=new Image();img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(new XMLSerializer().serializeToString(doc));
 await img.decode();
 const canvas=document.createElement("canvas");canvas.width=w;canvas.height=ht;
 const ctx=canvas.getContext("2d");ctx.drawImage(img,0,0);
 const px=ctx.getImageData(0,0,w,ht).data;
 const means=[];
 for(let seam=1;seam<job.panels;seam++){
  let sum=0;const x=240*seam;
  for(let y=0;y<ht;y++){const i=(y*w+x)*4;for(let c=0;c<3;c++)sum+=Math.abs(px[i+c]-px[i-4+c]);}
  means.push(Math.round(1000*sum/(3*ht))/1000);
 }
 return {sample:key,move_P02_mm:change,width_px:w,height_px:ht,mean_RGB_jump_at_joins:means,
 physical_scale_denominator:view[2]/scaledWidth};
}"""
with sync_playwright() as p:
    executable = os.environ.get("CHROMIUM") or which("chromium") or which("google-chrome")
    browser = p.chromium.launch(executable_path=executable, args=["--no-sandbox"])
    page=browser.new_page()
    for name in ['planner.js','marks.js','proof.js']:
        page.add_script_tag(content=(HERE/name).read_text())
    results=[]
    for key in ['studio','manila']:
        correct=page.evaluate(JS,[key,0])
        wrong=page.evaluate(JS,[key,120])
        good=correct['mean_RGB_jump_at_joins']; bad=wrong['mean_RGB_jump_at_joins']
        # Compare a deliberate slip with its own registered control. Raster
        # edge antialiasing and the slope of the print make a zero jump unlikely.
        assert all(bad[i]>good[i]+1 for i in (0,1)),(key,good,bad)
        assert good[2]==bad[2]
        results.extend([correct,wrong])
    print(json.dumps(results,indent=2))
    browser.close()
