"""Record CLI invocations against scratch projects and independently inspect exported coordinates."""
import subprocess,sys,tempfile,json,platform
from pathlib import Path
root=Path(__file__).resolve().parents[1]
import fitz
def main():
    print(f"Python {platform.python_version()} | PyMuPDF {fitz.VersionBind} | {platform.system()} {platform.machine()}")
    with tempfile.TemporaryDirectory(prefix='curl-proof-') as d:
        folder=Path(d)
        def run(*args,code=0):
            line=[str(x) for x in args]
            print('$ python curl.py',' '.join(v.replace(d,'<临时目录>') for v in line))
            cp=subprocess.run([sys.executable,str(root/'curl.py'),*line],cwd=root,text=True,capture_output=True)
            print((cp.stdout+cp.stderr).replace(d,'<临时目录>').strip());print('exit',cp.returncode)
            if cp.returncode!=code:raise RuntimeError('unexpected exit code')
        run('new',folder/'class.json')
        run('set',folder/'class.json','/parts/15/release','[9,9.2]',folder/'edited.json')
        run('export',folder/'edited.json',folder/'edited-bundle');run('reopen',folder/'edited-bundle')
        source=json.loads((root/'demo/plan.json').read_text())
        changed=json.loads((folder/'edited-bundle/plan.json').read_text())
        print('O4 预裁 mm:',source['parts'][15]['cut_mm'],'→',changed['parts'][15]['cut_mm'])
        for case in ['short-stock','uncalibrated']:
            run('check',root.relative_to(root)/'examples'/(case+'.json'),code=3)
        run('set',folder/'class.json','/stocks/0/length_mm','-1',folder/'invalid.json',code=2)
        run('check','examples/tidal-garden.json','--limit','1',code=4)
        run('reopen','demo')
    with fitz.open(root/'demo/kit.pdf') as pdf:
        rect=pdf[0].rect
        print('PDF reopened:',len(pdf),'pages;',round(rect.width*25.4/72,3),'×',round(rect.height*25.4/72,3),'mm')
        # Independent check of the actual exported ruler stroke geometry.
        for path in pdf[0].get_drawings():
            for it in path['items']:
                if it[0]=='l' and all(abs(pt.y*25.4/72-244)<.01 for pt in it[1:3]):
                    dx=abs(it[1].x-it[2].x)*25.4/72
                    if abs(dx-50)<.01:
                        print('PDF vector calibration rule:',round(dx,5),'mm');return
        raise RuntimeError('no 50 mm printed reference segment')
if __name__=='__main__':main()
