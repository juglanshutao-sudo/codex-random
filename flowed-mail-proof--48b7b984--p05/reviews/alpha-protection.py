"""Run from project root. Reapply two independent transport changes to the export."""
import sys
import quopri
from email import policy
from email.parser import BytesParser
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from flowed import proof
src=b'Content-Type: text/plain; format=flowed; DelSp=yes\r\n\r\n> A  \r\n> B\r\n> -- \r\n'
meaning=lambda r: [(u['kind'],u['text'],u['depth']) for u in r['units']]
_,out,ledger=proof(src,None,8)
head,body=out.split(b'\r\n\r\n',1)
node=BytesParser(policy=policy.default).parsebytes(out)
assert str(node['Content-Transfer-Encoding'])=='quoted-printable'
assert quopri.decodestring(body)==node.get_payload(decode=True)
for action in ['trim','pad']:
    lines=[line.rstrip(b' \t') if action=='trim' else line+b'\t ' for line in body.splitlines()]
    modified=head+b'\r\n\r\n'+b'\r\n'.join(lines)+b'\r\n'
    result=meaning(proof(modified,None,72)[2])
    assert result==meaning(ledger)
    print(action,result)
