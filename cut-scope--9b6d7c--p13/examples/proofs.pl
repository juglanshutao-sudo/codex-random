shade(a).
shade(b).
shade(b).
choose(X,Y) :- shade(X), !, shade(Y).
choose(z,z).
out(X,Y) :- choose(X,Y).
out(c,c).
