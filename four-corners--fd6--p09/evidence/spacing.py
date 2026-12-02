"""Measure the two reviewer-flagged word gaps, and read the tenor clef's octave size."""
import json
import sys
import fitz

def measure(filename):
    with fitz.open(filename) as doc:
        out = {}
        for page, (lo, hi, bar) in zip(doc, [(110,225,5), (225,340,14)]):
            words = sorted((w for w in page.get_text('words')
                            if 640 < w[1] < 646 and lo < w[0] < hi), key=lambda w:w[0])
            assert len(words) == 4, words
            out[f'tenor_bar_{bar}'] = {'pair':[words[i][4] for i in (1,2)],
                                        'clearance_pt':round(words[2][0]-words[1][2],2)}
        octave = [span for b in doc[0].get_text('dict')['blocks'] for line in b.get('lines',[])
                  for span in line['spans'] if span['text'] == '8' and span['origin'][0]<90]
        assert len(octave) == 2
        out['octave_size_pt'] = octave[0]['size']
        return out

if __name__=='__main__':
    print(json.dumps(measure(sys.argv[1]),indent=2))
