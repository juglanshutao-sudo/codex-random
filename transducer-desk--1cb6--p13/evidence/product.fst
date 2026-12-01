machine kana_then_keyer
start p0
state p0  # ready × fresh
state p1  # ready × written
state p2  # nasal × fresh
state p3  # nasal × written
final p0 ""
arc p0 "あ" -> p1 ".-"
arc p0 "い" -> p1 ".."
arc p0 "か" -> p1 "-.- .-"
arc p0 "ん" -> p2 ""
arc p0 "・" -> p0 ""
final p1 ""
arc p1 "あ" -> p1 " .-"
arc p1 "い" -> p1 " .."
arc p1 "か" -> p1 " -.- .-"
arc p1 "ん" -> p3 ""
arc p1 "・" -> p1 ""
final p2 "-."
arc p2 "あ" -> p1 "-. .----. .-"
arc p2 "い" -> p1 "-. .----. .."
arc p2 "か" -> p1 "-. -.- .-"
arc p2 "ん" -> p3 "-."
arc p2 "・" -> p2 ""
final p3 " -."
arc p3 "あ" -> p1 " -. .----. .-"
arc p3 "い" -> p1 " -. .----. .."
arc p3 "か" -> p1 " -. -.- .-"
arc p3 "ん" -> p3 " -."
arc p3 "・" -> p3 ""
