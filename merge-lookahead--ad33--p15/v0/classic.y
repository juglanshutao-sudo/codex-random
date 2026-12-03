%define lr.default-reduction accepting
%token a b c d e
%start S
%%
S: a A d | b A e | a B e | b B d ;
A: c ;
B: c ;
%%
