"""Run saved real touch actions against a static project. Pass project and output paths."""
import argparse
import datetime
import functools
import http.server
import json
import pathlib
import shutil
import threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('project', type=pathlib.Path)
parser.add_argument('output', type=pathlib.Path)
parser.add_argument('--record', action='store_true')
parser.add_argument('--prefix', type=pathlib.Path)
parser.add_argument('--actions', type=pathlib.Path, default=ROOT / 'actions.txt')
args = parser.parse_args()
args.output.mkdir(exist_ok=True, parents=True)
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=args.project))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:' + str(server.server_port)
vp_text = """() => {
 const result = [];
 const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
 let n;
 while(n=walker.nextNode()){
   if(!n.textContent.trim() || !n.parentElement.checkVisibility({checkVisibilityCSS:true}))continue;
   let range = new Range();range.selectNodeContents(n);
   if([...range.getClientRects()].some(r=>r.width && r.height && r.bottom>0 && r.top<innerHeight && r.right>0 && r.left<innerWidth))result.push(n.textContent.trim());
 }
 return result.join(' | ');
}"""
def run():
    with sync_playwright() as pw, (args.output / 'raw.log').open('w', buffering=1) as log:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx = browser.new_context(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True, device_scale_factor=1)
        ctx.add_init_script("addEventListener('touchstart',e=>{window.__reviewerTouch=[e.touches[0].clientX,e.touches[0].clientY]},true)")
        page = ctx.new_page()
        page.set_default_timeout(2500)
        pages = [page]
        def say(x):
            print(x,flush=True)
            log.write(str(x)+'\n')
        def show():
            printout=page.evaluate(vp_text)
            say('VISIBLE '+ printout)
        def find(needle):
            loc=page.get_by_text(needle,exact=True)
            return loc.filter(visible=True)
        def scroll(y):
            # Scroll with trusted touchscreen gesture through Chromium CDP.
            cdp=ctx.new_cdp_session(page)
            x=192
            start=700 if y>0 else 160
            for i in range(9):
                cdp.send('Input.dispatchTouchEvent',{'type':'touchStart' if i==0 else 'touchMove','touchPoints':[{'x':x,'y':start-y*i/8}]})
                page.wait_for_timeout(24)
            cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            cdp.detach()
            page.wait_for_timeout(370)
        page.goto(base+'/')
        say(f'{datetime.datetime.now(datetime.timezone.utc)} Chromium {browser.version} 390x844 touch {page.url}')
        show()
        src=iter(lambda:input().strip(), None) if args.record else iter(args.actions.read_text().splitlines())
        if args.prefix:
            import itertools
            src=itertools.chain(args.prefix.read_text().splitlines(),src)
        for line in src:
            if not line:continue
            say('> '+line)
            cmd,_,arg=line.partition(' ')
            try:
                if cmd=='done':break
                if cmd=='v':pass
                elif cmd=='note':continue
                elif cmd=='s':scroll(int(arg))
                elif cmd=='t':
                    label,sep,ix=arg.rpartition('@@')
                    label=label if sep else arg
                    loc=find(label).nth(int(ix) if sep else 0)
                    loc.tap()
                    say('TAP '+label+' @ '+str(page.evaluate('window.__reviewerTouch')))
                elif cmd=='p':
                    x,y=map(int,arg.split(' '))
                    page.touchscreen.tap(x,y)
                    say(f'TAP xy {x} {y}')
                elif cmd=='type':
                    field=page.get_by_role('textbox').filter(visible=True).first
                    field.tap()
                    field.fill(arg)
                    say('ENTER '+arg+' @ '+str(page.evaluate('window.__reviewerTouch')))
                elif cmd=='field':
                    say('VISIBLE INPUT '+page.get_by_role('textbox').filter(visible=True).first.input_value())
                elif cmd=='shot':
                    page.screenshot(path=args.output / (arg+'.png'))
                elif cmd=='goto':page.goto(base+'/'+arg)
                elif cmd=='reload':page.reload()
                elif cmd=='new':
                    p=ctx.new_page()
                    p.set_default_timeout(2500)
                    pages.append(p)
                    p.goto(page.url)
                    page=p
                elif cmd=='tab':
                    page=pages[int(arg)]
                    page.bring_to_front()
                else:raise ValueError('Unknown command '+cmd)
                page.wait_for_timeout(200)
                show()
            except Exception as ex:
                say('ERROR '+str(ex))
                if not args.record:raise
        browser.close()

if __name__=='__main__':run()
