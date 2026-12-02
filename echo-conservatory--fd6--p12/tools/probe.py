"""V0: bounded 1-D test before room authoring. Seek left, flee right."""
from itertools import product

# A strike at tile 2 reaches 4 tiles; its echo reaches only 3.
def walk(tape, start=(6, 3)):
    seek, flee = start
    ring, charges = False, 2
    for action in tape:
        if action == 'P':
            if charges == 0:
                return None
            charges -= 1
            reach, ring = 4, True
        else:
            reach, ring = (3 if ring else -1), False
        seek_next = seek - (2 < seek and seek - 2 <= reach)
        flee_next = flee + (flee < 7 and 0 < flee - 2 <= reach)
        if seek_next != flee_next and (seek_next, flee_next) != (flee, seek):
            seek, flee = seek_next, flee_next
    return seek, flee

if __name__ == '__main__':
    for tape in map(''.join, product('PW', repeat=3)):
        print(tape, "crossed", walk(tape), "ordered", walk(tape, (4, 5)))
    assert walk('PWW') == (5, 4)  # two creatures would cross on the echo
    assert walk('WWW') == (6, 3)
    assert walk("PWW", (4, 5)) == (2, 6)
