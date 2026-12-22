// Just enough Arduino to compile standalone/src/nextion.cpp on a PC (tools/sim/run.py).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <string>
using std::isnan; using std::min; using std::max;
template <class T, class A, class B> T constrain(T v, A a, B b) { return v < a ? (T) a : v > b ? (T) b : v; }
struct String {
  std::string s;
  String() {} String(const char *c) : s(c) {} String(const std::string &c) : s(c) {}
  String(int v) : s(std::to_string(v)) {} String(unsigned v) : s(std::to_string(v)) {}
  String(long v) : s(std::to_string(v)) {} String(unsigned long v) : s(std::to_string(v)) {}
  size_t length() const { return s.size(); } bool isEmpty() const { return s.empty(); }
  const char *c_str() const { return s.c_str(); }
  char operator[](size_t i) const { return s[i]; }
  bool operator==(const String &o) const { return s == o.s; } bool operator!=(const String &o) const { return s != o.s; }
  bool operator==(const char *o) const { return s == o; }
  String &operator+=(char c) { s += c; return *this; } String &operator+=(const String &o) { s += o.s; return *this; }
};
inline String operator+(const String &a, const String &b) { return String(a.s + b.s); }
extern uint32_t simNow;
inline uint32_t millis() { return simNow; }
inline void delay(uint32_t ms) { simNow += ms; }
enum { OUTPUT, LOW, HIGH, SERIAL_8N1 };
inline void pinMode(int, int) {} inline void digitalWrite(int, int) {}
struct HardwareSerial {
  std::string tx, rx;
  void setRxBufferSize(int) {} void setTxBufferSize(int) {} void begin(long, int, int, int) {}
  void print(const String &x) { tx += x.s; }
  void write(uint8_t c) { tx += (char) c; } void write(const uint8_t *p, size_t n) { tx.append((const char *) p, n); }
  int available() { return (int) rx.size(); }
  int availableForWrite() { return 2048 - (int) tx.size(); }
  int read() { uint8_t c = rx[0]; rx.erase(0, 1); return c; }
  template <class... A> void printf(const char *, A...) {}
};
extern HardwareSerial Serial, Serial2;
#ifdef _MSC_VER
inline void localtime_r(const time_t *t, struct tm *o) { localtime_s(o, t); }
#endif
