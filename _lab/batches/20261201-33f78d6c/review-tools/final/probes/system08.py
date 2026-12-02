import json,os,subprocess,sys,gettext,hashlib
from pathlib import Path
d=Path.cwd()
root=next(d.glob('*p08'))
fmt='msgfmt'
mo=d/'p08-frozen-check.mo'
env=dict(os.environ,LC_ALL='C')
def check(label,data,expected,strict=False):
    g=subprocess.run([fmt,'--check-format','-o',mo,'-'],input=data,capture_output=True,env=env)
    p=subprocess.run([sys.executable,'-B',root/'plural_press.py','--json',*(['--keep-singular-arguments'] if strict else []),'-'],input=data,capture_output=True)
    assert (p.returncode,g.returncode)==expected,(label,g.stderr,p.stdout[:200])
    f=json.loads(p.stdout)['files'][0]
    print(label,expected,'checked',f['stats']['checked'],'issues',[(i['code'],i['line'],i.get('argument')) for i in f['diagnostics']][:3])
    return f
po=(d/'upstream-de.po').read_bytes()
assert hashlib.sha256(po).hexdigest()=='51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297'
f=check('whole catalog',po,(0,0))
assert f['stats']['translations']==2335
with mo.open('rb') as stream:
    trans=gettext.GNUTranslations(stream)
    assert trans.gettext('Huh (%s)?')=='Wie bitte (%s)?'
for tag in ['ok','bad']:
    f=check('saved V1 macro '+tag,(d/('p08-macro-'+tag+'.po')).read_bytes(),(0,0) if tag=='ok' else (1,1))
    if tag=='bad':assert f['diagnostics'][0]['line']==3 and f['diagnostics'][0]['source_line']==2
for tag in ['missing-owner','keeping-owner','incompatible-singular']:
    data=(d/('p08-'+tag+'.po')).read_bytes()
    check('saved '+tag+' default',data,(0,0))
    f=check('saved '+tag+' editorial',data,(0,0) if tag=='keeping-owner' else (1,0),True)
    if tag=='missing-owner':assert f['diagnostics'][0]['code']=='singular-missing' and f['diagnostics'][0]['argument']==1
baseline='\n#, c-format\nmsgid "%s: %*.*<PRIuFAST16>"\nmsgstr ""\n"%4$*2$.*3$<PRIuFAST16>"\n" %1$s"\n'
for a,b in [('16','32'),('uFAST','dFAST'),('uFAST','uLEAST')]:
    test=baseline.split('msgstr')[0]+'msgstr'+baseline.split('msgstr')[1].replace(a,b)
    f=check('family mutation '+a+'->'+b,test.encode(),(1,1))
    issue=f['diagnostics'][0]
    assert (issue['line'],issue['source_line'],issue['argument'])==(5,3,4)
