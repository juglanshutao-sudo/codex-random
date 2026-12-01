"""V0 experiment: an occurs check must follow earlier bindings."""
def occurs(needle, term, env):
    if term in env:
        return occurs(needle, env[term], env)
    if isinstance(term, tuple):
        return any(occurs(needle, child, env) for child in term[1:])
    return term == needle


if __name__ == "__main__":
    chain = {"?x": ("f", "?y"), "?y": ("g", "?z")}
    for needle, expected in [("?z", True), ("?other", False)]:
        actual = occurs(needle, "?x", chain)
        assert actual is expected
        print(f"{needle} occurs in ?x after following two bindings: {actual}")
