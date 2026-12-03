"""A single-phase, fixed-arity template language with inspectable scope sets."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path


class LanguageError(ValueError):
    pass


@dataclass(frozen=True)
class Syntax:
    atom: str | None
    items: tuple
    pos: str
    scopes: frozenset = frozenset()
    trail: tuple = ()


TOKEN = re.compile(r";[^\n]*|\(|\)|[^\s();]+")
INT = re.compile(r"-?[0-9]+")
RESERVED = {"+", "let", "macro"}


def parse(source):
    if len(source) > 65536:
        raise LanguageError("输入超过 65536 字符")
    roots = []
    stack = []
    for line, text in enumerate(source.splitlines(), 1):
        for token in TOKEN.finditer(text):
            word = token.group()
            pos = f"{line}:{token.start()+1}"
            if word.startswith(";"):
                break
            if word == "(":
                if len(stack) >= 80:
                    raise LanguageError(f"{pos} 输入嵌套超过 80 层")
                stack.append((pos, []))
                continue
            if word == ")":
                if not stack:
                    raise LanguageError(f"{pos} 多余的右括号")
                start, items = stack.pop()
                obj = Syntax(None, tuple(items), start)
            else:
                if INT.fullmatch(word) and len(word.lstrip("-")) > 512:
                    raise LanguageError(f"{pos} 整数字面量超过 512 位")
                obj = Syntax(word, (), pos)
            (stack[-1][1] if stack else roots).append(obj)
    if stack:
        raise LanguageError(f"{stack[-1][0]} 缺少右括号")
    if len(roots) != 1:
        raise LanguageError("输入须包含一个表达式")
    return roots[0]


def identifier(node):
    if node.atom is None or node.atom in RESERVED or INT.fullmatch(node.atom):
        raise LanguageError(f"{node.pos} 需要可绑定的标识符")
    return node.atom


def detail(node):
    return dict(name=node.atom, at=node.pos, scopes=sorted(node.scopes), trail=list(node.trail))


@dataclass
class Binding:
    serial: int
    node: Syntax
    kind: str
    params: tuple = ()
    template: Syntax | None = None


class Expander:
    def __init__(self, mode, limit, position=None):
        self.mode = mode
        self.limit = limit
        self.scope = 0
        self.position = position
        self.matches = []
        self.work = 0
        self.bindings = []
        self.references = []
        self.calls = []

    def fresh(self):
        self.scope += 1
        return self.scope

    def tick(self):
        self.work += 1
        if self.work > 120000:
            raise LanguageError("超过 120000 个语法节点处理步骤")

    def decorate(self, node, scope=None, step=None):
        self.tick()
        return replace(node,
                       scopes=node.scopes if scope is None else node.scopes | {scope},
                       trail=node.trail if step is None else (*node.trail, step),
                       items=tuple(self.decorate(n, scope, step) for n in node.items))

    def parameter_key(self, node):
        return (node.atom, node.scopes) if self.mode == "hygienic" else node.atom

    def instantiate(self, node, args, intro, call):
        self.tick()
        key = self.parameter_key(node)
        if key in args:
            return self.decorate(args[key], step=f"{call}:argument/{node.atom}")
        step = f"{call}:template"
        if len(node.items) == 4 and node.items[0].atom == "macro" and node.items[1].items:
            # A nested macro declares its own formal identifiers. Their scope
            # is its template only. The name and use body can still be supplied
            # by the enclosing macro's arguments.
            head, sig, template, body = node.items
            name, *formals = sig.items
            hidden = {self.parameter_key(f) for f in formals}
            visible = {k: v for k, v in args.items() if k not in hidden}
            sig_items = (self.instantiate(name, args, intro, call),
                         *(self.decorate(f, intro, step) for f in formals))
            signature = replace(sig, items=sig_items, scopes=sig.scopes | {intro},
                                trail=(*sig.trail, step))
            items = (self.decorate(head, intro, step), signature,
                     self.instantiate(template, visible, intro, call),
                     self.instantiate(body, args, intro, call))
        else:
            items = tuple(self.instantiate(n, args, intro, call) for n in node.items)
        return replace(node, scopes=node.scopes | {intro}, trail=(*node.trail, step), items=items)

    def bind(self, node, kind, **extra):
        identifier(node)
        b = Binding(len(self.bindings) + 1, node, kind, **extra)
        self.bindings.append(b)
        return b

    def lookup(self, node, env, kind, stack):
        named = [b for b in env if b.node.atom == node.atom]
        if self.mode == "naive":
            winners = named[-1:]
        else:
            eligible = [b for b in named if b.node.scopes <= node.scopes]
            winners = [b for b in eligible if all(c.node.scopes <= b.node.scopes for c in eligible)]
            if eligible and len(winners) != 1:
                raise LanguageError(f"{node.pos} 歧义标识符 {node.atom}")
        if not winners:
            raise LanguageError(f"{node.pos} 未绑定 {node.atom}")
        b = winners[0]
        if b.kind != kind:
            raise LanguageError(f"{node.pos} {node.atom} 需要 {kind}，实际 {b.kind}")
        ref = dict(**detail(node), binding=b.serial, stack=list(stack))
        self.references.append(ref)
        if node.pos == self.position:
            candidates = []
            for other in named:
                missing = sorted(other.node.scopes - node.scopes)
                if other is b:
                    reason = "selected"
                elif self.mode == "naive":
                    reason = "shadowed-by-name"
                elif missing:
                    reason = "missing-scopes"
                else:
                    reason = "less-specific"
                candidates.append(dict(binding=other.serial, at=other.node.pos,
                                       reason=reason, missing=missing))
            self.matches.append(dict(reference=ref, definition=detail(b.node),
                                     calls=[self.calls[i - 1] for i in stack],
                                     candidates=candidates))
        return b

    def expand(self, expr, env=(), stack=()):
        self.tick()
        if expr.atom is not None:
            if INT.fullmatch(expr.atom):
                return ["int", int(expr.atom)]
            b = self.lookup(expr, env, "value", stack)
            return ["ref", b.serial]
        if not expr.items or expr.items[0].atom is None:
            raise LanguageError(f"{expr.pos} 需要操作符")
        head, *args = expr.items
        if head.atom == "+":
            return ["+", *(self.expand(a, env, stack) for a in args)]
        if head.atom == "let":
            if len(args) != 3:
                raise LanguageError(f"{head.pos} 用法 (let 名 初值 主体)")
            name, rhs, body = args
            value = self.expand(rhs, env, stack)
            scope = self.fresh()
            b = self.bind(self.decorate(name, scope), "value")
            return ["let", b.serial, value, self.expand(self.decorate(body, scope), (*env, b), stack)]
        if head.atom == "macro":
            if len(args) != 3 or not args[0].items:
                raise LanguageError(f"{head.pos} 用法 (macro (名 形参...) 模板 主体)")
            sig, template, body = args
            name, *formals = sig.items
            params = tuple(identifier(f) for f in formals)
            if len(set(params)) != len(params):
                raise LanguageError(f"{sig.pos} 形参重名")
            scope = self.fresh()
            b = self.bind(self.decorate(name, scope), "macro", params=tuple((f.atom, f.scopes | {scope}) for f in formals)
                          if self.mode == "hygienic" else params,
                          template=self.decorate(template, scope))
            return self.expand(self.decorate(body, scope), (*env, b), stack)
        b = self.lookup(head, env, "macro", stack)
        if len(args) != len(b.params):
            raise LanguageError(f"{head.pos} {head.atom} 需要 {len(b.params)} 个实参，收到 {len(args)}")
        if len(self.calls) >= self.limit:
            raise LanguageError(f"{head.pos} 展开预算 {self.limit} 已用尽，当前宏 {head.atom}")
        call = len(self.calls) + 1
        intro = self.fresh()
        self.calls.append(dict(id=call, name=head.atom, binding=b.serial,
                               definition=b.node.pos, use=head.pos, intro=intro, stack=[*stack, call]))
        code = self.instantiate(b.template, dict(zip(b.params, args)), intro, call)
        return self.expand(code, env, (*stack, call))


def evaluate(core, env):
    op, *args = core
    if op == "int":
        return args[0]
    if op == "ref":
        return env[args[0]]
    if op == "+":
        return sum(evaluate(a, env) for a in args)
    binding, rhs, body = args
    return evaluate(body, {**env, binding: evaluate(rhs, env)})


def run(source, mode="hygienic", limit=80, position=None):
    if mode not in ("hygienic", "naive") or not 1 <= limit <= 160:
        raise LanguageError("模式或展开预算无效（1 至 160）")
    if position is not None and not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", position):
        raise LanguageError("查询位置格式应为 行:列，起始位置为 1:1")
    exp = Expander(mode, limit, position)
    try:
        core = exp.expand(parse(source))
        result = evaluate(core, {})
    except RecursionError:
        raise LanguageError("表达式的组合嵌套超过解释器深度") from None
    if position is not None:
        return dict(mode=mode, result=result, position=position, matches=exp.matches)
    return dict(mode=mode, result=result, core=core, bindings=[
        dict(id=b.serial, kind=b.kind, **detail(b.node)) for b in exp.bindings],
        references=exp.references, calls=exp.calls)


def explain(report):
    lines = [f"{report['mode']}  结果 {report['result']}  引用位置 {report['position']}"]
    if not report["matches"]:
        return lines[0] + "  此位置没有已展开的引用（请输入标识符首字符的行列号）"
    labels = {"selected": "命中", "less-specific": "更外层的作用域",
              "shadowed-by-name": "同名，词法位置更远", "missing-scopes": "引用缺少作用域"}
    for i, match in enumerate(report["matches"], 1):
        ref, definition = match["reference"], match["definition"]
        lines.append(f"  第 {i} 次  {ref['name']} → #{ref['binding']} @{definition['at']}"
                     f"  引用作用域 {ref['scopes']}，定义作用域 {definition['scopes']}")
        lines.append("    引用来源 " + (" → ".join(ref["trail"]) or "源程序"))
        lines.append("    定义来源 " + (" → ".join(definition["trail"]) or "源程序"))
        for c in match["calls"]:
            lines.append(f"    调用 {c['id']} {c['name']} 定义@{c['definition']} 使用@{c['use']}")
        for c in match["candidates"]:
            reason = labels[c["reason"]]
            if c["reason"] == "missing-scopes":
                reason += " " + str(c["missing"])
            lines.append(f"    候选 #{c['binding']} @{c['at']}  {reason}")
    return "\n".join(lines)


def display(report):
    if "error" in report:
        return f"{report['mode']}  错误  {report['error']}"
    if "position" in report:
        return explain(report)
    lines = [f"{report['mode']}  结果 {report['result']}",
             "核心树 " + json.dumps(report["core"], ensure_ascii=False)]
    for b in report["bindings"]:
        lines.append(f"  定义 #{b['id']} {b['name']} @{b['at']} {b['kind']} scopes={b['scopes']}")
    for r in report["references"]:
        lines.append(f"  引用 {r['name']} @{r['at']} → #{r['binding']} scopes={r['scopes']} "
                     f"路径={r['trail']} 栈={r['stack']}")
    for c in report["calls"]:
        lines.append(f"  调用 {c['id']} {c['name']} 定义@{c['definition']} 使用@{c['use']} "
                     f"引入作用域={c['intro']} 栈={c['stack']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="查看卫生宏展开、同名绑定和执行结果")
    parser.add_argument("file", help="UTF-8 源文件，或 - 从 stdin 读取")
    parser.add_argument("--mode", choices=["both", "hygienic", "naive"], default="both")
    parser.add_argument("--json", action="store_true", help="输出结构化轨迹")
    parser.add_argument("--limit", type=int, default=80, help="每种模式的宏展开次数，1–160")
    parser.add_argument("--explain", metavar="行:列", help="查询标识符源位置在各次展开中的绑定和候选")
    options = parser.parse_args()
    try:
        if options.file == "-":
            src = sys.stdin.read(65537)
        else:
            with Path(options.file).open(encoding="utf-8") as file:
                src = file.read(65537)
    except (OSError, UnicodeError) as err:
        parser.exit(2, f"输入错误 {err}\n")
    modes = ["hygienic", "naive"] if options.mode == "both" else [options.mode]
    reports = []
    for mode in modes:
        try:
            reports.append(run(src, mode, options.limit, options.explain))
        except LanguageError as err:
            reports.append(dict(mode=mode, error=str(err)))
    print(json.dumps(reports, ensure_ascii=False, indent=2) if options.json
          else "\n\n".join(map(display, reports)))
    return 1 if any("error" in r for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
