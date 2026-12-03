"""Cross-check every measured trace dot with the circle in each printed SVG."""
from pathlib import Path
import argparse,math,shutil
import fitz
from check_picker import check

def observe(page,folder):
    page.set_viewport_size({'width':1280,'height':900})
    page.locator('#trace-toggle').check()
    counts=[]
    for c in range(3):
        page.locator(f'[data-c="{c}"]').click()
        locs=page.evaluate("""async c => {
          const data=await (await fetch('editions/plate-'+(c+1)+'.svg')).text();
          const doc=new DOMParser().parseFromString(data,'image/svg+xml');
          return [...doc.querySelectorAll('.sector')].map(sector=>{
            const g=sector.querySelector('.envelope');
            if(!g) return null;
            const wax=g.querySelector('circle');
            const p=new DOMPoint(+wax.getAttribute('cx'),+wax.getAttribute('cy')).matrixTransform(g.transform.baseVal.consolidate().matrix);
            return [p.x,p.y];
          });
        }""",c)
        counts.append(sum(p is not None for p in locs))
        for k,expected in enumerate(locs):
            page.locator('#jump').select_option(str(k))
            assert f'{k*30}°' in page.locator('#phase-register').inner_text()
            active=page.locator('#seal-trace circle.current-seal')
            if expected:
                assert active.count()==1
                actual=[float(active.get_attribute(key)) for key in ('cx','cy')]
                assert math.dist(actual,expected)<.001
            else:
                assert active.count()==0 and 'No letter' in page.locator('#trace-status').inner_text()
        # At the last frame, the previous picture sits 30 degrees clockwise of top.
        # Exercise all 12 screen positions on each wheel from a known register.
        for n in range(12):
            page.locator('#jump').select_option('11')
            xy=page.locator('#disc').evaluate("""(el,n)=>{
              const a=(11-n)*Math.PI/6;
              const p=new DOMPoint(65*Math.sin(a),-65*Math.cos(a)).matrixTransform(el.getScreenCTM());
              return [p.x,p.y];
            }""",n)
            page.mouse.click(*xy)
            assert page.locator('#jump').input_value()==str(n)
        page.locator('#jump').select_option('8')
        page.locator('#print-sheet').evaluate('(img)=>img.decode()')
        pdf=fitz.open(stream=page.pdf(prefer_css_page_size=True,print_background=True),filetype='pdf')
        assert len(pdf)==1
        printed=pdf[0].get_text()
        assert 'FOLLOW THE SEAL' in printed and 'RIM INDEX' in printed
        assert all(f'{n:02}' in printed for n in range(1,13))
        if folder and c==1:pdf[0].get_pixmap(matrix=fitz.Matrix(1.18,1.18)).save(folder/'print-proof.png')
        pdf.close()
    assert counts==[10,11,7],counts
    print('36 optical slot hit-tests from an offset register; 28 wax positions matched independent SVGMatrix on the 3 physical files; 8 absences confirmed.')
    print('All 36 active rim labels/degrees match. Every selected A4 PDF contains 12 rim numbers and the story index.')
    page.locator('[data-c="1"]').click()
    page.locator('#jump').select_option('8')
    page.evaluate('window.scrollTo(0,0)')
    if folder:page.screenshot(path=folder/'desktop.png')
    page.set_viewport_size({'width':390,'height':844})
    page.locator('[data-c="2"]').tap()
    page.locator('#jump').select_option('7')
    page.evaluate('window.scrollTo(0,0)')
    if folder:page.screenshot(path=folder/'mobile.png')
    page.locator('#jump').select_option('11')
    page.locator('#jump').select_option('2')
    assert page.evaluate('scrollY')==0 and page.locator('#counter').inner_text()=='FRAME 03 / 12'
    page.set_viewport_size({'width':320,'height':800})
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    print('390×844 direct jump 12→3 keeps mirror, selector and register readout in view; 320px has no horizontal overflow.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--images',type=Path)
    folder=parser.parse_args().images
    if folder: folder.mkdir(exist_ok=True,parents=True)
    check(lambda page:observe(page,folder))
