# One space between Morse characters, no trailing space.
machine keyer
start fresh
state fresh
state written
final fresh ""
final written ""
arc fresh "a" -> written ".-"
arc fresh "i" -> written ".."
arc fresh "k" -> written "-.-"
arc fresh "n" -> written "-."
arc fresh "'" -> written ".----."
arc written "a" -> written " .-"
arc written "i" -> written " .."
arc written "k" -> written " -.-"
arc written "n" -> written " -."
arc written "'" -> written " .----."
