"""Create an original 16-page reader-order field notebook for the example."""
from pathlib import Path
import pymupdf as pdf

TARGET = Path(__file__).resolve().parents[1]/"example"/"fold-notes.pdf"
U = 72/25.4
INK = (.10,.17,.19)
RUST = (.73,.25,.15)
NOTES = [
    ("The folded edge", "A pocket fieldbook for making a saddle dummy.", "Choose the stock, fold a stack, and read how the fore-edge travels."),
    ("The stock", "A sheet has thickness before it has a page number.", "Keep the ream, grain direction and conditioning consistent with the final run."),
    ("One leaf", "A leaf has a front and a back.", "Mark the face of an unfolded blank. Fold it once and count four reading pages."),
    ("The outside", "The cover fixes the reference edge.", "Keep the outside sheet still. All later displacements refer back to it."),
    ("The layers", "One nested sheet adds one step of depth.", "Number the sheets before gathering them. Count from the cover inward."),
    ("The grain", "Paper direction changes how the fold behaves.", "Fold a spare strip in both directions and label the preferred orientation."),
    ("The crease", "A crease has width in the real book.", "Use the folding method and pressure that the edition will receive."),
    ("The spine", "The middle of the sheet becomes the hinge.", "Hold the folded dummy square. Keep its fore-edge untrimmed for measurement."),
    ("The step", "The inner edge reaches farther out.", "Measure the protrusion between outer and inner leaves on one side only."),
    ("The unit", "A one-edge reading belongs to one page.", "Double a single-page distance only when a device asks for the whole spread."),
    ("The gutter", "Moving artwork spends inner margin.", "Locate the tightest line or figure before choosing a safe inward displacement."),
    ("The ruler", "A printed scale tests the device as well as the file.", "Measure the fifty-millimetre line with a rule. Disable any fit-to-paper scaling."),
    ("The turn", "A back face remains upright after the turn.", "Run a short-edge duplex trial on landscape stock. Check the top edges by hand."),
    ("The gather", "Each saddle starts its own sequence.", "Nest sheets inside their own group first. Stack completed groups in reading order."),
    ("The trim", "A straight cut reveals the final margin.", "Trim a proof after folding. Compare outer, middle and inner leaves against the target."),
    ("The record", "The next edition starts with this dummy.", "Record stock, sheet count, measured edge, duplex setting and final margin together.")
]


def note(page,xy,text,size=10,font="helv",color=INK):
    page.insert_text(xy,text,fontname=font,fontsize=size,color=color)


with pdf.open() as doc:
    for i,(title,deck,body) in enumerate(NOTES,1):
        page=doc.new_page(width=128*U,height=172*U)
        note(page,(35,38),"BINDERY FIELD NOTES     /     SADDLE SERIES",8,color=RUST)
        page.draw_line((35,49),(327,49),color=INK,width=.6)
        note(page,(35,108),title,32,font="tiro")
        page.insert_textbox((35,137,316,198),deck,fontname="tiit",fontsize=15,color=INK)
        page.insert_textbox((35,214,316,283),body,fontname="helv",fontsize=11,lineheight=1.4,color=INK)
        for ring in range(1,i+1):
            x,y = 36+ring*2, 401-ring*3
            page.draw_polyline([(x,y),(147,y-44),(284-ring*2,y)],color=RUST if ring==i else (.38,.42,.41),width=1 if ring==i else .5)
        note(page,(35,440),f"Leaf_{i:02}",9,font="cour")
        note(page,(245,440),f"PLATE    {i:02} / 16",8)
    doc.set_metadata({"title":"The folded edge / Bindery field notes","author":"Fold Allowance"})
    doc.save(TARGET,garbage=4,deflate=True)
