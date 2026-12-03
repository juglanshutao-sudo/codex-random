"""Cross-check each trace distance with a dependency graph built from exported XML."""
import hashlib
import json
import subprocess
import sys
import tempfile
from collections import defaultdict,deque
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(sys.argv[1]).resolve()
def cmd(*args,rc=0):
    p=subprocess.run([sys.executable,"-B",str(root/"accord.py"),*args],capture_output=True,text=True)
    assert p.returncode==rc,(p.stderr,p.stdout)
    if rc:print(args[0],p.returncode,p.stderr.strip());return
    if p.stdout.strip().startswith('{'):return json.loads(p.stdout)
with tempfile.TemporaryDirectory() as folder:
    t=Path(folder);e=root/"examples";c=t/"case";decision=t/"reviewed"
    cmd("start",e/"base.eaf",e/"A.eaf",e/"B.eaf","-o",c)
    note="Independent archive review: retain branch A wording."
    cmd("choose",c,"ann/a1/value","A","--note",note,"-o",decision)
    pub=t/"pub";cmd("export",decision,"-o",pub)
    print("audit valid",cmd("audit",pub))
    merged=pub/"merged.eaf";xml=ET.parse(merged)
    graph=defaultdict(set);keys=set()
    for n in xml.iter():
        attrs=n.attrib
        if "TIME_SLOT_ID" in attrs:keys.add('slot/'+attrs["TIME_SLOT_ID"])
        if "ANNOTATION_ID" not in attrs:continue
        me='ann/'+attrs['ANNOTATION_ID'];keys.add(me)
        for field,prefix in [('TIME_SLOT_REF1','slot/'),('TIME_SLOT_REF2','slot/'),('ANNOTATION_REF','ann/'),('PREVIOUS_ANNOTATION','ann/')]:
            if field in attrs:graph[prefix+attrs[field]].add((me,field))
    for key in keys:
        tr=cmd("trace",pub/"case.json",key)
        assert {(e['entity'],e['field']) for e in tr['direct_dependents']}==graph[key]
        queue=deque([(key,0)]);found={key:0}
        while queue:
            cur,d=queue.popleft()
            for nxt,_ in graph[cur]:
                if nxt not in found:
                    queue.append((nxt,d+1));found[nxt]=d+1
        del found[key]
        assert {e['entity']:e['distance'] for e in tr['affected_entities']}==found
        if key=='ann/a1':
            assert any(e.get('note')==note and e['source']=='A' for e in tr['events_in_application_order'])
    print("all",len(keys),"EAF entities checked against independent dependency graph")
    raw=merged.read_bytes();merged.write_bytes(raw.replace(b'the river',b'changed archive body'))
    cmd("audit",pub,rc=2);merged.write_bytes(raw)
    p=pub/'case.json';meta=json.loads(p.read_text());meta['notes']['ann/a1/value']='later revision';p.write_text(json.dumps(meta))
    cmd('audit',pub,rc=2)
