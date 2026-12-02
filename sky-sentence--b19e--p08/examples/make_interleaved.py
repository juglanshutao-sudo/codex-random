"""Create a small, authored receiver trace with known satellite truth."""
from functools import reduce
from operator import xor

rows = [
    ("19.000", "GPGSV,3,1,03,01,10,100,00,1"),
    ("19.010", "GPGSV,1,1,01,01,10,100,44,5"),
    ("19.020", "GLGSV,1,1,01,70,12,200,,1"),
    ("19.030", "GPGSV,3,3,03,03,30,300,41,1"),
    ("19.040", "GPGSV,3,3,03,03,30,300,41,1"),
    ("19.050", "GPGSV,3,2,03,02,20,200,34,1"),
]
if __name__ == "__main__":
    for stamp, body in rows:
        print(f"{stamp}\t${body}*{reduce(xor,body.encode()):02X}")
