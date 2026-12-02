"""Independent P07 checks. Pass path to a pinned ancestor_slots.py."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
cli=Path(sys.argv[1]).resolve()
base="""0 HEAD
1 GEDC
2 VERS 7.0
0 @R@ INDI
1 FAMC @F@
1 ADOP
2 FAMC @F@
3 ADOP WIFE
0 @A@ INDI
1 FAMS @F@
0 @B@ INDI
1 FAMS @F@
0 @F@ FAM
1 HUSB @A@
1 WIFE @B@
1 CHIL @R@
0 TRLR
"""
with tempfile.TemporaryDirectory() as t:
 def report(label,text,policy):
  path=Path(t,label+'.ged')
  path.write_text(text)
  proc=subprocess.run([sys.executable,"-B",str(cli),"report",str(path),"R","--depth","1","--pedi",policy,"--json"],capture_output=True)
  print(label,'sha',hashlib.sha256(path.read_bytes()).hexdigest(),'rc',proc.returncode)
  if proc.returncode:
   print(' ',proc.stderr.decode().strip())
   return
  data=json.loads(proc.stdout)
  print(' slots',data["generations"][0]["known_slots"],'links',data["family_links"])
 report('correct',base,'birth-or-unspecified')
 report('dangling_adoption_family',base.replace('2 FAMC @F@','2 FAMC @FX@'),'birth-or-unspecified')
 report('missing_parent_reciprocal',base.replace('1 FAMS @F@\n','',1).replace('2 FAMC @F@\n3 ADOP WIFE\n',''),'all')
