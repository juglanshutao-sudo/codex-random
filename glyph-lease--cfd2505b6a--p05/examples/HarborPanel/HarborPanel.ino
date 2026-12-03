// Arduino Uno, single-controller HD44780 20x4, 4-bit parallel interface.
// RS=12, E=11, D4..D7=5,4,3,2. Ground R/W. Adjust pins for your wiring.
#include "Harbor.h"
LiquidCrystal lcd(12, 11, 5, 4, 3, 2);

void setup() {
  glyph_harbor::play(lcd);
}

void loop() {}
