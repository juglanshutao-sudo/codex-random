%{
#include <stdio.h>
#include <stdlib.h>
static int yylex(void);
static void yyerror(const char *msg) { (void)msg; }
%}
%define api.token.prefix {TOK_}
%define lr.default-reduction accepting
%token a b c d e
%start S
%%
S: a A d ;
S: b A e ;
S: a B e ;
S: b B d ;
A: c ;
B: c ;
%%
static char *cursor;
static int yylex(void) {
    char *end;
    long token = strtol(cursor, &end, 10);
    if (end == cursor) return 0;
    cursor = end;
    return (int)token;
}
int main(void) {
    char line[4096];
    while (fgets(line, sizeof line, stdin)) {
        cursor = line;
        puts(yyparse() == 0 ? "1" : "0");
    }
    return 0;
}
