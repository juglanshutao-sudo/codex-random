"""Parse regular path expressions. Tuple ASTs are shared by two interpreters."""
import json
import re


class PathError(ValueError):
    pass


class Parser:
    def __init__(self, source):
        if not isinstance(source, str):
            raise PathError("expression must be a string")
        self.source = source
        self.pos = 0
        self.depth = 0

    def fail(self, message):
        raise PathError(f"{message} at character {self.pos + 1}\n{self.source}\n{' ' * self.pos}^")

    def peek(self):
        while self.pos < len(self.source) and self.source[self.pos].isspace():
            self.pos += 1
        return self.source[self.pos:self.pos + 1]

    def take(self, char):
        if self.peek() != char:
            return False
        self.pos += 1
        return True

    def choice(self):
        parts = [self.sequence()]
        while self.take("|"):
            parts.append(self.sequence())
        return ("alt", *parts) if len(parts) > 1 else parts[0]

    def sequence(self):
        parts = [self.term()]
        while self.take("/"):
            parts.append(self.term())
        return ("seq", *parts) if len(parts) > 1 else parts[0]

    def term(self):
        inverse = False
        while self.take("^"):
            inverse = not inverse
        if self.take("("):
            self.depth += 1
            if self.depth > 64:
                self.fail("parenthesis nesting exceeds 64")
            result = self.choice()
            if not self.take(")"):
                self.fail("expected ')'")
            self.depth -= 1
        elif self.peek() == '"':
            try:
                label, used = json.JSONDecoder().raw_decode(self.source[self.pos:])
            except ValueError:
                self.fail("invalid quoted label")
            if not label or any(ord(c) < 32 for c in label):
                self.fail("expected a nonempty, printable label")
            self.pos += used
            result = ("label", label)
        else:
            match = re.match(r"[\w.:-]+", self.source[self.pos:])
            if not match:
                self.fail("expected a label or '('")
            self.pos += len(match[0])
            result = ("label", match[0])
        op = self.peek()
        if op in {"*", "+", "?"}:
            self.pos += 1
            result = (op, result)
        return ("inv", result) if inverse else result


def parse(source):
    parser = Parser(source)
    result = parser.choice()
    if parser.peek():
        parser.fail("unexpected token")
    return result
