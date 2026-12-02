"""Executable acceptance checks; subprocesses reopen the saved matches for each action."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from fractions import Fraction
from auction import Position, bounds, choices, equilibrium, settle

def cli(*args, valid=True, parse=True):
    res = subprocess.run([sys.executable,"-B","auction.py",*map(str,args)],capture_output=True,text=True)
    assert (res.returncode==0)==valid,(args,res.stderr)
    if not valid:
        return res.stderr.strip()
    return json.loads(res.stdout) if parse else res.stdout.strip()

def check_analysis_phase(match, open_for_analysis):
    before = match.read_bytes()
    for command in (("analyze",match,"A"),("analyze",match,"B"),("equilibrium",match)):
        if open_for_analysis:
            assert cli(*command)
        else:
            assert "before the first commitment" in cli(*command, valid=False)
    assert match.read_bytes() == before

def main():
    row = Position(turn=8,wallets=(1,1),books=((1,1,0),(0,0,0)),points=(5,4))
    assert choices(row,((2,3),),"A")==[{"bid":0,"guarantee":-2,"counterbid":1},{"bid":1,"guarantee":8,"counterbid":0}]
    assert settle(row,(2,3),1,1).tie==1
    assert bounds(row,((2,3),))==(8,8)
    # Protect remaining funds when a low-value lot comes before a four-point one.
    near=Position(turn=7,wallets=(1,1),tie=1)
    scores=choices(near,((0,1),(1,4)),"A")
    assert scores[0]["guarantee"]>scores[1]["guarantee"],scores
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        solo,mail=root/"solo.json",root/"mail.json"
        start=cli("new",solo,"--seed",11)
        other=cli("new",mail,"--mode","mail","--seed",19)
        assert start["remaining_lots"]!=other["remaining_lots"]
        for bid in (1,0,2,1,0,2,0):
            cli("bid",solo,bid)
        saved=solo.read_bytes()
        op=cli("analyze",solo,"A")
        assert len(op)==4 and solo.read_bytes()==saved
        cli("bid",solo,1)
        final=cli("bid",solo,2)
        assert final==cli("show",solo) and final["settled"]==9 and sum(final["wallets"])>=0
        assert len(final["ledger"])==9
        assert "finished" in cli("bid",solo,0,valid=False)
        corrupt=root/"broken"
        data=json.loads(solo.read_text())
        data["events"][0]["rival"]+=1
        corrupt.write_text(json.dumps(data))
        assert "invalid solo event" in cli("show",corrupt,valid=False)
        slip=cli("paper",mail,"A",parse=False)
        assert "Bid ______" in slip and "Lot 1" in slip
        # Duplicate fields are ambiguous across parsers, even if the final value is valid.
        corrupt.write_text(solo.read_text().replace('"seed":', '"seed": 0, "seed":', 1))
        assert "duplicate JSON field" in cli("show",corrupt,valid=False)
        frozen = cli("equilibrium","evidence/mixed-endgame.json")
        assert frozen["expected_margin_A"] == "-10/11"
        assert (frozen["pure_floor_A"], frozen["pure_ceiling_A"]) == (-6,2)
        assert equilibrium([[1,-1],[-1,1]]) == (0,[Fraction(1,2)]*2,[Fraction(1,2)]*2)
        # A single equal entry, dominated bids, and an asymmetric game with a saddle point.
        for matrix,expected in [([[5]],5),([[-4,-4],[-4,-4]],-4),([[2,4],[1,7]],2)]:
            assert equilibrium(matrix)[0] == expected
        assert cli("show","evidence/sample-match.json")["winner"] == "B"
        # Genuine two-file opening ceremony, repeated until the correspondence game ends.
        for turn in range(9):
            openings=[]
            for seat,bid in zip("AB",(1,0 if turn==0 else 1)):
                order=root/f"{seat}-{turn}.json"
                h=cli("seal",mail,seat,bid,order,parse=False)
                assert len(h)==64
                assert "salt" not in mail.read_text() if turn==0 else True
                openings.append((seat,order,h))
            a,b=openings
            if turn >= 7:
                check_analysis_phase(mail, True)
            cli("commit",mail,a[0],a[2])
            if turn >= 7:
                check_analysis_phase(mail, False)
            saved=mail.read_bytes()
            assert "precede" in cli("open",mail,a[1],valid=False)
            assert saved==mail.read_bytes()
            cli("commit",mail,b[0],b[2])
            if turn >= 7:
                check_analysis_phase(mail, False)
            if turn==0:
                changed=json.loads(a[1].read_text())
                duplicate=a[1].read_text().replace('"bid":', '"bid": 6, "bid":', 1)
                corrupt.write_text(duplicate)
                assert "duplicate JSON field" in cli("open",mail,corrupt,valid=False)
                changed["salt"]="0"*64
                corrupt.write_text(json.dumps(changed))
                assert "differs" in cli("open",mail,corrupt,valid=False)
            cli("open",mail,b[1])
            if turn >= 7:
                check_analysis_phase(mail, False)
            seen=cli("show",mail)
            assert seen["opened"]==["B"]
            end=cli("open",mail,a[1])
            if turn<8:
                cli("open",mail,a[1],valid=False)
        assert end["settled"]==9 and end==cli("show",mail)
        return {"solo_final":final,"mail_final":end,"endgame_save_instead_of_bid":scores,
                "mail_analysis_phases":"both seats and equilibrium allowed before commitment; denied after first commitment, both commitments, and partial reveal for each final lot", "mixed_endgame":frozen, "acceptance":"duplicate fields rejected; exact mixed strategies and included samples verified; two full matches, replay, early opening, wrong salt, old opening, tampered match, terminal guard, seed variation and hand-derived endgame passed"}
if __name__=="__main__":
    print(json.dumps(main(),indent=2))
