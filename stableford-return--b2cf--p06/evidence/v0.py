"""One token per stroke, in published SI order; no product imports."""
def distribute(handicap):
    result = [0] * 18
    for i in range(abs(handicap)):
        if handicap < 0:
            result[17 - i % 18] -= 1
        else:
            result[i % 18] += 1
    return result


if __name__ == '__main__':
    assert distribute(27) == [2]*9 + [1]*9
    assert distribute(-2) == [0]*16 + [-1]*2
    assert all(sum(distribute(h)) == h for h in range(-72,73))
    sample = [(5,11,6), (3,13,None), (4,5,5), (4,7,4)]
    points = [0 if gross is None else max(0, 2+par+distribute(9)[si-1]-gross)
              for par, si, gross in sample]
    assert points == [1,0,2,3]
    print("SI 1..18: H27", distribute(27), "\nSI 1..18: plus 2", distribute(-2))
    print("Published holes 1,2,3,5:", points, "\nConservation: 145 handicaps passed")
