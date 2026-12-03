item(box(red)).
item(box(blue)).
item(bag(blue)).
first(box(X)) :- item(box(X)), !.
first(bag(other)).
pick(T) :- first(T).
pick(tag(gold)).
same(V,V).
link(X,node(X)).
route(X,node(X),loop) :- !.
route(_,_,escape).
