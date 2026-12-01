"""V0: test two packet cuts for the same five 29.97-family frames at 48 kHz."""
for cuts in ((2, 2, 1), (1, 1, 3)):
    for reset in (False, True):
        phase = 5
        widths = []
        for packet in cuts:
            if reset:
                phase = 5
            for _ in range(packet):
                width, phase = divmod(phase + 16016, 10)
                widths.append(width)
        print(cuts, "reset" if reset else "carry", widths, sum(widths))
