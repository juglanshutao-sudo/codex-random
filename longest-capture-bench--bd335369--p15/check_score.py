"""Check numeric-score resolution through the public CLI."""
import json
from pathlib import Path
import tempfile

from verify import cli


def main():
    base = 'samples/initial.json'
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        draft = directory/'record.json'
        score = directory/'excerpt.txt'
        result = cli('score',base,'samples/jansen-wesselink.score','--save',draft)
        expected = json.loads(Path('samples/jansen-wesselink.json').read_text())
        assert json.loads(draft.read_text()) == expected
        assert cli('replay',draft)['after'] == result['after']
        assert result['resolved'][15]['move'] == {'path':[19,28,37],'victims':[23,32]}
        print('Jansen–Wesselink: 18 restored plies; archive equals the manual transcription; '
              '19x37 expanded to 19x28x37.')
        chizhov = cli('score',base,'samples/chizhov-dan-gur.score')
        assert len(chizhov['resolved']) == 20
        assert chizhov['resolved'][18]['move'] == {'path':[37,28,17],'victims':[32,22]}
        print('Chizhov–Dan-Gur (1983): 20 restored plies; 37x17 expanded to 37x28x17.')

        destination = directory/'continuation.json'
        ambiguous = cli('score','samples/ambiguous.json','samples/ambiguous.score',
                        '--save',destination,code=1)
        assert not destination.exists() and ambiguous['reason']=='ambiguous'
        alternatives = [m['path'] for m in ambiguous['candidates']]
        assert alternatives == [[28,17,8,19,28],[28,19,8,17,28]]
        for route in alternatives:
            score.write_text('×'.join(map(str, route)))
            resolved = cli('score','samples/ambiguous.json',score)
            assert resolved['resolved'][0]['move']['path'] == route
        print('Ambiguous 28x28: two legal routes retained; both explicit routes accepted; no file on ambiguity.')

        score.write_text('1.31-26 1...19-23\n2.34-30')
        cli('score',base,score,'--save',destination)
        score.write_text('2...14–19\n3.30-25')
        resumed = cli('score',destination,score)
        assert [r['ply'] for r in resumed['resolved']] == [4,5]
        assert resumed['after'] == cli('replay','samples/jansen-wesselink.json',
                                       '--ply',5)['turns'][0]['turn']['after']
        score.write_text('1.31-26 19-23\n2.34x30')
        invalid = cli('score',base,score,code=1)
        assert invalid['reason']=='no_matching_move' and invalid['at']['line']==2
        assert invalid['at']['ply']==3 and len(invalid['resolved'])==2
        assert [34,30] in [m['path'] for m in invalid['legal_moves']]
        for invalid_text in ('2.31-26', '1...', '1.1.31-26', '', '1.31-26 11-99', '1.31-26 1-1xxx'):
            score.write_text(invalid_text)
            assert cli('score',base,score,code=2)['status']=='error'
        score.write_text('1.31-26')
        assert cli('score',base,score,'--limit',1,code=3)['status']=='incomplete'
        assert cli('score',base,score,'--save',draft,code=2)['status']=='error'
        assert json.loads(draft.read_text()) == expected
        print('Continuation, black labels, wrong move kind, malformed notation, round mismatch, '
              'budget and existing records: passed.')


if __name__ == '__main__':
    main()
