color(red).
color(blue).
allowed(blue).
first(X) :- color(X), !, allowed(X).
first(other).
pick(X) :- first(X).
pick(gold).
