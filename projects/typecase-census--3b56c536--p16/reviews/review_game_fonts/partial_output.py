import pathlib, subprocess, tempfile, sys
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
p = pathlib.Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp); key=Ed25519PrivateKey.generate()
    priv=d/'key'; pub=d/'pub'; report=d/'audit.json'; signature=d/'audit.sig'
    priv.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
    def cmd(what, *args):
        res=subprocess.run([sys.executable,'-B','typecase.py',what,'--font','A=fixtures/A.ttf',*map(str,args)],capture_output=True,text=True)
        print(what,str(args),res.returncode,res.stderr.strip() or res.stdout.strip(),flush=True)
        return res.returncode
    assert cmd('solve','--text','a','--output',report,'--sign-key',priv,'--signature',signature)==0
    check=(report,'--trusted-key',pub,'--signature',signature)
    assert cmd('verify',*check)==0
    old=signature.read_bytes()
    assert cmd('solve','--text','b','--output',d/'not-created'/'audit.json','--sign-key',priv,'--signature',signature)==2
    print('Existing signature bytes preserved on error?', old == signature.read_bytes())
    print('Post-failure verification exit', cmd('verify',*check))
