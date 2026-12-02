"""Original case commissions, folio descriptions and testimony."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Commission:
    title: str
    opening: str
    folios: tuple
    closing: str


BOOKS = (
    Commission("The Ferrywoman's Account",
               "The ferry is sold. A widow has paid us to bind the old tally before the new owner scrapes its slate. One crossing on these leaves was made on credit.",
               (("Latch", "a ferryman's thumb worked through the corner"),
                ("Reed", "three cut reeds pressed flat under a sum"),
                ("Coin", "a pale ring where a copper once lay"),
                ("Bell", "the bell fare crossed out in plum ink"),
                ("Boot", "one small heel printed in river clay")),
               "The widow pays the last fare with a button. Ada takes it."),
    Commission("The Orchard Lease",
               "Two sisters have brought in the tenancy book in a pear crate. The landlord comes at noon. One amendment gives the winter windfalls to whoever gathers them.",
               (("Graft", "red wax enclosing a strand of bast"),
                ("Hive", "a grease mark where the beekeeper signed"),
                ("Spade", "a sketch of a nick in the iron blade"),
                ("Ladder", "a ladder missing its third rung"),
                ("Pear", "one fruit weighed and witnessed in pencil")),
               "Outside, a girl counts the windfalls into her apron."),
    Commission("A Choir of Small Hours",
               "A former night watch has laid a broken bell book on the bench. He can still sing the hours. He wants the names of the women who rang them stitched back in.",
               (("Moth", "a wing caught in the lampblack"),
                ("Cup", "two rings of chicory on the stave"),
                ("Key", "the outline of the belfry key"),
                ("Lark", "a bird drawn with the nib held backward"),
                ("Hem", "a measure copied onto a scrap of blue hem")),
               "The watchman tries one note on the stairs. Someone below answers."),
)

WITNESSES = {
    "ink": ("Ada Vell, press tender", "ink AB", "Was A before B, even with leaves between?"),
    "seam": ("Kit Pike, stitcher", "seam AB", "Did A and B touch, in either order?"),
    "fold": ("Sister Noon, reader", "fold ABC", "Was B somewhere between A and C, in either direction?"),
}


def statement(case, q, yes):
    names = [BOOKS[case.edition].folios[ord(x) - 65][0] for x in q.letters]
    a, b = names[:2]
    if q.craft == "ink":
        first, last = (a, b) if yes else (b, a)
        return f'Ada rubs her thumb. “{first} went through my press before {last}. I kept count on the sill.”'
    if q.craft == "seam":
        if yes:
            return f'Kit knots the loose end. “{a} touched {b}. I could pass one needle straight across.”'
        return f'Kit shakes out a length of flax. “There was paper between {a} and {b}. That was a longer stitch.”'
    c = names[2]
    if yes:
        return f'Sister Noon closes one eye. “{b} lay inside the stretch from {a} to {c}, whichever way you read.”'
    return f'Sister Noon draws a bracket. “Put {a} and {c} at its ends. {b} belongs outside.”'
