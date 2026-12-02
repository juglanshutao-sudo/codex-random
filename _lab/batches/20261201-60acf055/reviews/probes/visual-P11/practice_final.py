import sys,re,subprocess,pexpect
from pathlib import Path
import fitz
root=Path(sys.argv[1]);python=sys.executable
# Transcription of the six words and their paired responses from the reviewed practice PDFs.
pairs={'这道长。':('04','水也有一道。'),'慢点。':('01','留一条缝。'),'贴紧。':('02','脚跟着地。'),'量量。':('06','到这儿了。'),'收好。':('05','轻些卷。'),'摁住。':('03','别让纸滑。')}
for variant in ('standard','variation'):
 var=['--variant'] if variant=='variation' else []
 pdf=fitz.open(root/'edition'/variant/'practice.pdf');assert len(pdf)==1
 page=''.join(pdf[0].get_text().split())
 for cue,(idx,phrase) in pairs.items():
  assert cue in page and phrase in page and '核对会合'+idx in page
 for role in 'AB':
  with pexpect.spawn(python,['-B',str(root/'pickup.py'),'--role',role,'--drill','--seed','711']+var,encoding='utf8',timeout=5) as child:
   seen=[]
   for n in range(3):
    child.expect('提示词　([^\r\n]+)');cue=child.match[1];seen.append(cue)
    child.expect('接句 > ')
    if n==0:
     child.sendline('99 别处');child.expect('接句 > ');child.sendline('?');child.expect('接句 > ')
    child.sendline(' '.join(pairs[cue]))
   child.expect('三场走完，共接回 3 次');child.expect(pexpect.EOF)
   print(variant,role,'recovered',seen)
 text=subprocess.check_output([python,'-B',str(root/'pickup.py'),'--role','B','--heard','摁住']+var,text=True)
 print(text.splitlines()[-1]); assert ('第 060 拍' in text and ('我头顶那根线' in text if var else '休' in text))
