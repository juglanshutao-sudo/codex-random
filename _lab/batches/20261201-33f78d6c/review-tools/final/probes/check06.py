from common import *
import csv,zipfile,io
src,d=setup('06')
cli=src/'sheet_provenance.py'
print('work',d)
file1=d/'例-03.txt'
file2=d/'legacy.scsv'
file3=d/'empty.tsv'
file1.write_bytes(b'\xef\xbb\xbf'+'測量|raw|memo\r\n"00012"|００４|"a\r\nb\rc\nd"\r45|""|"last"'.encode())
file2.write_bytes('site;hidden;"d"\r\nMünchen;€;"01,1"\n'.encode('cp1252'))
file3.write_bytes(b'Site\tDepth')
spec={'fields':['station','reading','unused'],'sources':[dict(id='新表',path=file1.name,delimiter='|',encoding='utf-8-sig',map={'測量':'station','raw':'reading','memo':None}),dict(id='eu',path=file2.name,delimiter=';',encoding='cp1252',map={'site':'station','d':'reading','hidden':None}),dict(id='empty',path=file3.name,delimiter='\t',encoding='latin-1',map={'Site':'station','Depth':'reading'})]}
conf=writej(d/'config.json',spec); z=d/'bundle.zip'; out=d/'table.csv'
def c(*args,code=0):return run(cli,*args,code=code)
print(c('assemble',conf,z).stdout.strip()); c('verify',z); c('export',z,out)
with out.open(newline='') as f: merged=list(csv.reader(f))
print('unified',merged);assert merged[1:]==[['新表','2','2','5','00012','００４',''],['新表','3','6','6','45','',''],['eu','2','2','2','München','01,1','']]
for i,f in zip(spec['sources'],[file1,file2,file3]):
    q=d/(f.name+'.rec');c('restore',z,i['id'],q);assert q.read_bytes()==f.read_bytes()
print('all three byte-identical; existing table refuses',c('export',z,out,code=2).stderr.strip())
with zipfile.ZipFile(z) as zi,zipfile.ZipFile(d/'bad.zip','w') as zo:
    for k in zi.namelist(): zo.writestr(k,zi.read(k).replace(b'00012',b'00078') if k=='table.csv' else zi.read(k))
print('corruption',c('restore',d/'bad.zip','eu',d/'bad.csv',code=2).stderr.strip());assert not (d/'bad.csv').exists()
samples=src/'examples/palmer'
c('verify',samples/'observations.zip')
for i in ('2007','2008','2009'):
    q=d/(i+'.rec');c('restore',samples/'observations.zip',i,q);assert q.read_bytes()==next(samples.glob('season-'+i+'.*')).read_bytes()
print('all shipped Palmer originals equal')
def singleton(data,start):
    fn=d/'long.csv';fn.write_text(data);s={'fields':['v'],'sources':[{'id':'long','path':fn.name,'encoding':'utf-8','delimiter':',','map':{'notes':'v'}}]};cc=writej(d/'long.json',s);return c('assemble',cc,d/start,code=0)
singleton('notes\n'+'a'*131072,'accept.zip')

singleton('notes\n'+'a'*131073,'old-fail.zip');okay=d/'old-fail.zip';c('verify',okay);c('export',okay,d/'big-unified.csv');c('restore',okay,'long',d/'big-source.csv');assert (d/'long.csv').read_bytes()==(d/'big-source.csv').read_bytes()
assert json.loads(c('trace',okay,'long',2).stdout)['columns'][0]['value']=='a'*131073
print('W06-1 long field 131073 restored, exported and traced')
for f in (file1,file2,file3): f.unlink()
t=json.loads(c('trace',z,'新表',2).stdout);print('without originals',t)
assert t['physical_lines']==[2,5] and t['columns'][2]==dict(header='memo',field=None,value='a\r\nb\rc\nd') and t['absent_fields']==['unused']
t=json.loads(c('trace',z,'新表',3).stdout);assert t['columns'][1]==dict(header='raw',field='reading',value='')
print('header only',c('trace',z,'empty',2,code=2).stderr.strip());print('tampered',c('trace',d/'bad.zip','eu',2,code=2).stderr.strip())
old=next((base/'history').glob('p06-*/bundle.zip'));assert json.loads(c('trace',old,'eu',2).stdout)['columns'][1]==dict(header='hidden',field=None,value='€');print('V1 archive trace',old)
