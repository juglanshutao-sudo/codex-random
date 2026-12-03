color(red).
color(blue).
first(X) :- color(X), !.
first(other).
pick(X) :- first(X).
pick(gold).
