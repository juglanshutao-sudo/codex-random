"""Reader and lexical checks for the Thunk Ledger expression language."""
from dataclasses import dataclass
import re

MAX_SOURCE = 128 * 1024
MAX_DEPTH = 96
MAX_BITS = 4096
OPS = {"+", "-", "*", "//"}
SPECIAL = OPS | {"if0", "fn", "letrec", "probe"}
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*\Z")
TOKEN = re.compile(r"\s+|;[^\n]*|[()]|[^\s();]+")
Site = tuple[int, int]


class SourceError(ValueError):
    def __init__(self, message, site=(1, 1)):
        super().__init__(message)
        self.site = site


@dataclass(frozen=True)
class Form:
    content: str | tuple
    site: Site


@dataclass(frozen=True)
class Expr:
    tag: str
    site: Site
    args: tuple


def read_form(source):
    if len(source.encode("utf-8")) > MAX_SOURCE:
        raise SourceError("source exceeds 128 KiB")
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    roots, stack = [], []
    line = column = 1
    for token in TOKEN.finditer(source):
        word = token.group()
        site = (line, column)
        newlines = word.count("\n")
        if newlines:
            line += newlines
            column = len(word) - word.rfind("\n")
        else:
            column += len(word)
        if word.isspace() or word.startswith(";"):
            continue
        if word == "(":
            if len(stack) >= MAX_DEPTH:
                raise SourceError(f"nesting exceeds {MAX_DEPTH}", site)
            stack.append((site, []))
            continue
        if word == ")":
            if not stack:
                raise SourceError("unexpected ')'", site)
            start, children = stack.pop()
            form = Form(tuple(children), start)
        else:
            form = Form(word, site)
        (stack[-1][1] if stack else roots).append(form)
        if len(roots) > 1:
            raise SourceError("expected one expression", site)
    if stack:
        raise SourceError("unclosed '('", stack[-1][0])
    if not roots:
        raise SourceError("expected an expression")
    return roots[0]


def name(form):
    word = form.content
    if not isinstance(word, str) or not IDENT.fullmatch(word) or word in SPECIAL:
        raise SourceError("expected an identifier", form.site)
    return word


def lower(form, scope):
    content = form.content
    if isinstance(content, str):
        if re.fullmatch(r"-?[0-9]+", content):
            digits = content.lstrip("-").lstrip("0") or "0"
            if len(digits) > 1234:
                raise SourceError("integer exceeds 4096 bits", form.site)
            number = int(digits) * (-1 if content.startswith("-") else 1)
            if number.bit_length() > MAX_BITS:
                raise SourceError("integer exceeds 4096 bits", form.site)
            return Expr("int", form.site, (number,))
        binding = name(form)
        if binding not in scope:
            raise SourceError(f"unbound identifier '{binding}'", form.site)
        return Expr("var", form.site, (binding,))
    if not content:
        raise SourceError("empty expression", form.site)
    head = content[0].content
    tag = head if isinstance(head, str) and head in SPECIAL else "apply"
    args = content if tag == "apply" else content[1:]
    arity = 3 if tag == "if0" else 2
    if len(args) != arity:
        label = "application" if tag == "apply" else tag
        message = "application requires an operator and one argument" if tag == "apply" else f"{label} requires {arity} operands"
        raise SourceError(message, form.site)
    if tag == "fn":
        param = name(args[0])
        fields = (param, args[0].site, lower(args[1], scope | {param}))
    elif tag == "letrec":
        bindings = args[0].content
        if not isinstance(bindings, tuple) or not bindings:
            raise SourceError("expected a nonempty list of bindings", args[0].site)
        entries, group = [], set()
        for pair in bindings:
            if not isinstance(pair.content, tuple) or len(pair.content) != 2:
                raise SourceError("expected (name expression)", pair.site)
            ident, rhs = pair.content
            key = name(ident)
            if key in group:
                raise SourceError(f"duplicate binding '{key}'", ident.site)
            group.add(key)
            entries.append((key, ident.site, rhs))
        extended = scope | group
        fields = (tuple((key, site, lower(rhs, extended)) for key, site, rhs in entries),
                  lower(args[1], extended))
    elif tag == "probe":
        fields = (name(args[0]), lower(args[1], scope))
    else:
        fields = tuple(lower(arg, scope) for arg in args)
    return Expr(tag, form.site, fields)


def parse(source):
    return lower(read_form(source), set())
