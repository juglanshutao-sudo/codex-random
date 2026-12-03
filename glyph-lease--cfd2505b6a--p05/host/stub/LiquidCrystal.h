// Offline call-level fixture for the LiquidCrystal methods used by the export.
#pragma once
#include <Arduino.h>
#include <cstdio>

class LiquidCrystal {
  uint8_t columns_ = 0;
  void command(unsigned n) { std::printf("C %u\n", n); }
public:
  LiquidCrystal(uint8_t, uint8_t, uint8_t, uint8_t, uint8_t, uint8_t) {}
  void begin(uint8_t columns, uint8_t rows) {
    columns_ = columns;
    command(rows == 1 ? 0x20 : 0x28);
    command(0x0c);
    command(1);
    command(6);
  }
  size_t write(uint8_t value) {
    std::printf("D %u\n", unsigned(value));
    return 1;
  }
  void createChar(uint8_t slot, uint8_t rows[]) {
    command(0x40 | (slot << 3));
    for (int y = 0; y < 8; ++y) write(rows[y]);
  }
  void setCursor(uint8_t col, uint8_t row) {
    const int offset[] = {0, 64, columns_, 64 + columns_};
    command(0x80 | (offset[row] + col));
  }
};
