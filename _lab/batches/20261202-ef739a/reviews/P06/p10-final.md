# P06 最终独立复验 · P10

复验对象为 Inode Ledger 的 Python CLI，源码 SHA-256 为 `8312c7a1b4c2ecd8c11e071089aef371d1b60d0a79f4967ed1f2c4b473ec0ede`。从 [P08 原评审](p08.md) 提取并原样执行四个 stdin 输入。两个原失败案例已关闭。合法 ABC 的回填和错误 CRC 的退出语义均保留。又用相同及分歧块设备号、后续成员末尾 NUL、仍保持打开的真实 pipe、跨段复用 inode 和损坏的最后一段检验新路径。下方为本次独立运行的原始输出。

```text
source-sha256 8312c7a1b4c2ecd8c11e071089aef371d1b60d0a79f4967ed1f2c4b473ec0ede
valid input-sha256 9a4f33fd194bb29dd367e119e948fc986749159804d0fa3e49a176764f9267aa exit 0
[('sbin/boot', 0, 3, 2, None), ('sbin/rescue', 3, 3, 2, None)]
findings []
checksum input-sha256 05bf4b0feca4fbeae15ecdb0c9b0e3e47d8e2ec0c62152b9cba303090cfb4cc9 exit 2
inode-ledger: offset 0: CRC byte sum 0xc6 differs from 0x1
different-rdev input-sha256 70aa48e9521c85cd4cac86aed8803ffc419bebe24663873b8930ec6b754917fb exit 1
[('tty0', 0, None, None, [4, 0]), ('tty1', 0, None, None, [4, 1])]
findings [{'code': 'rdev-conflict', 'segment': 1, 'members': [1, 2], 'detail': 'linked device numbers disagree: [(4, 0), (4, 1)]'}]
embedded-nul input-sha256 8dfa3bebf28c96cba4e1d5b3efafbbb369871b7367a94dba212d248fdaad5ccd exit 2
inode-ledger: offset 0: symlink target contains a NUL byte
open pipe with writer still connected: first trailer record flushed; same inode 42 across next segment resolves to distinct abc/def hashes, final completion 2/0
late truncated header: one valid segment then exit 2, no complete; error inode-ledger: offset 361: incomplete newc header
equal block rdev passes, different block rdev strict exit 1
later symlink with trailing NUL rejected with member offset: inode-ledger: offset 124: symlink target contains a NUL byte
peak traced parser bytes 64 segments {'full': 163082, 'segments': 29837}
peak traced parser bytes 1024 segments {'full': 2571930, 'segments': 31925}
```

独立峰值测试以一对同 inode 的 CRC 记录加 trailer 为单位输入，用 Python tracemalloc 计解析分配。64 到 1024 段，完整清单从 163,082 增至 2,571,930 字节，流式迭代从 29,837 增至 31,925 字节。测量不含构造输入、不含进程的常驻内存，未覆盖极大单段或压缩归档。实际 stdin 在仍未收到 EOF 时已发送首个段；截断后段退出 2，输出不含完成记录。上述复验通过。

<details><summary>完整复验脚本，可在本工作区运行</summary>

```python
import sys, json, time, select, subprocess, hashlib, io, gc, tracemalloc
from pathlib import Path
base=Path('/workspace/lab')
target=base/'tar-members--ef739a--p06'
src=target/'inode_ledger.py'
review=base/'_lab/batches/20261202-ef739a/reviews/P06/p08.md'
p08=review.read_text().split('```python\n')[1].split('\n```')[0]
sys.argv[1:]=[str(target)]
namespace={}
exec(compile(p08,'<P08-original>','exec'),namespace)
member=namespace['member']
trailer=member('TRAILER!!!')
def call(data,*flags):
    p=subprocess.run([sys.executable,str(src),'-',*flags],input=data,capture_output=True)
    return p.returncode,p.stdout,p.stderr
a=member('l0',links=2)+member('l1',b'abc',links=2)+trailer
b=member('l0',links=2)+member('l1',b'def',links=2)+trailer
p=subprocess.Popen([sys.executable,str(src),'-','--segments-jsonl','--strict'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
p.stdin.write(a);p.stdin.flush()
assert select.select([p.stdout],[],[],4)[0]
first=json.loads(p.stdout.readline());assert first['kind']=='segment'
p.stdin.write(b);p.stdin.close()
rest=[json.loads(x) for x in p.stdout];p.wait(timeout=4)
assert p.returncode==0 and rest[-1]==dict(kind='complete',segments=2,findings=0)
for event,data in zip([first,rest[0]],[b'abc',b'def']):
    assert {row['sha256'] for row in event['segment']['members']}=={hashlib.sha256(data).hexdigest()}
print('open pipe with writer still connected: first trailer record flushed; same inode 42 across next segment resolves to distinct abc/def hashes, final completion 2/0')
n,out,err=call(a+b'x','--segments-jsonl','--strict')
assert n==2 and [json.loads(x)['kind'] for x in out.splitlines()]==['segment'] and str(len(a)+1).encode() in err
print('late truncated header: one valid segment then exit 2, no complete; error',err.decode().strip())
n,out,err=call(member('tty0',mode=0o060600,links=2,rminor=255)+member('tty1',mode=0o060600,links=2,rminor=255),'--strict','--json')
assert n==0 and json.loads(out)['findings']==[]
n,out,err=call(member('tty0',mode=0o060600,links=2,rminor=255)+member('tty1',mode=0o060600,links=2,rminor=256),'--strict','--json')
assert n==1 and json.loads(out)['findings'][0]['code']=='rdev-conflict'
print('equal block rdev passes, different block rdev strict exit 1')
n,out,err=call(member('valid',b'alpha')+member('L',b'target\x00',mode=0o120777),'--strict','--json')
assert n==2 and str(len(member('valid',b'alpha'))).encode() in err
print('later symlink with trailing NUL rejected with member offset:',err.decode().strip())
sys.path.insert(0,str(target))
from inode_ledger import iter_segments,inspect
block=a
for copies in (64,1024):
    result={}
    for mode in ('full','segments'):
        f=io.BufferedReader(io.BytesIO(block*copies));gc.collect();tracemalloc.start()
        count=len(inspect(f)['segments']) if mode=='full' else sum(1 for _ in iter_segments(f))
        current,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert count==copies
        result[mode]=peak
    print('peak traced parser bytes',copies,'segments',result)
    if copies==64: small=result
    else: assert result['segments'] < small['segments']*2 and result['full']>small['full']*8
```

</details>
