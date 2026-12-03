"""Check whether prose performance directions accidentally become transport commands."""
import pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
proj=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 for words in ['Fine','a fine bow stroke','Take care with the Dal Segno in the next movement']:
  root=ET.parse(proj/'examples/ds-coda.musicxml')
  direction=ET.Element('direction')
  ET.SubElement(ET.SubElement(direction,'direction-type'),'words').text=words
  root.find('part/measure').insert(0,direction)
  f=pathlib.Path(tmp)/'case.xml';root.write(f)
  r=subprocess.run([sys.executable,'-B',str(proj/'score_awake.py'),str(f),'--json'],capture_output=True,text=True)
  print(words,r.returncode,(r.stderr or r.stdout)[:170])
