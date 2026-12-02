"""V0 spike. These three records are manually encoded, independent of the final writer."""
import json


def probe():
    lines = ["S10500000102F7", "S306FFFFFFFFAA53", "S104000102F8"]
    memory = {}
    agreements = []
    for line in lines:
        width = {"1": 2, "3": 4}[line[1]]
        data = bytes.fromhex(line[2:])
        assert len(data) == data[0] + 1 and sum(data) % 256 == 255
        start = int.from_bytes(data[1:width + 1], "big")
        for index, byte in enumerate(data[width + 1:-1], start):
            if index in memory:
                assert byte == memory[index]
                agreements.append(index)
            memory[index] = byte
    assert memory == {0: 1, 1: 2, 0xffffffff: 0xaa}
    return {"mapped_bytes": len(memory), "address_span": max(memory) + 1,
            "identical_overlap_addresses": agreements, "map": memory}


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
