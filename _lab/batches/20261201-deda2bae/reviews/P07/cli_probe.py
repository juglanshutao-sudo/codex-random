import json, subprocess, sys, tempfile
from pathlib import Path
from zipfile import ZipFile

src=Path(sys.argv[1]).resolve()
app=src/'style_descent.py'
base=src/'examples/field-before.odt'
after=src/'examples/field-after.odt'
def cli(*args):
    return subprocess.run([sys.executable,str(app),*map(str,args)],capture_output=True,text=True)
def mod(output, transform):
    with ZipFile(base) as original, ZipFile(output,'w') as out:
        for obj in original.infolist():
            raw=original.read(obj)
            if obj.filename.endswith('.xml'):
                raw=transform(obj.filename,raw.decode()).encode()
            out.writestr(obj,raw)

with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    print('list',cli('list',base).stdout)
    r=cli('diff',base,after,2,'--json')
    (tmp/'review.json').write_text(r.stdout)
    report=json.loads((tmp/'review.json').read_text())
    print('reopened',r.returncode,[(k,v['change']) for k,v in report['changes'].items()])
    # Create an actual scope collision: page/header auto style in styles.xml only.
    def foreign(member,body):
        if member=='content.xml':
            return body.replace('text:style-name="P1"','text:style-name="HeaderOnly"')
        if member=='styles.xml':
            return body.replace('</office:document-styles>', '<office:automatic-styles><style:style style:name="HeaderOnly" style:family="paragraph"><style:paragraph-properties fo:margin-left="9cm"/></style:style></office:automatic-styles></office:document-styles>')
        return body
    wrong=tmp/'dangling-body.odt'
    mod(wrong,foreign)
    r=cli('inspect',wrong,2,'--json'); info=json.loads(r.stdout)
    print('foreign scoped style',r.returncode,info['issues'],info['properties']['style:paragraph-properties/fo:margin-left'][-1])
    shifted=tmp/'shifted.odt'
    mod(shifted,lambda m,s:s.replace('<text:p text:style-name="P1"','<text:p>Extra</text:p><text:p text:style-name="P1"') if m=='content.xml' else s)
    r=cli('diff',base,shifted,2,'--after-number',3,'--json'); info=json.loads(r.stdout)
    print('shifted',r.returncode,info['before']['id'],info['after']['id'],info['changes'])
    loop=tmp/'loop.odt'
    mod(loop,lambda m,s:s.replace('style:parent-style-name="Body"','style:parent-style-name="Field"') if m=='styles.xml' else s)
    r=cli('inspect',loop,2,'--json')
    print('loop',r.returncode,json.loads(r.stdout)['issues'])
    (tmp/'bad.odt').write_bytes(b'bad')
    for args in [('inspect',base,99),('list',tmp/'bad.odt')]:
        r=cli(*args);print('bad input',r.returncode,r.stderr.strip())
    print('pandoc',subprocess.check_output(['pandoc','-t','plain',str(shifted)],text=True).strip())
