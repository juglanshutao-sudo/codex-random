"""Physical units are millimetres; the labelled recto comes after a lifted key."""
TRACKS = ("water", "queue", "moon")
LABELS = ("水", "队列", "月光")
CENTRES = (11, 30, 49)
WIDTH, SHORT, HEIGHT = 94, 86, 60


def face(number):
    if number == 0:
        return "leader", 0
    return TRACKS[(number - 1) % 3], (number + 2) // 3


def outline(number):
    """Face 0 is the leader. Face 24 has no successor and no projecting key."""
    points = [(0, 0), (SHORT, 0)]
    if number < 24:
        centre = CENTRES[number % 3]
        points += [(SHORT, centre-6), (WIDTH, centre-6),
                   (WIDTH, centre+6), (SHORT, centre+6)]
    return points + [(SHORT, HEIGHT), (0, HEIGHT)]


def point_string(number):
    return ' '.join(f'{x},{y}' for x, y in outline(number))
