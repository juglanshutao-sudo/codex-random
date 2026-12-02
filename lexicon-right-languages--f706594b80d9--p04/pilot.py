"""Hand-worked pilot from the preregistered protocol."""
from automata import Index, encode, minimal, trie
from oracle import audit

words = [b"", b"a", b"a", b"ab", b"ax", b"b", b"bb", b"bx", b"by"]
expected = {
    frozenset(set(words)),
    frozenset([b"", b"b", b"x"]),
    frozenset([b"", b"b", b"x", b"y"]),
    frozenset([b""]),
}
for name, builder in (("trie", trie), ("minimal", minimal)):
    data = encode(builder(words))
    graph = Index(data)
    audit(graph, words, name == "minimal")
    if not graph.contains(b"by") or graph.contains(b"ay"):
        raise ValueError("a sealed sibling was modified")
    if name == "minimal":
        actual = {frozenset(graph.language(i)) for i in range(len(graph.nodes))}
        if actual != expected:
            raise ValueError("manual continuation sets differ")
    print(name, "states", len(graph.nodes), "edges", graph.edge_count, "bytes", len(data))
print("8 distinct words; 'by' accepted, 'ay' rejected; 4 hand-derived residual classes.")
