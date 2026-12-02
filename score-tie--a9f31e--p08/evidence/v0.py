"""Probe two distinct FIDE 2026 dummy ceilings before building import/ranking."""
from fractions import Fraction as F

# Four rounds. A scores 3.5, including a pairing bye and a forfeit win.
# The forfeiting opponent earned 0.5 and had one trailing requested zero bye.
own, rounds, other_raw = F('3.5'), 4, F('0.5')
other_adjusted = other_raw + F('0.5')
bye_dummy = min(own, F(rounds, 2))
forfeit_dummy = min(own, other_adjusted)
print(f"Raw score (2024 dummy)={own}; 2026 bye dummy={bye_dummy}; forfeit dummy={forfeit_dummy}")
assert (bye_dummy, forfeit_dummy) == (2, 1)
print("PASS: bye and forfeit have different upper bounds; trailing zero becomes a draw for opponents.")
