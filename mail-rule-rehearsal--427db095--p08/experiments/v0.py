"""Check against hand-labeled outcomes before implementing a script grammar."""
import json
from email import policy
from email.parser import BytesHeaderParser

mail = b'Subject: Weekly\r\n digest\r\nX-Team: finance\r\nX-Team: print\r\nX-Empty:\r\n\r\nbody'
message = BytesHeaderParser(policy=policy.default).parsebytes(mail)
checks = [
    ('Subject', 'weekly digest', True),
    ('X-Team', 'print', True),
    ('X-Empty', '', True),
    ('X-Missing', '', False),
]
for name, key, expected in checks:
    values = message.get_all(name, [])
    actual = any(str(v).lower() == key for v in values)
    print(json.dumps(dict(field=name, values=values, key=key, expected=expected, actual=actual)))
    assert actual == expected
print('4/4 cases match hand labels (ASCII fixtures).')
