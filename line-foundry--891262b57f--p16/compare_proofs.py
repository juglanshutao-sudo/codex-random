"""Compare print-room breakpoints with a familiar fixed-width reference workflow."""
from pathlib import Path
import textwrap
from foundry import Policy, compose

source = Path(__file__).with_name("examples").joinpath("press-note.txt").read_text().splitlines()[0]
width = 18
reference = textwrap.wrap(source, width, break_long_words=False, break_on_hyphens=False)
foundry = compose(source, Policy(width))["optimal"]["lines"]
print(f"Source: {source}\nWidth: {width} cells")
print("\nFixed-space reference (Python textwrap):")
for line in reference:
    print(line)
print("\nElastic-space proof (drawn width includes fractional space):")
for line in foundry:
    print(f"{line['preview']:<24} source={line['span']}  space={line['each_glue_quarters']} quarters")
