%{
#include <stdio.h>
#include <stdlib.h>
static int yylex(void);
static void yyerror(const char *msg) { (void)msg; }
%}
%define api.token.prefix {TOK_}
%define lr.default-reduction accepting
%token id colon comma
%start def
%%
def: param_spec return_spec comma ;
param_spec: type ;
param_spec: name_list colon type ;
return_spec: type ;
return_spec: name colon type ;
type: id ;
name: id ;
name_list: name ;
name_list: name comma name_list ;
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
