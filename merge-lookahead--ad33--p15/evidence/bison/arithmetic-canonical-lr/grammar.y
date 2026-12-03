%{
#include <stdio.h>
#include <stdlib.h>
static int yylex(void);
static void yyerror(const char *msg) { (void)msg; }
%}
%define api.token.prefix {TOK_}
%define lr.default-reduction accepting
%token n plus minus times div lp rp
%start E
%%
E: E plus T ;
E: E minus T ;
E: T ;
T: T times F ;
T: T div F ;
T: F ;
F: lp E rp ;
F: n ;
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
