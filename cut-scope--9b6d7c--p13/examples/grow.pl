chain(seed).
chain(node(X)) :- chain(X).
tree(seed).
tree(pair(X,X)) :- tree(X).
