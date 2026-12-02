# P03 · DecayBench implementation and methods review

Reviewer /root/methods, independent of the owner and the other two research reviewers. Project code and tests were read from a private `git archive` of commit `1f6b1678644084cf335b54b1dc32eec0899eeb1f`, project tree `91c3f45522c004c43ceef4c0dd537642694af8c7`. CPython 3.12.14 on Linux x86_64. No changes to implementation, package tests or experimental evidence.

## Methods and findings

**Finding M1, low, finite-amplitude library input.** `estimate([1.,1.,2**-537],8000)` raises `ValueError('math domain error')`. The final positive energy divided by the initial energy rounds to 0 before the logarithm. The API promises finite amplitudes and returns structured unavailable diagnostics for insufficient fit samples. Recheck a sharp decay and normal measurements using a stable logarithm or explicit underflow handling. This edge lies beyond the dynamic range of the supported integer PCM WAV encodings.

**Finding M2, low, file-validation boundary.** Starting from a one-frame 16-bit stereo PCM WAV, set RIFF size to 42, set data chunk size at byte 40 to 5, append two bytes `01 00` (one audio byte and the RIFF pad). `python decay.py t.wav` exited 0 with duration 0.000125 s and two zero-energy diagnostics. A five-byte data chunk cannot contain an integral number of four-byte frames. `getnframes()` floors the byte count and reading only that count hides the partial frame. The owner should either reject incomplete frames through the CLI or document permitted truncation. Retest valid odd-size mono 8-bit data plus RIFF padding separately.

I traced the two fitted time windows, the signed noise-subtracted energy integral, and the analytic exponential remainder from the first omitted sample. This matches the declared one-pass model. The reference comparison with full integration, subtraction, truncation and residual correction in Guski and Vorländer matches the arms' stated relationship. Both use the same broadband signal and normalized -5 to -25 dB interval. Ground truth, seed reuse, rejected rows and matched denominators are explicit. The 65 dB control did slightly worse for the candidate; the large pooled improvement combines different SNR regimes. The changing noise and two-slope fixtures do not establish performance for all nonstationary tails.

I recomputed all three group medians and the combined test from CSV estimates and generating RT; all 48 primary values are present. Clean 0.8 s envelopes at 8 and 44.1 kHz fit to 0.8 s with the baseline, while the candidate flagged a declining tail. A new seed at 25 dB rejected the candidate endpoint. The same seed at 35, 42 and 65 dB produced 0.7021, 0.7007 and 0.7006 s for a generating 0.7 s. `python -B decay.py evidence/v1/example.wav` reproduced the archived JSON byte-for-byte.

**V1 verdict.** The registered numerical comparison stands. The owner has two bounded error-handling findings for repair/retest. No accuracy conclusion about a real acoustic space follows from this experiment.

## Independent inputs, commands and observed outputs

Run from the extracted `decay-bench--55f5--p03` directory. Save the following independent checker outside the project as `../check03.py`.

```sh
PYTHONPATH=. python -B ../check03.py
python -B -m unittest -v
```

<details><summary>Checker source</summary>

```python
import math, statistics, json
from pathlib import Path
from csv import DictReader
from decay import estimate
from study import measurement
base=Path('evidence/v1')
rows=list(DictReader((base/'grid.csv').open()))
for snrs in ((35,42),(35,),(42,),(65,)):
 r=[x for x in rows if int(x['initial_snr_db']) in snrs]
 err=lambda x,k:abs(float(x[k+'_s'])-float(x['generating_rt_s']))/float(x['generating_rt_s'])
 med=[statistics.median(err(x,k) for x in r if x[k+'_s']) for k in ('baseline','compensated')]
 print('strata',snrs,'n',len(r),'refusals',sum(not x['compensated_s'] for x in r),'medians',*med,'reduction',1-med[1]/med[0])
for rate in (8000,44100):
 rt=.8
 data=[10**(-3*i/(rate*rt)) for i in range(2*rate)]
 out=estimate(data,rate)
 print('clean envelope',rate,'baseline',out['baseline']['t20_s'],'candidate',out['compensated'].get('reason',out['compensated']['t20_s']))
for snr in (25,35,42,65):
 xs=measurement(.7,snr,10029)
 o=estimate(xs,8000)
 print('held-out seed 10029',snr,[o[k].get('reason',o[k]['t20_s']) for k in ('baseline','compensated')])
try: print('abrupt finite tail',estimate([1.,1.,2**-537],8000))
except ValueError as exc: print('abrupt finite tail',repr(exc))
```

</details>

```text
strata (35, 42) n 48 refusals 0 medians 1.259769823520047 0.010832508751710442 reduction 0.991401200005377
strata (35,) n 24 refusals 0 medians 2.657341237342483 0.012524306440442532 reduction 0.9952869032157241
strata (42,) n 24 refusals 0 medians 0.07690492428298135 0.009091045786298046 reduction 0.8817885087195925
strata (65,) n 24 refusals 0 medians 0.008518344838734742 0.008575514510835991 reduction -0.006711359211625911
clean envelope 8000 baseline 0.7999999999999586 candidate nonstationary_tail
clean envelope 44100 baseline 0.799999999999959 candidate nonstationary_tail
held-out seed 10029 25 [5.435306637537941, 'endpoint_near_noise_floor']
held-out seed 10029 35 [2.4530372682860766, 0.7020723114112551]
held-out seed 10029 42 [0.756183876504737, 0.7007069396808381]
held-out seed 10029 65 [0.7008597730917897, 0.7005666839094733]
abrupt finite tail ValueError('math domain error')
test_channels_and_integer_widths (test_decay.DecayTests.test_channels_and_integer_widths) ... ok
test_cli_reports_wav_and_rejects_damaged_header (test_decay.DecayTests.test_cli_reports_wav_and_rejects_damaged_header) ... ok
test_exact_geometric_envelope (test_decay.DecayTests.test_exact_geometric_envelope) ... ok
test_hard_inputs (test_decay.DecayTests.test_hard_inputs) ... ok
test_noisy_recovery_and_scale_invariance (test_decay.DecayTests.test_noisy_recovery_and_scale_invariance) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.235s

OK
```

## Independent V3 methods retest · 2026-12-02

Reviewed commit `9dc5b3c571acb506dbe8089ec3de042562865a9c`, project tree `daadef32c25e174939dbd2570e2285cb86a15937`. Original independent methods reviewer, CPython 3.12.14, Linux x86_64. Extracted a clean archive, reran the V1 checker above and executed `python -B -m unittest -v`.

**Disposition: registered results and V3 shape experiment pass. P03-M1 and the original P03-M2 reproducer are fixed. One related malformed-input case remains open at this pin.** The abrupt finite tail now produces separate structured unavailability reasons. A physically present fifth data byte in four-byte stereo frames is rejected with exit 2. A valid five-byte unsigned mono data chunk with one RIFF padding byte is accepted. Both behaviors were measured through the public command.

**P03-M3, low, WAV reader.** If the same malformed five-byte stereo data declaration is also truncated on disk to *four* payload bytes, the command accepts the partial file. The 48-byte test file declares a 42-byte RIFF payload and a five-byte data chunk, with C=2, sample width=2, rate=8000 and four physical zero data bytes. Invoke `python -B decay.py truncated.wav`; exit was 0, duration 0.000125 s. The reader's extra-frame read reports precisely four physical bytes, equal to the floored frame count times the frame width. The owner should inspect the declared data-chunk size/physical bounds or retain the input-integrity limitation. This case has no effect on the shipped audio and numerical experiments.

For an independent local-slope check I used five exact piecewise-linear dB energy decays. The early slope was −60/0.99 dB/s and the late slope was divided by each of 0.25, 0.75, 1, 1.25 and 2, with the knee between both scored ranges. All estimated ratios agreed within 1e-10 relative error and each received the appropriate class. The project program `python -B profile_study.py ../profiles` regenerated the 48-row CSV, summary and measured-crops JSON byte-for-byte. The field evidence measures crop sensitivity on one waveform without calibrated reverberation truth. Independent V1 medians were also unchanged.

Observed output:

```text
strata (35, 42) n 48 refusals 0 medians 1.259769823520047 0.010832508751710442 reduction 0.991401200005377
strata (35,) n 24 refusals 0 medians 2.657341237342483 0.012524306440442532 reduction 0.9952869032157241
strata (42,) n 24 refusals 0 medians 0.07690492428298135 0.009091045786298046 reduction 0.8817885087195925
strata (65,) n 24 refusals 0 medians 0.008518344838734742 0.008575514510835991 reduction -0.006711359211625911
clean envelope 8000 baseline 0.7999999999999586 candidate nonstationary_tail
clean envelope 44100 baseline 0.799999999999959 candidate nonstationary_tail
held-out seed 10029 25 [5.435306637537941, 'endpoint_near_noise_floor']
held-out seed 10029 35 [2.4530372682860766, 0.7020723114112551]
held-out seed 10029 42 [0.756183876504737, 0.7007069396808381]
held-out seed 10029 65 [0.7008597730917897, 0.7005666839094733]
abrupt finite tail {'baseline': {'status': 'unavailable', 'reason': 'too_few_fit_samples', 't20_s': None}, 'compensated': {'status': 'unavailable', 'reason': 'too_short_for_floor', 't20_s': None}}
finite abrupt input too_few_fit_samples too_short_for_floor
declared 5 bytes 2 channels 2 byte width; exit 2 input error: incomplete WAV frame data
declared 5 bytes 1 channels 1 byte width; exit 0 0.000625
known integrated slope ratio 0.25 0.25 faster_late_decay
known integrated slope ratio 0.75 0.7499999999999999 similar
known integrated slope ratio 1.0 1.0 similar
known integrated slope ratio 1.25 1.2500000000000002 similar
known integrated slope ratio 2.0 2.0000000000000004 slower_late_decay
----------------------------------------------------------------------
Ran 9 tests in 1.589s

OK
```

<details><summary>Additional reproducible checks</summary>

The complete additional independent checker follows. Run in the pinned project with `PYTHONPATH=. python -B ../extra03.py`.

```python
from decay import estimate,describe_shape,read_wav
import math,struct,tempfile,wave,subprocess,sys,json
from pathlib import Path
a=estimate([1.,1.,2**-537],8000)
assert (a['baseline']['reason'],a['compensated']['reason'])==('too_few_fit_samples','too_short_for_floor')
print('finite abrupt input',a['baseline']['reason'],a['compensated']['reason'])
with tempfile.TemporaryDirectory() as t:
 f=Path(t)/'test.wav'
 for channels, width, payload, valid in [(2,2,b'\x00'*4+b'\x01',False),(1,1,b'\x80'*5,True)]:
  fs=8000; align=width*channels
  fmt=struct.pack('<HHIIHH',1,channels,fs,fs*align,align,width*8)
  body=b'WAVEfmt '+struct.pack('<I',16)+fmt+b'data'+struct.pack('<I',len(payload))+payload+(b'\x00' if len(payload)%2 else b'')
  f.write_bytes(b'RIFF'+struct.pack('<I',len(body))+body)
  p=subprocess.run([sys.executable,'-B','decay.py',str(f)],capture_output=True,text=True)
  assert p.returncode==(0 if valid else 2),(p.returncode,p.stderr)
  print('declared 5 bytes',channels,'channels',width,'byte width; exit',p.returncode,p.stderr.strip() if p.stderr else json.loads(p.stdout)['duration_s'])
for t in (0.25,0.75,1.0,1.25,2.0):
 # Explicit integrated-energy trace has a known slope before and after -12 dB.
 fs=10000; knee=.2; early=.99; late=early*t
 e=[10**((-60*min(i/fs,knee)/early-60*max(0,i/fs-knee)/late)/10) for i in range(14001)]
 sh=describe_shape(e,fs)
 assert math.isclose(sh['late_over_early'],t,rel_tol=1e-10)
 print('known integrated slope ratio',t,sh['late_over_early'],sh['flag'])
```

</details>

## V4 independent methods retest · 2026-12-02

**Verdict: pass. P03-M1, M2 and M3 closed.** Independent methods reviewer /root/methods reran the cases in a clean archive of commit `fb4767047e7c7da289e24f1ac28f72aa4473d872`, P03 tree `ea135aeda73cbaf12818eef89af09d2e01b35c3e`, using CPython 3.12.14 on Linux x86_64.

The original 48-byte M3 file (RIFF payload declaration 42, data declaration 5, four physical stereo PCM bytes) now exits 2 with an input error and empty standard output. With the outer declaration reduced to the physical length, the reader instead correctly catches the data chunk exceeding its parent. The prior M2 complete odd-sized stereo chunk fails its whole-frame check, and the prior M1 abrupt finite waveform again returns structured unavailable estimates. Four additional broken chunk/header/padding combinations failed cleanly. Twelve legal configurations spanning 8/16/24/32-bit PCM and one, two or three channels decoded all 24 channels exactly. Each configuration included odd padded metadata, trailing in-form metadata, and bytes after the declared form. Nonseekable input via a pipe gave byte-identical CLI output for every configuration. A separate extensible PCM-24 stereo control decoded to +0.5 and −0.5. These results cover the documented integer PCM scope.

From the extracted project, `python -B -m unittest -v` passed all 11 tests. I ran `python -B study.py ../stationary`, `python -B profile_study.py ../profile` and `python -B decay.py evidence/v1/example.wav`. The four stationary study files, three shape/field study files and default WAV JSON each matched their archived counterparts byte-for-byte.

Independent boundary checker and observed output (run with `PYTHONPATH=. python -B ../check_v4.py` from the project):


```text
M3 outer size 42, declared data 5 / physical 4 2 input error: invalid or truncated RIFF form length
M3 variant outer size 40 2 input error: RIFF chunk or its padding exceeds the declared form length
M2 declared data 5 / physical 5 plus RIFF padding 2 input error: incomplete WAV frame data
full frame is missing 2 input error: RIFF chunk or its padding exceeds the declared form length
trailing unknown chunk lacks pad 2 input error: RIFF chunk or its padding exceeds the declared form length
unknown chunk ends beyond physical bytes 2 input error: RIFF chunk or its padding exceeds the declared form length
fragment of chunk header 2 input error: incomplete RIFF chunk header
legal mixed RIFF chunks: PCM widths x channel counts 12 channel arrays 24 FIFO outputs equal to paths 12
extensible stereo PCM-24: first/second [0.5, -0.5]
M1 abrupt finite signal too_few_fit_samples too_short_for_floor

Ran 11 tests in 1.529s

OK
```

<details><summary>V4 boundary input generator and assertions</summary>

```python
import json,struct,subprocess,sys,tempfile
from pathlib import Path
from decay import read_wav,estimate
fmt=lambda channels,bits: struct.pack('<HHIIHH',1,channels,8000,8000*channels*bits//8,channels*bits//8,bits)
def chunk(tag,raw):
 return tag+struct.pack('<I',len(raw))+raw+bytes(len(raw)%2)
def form(chunks,declared=None):
 body=b'WAVE'+chunks
 return b'RIFF'+struct.pack('<I',len(body) if declared is None else declared)+body
def cli(fn, stdin=None):
 return subprocess.run([sys.executable,'-B','decay.py',str(fn)],input=stdin,capture_output=True)
def invalid(name,raw,fn):
 fn.write_bytes(raw)
 p=cli(fn)
 assert p.returncode==2 and not p.stdout and b'input error' in p.stderr
 print(name, p.returncode,p.stderr.decode().strip())
with tempfile.TemporaryDirectory() as base:
 f=Path(base)/'test.wav'
 a=chunk(b'fmt ',fmt(2,16)); h=b'data'+struct.pack('<I',5); wav=form(a+chunk(b'data',bytes(4)))
 invalid('M3 outer size 42, declared data 5 / physical 4',form(a+h+bytes(4),42),f)
 invalid('M3 variant outer size 40',form(a+h+bytes(4)),f)
 invalid('M2 declared data 5 / physical 5 plus RIFF padding',form(a+h+bytes(6)),f)
 invalid('full frame is missing',form(a+b'data'+struct.pack('<I',8)+bytes(4)),f)
 invalid('trailing unknown chunk lacks pad',form(a+chunk(b'data',bytes(4))+b'JUNK'+struct.pack('<I',3)+b'abc'),f)
 invalid('unknown chunk ends beyond physical bytes',form(a+chunk(b'data',bytes(4))+b'JUNK'+struct.pack('<I',5)+b'ab'),f)
 invalid('fragment of chunk header',form(a+chunk(b'data',bytes(4))+b'abc'),f)
 n=0
 for bits in (8,16,24,32):
  for channels in (1,2,3):
   width=bits//8; samples=[]; raw=bytearray()
   for i in (1,2,3,4,5):
    row=[]
    for c in range(channels):
     val=(i+c-4) * 2**(bits-4)
     row.append(val/2**(bits-1))
     raw.extend((val+(128 if bits==8 else 0)).to_bytes(width,'little',signed=bits!=8))
    samples.append(row)
   a=chunk(b'fmt ',fmt(channels,bits))
   stream=form(chunk(b'JUNK',b'abc')+a+chunk(b'LIST',b'INFO')+chunk(b'data',raw)+chunk(b'note',b'k'))+b'outside'
   f.write_bytes(stream)
   for c in range(channels):
    assert read_wav(f,c+1)==([row[c] for row in samples],8000)
    n+=1
   p=cli(f); assert p.returncode==0 and json.loads(p.stdout)['duration_s']==5/8000
   pipe=cli('/dev/stdin',stream); assert pipe.returncode==0 and pipe.stdout==p.stdout
 print('legal mixed RIFF chunks: PCM widths x channel counts',12,'channel arrays',n,'FIFO outputs equal to paths',12)
 # WAVE_FORMAT_EXTENSIBLE PCM, two channels, three precision bytes in each container.
 guid=bytes.fromhex('0100000000001000800000aa00389b71')
 ext=struct.pack('<HHIIHHHHI',0xfffe,2,8000,48000,6,24,22,24,3)+guid
 f.write_bytes(form(chunk(b'fmt ',ext)+chunk(b'data',b'\x00\x00\x40\x00\x00\xc0')))
 assert read_wav(f,1)==([0.5],8000) and read_wav(f,2)==([-0.5],8000)
 print('extensible stereo PCM-24: first/second',[0.5,-0.5])
 result=estimate([1.,1.,2**-537],8000)
 print('M1 abrupt finite signal',result['baseline']['reason'],result['compensated']['reason'])
 assert result['baseline']['reason']=='too_few_fit_samples' and result['compensated']['reason']=='too_short_for_floor'
```

</details>
