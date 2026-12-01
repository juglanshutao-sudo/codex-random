# Emit a fixed log terminator at EOF.
machine eof_log
state open
start open
final open "."
arc open "A" -> open "a"
