"""Collect original CRC-32 timing observations; redirect stdout to save a run."""
import csv
import random
import sys
import time
import zlib


def main():
    buffer = memoryview(bytes(2**20))
    sizes = sorted({int(2**(12+j/4)) for j in range(33)})
    rng = random.Random(20261202)
    tasks = sizes*5
    rng.shuffle(tasks)
    for _ in range(32):
        zlib.crc32(buffer)
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(("x","y","bytes","trial","calls"))
    counts = {}
    for size in tasks:
        piece = buffer[:size]
        repeats = max(16, (2**23)//size)
        start = time.perf_counter_ns()
        for _ in range(repeats):
            zlib.crc32(piece)
        elapsed = time.perf_counter_ns()-start
        counts[size] = counts.get(size,0)+1
        writer.writerow((size/1024,elapsed/repeats/1000,size,counts[size],repeats))


if __name__ == "__main__":
    main()
