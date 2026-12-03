"""Reader and surface grammar for Scope Spindle. Locations are 1-based."""
from dataclasses import dataclass
import re


class Problem(Exception):
    def __init__(self, code, at, message):
        super().__init__(message)
        self.detail = {"code": code, "at": at, "message": message}


@dataclass(frozen=True)
class Form:
    value: str | tuple
    at: str

    @property
    def atom(self):
        return self.value if isinstance(self.value, str) else None

    @property
    def parts(self):
        if self.atom is not None:
            raise Problem("syntax", self.at, "expected a parenthesized list")
        return self.value


INT = re.compile(r"[+-]?[0-9]+\Z")
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_?-]*\Z")
OPS = {"+", "-", "*"}
KEYWORDS = {"let", "macro"} | OPS
MAX_CHARS = 65536


def read(source):
    if len(source) > MAX_CHARS:
        raise Problem("source-limit", "1:1", f"source exceeds {MAX_CHARS} characters")
    stack = [([], "1:1")]
    for line, contents in enumerate(source.splitlines(), 1):
        for match in re.finditer(r";[^\n]*|[()]|[^()\s;]+", contents):
            token = match[0]
            at = f"{line}:{match.start()+1}"
            if token.startswith(";"):
                break
            items, _ = stack[-1]
            if token == "(":
                if len(stack) > 80:
                    raise Problem("depth", at, "source nesting exceeds 80")
                stack.append(([], at))
            elif token == ")":
                if len(stack) == 1:
                    raise Problem("syntax", at, "unexpected closing parenthesis")
                closed, start = stack.pop()
                stack[-1][0].append(Form(tuple(closed), start))
            else:
                items.append(Form(token, at))
    if len(stack) > 1:
        raise Problem("syntax", stack[-1][1], "unclosed list")
    roots = stack[0][0]
    if len(roots) != 1:
        raise Problem("syntax", roots[1].at if len(roots) > 1 else "1:1",
                      "expected exactly one expression")
    validate(roots[0])
    return roots[0]


def name(form, forbidden=()):
    word = form.atom or ""
    if not NAME.fullmatch(word) or word in KEYWORDS:
        raise Problem("identifier", form.at, "expected a non-reserved identifier")
    if word in forbidden:
        raise Problem("parameter-position", form.at, "parameters occupy expression positions only")
    return word


def unique(forms, forbidden=()):
    seen = set()
    for form in forms:
        word = name(form, forbidden)
        if word in seen:
            raise Problem("duplicate", form.at, f"duplicate name '{word}'")
        seen.add(word)
    return seen


def validate(form, parameters=frozenset(), template=False):
    if form.atom is not None:
        if INT.fullmatch(form.atom):
            if len(form.atom.lstrip("+-")) > 128:
                raise Problem("integer-limit", form.at, "literal exceeds 128 decimal digits")
        else:
            name(form)
        return
    parts = form.parts
    if not parts:
        raise Problem("syntax", form.at, "empty expression")
    head, *args = parts
    op = head.atom
    if op == "let":
        if len(args) != 2:
            raise Problem("arity", head.at, "let requires bindings and one body")
        pairs = [pair.parts for pair in args[0].parts]
        if any(len(pair) != 2 for pair in pairs):
            raise Problem("syntax", args[0].at, "each binding requires a name and one initializer")
        unique([pair[0] for pair in pairs], parameters)
        for _, value in pairs:
            validate(value, parameters, template)
        validate(args[1], parameters, template)
    elif op == "macro":
        if template:
            raise Problem("syntax", head.at, "templates cannot contain macro definitions")
        if len(args) != 3 or not args[0].parts:
            raise Problem("syntax", head.at, "macro requires a signature, template and body")
        keyword, *params = args[0].parts
        name(keyword)
        formals = unique(params)
        validate(args[1], formals, True)
        validate(args[2], parameters, template)
    else:
        if op in OPS:
            if len(args) != 2:
                raise Problem("arity", head.at, f"'{op}' requires two operands")
        else:
            name(head, parameters)
        for arg in args:
            validate(arg, parameters, template)
