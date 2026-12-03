#include <Arduino.h>
#include <cstdio>
#include <cstdlib>

void setup();
static uint8_t pins[20];
static bool capturing;
void pinMode(uint8_t, uint8_t) {}
void delayMicroseconds(unsigned int) {}
void delay(unsigned long ms) { std::printf("T %lu\n", ms); }
void digitalWrite(uint8_t pin, uint8_t value) {
  if (pin >= sizeof pins) std::abort();
  if (capturing && pin == 11 && pins[11] && !value) {
    unsigned nibble = pins[5] | pins[4] << 1 | pins[3] << 2 | pins[2] << 3;
    std::printf("N %u %u\n", unsigned(pins[12]), nibble);
  }
  pins[pin] = value;
}
int main() {
  capturing = true;
  for (int run = 0; run < 2; ++run) {
    std::puts("START");
    setup();
  }
}
