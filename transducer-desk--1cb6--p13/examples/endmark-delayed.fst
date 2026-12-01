# Same log function, but buffer the most recent "a" until the next event.
machine buffered_log
state idle
state pending
start idle
final idle "."
final pending "a."
arc idle "A" -> pending ""
arc pending "A" -> pending "a"
