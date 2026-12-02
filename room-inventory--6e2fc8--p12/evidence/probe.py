"""One tagged slot beside its untagged homograph. Class order is author-owned."""
ring = ["线路图", "病历单", "船票"]
for start in range(len(ring)):
    for stride in range(-8, 9):
        target = (start + stride) % len(ring)
        source = (target - stride) % len(ring)
        assert ("线路图", ring[source]) == ("线路图", ring[start])
print("51/51 signed rotations recover the marked word. Literal 线路图 stays fixed.")
