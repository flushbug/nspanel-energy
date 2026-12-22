#pragma once
#include <Arduino.h>
struct Preferences { void begin(const char *, bool) {} String getString(const char *, const char *d) { return d; } void putString(const char *, const String &) {} void end() {} };
