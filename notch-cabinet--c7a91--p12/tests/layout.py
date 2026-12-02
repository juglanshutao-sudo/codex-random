"""Measure on-screen and exported A4 text against its physical neighbours."""
import argparse
import json
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright
from browser import ROOT, site

def bounds(page):
    return page.locator('svg').first.evaluate('''svg=>{
      const find=selector=>svg.querySelector(selector);
      const right=el=>{const b=el.getBBox();return b.x+b.width};
      const title=find('g[fill] > text:nth-of-type(3)');
      const counter=find('g[fill] > text:nth-of-type(4)');
      const rows=[...svg.querySelectorAll('g > rect + rect')].map(rect=>{
        const g=rect.parentElement,frame=g.querySelector('rect'),name=g.querySelectorAll('text')[1];
        return {name:name.textContent,right:right(name),frameRight:right(frame)};
      });
      return {title:title.textContent,titleRight:right(title),counterLeft:counter.getBBox().x,specimens:rows};
    }''')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--evidence',type=Path)
    parser.add_argument('--chromium',default='/usr/bin/chromium')
    args=parser.parse_args()
    starter=json.loads((ROOT/'examples/field-studies.notch.json').read_text())
    cases=[('short',starter['title'],starter['tiles'][0]['name']),
           ('wide','W'*48,'W'*28),
           ('mixed',('网W·İé十🐟'*8)[:41],('网W·Í鳥'*5)+'Δxy')]
    results=[]
    with tempfile.TemporaryDirectory() as td,site(ROOT) as url,sync_playwright() as pw:
        out=args.evidence or Path(td)
        out.mkdir(parents=True,exist_ok=True)
        browser=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
        for case,title,name in cases:
            phone=browser.new_page(viewport={'width':320,'height':800},is_mobile=True,has_touch=True)
            phone.goto(url)
            data={**starter,'title':title,'tiles':[{**starter['tiles'][0],'name':name},starter['tiles'][1]]}
            phone.locator('#file').set_input_files({'name':'case.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
            phone.wait_for_function('v=>document.querySelector("#plate-title").textContent===v',arg=title)
            screen=bounds(phone.locator('#sheet'))
            viewport=phone.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
            with phone.expect_download() as e:
                phone.locator('#export').click()
            svg=Path(td)/(case+'.svg')
            e.value.save_as(svg)
            with site(td) as exports:
                rendered=browser.new_page()
                rendered.goto(exports+'/'+svg.name)
                exported=bounds(rendered)
                rendered.close()
            results.append({'case':case,'titleUtf16Length':len(title.encode('utf-16-le'))//2,'labelUtf16Length':len(name.encode('utf-16-le'))//2,'viewport':viewport,'screen':screen,'export':exported})
            if not args.baseline:
                assert viewport=={'width':320,'scrollWidth':320}, viewport
                for measure in [screen,exported]:
                    assert measure['title']==title
                    assert measure['titleRight']+2<measure['counterLeft'],measure
                    for spec in measure['specimens']:
                        assert spec['right']<=spec['frameRight']-1, spec
                    assert measure['specimens'][0]['name']==name
                phone.locator('#rename-plate').click()
                assert phone.locator('#dialoginput').input_value()==title
                phone.locator('#cancel').click()
                phone.locator('#rename').click()
                assert phone.locator('#dialoginput').input_value()==name
                phone.locator('#cancel').click()
                if case=='wide':
                    phone.locator('#plate-title').scroll_into_view_if_needed()
                    phone.evaluate("document.querySelector('#status').textContent=''")
                    phone.screenshot(path=out/'v2-mobile-wide.png')
                    (out/'v2-max-label-plate.svg').write_bytes(svg.read_bytes())
            phone.close()
        browser.close()
    print(json.dumps(results,indent=2,ensure_ascii=False))

if __name__=='__main__':
    main()
