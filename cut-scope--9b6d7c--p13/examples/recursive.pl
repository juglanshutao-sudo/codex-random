edge(a,b).
edge(b,c).
edge(c,d).
edge(b,e).
path(X,Y) :- edge(X,Y).
path(X,Y) :- edge(X,Z), path(Z,Y).
