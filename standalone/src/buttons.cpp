// The two hardware buttons below the display: left = next mode, right = next charge limit
// (both cycle, swapped with cfg.swapButtons).
// Polled from the main loop with a stable-state debounce. The relays are not used.
#include "app.h"

constexpr uint32_t DEBOUNCE_MS = 30;

struct Button {
  int pin;
  const char *name;
  bool stable = false;     // debounced state, true = pressed
  bool raw = false;
  uint32_t changedAt = 0;

  Button(int p, const char *n) : pin(p), name(n) {}

  // true once per press
  bool update() {
    bool now = digitalRead(pin) == LOW;
    uint32_t t = millis();
    if (now != raw) {
      raw = now;
      changedAt = t;
    }
    if (raw != stable && t - changedAt >= DEBOUNCE_MS) {
      stable = raw;
      if (stable) {
        Serial.printf("[%lu] button %s pressed\n", t, name);
        return true;
      }
    }
    return false;
  }
};

static Button left{PIN_KEY_LEFT, "left (GPIO14)"};
static Button right{PIN_KEY_RIGHT, "right (GPIO27)"};

void buttonsBegin() {
  // relays off and decoupled from the buttons
  pinMode(PIN_RELAY_1, OUTPUT);
  pinMode(PIN_RELAY_2, OUTPUT);
  digitalWrite(PIN_RELAY_1, LOW);
  digitalWrite(PIN_RELAY_2, LOW);
  pinMode(PIN_KEY_LEFT, INPUT_PULLUP);
  pinMode(PIN_KEY_RIGHT, INPUT_PULLUP);
}

void buttonsTake(int &modePresses, int &limitPresses) {
  modePresses = limitPresses = 0;
  bool l = left.update(), r = right.update();
  if (cfg.swapButtons) std::swap(l, r);
  if (l) modePresses++;
  if (r) limitPresses++;
}
