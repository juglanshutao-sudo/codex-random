"""Small-component exact nullspace of unnormalised member direction rows."""
from decimal import Decimal
from fractions import Fraction

# Bound integer growth as well as matrix size. Normal analyses use only NumPy.
MAX_COLUMNS = 32
MAX_ROWS = 80
MAX_BITS = 4096


class ExactBudget(Exception):
    pass


def bounded(q):
    if max(q.numerator.bit_length(),q.denominator.bit_length()) > MAX_BITS:
        raise ExactBudget()
    return q


def coordinate(value):
    if isinstance(value, Decimal):
        if value.is_zero():
            return Fraction(0)
        t = value.as_tuple()
        if max(len(t.digits), abs(t.exponent)) > 1200:
            raise ExactBudget()
    return bounded(Fraction(value))


def nullspace(nodes, member_names, members, free_labels):
    columns = len(free_labels)
    if columns > MAX_COLUMNS or len(member_names) > MAX_ROWS:
        raise ExactBudget()
    index = {label:i for i,label in enumerate(free_labels)}
    matrix = []
    for name in member_names:
        a,b = members[name]["nodes"]
        row = [Fraction(0)]*columns
        for j,axis in enumerate("xy"):
            delta = bounded(coordinate(nodes[b][j])-coordinate(nodes[a][j]))
            for node,sign in ((a,-1),(b,1)):
                label = f"{node}.{axis}"
                if label in index:
                    row[index[label]] = sign*delta
        matrix.append(row)

    pivots = []
    for col in range(columns):
        r = len(pivots)
        k = next((i for i in range(r,len(matrix)) if matrix[i][col]),None)
        if k is None:
            continue
        matrix[k],matrix[r] = matrix[r],matrix[k]
        divisor = matrix[r][col]
        matrix[r] = [bounded(x/divisor) for x in matrix[r]]
        for i,row in enumerate(matrix):
            if i != r and row[col]:
                factor = row[col]
                matrix[i] = [bounded(x-factor*y) for x,y in zip(row,matrix[r])]
        pivots.append(col)

    modes = []
    for col in range(columns):
        if col in pivots:
            continue
        vector = [Fraction(0)]*columns
        vector[col] = Fraction(1)
        for r,pivot in enumerate(pivots):
            vector[pivot] = -matrix[r][col]
        scale = max(abs(x) for x in vector)
        modes.append([v/scale for v in vector])
    return len(pivots), modes
