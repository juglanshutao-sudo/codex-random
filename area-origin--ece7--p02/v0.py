"""Minimal reproduction of the two stages of square-area loss."""
from area import measure

if __name__ == "__main__":
    print("offset_m method represented_m2 returned_m2 input_delta_m2 arithmetic_delta_m2")
    for offset in (2**30, 2**53):
        for row in measure([(0, 0), (1, 0), (1, 1), (0, 1)], offset):
            print(offset, *(row[k] for k in (
                "method", "represented_m2", "returned_m2", "input_delta_m2",
                "arithmetic_delta_m2")))
