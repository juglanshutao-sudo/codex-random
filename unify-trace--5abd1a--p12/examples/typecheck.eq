# Applying the result of this composition as a list forces a type error.
compose(arrow(?a, ?b), arrow(?b, ?c)) = compose(arrow(int, ?t), arrow(?u, bool))
?metadata = debug
?u = list(string)
?t = option(string)
