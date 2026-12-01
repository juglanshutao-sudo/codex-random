# A small kana alphabet used in the tape exercise.
machine kana
start ready
state ready
state nasal
final ready ""
final nasal "n"
arc ready "あ" -> ready "a"
arc ready "い" -> ready "i"
arc ready "か" -> ready "ka"
arc ready "ん" -> nasal ""
arc ready "・" -> ready ""
arc nasal "あ" -> ready "n'a"
arc nasal "い" -> ready "n'i"
arc nasal "か" -> ready "nka"
arc nasal "ん" -> nasal "n"
arc nasal "・" -> nasal ""
