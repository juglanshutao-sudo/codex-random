"""Check the factor controls of the counterfactual study from released audio alone."""
import argparse
import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np

from verify import pcm


RATE, CELL = 44100, 88200
MATERIALS = ("榉木桌", "瓷砖桌", "薄钢板桌")


def decode_cells(folder):
    complete = pcm(folder/"count-again.flac")
    assert complete.shape == (851130,2)
    with (folder/"key.csv").open() as f:
        key = list(csv.DictReader(f))
    assert len(key) == 9
    cells = {}
    for row in range(1,4):
        selected = [e for e in key if int(e["row"]) == row]
        assert {e["surface"] for e in selected} == set(MATERIALS)
        assert {e["coin"] for e in selected} == [{ "薄铜币" }, { "小镍币" }, { "厚黄铜币" }][row-1]
        assert [int(e["position"]) for e in selected] == [1,2,3]
        solo = pcm(folder/f"row-{row}.flac")
        assert solo.shape == (3*CELL,2)
        if row > 1:
            gap_start = (row-1)*3*CELL+(row-2)*28665
            assert not np.any(complete[gap_start:gap_start+28665])
        for col,e in enumerate(selected):
            start = (row-1)*(3*CELL+28665) + col*CELL
            assert (int(e["start_frame"]), int(e["end_frame_exclusive"])) == (start,start+CELL)
            part = solo[col*CELL:(col+1)*CELL]
            assert np.array_equal(part,complete[start:start+CELL])
            for sec in (.12,.49,1.10):
                i = round(sec*RATE)
                assert np.max(np.abs(part[i:i+60])) > 150
            assert not np.any(part[:round(.12*RATE)]) and not np.any(part[round(1.92*RATE):])
            assert np.abs(part).max() < 32767
            cells[row,e["surface"]] = part
    return cells, complete


def check_factors(cells):
    # If only the surface is replaced, subtracting two surfaces gives exactly
    # the same time-domain difference for each coin. Exchanging coin gives the dual test.
    row_pairs = list(combinations(range(1,4),2))
    surface_pairs = list(combinations(MATERIALS,2))
    errors = []
    for i,j in row_pairs:
        for a,b in surface_pairs:
            error = cells[i,a]-cells[i,b]-cells[j,a]+cells[j,b]
            errors.append(np.max(np.abs(error)))
    assert max(errors) == 0, int(max(errors))
    def rms_db(samples):
        return round(float(20*np.log10(np.sqrt(np.mean((samples/32768.)**2)))),2)
    surfaces = [rms_db(cells[1,a]-cells[1,b]) for a,b in surface_pairs]
    coins = [rms_db(cells[i,MATERIALS[0]]-cells[j,MATERIALS[0]]) for i,j in row_pairs]
    assert min(surfaces+coins) > -50
    return {"checked_rectangles":len(errors),"peak_interaction_residual_lsb":int(max(errors)),
            "material_pair_order":["wood-tile","wood-steel","tile-steel"],"material_difference_rms_dbfs":surfaces,
            "coin_pair_order":["copper-nickel","copper-brass","nickel-brass"],"coin_difference_rms_dbfs":coins}


def audit(folder):
    cells, full = decode_cells(folder)
    factors = check_factors(cells)
    wrong = cells.copy()
    wrong[1,MATERIALS[0]],wrong[1,MATERIALS[1]] = wrong[1,MATERIALS[1]],wrong[1,MATERIALS[0]]
    try:
        check_factors(wrong)
    except AssertionError as error:
        mismatch = int(error.args[0])
        assert mismatch > 100
    else:
        raise AssertionError("Wrong material labels passed")
    original = pcm(Path("audio/last-small-change.flac"))
    original_digest = hashlib.sha256(original.astype("<i2").tobytes()).hexdigest()
    assert original_digest == "7c205ad656113747d744c3a02ef345fdc3f150c0fd5e1799c3b8d2ab5784ba58"
    return dict(factors, duration_s=len(full)/RATE, unique_cells=len(cells),
                swapped_labels_residual_lsb=mismatch, master_peak_lsb=int(np.abs(full).max()),
                pcm_sha256=hashlib.sha256(full.astype("<i2").tobytes()).hexdigest(),
                original_master_pcm_sha256=original_digest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?", default=Path("audio/study"))
    print(json.dumps(audit(cli.parse_args().folder),ensure_ascii=False,indent=2))
