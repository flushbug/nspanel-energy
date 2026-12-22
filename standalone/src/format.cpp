// Numbers as shown on the display and the web page. Also compiled into tools/sim.
#include "app.h"

String compactNum(float v) {
  if (isnan(v)) return "-";
  float a = fabsf(v);
  if (a < 0.05f) return "0";
  char b[16];
  if (a < 0.95f) snprintf(b, sizeof b, "%s%.1f", v < 0 ? "-" : "", roundf(a * 10.0f) / 10.0f);
  else snprintf(b, sizeof b, "%s%ld", v < 0 ? "-" : "", (long) roundf(a));
  for (char *p = b; *p; p++) if (*p == '.') *p = ',';
  return b;
}

String kwhNum(float kwh) {
  if (isnan(kwh)) return "-";
  if (kwh < 0) kwh = 0;
  char b[16];
  // tenths as integers: floorf(3.2f * 10) can give 31 because 3.2f is 3.19999...
  long tenths = (long) floorf(kwh * 10.0f + 0.001f);
  if (tenths >= 200) snprintf(b, sizeof b, "%ld", tenths / 10);   // "44,4 kWh" does not fit
  else snprintf(b, sizeof b, "%ld,%ld", tenths / 10, tenths % 10);
  return b;
}

String kwNum(float watts) {
  if (isnan(watts)) return "-";
  if (!cfg.powerDecimal) return compactNum(watts / 1000.0f);
  if (labs(lroundf(watts / 100.0f)) >= 200) return wholeNum(watts / 1000.0f);   // "20,0 kW" does not fit
  char b[16];
  snprintf(b, sizeof b, "%.1f", fabsf(watts) < 50 ? 0.0f : watts / 1000.0f);
  for (char *p = b; *p; p++) if (*p == '.') *p = ',';
  return b;
}
