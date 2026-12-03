"""Read signed offsets of the saved PDF's body text in physical PDF points."""
import csv
import sys
from verify import PAIRS, ROOT, U, read_words

example = ROOT/"example"
source = read_words(example/"fold-notes.pdf")
pages = read_words(example/"output/press.pdf")
assert len(pages)==len(PAIRS)
writer = csv.writer(sys.stdout,lineterminator="\n")
writer.writerow(("face","slot","source","origin_on_sheet_pt","observed_x_pt","observed_dx_pt","expected_dx_pt"))
for i,(words,pair) in enumerate(zip(pages,PAIRS)):
    for n,slot,x_mm,sign in zip(pair,("L","R"),(20.5,148.5),(1,-1)):
        token = f"Leaf_{n:02}"
        x0 = dict(source[n-1])[token]+x_mm*U
        x = dict(words)[token]
        shift = sign*(i//2)*4
        assert abs((x-x0)-shift)<.002
        writer.writerow((i+1,slot,n,f"{x0:.5f}",f"{x:.5f}",f"{x-x0:.5f}",shift))
