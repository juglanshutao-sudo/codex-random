"""Feasibility sample using three normal Python class definitions."""
class Document:
    def render(self):
        return ["Document"]


class Stamp(Document):
    def render(self):
        return ["Stamp"] + super().render()


class Preview(Document):
    def render(self):
        return ["Preview"]


class Before(Stamp, Preview):
    pass


class After(Preview, Stamp):
    pass


def naive_tree_walk(cls):
    return [cls.__name__] + [name for base in cls.__bases__ for name in naive_tree_walk(base)]


for view in Before, After:
    print(view.__name__, "DFS", naive_tree_walk(view))
    print("MRO", [item.__name__ for item in view.__mro__], "call", view().render())

try:
    type("Clash", (Before, After), {})
except TypeError as error:
    print("Clash", str(error))
