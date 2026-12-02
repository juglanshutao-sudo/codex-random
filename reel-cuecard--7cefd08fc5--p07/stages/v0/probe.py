"""V0: independently exercise two resource origins and exact reel accumulation."""
from fractions import Fraction

def locate(prior_units, prior_rate, marker, marker_in, marker_rate, picture_in, picture_rate):
    relative = Fraction(marker - marker_in, marker_rate)
    return Fraction(prior_units, prior_rate) + relative, picture_in + relative * picture_rate

if __name__ == "__main__":
    # Compatibility experiment: marker unit 54 with its own origin 6.
    elapsed, frame = locate(240, 24, 54, 6, 24, 120, 24)
    day, seconds = divmod(23 * 3600 + 59 * 60 + 53 + elapsed, 86400)
    assert (elapsed, frame, day, seconds) == (12, 168, 1, 5)
    print(f"elapsed={elapsed}s source={frame} day=+{day} second-of-day={seconds}")
