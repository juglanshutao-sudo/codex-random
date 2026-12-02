# P16 independent acceptance

Reviewer /root/p15 · author /root/p16 · Linux / Python 3.12.14. Review used the actual CLI, independent temporary CSVs, JSON models and MIDI readback. The reviewer did not edit the product.

## V1 freeze

Checked all six hashes in evidence/v1-fingerprint.txt. Core cc5a8e90688c08d3b08aa8bd66a8e86bbb82af8f820f0acd831e1b112261b47d; CLI a77866261721914e387d35b4490327b996fbfd9a15489f8722a0998e261a6ae1; distributed model e2995328e806d64d80867d1ceeee651be49220294980cc93e326e52b097a25fe.

- Ran `python3 run.py train --data data/samples.csv --out /tmp/p15-independent-model.json`. The independently trained file matched the distributed model byte for byte. `predict --model /tmp/p15-independent-model.json 600 399 201 591 406 202` returned skip, distance 0.01623, nearest recorded group drummer10/session1/1. Off-pattern `74 700 119 322 1034 86` returned unknown, outside_class_radius, distance 0.99674. Evaluation independently returned disjoint 15 train/15 test groups, all 18 deliberately unknown rows rejected, 24/27 known correctly labeled, 3 known skip rejected. The three transformations of one recording are correlated, so there are 15 independent test recordings here.
- Downloaded the original public [Groove MIDI v1.0.0 MIDI archive](https://storage.googleapis.com/magentadata/datasets/groove/groove-v1.0.0-midionly.zip), SHA-256 651cbc524ffb891be1a3e46d89dc82a1cecb09a57c748c7b45b844c4841dcc1e. Used a separate mido 1.3.3 implementation, independently read every annotated MIDI track, selected percussion-channel positive-velocity note-on events of the given voice, deduplicated ticks and sliced the seven onsets at the declared index. All 30 source hashes and onset lists matched. All 180 recorded intervals matched adjacent tick differences × tempo / PPQ within 0.0000051 ms. Independent script included below. The annotations are reproducible selections; they do not constitute blind empirical class labels.
- Created two nonempty training groups for each of even/lilt. Added two exact and one slightly different even takes to group ea. Adding an ea test row produced exit 2 and identified a group crossing splits.
- Finding A. Predicting the exact measured variant `210 198 203 198 200 201` returned id 0 (all 200 ms) as nearest_training_example, although the supplied id 2 exactly matched. Consumers could mistake a single group representative for the closest observed take.
- Finding B. Set one class radius in a copied model JSON to -1 and reopened through predict. It returned exit 0 with an ordinary unknown result, allowing invalid model state to masquerade as a rejected rhythm. Requested explicit validation for reopened models. Both assigned to /root/p16.

## V2 retest

Independently checked core c56f9bf3b13270b6bf8d68f2b113a691665a39de7cf858dacf6809f2f56e08b6, CLI b874767f69aec3aed7309bc29101ab4168e4cf40035e7c11a2ef1121e562f7d6 and model 5bc81f98d3ea5867eb62736ae41a0c947fd968c76a20872597c29d2d698ccc9a. Retrained the temporary CSV and reopened it. The same exact input selected id 2, example_scope all_training_rows. The saved invalid V1 JSON returned status 2, “model: even radius must be finite and nonnegative.” Both V1 findings closed.

## Independent MIDI reproduction

Install mido 1.3.3 in an isolated environment. From the P16 project directory run the following with groove.zip at the downloaded archive path.

```python
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
import csv, mido

def rows(name):
    return list(csv.DictReader((Path('data') / name).open()))

measured = {r['group']: r for r in rows('samples.csv') if r['source']=='recorded'}
annotation = {r['recording']: r for r in rows('annotations.csv')}
voices = {'hat': {22,26,42,46}, 'snare': {37,38,40}, 'ride': {51,53,59}, 'kick': {36}}
with ZipFile('groove.zip') as z:
    for r in rows('provenance.csv'):
        group = r['group']
        a = annotation[group]
        raw = z.read('groove/'+r['archive_member_after_groove'])
        assert sha256(raw).hexdigest() == r['midi_sha256']
        track = mido.MidiFile(file=BytesIO(raw))
        t, tempo, hits = 0, 500000, set()
        for evt in track.tracks[0]:
            t += evt.time
            if evt.type == 'set_tempo': tempo = evt.tempo
            if evt.type=='note_on' and evt.velocity and evt.channel==9 and evt.note in voices[a['voice']]:
                hits.add(t)
        i = int(a['first_event'])
        ts = sorted(hits)[i:i+7]
        assert ts == list(map(int, r['onset_ticks'].split()))
        values = [(y-x)*tempo/1000/track.ticks_per_beat for x,y in zip(ts, ts[1:])]
        assert max(abs(x-y) for x,y in zip(values,map(float,measured[group]['intervals_ms'].split()))) <= .0000051
```

## V3 independent final retest

Verified all eight V3 hashes. Core 3780d14265c7996a779c9813f62e875dda73b800dd252bfc84472983f157b387, phase a05989468892c98f37326b6b79a320f48e10afa4ae0427c0e7cb2b9ba7480278, CLI a5cfbe53913e9c7d9b50b0106727e71d681a3bbd389c473a4397d0840251b8ac, model 8d8c62467c0e41fde1324a68de4d55b9ac7ac0afe6084888859c42cc607ed387. `python -B -m unittest -q` passed 13 tests. The model rebuilt byte-identically through train.

Independently rotated *each training row* left by SHA256(id)[0] mod 6 and retrained. A separate predictor read the JSON, calculated centered log intervals and enumerated the applicable class-center rotations. For all six rotations of each held-out recorded excerpt the fixed-start model recovered 31/54 known rotations and rejected 36/36 unknown rotations. Both original-trained and randomly rotated-trained cyclic models recovered 48/54 and rejected 36/36. Every known rotated-trained cyclic prediction and distance agreed with original-trained cyclic to 1e-12. Also called the CLI with a shifted held-out skip excerpt and reconstructed the reported distance to the nearest example using its returned shift; class, distance, and alignment agreed to 1e-12.

Scope accepted: genuine recorded intervals, explicit synthetic tempo copies, custom retraining and persisted inference, group-separated evaluation, cyclic position and documented rejection with calibrated-radius / runner-up diagnostics. The nine known and six unknown base recordings are selected excerpts, some from the same players. Real-time microphone capture, live playing and population-level accuracy were outside this test. Signed /root/p15.
