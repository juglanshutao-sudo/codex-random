"""The faithful Artin action of B_n on a free group. Words use signed 1-based indices."""


class BudgetExceeded(ValueError):
    """Exact evaluation exhausted the caller's resource budget."""


def inverse(word):
    return tuple(-letter for letter in reversed(word))


def reduce_product(*words):
    stack = []
    for word in words:
        for letter in word:
            if stack and stack[-1] == -letter:
                stack.pop()
            else:
                stack.append(letter)
    return tuple(stack)


def action(strands, crossings, *, max_letters=100_000):
    """Compose on the right, left to right. Cap the total size of stored images."""
    if type(strands) is not int or not 2 <= strands <= 256:
        raise ValueError("strand count must be an integer between 2 and 256")
    if type(max_letters) is not int or max_letters < strands:
        raise ValueError("letter budget must cover the starting generators")
    images = [(i,) for i in range(1, strands + 1)]
    total = strands
    for step, crossing in enumerate(crossings, 1):
        if type(crossing) is not int or not 0 < abs(crossing) < strands:
            raise ValueError(f"crossing {step} must be a signed index from 1 to {strands-1}")
        i = abs(crossing) - 1
        a, b = images[i:i+2]
        if crossing > 0:
            pair = reduce_product(a, b, inverse(a)), a
        else:
            pair = b, reduce_product(inverse(b), a, b)
        total += len(pair[0]) + len(pair[1]) - len(a) - len(b)
        if total > max_letters:
            raise BudgetExceeded(f"crossing {step} needs {total} stored letters (limit {max_letters})")
        images[i:i+2] = pair
    return tuple(images)
