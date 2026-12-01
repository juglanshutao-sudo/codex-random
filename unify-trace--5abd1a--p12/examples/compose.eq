# Function composition constrains the result, leaving one free type.
compose(?a, box(?b)) = compose(pair(?x, ?x), box(?x))
?b = wrap(?leaf)
